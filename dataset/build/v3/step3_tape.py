"""Step 3: Build partitioned complete trade tape (fills/month=YYYY-MM/condition=<id>.parquet).

- Single representation only: Polymarket Data API v2 `taker_only=true`.
- Flags self-trades and rapid reciprocal wash trades (`is_self_trade`, `is_wash_flagged`,
  `wash_reason`) without deleting any fill.
- Partitioned by month (`YYYY-MM`) and `condition_id` so the loader never reads the whole tape.
"""

from __future__ import annotations

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
from pathlib import Path

import pandas as pd

from .config import V3_CACHE_DIR, V3_DATA_DIR, V3_FILLS_DIR
from .http_utils import unix_to_iso
from .step1_events import fetch_market_trades_v2


def flag_wash_trades(df: pd.DataFrame, reciprocal_window_sec: int = 90) -> pd.DataFrame:
    """Flag self-trades and rapid round-trip wash trades; never delete rows."""
    if df.empty:
        df["is_self_trade"] = pd.Series(dtype=bool)
        df["is_wash_flagged"] = pd.Series(dtype=bool)
        df["wash_reason"] = pd.Series(dtype=str)
        return df

    df = df.sort_values(["block_timestamp", "tx_hash", "wallet", "side", "price", "size"]).reset_index(drop=True)
    n = len(df)
    is_self = [False] * n
    is_wash = [False] * n
    reason = [""] * n

    # 1. Same wallet taking both opposite directions in the same transaction hash (self-cross)
    tx_wallet_dirs: dict[tuple[str, str], set[int]] = defaultdict(set)
    for tx, w, d in zip(df["tx_hash"], df["wallet"], df["direction"]):
        tx_wallet_dirs[(tx, w)].add(int(d))

    # 2. Rapid round-trip: same wallet flips direction with matching size (within 2%) inside 90s
    last_wallet_fill: dict[str, tuple[int, int, float]] = {}
    for i, (ts, tx, w, d, sz) in enumerate(
        zip(df["block_timestamp"], df["tx_hash"], df["wallet"], df["direction"], df["size"])
    ):
        d = int(d)
        if len(tx_wallet_dirs[(tx, w)]) > 1:
            is_self[i] = True
            is_wash[i] = True
            reason[i] = "same_tx_opposite_direction"
            continue
        prev = last_wallet_fill.get(w)
        if prev is not None:
            pts, pd_dir, psz = prev
            if (ts - pts) <= reciprocal_window_sec and pd_dir == -d and abs(psz - sz) <= 0.02 * max(sz, 1e-9):
                is_wash[i] = True
                reason[i] = "rapid_reciprocal_roundtrip_90s"
        last_wallet_fill[w] = (int(ts), d, float(sz))

    df["is_self_trade"] = is_self
    df["is_wash_flagged"] = is_wash
    df["wash_reason"] = reason
    return df


def parse_market_fills(
    cid: str,
    yes_token: str,
    no_token: str,
    resolved_unix: int,
    raw_rows: list[dict],
) -> pd.DataFrame:
    records = []
    seen_keys = set()
    for r in raw_rows:
        tok = str(r.get("token_id") or "")
        side = r.get("side")
        if side not in ("BUY", "SELL"):
            continue
        try:
            ts = int(r["timestamp"])
            price = float(r["price"])
            size = float(r["size"])
        except (KeyError, TypeError, ValueError):
            continue
        if not (0.0 < price < 1.0 and size > 0 and ts < resolved_unix):
            continue
        wallet = (r.get("proxy_wallet") or "").lower()
        tx = (r.get("transaction_hash") or "").lower()
        if not wallet or not tx:
            continue
        if yes_token and tok in (yes_token, no_token):
            is_yes = tok == yes_token
        else:
            out_label = str(r.get("outcome") or "").lower()
            if out_label in ("yes", "no"):
                is_yes = out_label == "yes"
            else:
                is_yes = int(r.get("outcome_index", 0)) == 0
        key = (tx, wallet, side, tok, round(price, 6), round(size, 6))
        if key in seen_keys:
            continue
        seen_keys.add(key)
        yes_price = price if is_yes else (1.0 - price)
        direction = 1 if ((side == "BUY") == is_yes) else -1
        records.append(
            {
                "condition_id": cid,
                "tx_hash": tx,
                "block_number": pd.NA,
                "block_timestamp": ts,
                "wallet": wallet,
                "side": side,
                "outcome": "YES" if is_yes else "NO",
                "token_id": tok,
                "price": price,
                "yes_price": yes_price,
                "size": size,
                "notional_usdc": round(size * price, 6),
                "direction": direction,
                "representation": "data_api_v2_taker_only",
                "public_at_utc": unix_to_iso(ts),
            }
        )
    if not records:
        return pd.DataFrame()
    df = pd.DataFrame(records)
    df["block_number"] = df["block_number"].astype("Int64")
    return flag_wash_trades(df)


def write_partitioned_fills(cid: str, df: pd.DataFrame) -> int:
    if df.empty:
        return 0
    months = [
        datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y-%m")
        for ts in df["block_timestamp"]
    ]
    df = df.copy()
    df["_month"] = months
    written = 0
    for m, part in df.groupby("_month"):
        mdir = V3_FILLS_DIR / f"month={m}"
        mdir.mkdir(parents=True, exist_ok=True)
        out = part.drop(columns=["_month"]).reset_index(drop=True)
        out.to_parquet(mdir / f"condition={cid}.parquet", index=False, compression="zstd")
        written += len(out)
    return written


def run(max_control_markets: int = 120) -> None:
    V3_FILLS_DIR.mkdir(parents=True, exist_ok=True)
    events = pd.read_parquet(V3_DATA_DIR / "events.parquet")
    controls = pd.read_parquet(V3_DATA_DIR / "controls.parquet")
    gamma_path = V3_CACHE_DIR / "gamma_universe.parquet"
    gamma_map = {}
    if gamma_path.exists():
        gdf = pd.read_parquet(gamma_path)
        gamma_map = gdf.set_index("condition_id")[["yes_token", "no_token", "resolved_unix"]].to_dict("index")

    # Targets: all Polymarket labelled events + top matched control markets from Gamma
    targets: dict[str, tuple[str, str, int]] = {}
    for _, ev in events[events["venue"] == "polymarket"].iterrows():
        cid = str(ev["condition_id"]).lower()
        targets[cid] = (
            str(ev.get("yes_token") or ""),
            str(ev.get("no_token") or ""),
            int(ev["resolved_unix"]),
        )

    ctrl_cids = (
        controls[controls["pool_source"] == "gamma_v3"]["control_condition_id"]
        .drop_duplicates()
        .head(max_control_markets)
        .tolist()
    )
    for cid in ctrl_cids:
        if cid not in targets and cid in gamma_map:
            gm = gamma_map[cid]
            targets[cid] = (str(gm["yes_token"]), str(gm["no_token"]), int(gm["resolved_unix"]))

    print(f"[step3] Pulling Data API v2 fills for {len(targets)} markets...", flush=True)

    def worker(item):
        cid, (yt, nt, rts) = item
        raw = fetch_market_trades_v2(cid, max_pages=2)
        df = parse_market_fills(cid, yt, nt, rts, raw)
        n_written = write_partitioned_fills(cid, df)
        n_wash = int(df["is_wash_flagged"].sum()) if not df.empty else 0
        n_self = int(df["is_self_trade"].sum()) if not df.empty else 0
        return cid, n_written, n_wash, n_self

    total_fills = 0
    total_wash = 0
    total_self = 0
    markets_with_fills = 0
    with ThreadPoolExecutor(max_workers=12) as pool:
        futs = [pool.submit(worker, it) for it in targets.items()]
        for fut in as_completed(futs):
            _, nw, nwa, nse = fut.result()
            if nw > 0:
                markets_with_fills += 1
                total_fills += nw
                total_wash += nwa
                total_self += nse

    print(
        f"[step3] Partitioned tape complete: {total_fills:,} fills across {markets_with_fills} markets "
        f"(wash_flagged={total_wash:,}, self_trades={total_self:,})",
        flush=True,
    )


if __name__ == "__main__":
    run()

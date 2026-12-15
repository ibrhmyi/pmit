"""Step 5: Compute strictly point-in-time wallet Polymarket history (wallet_history_pit.parquet).

For every (wallet, condition_id) active strictly before an event's t_news_unix, computes:
- prior_trade_count, prior_market_count, prior_volume_usdc
- prior_realised_pnl_usdc, prior_resolved_markets, prior_win_rate (ONLY from markets
  whose resolved_unix < as_of_timestamp — strictly zero lookahead!)
- prior_categories_json
- first_pm_trade_unix, first_onchain_tx_unix, onchain_age_sec, is_fresh_onchain_7d, is_fresh_pm_wallet
"""

from __future__ import annotations

from bisect import bisect_left
from collections import defaultdict
import json

import pandas as pd

from .config import V3_DATA_DIR, V3_FILLS_DIR
from .http_utils import unix_to_iso


def run() -> None:
    events = pd.read_parquet(V3_DATA_DIR / "events.parquet")
    pm_events = events[events["venue"] == "polymarket"].copy()
    ev_info = pm_events.set_index("condition_id")[
        ["event_id", "t_news_unix", "resolved_unix", "yes_won", "category"]
    ].to_dict("index")

    ftx_path = V3_DATA_DIR / "wallet_first_tx.parquet"
    onchain_first = {}
    if ftx_path.exists():
        ftx_df = pd.read_parquet(ftx_path)
        if not ftx_df.empty:
            onchain_first = ftx_df.set_index("wallet")["first_tx_timestamp"].to_dict()

    # Load market-level wallet summaries per condition_id without holding raw fills in memory
    # For each (wallet, condition_id): first_ts, n_trades, volume_usdc, net_yes_shares, net_yes_cost, net_no_shares, net_no_cost
    wallet_market_records: list[dict] = []
    pre_news_pairs: list[tuple[str, str, int]] = []  # (wallet, condition_id, as_of_timestamp)

    for p in sorted(V3_FILLS_DIR.glob("month=*/condition=*.parquet")):
        cid = p.stem.split("=", 1)[1]
        info = ev_info.get(cid)
        df = pd.read_parquet(
            p,
            columns=[
                "wallet",
                "block_timestamp",
                "outcome",
                "side",
                "price",
                "size",
                "notional_usdc",
                "is_wash_flagged",
            ],
        )
        if df.empty:
            continue
        clean = df[df["is_wash_flagged"] == False]
        if clean.empty:
            clean = df

        for w, grp in clean.groupby("wallet"):
            w = str(w).lower()
            grp_sorted = grp.sort_values("block_timestamp")
            ts_list = [int(t) for t in grp_sorted["block_timestamp"].tolist()]
            first_ts = ts_list[0]
            last_ts = ts_list[-1]
            n_trades = len(ts_list)
            vol_prefix = []
            running_vol = 0.0
            for v in grp_sorted["notional_usdc"].tolist():
                running_vol += float(v)
                vol_prefix.append(running_vol)
            vol = running_vol

            # Realised PnL upon resolution: for BUY YES, payout = size*(yes_won - price);
            # for SELL YES, payout = size*(price - yes_won); symmetric for NO.
            pnl = 0.0
            if info is not None:
                yw = int(info["yes_won"])
                for out, side, pr, sz in zip(grp["outcome"], grp["side"], grp["price"], grp["size"]):
                    won = (yw == 1) if out == "YES" else (yw == 0)
                    payoff = 1.0 if won else 0.0
                    pnl += float(sz) * (payoff - float(pr)) if side == "BUY" else float(sz) * (float(pr) - payoff)

                if first_ts < int(info["t_news_unix"]):
                    pre_news_pairs.append((w, cid, int(info["t_news_unix"])))

            wallet_market_records.append(
                {
                    "wallet": w,
                    "condition_id": cid,
                    "first_ts": first_ts,
                    "last_ts": last_ts,
                    "ts_list": ts_list,
                    "vol_prefix": vol_prefix,
                    "resolved_unix": int(info["resolved_unix"]) if info is not None else None,
                    "category": info["category"] if info is not None else "control",
                    "n_trades": n_trades,
                    "volume_usdc": vol,
                    "realised_pnl": pnl,
                }
            )

    # Index records by wallet
    by_wallet: dict[str, list[dict]] = defaultdict(list)
    for rec in wallet_market_records:
        by_wallet[rec["wallet"]].append(rec)

    # Deduplicate (wallet, condition_id) pairs
    seen_pairs = set()
    rows = []
    for w, cid, as_of in pre_news_pairs:
        if (w, cid) in seen_pairs:
            continue
        seen_pairs.add((w, cid))
        recs = by_wallet[w]
        prior_trades = 0
        prior_markets = 0
        prior_vol = 0.0
        prior_pnl = 0.0
        prior_resolved = 0
        prior_wins = 0
        prior_cats: dict[str, int] = defaultdict(int)
        first_pm_ts = None

        for r in recs:
            if r["condition_id"] == cid:
                continue
            if r["first_ts"] < as_of:
                if r["last_ts"] < as_of:
                    cnt = r["n_trades"]
                    v_add = r["volume_usdc"]
                else:
                    # Strictly bisect fills occurring before as_of so post-cutoff fills are never counted
                    cnt = bisect_left(r["ts_list"], as_of)
                    v_add = r["vol_prefix"][cnt - 1] if cnt > 0 else 0.0
                if cnt == 0:
                    continue
                prior_trades += cnt
                prior_markets += 1
                prior_vol += v_add
                prior_cats[r["category"]] += 1
                if first_pm_ts is None or r["first_ts"] < first_pm_ts:
                    first_pm_ts = r["first_ts"]
                # Realised PnL ONLY if that prior market had ALREADY resolved strictly before as_of!
                if r["resolved_unix"] is not None and r["resolved_unix"] < as_of:
                    prior_resolved += 1
                    prior_pnl += r["realised_pnl"]
                    if r["realised_pnl"] > 0:
                        prior_wins += 1

        oc_first = onchain_first.get(w)
        oc_age = (as_of - int(oc_first)) if (oc_first is not None and int(oc_first) <= as_of) else None
        is_fresh_7d = bool(oc_age is not None and oc_age <= 7 * 86400)

        rows.append(
            {
                "wallet": w,
                "condition_id": cid,
                "event_id": ev_info[cid]["event_id"],
                "as_of_timestamp": as_of,
                "as_of_utc": unix_to_iso(as_of),
                "prior_trade_count": prior_trades,
                "prior_market_count": prior_markets,
                "prior_volume_usdc": round(prior_vol, 2),
                "prior_resolved_markets": prior_resolved,
                "prior_realised_pnl_usdc": round(prior_pnl, 2),
                "prior_win_rate": round(prior_wins / prior_resolved, 4) if prior_resolved > 0 else None,
                "prior_categories_json": json.dumps(dict(sorted(prior_cats.items()))),
                "first_pm_trade_unix": first_pm_ts,
                "first_onchain_tx_unix": int(oc_first) if oc_first is not None else None,
                "onchain_age_sec": oc_age,
                "is_fresh_onchain_7d": is_fresh_7d,
                "is_fresh_pm_wallet": prior_markets == 0,
                "public_at_utc": unix_to_iso(as_of),
            }
        )

    out_df = pd.DataFrame(rows)
    out_df.to_parquet(V3_DATA_DIR / "wallet_history_pit.parquet", index=False, compression="zstd")
    print(
        f"[step5] Wrote wallet_history_pit.parquet: {len(out_df):,} (wallet, market) rows | "
        f"with_onchain_age={out_df['onchain_age_sec'].notna().sum():,} | "
        f"fresh_pm={out_df['is_fresh_pm_wallet'].sum():,}",
        flush=True,
    )


if __name__ == "__main__":
    run()

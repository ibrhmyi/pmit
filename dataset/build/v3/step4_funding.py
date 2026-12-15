"""Step 4: Build Polygon PoS wallet funding graph via Etherscan API V2 (chainid=137).

Outputs:
- wallet_first_tx.parquet: first-ever onchain Polygon transaction per wallet
- wallet_funding.parquet: USDC & USDC.e deposits/withdrawals with exchange/bridge/contract tags
- wallet_clusters.parquet: point-in-time funding clusters via shared non-exchange/non-bridge funders
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
import sqlite3
import threading
from time import monotonic, sleep

import pandas as pd

from .config import (
    ETHERSCAN_V2_API,
    POLYGON_USDC_BRIDGED,
    POLYGON_USDC_NATIVE,
    POLYGON_USDC_TOKENS,
    V2_DATA_DIR,
    V3_CACHE_DIR,
    V3_DATA_DIR,
    V3_FILLS_DIR,
    tag_address,
)
from .http_utils import http_get_json, unix_to_iso


def open_cache_db() -> sqlite3.Connection:
    V3_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(V3_CACHE_DIR / "etherscan_funding.sqlite", check_same_thread=False)
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS first_tx (
            wallet TEXT PRIMARY KEY,
            payload TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS tokentx (
            wallet TEXT NOT NULL,
            token TEXT NOT NULL,
            payload TEXT NOT NULL,
            PRIMARY KEY (wallet, token)
        );
        """
    )
    return db


class EtherscanV2Client:
    def __init__(self, api_key: str, rate_interval: float = 0.24):
        self.api_key = api_key
        self.rate_interval = rate_interval
        self._lock = threading.Lock()
        self._db_lock = threading.Lock()
        self._next_at = monotonic()

    def _call(self, params: dict) -> list[dict]:
        full = {"chainid": 137, "apikey": self.api_key, **params}
        for delay in (1.0, 3.0, 8.0, None):
            with self._lock:
                wait = self._next_at - monotonic()
                if wait > 0:
                    sleep(wait)
                self._next_at = monotonic() + self.rate_interval
            try:
                data = http_get_json(ETHERSCAN_V2_API, full, timeout=18, retries=2)
            except Exception:
                if delay is None:
                    return []
                sleep(delay)
                continue
            status = str(data.get("status") or "")
            res = data.get("result")
            if status == "1" and isinstance(res, list):
                return res
            msg = str(data.get("message") or "").lower()
            if "no transactions found" in msg or res == []:
                return []
            if isinstance(res, str) and any(k in res.lower() for k in ("rate limit", "busy", "timeout")):
                if delay is None:
                    return []
                sleep(delay)
                continue
            return []
        return []

    def get_first_tx(
        self,
        db: sqlite3.Connection,
        wallet: str,
        fallback_erc20: list[dict] | None = None,
    ) -> dict | None:
        with self._db_lock:
            row = db.execute("SELECT payload FROM first_tx WHERE wallet=?", (wallet,)).fetchone()
        if row is not None:
            return json.loads(row[0])
        txs = self._call(
            {
                "module": "account",
                "action": "txlist",
                "address": wallet,
                "startblock": 0,
                "endblock": 99999999,
                "page": 1,
                "offset": 1,
                "sort": "asc",
            }
        )
        first = txs[0] if txs else None
        # Reuse already-fetched USDC/USDC.e transfers when a proxy/Safe wallet has no normal tx
        if first is None and fallback_erc20:
            first = min(fallback_erc20, key=lambda r: int(r.get("timeStamp") or 0))
        with self._db_lock:
            with db:
                db.execute("INSERT OR REPLACE INTO first_tx VALUES (?, ?)", (wallet, json.dumps(first)))
        return first

    def get_usdc_transfers(self, db: sqlite3.Connection, wallet: str, token: str) -> list[dict]:
        with self._db_lock:
            row = db.execute("SELECT payload FROM tokentx WHERE wallet=? AND token=?", (wallet, token)).fetchone()
        if row is not None:
            return json.loads(row[0])
        txs = self._call(
            {
                "module": "account",
                "action": "tokentx",
                "address": wallet,
                "contractaddress": token,
                "startblock": 0,
                "endblock": 99999999,
                "page": 1,
                "offset": 200,
                "sort": "asc",
            }
        )
        with self._db_lock:
            with db:
                db.execute(
                    "INSERT OR REPLACE INTO tokentx VALUES (?, ?, ?)",
                    (wallet, token, json.dumps(txs)),
                )
        return txs


def select_wallet_cohort(max_wallets: int = 2000) -> list[str]:
    """Prioritize v2 flagged wallets + highest pre-news notional wallets across labelled v3 markets."""
    cohort: list[str] = []
    seen: set[str] = set()

    # 1. All v2 flagged wallets (standard alleged + cluster wallets)
    w_v2_path = V2_DATA_DIR / "wallets.parquet"
    if w_v2_path.exists():
        wv2 = pd.read_parquet(w_v2_path)
        for w in wv2[wv2["label_standard"] == True]["wallet"].dropna().str.lower().unique():
            if w.startswith("0x") and len(w) == 42 and w not in seen:
                seen.add(w)
                cohort.append(w)
                if len(cohort) >= max_wallets:
                    return cohort

    # 2. Pre-news notional wallets across all labelled Polymarket markets
    events = pd.read_parquet(V3_DATA_DIR / "events.parquet")
    pm_events = events[events["venue"] == "polymarket"]
    t_news_map = pm_events.set_index("condition_id")["t_news_unix"].to_dict()
    wallet_notional: dict[str, float] = defaultdict(float)

    for p in sorted(V3_FILLS_DIR.glob("month=*/condition=*.parquet")):
        cid = p.stem.split("=", 1)[1]
        t_cut = t_news_map.get(cid)
        if t_cut is None:
            continue
        df = pd.read_parquet(p, columns=["wallet", "block_timestamp", "notional_usdc"])
        pre = df[df["block_timestamp"] < int(t_cut)]
        if pre.empty:
            continue
        for w, val in pre.groupby("wallet")["notional_usdc"].sum().items():
            wallet_notional[str(w).lower()] += float(val)

    for w, _ in sorted(wallet_notional.items(), key=lambda x: x[1], reverse=True):
        if w.startswith("0x") and len(w) == 42 and w not in seen:
            seen.add(w)
            cohort.append(w)
            if len(cohort) >= max_wallets:
                break

    return cohort


def build_funding_clusters(funding_df: pd.DataFrame) -> pd.DataFrame:
    """Build point-in-time funding clusters from shared non-exchange/non-bridge EOA funders."""
    if funding_df.empty:
        return pd.DataFrame(
            columns=[
                "cluster_id",
                "wallet",
                "shared_funder",
                "first_link_timestamp",
                "first_link_utc",
                "cluster_size",
                "total_funded_usdc",
                "public_at_utc",
            ]
        )

    inbound_eoa = funding_df[
        (funding_df["direction"] == "in") & (funding_df["counterparty_type"] == "eoa")
    ].copy()
    if inbound_eoa.empty:
        return pd.DataFrame(
            columns=[
                "cluster_id",
                "wallet",
                "shared_funder",
                "first_link_timestamp",
                "first_link_utc",
                "cluster_size",
                "total_funded_usdc",
                "public_at_utc",
            ]
        )

    # Group by shared_funder -> wallets funded by same EOA
    funder_wallets = inbound_eoa.groupby("counterparty")["wallet"].nunique()
    shared_funders = funder_wallets[funder_wallets >= 2].index.tolist()

    rows = []
    for cid_idx, funder in enumerate(sorted(shared_funders), start=1):
        sub = inbound_eoa[inbound_eoa["counterparty"] == funder]
        w_first = sub.groupby("wallet")["block_timestamp"].min().sort_values()
        # A cluster link becomes public only when the 2nd wallet is funded by the same funder
        second_ts = int(w_first.iloc[1])
        csize = len(w_first)
        for w, w_ts in w_first.items():
            link_ts = max(int(w_ts), second_ts)
            tot = float(sub[sub["wallet"] == w]["amount_usdc"].sum())
            rows.append(
                {
                    "cluster_id": f"fclust-{cid_idx:04d}",
                    "wallet": w,
                    "shared_funder": funder,
                    "first_link_timestamp": link_ts,
                    "first_link_utc": unix_to_iso(link_ts),
                    "cluster_size": csize,
                    "total_funded_usdc": round(tot, 2),
                    "public_at_utc": unix_to_iso(link_ts),
                }
            )
    return pd.DataFrame(rows)


def run(max_wallets: int = 2000) -> None:
    api_key = os.environ.get("ETHERSCAN_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("ETHERSCAN_API_KEY environment variable is required for Step 4.")

    cohort = select_wallet_cohort(max_wallets=max_wallets)
    print(f"[step4] Querying Etherscan v2 (Polygon 137) for {len(cohort)} wallets...", flush=True)

    db = open_cache_db()
    client = EtherscanV2Client(api_key)

    first_tx_rows = []
    funding_rows = []

    def _fetch_one(wallet: str) -> tuple[dict | None, list[dict]]:
        w_fund = []
        raw_erc = []
        for token in POLYGON_USDC_TOKENS:
            token_sym = "USDC" if token == POLYGON_USDC_NATIVE else "USDC.e"
            txs = client.get_usdc_transfers(db, wallet, token)
            raw_erc.extend(txs)
            for r in txs:
                src = (r.get("from") or "").lower()
                dst = (r.get("to") or "").lower()
                if wallet not in (src, dst):
                    continue
                direction = "in" if dst == wallet else "out"
                cp = src if direction == "in" else dst
                tag, ctype = tag_address(cp)
                ts = int(r["timeStamp"])
                blk = int(r["blockNumber"])
                dec = int(r.get("tokenDecimal") or 6)
                amt = int(r["value"]) / (10**dec)
                if amt <= 0:
                    continue
                w_fund.append(
                    {
                        "wallet": wallet,
                        "tx_hash": (r.get("hash") or "").lower(),
                        "block_number": blk,
                        "block_timestamp": ts,
                        "block_utc": unix_to_iso(ts),
                        "direction": direction,
                        "token": token_sym,
                        "token_contract": token,
                        "amount_usdc": round(amt, 6),
                        "counterparty": cp,
                        "counterparty_tag": tag,
                        "counterparty_type": ctype,
                        "public_at_utc": unix_to_iso(ts),
                    }
                )

        ftx = client.get_first_tx(db, wallet, fallback_erc20=raw_erc)
        ftx_row = None
        if ftx is not None:
            fts = int(ftx["timeStamp"])
            fblk = int(ftx["blockNumber"])
            cp = (ftx.get("from") or "").lower()
            if cp == wallet:
                cp = (ftx.get("to") or "").lower()
            tag, ctype = tag_address(cp)
            ftx_row = {
                "wallet": wallet,
                "first_tx_hash": (ftx.get("hash") or "").lower(),
                "first_tx_block": fblk,
                "first_tx_timestamp": fts,
                "first_tx_utc": unix_to_iso(fts),
                "first_tx_counterparty": cp,
                "first_tx_counterparty_tag": tag,
                "first_tx_counterparty_type": ctype,
                "public_at_utc": unix_to_iso(fts),
            }
        return ftx_row, w_fund

    with ThreadPoolExecutor(max_workers=3) as pool:
        futs = [pool.submit(_fetch_one, w) for w in cohort]
        for i, fut in enumerate(as_completed(futs), start=1):
            ftx_row, w_fund = fut.result()
            if ftx_row is not None:
                first_tx_rows.append(ftx_row)
            funding_rows.extend(w_fund)
            if i % 100 == 0 or i == len(cohort):
                print(
                    f"[step4] Progress {i}/{len(cohort)}: first_tx={len(first_tx_rows)}, "
                    f"usdc_transfers={len(funding_rows)}",
                    flush=True,
                )

    db.close()

    ftx_df = pd.DataFrame(first_tx_rows)
    fund_df = pd.DataFrame(funding_rows).drop_duplicates(
        subset=["wallet", "tx_hash", "token_contract", "direction", "amount_usdc"]
    )
    clust_df = build_funding_clusters(fund_df)

    ftx_df.to_parquet(V3_DATA_DIR / "wallet_first_tx.parquet", index=False, compression="zstd")
    fund_df.to_parquet(V3_DATA_DIR / "wallet_funding.parquet", index=False, compression="zstd")
    clust_df.to_parquet(V3_DATA_DIR / "wallet_clusters.parquet", index=False, compression="zstd")

    print(
        f"[step4] Wrote wallet_first_tx ({len(ftx_df)}), wallet_funding ({len(fund_df)}, "
        f"types={fund_df['counterparty_type'].value_counts().to_dict() if len(fund_df) else {}}), "
        f"wallet_clusters ({len(clust_df)})",
        flush=True,
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-wallets", type=int, default=2000)
    args = ap.parse_args()
    run(max_wallets=args.max_wallets)

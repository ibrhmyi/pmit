"""PMIT v3 live L2 order book snapshot recorder for insider-prone Polymarket categories.

Captures best bid, best ask, spread, top-5 depth, and full book snapshots from
Polymarket's public CLOB market WebSocket (`wss://ws-subscriptions-clob.polymarket.com/ws/market`)
and writes partitioned Parquet files under `l2_snapshots/date=YYYY-MM-DD/category=<cat>.parquet`.

Usage:
    python3 dataset/v3/tools/l2_recorder.py --out-dir dataset/v3/data/l2_snapshots --duration-sec 60
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from time import monotonic, time_ns
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pandas as pd
from websockets.sync.client import connect

GAMMA = "https://gamma-api.polymarket.com"
WS_URL = "wss://ws-subscriptions-clob.polymarket.com/ws/market"
USER_AGENT = "pmit-v3-l2-recorder/1.0"

INSIDER_CATEGORY_TAGS = {
    "geopolitics": 100265,
    "politics": 2,
    "elections": 144,
    "corporate": 1096,
    "regulatory": 757,
    "economics": 100328,
}


def fetch_active_insider_tokens(
    categories: list[str] | None = None,
    max_per_category: int = 15,
    volume_min: float = 10000.0,
) -> dict[str, tuple[str, str]]:
    """Return {token_id: (condition_id, category)} for active insider-prone markets."""
    cats = categories or list(INSIDER_CATEGORY_TAGS)
    tokens: dict[str, tuple[str, str]] = {}
    for cat in cats:
        tag_id = INSIDER_CATEGORY_TAGS.get(cat)
        if tag_id is None:
            continue
        params = {
            "tag_id": tag_id,
            "active": "true",
            "closed": "false",
            "volume_num_min": volume_min,
            "limit": max_per_category,
        }
        url = f"{GAMMA}/markets/keyset?{urlencode(params)}"
        try:
            req = Request(url, headers={"User-Agent": USER_AGENT})
            with urlopen(req, timeout=15) as resp:
                page = json.load(resp)
        except Exception:
            continue
        for m in page.get("markets") or []:
            cid = (m.get("conditionId") or "").lower()
            raw_toks = m.get("clobTokenIds")
            if isinstance(raw_toks, str):
                try:
                    raw_toks = json.loads(raw_toks)
                except ValueError:
                    continue
            if not cid or not isinstance(raw_toks, list) or not raw_toks:
                continue
            yes_tok = str(raw_toks[0])
            if yes_tok.isdigit() and yes_tok not in tokens:
                tokens[yes_tok] = (cid, cat)
    return tokens


def summarize_levels(levels: list[dict], *, descending: bool) -> tuple[float | None, float]:
    parsed = []
    for lv in levels:
        try:
            p = float(lv["price"])
            s = float(lv["size"])
            if 0.0 < p < 1.0 and s > 0:
                parsed.append((p, s))
        except (KeyError, TypeError, ValueError):
            continue
    if not parsed:
        return None, 0.0
    parsed.sort(key=lambda x: x[0], reverse=descending)
    best = parsed[0][0]
    depth5 = sum(p * s for p, s in parsed[:5])
    return best, round(depth5, 4)


def record_l2(
    out_dir: Path,
    *,
    duration_sec: int = 20,
    categories: list[str] | None = None,
    max_per_category: int = 12,
) -> int:
    tokens = fetch_active_insider_tokens(categories=categories, max_per_category=max_per_category)
    if not tokens:
        return 0

    rows = []
    deadline = monotonic() + duration_sec
    with connect(WS_URL, ping_interval=None, max_size=16 * 1024**2, close_timeout=2) as ws:
        ws.send(json.dumps({"assets_ids": list(tokens), "type": "market"}))
        next_ping = monotonic() + 10
        while monotonic() < deadline:
            if monotonic() >= next_ping:
                ws.send("PING")
                next_ping = monotonic() + 10
            try:
                frame = ws.recv(timeout=1.0)
            except TimeoutError:
                continue
            if frame == "PONG":
                continue
            rx_ns = time_ns()
            rx_iso = datetime.fromtimestamp(rx_ns // 10**9, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            try:
                objs = json.loads(frame)
            except ValueError:
                continue
            if isinstance(objs, dict):
                objs = [objs]
            if not isinstance(objs, list):
                continue
            for msg in objs:
                if not isinstance(msg, dict):
                    continue
                etype = msg.get("event_type")
                if etype == "book":
                    tok = str(msg.get("asset_id") or "")
                    if tok not in tokens:
                        continue
                    cid, cat = tokens[tok]
                    bids = msg.get("bids") or []
                    asks = msg.get("asks") or []
                    bb, bd5 = summarize_levels(bids, descending=True)
                    ba, ad5 = summarize_levels(asks, descending=False)
                    spread = round(ba - bb, 6) if (bb is not None and ba is not None) else None
                    rows.append(
                        {
                            "receipt_ns": rx_ns,
                            "public_at_utc": rx_iso,
                            "condition_id": cid,
                            "token_id": tok,
                            "category": cat,
                            "event_type": "book",
                            "best_bid": bb,
                            "best_ask": ba,
                            "spread": spread,
                            "bid_depth_top5_usdc": bd5,
                            "ask_depth_top5_usdc": ad5,
                            "n_bid_levels": len(bids),
                            "n_ask_levels": len(asks),
                            "bids_top5_json": json.dumps(bids[:5]),
                            "asks_top5_json": json.dumps(asks[:5]),
                        }
                    )
                elif etype == "price_change":
                    for ch in msg.get("price_changes") or []:
                        tok = str(ch.get("asset_id") or "")
                        if tok not in tokens:
                            continue
                        cid, cat = tokens[tok]
                        bb = float(ch["best_bid"]) if ch.get("best_bid") else None
                        ba = float(ch["best_ask"]) if ch.get("best_ask") else None
                        spread = round(ba - bb, 6) if (bb is not None and ba is not None) else None
                        rows.append(
                            {
                                "receipt_ns": rx_ns,
                                "public_at_utc": rx_iso,
                                "condition_id": cid,
                                "token_id": tok,
                                "category": cat,
                                "event_type": "price_change",
                                "best_bid": bb,
                                "best_ask": ba,
                                "spread": spread,
                                "bid_depth_top5_usdc": None,
                                "ask_depth_top5_usdc": None,
                                "n_bid_levels": None,
                                "n_ask_levels": None,
                                "bids_top5_json": None,
                                "asks_top5_json": None,
                            }
                        )

    if not rows:
        return 0

    df = pd.DataFrame(rows)
    df["_date"] = df["public_at_utc"].str.slice(0, 10)
    out_dir.mkdir(parents=True, exist_ok=True)
    for (d, cat), grp in df.groupby(["_date", "category"]):
        pdir = out_dir / f"date={d}"
        pdir.mkdir(parents=True, exist_ok=True)
        fpath = pdir / f"category={cat}.parquet"
        clean = grp.drop(columns=["_date"]).reset_index(drop=True)
        if fpath.exists():
            prev = pd.read_parquet(fpath)
            clean = pd.concat([prev, clean], ignore_index=True)
        clean.to_parquet(fpath, index=False, compression="zstd")
    return len(df)


def main() -> None:
    ap = argparse.ArgumentParser(description="Record live Polymarket L2 order book snapshots to Parquet.")
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--duration-sec", type=int, default=20)
    ap.add_argument("--categories", nargs="*", default=None)
    ap.add_argument("--max-per-category", type=int, default=12)
    args = ap.parse_args()
    n = record_l2(
        args.out_dir,
        duration_sec=args.duration_sec,
        categories=args.categories,
        max_per_category=args.max_per_category,
    )
    print(f"[l2_recorder] Recorded {n} L2 snapshot/update rows to {args.out_dir}", flush=True)


if __name__ == "__main__":
    main()

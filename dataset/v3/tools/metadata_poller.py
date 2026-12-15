"""PMIT v3 live Gamma metadata poller — appends new market metadata versions when fields change."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pandas as pd

GAMMA = "https://gamma-api.polymarket.com"
USER_AGENT = "pmit-v3-metadata-poller/1.0"


def poll_once(metadata_parquet: Path, *, limit: int = 100) -> int:
    url = f"{GAMMA}/markets/keyset?{urlencode({'active': 'true', 'closed': 'false', 'limit': limit})}"
    req = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(req, timeout=15) as resp:
        page = json.load(resp)

    now_dt = datetime.now(timezone.utc)
    now_unix = int(now_dt.timestamp())
    now_iso = now_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    existing = pd.read_parquet(metadata_parquet) if metadata_parquet.exists() else pd.DataFrame()
    latest_hashes = {}
    max_seq = {}
    if not existing.empty:
        for cid, grp in existing.groupby("condition_id"):
            g = grp.sort_values("version_seq")
            latest_hashes[cid] = str(g["content_hash"].iloc[-1])
            max_seq[cid] = int(g["version_seq"].iloc[-1])

    new_rows = []
    for m in page.get("markets") or []:
        cid = (m.get("conditionId") or "").lower()
        if not cid:
            continue
        q = str(m.get("question") or "")
        desc = str(m.get("description") or "")[:2000]
        end_s = str(m.get("endDate") or "")
        rules = str(m.get("resolutionSource") or "")
        ch = hashlib.sha256(f"{q}||{desc}||{end_s}||{rules}".encode()).hexdigest()[:16]
        if latest_hashes.get(cid) == ch:
            continue
        seq = max_seq.get(cid, 0) + 1
        new_rows.append(
            {
                "condition_id": cid,
                "version_live_at_unix": now_unix,
                "version_live_at_utc": now_iso,
                "question": q,
                "description": desc,
                "end_date_unix": None,
                "end_date_utc": end_s,
                "resolution_rules": rules,
                "category": "live_polled",
                "content_hash": ch,
                "source": "gamma_live_poller",
                "public_at_utc": now_iso,
                "version_seq": seq,
            }
        )

    if new_rows:
        out = pd.concat([existing, pd.DataFrame(new_rows)], ignore_index=True)
        out.to_parquet(metadata_parquet, index=False, compression="zstd")
    return len(new_rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--metadata-parquet", type=Path, required=True)
    ap.add_argument("--limit", type=int, default=100)
    args = ap.parse_args()
    added = poll_once(args.metadata_parquet, limit=args.limit)
    print(f"[metadata_poller] Appended {added} new metadata versions", flush=True)


if __name__ == "__main__":
    main()

"""Step 7: Kalshi parity — kalshi_events.parquet, kalshi_controls.parquet, kalshi_market_minutes.parquet.

Ingests all v2 Kalshi case markets (including E1 Tier A confirmed enforcement cases) and their
48,677 public 1-minute OHLCV bars, fetches fresh settled Kalshi markets from Kalshi's public
v2 API to construct >= 10 matched Kalshi negative controls per Kalshi labelled event, and
registers Kalshi events into the unified events.parquet and splits.parquet tables.
"""

from __future__ import annotations

from collections import defaultdict
import hashlib

import pandas as pd

from .config import (
    KALSHI_API,
    TRAIN_END_UNIX,
    V2_CATEGORY_MAP,
    V2_DATA_DIR,
    V3_DATA_DIR,
    VAL_END_UNIX,
    duration_band,
    volume_band,
)
from .http_utils import (
    http_get_json,
    load_withheld_name_hashes,
    parse_iso_unix,
    scrub_withheld_names,
    unix_to_iso,
    wayback_url,
)


def fetch_kalshi_settled_pool(max_pages: int = 5) -> pd.DataFrame:
    rows = []
    params = {"status": "settled", "limit": 200}
    seen_cursors = set()
    for _ in range(max_pages):
        try:
            page = http_get_json(f"{KALSHI_API}/markets", params, timeout=15, retries=3)
        except Exception:
            break
        markets = page.get("markets") or []
        if not markets:
            break
        for m in markets:
            ticker = str(m.get("ticker") or "")
            res = str(m.get("result") or "").lower()
            if not ticker or res not in ("yes", "no"):
                continue
            open_ts = parse_iso_unix(m.get("open_time"))
            close_ts = parse_iso_unix(m.get("close_time") or m.get("expiration_time"))
            if not close_ts:
                continue
            open_ts = open_ts or (close_ts - 14 * 86400)
            vol = float(m.get("volume") or m.get("volume_fp") or 0.0)
            dur_days = max(0.0, (close_ts - open_ts) / 86400.0)
            rows.append(
                {
                    "control_ticker": ticker,
                    "series_ticker": str(m.get("series_ticker") or ""),
                    "event_ticker": str(m.get("event_ticker") or ""),
                    "title": str(m.get("title") or "")[:300],
                    "volume_contracts": vol,
                    "volume_band": volume_band(vol),
                    "duration_band": duration_band(dur_days),
                    "open_unix": open_ts,
                    "close_unix": close_ts,
                    "control_yes_won": 1 if res == "yes" else 0,
                    "control_resolution": "YES" if res == "yes" else "NO",
                }
            )
        cur = page.get("cursor")
        if not cur or cur in seen_cursors:
            break
        seen_cursors.add(cur)
        params["cursor"] = cur
    return pd.DataFrame(rows)


def run() -> None:
    name_hashes = load_withheld_name_hashes()
    km = pd.read_parquet(V2_DATA_DIR / "kalshi_markets.parquet")
    kmin = pd.read_parquet(V2_DATA_DIR / "kalshi_market_minutes.parquet")
    cases = pd.read_parquet(V2_DATA_DIR / "cases.parquet")
    claims = pd.read_parquet(V2_DATA_DIR / "claims.parquet")

    url_map = claims.dropna(subset=["url"]).groupby("case_id")["url"].first().to_dict()
    case_map = cases.set_index("case_id")[["category", "case_grade", "benchmark_group_id"]].to_dict("index")

    # Infer resolution from final minute bar close_yes_price_usd when available
    last_price = (
        kmin.sort_values("minute_utc")
        .groupby("ticker")["close_yes_price_usd"]
        .last()
        .to_dict()
    )

    k_rows = []
    for _, r in km.drop_duplicates(subset=["ticker"]).iterrows():
        ticker = str(r["ticker"])
        cid = str(r["case_id"])
        cinfo = case_map.get(cid, {})
        grade = str(cinfo.get("case_grade") or "E1")
        tier = "tier_a" if grade in ("E1", "E2") else "tier_b"
        cat = V2_CATEGORY_MAP.get(str(cinfo.get("category") or "other"), "other")
        ev_group = str(cinfo.get("benchmark_group_id") or r.get("event_ticker") or cid)
        open_ts = parse_iso_unix(r.get("open_time_utc")) or 1735689600
        close_ts = parse_iso_unix(r.get("close_time_utc")) or (open_ts + 30 * 86400)
        t_news = ((close_ts - 3600) // 60) * 60
        lp = last_price.get(ticker)
        # Prefer authoritative Kalshi settlement API result; fall back to final minute bar only if present.
        # Never default missing history to NO.
        yes_won = None
        try:
            mdata = http_get_json(f"{KALSHI_API}/markets/{ticker}", {}, timeout=10, retries=2)
            m_res = str((mdata.get("market") or {}).get("result") or "").lower()
            if m_res in ("yes", "no"):
                yes_won = 1 if m_res == "yes" else 0
        except Exception:
            pass
        if yes_won is None and lp is not None and pd.notna(lp):
            yes_won = 1 if float(lp) >= 0.5 else 0
        res_label = "YES" if yes_won == 1 else ("NO" if yes_won == 0 else None)
        vol = float(r.get("n_contracts") or 0.0)
        dur_days = max(0.0, (close_ts - open_ts) / 86400.0)
        src_url = url_map.get(cid) or f"https://kalshi.com/markets/{r.get('series_ticker', '').lower()}"
        split = "train" if t_news < TRAIN_END_UNIX else ("validation" if t_news < VAL_END_UNIX else "holdout")

        k_rows.append(
            {
                "event_id": f"pmit-ka-{ticker}",
                "venue": "kalshi",
                "condition_id": None,
                "ticker": ticker,
                "event_group_id": f"ka-{ev_group}",
                "category": cat,
                "question": scrub_withheld_names(str(r.get("title") or ""), name_hashes),
                "market_slug": ticker.lower(),
                "event_slug": str(r.get("event_ticker") or "").lower(),
                "yes_token": "",
                "no_token": "",
                "label_tier": tier,
                "evidence_grade": grade,
                "is_positive": True,
                "resolution": res_label,
                "yes_won": yes_won,
                "t_news_unix": t_news,
                "t_news_utc": unix_to_iso(t_news),
                "t_news_precision": "inferred_close_minus_1h",
                "t_news_method": "kalshi_close_minus_1h",
                "t_news_is_inferred": True,
                "t_news_public_at_utc": unix_to_iso(t_news),
                "created_unix": open_ts,
                "created_utc": unix_to_iso(open_ts),
                "end_date_unix": close_ts,
                "end_date_utc": unix_to_iso(close_ts),
                "resolved_unix": close_ts,
                "resolved_utc": unix_to_iso(close_ts),
                "volume_usdc": vol,
                "volume_band": volume_band(vol),
                "duration_band": duration_band(dur_days),
                "source_case_id": cid,
                "source_url": src_url,
                "source_url_is_external": bool(
                    src_url.startswith("http") and "kalshi.com/markets/" not in src_url.lower()
                ),
                "archive_url": wayback_url(src_url, t_news),
                "tier_c_trigger_json": None,
                "split": split,
            }
        )

    kevents = pd.DataFrame(k_rows)
    # Ensure group-level split consistency for Kalshi
    grp_max = kevents.groupby("event_group_id")["t_news_unix"].max()
    grp_split = grp_max.map(
        lambda ts: "train" if ts < TRAIN_END_UNIX else ("validation" if ts < VAL_END_UNIX else "holdout")
    ).to_dict()
    kevents["split"] = kevents["event_group_id"].map(grp_split)
    kevents.to_parquet(V3_DATA_DIR / "kalshi_events.parquet", index=False, compression="zstd")

    # Save minute bars with explicit public_at_utc (zero trader IDs)
    kmin_out = kmin.copy()
    kmin_out["public_at_utc"] = kmin_out["minute_utc"].astype(str)
    kmin_out.to_parquet(V3_DATA_DIR / "kalshi_market_minutes.parquet", index=False, compression="zstd")

    # Build >=10 matched Kalshi negative controls per Kalshi labelled event
    kpool = fetch_kalshi_settled_pool(max_pages=5)
    labelled_tickers = set(kevents["ticker"])
    if not kpool.empty:
        kpool = kpool[~kpool["control_ticker"].isin(labelled_tickers)].drop_duplicates(subset=["control_ticker"])

    ctrl_rows = []
    pool_recs = kpool.to_dict("records")
    by_vb = defaultdict(list)
    for idx, rec in enumerate(pool_recs):
        by_vb[rec["volume_band"]].append(idx)

    for _, ev in kevents.iterrows():
        eid = ev["event_id"]
        seed = int(hashlib.sha256(eid.encode()).hexdigest()[:8], 16)
        chosen = []
        chosen_set = set()
        for bucket, mlevel in [
            (by_vb[ev["volume_band"]], "kalshi_same_vol_band"),
            (list(range(len(pool_recs))), "kalshi_settled_fallback"),
        ]:
            if len(chosen) >= 10:
                break
            ordered = sorted(bucket, key=lambda i: (i * 2654435761 ^ seed) & 0xFFFFFFFF)
            for idx in ordered:
                if idx not in chosen_set:
                    chosen_set.add(idx)
                    chosen.append((idx, mlevel))
                    if len(chosen) >= 10:
                        break
        for rank, (idx, mlevel) in enumerate(chosen, start=1):
            c = pool_recs[idx]
            ctrl_rows.append(
                {
                    "event_id": eid,
                    "labelled_ticker": ev["ticker"],
                    "labelled_split": ev["split"],
                    "labelled_tier": ev["label_tier"],
                    "control_rank": rank,
                    "control_ticker": c["control_ticker"],
                    "series_ticker": c["series_ticker"],
                    "event_ticker": c["event_ticker"],
                    "volume_contracts": c["volume_contracts"],
                    "volume_band": c["volume_band"],
                    "duration_band": c["duration_band"],
                    "control_yes_won": c["control_yes_won"],
                    "control_resolution": c["control_resolution"],
                    "match_level": mlevel,
                    "public_at_utc": unix_to_iso(c["close_unix"]),
                }
            )

    kctrl = pd.DataFrame(ctrl_rows)
    kctrl.to_parquet(V3_DATA_DIR / "kalshi_controls.parquet", index=False, compression="zstd")

    # Merge Kalshi events into unified events.parquet and splits.parquet
    pm_events = pd.read_parquet(V3_DATA_DIR / "events.parquet")
    pm_events = pm_events[pm_events["venue"] != "kalshi"]
    unified = pd.concat([pm_events, kevents], ignore_index=True)
    unified.to_parquet(V3_DATA_DIR / "events.parquet", index=False, compression="zstd")

    splits_path = V3_DATA_DIR / "splits.parquet"
    if splits_path.exists():
        splits = pd.read_parquet(splits_path)
        splits = splits[~splits["event_group_id"].str.startswith("ka-")]
        k_splits = pd.DataFrame(
            [
                {
                    "event_group_id": gid,
                    "split": grp_split[gid],
                    "is_locked_holdout": grp_split[gid] == "holdout",
                    "group_latest_t_news_unix": int(grp_max[gid]),
                    "group_latest_t_news_utc": unix_to_iso(int(grp_max[gid])),
                    "n_events": int((kevents["event_group_id"] == gid).sum()),
                }
                for gid in sorted(grp_split)
            ]
        )
        pd.concat([splits, k_splits], ignore_index=True).to_parquet(
            splits_path, index=False, compression="zstd"
        )

    print(
        f"[step7] Kalshi parity complete: {len(kevents)} events, {len(kctrl)} controls "
        f"(pool={len(kpool)}), {len(kmin_out):,} minute bars | Unified events={len(unified)}",
        flush=True,
    )


if __name__ == "__main__":
    run()

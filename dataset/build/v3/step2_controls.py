"""Step 2: Build fixed chronological group splits, >=10 matched negative controls per event,
and within-market placebo timestamps.
"""

from __future__ import annotations

from collections import defaultdict
import hashlib

import numpy as np
import pandas as pd

from .config import (
    TRAIN_END_UNIX,
    V2_CATEGORY_MAP,
    V2_DATA_DIR,
    V3_CACHE_DIR,
    V3_DATA_DIR,
    VAL_END_UNIX,
    duration_band,
    volume_band,
)
from .http_utils import parse_iso_unix, unix_to_iso


def assign_splits(events: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Assign train / validation / locked holdout strictly by event_group_id latest t_news_unix."""
    grp_max = events.groupby("event_group_id")["t_news_unix"].max()

    def split_for(ts: int) -> str:
        if ts < TRAIN_END_UNIX:
            return "train"
        if ts < VAL_END_UNIX:
            return "validation"
        return "holdout"

    grp_split = grp_max.map(split_for).to_dict()
    events = events.copy()
    events["split"] = events["event_group_id"].map(grp_split)

    splits_df = pd.DataFrame(
        [
            {
                "event_group_id": gid,
                "split": grp_split[gid],
                "is_locked_holdout": grp_split[gid] == "holdout",
                "group_latest_t_news_unix": int(grp_max[gid]),
                "group_latest_t_news_utc": unix_to_iso(int(grp_max[gid])),
                "n_events": int((events["event_group_id"] == gid).sum()),
            }
            for gid in sorted(grp_split)
        ]
    )
    return events, splits_df


def load_control_pool(labelled_cids: set[str]) -> pd.DataFrame:
    """Assemble unlabelled resolved control market pool from Gamma universe + v2 twins/placebos."""
    pool_rows: dict[str, dict] = {}

    # 1. Gamma universe from Step 1
    gpath = V3_CACHE_DIR / "gamma_universe.parquet"
    if gpath.exists():
        gdf = pd.read_parquet(gpath)
        for _, r in gdf.iterrows():
            cid = str(r["condition_id"]).lower()
            if cid in labelled_cids or cid in pool_rows:
                continue
            created = int(r["created_unix"]) if pd.notna(r["created_unix"]) else int(r["resolved_unix"]) - 14 * 86400
            resolved = int(r["resolved_unix"])
            dur_days = max(0.0, (resolved - created) / 86400.0)
            vol = float(r["volume_usdc"])
            pool_rows[cid] = {
                "control_condition_id": cid,
                "control_event_group_id": str(r["event_group_id"]),
                "control_slug": str(r["market_slug"]),
                "category": str(r["category"]),
                "volume_usdc": vol,
                "volume_band": volume_band(vol),
                "duration_days": round(dur_days, 2),
                "duration_band": duration_band(dur_days),
                "created_unix": created,
                "resolved_unix": resolved,
                "yes_won": int(r["yes_won"]),
                "resolution": str(r["resolution"]),
                "yes_token": str(r["yes_token"]),
                "no_token": str(r["no_token"]),
                "pool_source": "gamma_v3",
            }

    # 2. v2 twin_markets.parquet and placebo_markets.parquet
    for fname, cid_col, cat_col, open_col, close_col, out_col, slug_col, src_label in [
        (
            "twin_markets.parquet",
            "twin_condition_id",
            "category_refined",
            "twin_opens_utc",
            "twin_close_utc",
            "twin_outcome",
            "twin_slug",
            "v2_twin",
        ),
        (
            "placebo_markets.parquet",
            "placebo_condition_id",
            "placebo_category",
            "placebo_opens_utc",
            "placebo_close_utc",
            "placebo_outcome",
            "placebo_slug",
            "v2_placebo",
        ),
    ]:
        fpath = V2_DATA_DIR / fname
        if not fpath.exists():
            continue
        df = pd.read_parquet(fpath)
        for _, r in df.iterrows():
            cid = str(r.get(cid_col) or "").lower()
            if not cid or cid in labelled_cids or cid in pool_rows:
                continue
            out = str(r.get(out_col) or "")
            if out not in ("Yes", "No"):
                continue
            created = parse_iso_unix(r.get(open_col)) or 1735689600
            resolved = parse_iso_unix(r.get(close_col)) or (created + 14 * 86400)
            dur_days = max(0.0, (resolved - created) / 86400.0)
            vol = float(r.get("twin_volume_usdc") or r.get("placebo_volume_usdc") or r.get("volume_gamma_usdc") or 50000.0)
            raw_cat = str(r.get(cat_col) or "other").lower()
            cat = V2_CATEGORY_MAP.get(raw_cat, raw_cat if raw_cat in set(V2_CATEGORY_MAP.values()) else "other")
            pool_rows[cid] = {
                "control_condition_id": cid,
                "control_event_group_id": f"ctrl-{cid[:12]}",
                "control_slug": str(r.get(slug_col) or ""),
                "category": cat,
                "volume_usdc": vol,
                "volume_band": volume_band(vol),
                "duration_days": round(dur_days, 2),
                "duration_band": duration_band(dur_days),
                "created_unix": created,
                "resolved_unix": resolved,
                "yes_won": 1 if out == "Yes" else 0,
                "resolution": "YES" if out == "Yes" else "NO",
                "yes_token": "",
                "no_token": "",
                "pool_source": src_label,
            }

    return pd.DataFrame(list(pool_rows.values()))


def build_matched_controls(events: pd.DataFrame, pool: pd.DataFrame, k: int = 10) -> pd.DataFrame:
    """Match >= k negative control markets per labelled event on (category, volume_band, duration_band)."""
    idx_exact = defaultdict(list)
    idx_cat_vol = defaultdict(list)
    idx_cat = defaultdict(list)
    idx_vol_dur = defaultdict(list)
    all_records = pool.to_dict("records")

    for i, r in enumerate(all_records):
        idx_exact[(r["category"], r["volume_band"], r["duration_band"])].append(i)
        idx_cat_vol[(r["category"], r["volume_band"])].append(i)
        idx_cat[r["category"]].append(i)
        idx_vol_dur[(r["volume_band"], r["duration_band"])].append(i)

    def deterministic_order(event_id: str, indices: list[int]) -> list[int]:
        seed = int(hashlib.sha256(event_id.encode()).hexdigest()[:8], 16)
        return sorted(indices, key=lambda idx: (idx * 2654435761 ^ seed) & 0xFFFFFFFF)

    rows = []
    for _, ev in events.iterrows():
        eid = ev["event_id"]
        cat = ev["category"]
        vb = ev["volume_band"]
        db = ev["duration_band"]
        chosen: list[tuple[int, str]] = []
        chosen_set: set[int] = set()

        tiers = [
            (idx_exact[(cat, vb, db)], "exact_cat_vol_dur"),
            (idx_cat_vol[(cat, vb)], "relaxed_cat_vol"),
            (idx_cat[cat], "relaxed_cat_only"),
            (idx_vol_dur[(vb, db)], "relaxed_vol_dur"),
            (list(range(len(all_records))), "fallback_global"),
        ]
        for bucket, match_level in tiers:
            if len(chosen) >= k:
                break
            for idx in deterministic_order(eid, bucket):
                if idx not in chosen_set:
                    chosen_set.add(idx)
                    chosen.append((idx, match_level))
                    if len(chosen) >= k:
                        break

        for rank, (idx, match_level) in enumerate(chosen, start=1):
            c = all_records[idx]
            rows.append(
                {
                    "event_id": eid,
                    "labelled_condition_id": ev["condition_id"],
                    "labelled_split": ev["split"],
                    "labelled_tier": ev["label_tier"],
                    "control_rank": rank,
                    "control_condition_id": c["control_condition_id"],
                    "control_event_group_id": c["control_event_group_id"],
                    "control_slug": c["control_slug"],
                    "category": c["category"],
                    "volume_usdc": c["volume_usdc"],
                    "volume_band": c["volume_band"],
                    "duration_band": c["duration_band"],
                    "control_yes_won": c["yes_won"],
                    "control_resolution": c["resolution"],
                    "control_created_unix": c["created_unix"],
                    "control_resolved_unix": c["resolved_unix"],
                    "match_level": match_level,
                    "pool_source": c["pool_source"],
                    "public_at_utc": unix_to_iso(c["resolved_unix"]),
                }
            )

    return pd.DataFrame(rows)


def build_placebo_timestamps(events: pd.DataFrame) -> pd.DataFrame:
    """Create within-market placebo cutoff timestamps strictly before t_news_utc."""
    offsets_hours = (24, 48, 72, 168)
    rows = []
    for _, ev in events.iterrows():
        t_news = int(ev["t_news_unix"])
        created = int(ev["created_unix"]) if pd.notna(ev["created_unix"]) else (t_news - 14 * 86400)
        for h in offsets_hours:
            p_ts = t_news - h * 3600
            if p_ts <= created + 3600:
                continue
            p_ts = (p_ts // 60) * 60
            rows.append(
                {
                    "placebo_id": f"{ev['event_id']}-m{h}h",
                    "event_id": ev["event_id"],
                    "condition_id": ev["condition_id"],
                    "split": ev["split"],
                    "label_tier": ev["label_tier"],
                    "category": ev["category"],
                    "offset_hours": h,
                    "placebo_t_unix": p_ts,
                    "placebo_t_utc": unix_to_iso(p_ts),
                    "t_news_unix": t_news,
                    "public_at_utc": unix_to_iso(p_ts),
                }
            )
    return pd.DataFrame(rows)


def run() -> None:
    events = pd.read_parquet(V3_DATA_DIR / "events.parquet")
    events, splits_df = assign_splits(events)
    events.to_parquet(V3_DATA_DIR / "events.parquet", index=False, compression="zstd")
    splits_df.to_parquet(V3_DATA_DIR / "splits.parquet", index=False, compression="zstd")

    pm_events = events[events["venue"] == "polymarket"].copy()
    pool = load_control_pool(set(pm_events["condition_id"].dropna().str.lower()))
    controls = build_matched_controls(pm_events, pool, k=10)
    controls.to_parquet(V3_DATA_DIR / "controls.parquet", index=False, compression="zstd")

    placebos = build_placebo_timestamps(pm_events)
    placebos.to_parquet(V3_DATA_DIR / "placebo_timestamps.parquet", index=False, compression="zstd")

    print(
        f"[step2] Splits: {events['split'].value_counts().to_dict()} | "
        f"Groups: {len(splits_df)} | Controls: {len(controls)} "
        f"(min/event={controls.groupby('event_id').size().min()}) | "
        f"Placebos: {len(placebos)}",
        flush=True,
    )


if __name__ == "__main__":
    run()

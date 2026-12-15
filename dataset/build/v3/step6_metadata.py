"""Step 6: Build versioned market metadata history (metadata_history.parquet).

Combines v2 frozen Gamma snapshot versions with fresh v3 Gamma API versions,
recording every version of market title/question, description, end_date, and
resolution rules along with `version_live_at_utc` (`public_at_utc`) and `content_hash`.
"""

from __future__ import annotations

import hashlib

import pandas as pd

from .config import V2_CATEGORY_MAP, V2_DATA_DIR, V3_CACHE_DIR, V3_DATA_DIR
from .http_utils import load_withheld_name_hashes, parse_iso_unix, scrub_withheld_names, unix_to_iso


def content_hash(question: str, description: str, end_date: str, rules: str) -> str:
    payload = f"{question}||{description}||{end_date}||{rules}".encode()
    return hashlib.sha256(payload).hexdigest()[:16]


def run() -> None:
    name_hashes = load_withheld_name_hashes()
    events = pd.read_parquet(V3_DATA_DIR / "events.parquet")
    target_cids = set(events[events["venue"] == "polymarket"]["condition_id"].str.lower())

    raw_versions: list[dict] = []

    # 1. v2 frozen snapshot version (at created_utc)
    v2_m = pd.read_parquet(V2_DATA_DIR / "markets.parquet")
    v2_c = pd.read_parquet(V2_DATA_DIR / "cases.parquet")[["case_id", "category"]]
    v2_m = v2_m.merge(v2_c, on="case_id", how="left").drop_duplicates(subset=["condition_id"], keep="first")

    for _, r in v2_m.iterrows():
        cid = str(r["condition_id"]).lower()
        if cid not in target_cids:
            continue
        live_ts = parse_iso_unix(r.get("created_utc")) or parse_iso_unix(r.get("t_news_precise_utc")) or 1735689600
        end_ts = parse_iso_unix(r.get("deadline_utc"))
        q = scrub_withheld_names(str(r.get("question") or ""), name_hashes) or ""
        end_s = unix_to_iso(end_ts) or ""
        cat = V2_CATEGORY_MAP.get(str(r.get("category") or "other"), "other")
        raw_versions.append(
            {
                "condition_id": cid,
                "version_live_at_unix": live_ts,
                "version_live_at_utc": unix_to_iso(live_ts),
                "question": q,
                "description": "",
                "end_date_unix": end_ts,
                "end_date_utc": end_s,
                "resolution_rules": "",
                "category": cat,
                "content_hash": content_hash(q, "", end_s, ""),
                "source": "pmit_v2_gamma_snapshot",
                "public_at_utc": unix_to_iso(live_ts),
            }
        )

    # 2. v3 live Gamma API snapshot version (at created_unix and updated_unix when distinct)
    gpath = V3_CACHE_DIR / "gamma_universe.parquet"
    if gpath.exists():
        gdf = pd.read_parquet(gpath)
        for _, r in gdf.iterrows():
            cid = str(r["condition_id"]).lower()
            if cid not in target_cids:
                continue
            q = scrub_withheld_names(str(r.get("question") or ""), name_hashes) or ""
            desc = scrub_withheld_names(str(r.get("description") or ""), name_hashes) or ""
            rules = str(r.get("resolution_source") or "")
            end_ts = int(r["end_date_unix"]) if pd.notna(r.get("end_date_unix")) else None
            end_s = unix_to_iso(end_ts) or ""
            cat = str(r.get("category") or "other")
            ch = content_hash(q, desc, end_s, rules)
            c_ts = int(r["created_unix"]) if pd.notna(r.get("created_unix")) else int(r["resolved_unix"]) - 14 * 86400
            u_ts = int(r["updated_unix"]) if pd.notna(r.get("updated_unix")) else None
            raw_versions.append(
                {
                    "condition_id": cid,
                    "version_live_at_unix": c_ts,
                    "version_live_at_utc": unix_to_iso(c_ts),
                    "question": q,
                    "description": desc,
                    "end_date_unix": end_ts,
                    "end_date_utc": end_s,
                    "resolution_rules": rules,
                    "category": cat,
                    "content_hash": ch,
                    "source": "gamma_api_v3_created",
                    "public_at_utc": unix_to_iso(c_ts),
                }
            )
            if u_ts is not None and u_ts > c_ts + 3600:
                raw_versions.append(
                    {
                        "condition_id": cid,
                        "version_live_at_unix": u_ts,
                        "version_live_at_utc": unix_to_iso(u_ts),
                        "question": q,
                        "description": desc,
                        "end_date_unix": end_ts,
                        "end_date_utc": end_s,
                        "resolution_rules": rules,
                        "category": cat,
                        "content_hash": ch,
                        "source": "gamma_api_v3_updated",
                        "public_at_utc": unix_to_iso(u_ts),
                    }
                )

    df = pd.DataFrame(raw_versions)
    df = (
        df.sort_values(["condition_id", "version_live_at_unix", "source"])
        .drop_duplicates(subset=["condition_id", "content_hash", "version_live_at_unix"], keep="first")
        .reset_index(drop=True)
    )
    df["version_seq"] = df.groupby("condition_id").cumcount() + 1
    df.to_parquet(V3_DATA_DIR / "metadata_history.parquet", index=False, compression="zstd")
    print(
        f"[step6] Wrote metadata_history.parquet: {len(df):,} versions across "
        f"{df['condition_id'].nunique():,} markets",
        flush=True,
    )


if __name__ == "__main__":
    run()

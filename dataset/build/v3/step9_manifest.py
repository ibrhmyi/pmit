"""Step 9: Verify zero withheld personal names, generate MANIFEST.json and dataset/v3/README.md."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

import pandas as pd
import pyarrow.parquet as pq

from .config import V3_BENCH_DIR, V3_DATA_DIR, V3_ROOT
from .http_utils import load_withheld_name_hashes


def check_withheld_names() -> list[tuple[str, str, str]]:
    hashes = load_withheld_name_hashes()
    hits = []
    if not hashes:
        return hits
    for p in sorted(V3_DATA_DIR.glob("*.parquet")):
        sch = pq.read_schema(p)
        cols = [
            c.name
            for c in sch
            if str(c.type) in ("string", "large_string") and not re.search(r"(url|hash|tx|token|id)$", c.name)
        ]
        if not cols:
            continue
        df = pq.read_table(p, columns=cols).to_pandas()
        for c in cols:
            for v in df[c].dropna().unique():
                s = str(v)
                if s.startswith(("http://", "https://")):
                    continue
                words = re.findall(r"[a-z0-9']+", s.lower().replace("-", " ").replace("_", " "))
                for n in (1, 2, 3):
                    for i in range(len(words) - n + 1):
                        phrase = " ".join(words[i : i + n])
                        if hashlib.sha256(phrase.encode()).hexdigest() in hashes:
                            hits.append((p.name, c, phrase))
    return hits


def build_manifest() -> dict:
    files = []
    for base in (V3_DATA_DIR, V3_BENCH_DIR):
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if p.is_file() and p.suffix in (".parquet", ".json"):
                rel = str(p.relative_to(V3_ROOT))
                h = hashlib.sha256(p.read_bytes()).hexdigest()
                files.append({"path": rel, "bytes": p.stat().st_size, "sha256": h})
    manifest = {
        "version": "3.0.0",
        "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "n_files": len(files),
        "total_bytes": sum(f["bytes"] for f in files),
        "files": files,
    }
    (V3_ROOT / "MANIFEST.json").write_text(json.dumps(manifest, indent=2))
    return manifest


def build_readme() -> None:
    events = pd.read_parquet(V3_DATA_DIR / "events.parquet")
    controls = pd.read_parquet(V3_DATA_DIR / "controls.parquet")
    placebos = pd.read_parquet(V3_DATA_DIR / "placebo_timestamps.parquet")
    splits = pd.read_parquet(V3_DATA_DIR / "splits.parquet")
    ftx = pd.read_parquet(V3_DATA_DIR / "wallet_first_tx.parquet")
    fund = pd.read_parquet(V3_DATA_DIR / "wallet_funding.parquet")
    clust = pd.read_parquet(V3_DATA_DIR / "wallet_clusters.parquet")
    wh = pd.read_parquet(V3_DATA_DIR / "wallet_history_pit.parquet")
    meta = pd.read_parquet(V3_DATA_DIR / "metadata_history.parquet")
    ke = pd.read_parquet(V3_DATA_DIR / "kalshi_events.parquet")
    kc = pd.read_parquet(V3_DATA_DIR / "kalshi_controls.parquet")
    kmin = pd.read_parquet(V3_DATA_DIR / "kalshi_market_minutes.parquet")

    bench_path = V3_BENCH_DIR / "validation_results.json"
    bench = json.loads(bench_path.read_text()) if bench_path.exists() else {}

    tier_counts = events["label_tier"].value_counts().to_dict()
    cat_counts = events["category"].value_counts().to_dict()
    split_counts = events["split"].value_counts().to_dict()
    geo_count = int((events["category"] == "geopolitics").sum())
    ta_cases = int(events[events["label_tier"] == "tier_a"]["source_case_id"].nunique())
    tb_cases = int(events[events["label_tier"] == "tier_b"]["source_case_id"].nunique())
    tc_groups = int(events[events["label_tier"] == "tier_c"]["event_group_id"].nunique())
    sourced_rows = int((events["t_news_is_inferred"] == False).sum())
    inferred_rows = int((events["t_news_is_inferred"] == True).sum())
    sourced_min = int(((events["t_news_is_inferred"] == False) & (events["t_news_precision"] == "minute")).sum())
    arch_ver = int(events["archive_verified"].sum()) if "archive_verified" in events.columns else 0

    lines = [
        "# PMIT v3.0.0 — Point-in-Time Insider Direction Dataset",
        "",
        "PMIT v3 is a point-in-time training and evaluation dataset for predicting **pre-news informed direction (YES vs NO)** on **Polymarket** and **Kalshi**.",
        "",
        "## Scale & Provenance Summary",
        "",
        f"- **Market-level rows in `events.parquet`:** `{len(events):,}` (Polymarket: `{(events['venue']=='polymarket').sum():,}`, Kalshi: `{len(ke):,}`)",
        f"- **Distinct external cases vs statistical groups:** `tier_a` = `{ta_cases}` confirmed cases (`{tier_counts.get('tier_a', 0):,}` market rows); `tier_b` = `{tb_cases}` sourced allegation cases (`{tier_counts.get('tier_b', 0):,}` market rows); `tier_c` = `{tc_groups}` statistical event groups with no external case (`{tier_counts.get('tier_c', 0):,}` market rows). Tiers are never merged.",
        f"- **Timestamp provenance (`t_news_utc`):** `{sourced_rows:,}` rows have externally sourced timestamps (`t_news_is_inferred=False`, of which `{sourced_min:,}` have `minute` precision and `{arch_ver:,}` have CDX-verified HTTP 200 Wayback Machine snapshots); `{inferred_rows:,}` rows remain inferred (`t_news_is_inferred=True`: `inferred_close_minus_1h` or `inferred_repricing_minute`).",
        f"- **Geopolitics market rows:** `{geo_count:,}`",
        f"- **Fixed chronological group splits (`{len(splits):,}` isolated `event_group_id`s):** `train` = `{split_counts.get('train', 0):,}` (`< 2026-05-01`), `validation` = `{split_counts.get('validation', 0):,}` (`2026-05-01..2026-08-31`), `holdout` (locked) = `{split_counts.get('holdout', 0):,}` (`>= 2026-09-01`)",
        f"- **Negative controls:** `{len(controls):,}` matched Polymarket controls (`>= 10` per labelled market row) + `{len(placebos):,}` within-market placebo timestamps + `{len(kc):,}` matched Kalshi controls",
        f"- **Wallet funding graph (Polygon PoS via Etherscan API v2):** `{len(ftx):,}` wallets covered (out of full tape's unique wallets), `{len(fund):,}` USDC/USDC.e transfers with exchange/bridge/contract tags, `{len(clust):,}` funding cluster memberships",
        f"- **Point-in-time wallet history:** `{len(wh):,}` `(wallet, condition_id)` pre-news snapshots",
        f"- **Metadata history:** `{len(meta):,}` versioned market metadata rows",
        f"- **Kalshi parity:** `{len(ke):,}` labelled market rows (`{int(ke['source_case_id'].nunique())}` cases), `{len(kc):,}` matched controls, `{len(kmin):,}` public 1-minute bars (zero trader IDs)",
        "",
        "## Timestamp & Source Provenance by Tier",
        "",
        "| Tier | Market Rows | Distinct Cases / Groups | External Non-Platform URL | Sourced `t_news_utc` | Inferred `t_news_utc` | `t_news_precision` Breakdown |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for tier in ("tier_a", "tier_b", "tier_c"):
        g = events[events["label_tier"] == tier]
        n_distinct = (
            f"{int(g['source_case_id'].nunique())} cases"
            if tier != "tier_c"
            else f"{int(g['event_group_id'].nunique())} groups (0 cases)"
        )
        n_ext = int(g["source_url_is_external"].sum())
        n_src = int((g["t_news_is_inferred"] == False).sum())
        n_inf = int((g["t_news_is_inferred"] == True).sum())
        prec = ", ".join(f"{k}: {v}" for k, v in g["t_news_precision"].value_counts().items())
        lines.append(f"| `{tier}` | {len(g):,} | {n_distinct} | {n_ext:,} | {n_src:,} | {n_inf:,} | {prec} |")

    lines += [
        "",
        "## Market Rows by Category",
        "",
        "| Category | Market Rows |",
        "|---|---:|",
    ]
    for cat, cnt in sorted(cat_counts.items(), key=lambda x: -x[1]):
        lines.append(f"| `{cat}` | {cnt:,} |")

    if bench.get("sourced_cutoff", {}).get("models"):
        sc = bench["sourced_cutoff"]
        lines += [
            "",
            "## Validation Benchmark — Sourced Pre-News Cutoffs Only (Locked Holdout Untouched)",
            "",
            f"Trained on `{sc['n_train']}` and evaluated on `{sc['n_validation']}` Polymarket market rows with externally sourced `t_news_utc` (`t_news_is_inferred == False`), decision cutoff `6h` before `t_news_utc`:",
            "",
            "| Model | ROC AUC | Brier | BSS vs Market | Hit Rate | Pure Gross EV (pre-cost) | Net EV (after 2% spread) |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
        for mname, m in sc["models"].items():
            lines.append(
                f"| `{mname}` | {m['roc_auc']} | {m['brier_score']} | {m['brier_skill_vs_market']:+.4f} "
                f"| {m['hit_rate']} | {m['pure_gross_ev_before_costs']:+.4f} | {m['net_tradable_ev_after_2pct_spread']:+.4f} |"
            )

    if bench.get("inferred_cutoff", {}).get("models"):
        ic = bench["inferred_cutoff"]
        lines += [
            "",
            "### Inferred-Cutoff Subset (`tier_c`, `t_news_is_inferred == True`) — Leakage Caveat",
            "",
            f"> **Warning:** {ic['leakage_warning']} (`n={ic['n_validation']}` validation market rows).",
            "",
            "| Model | ROC AUC | Brier | BSS vs Market | Hit Rate | Pure Gross EV (pre-cost) | Net EV (after 2% spread) |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
        for mname, m in ic["models"].items():
            lines.append(
                f"| `{mname}` | {m['roc_auc']} | {m['brier_score']} | {m['brier_skill_vs_market']:+.4f} "
                f"| {m['hit_rate']} | {m['pure_gross_ev_before_costs']:+.4f} | {m['net_tradable_ev_after_2pct_spread']:+.4f} |"
            )

    lines += [
        "",
        "## Quick Start (Lazy Parquet Loader)",
        "",
        "```python",
        "from dataset.v3.loader import PMITv3Loader",
        "",
        "loader = PMITv3Loader()  # allow_holdout=False by default",
        "val_events = loader.load_events(split='validation', categories=['geopolitics'])",
        "cid = val_events['condition_id'].iloc[0]",
        "t_news = int(val_events['t_news_unix'].iloc[0])",
        "pre_fills = loader.load_market_fills(cid, as_of_timestamp=t_news, exclude_wash=True)",
        "```",
        "",
        "## Live Recorders & Licensed Historical L2 Note",
        "",
        "- `dataset/v3/tools/l2_recorder.py`: captures live L2 snapshots (`best_bid`, `best_ask`, `spread`, top-5 depth) from Polymarket CLOB WebSocket into partitioned Parquet under `dataset/v3/data/l2_snapshots/`.",
        "- `dataset/v3/tools/metadata_poller.py`: appends new Gamma metadata versions whenever market title, description, end date, or resolution rules change.",
        "- Historical L2 licensing: Pendulum Flow V3/V3.1 archives are **CC BY-NC 4.0** and are excluded from this CC-BY-4.0 release; PMXT V2 CC-BY-4.0 mirrors are documented in `SOURCE_SURVEY.md`.",
        "",
    ]
    (V3_ROOT / "README.md").write_text("\n".join(lines))


def run() -> None:
    hits = check_withheld_names()
    if hits:
        raise RuntimeError(f"Withheld personal names found in v3 tables: {hits[:10]}")
    build_readme()
    man = build_manifest()
    print(
        f"[step9] Zero withheld names verified | MANIFEST.json: {man['n_files']} files "
        f"({man['total_bytes'] / 1e6:.2f} MB)",
        flush=True,
    )


if __name__ == "__main__":
    run()

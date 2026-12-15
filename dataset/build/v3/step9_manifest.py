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

    lines = [
        "# PMIT v3.0.0 — Point-in-Time Insider Direction Dataset",
        "",
        "PMIT v3 is a point-in-time training and evaluation dataset for predicting **pre-news informed direction (YES vs NO)** on **Polymarket** and **Kalshi**.",
        "",
        "## Scale Summary",
        "",
        f"- **Total labelled information events:** `{len(events):,}` (Polymarket: `{(events['venue']=='polymarket').sum():,}`, Kalshi: `{len(ke):,}`)",
        f"- **Geopolitics events:** `{geo_count:,}` (target: `>= 300`)",
        f"- **Label tiers (never merged):** `tier_a` (confirmed charges/bans/sanctions) = `{tier_counts.get('tier_a', 0):,}`, `tier_b` (credible sourced allegations) = `{tier_counts.get('tier_b', 0):,}`, `tier_c` (statistical pre-news positions) = `{tier_counts.get('tier_c', 0):,}`",
        f"- **Fixed chronological group splits (`{len(splits):,}` isolated `event_group_id`s):** `train` = `{split_counts.get('train', 0):,}` (`< 2026-05-01`), `validation` = `{split_counts.get('validation', 0):,}` (`2026-05-01..2026-08-31`), `holdout` (locked) = `{split_counts.get('holdout', 0):,}` (`>= 2026-09-01`)",
        f"- **Negative controls:** `{len(controls):,}` matched Polymarket controls (`>= 10` per labelled event) + `{len(placebos):,}` within-market placebo timestamps + `{len(kc):,}` matched Kalshi controls",
        f"- **Wallet funding graph (Polygon PoS via Etherscan API v2):** `{len(ftx):,}` first-ever onchain transactions, `{len(fund):,}` USDC/USDC.e transfers with exchange/bridge/contract tags, `{len(clust):,}` funding cluster memberships",
        f"- **Point-in-time wallet history:** `{len(wh):,}` `(wallet, condition_id)` pre-news snapshots",
        f"- **Metadata history:** `{len(meta):,}` versioned market metadata rows",
        f"- **Kalshi parity:** `{len(ke):,}` labelled events, `{len(kc):,}` matched controls, `{len(kmin):,}` public 1-minute bars (zero trader IDs)",
        "",
        "## Counts by Category",
        "",
        "| Category | Events |",
        "|---|---:|",
    ]
    for cat, cnt in sorted(cat_counts.items(), key=lambda x: -x[1]):
        lines.append(f"| `{cat}` | {cnt:,} |")

    if bench.get("overall"):
        lines += [
            "",
            "## Validation Benchmark (Locked Holdout Untouched)",
            "",
            "| Model | ROC AUC | Brier | BSS vs Market | Hit Rate | Pure Gross EV (pre-cost) | Net EV (after 2% spread) |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
        for mname, m in bench["overall"].items():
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

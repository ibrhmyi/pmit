"""Automated integrity, schema, point-in-time, split-isolation, and scale tests for PMIT v3."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

import pandas as pd
import pyarrow.parquet as pq
import pytest

from dataset.v3.loader import HoldoutAccessError, PMITv3Loader

V3_ROOT = Path(__file__).resolve().parents[1] / "v3"
V3_DATA = V3_ROOT / "data"
V3_BENCH = V3_ROOT / "benchmarks" / "validation_results.json"
NAME_HASHES = Path(__file__).resolve().parent / "name_hashes.txt"


def test_scale_and_tier_separation():
    events = pd.read_parquet(V3_DATA / "events.parquet")
    assert len(events) > 0
    assert set(events["label_tier"].unique()) == {"tier_a", "tier_b", "tier_c"}
    assert events["label_tier"].notna().all()
    assert events["source_url"].notna().all() and (events["source_url"].str.len() > 0).all()
    assert events["archive_url"].notna().all() and (events["archive_url"].str.len() > 0).all()
    assert events["t_news_public_at_utc"].notna().all()
    assert events["t_news_is_inferred"].notna().all()
    assert events["source_url_is_external"].notna().all()
    assert "archive_verified" in events.columns and events["archive_verified"].notna().all()
    assert int(events["archive_verified"].sum()) >= 100

    # Inferred timestamps must NEVER be labelled as sourced minute-level news times
    kalshi_rows = events[events["t_news_method"] == "kalshi_close_minus_1h"]
    if not kalshi_rows.empty:
        assert (kalshi_rows["t_news_precision"] == "inferred_close_minus_1h").all()
        assert (kalshi_rows["t_news_is_inferred"] == True).all()

    repricing_rows = events[events["t_news_method"] == "repricing_onset_minute"]
    if not repricing_rows.empty:
        assert (repricing_rows["t_news_precision"] == "inferred_repricing_minute").all()
        assert (repricing_rows["t_news_is_inferred"] == True).all()
        assert (repricing_rows["source_url_is_external"] == False).all()

    gnews_day_rows = events[events["t_news_method"] == "gnews_rss_first_article_day"]
    if not gnews_day_rows.empty:
        assert (gnews_day_rows["t_news_precision"] == "day").all()
        assert (gnews_day_rows["t_news_is_inferred"] == False).all()
        assert gnews_day_rows["news_article_title"].notna().all()

    news_sourced = events[events["t_news_method"].str.startswith(("gnews_", "gdelt_"), na=False)]
    if not news_sourced.empty:
        assert (news_sourced["t_news_unix"] >= news_sourced["created_unix"]).all()
        assert (news_sourced["t_news_unix"] <= news_sourced["resolved_unix"] + 3600).all()

    sourced_rows = events[events["t_news_is_inferred"] == False]
    assert not sourced_rows.empty
    assert set(sourced_rows["t_news_method"].unique()).isdisjoint(
        {"kalshi_close_minus_1h", "repricing_onset_minute"}
    )


def test_fixed_group_splits_and_holdout_lock():
    events = pd.read_parquet(V3_DATA / "events.parquet")
    splits = pd.read_parquet(V3_DATA / "splits.parquet")

    # Every event_group_id must belong to exactly one split
    grp_n_splits = events.groupby("event_group_id")["split"].nunique()
    assert (grp_n_splits == 1).all(), "Related markets crossed split boundaries!"
    assert set(events["split"].unique()) == {"train", "validation", "holdout"}
    assert (splits[splits["split"] == "holdout"]["is_locked_holdout"] == True).all()

    # Loader must guard locked holdout by default
    loader = PMITv3Loader(data_dir=V3_DATA, allow_holdout=False)
    with pytest.raises(HoldoutAccessError):
        loader.load_events(split="holdout")
    default_ev = loader.load_events()
    assert "holdout" not in set(default_ev["split"].unique())


def test_negative_controls_and_placebos():
    events = pd.read_parquet(V3_DATA / "events.parquet")
    pm_events = events[events["venue"] == "polymarket"]
    controls = pd.read_parquet(V3_DATA / "controls.parquet")
    placebos = pd.read_parquet(V3_DATA / "placebo_timestamps.parquet")

    per_event = controls.groupby("event_id").size()
    assert len(per_event) == len(pm_events)
    assert int(per_event.min()) >= 10, f"Expected >=10 controls per event, got min {per_event.min()}"

    labelled_cids = set(pm_events["condition_id"].str.lower())
    control_cids = set(controls["control_condition_id"].str.lower())
    assert labelled_cids.isdisjoint(control_cids), "Labelled market leaked into negative controls!"

    assert not placebos.empty
    assert (placebos["placebo_t_unix"] < placebos["t_news_unix"]).all()

    # Controls and placebos must stay aligned with updated event splits and t_news_unix
    m_ct = controls.merge(
        pm_events[["condition_id", "split"]].rename(
            columns={"condition_id": "labelled_condition_id", "split": "ev_split"}
        ),
        on="labelled_condition_id",
        how="left",
    )
    assert (m_ct["labelled_split"] == m_ct["ev_split"]).all()

    m_pl = placebos.merge(
        pm_events[["condition_id", "t_news_unix", "split"]].rename(
            columns={"t_news_unix": "ev_t_news", "split": "ev_split"}
        ),
        on="condition_id",
        how="left",
    )
    assert (m_pl["placebo_t_unix"] < m_pl["ev_t_news"]).all()
    assert (m_pl["split"] == m_pl["ev_split"]).all()


def test_partitioned_trade_tape_and_wash_filter():
    loader = PMITv3Loader(data_dir=V3_DATA, allow_holdout=False)
    months = loader.list_fill_months()
    assert len(months) >= 3, f"Expected multiple monthly partitions, got {months}"

    markets = loader.list_fill_markets()
    assert len(markets) >= 100

    # Sample markets with fills and test strict point-in-time + wash filtering
    events = loader.load_events(split="validation", venue="polymarket")
    checked = 0
    for _, ev in events.iterrows():
        cid = ev["condition_id"]
        t_news = int(ev["t_news_unix"])
        pre = loader.load_market_fills(cid, as_of_timestamp=t_news, exclude_wash=False)
        if pre.empty:
            continue
        assert (pre["block_timestamp"] < t_news).all(), "Point-in-time violation in fill loader!"
        assert set(pre["representation"].unique()) == {"data_api_v2_taker_only"}
        assert "is_wash_flagged" in pre.columns and "is_self_trade" in pre.columns
        clean = loader.load_market_fills(cid, as_of_timestamp=t_news, exclude_wash=True)
        assert len(clean) <= len(pre)
        assert (clean["is_wash_flagged"] == False).all()
        checked += 1
        if checked >= 5:
            break
    assert checked >= 1


def test_wallet_funding_and_pit_history():
    ftx = pd.read_parquet(V3_DATA / "wallet_first_tx.parquet")
    fund = pd.read_parquet(V3_DATA / "wallet_funding.parquet")
    wh = pd.read_parquet(V3_DATA / "wallet_history_pit.parquet")

    assert len(ftx) >= 50
    assert ftx["wallet"].str.startswith("0x").all()
    assert len(fund) >= 100
    assert (fund["amount_usdc"] > 0).all()
    assert set(fund["direction"].unique()).issubset({"in", "out"})
    assert "counterparty_tag" in fund.columns and "counterparty_type" in fund.columns

    assert not wh.empty
    has_pm = wh["first_pm_trade_unix"].notna()
    if has_pm.any():
        assert (wh.loc[has_pm, "first_pm_trade_unix"] < wh.loc[has_pm, "as_of_timestamp"]).all()
    has_oc = wh["onchain_age_sec"].notna()
    if has_oc.any():
        assert (wh.loc[has_oc, "onchain_age_sec"] >= 0).all()


def test_metadata_kalshi_and_l2():
    meta = pd.read_parquet(V3_DATA / "metadata_history.parquet")
    assert len(meta) >= 500
    assert meta["version_live_at_utc"].notna().all()
    assert meta["content_hash"].notna().all()

    ke = pd.read_parquet(V3_DATA / "kalshi_events.parquet")
    kc = pd.read_parquet(V3_DATA / "kalshi_controls.parquet")
    kmin = pd.read_parquet(V3_DATA / "kalshi_market_minutes.parquet")
    assert len(ke) >= 40
    assert int(kc.groupby("event_id").size().min()) >= 10
    assert len(kmin) >= 10000
    # Kalshi must never contain trader/account ID columns
    trader_re = re.compile(r"(trader|account|user|member|owner|customer|kyc)", re.I)
    assert not [c for c in kmin.columns if trader_re.search(c)]

    loader = PMITv3Loader(data_dir=V3_DATA)
    l2 = loader.load_l2_snapshots()
    assert not l2.empty
    assert {"best_bid", "best_ask", "spread", "public_at_utc"}.issubset(set(l2.columns))


def test_benchmark_and_manifest_and_name_scrub():
    assert V3_BENCH.exists()
    bench = json.loads(V3_BENCH.read_text())
    assert bench["split_evaluated"] == "validation"
    assert bench["holdout_locked"] is True
    assert "sourced_cutoff" in bench and "inferred_cutoff" in bench
    assert "leakage_warning" in bench["inferred_cutoff"]
    assert "market_price_baseline" in bench["sourced_cutoff"]["models"]
    assert "logistic_regression_v3" in bench["sourced_cutoff"]["models"]
    assert "market_price_baseline" in bench["inferred_cutoff"]["models"]
    assert bench["validation_n_sourced_cutoff"] > 0
    assert bench["validation_n_inferred_cutoff"] > 0

    manifest = json.loads((V3_ROOT / "MANIFEST.json").read_text())
    assert manifest["version"] == "3.0.0"
    assert manifest["n_files"] >= 10
    # Verify SHA-256 of top-level core tables in MANIFEST.json
    checked = 0
    for entry in manifest["files"]:
        if entry["path"].startswith("data/fills/"):
            continue
        fp = V3_ROOT / entry["path"]
        assert fp.exists(), f"Missing manifest file {entry['path']}"
        assert hashlib.sha256(fp.read_bytes()).hexdigest() == entry["sha256"]
        checked += 1
    assert checked >= 10

    # Zero withheld personal names in top-level v3 Parquet tables
    hashes = {
        line.strip()
        for line in NAME_HASHES.read_text().splitlines()
        if re.fullmatch(r"[0-9a-f]{64}", line.strip())
    }
    hits = []
    for p in sorted(V3_DATA.glob("*.parquet")):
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
                        if hashlib.sha256(" ".join(words[i : i + n]).encode()).hexdigest() in hashes:
                            hits.append((p.name, c))
    assert not hits, f"Withheld personal names found: {hits[:5]}"

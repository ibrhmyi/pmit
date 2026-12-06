#!/usr/bin/env python3
"""Extract exact first case-market BUY trades for all labelled PMIT v2.0.0 wallets.

Uses the A34/A34.1 economic view (econ_side == 'BUY', plus any econ_excess_shares > 0
buy component) from fills_part001..003 (downloaded from Hugging Face ibrhmyi/pmit if
not cached locally), deduplicated by leg_id, and verifies exact timestamp agreement
with dataset/release/data/wallets.parquet.

Output: dataset/build/v2_1/d_moneygraph/first_case_buys.csv
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import urllib.request
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[3]
RELEASE_DATA = REPO_ROOT / "dataset" / "release" / "data"
MANIFEST_PATH = REPO_ROOT / "dataset" / "release" / "MANIFEST.json"

CASE_FILL_PARTS = [
    "fills_part001_case_hf_polymarket_v1.parquet",
    "fills_part002_case_hf_polymarket_v1.parquet",
    "fills_part003_case_data_api_v2.parquet",
]
HF_BASE_URL = "https://huggingface.co/datasets/ibrhmyi/pmit/resolve/main/data"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_fills(cache_dir: Path, verify_sha: bool = True) -> list[Path]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    expected_sha: dict[str, str] = {}
    if verify_sha and MANIFEST_PATH.exists():
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        for entry in manifest.get("files", []):
            p = entry.get("path", "")
            for fn in CASE_FILL_PARTS:
                if p.endswith(fn):
                    expected_sha[fn] = entry["sha256"]

    paths: list[Path] = []
    for fn in CASE_FILL_PARTS:
        dst = cache_dir / fn
        if not dst.exists():
            url = f"{HF_BASE_URL}/{fn}"
            print(f"Downloading {url} -> {dst}", flush=True)
            tmp = dst.with_suffix(".parquet.tmp")
            urllib.request.urlretrieve(url, tmp)
            os.replace(tmp, dst)
        if verify_sha and fn in expected_sha:
            got = sha256_file(dst)
            if got != expected_sha[fn]:
                raise RuntimeError(
                    f"SHA-256 mismatch for {dst}: got {got}, expected {expected_sha[fn]}"
                )
        paths.append(dst)
    return paths


def main() -> int:
    ap = argparse.ArgumentParser(description="Extract first case-market BUY trades for labelled wallets.")
    ap.add_argument("--fills-cache", default="/tmp/pmit_cache", help="Local cache dir for HF fills parquet parts")
    ap.add_argument("--out", default=str(HERE / "first_case_buys.csv"), help="Output CSV path")
    ap.add_argument("--skip-sha", action="store_true", help="Skip SHA-256 verification against MANIFEST.json")
    args = ap.parse_args()

    wallets = pd.read_parquet(RELEASE_DATA / "wallets.parquet")
    markets = pd.read_parquet(RELEASE_DATA / "markets.parquet")
    cases = pd.read_parquet(RELEASE_DATA / "cases.parquet")

    lbl = wallets[wallets["label_broad"] | wallets["label_standard"] | wallets["label_strict"]].copy()
    lbl = lbl.merge(cases[["case_id", "benchmark_group_id"]], on="case_id", how="left")
    lbl_addrs = sorted(lbl["wallet"].unique().tolist())
    lbl_keys = set(zip(lbl["wallet"], lbl["case_id"]))

    fill_paths = ensure_fills(Path(args.fills_cache), verify_sha=not args.skip_sha)
    cols = [
        "wallet",
        "condition_id",
        "tx_hash",
        "ts_unix",
        "ts_utc",
        "wallet_side",
        "usdc",
        "econ_side",
        "econ_size_usdc",
        "econ_excess_shares",
        "econ_excess_size_usdc",
        "leg_id",
    ]
    dfs = [
        pq.read_table(p, columns=cols, filters=[("wallet", "in", lbl_addrs)]).to_pandas()
        for p in fill_paths
    ]
    fills = pd.concat(dfs, ignore_index=True).drop_duplicates(subset=["leg_id"])

    mc = markets[["case_id", "condition_id"]].drop_duplicates()
    fm = fills.merge(mc, on="condition_id", how="inner")
    fm = fm[fm.apply(lambda r: (r["wallet"], r["case_id"]) in lbl_keys, axis=1)].copy()

    # A34 + A34.1 economic BUY legs: direct econ_side == 'BUY', plus any econ_excess_shares > 0 buy component
    direct_buys = fm[fm["econ_side"] == "BUY"].copy()
    direct_buys["buy_usdc"] = direct_buys["econ_size_usdc"].astype(float)

    excess_buys = fm[(fm["econ_side"] != "BUY") & (fm["econ_excess_shares"].fillna(0) > 0)].copy()
    excess_buys["buy_usdc"] = excess_buys["econ_excess_size_usdc"].astype(float)

    ebuys = pd.concat([direct_buys, excess_buys], ignore_index=True)
    ebuys = ebuys.sort_values(["wallet", "case_id", "ts_unix", "leg_id"], kind="mergesort")

    # Take provenance (condition_id, tx_hash) strictly from the exact first sorted leg
    first_row = ebuys.groupby(["wallet", "case_id"], as_index=False).first()
    first_ts_legs = ebuys.merge(
        first_row[["wallet", "case_id", "ts_unix"]],
        on=["wallet", "case_id", "ts_unix"],
        how="inner",
    )

    agg_size = (
        first_ts_legs.groupby(["wallet", "case_id"], as_index=False)
        .agg(
            first_case_buy_n_legs=("buy_usdc", "size"),
            first_case_bet_usdc=("buy_usdc", "sum"),
        )
    )

    first_meta = first_row[["wallet", "case_id", "ts_unix", "ts_utc", "condition_id", "tx_hash"]].rename(
        columns={
            "ts_unix": "first_case_buy_ts_unix",
            "ts_utc": "first_case_buy_utc",
            "condition_id": "first_case_buy_condition_id",
            "tx_hash": "first_case_buy_tx_hash",
        }
    )
    first_meta["first_case_buy_tx_hash"] = first_meta["first_case_buy_tx_hash"].fillna("")
    agg = first_meta.merge(agg_size, on=["wallet", "case_id"], how="inner")

    out = lbl[
        [
            "wallet",
            "case_id",
            "benchmark_group_id",
            "label_strict",
            "label_standard",
            "label_broad",
            "first_case_fill_utc",
            "case_buy_usdc",
        ]
    ].merge(agg, on=["wallet", "case_id"], how="left")

    missing = int(out["first_case_buy_utc"].isna().sum())
    if missing != 0:
        raise RuntimeError(f"Expected 0 missing first case buys, got {missing}")
    mismatched_ts = int((out["first_case_fill_utc"] != out["first_case_buy_utc"]).sum())
    if mismatched_ts != 0:
        raise RuntimeError(
            f"Timestamp mismatch between wallets.first_case_fill_utc and fills first econ BUY: {mismatched_ts}"
        )

    out["first_case_buy_utc"] = out["first_case_buy_utc"].dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    out["first_case_bet_usdc"] = out["first_case_bet_usdc"].round(6)
    out["case_buy_usdc_total"] = out["case_buy_usdc"].round(6)
    out = out[
        [
            "wallet",
            "case_id",
            "benchmark_group_id",
            "label_strict",
            "label_standard",
            "label_broad",
            "first_case_buy_utc",
            "first_case_buy_ts_unix",
            "first_case_buy_condition_id",
            "first_case_buy_n_legs",
            "first_case_bet_usdc",
            "first_case_buy_tx_hash",
            "case_buy_usdc_total",
        ]
    ].sort_values(["case_id", "wallet"], kind="mergesort")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(out_path, index=False, lineterminator="\n")
    print(
        f"Wrote {len(out)} rows ({out['wallet'].nunique()} distinct wallets, "
        f"{out['benchmark_group_id'].nunique()} case groups) to {out_path}"
    )
    print(
        f"  first_case_buy_utc range: {out['first_case_buy_utc'].min()} .. {out['first_case_buy_utc'].max()}"
    )
    print(
        f"  first_case_bet_usdc median=${out['first_case_bet_usdc'].median():,.2f}, "
        f"mean=${out['first_case_bet_usdc'].mean():,.2f}, max=${out['first_case_bet_usdc'].max():,.2f}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Automated integrity, schema, privacy, and consistency checks for workstream 1d outputs."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[3]
RELEASE_DATA = REPO_ROOT / "dataset" / "release" / "data"
NAME_HASHES_PATH = REPO_ROOT / "dataset" / "tests" / "name_hashes.txt"


def main() -> int:
    wallets = pd.read_parquet(RELEASE_DATA / "wallets.parquet")
    episodes = pd.read_parquet(RELEASE_DATA / "episodes.parquet")
    edges = pd.read_parquet(RELEASE_DATA / "edges.parquet")

    any_lbl = wallets["label_broad"] | wallets["label_standard"] | wallets["label_strict"]
    lbl_wallets = set(wallets.loc[any_lbl, "wallet"])
    l4_all = set(wallets.loc[wallets["label_tier"] == "L4_cluster_member", "wallet"])
    alleged = set(episodes.loc[episodes["is_alleged_position"] == True, "wallet"])  # noqa: E712
    flagged_set = lbl_wallets | l4_all | alleged

    fb = pd.read_csv(HERE / "first_case_buys.csv")
    fe = pd.read_csv(HERE / "funding_edges.csv")
    wf = pd.read_csv(HERE / "wallet_funding.csv")
    cl = pd.read_csv(HERE / "claimed_links_checked.csv")
    cx = pd.read_csv(HERE / "contradictions_v21.csv")
    cov = json.loads((HERE / "coverage.json").read_text(encoding="utf-8"))

    # 1. Scope & primary key checks
    assert len(flagged_set) == 170, f"Expected 170 flagged wallets, got {len(flagged_set)}"
    assert len(fb) == 153, f"Expected 153 rows in first_case_buys.csv, got {len(fb)}"
    assert len(wf) == 153, f"Expected 153 rows in wallet_funding.csv, got {len(wf)}"
    assert wf[["wallet", "case_id"]].drop_duplicates().shape[0] == 153, "Duplicate (wallet, case_id) in wallet_funding.csv"
    assert set(wf["wallet"]) == lbl_wallets, "wallet_funding.csv wallet set mismatch"

    # 2. Strict no-third-party-expansion check on funding_edges.csv
    assert len(fe) > 0, "funding_edges.csv is empty"
    for col in ("wallet_from", "wallet_to"):
        bad = set(fe[col]) - flagged_set
        assert not bad, f"Unflagged address in funding_edges.{col}: {bad}"
    assert (fe["wallet_from"] != fe["wallet_to"]).all(), "Self-transfer in funding_edges.csv"
    assert set(fe["token"]).issubset({"USDC", "USDC.e", "POL"}), f"Unexpected token in funding_edges: {set(fe['token'])}"

    # 3. wallet_funding.csv invariants
    found = wf[wf["coverage_status"] == "covered_found"]
    not_found = wf[wf["coverage_status"] != "covered_found"]
    assert len(found) + len(not_found) == 153
    assert found["hours_funding_to_first_trade"].notna().all()
    assert (found["hours_funding_to_first_trade"] > 0).all(), "Non-positive hours_funding_to_first_trade"
    assert (found["bet_share_of_deposit"] > 0).all() and (found["bet_share_of_deposit"] <= 1.0).all(), (
        "bet_share_of_deposit out of (0, 1]"
    )
    assert not_found["hours_funding_to_first_trade"].isna().all()
    assert not_found["bet_share_of_deposit"].isna().all()
    assert "wallet_from" not in wf.columns, "wallet_funding.csv must not expose unflagged sender addresses"

    # 4. Claimed links & contradictions consistency
    expected_touch = edges[edges["src"].isin(flagged_set) | edges["dst"].isin(flagged_set)]
    assert len(cl) == len(expected_touch), f"claimed_links_checked rows {len(cl)} != {len(expected_touch)}"
    assert set(cl["status"]).issubset({"confirmed", "not_found", "contradicted"})
    n_contra = int((cl["status"] == "contradicted").sum())
    assert len(cx) == n_contra, f"contradictions_v21 rows {len(cx)} != contradicted count {n_contra}"

    # 5. coverage.json consistency
    assert cov["block_range"]["n_skipped_ranges"] == 0
    assert cov["scope"]["flagged_wallets_distinct"] == 170
    assert cov["scope"]["labelled_wallet_case_rows"] == 153
    assert cov["funding_edges_summary"]["n_edges"] == len(fe)
    assert cov["wallet_funding_summary"]["all_labelled"]["n_funding_found"] == len(found)

    # 6. Personal-name hash scrub across all text/CSV/JSON files in this folder
    if NAME_HASHES_PATH.exists():
        banned_hashes = {
            ln.strip().lower()
            for ln in NAME_HASHES_PATH.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.strip().startswith("#")
        }
        token_re = re.compile(r"[a-zA-Z]{3,}")
        for p in sorted(HERE.iterdir()):
            if p.is_file() and p.suffix in {".csv", ".json", ".md", ".py"}:
                txt = p.read_text(encoding="utf-8", errors="ignore")
                for tok in set(token_re.findall(txt)):
                    h = hashlib.sha256(tok.lower().encode("utf-8")).hexdigest()
                    assert h not in banned_hashes, f"Banned personal-name hash matched in {p.name}"

    print("ALL WORKSTREAM 1d INTEGRITY CHECKS PASSED.")
    print(f"  flagged wallets : {len(flagged_set)}")
    print(f"  funding_edges   : {len(fe)} rows")
    print(f"  wallet_funding  : {len(wf)} rows ({len(found)} covered_found, {len(not_found)} other)")
    print(f"  claimed_links   : {len(cl)} rows ({cl['status'].value_counts().to_dict()})")
    print(f"  contradictions  : {len(cx)} rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

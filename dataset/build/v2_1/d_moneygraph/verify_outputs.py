#!/usr/bin/env python3
"""Automated integrity, schema, privacy, and mathematical checks for workstream 1d outputs."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[3]
RELEASE_DATA = REPO_ROOT / "dataset" / "release" / "data"
NAME_HASHES_PATH = REPO_ROOT / "dataset" / "tests" / "name_hashes.txt"

REQUIRED_FE_COLS = {
    "wallet_from",
    "wallet_to",
    "tx_hash",
    "block_number",
    "log_index",
    "block_time_utc",
    "token",
    "amount",
    "is_direct_funder",
    "claimed_edge_id",
    "claimed_edge_status",
}
REQUIRED_WF_COLS = {
    "wallet",
    "case_id",
    "benchmark_group_id",
    "label_strict",
    "label_standard",
    "label_broad",
    "first_case_buy_utc",
    "first_case_bet_usdc",
    "first_funding_utc",
    "first_funding_amount_usdc",
    "first_funding_token",
    "first_funding_tx_hash",
    "first_funding_from_flagged",
    "n_inbound_usdc_before_first_buy",
    "total_inbound_usdc_before_first_buy",
    "hours_funding_to_first_trade",
    "bet_share_of_deposit",
    "coverage_status",
}
REQUIRED_CL_COLS = {
    "edge_id",
    "case_id",
    "src",
    "dst",
    "kind",
    "chain",
    "claimed_tx",
    "claimed_amount_usd",
    "status",
    "status_detail",
    "matched_tx_hash",
    "observed_amount",
    "observed_token",
    "block_time",
    "origin_chain_id",
    "dest_chain_id",
    "origin_tx_hash",
    "dest_tx_hash",
}


def check_name_hashes(out_dir: Path) -> None:
    """1-3 word lowercase n-gram SHA-256 check matching dataset/tests/test_release.py."""
    if not NAME_HASHES_PATH.exists():
        return
    banned = {
        ln.strip().lower()
        for ln in NAME_HASHES_PATH.read_text(encoding="utf-8").splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    }
    word_re = re.compile(r"[a-zA-Z]{2,}")
    for p in sorted(out_dir.iterdir()):
        if not p.is_file() or p.suffix not in {".csv", ".json", ".md", ".py"}:
            continue
        words = [w.lower() for w in word_re.findall(p.read_text(encoding="utf-8", errors="ignore"))]
        seen: set[str] = set()
        for n in (1, 2, 3):
            for i in range(len(words) - n + 1):
                gram = " ".join(words[i : i + n])
                if gram in seen:
                    continue
                seen.add(gram)
                h = hashlib.sha256(gram.encode("utf-8")).hexdigest()
                assert h not in banned, f"Banned personal-name hash matched ({n}-gram) in {p.name}"


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify workstream 1d A74 outputs.")
    ap.add_argument("--out-dir", default=str(HERE), help="Directory containing output CSVs and coverage.json")
    args = ap.parse_args()
    out_dir = Path(args.out_dir)

    wallets = pd.read_parquet(RELEASE_DATA / "wallets.parquet")
    episodes = pd.read_parquet(RELEASE_DATA / "episodes.parquet")
    edges = pd.read_parquet(RELEASE_DATA / "edges.parquet")
    cases = pd.read_parquet(RELEASE_DATA / "cases.parquet")
    valid_cases = set(cases["case_id"])

    any_lbl = wallets["label_broad"] | wallets["label_standard"] | wallets["label_strict"]
    lbl_pairs = set(zip(wallets.loc[any_lbl, "wallet"], wallets.loc[any_lbl, "case_id"]))
    lbl_wallets = set(wallets.loc[any_lbl, "wallet"])
    l4_all = set(wallets.loc[wallets["label_tier"] == "L4_cluster_member", "wallet"])
    alleged = set(episodes.loc[episodes["is_alleged_position"] == True, "wallet"])  # noqa: E712
    flagged_set = lbl_wallets | l4_all | alleged

    fb = pd.read_csv(out_dir / "first_case_buys.csv")
    fe = pd.read_csv(out_dir / "funding_edges.csv")
    wf = pd.read_csv(out_dir / "wallet_funding.csv")
    cl = pd.read_csv(out_dir / "claimed_links_checked.csv")
    cx = pd.read_csv(out_dir / "contradictions_v21.csv")
    cov = json.loads((out_dir / "coverage.json").read_text(encoding="utf-8"))

    # 1. Exact schema & primary-key checks
    assert REQUIRED_FE_COLS.issubset(fe.columns), f"Missing funding_edges cols: {REQUIRED_FE_COLS - set(fe.columns)}"
    assert REQUIRED_WF_COLS.issubset(wf.columns), f"Missing wallet_funding cols: {REQUIRED_WF_COLS - set(wf.columns)}"
    assert REQUIRED_CL_COLS.issubset(cl.columns), f"Missing claimed_links cols: {REQUIRED_CL_COLS - set(cl.columns)}"

    assert len(flagged_set) == 170
    assert len(fb) == 153
    assert len(wf) == 153
    assert wf[["wallet", "case_id"]].drop_duplicates().shape[0] == 153
    assert set(zip(wf["wallet"], wf["case_id"])) == lbl_pairs, "wallet_funding (wallet, case_id) set mismatch"
    assert set(wf["case_id"]).issubset(valid_cases), "Invalid case_id in wallet_funding.csv"

    # 2. Strict no-third-party-expansion & unique-leg check on funding_edges.csv
    assert len(fe) > 0, "funding_edges.csv is empty"
    assert fe[["tx_hash", "log_index"]].drop_duplicates().shape[0] == len(fe), "Duplicate (tx_hash, log_index) in funding_edges"
    for col in ("wallet_from", "wallet_to"):
        bad = set(fe[col]) - flagged_set
        assert not bad, f"Unflagged address in funding_edges.{col}: {bad}"
    assert (fe["wallet_from"] != fe["wallet_to"]).all(), "Self-transfer in funding_edges.csv"
    assert set(fe["token"]).issubset({"USDC", "USDC.e", "POL"}), f"Out-of-scope token in funding_edges: {set(fe['token'])}"

    # 3. wallet_funding.csv mathematical invariants (recompute hours and bet_share)
    found = wf[wf["coverage_status"] == "covered_found"]
    not_found = wf[wf["coverage_status"] != "covered_found"]
    assert len(found) + len(not_found) == 153
    assert found["hours_funding_to_first_trade"].notna().all()
    assert found["bet_share_of_deposit"].notna().all()
    assert (found["hours_funding_to_first_trade"] > 0).all()
    assert (found["bet_share_of_deposit"] > 0).all()  # A74 sets no upper bound of 1.0

    # Verify exact mathematical formulas on every covered_found row
    buy_dt = pd.to_datetime(found["first_case_buy_utc"], utc=True)
    fund_dt = pd.to_datetime(found["first_funding_utc"], utc=True)
    recomp_hrs = (buy_dt - fund_dt).dt.total_seconds() / 3600.0
    assert ((recomp_hrs - found["hours_funding_to_first_trade"]).abs() < 1e-4).all(), "hours_funding_to_first_trade formula mismatch"
    recomp_share = found["first_case_bet_usdc"] / found["total_inbound_usdc_before_first_buy"]
    assert ((recomp_share - found["bet_share_of_deposit"]).abs() < 1e-4).all(), "bet_share_of_deposit formula mismatch"

    assert not_found["hours_funding_to_first_trade"].isna().all()
    assert not_found["bet_share_of_deposit"].isna().all()
    assert "wallet_from" not in wf.columns, "wallet_funding.csv must not expose unflagged sender addresses"

    # 4. Claimed links & contradictions consistency
    expected_touch = edges[edges["src"].isin(flagged_set) | edges["dst"].isin(flagged_set)]
    assert len(cl) == len(expected_touch)
    assert cl["edge_id"].nunique() == len(cl), "Duplicate edge_id in claimed_links_checked.csv"
    assert set(cl["edge_id"]) == set(expected_touch["edge_id"]), "edge_id set mismatch"
    assert set(cl["status"]).issubset({"confirmed", "not_found", "contradicted"})
    assert int((cl["status"] == "confirmed").sum()) > 0, "Expected >0 confirmed claimed edges"
    # Polygon rows must only carry A74 tokens (USDC, USDC.e, POL); multi-chain rows may also carry USDT/ETH/BNB/MON
    poly_cl = cl[cl["dest_chain_id"].isna() | (cl["dest_chain_id"].astype(str).isin(["137", "137.0"]))]
    poly_tokens = set(poly_cl["observed_token"].dropna().astype(str)) - {""}
    assert poly_tokens.issubset({"USDC", "USDC.e", "POL"}), f"Out-of-scope Polygon observed_token: {poly_tokens}"
    all_tokens = set(cl["observed_token"].dropna().astype(str)) - {""}
    assert all_tokens.issubset({"USDC", "USDC.e", "USDT", "POL", "ETH", "BNB", "MON"}), f"Unexpected observed_token: {all_tokens}"
    n_contra = int((cl["status"] == "contradicted").sum())
    assert len(cx) == n_contra

    # 5. coverage.json consistency (allows logged skipped ranges if wallet_funding matches)
    n_skipped = int(cov["block_range"]["n_skipped_ranges"])
    assert n_skipped == len(cov["block_range"]["skipped_ranges"])
    if n_skipped == 0:
        assert int((wf["coverage_status"] == "skipped_block_range_before_first_buy").sum()) == 0
    assert cov["scope"]["flagged_wallets_distinct"] == 170
    assert cov["scope"]["labelled_wallet_case_rows"] == 153
    assert cov["funding_edges_summary"]["n_edges"] == len(fe)
    assert cov["wallet_funding_summary"]["all_labelled"]["n_funding_found"] == len(found)

    # 6. LF-only line endings check on CSVs
    for p in sorted(out_dir.glob("*.csv")):
        assert b"\r\n" not in p.read_bytes(), f"CRLF line endings found in {p.name}"

    # 7. Personal-name 1-3 word hash scrub
    check_name_hashes(out_dir)

    print("ALL WORKSTREAM 1d INTEGRITY CHECKS PASSED.")
    print(f"  flagged wallets : {len(flagged_set)}")
    print(f"  funding_edges   : {len(fe)} rows ({fe[['wallet_from','wallet_to']].drop_duplicates().shape[0]} pairs)")
    print(f"  wallet_funding  : {len(wf)} rows ({len(found)} covered_found, {len(not_found)} other)")
    print(f"  claimed_links   : {len(cl)} rows ({cl['status'].value_counts().to_dict()})")
    print(f"  contradictions  : {len(cx)} rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

from decimal import Decimal
from pathlib import Path
import json

import pytest

from dataset.v4.checks.release import gate_one
from dataset.v4.direction import (
    adjudicated_tier, binary_tokens, decision_rows, market_side, public_cutoff, reconstruct,
)
from dataset.v4.evaluate import primary_points, task_a, task_b


def assertion(**overrides):
    return {
        "id": "a", "episode_id": "e", "entity_id": "actor", "market_id": "m", "side": "YES",
        "known_at": 100_000, "activity_start_at": 1000,
        "first_public_at": {"verified": True, "precision": "minute", "earliest": 7200, "latest": 7259},
        "exposure_by_time": {"3600": "5"},
        "evidence": [
            {"source_id": "finding", "roles": ["private_access", "position", "binding_finding"],
             "known_at": 99_000, "content_sha256": "a" * 64},
        ],
        **overrides,
    }


def test_token_mapping_requires_aligned_binary_outcomes():
    assert binary_tokens("Yes;No", "123;456") == {"YES": "123", "NO": "456"}
    assert binary_tokens('["No","Yes"]', '["456","123"]') == {"YES": "123", "NO": "456"}
    assert binary_tokens("Other;No", "123;456") is None
    assert binary_tokens("Yes;No", "123;123") is None


def test_claim_tiering_blocks_known_open_contradictions_and_out_of_bound_archive():
    row = assertion()
    conflict = {"id": "c1", "episode_id": "e", "status": "open", "known_at": 110_000}
    closed = {"id": "c2", "episode_id": "e", "status": "resolved", "known_at": 120_000, "supersedes": "c1"}
    assert adjudicated_tier(row, [conflict, closed], 100_000) == "G1"
    assert adjudicated_tier(row, [conflict, closed], 110_000) is None
    assert adjudicated_tier(row, [conflict, closed], 120_000) == "G1"
    row["evidence"][0].update(archive_captured_at=50, archive_bound=[10, 20])
    assert adjudicated_tier(row, [], 100_000) is None


def test_correlated_sources_and_unreconciled_positions_do_not_upgrade():
    docs = [
        {"source_id": str(i), "roles": ["private_access", "position", "independent_access", "alleged_side"],
         "independence_group": "single_allegation", "known_at": 99_000, "content_sha256": "a" * 64}
        for i in range(2)
    ]
    assert adjudicated_tier(assertion(evidence=docs), [], 100_000) == "S2"
    unrelated_order = {**docs[0], "source_id": "order", "roles": ["binding_finding"]}
    assert adjudicated_tier(assertion(evidence=[*docs, unrelated_order]), [], 100_000) == "S2"
    docs[0]["roles"].extend(["alleged_wallet", "independent_wallet_link"])
    assert adjudicated_tier(assertion(evidence=docs, pre_cutoff_reconstructed_side="NO"), [], 100_000) == "S2"
    assert adjudicated_tier(assertion(evidence=docs, pre_cutoff_reconstructed_side="YES"), [], 100_000) == "S1"
    docs[1]["independence_group"] = "different_access"
    assert adjudicated_tier(assertion(evidence=docs), [], 100_000) == "G2"


def test_grid_is_outcome_blind_and_disclosure_is_strict():
    market = {"market_id": "m", "open_at": 1000, "stop_at": 10_000}
    points = list(decision_rows([market], [assertion()], [], 100_000))
    permuted = list(decision_rows([{**market, "yes_won": False}], [assertion(payout=7)], [], 100_000))
    assert points == permuted
    assert [(r["t"], r["side"]) for r in points] == [(3600, "YES"), (7200, "NONE_KNOWN")]
    clock = {"verified": True, "precision": "day", "earliest": 172_800, "latest": 259_199}
    assert public_cutoff(clock, market) is None
    assert public_cutoff(clock, {**market, "stop_at": 260_000}) == 86_400


def test_entity_nets_both_sides_and_internal_transfers():
    coverage = {
        wallet: {"complete": True, "start_at": 10, "known_at": 20, "through_at": 20,
                 "opening": {"YES": "3", "NO": "3"}}
        for wallet in ("x", "y")
    }
    legs = [
        {"id": str(i), "at": 15, "order": i, "known_at": 16, "wallet": wallet, "side": side, "delta": delta}
        for i, (wallet, side, delta) in enumerate([
            ("x", "YES", "-2"), ("y", "YES", "2"), ("x", "NO", "-1"),
            ("y", "YES", "4"), ("y", "NO", "4"),
        ])
    ]
    opening, ending, delta = reconstruct(coverage, coverage, legs, 10, 20)
    assert opening == {"YES": 6, "NO": 6}
    assert ending == {"YES": 10, "NO": 9}
    assert delta == Decimal(1)
    assert reconstruct(coverage, coverage, legs + legs[:1], 10, 20) is None
    assert reconstruct(["z"], coverage, legs, 10, 20) is None
    assert market_side({}) == ("NONE_KNOWN", "NONE_KNOWN")
    assert market_side({"x": None}) == ("UNKNOWN", "UNKNOWN")
    assert market_side({"x": 0}) == ("FLAT", "FLAT")
    assert market_side({"x": 1, "y": -2}) == ("MIXED", "NO")
    assert market_side({"x": 1, "y": 0}) == ("YES", "YES")


def test_gate_and_evaluation_unit_is_the_independent_episode():
    row = assertion()
    market = {"market_id": "m", "open_at": 1000, "stop_at": 10_000}
    points = list(decision_rows([market], [row], [], 100_000))
    ledger = {"assertions": [row, row], "contradictions": [], "freeze_at": 100_000}
    gate = gate_one(ledger, points)
    assert gate["counts"]["G1+G2"] == {"YES": 1, "NO": 0}
    assert gate["metric"] == 0 and gate["status"] == "FAIL"
    primary = list(primary_points(points).values())
    assert len(primary) == 1
    assert task_a([], primary) == {"status": "REFUSED_MISSING_SIDE", "episodes": {"NO": 0, "YES": 1}}


def test_task_a_baselines_and_bootstrap_on_purged_synthetic_examples():
    train = [
        {"episode_id": str(i), "side": side, "price_yes": p, "price_yes_known_at": 10, "t": 10, "window_end_at": 19}
        for i, (side, p) in enumerate([("NO", .1), ("YES", .85)])
    ]
    test = [
        {"episode_id": str(2 + i), "side": side, "price_yes": p, "price_yes_known_at": 20,
         "score_yes": s, "score_yes_known_at": 20, "t": 20}
        for i, (side, p, s) in enumerate([("NO", .8, .1), ("YES", .7, .9)])
    ]
    result = task_a(train, test, bootstrap_draws=20)
    assert result["metrics"]["model"]["balanced_accuracy"] == 1
    assert result["metrics"]["market_price_side"]["balanced_accuracy"] == .5
    assert result["bootstrap_95"]["model"]["balanced_accuracy"] == [1, 1]
    test[0]["score_yes_known_at"] = 21
    with pytest.raises(ValueError, match="not available"):
        task_a(train, test)


def test_task_b_ranks_unknown_markets_but_never_treats_them_as_negatives():
    gold = [{"episode_id": "e", "market_id": "m", "t": 1, "side": "YES"}]
    live = [
        {"market_id": "m", "t": 1, "participation_score": .7, "participation_score_known_at": 1, "predicted_side": None},
        {"market_id": "unknown", "t": 1, "participation_score": .8, "participation_score_known_at": 1},
    ]
    assert task_b(gold, live, k=1)["gold_episode_recall"] == 0
    assert task_b(gold, live, k=2)["gold_episode_recall"] == 1
    assert task_b(gold, live, k=2)["gold_episode_joint_recall"] == 0


def test_checked_in_review_keeps_proxies_and_silver_separate_from_verified_labels():
    data = Path(__file__).resolve().parents[1] / "v4/data"
    ledger = json.loads((data / "ledger.json").read_text())
    proxies = [m for m in ledger["legacy_market_reviews"] if m["candidates"]]
    assert len(proxies) == 98
    assert sum({c["side"] for c in m["candidates"]} == {"NO"} for m in proxies) == 1
    assert sum(r["v3_roster_candidate"] for r in ledger["case_reviews"]) == 47
    assert len(ledger["ffic_crosswalk"]) == 8
    tiers = [adjudicated_tier(r, ledger["contradictions"], ledger["freeze_at"]) for r in ledger["assertions"]]
    assert tiers == ["S2"]
    assert all(not r["eligible"] for r in ledger["legacy_market_reviews"])

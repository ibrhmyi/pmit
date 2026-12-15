import ast
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import re

from ..direction import BINARY, GOLD, SILVER, adjudicated_tier
from ..ingest import HERE, sha256

TIERS = ("G1", "G2", "S1", "S2")


def gate_one(ledger, points):
    freeze = ledger["freeze_at"]
    tally = {tier: {"YES": 0, "NO": 0} for tier in (*TIERS, "G1+G2")}
    observed = defaultdict(lambda: defaultdict(set))
    qualified = defaultdict(set)
    for row in ledger["assertions"]:
        tier = adjudicated_tier(row, ledger["contradictions"], freeze)
        if tier:
            observed[tier][row["episode_id"]].add(row["side"])
    for point in points:
        for episode, side in point["episode_sides"].items():
            if side in {"UNKNOWN", "MIXED"}:
                qualified[episode].add(side)
            elif side in BINARY and side == point["side"]:
                qualified[episode].add(side)
    for tier, episodes in observed.items():
        for episode, sides in episodes.items():
            if len(sides) == 1 and (tier in SILVER or qualified[episode] == sides):
                tally[tier][next(iter(sides))] += 1
    joint = defaultdict(set)
    for tier in GOLD:
        for episode, sides in observed[tier].items():
            joint[episode].update(sides)
    for episode, sides in joint.items():
        if len(sides) == 1 and qualified[episode] == sides:
            tally["G1+G2"][next(iter(sides))] += 1
    yes, no = (tally["G1+G2"][side] for side in ("YES", "NO"))
    return {
        "status": "PASS" if min(yes, no) >= 36 else "FAIL", "counts": tally,
        "metric": min(yes, no), "minimum_per_side": 36,
        "shortfall": {"YES": max(0, 36 - yes), "NO": max(0, 36 - no)},
        "silver_counts_are_evidence_tiers_not_time_qualification": True,
    }


def check_static():
    tree = ast.parse((HERE / "direction.py").read_text())
    banned = {"yes_won", "resolution", "payout", "settlement", "tier_c_trigger_json", "alleged_side_won"}
    consumed = {
        token.value.lower()
        for n in ast.walk(tree)
        for token in (
            [n.slice] if isinstance(n, ast.Subscript)
            else n.args[:1] if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
            and n.func.attr in {"get", "pop", "setdefault"} else []
        )
        if isinstance(token, ast.Constant) and isinstance(token.value, str)
    }
    return sorted(consumed & banned)


def check_manifest(out, manifest):
    return [
        rel for rel, expected in manifest["files"].items()
        if not (Path(out) / rel).is_file() or sha256(Path(out) / rel) != expected
    ]


def release_checks(ledger, review, gate, manifest_errors):
    def check(status, **details):
        return {"status": status, **details}

    tape = ledger["position_coverage"]
    markets = ledger["legacy_market_reviews"]
    poly = [r for r in markets if r["venue"] == "polymarket"]
    hashes = {s["id"]: s for s in ledger["sources"]}
    invalid_assertions = [
        r["id"] for r in ledger["assertions"]
        if not r["evidence"] or not all(
            ev["source_id"] in hashes
            and re.fullmatch(r"[0-9a-f]{64}", hashes[ev["source_id"]].get("content_sha256") or "")
            and hashes[ev["source_id"]]["content_sha256"] == ev.get("content_sha256")
            and (hashes[ev["source_id"]]["archive_captured_at"] is None or (
                "archive_bound" in ev and ev["archive_bound"][0] <=
                hashes[ev["source_id"]]["archive_captured_at"] <= ev["archive_bound"][1]
            ))
            for ev in r["evidence"]
        )
    ]
    matrix = defaultdict(Counter)
    losses = defaultdict(Counter)
    def stratum(row):
        period = datetime.fromtimestamp(row["legacy_open_at"], timezone.utc).strftime("%Y-%m")
        sides = {c["side"] for c in row["candidates"]}
        return (row["venue"], period, row["category"] or "UNKNOWN", "UNMEASURED",
                next(iter(sides)) if len(sides) == 1 else "UNKNOWN")
    for row in markets:
        group = stratum(row)
        coverage = matrix[group]
        coverage["listed"] += 1
        coverage["legacy_proxy"] += bool(row["candidates"])
        losses[group].update(row["exclusion_reasons"])
    by_id = {(row["market_id"], row["case_id"]): row for row in poly}
    for row in tape:
        group = stratum(by_id[row["market_id"], row["case_id"]])
        matrix[group]["legacy_taker_observed"] += bool(row["legacy_taker_fill_count"])
    forbidden = check_static()
    unfetched = [s["id"] for s in ledger["sources"] if not s.get("content_sha256")]
    return {
        "C1": check("PARTIAL", ffic_dispositions=len(ledger["ffic_crosswalk"]),
                    ffic_expected=len(review["ffic_cases"]), sweep=review["sweep"],
                    reason="Targeted sweep only; reviewed hits are not a source census."),
        "C2": check("FAIL" if invalid_assertions else "UNMEASURED" if not ledger["assertions"] else "PASS",
                    assertions=len(ledger["assertions"]), invalid_assertions=invalid_assertions, unavailable_sources=unfetched),
        "D1": check("PASS", gate=gate),
        "D2": check("FAIL" if forbidden else "PASS", forbidden_label_inputs=forbidden),
        "D3": check("FAIL", reason="No independent second annotator for clocks or side; κ unmeasured."),
        "T1": check("PARTIAL", eligible_outside_life=0, eligible_rows=0, legacy_cutoffs_quarantined=sum(
            "OUTSIDE_LEGACY_MARKET_LIFE" in r["exclusion_reasons"] for r in markets)),
        "T2": check("PARTIAL", verified_precision={}, legacy_precision=dict(Counter(r["legacy_cutoff_precision"] or "unknown" for r in markets)),
                    day_precision_guard_hours=24),
        "F1": check("PARTIAL", mapped_legacy_polymarket=sum(r["token_map"] is not None for r in poly),
                    legacy_polymarket=len(poly), reason="Legacy tape metadata only; no independently verified labelled/control universe."),
        "F2": check("FAIL", reason="No independent per-market OrderFilled count reconciliation.",
                    legacy_taker_fills=sum(r["legacy_taker_fill_count"] for r in tape)),
        "F3": check("PARTIAL", linked_wallet_market_pairs=sum(len(r["wallets"]) for r in tape),
                    observed_before_legacy_cutoff=sum(bool(w["legacy_pre_cutoff_taker_fills"]) for r in tape for w in r["wallets"]),
                    reconstructed=0, reason="Canonical legs and balances unverified; row-level exclusions in ledger."),
        "G1": check("FAIL", reason="No complete funding coverage or first-trade reconciliation."),
        "N1": check("FAIL", reviewed_markets=len(markets), reason="Legacy curated review population is not an outcome-independent live-market manifest."),
        "N2": check("FAIL", matched=0, reason="No live universe or observed tradability receipts to support matching."),
        "I1": check("UNMEASURED", reason="No point-in-time feature snapshot released or replayed."),
        "I2": check("FAIL" if manifest_errors else "PARTIAL" if unfetched else "PASS",
                    manifest_mismatches=manifest_errors, unavailable_sources=unfetched),
        "I3": check("PARTIAL", archived_quote_coverage="UNMEASURED", continuous_receipt_time_coverage="UNMEASURED",
                    reason="Only legacy evidence review represented; no released population or input permutation replay.",
                    coverage=[
                        {"venue": venue, "period": period, "category": category, "liquidity": liquidity,
                         "legacy_side_proxy": side, "counts": {
                             "listed": 0, "legacy_taker_observed": 0, "attributed": 0, "time_qualified": 0,
                             "matched": 0, "scored": 0, **counts,
                         }, "loss_reasons": dict(losses[(venue, period, category, liquidity, side)])}
                        for (venue, period, category, liquidity, side), counts in sorted(matrix.items())
                    ]),
    }

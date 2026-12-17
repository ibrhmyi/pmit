"""Separate retrospective joins; never edit or feed outcomes into score rows."""
import argparse
import json
from collections import defaultdict
from pathlib import Path

from .forward import epoch, first_scores, get_json, market_snapshot, utc
from .ledger import append, read_log


def array(value):
    return json.loads(value) if isinstance(value, str) else value or []


def resolution(market, score):
    # Closing or a 0.999 price is not a final outcome. Require exact settled
    # binary payouts AND Gamma's resolved status AND a close time after score.
    if not market or market.get("closed") is not True or market.get("umaResolutionStatus") != "resolved":
        return None
    closed = market.get("closedTime")
    if not closed or epoch(closed) <= epoch(score["recorded_at"]):
        return None
    payouts = [float(p) for p in array(market.get("outcomePrices"))]
    if sorted(payouts) != [0., 1.]:
        return None
    token = str(score["trigger"]["token_id"])
    matched = []
    for field in ["clobTokenIds", "positionIds"]:
        ids = [str(x) for x in array(market.get(field))]
        if len(ids) == len(payouts) and token in ids:
            matched.append(payouts[ids.index(token)])
    if not matched or len(set(matched)) != 1:
        return None
    return dict(payout=matched[0], won=matched[0] == 1, market_closed_at=closed,
                outcome_source="Gamma: umaResolutionStatus=resolved; exact binary payouts")


def join(directory, fetch=get_json):
    directory = Path(directory)
    scores = first_scores(read_log(directory / "scores.jsonl"))
    joined = read_log(directory / "resolutions.jsonl")
    done = {r["score_sha256"] for r in joined}
    grouped = defaultdict(list)
    for score in scores:
        if score["sha256"] not in done:
            grouped[score["trigger"]["condition_id"]].append(score)
    counts = dict(new_resolutions=0, unresolved_or_ineligible=0, errors=0)
    for condition, rows in grouped.items():
        try:
            market = market_snapshot(condition, fetch, closed=True)
            for score in rows:
                result = resolution(market, score)
                if result is None:
                    counts["unresolved_or_ineligible"] += 1
                    continue
                append(directory / "resolutions.jsonl", dict(kind="resolution", observed_at=utc(),
                       score_sha256=score["sha256"], trade_id=score["trade_id"], condition_id=condition, **result))
                counts["new_resolutions"] += 1
        except Exception as exc:
            counts["errors"] += 1
            append(directory / "events.jsonl", dict(kind="resolution_error", at=utc(),
                                                     condition_id=condition, error_type=type(exc).__name__))
    return counts


def report(directory, placebo=None):
    directory = Path(directory)
    ledger_scores = read_log(directory / "scores.jsonl")
    scores = first_scores(ledger_scores)
    resolutions = {r["score_sha256"]: r for r in read_log(directory / "resolutions.jsonl")}
    resolved = [s for s in scores if s["sha256"] in resolutions]
    results = {}
    def performance(rows):
        # Same units and weights for observed wins and price-implied expectation.
        per_market = defaultdict(lambda: defaultdict(list))
        for s in rows:
            per_market[s["trigger"]["condition_id"]][(s["trigger"]["proxy_wallet"].lower(), s["trigger"]["token_id"])].append(s)
        observed, implied, units = [], [], 0
        for wallets in per_market.values():
            observed.append(sum(sum(int(resolutions[s["sha256"]]["won"]) for s in values) / len(values)
                                for values in wallets.values()) / len(wallets))
            implied.append(sum(sum(s["trigger"]["price"] for s in values) / len(values)
                               for values in wallets.values()) / len(wallets))
            units += len(wallets)
        win = sum(observed) / len(observed) if observed else None
        price = sum(implied) / len(implied) if implied else None
        return dict(resolved_scores=len(rows), resolved_markets=len(per_market), wallet_token_units=units,
                    market_weighted_hit_rate=win, market_weighted_trigger_price=price,
                    observed_minus_price=win - price if win is not None else None)

    for screen in ["gate1", "gate2a_raw", "acdc_longshot_preresolution_raw"]:
        eligible = [s for s in scores if s[screen] is not None]
        flagged = [s for s in eligible if s[screen] is True]
        known = [s for s in flagged if s["sha256"] in resolutions]
        unflagged = [s for s in eligible if s[screen] is False and s["sha256"] in resolutions]
        measured = performance(known)
        results[screen] = dict(eligible_scores=len(eligible), flagged_scores=len(flagged),
                resolved_flagged_scores=len(known), **measured,
                unflagged_comparator=performance(unflagged))
    baseline_rows = [s for s in resolved if s["baseline_score"] is not None]
    baseline = performance(baseline_rows)
    # Continuous-score evaluation; do not invent a new detector threshold.
    # Equal markets, then equal wallet-token units. Repeated rows are not n.
    grouped = defaultdict(lambda: defaultdict(list))
    for s in baseline_rows:
        grouped[s["trigger"]["condition_id"]][(s["trigger"]["proxy_wallet"].lower(), s["trigger"]["token_id"])].append(s)
    ranked = []
    for wallets in grouped.values():
        for rows in wallets.values():
            ranked.append((sum(s["baseline_score"] for s in rows) / len(rows),
                           int(resolutions[rows[0]["sha256"]]["won"]), 1 / len(wallets) / len(grouped)))
    positives = sum(w for _, y, w in ranked if y)
    negatives = sum(w for _, y, w in ranked if not y)
    tied = defaultdict(lambda: [0., 0.])
    for value, label, weight in ranked:
        tied[value][label] += weight
    concordant = lower_negatives = 0.
    for value, (neg, pos) in sorted(tied.items()):
        concordant += pos * (lower_negatives + .5 * neg)
        lower_negatives += neg
    baseline["market_weighted_auc"] = concordant / positives / negatives if positives and negatives else None
    baseline["auc_null_reason"] = None if positives and negatives else "requires resolved scored winners and losers"
    baseline["evaluation_warning"] = "Descriptive outcome ranking, not detection of informed trading; market price and sampling confound it. No fitted threshold."
    return dict(version="pmit-forward-v1", generated_at=utc(), total_scores=len(scores),
                ledger_score_rows=len(ledger_scores), duplicate_score_rows_ignored=len(ledger_scores) - len(scores),
                baseline_scored=sum(s["baseline_score"] is not None for s in scores),
                resolved_scores=len(resolved), distinct_markets=len({s["trigger"]["condition_id"] for s in scores}),
                independent_case_groups=None,
                exclusion_sensitivity="Not applicable: live markets have no PMIT case-group labels; no independent-case claim is made.",
                screens=results, baseline=baseline, historical_placebo=placebo,
                comparison_warning="Hit rate is P(win|flag), not false-positive rate P(flag|placebo). Historical frozen economic-view and live raw-view screens differ; no comparable prospective detector effect is claimed.",
                limitations=["Unresolved scores are not failures or negatives.",
                             "Wins do not establish informed trading.",
                             "Latest-feed sample and history-budget abstentions are not random.",
                             "Raw API trades do not reconstruct mint/merge economic legs.",
                             "Only UMA-status-resolved markets are joined; sports/short-crypto markets with missing status remain unknown (selection bias).",
                             "Trigger price is a retrospective comparator only, not a model input or a calibrated true probability.",
                             "No confidence interval from dependent wallet/trade rows."])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=Path("app/.private/forward"))
    parser.add_argument("--join", action="store_true", help="Fetch final outcomes and append a separate ledger")
    parser.add_argument("--placebo", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.join:
        print(json.dumps(join(args.directory)))
    result = report(args.directory, json.loads(args.placebo.read_text()) if args.placebo else None)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

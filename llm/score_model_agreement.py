"""Compare frozen model answers against the two PMIT blind keys, not against human audit data."""

import argparse
import importlib.util
import re
from collections import Counter, defaultdict
from statistics import mean

from build_extractor_inputs import FORMS, LLM, read_csv, source_id, write_csv
from reporting import EXTRACTOR, FALLBACK, case_groups, frozen_csv, write_json, write_review_csv

OUT = LLM / "second_opinion"
FIELDS = {
    "v15": ("what_source_alleges", "platform", "market", "side", "amount_usd", "event_date",
            "evidence_grade", "wallet_as_printed"),
    "v2": ("what_source_alleges", "platform", "market", "side", "amount_usd", "event_date",
           "stance", "evidence_grade", "wallet_as_printed"),
}
STATUSES = {"read", "blocked", "unavailable", "ambiguous"}
MONTHS = "january february march april may june july august september october november december".split()
DATE = re.compile(r"\b(" + "|".join(MONTHS + ["feb", "apr", "jun", "jul", "sep", "oct", "nov", "dec", "jan", "aug", "mar"]) +
                  r")\.?\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(20\d\d))?\b", re.I)
DEADLINE = re.compile(r"\b(?:by|before|prior to|no later than)\s+" + DATE.pattern, re.I)
EVENTS = {
    "engagement": r"\bengag\w*\b",
    "ceasefire": r"\b(?:cease[ -]?fire|truce)\b",
    "strike": r"\b(?:strik\w*|attack\w*|military action\w*)\b",
    "pardon": r"\bpardon\w*\b",
    "return": r"\b(?:rejoin\w*|reinstat\w*|return\w*)\b",
    "withdrawal": r"\bwithdraw\w*\b",
    "entry": r"\b(?:enter\w*|invad\w*)\b",
    "departure": r"\b(?:out as|out of office|remov\w*|resign\w*|death|kill\w*)\b",
}
USD = r"\$\s*[\d,]+(?:\.\d+)?(?:\s*[kmb]\b)?"
STAKE = r"(?:stakes?|staked|staking|bets?|bought|purchased|spent|spending|wager(?:s|ed)?|position(?: size)?|holding)"
NONSTAKE = r"(?:netted|netting|profited|profits?|payouts?|won|winnings|earned|earning|gained|made|pulled in|penalt(?:y|ies)|fines?|return(?:s|ed|ing)?|disgorgement)"


def market_parts(text):
    return [part.strip() for part in text.split(";") if part.strip()]


def event_text(text):
    return re.sub(r"\b20\d\d\b|\(\+\d+\s+ladder rungs\)", "", DATE.sub("", text.lower()))


def v2_event_tokens(scorer, text):
    text = event_text(text).split(":", 1)[0]
    substitutions = (
        (r"\bunited states\b", "us"), (r"\bcharles de gaulle(?: airport)?\b", "cdg"),
        (r"\bmn[ -]?0?2\b|\bminnesota (?:2nd|second) congressional district\b", "minnesota02"),
        (r"\b(?:candidacy|candidates?|nominees?)\b", "candidate"),
        (r"\b(?:reinstatement|rejoin)\b", "reinstatement"),
        (r"\b(?:highest[ -])?temperature\b", "temperature"),
    )
    for pattern, replacement in substitutions:
        text = re.sub(pattern, replacement, text)
    noise = set(MONTHS) | set(
        "date timing market markets platform kalshi polymarket betfair exchange bets betting contracts contract "
        "trade trading own second paired rapid circular wash insider manipulation on no yes cleared account accounts"
        .split()
    )
    return scorer.token_set(text) - noise


def v2_event_pair(scorer, answer, title):
    if event_pair(scorer, answer, title):
        return True
    left, right = (v2_event_tokens(scorer, text) for text in (answer, title))
    overlap = left & right
    if len(overlap) >= 3 and len(overlap) / min(len(left), len(right)) >= 0.75:
        return True
    return len(overlap) >= 2 and (
        {"cdg", "temperature"} <= overlap
        or {"ceo", "reinstatement"} <= overlap and "chipmaker" in left
        or "gubernatorial" in overlap and bool(overlap & {"maine", "california"})
    )


def event_pair(scorer, answer, title):
    answer, title = event_text(answer), event_text(title)
    left = {kind for kind, pattern in EVENTS.items() if re.search(pattern, answer)}
    right = {kind for kind, pattern in EVENTS.items() if re.search(pattern, title)}
    if left and right and not left & right:
        return False
    if "engagement" in left & right and "celebrity couple" in answer:
        return True
    if left & right and scorer.token_set(answer) & scorer.token_set(title) & {"iran", "venezuela", "israel"}:
        return True
    a, b = scorer.token_set(answer), scorer.token_set(title)
    return bool(a and b and len(a & b) >= 2 and len(a & b) / len(a | b) >= 0.45)


def dates(text, pattern=DATE):
    return {(month[:3].lower(), int(day), year) for month, day, year in pattern.findall(text)}


def compare_market(scorer, field, observed, reference, kit):
    answers, titles = market_parts(observed), market_parts(reference["market"])
    condition_ids = {text.lower() for text in market_parts(reference.get("condition_id", ""))}
    if any(answer.lower() in condition_ids for answer in answers):
        return True, "condition_id_match"
    if not answers and not titles and not condition_ids:
        return None, "both_empty"
    normalize = lambda title: re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()
    if any(normalize(answer) == normalize(title) and normalize(title)
           and (field == "market_event" or not re.search(r"\(\+\d+\s+ladder", title))
           for answer in answers for title in titles):
        return True, "normalized_title_match"
    match_event = v2_event_pair if kit == "v2" else event_pair
    pairs = [(a, b) for a in answers for b in titles if match_event(scorer, a, b)]
    if field == "market_event":
        return (True, "event_match") if pairs else (False, "event_mismatch" if answers and titles else "one_empty")
    if len(titles) == 1 and len(condition_ids) <= 1 and not re.search(r"\(\+\d+\s+ladder", titles[0]):
        title_dates = dates(titles[0])
        if len(condition_ids) == 1 and len(title_dates) == 1:
            def proposition(text):
                tokens = re.findall(r"[a-z0-9]+", event_text(text))
                return tuple("strike" if token == "strikes" else token for token in tokens
                             if token not in {"date", "will", "on", "the"})

            exact = proposition(titles[0])
            if len(exact) >= 3 and any(dates(a) == title_dates and proposition(a) == exact for a in answers):
                return True, "same_dated_proposition"
        expected = dates(titles[0], DEADLINE)
        observed_dates = [dates(answer, DEADLINE) for answer, _ in pairs]
        if len(expected) == 1 and observed_dates and all(len(dates) == 1 for dates in observed_dates):
            day_b, = expected
            if all(day_a[:2] != day_b[:2] or (day_a[2] and day_b[2] and day_a[2] != day_b[2])
                   for dates in observed_dates for day_a in dates):
                return False, "contract_deadline_mismatch"
    return None, "unidentifiable_contract"


def stake_kind(value, text, parse):
    amount = parse(value)
    for expression in (NONSTAKE, STAKE):
        for pattern in (rf"\b{expression}\s+(?:of |about |over |under |less than |more than )?{USD}",
                        rf"{USD}\s+(?:in |of |total )?{expression}\b"):
            for match in re.finditer(pattern, text, re.I):
                mentioned = parse(re.search(USD, match.group(), re.I)[0])
                if amount is not None and mentioned is not None and abs(amount - mentioned) <= abs(amount) * 0.01:
                    return "realized_or_non_stake" if expression == NONSTAKE else "stake"
    return "unverified_stake"


def stake_inputs(scorer, observed, reference, answer):
    return tuple(
        "blank" if not value else "mixed" if ";" in value else stake_kind(value, text, scorer.parse_usd)
        for value, text in ((observed, answer["what_source_alleges"] + " " + answer.get("checker_notes", "")),
                            (reference["amount_usd"].strip(), reference["what_source_alleges"]))
    )


def compare_stakes(kit, scorer, observed, reference, answer):
    expected = reference["amount_usd"].strip()
    if not observed and not expected:
        return None, "both_empty"
    parse = scorer.parse_usd
    kinds = [stake_kind(value, text, parse) for value, text in
             ((observed, answer["what_source_alleges"] + " " + answer.get("checker_notes", "")),
              (expected, reference["what_source_alleges"])) if value]
    if "realized_or_non_stake" in kinds:
        return None, "excluded_realized_or_non_stake"
    if len(kinds) != 2 or kinds != ["stake", "stake"] or ";" in observed or ";" in expected:
        return None, "excluded_unverified_or_mixed_stake"
    if kit == "v15":
        return scorer.compare_field("amount_usd", observed, expected, {}, 0.05)
    return scorer.compare_field("amount_usd", observed, expected, 0.05)


def kit_scorer(kit):
    filename = "score_blind_check.py" if kit == "v15" else "score_blind_check_v2.py"
    spec = importlib.util.spec_from_file_location(kit, FORMS[kit].with_name(filename))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def compare(kit, scorer, field, observed, reference, answer=None):
    if field in {"market_event", "market_exact"}:
        return compare_market(scorer, field, observed, reference, kit)
    if field == "amount_usd":
        return compare_stakes(kit, scorer, observed, reference, answer)
    if field == "what_source_alleges":
        return None, "manual_paraphrase_review" if observed or reference[field].strip() else "both_empty"
    if kit == "v2" and field in {"side", "wallet_as_printed", "event_date"}:
        expected = reference[field].strip()
        if bool(observed) != bool(expected):
            return None, "only_extractor_reported" if observed else "only_reference_reported"
        if field == "event_date" and re.fullmatch(r"20\d{2}", observed) and re.fullmatch(r"20\d{2}", expected):
            title_years = set(re.findall(r"\b20\d{2}\b", reference["market"]))
            if observed != expected and title_years == {observed}:
                return None, "reference_date_conflicts_with_market_year"
    if kit == "v15":
        # Source-only wallet comparison deliberately does not credit linked wallets.
        return scorer.compare_field(field, observed, reference[field], {}, 0.05)
    return scorer.compare_field(field, observed, reference[field], 0.05)


def score_scope(items, fields, excluded):
    selected = [row for row in items if not (row["groups"] & excluded)]
    covered_groups = {g for row in selected if row["status"] == "read" for g in row["groups"]}
    breakdown = {}
    for field in fields:
        comparable = [row for row in selected if row["matches"].get(field) is not None]
        match_count = sum(row["matches"][field] for row in comparable)
        groups = defaultdict(list)
        for row in comparable:
            for group in row["groups"]:
                groups[group].append(row["matches"][field])
        breakdown[field] = {
            "matching_rows": match_count,
            "comparable_rows": len(comparable),
            "n_case_groups": len(groups),
            "case_group_mean_agreement": mean(mean(values) for values in groups.values()) if groups else None,
        }
        breakdown[field]["excluded_by_reason"] = dict(Counter(
            row["excluded"][field] for row in selected if field in row["excluded"]
        ))
        if field == "amount_usd":
            for i, side in enumerate(("extractor", "reference")):
                breakdown[field][side + "_amount_inputs"] = dict(Counter(
                    row["stake_inputs"][i] for row in selected if row["stake_inputs"]
                ))
    return {
        "n_case_groups": len({g for row in selected for g in row["groups"]}),
        "n_case_groups_read": len(covered_groups),
        "row_statuses": dict(Counter(row["status"] for row in selected)),
        "unmapped_group_rows": sum(not row["groups"] for row in selected),
        "fields": breakdown,
    }


def score_kit(kit, inputs, answers, references, cases, actors, excluded, scorer):
    fields = tuple(part for field in FIELDS[kit] for part in
                   (("market_event", "market_exact") if field == "market" else (field,)))
    items, disagreements, coverage = [], [], []
    if set(inputs) != set(references):
        raise ValueError(f"{kit} input and key IDs differ")
    for item_id, item in inputs.items():
        ref = references[item_id]
        if (item["source_id"], item["section"]) != (source_id(ref["source_url"]), ref["section"]):
            raise ValueError(f"{kit} input and key metadata disagree for {item_id}")
        if kit == "v15":
            group = cases.get(ref["case_id"])
            groups = {group} if group else set()
        else:
            groups = actors.get(ref["actor_case_id"], set())
        answer = answers.get(item_id)
        status = answer["read_status"].strip() if answer else "not_attempted"
        if answer and status not in STATUSES:
            raise ValueError(f"Invalid read status for {item_id}")
        coverage.append(dict(kit=kit, item_id=item_id, status=status, n_case_groups=len(groups),
                             included_without_named_groups=not bool(groups & excluded)))
        matches = {}
        excluded_fields = {}
        if status == "read":
            for field in fields:
                raw_field = "market" if field in {"market_event", "market_exact"} else field
                observed = answer[raw_field].strip()
                match, reason = compare(kit, scorer, field, observed, ref, answer)
                matches[field] = match
                if match is None and reason != "both_empty":
                    excluded_fields[field] = reason
                if match is False or field in excluded_fields:
                    disagreements.append(dict(
                        kit=kit, item_id=item_id, field=field, reason=reason,
                        scoring_status="disagreement" if match is False else "excluded",
                        answer_present=bool(observed), key_present=bool(ref[raw_field].strip()),
                        included_without_named_groups=not bool(groups & excluded),
                        human_adjudication="",
                    ))
        items.append(dict(status=status, groups=groups, matches=matches, excluded=excluded_fields,
                          stake_inputs=stake_inputs(scorer, answer["amount_usd"].strip(), ref, answer)
                          if status == "read" else None))
    return {
        "all": score_scope(items, fields, set()),
        "without_named_groups": score_scope(items, fields, excluded),
    }, disagreements, coverage


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", required=True, help="Git commit containing both frozen answer CSVs")
    parser.add_argument("--extractor", choices=(EXTRACTOR, FALLBACK), default=EXTRACTOR)
    args = parser.parse_args()
    provenance, inputs, answers = {}, {}, {}
    for kit, fields in FIELDS.items():
        inputs[kit] = {row["item_id"]: row for row in read_csv(OUT / "inputs" / f"{kit}.csv")}
        answers[kit], provenance[kit] = frozen_csv(
            args.freeze, OUT / f"answers_{kit}.csv", ("item_id", "read_status", *fields, "checker_notes"),
            "item_id", set(inputs[kit]),
        )

    cases, actors, excluded = case_groups()
    summary = {
        "result": "model agreement",
        "extractor": args.extractor,
        "frozen_answers": provenance,
        "model_family_independence_guaranteed": False,
        "different_family_from_documented_claude_run": args.extractor == EXTRACTOR,
        "kits": {},
    }
    disagreements, coverage = [], []
    for kit, form in FORMS.items():
        refs = {row["item_id"]: row for row in read_csv(form.with_name("key.csv"))}
        result, differences, statuses = score_kit(kit, inputs[kit], answers[kit], refs,
                                                  cases, actors, excluded, kit_scorer(kit))
        summary["kits"][kit] = result
        disagreements.extend(differences)
        coverage.extend(statuses)
        for scope, stats in result.items():
            print(kit, scope, stats["n_case_groups"], "case groups;", stats["row_statuses"])
    write_review_csv(OUT / "disagreements.csv",
                     ("kit", "item_id", "field", "reason", "scoring_status", "answer_present",
                      "key_present", "included_without_named_groups", "human_adjudication"),
                     disagreements, ("kit", "item_id", "field"), ("human_adjudication",))
    write_json(OUT / "agreement.json", summary)
    write_csv(OUT / "read_coverage.csv", ("kit", "item_id", "status", "n_case_groups",
                                        "included_without_named_groups"), coverage)


if __name__ == "__main__":
    main()

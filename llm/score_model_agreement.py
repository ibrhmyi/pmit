"""Compare frozen model answers against the two PMIT blind keys, not against human audit data."""

import argparse
import importlib.util
from collections import Counter, defaultdict
from statistics import mean

from build_extractor_inputs import FORMS, LLM, read_csv, write_csv
from reporting import EXTRACTOR, FALLBACK, case_groups, frozen_csv, write_json

OUT = LLM / "second_opinion"
FIELDS = {
    "v15": ("what_source_alleges", "platform", "market", "side", "amount_usd", "event_date",
            "evidence_grade", "wallet_as_printed"),
    "v2": ("what_source_alleges", "platform", "market", "side", "amount_usd", "event_date",
           "stance", "evidence_grade", "wallet_as_printed"),
}
STATUSES = {"read", "blocked", "unavailable", "ambiguous"}


def kit_scorer(kit):
    filename = "score_blind_check.py" if kit == "v15" else "score_blind_check_v2.py"
    spec = importlib.util.spec_from_file_location(kit, FORMS[kit].with_name(filename))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def compare_v15_market(scorer, observed, reference):
    answers = [text.strip() for text in observed.split(";") if text.strip()]
    titles = [text.strip() for text in reference["market"].split(";") if text.strip()]
    condition_ids = {text.strip().lower() for text in reference.get("condition_id", "").split(";")
                     if text.strip()}
    if any(answer.lower() in condition_ids for answer in answers):
        return True, "condition_id_match"
    if len(answers) <= 1 and len(titles) <= 1:
        return scorer.compare_market(observed, reference["market"], {})
    if not answers or not titles:
        return False, "one_empty"
    for answer in answers:
        for title in titles:
            match, reason = scorer.compare_market(answer, title, {})
            if match:
                return True, reason
    return False, "market_alternatives_mismatch"


def compare(kit, scorer, field, observed, reference):
    if field == "what_source_alleges":
        expected = reference[field].strip()
        if not observed and not expected:
            return None, "both_empty"
        if not observed or not expected:
            return False, "one_empty"
        left, right = scorer.token_set(observed), scorer.token_set(expected)
        union = left | right
        return bool(union and len(left & right) / len(union) >= 0.40), "summary_token_overlap"
    if kit == "v15":
        if field == "market":
            return compare_v15_market(scorer, observed, reference)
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
    return {
        "n_case_groups": len({g for row in selected for g in row["groups"]}),
        "n_case_groups_read": len(covered_groups),
        "row_statuses": dict(Counter(row["status"] for row in selected)),
        "unmapped_group_rows": sum(not row["groups"] for row in selected),
        "fields": breakdown,
    }


def score_kit(kit, inputs, answers, references, cases, actors, excluded, scorer):
    fields = FIELDS[kit]
    items, disagreements, coverage = [], [], []
    if set(inputs) != set(references):
        raise ValueError(f"{kit} input and key IDs differ")
    for item_id, item in inputs.items():
        ref = references[item_id]
        if (item["source_url"], item["section"]) != (ref["source_url"], ref["section"]):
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
        if status == "read":
            for field in fields:
                observed = answer[field].strip()
                match, reason = compare(kit, scorer, field, observed, ref)
                matches[field] = match
                if match is False:
                    disagreements.append(dict(
                        kit=kit, item_id=item_id, field=field, reason=reason,
                        answer_present=bool(observed), key_present=bool(ref[field].strip()),
                        included_without_named_groups=not bool(groups & excluded),
                    ))
        items.append(dict(status=status, groups=groups, matches=matches))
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
    write_json(OUT / "agreement.json", summary)
    write_csv(OUT / "disagreements.csv", ("kit", "item_id", "field", "reason", "answer_present",
                                        "key_present", "included_without_named_groups"), disagreements)
    write_csv(OUT / "read_coverage.csv", ("kit", "item_id", "status", "n_case_groups",
                                        "included_without_named_groups"), coverage)


if __name__ == "__main__":
    main()

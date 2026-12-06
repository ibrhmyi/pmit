"""Reserve human check rows, then publish frozen category-level heuristics and coverage."""

import argparse
import hashlib
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from build_extractor_inputs import LLM, read_csv, utc, write_csv
from reporting import EXTRACTOR, FALLBACK, case_groups, frozen_csv, market_groups, write_json, write_review_csv

OUT = LLM / "know_early"
FIELDS = ("input_id", "tag", "basis")
TAGS = ("none", "crowd", "small group", "single person")
SEED = 192


def checked_sample(inputs, n=200, seed=SEED, enforce_cutoff=True):
    if enforce_cutoff:
        inputs = [row for row in inputs if not cutoff_reason(row)]
    if n > len(inputs):
        raise ValueError("sample cannot exceed market universe")
    order = sorted(inputs, key=lambda row: (hashlib.sha256(
        f"{seed}:{row['input_id']}".encode(),
    ).digest(), row["input_id"]))
    return [dict(input_id=row["input_id"], venue=row["venue"], human_tag="", human_notes="") for row in order[:n]]


def cutoff_reason(row):
    opened, cutoff = utc(row["market_open_utc"]), utc(row["news_cutoff_utc"])
    if opened is None:
        return "unknown_creation"
    if cutoff is None:
        return "unknown_cutoff"
    if opened >= cutoff:
        return "at_or_after_cutoff"
    return ""


def build_table(inputs, answers, extractor):
    table = []
    for row in inputs:
        key = row["input_id"]
        answer = answers.get(key)
        blocked = cutoff_reason(row)
        if blocked:
            table.append(dict(input_id=key, venue=row["venue"], tag="", basis="", status="abstained",
                              extractor="", cutoff_reason=blocked, frozen_tag_removed=bool(answer and answer["tag"])))
            continue
        tag, basis = (answer["tag"].strip(), answer["basis"].strip()) if answer else ("", "")
        if tag and (tag not in TAGS or not row["public_text_type"] or not basis):
            raise ValueError(f"Invalid or unsupported tag for market {key}")
        if answer and not basis:
            raise ValueError(f"Missing explanation or abstention reason for market {key}")
        status = "tagged" if tag else "abstained" if answer else "not_attempted"
        table.append(dict(input_id=key, venue=row["venue"], tag=tag, basis=basis, status=status,
                          extractor=extractor if answer else "", cutoff_reason="", frozen_tag_removed=False))
    bases = Counter(row["basis"] for row in table if row["basis"])
    for row in table:
        row["template_basis"] = bases[row["basis"]] > 1
    return table


def summarize(table, groups, sample_ids, excluded):
    selected = [row for row in table if not (groups[row["input_id"]] & excluded)]
    by_group = defaultdict(list)
    for row in selected:
        for group in groups[row["input_id"]]:
            by_group[group].append(row)
    tagged_groups = [[row["tag"] for row in rows if row["tag"]] for rows in by_group.values()]
    tagged_groups = [tags for tags in tagged_groups if tags]
    sample = [row for row in selected if row["input_id"] in sample_ids]
    sample_tagged_by_template = sum(row["status"] == "tagged" and row["template_basis"] for row in sample)
    bases = Counter(row["basis"] for row in selected if row["basis"])
    return {
        "n_case_groups": len(by_group),
        "n_case_groups_with_tags": len(tagged_groups),
        "market_coverage": dict(Counter(row["status"] for row in selected)),
        "cutoff_abstentions": dict(Counter(row["cutoff_reason"] for row in selected if row["cutoff_reason"])),
        "frozen_tags_removed": dict(Counter(row["cutoff_reason"] for row in selected if row["frozen_tag_removed"])),
        "markets_by_tag": {tag: sum(row["tag"] == tag for row in selected) for tag in TAGS},
        "n_distinct_basis_texts": len(bases),
        "n_markets_with_reused_basis_text": sum(n for n in bases.values() if n > 1),
        "most_reused_basis_market_count": max(bases.values(), default=0),
        "case_group_mean_tag_share": {
            tag: mean(tags.count(tag) / len(tags) for tags in tagged_groups) if tagged_groups else None
            for tag in TAGS
        },
        "human_sample_market_coverage": dict(Counter(row["status"] for row in sample)),
        "human_sample_n_tagged_by_template": sample_tagged_by_template,
        "human_sample_share_tagged_by_template": sample_tagged_by_template / len(sample) if sample else None,
        "n_human_sample_case_groups": len({group for row in sample for group in groups[row["input_id"]]}),
        "n_unmapped_markets": sum(not groups[row["input_id"]] for row in selected),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--sample-only", action="store_true")
    mode.add_argument("--freeze", help="Git commit with extractor answers")
    parser.add_argument("--extractor", choices=(EXTRACTOR, FALLBACK), default=EXTRACTOR)
    args = parser.parse_args()
    inputs = read_csv(OUT / "inputs/markets.csv")
    sample = checked_sample(inputs)
    fields = ("input_id", "venue", "human_tag", "human_notes")
    sample_file = OUT / "human_sample.csv"
    if args.sample_only:
        write_review_csv(sample_file, fields, sample, ("input_id",), ("human_tag", "human_notes"))
        print(f"Reserved {len(sample)} markets at seed {SEED}")
        return
    if [row["input_id"] for row in read_csv(sample_file)] != [row["input_id"] for row in sample]:
        raise ValueError("pre-reserved human sample is missing or has changed")
    answers, provenance = frozen_csv(args.freeze, OUT / "answers.csv", FIELDS, "input_id",
                                     {row["input_id"] for row in inputs})
    table = build_table(inputs, answers, args.extractor)
    cases, _, excluded = case_groups()
    groups = market_groups(cases)
    sample_ids = {row["input_id"] for row in sample}
    stats = {
        "extractor": args.extractor,
        "frozen_answers": provenance,
        "method": "category-level heuristic",
        "seed": SEED,
        "sample_rows_replaced_by_cutoff": len(sample_ids - {
            row["input_id"] for row in checked_sample(inputs, enforce_cutoff=False)
        }),
        "frozen_basis_texts": len({row["basis"] for row in answers.values() if row["basis"]}),
        "frozen_rows_with_reused_basis": sum(
            n for n in Counter(row["basis"] for row in answers.values() if row["basis"]).values() if n > 1
        ),
        "all": summarize(table, groups, sample_ids, set()),
        "without_named_groups": summarize(table, groups, sample_ids, excluded),
    }
    write_csv(OUT / "tags.csv", ("input_id", "venue", "tag", "basis", "template_basis", "status", "extractor",
                                 "cutoff_reason", "frozen_tag_removed"), table)
    write_json(OUT / "coverage.json", stats)
    for scope in ("all", "without_named_groups"):
        print(scope, stats[scope]["n_case_groups"], "case groups;", stats[scope]["market_coverage"])


if __name__ == "__main__":
    main()

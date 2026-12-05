"""Check the preregistered A72 scope against the v2.0.0 release CSVs."""

import argparse
import csv
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path


HERE = Path(__file__).resolve().parent
HEADLINE_GROUPS = {"bubblemaps-military-cluster", "zachxbt-axiom-2026-02"}
SCOPE_FIELDS = (
    "condition_id", "case_id", "question", "t_news_market_method",
    "t_news_precise_precision", "question_type", "t_news_market_utc", "deadline_utc",
)
CUT_FIELDS = {"t_news_market_utc", "deadline_utc"}
METHODS = ("market_deadline", "case_time")


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def scope_key(row):
    return tuple(
        datetime.fromisoformat(row[field].replace("Z", "+00:00"))
        if field in CUT_FIELDS and row[field] else row[field]
        for field in SCOPE_FIELDS
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--release-data", type=Path, default=HERE.parents[2] / "release" / "data",
        help="Directory containing the frozen v2.0.0 markets.csv and cases.csv",
    )
    args = parser.parse_args()
    scope = read_csv(HERE / "scope.csv")
    groups = {
        row["case_id"]: row["benchmark_group_id"]
        for row in read_csv(args.release_data / "cases.csv")
    }
    unreliable = [
        row for row in read_csv(args.release_data / "markets.csv")
        if row["t_news_reliable"].lower() == "false"
    ]
    if Counter(map(scope_key, unreliable)) != Counter(map(scope_key, scope)):
        parser.error("Frozen release and preregistered scope do not match.")
    keys = {(row["case_id"], row["condition_id"]) for row in scope}
    if len(keys) != len(scope) or len(keys) != 356 or len({case for case, _ in keys}) != 12:
        parser.error("Expected 356 distinct (case_id, condition_id) rows across 12 cases.")
    if {row["t_news_market_method"] for row in scope} - set(METHODS):
        parser.error("Unexpected cut method in A72 scope.")

    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow((
        "subset", "case_id", "benchmark_group_id", "market_rows",
        "distinct_conditions", "cases", "independent_groups", *METHODS,
    ))
    for subset, excluded in (("all", set()), ("without_headline_groups", HEADLINE_GROUPS)):
        by_case = {}
        for row in scope:
            case = row["case_id"]
            if groups[case] not in excluded:
                by_case.setdefault(case, []).append(row)

        for case, rows in sorted(by_case.items()):
            counts = Counter(row["t_news_market_method"] for row in rows)
            writer.writerow((subset, case, groups[case], len(rows), len(rows), 1, 1,
                             *(counts[method] for method in METHODS)))
        rows = [row for case_rows in by_case.values() for row in case_rows]
        counts = Counter(row["t_news_market_method"] for row in rows)
        writer.writerow((
            subset, "", "", len(rows), len({row["condition_id"] for row in rows}),
            len(by_case), len({groups[case] for case in by_case}),
            *(counts[method] for method in METHODS),
        ))


if __name__ == "__main__":
    main()

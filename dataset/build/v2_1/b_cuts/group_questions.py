"""Generate the pre-search A72 question grouping from frozen scope metadata."""

import csv
import sys

from scope_counts import HERE, read_csv


def question_group(row):
    case = row["case_id"]
    question = row["question"].strip().lower()
    if case == "tweet-count-self-2026-03":
        return "post-count-" + row["deadline_utc"][:10]
    if not question:
        return "withheld-question"
    if case == "ballon-dor-2026":
        return "ballon-head-to-head" if "finish higher" in question else "ballon-winner"
    if case == "biden-pardons":
        return "outgoing-presidential-pardon"
    if case == "fed-chair-nomination-2026":
        return "fed-no-nomination" if "nominate no one" in question else "fed-chair-nominee"
    if case == "ftx-sbf":
        if "pardon" in question:
            return "outgoing-presidential-pardon"
        if "sentenced" in question:
            return "ftx-sentence-length"
        for quarter in range(1, 5):
            if f"q{quarter}" in question:
                return f"ftx-payout-quarter-{quarter}"
        if "doesn't start payouts" in question:
            return "ftx-no-payout-2024"
    if case == "mstr-btc-sale":
        for period in ("in 2025", "march 31", "may 31", "june 30", "december 31"):
            if period in question:
                return "strategy-sale-" + period.replace(" ", "-")
    if case == "trump-pardon-cz-2025":
        return "2025-presidential-pardon"
    if case == "romania-2024":
        return "romania-2024-winner"
    if case == "spotify-wrapped-2025" and "third most streamed" in question:
        return "spotify-2025-global-third-artist"
    if case in {"draftkings-pm-launch", "inca-dior-director-2025", "openai-browser-2025-10"}:
        return case
    raise ValueError(f"Unhandled question: {case}, {row['condition_id']}")


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("case_id", "condition_id", "question_group"))
    for row in read_csv(HERE / "scope.csv"):
        writer.writerow((row["case_id"], row["condition_id"], question_group(row)))


if __name__ == "__main__":
    main()

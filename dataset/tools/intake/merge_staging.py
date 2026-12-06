"""Carry newly discovered candidates into an existing intake review branch."""

import argparse
from pathlib import Path

from staged_extraction import CLAIM_COLS, validate_claims
from weekly_intake import ITEM_COLS, QLOG_COLS, read, validate, write


def merge(stage, incoming):
    files = {
        "pending.csv": ITEM_COLS,
        "claim_proposals.csv": CLAIM_COLS,
        "query_log.csv": QLOG_COLS,
    }
    staged = {name: read(stage / name, columns) if (stage / name).exists() else []
              for name, columns in files.items()}
    discovered = {name: read(incoming / name, columns) for name, columns in files.items()}
    prior_urls = {row["url"] for row in staged["pending.csv"]}
    added = [row for row in discovered["pending.csv"] if row["url"] not in prior_urls]
    if not added:
        return 0
    new_urls = {row["url"] for row in added}
    staged["pending.csv"].extend(added)
    staged["claim_proposals.csv"].extend(
        row for row in discovered["claim_proposals.csv"] if row["url"] in new_urls
    )
    staged["query_log.csv"].extend(
        row for row in discovered["query_log.csv"] if row not in staged["query_log.csv"]
    )
    errors = validate(staged["pending.csv"])
    if errors:
        raise ValueError("Invalid merged staging: " + "; ".join(errors))
    validate_claims(staged["claim_proposals.csv"], staged["pending.csv"])
    stage.mkdir(parents=True, exist_ok=True)
    for name, columns in files.items():
        write(stage / name, columns, staged[name])
    return len(added)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("incoming", type=Path)
    args = parser.parse_args()
    print(f"Added {merge(args.stage, args.incoming)} pending candidates")

"""Run the shipped intake without any writes under tools/."""

import contextlib
import csv
import io
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATASET = HERE.parents[2]
RUNNER = DATASET / "tools" / "intake" / "weekly_intake.py"


def write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    argv = sys.argv
    try:
        sys.argv = [str(RUNNER), "--dry-run"]
        with contextlib.redirect_stdout(io.StringIO()):
            result = runpy.run_path(str(RUNNER), run_name="__main__")
    finally:
        sys.argv = argv

    write_csv(HERE / "intake_query_log.csv", result["QLOG_COLS"], result["new_log"])
    fields = ["query_id", "claim_date", "url"]
    candidates = [{key: row[key] for key in fields} for row in result["new_items"]]
    write_csv(HERE / "intake_candidates.csv", fields, candidates)
    print(f"{len(result['new_log'])} queries; {len(candidates)} candidate URL(s)")


if __name__ == "__main__":
    main()

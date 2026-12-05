"""Fetch public derived source documents and retain only retrieval metadata."""

import argparse
import csv
import re
from concurrent.futures import ThreadPoolExecutor

from read_queue import fetch, redact
from run_intake import HERE, write_csv

FIELDS = ["query_id", "attempted_utc", "http_status", "fetch_status", "read_via", "published_date"]
NAMES_OR_TITLES = re.compile(r"\b[A-Z][a-z]+(?:[ -][A-Z][a-z]+)+\b")
ADDRESS = re.compile(r"\b0x[0-9a-fA-F]{40}\b")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inspect", action="store_true")
    parser.add_argument("--only", nargs="+", help="fetch and update just these query ids")
    args = parser.parse_args()
    output = HERE / "direct_observed.csv"
    with (HERE / "derived_queries.csv").open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    observed = {}
    if args.only:
        wanted = set(args.only)
        if not wanted <= {row["query_id"] for row in rows}:
            parser.error("unknown query id in --only")
        rows = [row for row in rows if row["query_id"] in wanted]
        if output.exists():
            with output.open(newline="", encoding="utf-8") as stream:
                observed = {row["query_id"]: row for row in csv.DictReader(stream)}
    with ThreadPoolExecutor(max_workers=6) as executor:
        responses = list(executor.map(fetch, [row["url"] for row in rows]))
    for row, response in zip(rows, responses, strict=True):
        result = {"query_id": row["query_id"], **{k: response[k] for k in FIELDS[1:]}}
        observed[row["query_id"]] = result
        if args.inspect:
            body = response["text"]
            safe = NAMES_OR_TITLES.sub("[name or title]", redact(body))
            print(result, flush=True)
            if safe:
                print(safe[:5500], flush=True)
                print("address count:", len(set(ADDRESS.findall(body))), flush=True)
    write_csv(output, FIELDS, [observed[q] for q in sorted(observed)])
    print(f"{len(rows)} documents attempted")


if __name__ == "__main__":
    main()

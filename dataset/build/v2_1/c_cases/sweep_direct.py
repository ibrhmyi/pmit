"""Fetch public derived source documents and retain only retrieval metadata."""

import argparse
import csv
import re
from concurrent.futures import ThreadPoolExecutor

from read_queue import fetch, redact, url_hash
from run_intake import HERE, write_csv

FIELDS = ["query_id", "attempted_utc", "http_status", "fetch_status", "read_via", "published_date",
          "response_sha256", "url_sha256"]
NAMES_OR_TITLES = re.compile(r"\b[A-Z][a-z]+(?:[ -][A-Z][a-z]+)+\b")
ADDRESS = re.compile(r"\b0x[0-9a-fA-F]{40}\b")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inspect", action="store_true")
    parser.add_argument("--only", nargs="+", help="fetch just these query ids")
    parser.add_argument("snapshot", help="new filename stem for an immutable fetch snapshot")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9_-]+", args.snapshot):
        parser.error("invalid snapshot name")
    output = HERE / f"{args.snapshot}.csv"
    if output.exists():
        parser.error("snapshot already exists")
    with (HERE / "derived_queries.csv").open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    observed = {}
    if args.only:
        wanted = set(args.only)
        if not wanted <= {row["query_id"] for row in rows}:
            parser.error("unknown query id in --only")
        rows = [row for row in rows if row["query_id"] in wanted]
    with ThreadPoolExecutor(max_workers=6) as executor:
        responses = list(executor.map(fetch, [row["url"] for row in rows]))
    for row, response in zip(rows, responses, strict=True):
        result = {"query_id": row["query_id"], "url_sha256": url_hash(row["url"]),
                  **{k: response[k] for k in FIELDS[1:-1]}}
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

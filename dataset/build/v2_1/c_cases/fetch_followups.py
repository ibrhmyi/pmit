"""Capture immutable HTTP follow-up attempts without retaining response bodies."""

import argparse
import csv
import re
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

from read_queue import QUEUE, fetch, redact, url_hash
from run_intake import DATASET, HERE, write_csv

FIELDS = ["query_id", "target", "source_host", "url_sha256", "attempted_utc",
          "http_status", "fetch_status", "published_date", "response_sha256"]
NAMES_OR_TITLES = re.compile(r"\b[A-Z][a-z]+(?:[ -][A-Z][a-z]+)+\b")


def read(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def targets(plan):
    direct = [(r["query_id"], r["query_id"], r["query"]) for r in plan if r["channel"] == "direct"]
    claims = read(DATASET / "release" / "data" / "claims.csv")
    direct.extend(("H21", row["claim_id"], row["url"]) for row in claims
                  if re.fullmatch(r"CL(?:009[89]|010[0-6])", row["claim_id"]))
    direct.extend(("QRETRY", str(i), row["url"]) for i, row in enumerate(read(QUEUE), 1))
    return direct


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", help="unused filename stem under c_cases")
    parser.add_argument("--inspect", action="store_true")
    parser.add_argument("--additional", action="store_true", help="use the preregistered additional direct targets")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9_-]+", args.snapshot):
        parser.error("invalid snapshot name")
    path = HERE / f"{args.snapshot}.csv"
    if path.exists():
        parser.error("choose a new snapshot name; historical attempts are immutable")
    plan = read(HERE / "followup_queries.csv")
    wanted = ([(r["query_id"], r["target"], r["url"]) for r in read(HERE / "additional_targets.csv")]
              if args.additional else targets(plan))
    urls = list(dict.fromkeys(url for _, _, url in wanted))
    with ThreadPoolExecutor(max_workers=8) as pool:
        responses = dict(zip(urls, pool.map(fetch, urls), strict=True))
    anchor = next((url for query, _, url in wanted if query == "H01"), None)
    if anchor:
        links = list(dict.fromkeys(responses[anchor]["document_links"]))
        if len(links) == 1:
            wanted.append(("H02", "H02", links[0]))
            responses[links[0]] = fetch(links[0])
            if args.inspect:
                print("Public CFTC order URL:", links[0], flush=True)
        else:
            print(f"H02 unresolved: expected one linked order and found {len(links)}", flush=True)
    results = []
    for query, target, url in wanted:
        answer = responses[url]
        row = {"query_id": query, "target": target, "source_host": urlsplit(url).netloc,
               "url_sha256": url_hash(url), **{k: answer[k] for k in FIELDS[4:]}}
        results.append(row)
        if args.inspect and query != "QRETRY":
            print(row, flush=True)
            print(NAMES_OR_TITLES.sub("[name or title]", redact(answer["text"]))[:950], flush=True)
    write_csv(path, FIELDS, results)
    print(f"{len(results)} mapped HTTP attempts; {len(urls)} distinct inputs")


if __name__ == "__main__":
    main()

"""Rebuild the A73 ledger and staging CSVs from recorded, reviewed observations."""

import argparse
import csv
import json
import math
from collections import Counter

from run_intake import DATASET, HERE, write_csv

STAGING = DATASET / "v2" / "staging" / "v2_1"
QUERY_FIELDS = ["utc", "query_id", "source", "query", "n_hits", "n_screened",
                "n_included", "n_excluded", "notes", "phase"]
SCREEN_FIELDS = ["url", "query_id", "decision", "reason_code", "case_key",
                 "claim_date", "read_level", "read_via", "evidence_query_id", "notes"]
DOMINANT_GROUPS = {"bubblemaps-military-cluster", "zachxbt-axiom-2026-02"}
FREEZE = "2026-11-30"


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def by_id(filename):
    rows = read_csv(HERE / filename)
    result = {row["query_id"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError(f"duplicate query id: {filename}")
    return result


def screen(review, derived):
    attributed = {r["evidence_query_id"]: r["query_id"] for r in read_csv(HERE / "screen_query_by_review.csv")}
    screened = []
    for q, row in review.items():
        if not row["decision"]:
            continue
        if row["source_date"] and row["source_date"] < FREEZE:
            raise ValueError(f"pre-freeze candidate: {q}")
        if row["decision"] == "include" and row["read_level"] != "page":
            raise ValueError(f"snippet-only inclusion: {q}")
        if row["decision"] in {"include", "exclude"} and not row["reason_code"]:
            raise ValueError(f"missing reason code: {q}")
        screened.append({
            "url": derived[q]["url"],
            "query_id": attributed[q],
            "decision": row["decision"],
            "reason_code": row["reason_code"],
            "case_key": row["case_key"],
            "claim_date": row["source_date"],
            "read_level": row["read_level"],
            "read_via": row["read_via"],
            "evidence_query_id": q,
            "notes": row["notes"],
        })
    if len({r["url"] for r in screened}) != len(screened):
        raise ValueError("duplicate screened URL")
    return screened


def query_log(plan, web, listing, derived, direct, review, extra, screening):
    def log(q, utc, source, query, hits, notes, phase):
        decisions = Counter(r["decision"] for r in screening if r["query_id"] == q)
        if hits == "" and decisions:
            raise ValueError(f"attach screen results to the accessible query: {q}")
        if hits != "" and sum(decisions.values()) > int(hits):
            raise ValueError(f"more screening decisions than hits: {q}")
        return dict(zip(QUERY_FIELDS, [utc, q, source, query, hits,
                                       sum(decisions.values()) if hits != "" else "",
                                       decisions["include"] if hits != "" else "",
                                       decisions["exclude"] if hits != "" else "",
                                       notes, phase], strict=True))

    queries = read_csv(HERE / "intake_query_log.csv")
    web_urls = read_csv(HERE / "web_hits_observed.csv")
    seen = {r["url"] for r in read_csv(HERE / "intake_candidates.csv")}
    for q, row in plan.items():
        observed = (web if row["channel"] == "web_search" else listing)[q]
        hits = [r["url"] for r in web_urls if r["query_id"] == q]
        if row["channel"] == "web_search" and observed["n_hits"] and len(hits) != int(observed["n_hits"]):
            raise ValueError(f"search snapshot count mismatch: {q}")
        repeats = sum(url in seen for url in hits)
        seen.update(hits)
        notes = observed["notes"] + (f"; {repeats} repeat URL(s)" if repeats else "")
        queries.append(log(q, observed["utc"], row["source"], row["query"],
                           observed["n_hits"], notes, f"a73_{row['block']}"))
    for q, row in derived.items():
        observed, checked = direct[q], review[q]
        accessible = observed["fetch_status"] == "text_retrieved" and checked["read_level"] != "profile"
        notes = f"{row['parent_query_id']}; {observed['fetch_status']}; {checked['notes']}"
        queries.append(log(q, observed["attempted_utc"], row["source"], row["url"],
                           1 if accessible else "", notes, "a73_derived"))
    for q, row in extra.items():
        queries.append(log(q, row["utc"], row["source"], row["query"], row["n_hits"],
                           f"{row['parent_query_id']}; {row['notes']}", "a73_derived"))
    known_queries = {row["query_id"] for row in queries}
    if len(known_queries) != len(queries) or any(r["query_id"] not in known_queries for r in screening):
        raise ValueError("invalid query log or unlogged screening row")
    return queries


def stage():
    inputs = json.loads((HERE / "staging_inputs.json").read_text(encoding="utf-8"))
    groups = inputs["a37_group_by_new_case"]
    if set(groups) != {r["case_id"] for r in inputs["cases"] if r["dedupe"] == "new_case"}:
        raise ValueError("every new staged case needs a reviewed A37 group")
    if not all(groups.values()):
        raise ValueError("missing case group id")
    for table in ("cases", "claims", "wallets"):
        with (STAGING.parent / f"{table}_B.csv").open(newline="", encoding="utf-8") as stream:
            fields = next(csv.reader(stream))
        write_csv(STAGING / f"{table}_v21.csv", fields, inputs[table])
    return inputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    review, derived = by_id("source_review.csv"), by_id("derived_queries.csv")
    screening = screen(review, derived)
    plan = by_id("sweep_queries.csv")
    log = query_log(plan, by_id("web_search_observed.csv"), by_id("listing_observed.csv"),
                    derived, by_id("direct_observed.csv"), review, by_id("extra_queries.csv"),
                    screening)
    write_csv(HERE / "query_log.csv", QUERY_FIELDS, log)
    write_csv(STAGING / "screening_v21.csv", SCREEN_FIELDS, screening)
    staged = stage()
    groups = set(staged["a37_group_by_new_case"].values())
    page_reads = read_csv(STAGING / "page_reads_v21.csv")
    primary = [r for r in log if r["query_id"] in plan]
    last = primary[-math.ceil(len(primary) * 0.1):]
    summary = {
        "queue_rows": len(page_reads),
        "queue_distinct_urls": len({r["url_sha256"] for r in page_reads if r["url_sha256"]}),
        "queue_outcomes": dict(Counter(r["read_status"] for r in page_reads)),
        "intake_candidates": len(read_csv(HERE / "intake_candidates.csv")),
        "queries_logged": len(log),
        "queries_without_usable_hit_count": sum(r["n_hits"] == "" for r in log),
        "screen_decisions": dict(Counter(r["decision"] for r in screening)),
        "staged_rows": {table: len(staged[table]) for table in ("cases", "claims", "wallets")},
        "staged_independent_groups": len(groups),
        "staged_independent_groups_without_dominant_groups": len(groups - DOMINANT_GROUPS),
        "stopping_tail_query_ids": [r["query_id"] for r in last],
        "stopping_tail_complete_and_without_inclusions": all(
            r["n_hits"] != "" and not r["n_included"] for r in last
        ),
    }
    (HERE / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

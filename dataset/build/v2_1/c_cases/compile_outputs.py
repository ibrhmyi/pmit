"""Rebuild the A73 ledger and staging CSVs from recorded, reviewed observations."""

import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from datetime import datetime

from read_queue import url_hash
from run_intake import DATASET, HERE, write_csv

STAGING = DATASET / "v2" / "staging" / "v2_1"
QUERY_FIELDS = ["utc", "query_id", "source", "query", "n_hits", "n_screened",
                "n_included", "n_excluded", "notes", "phase", "n_first_urls"]
SCREEN_FIELDS = ["url", "query_id", "decision", "reason_code", "case_key",
                 "claim_date", "read_level", "read_via", "evidence_query_id", "notes"]
DOMINANT_GROUPS = {"bubblemaps-military-cluster", "zachxbt-axiom-2026-02"}
FREEZE = "2026-11-30"
ROUND2_SNAPSHOTS = (
    "archive_check", "browser_observed", "cftc_observed", "confirm_observed",
    "doj_observed", "last_observed", "mirror_observed", "official_observed",
    "remaining_observed", "review_observed", "target_observed",
)
RETRY_OF = {
    "B05": "B05", "T31": "B05", "U28": "B05",
    "H04": "H04", "B06": "H04", "B07": "H04", "U27": "H04",
    "B08": "C10", "U45": "C10", "B09": "H13", "U44": "H13",
    "B10": "H12", "U43": "H12", "U35": "C04",
}


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def by_id(filename):
    rows = read_csv(HERE / filename)
    result = {row["query_id"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError(f"duplicate query id: {filename}")
    return result


def screen(review, urls, first):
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
            "url": urls[q],
            "query_id": first[url_hash(urls[q])],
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


def round2_observations():
    grouped = defaultdict(list)
    for snapshot in ROUND2_SNAPSHOTS:
        for row in read_csv(HERE / f"round2_{snapshot}.csv"):
            grouped[row["query_id"]].append(row)
    return grouped


def query_log(review):
    tennis = read_csv(HERE / "review_tennis_screen.csv")
    review = review | {r["evidence_query_id"]: r | {
        "read_level": "page", "read_via": "chrome",
        "case_key": "tennis-hua-hin-qualifying-2026-11-15" if r["lead"] == "hua-hin" else "",
    } for r in tennis}
    queries, hits = {}, defaultdict(list)
    primary, parents = [], {}
    urls = {}

    def log(q, utc, source, query, count, notes, block):
        if q in queries:
            raise ValueError(f"duplicate query: {q}")
        queries[q] = dict(utc=utc, query_id=q, source=source, query=query,
                          n_hits=count, notes=notes, phase=f"a73_{block}")
        if block in {"core", "reserve"}:
            primary.append(q)

    for row in read_csv(HERE / "web_hits_observed.csv"):
        url = row["url"]
        hits[row["query_id"]].append(url.removeprefix("sha256:") if url.startswith("sha256:") else url_hash(url))
    for row in read_csv(HERE / "review_search_hits.csv"):
        hits[row["query_id"]].append(row["url_sha256"])
    hits["C06"].extend(url_hash(f"https://www.cftc.gov/PressRoom/PressReleases/{n}-26")
                       for n in range(9332, 9335))
    original = by_id("web_search_observed.csv") | by_id("listing_observed.csv")
    by_direct = by_id("direct_observed.csv")
    for q, row in by_id("sweep_queries.csv").items():
        observed = original[q]
        log(q, observed["utc"], row["source"], row["query"], observed["n_hits"],
            observed["notes"], row["block"])
    for q, row in by_id("derived_queries.csv").items():
        observed, checked = by_direct[q], review[q]
        urls[q] = row["url"]
        parent = "C06" if q == "D09" else row["parent_query_id"]
        parents[q] = parent
        hits[q].append(url_hash(urls[q]))
        accessible = checked["read_level"] == "page"
        log(q, observed["attempted_utc"], row["source"], urls[q], 1 if accessible else "",
            f"{parent}; {observed['fetch_status']}; {checked['notes']}", "derived")
    for q, row in by_id("extra_queries.csv").items():
        if q == "F03":
            hits[q].append(hits["C08"][2])
        elif row["parent_query_id"] in urls:
            hits[q].append(url_hash(urls[row["parent_query_id"]]))
        log(q, row["utc"], row["source"], row["query"], row["n_hits"],
            f"{row['parent_query_id']}; {row['notes']}", "verification")
    http, reader = defaultdict(list), defaultdict(list)
    for filename in ("review_http.csv", "review_additional_http.csv"):
        for row in read_csv(HERE / filename):
            http[row["query_id"]].append(row)
    for row in read_csv(HERE / "page_reader_attempts.csv"):
        reader[row["query_id"]].append(row)
    search = by_id("review_search_observed.csv")
    local_checks = by_id("review_local_checks.csv")
    for q, row in by_id("followup_queries.csv").items():
        records = http[q] or reader[q]
        checked = review.get(q, {}).get("notes", "")
        if q in search:
            observed = search[q]
            utc, count, note = observed["utc"], observed["n_hits"], observed["status"]
        elif records:
            utc = min(r["attempted_utc"] for r in records)
            statuses = Counter(r.get("fetch_status", r.get("status")) for r in records)
            note = "; ".join(f"{k}: {v}" for k, v in statuses.items())
            good = {r["url_sha256"] for r in records
                    if r.get("fetch_status", r.get("status")) in {"text_retrieved", "read"}}
            # Queue retries and grouped sources are not discovery results.
            count = len(good) if good else ""
            if row["channel"] in {"direct", "anchor"}:
                hits[q].extend(r["url_sha256"] for r in records)
        else:
            verified = local_checks.get(q, {})
            utc, count, note = verified.get("utc", ""), verified.get("n_hits", ""), verified.get("notes", "")
        if row["channel"] == "direct":
            urls[q] = row["query"]
        block = row["block"] if row["channel"] not in {"claim_urls", "local_snapshot"} else "verification"
        log(q, utc, row["source"], row["query"], count,
            "; ".join(filter(None, (note, checked, "queue " + row["queue_rows"] if row["queue_rows"] else ""))), block)
    for q, row in by_id("additional_targets.csv").items():
        (observed,) = http[q]
        parents[q] = row["target"].split()[0]
        checked = review[q]["notes"]
        hits[q].append(observed["url_sha256"])
        log(q, observed["attempted_utc"], row["target"], row["url"],
            1 if observed["fetch_status"] == "text_retrieved" else "",
            f"{observed['fetch_status']}; {checked}", "derived")

    round2_search = {}
    for part in ("search", "current", "alternative", "complaint"):
        search_file = "round2_search_observed.csv" if part == "search" else f"round2_{part}_search.csv"
        round2_search.update(by_id(search_file))
        hit_file = "round2_search_hits.csv" if part == "search" else f"round2_{part}_hits.csv"
        for row in read_csv(HERE / hit_file):
            hits[row["query_id"]].append(row["url_sha256"])
    round2_http = round2_observations()
    round2_review = by_id("round2_source_review.csv")
    for q, row in by_id("round2_queries.csv").items():
        records = round2_http[q]
        checked = round2_review.get(q, {"n_hits": "", "observation": ""})
        if q in round2_search:
            observed = round2_search[q]
            utc, count, status = observed["utc"], observed["n_hits"], observed["status"]
        else:
            utc = min(r["attempted_utc"] for r in records)
            count = checked["n_hits"]
            status = "; ".join(f"{key}: {n}" for key, n in Counter(r["status"] for r in records).items())
            if row["channel"] == "browser":
                hits[q].append(url_hash(row["query"]))
        log(q, utc, row["source"], row["query"], count,
            "; ".join(filter(None, (status, checked["observation"]))), row["block"])
    for q, row in by_id("round2_targets.csv").items():
        records = round2_http[q]
        checked = round2_review[q]
        urls[q], parents[q] = row["url"], row["parent_query_id"]
        digest = url_hash(row["url"])
        if not records or any(r["url_sha256"] != digest for r in records):
            raise ValueError(f"missing or stale round-two source attempt: {q}")
        if checked["n_hits"] and not any(r["status"] in {"text_visible", "text_retrieved"} for r in records):
            raise ValueError(f"reviewed round-two source has no substantive response: {q}")
        hits[q].append(digest)
        status = "; ".join(f"{key}: {n}" for key, n in Counter(r["status"] for r in records).items())
        log(q, min(r["attempted_utc"] for r in records), row["source"], row["url"],
            checked["n_hits"], f"{parents[q]}; {status}; {checked['observation']}", "derived")

    court_sources = (by_id("review_source_attempts.csv") | by_id("review_retry_attempts.csv") |
                     by_id("review_core_last_attempts.csv"))
    court_queries = by_id("review_source_decisions.csv")
    sports_search = by_id("review_search_attempts.csv") | by_id("review_late_search_attempts.csv")
    for filename in ("review_search_ordered.csv", "review_late_search_ordered.csv"):
        for hit in read_csv(HERE / filename):
            hits[hit["query_id"]].append(hit["url_sha256"])
    queue_attempts = {"U41": read_csv(HERE / "review_queue_recapture.csv"),
                      "U42": read_csv(HERE / "review_queue_reader.csv")}
    api = defaultdict(list)
    for part in ("tennis", "verified", "v2", "exact"):
        for row in read_csv(HERE / f"review_{part}_api.csv"):
            if row["utc"] and row["result"] != "fill":
                api[row["query_id"]].append(row)
    for q, row in by_id("review_queries.csv").items():
        channel, query = row["channel"], row["query"]
        checked = court_queries.get(q, {"n_hits": "", "notes": ""})
        note = checked["notes"]
        if q in sports_search:
            search_row = sports_search[q]
            utc, n_hits = search_row["utc"], search_row["n_hits"]
        elif q in court_sources:
            attempt = court_sources[q]
            if attempt["url_sha256"] != url_hash(query):
                raise ValueError(f"stale review source: {q}")
            utc, n_hits = attempt["attempted_utc"], checked["n_hits"]
            note = f"{attempt['status']}; {note}"
            urls[q] = query
            hits[q].append(attempt["url_sha256"])
        elif q in api:
            utc, n_hits = min(r["utc"] for r in api[q]), ""
            note = "; ".join(f"HTTP {status}: {n}" for status, n in Counter(r["status"] for r in api[q]).items())
        elif q in queue_attempts:
            attempts = queue_attempts[q]
            utc = min(r["attempted_utc"] for r in attempts)
            statuses = Counter(r.get("fetch_status", r.get("status")) for r in attempts)
            n_hits = sum(statuses[s] for s in ("read", "text_retrieved"))
            note = "; ".join(f"{status}: {n}" for status, n in statuses.items())
        else:
            utc, n_hits = "", ""
        block = "core" if q in {"U3", "U24", "U25", "U26", "U32", "U33", "U39", "U40"} else "verification"
        log(q, utc, channel, query, n_hits, note, block)

    first = {}
    for q, row in sorted(queries.items(), key=lambda item: (not item[1]["utc"], execution(item[1]) if item[1]["utc"] else None)):
        unique = set(hits[q])
        repeats = sum(digest in first for digest in unique)
        for digest in unique:
            first.setdefault(digest, q)
        row["n_first_urls"] = len(unique) - repeats if unique else ""
        if repeats:
            row["notes"] += f"; {repeats} repeat URL(s)"
        if (q in original and q != "C06" or q in search or q in round2_search or q in sports_search) and row["n_hits"] != "":
            if len(hits[q]) != int(row["n_hits"]):
                raise ValueError(f"search snapshot count mismatch: {q}")
    screening = screen(review, urls, first)
    for q, row in queries.items():
        decisions = Counter(r["decision"] for r in screening if r["query_id"] == q)
        n = sum(decisions.values())
        if n and (row["n_hits"] == "" or n > int(row["n_hits"])):
            raise ValueError(f"uncredited screening decision: {q}")
        row.update(n_screened=n if row["n_hits"] != "" else "",
                   n_included=decisions["include"] if row["n_hits"] != "" else "",
                   n_excluded=decisions["exclude"] if row["n_hits"] != "" else "")
    return list(queries.values()), screening, [r for q, r in queries.items() if q in primary or q in RETRY_OF], parents


def validate_staging(inputs, screening):
    data = DATASET / "release" / "data"
    released_cases = {r["case_id"]: r["benchmark_group_id"] for r in read_csv(data / "cases.csv")}
    existing_claims = {r["claim_id"]: r["case_id"] for r in read_csv(data / "claims.csv")}
    new_cases = {r["case_id"]: r for r in inputs["cases"]}
    if len(new_cases) != len(inputs["cases"]) or new_cases.keys() & released_cases.keys():
        raise ValueError("duplicate new case ID")
    new_claims = inputs["claims"]
    if len({r["claim_id"] for r in new_claims}) != len(new_claims):
        raise ValueError("duplicate staged claim ID")
    claimed_new = set()
    referenced_existing = set()
    new_query_ids = set()
    matched_claims = set()
    for row in screening:
        if row["decision"] != "include":
            continue
        matches = [r for r in new_claims if (r["url"], r["case_id"], r["claim_date"]) ==
                   (row["url"], row["case_key"], row["claim_date"])]
        if not matches:
            raise ValueError(f"unmatched included screening row: {row['url']}")
        for claim in matches:
            case = claim["case_id"]
            matched_claims.add(claim["claim_id"])
            if claim["dedupe"] == "new_case" and case in new_cases and row["reason_code"] != "INC_EXISTING_NEW_INFO":
                claimed_new.add(case)
                new_query_ids.add(row["query_id"])
            elif (claim["dedupe"] == "new_claim_existing_case" and case in released_cases
                  and row["reason_code"] == "INC_EXISTING_NEW_INFO"):
                if claim.get("v1_claim_id") and existing_claims.get(claim["v1_claim_id"]) != case:
                    raise ValueError(f"prior claim does not belong to case: {case}")
                referenced_existing.add(case)
            else:
                raise ValueError(f"invalid inclusion/dedupe pair: {claim['claim_id']}")
    if matched_claims != {r["claim_id"] for r in new_claims} or claimed_new != new_cases.keys():
        raise ValueError("staged rows without matching inclusion")
    claim_cases = {r["claim_id"]: r["case_id"] for r in new_claims}
    for wallet in inputs["wallets"]:
        if claim_cases.get(wallet["claim_id"]) != wallet["case_key"]:
            raise ValueError("staged wallet has no matching staged claim")

    groups = inputs["a37_group_by_new_case"]
    existing_groups = inputs["a37_group_by_existing_case"]
    if (groups.keys() != new_cases.keys() or not all(groups.values())
            or any(r["dedupe"] != "new_case" for r in new_cases.values())
            or existing_groups.keys() != referenced_existing
            or inputs["markets_by_new_case"].keys() != new_cases.keys()):
        raise ValueError("unreviewed A37 case mapping")
    markets = read_csv(data / "markets.csv")
    for case, records in inputs["markets_by_new_case"].items():
        for row in records:
            if not (row["condition_id"] or row["event_id"]):
                raise ValueError(f"market missing condition/event ID: {case}")
            markets.append(dict(row, case_id=case))
    roots = {c: c for c in released_cases.keys() | new_cases.keys()}

    def root(case):
        while roots[case] != case:
            case = roots[case]
        return case

    owners = {}
    for row in markets:
        case = row["case_id"]
        if case not in roots:
            continue
        for field in ("condition_id", "event_id"):
            key = (field, row[field].casefold().strip())
            if key[1]:
                prior = owners.setdefault(key, case)
                roots[root(case)] = root(prior)
    members = defaultdict(set)
    for case in roots:
        members[root(case)].add(case)
    component_groups = {}
    for case in new_cases.keys() | referenced_existing:
        component = members[root(case)]
        released = {released_cases[c] for c in component & released_cases.keys() if released_cases[c]}
        assigned = groups[case] if case in groups else existing_groups[case]
        if ((released and released != {assigned}) or (not released and assigned in released_cases.values())
                or (case in existing_groups and not released)):
            raise ValueError(f"A37 component does not match the released group: {case}")
        if component_groups.setdefault(root(case), assigned) != assigned:
            raise ValueError(f"multiple group IDs for one A37 component: {case}")
    if len(set(component_groups.values())) != len(component_groups):
        raise ValueError("one A37 group ID covers multiple disconnected components")
    independent = {groups[c] for c in new_cases if not members[root(c)] & released_cases.keys()}
    return independent, new_query_ids


def validate_claim_evidence(inputs):
    attempts = by_id("review_source_attempts.csv") | by_id("review_retry_attempts.csv")
    claims = {r["claim_id"]: r for r in inputs["claims"]}
    evidence = read_csv(HERE / "review_claim_evidence.csv")
    if Counter(r["claim_id"] for r in evidence) != Counter(claims.keys()):
        raise ValueError("staged claim lacks a unique evidence record")
    for row in evidence:
        capture = attempts[row["query_id"]]
        if (row["capture_url"] != claims[row["claim_id"]]["url"]
                or url_hash(row["capture_url"]) != capture["url_sha256"]
                or (row["utc"], row["http_status"], row["sha256"]) != (
                    capture["attempted_utc"], capture["http_status"], capture["rendered_sha256"])
                or not row["redacted_excerpt"]):
            raise ValueError(f"stale staged claim evidence: {row['claim_id']}")


def stage(screening):
    inputs = json.loads((HERE / "staging_inputs.json").read_text(encoding="utf-8"))
    groups, new_queries = validate_staging(inputs, screening)
    validate_claim_evidence(inputs)
    for table in ("cases", "claims", "wallets"):
        with (STAGING.parent / f"{table}_B.csv").open(newline="", encoding="utf-8") as stream:
            fields = next(csv.reader(stream))
        write_csv(STAGING / f"{table}_v21.csv", fields, inputs[table])
    return inputs, groups, new_queries


def logical_queries(primary):
    attempts = defaultdict(list)
    for row in primary:
        attempts[RETRY_OF.get(row["query_id"], row["query_id"])].append(row)

    logical = []
    for q, rows in attempts.items():
        plan = next(r for r in rows if r["query_id"] == q)
        successful = [r for r in rows if r["utc"] and r["n_hits"] != ""]
        executed = [r for r in rows if r["utc"]]
        evidence = (min(successful, key=execution) if successful else
                    max(executed, key=execution) if executed else plan)
        logical.append(evidence | {"query_id": q, "phase": plan["phase"],
                                   "evidence_query_id": evidence["query_id"]})
    return logical


def execution(row):
    return datetime.fromisoformat(row["utc"].replace("Z", "+00:00"))


def stopping(primary, new_queries):
    logical = logical_queries(primary)
    core = [r for r in logical if r["phase"] == "a73_core"]
    reserve = [r for r in logical if r["phase"] == "a73_reserve"]
    core_executed = sorted((r for r in core if r["utc"]), key=execution)
    reserve_executed = sorted((r for r in reserve if r["utc"]), key=execution)
    discovery = {RETRY_OF.get(q, q) for q in new_queries}

    def tail(rows):
        size = math.ceil(len(rows) * 0.1)
        return rows[-size:] if size else []

    def no_new_case(rows):
        return not any(r["query_id"] in discovery for r in rows)

    def complete(rows):
        return bool(rows) and all(r["utc"] and r["n_hits"] != "" for r in rows)

    core_done = complete(core)
    core_tail = tail(core_executed)
    reserve_required = not no_new_case(core_tail)
    reserve_attempted = [r["query_id"] for r in reserve_executed]
    prefix = []
    final_tail = core_tail
    satisfied_at = core_executed[-1]["query_id"] if core_done and complete(core_tail) and not reserve_required else ""
    if core_done and reserve_required:
        for planned, actual in zip(reserve, reserve_executed):
            if planned["query_id"] != actual["query_id"] or execution(actual) < execution(core_executed[-1]):
                break
            prefix.append(actual)
            final_tail = tail(core_executed + prefix)
            if complete(prefix) and no_new_case(final_tail):
                satisfied_at = actual["query_id"]
                break
    return {
        "core_complete": core_done,
        "core_incomplete_query_ids": [r["query_id"] for r in core if not complete([r])],
        "core_tail_query_ids": [r["query_id"] for r in core_tail],
        "reserve_required_by_core_tail": reserve_required,
        "reserve_queries_attempted": reserve_attempted,
        "stopping_tail_query_ids": [r["query_id"] for r in final_tail],
        "stopping_satisfied_at": satisfied_at,
        "stopping_rule_met": bool(satisfied_at) and len(prefix) == len(reserve_executed),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    log, screening, primary, parents = query_log(by_id("source_review.csv"))
    staged, groups, new_queries = stage(screening)
    write_csv(HERE / "query_log.csv", QUERY_FIELDS, log)
    logical = sorted(logical_queries(primary), key=lambda r: (not r["utc"], execution(r) if r["utc"] else None))
    write_csv(HERE / "logical_queries.csv", ["query_id", "phase", "utc", "n_hits", "evidence_query_id"],
              ({k: r[k] for k in ("query_id", "phase", "utc", "n_hits", "evidence_query_id")} for r in logical))
    write_csv(STAGING / "screening_v21.csv", SCREEN_FIELDS, screening)
    page_reads = read_csv(STAGING / "page_reads_v21.csv")
    round2_queue = read_csv(HERE / "round2_queue_review.csv")
    summary = {
        "queue_rows": len(page_reads),
        "queue_distinct_urls": len({r["url_sha256"] for r in page_reads if r["url_sha256"]}),
        "queue_outcomes": dict(Counter(r["read_status"] for r in page_reads)),
        "queue_exact_source_reads": sum(r["read_status"] == "read" for r in page_reads),
        "queue_alternate_evidence_dispositions": sum(r["read_status"] == "alternative_evidence" for r in page_reads),
        "round2_queue_rows": len(round2_queue),
        "round2_queue_outcomes": dict(Counter(r["read_status"] for r in round2_queue)),
        "round2_queue_reads_by_method": dict(Counter(r["method"] for r in round2_queue if r["read_status"] == "read")),
        "round2_attempts_by_method": dict(Counter(
            row["method"] for rows in round2_observations().values() for row in rows
        )),
        "intake_candidates": len(read_csv(HERE / "intake_candidates.csv")),
        "intake_queries": len(read_csv(HERE / "intake_query_log.csv")),
        "queries_logged": len(log),
        "queries_without_usable_hit_count": sum(r["n_hits"] == "" for r in log),
        "screen_decisions": dict(Counter(r["decision"] for r in screening)),
        "staged_rows": {table: len(staged[table]) for table in ("cases", "claims", "wallets")},
        "staged_independent_groups": len(groups),
        "staged_independent_groups_without_each_dominant_group": {
            group: len(groups - {group}) for group in sorted(DOMINANT_GROUPS)
        },
        "staged_independent_groups_without_dominant_groups": len(groups - DOMINANT_GROUPS),
        **stopping(primary, {parents.get(q, q) for q in new_queries}),
    }
    (HERE / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

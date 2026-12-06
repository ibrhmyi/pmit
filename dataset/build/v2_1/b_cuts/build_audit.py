"""Build A72 decisions from preregistered groups and reviewed source records."""

import argparse
import csv
import json
import re
import subprocess
from collections import Counter, defaultdict
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path
from urllib.parse import urlsplit

from group_questions import question_group
from scope_counts import HEADLINE_GROUPS, HERE, read_csv


REASONS = {
    "resolves_on_absence", "rolling_count", "no_public_time",
    "sources_disagree", "single_source",
}
PRECISION = {"minute": 1, "quarter_hour": 15, "hour": 60}
A71_REVISION = "cb54ce80d2b99e3c4df6eed856c3b2dd637ec19e"
A71_PATH = "dataset/build/v2_1/a_times/market_time_updates.csv"
KEY = ("case_id", "condition_id")
AUDIT_FIELDS = (*KEY, "question_group", "status", "reason_code", "cut_utc",
                "cut_precision", "verification_id", "a71_verification_id",
                "prior_cut_utc", "note")
NO_CUT_FIELDS = ("condition_id", "case_id", "reason_code", "note")
VERIFICATION_FIELDS = (
    "verification_id", "cases", "market_question_type", "resolves_on", "n_markets",
    "current_cut_utc", "source_role", "source_time_utc", "source_time_precision",
    "source_time_stated", "url", "quote", "accessed_utc", "evidence_via",
    "verified_time_utc", "verdict", "new_cut_utc", "note", "audit_note",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def row_key(row):
    return tuple(row[column] for column in KEY)


def utc(value):
    result = datetime.fromisoformat(value.removesuffix("Z") + "+00:00" if value.endswith("Z") else value)
    require(result.utcoffset() == timezone.utc.utcoffset(None), f"Not UTC: {value}")
    return result.astimezone(timezone.utc)


def iso(value):
    return value.isoformat(timespec="seconds").replace("+00:00", "Z")


def floor(value, minutes):
    return value.replace(minute=value.minute // minutes * minutes, second=0, microsecond=0)


def unique(rows, key, label):
    result = {}
    for row in rows:
        k = key(row)
        require(k not in result, f"Duplicate {label}: {k}")
        result[k] = row
    return result


def source_time(source):
    return utc(source["time"]) if source.get("time") else None


def verify_sources(study):
    if "precision" not in study:
        return None, None
    minutes = PRECISION[study["precision"]]
    sources = [s for s in study["sources"] if s["role"] in ("cited", "independent")]
    cited = [s for s in sources if s["role"] == "cited"]
    independent = [s for s in sources if s["role"] == "independent"]
    require(len(cited) == 1 and independent, f"Missing distinct roles: {study['id']}")
    require(len({s["publisher"] for s in sources}) == len(sources),
            f"Publishers are not distinct: {study['id']}")
    require(len({urlsplit(s["url"]).netloc for s in sources}) == len(sources),
            f"Source hosts are not distinct: {study['id']}")
    times = []
    for source in sources:
        require(source.get("time") and PRECISION[source["precision"]] <= minutes,
                f"Insufficient precision: {source['url']}")
        times.append(source_time(source))
    bins = {floor(t, minutes) for t in times}
    require(len(bins) == 1, f"No shared precision interval: {study['id']}")
    return bins.pop(), min(times)


def evaluate(row, study, verified, earliest):
    current = utc(row["t_news_market_utc"])
    result = dict(zip(KEY, row_key(row)))
    result.update(question_group=question_group(row), prior_cut_utc=iso(current),
                  verification_id=study.get("id", ""), a71_verification_id=study.get("a71_id", ""),
                  reason_code="", cut_utc="",
                  cut_precision="", note=study["note"])
    if verified is None:
        result.update(status="unreliable", reason_code=study["reason"])
    elif earliest > current:
        result.update(status="later", reason_code="later_than_cut")
    else:
        result.update(status="verified", cut_utc=iso(verified), cut_precision=study["precision"])
    return result


def source_rows(study, members, verified, archive_date):
    if not study.get("id"):
        return []
    sources = [s for s in study["sources"] if s["role"] != "context"]
    cuts = {m["prior_cut_utc"] for m in members}
    statuses = {m["status"] for m in members}
    new_cuts = {m["cut_utc"] or m["prior_cut_utc"] for m in members}
    require(len(statuses) == 1, f"Split a study with mixed approval states: {study['id']}")
    status = statuses.pop()
    if status == "verified":
        verdict = "confirm" if cuts == new_cuts else "earlier"
    else:
        verdict = "unverified" if status == "unreliable" else status
    return [
        dict(
            verification_id=study["id"],
            cases=";".join(sorted({m["case_id"] for m in members})),
            market_question_type=";".join(sorted({m["question_group"] for m in members})),
            resolves_on=study["fact"], n_markets=len(members),
            current_cut_utc=";".join(sorted(cuts)), source_role=s["role"],
            source_time_utc=s.get("time", ""), source_time_precision=s.get("precision", ""),
            source_time_stated=s.get("stated", ""), url=s["url"], quote=s.get("quote", ""),
            accessed_utc=s.get("accessed", archive_date), evidence_via=s.get("via", "page_read"),
            verified_time_utc=iso(verified) if verified else "", verdict=verdict,
            new_cut_utc=";".join(sorted(new_cuts)), note=study["note"],
            audit_note=s.get("note", ""),
        )
        for s in sources
    ]


def match_studies(scope, inputs):
    index = defaultdict(list)
    for row in scope:
        index[question_group(row)].append(row)
    defaults = unique(inputs["groups"], lambda item: item["group"], "group review")
    require(defaults.keys() == index.keys(), "Missing or unknown preregistered question groups")
    overrides = {}
    for study in inputs["overrides"]:
        for prefix in study["conditions"]:
            conditions = {r["condition_id"] for r in scope if r["condition_id"].startswith(prefix)}
            require(len(conditions) == 1 and len(prefix) >= 12, f"Ambiguous condition: {prefix}")
            condition = conditions.pop()
            require(condition not in overrides, f"Overlapping override: {condition}")
            require(any(r["condition_id"] == condition for r in index[study["group"]]),
                    f"Override condition not in declared group: {prefix}")
            overrides[condition] = study
    return [
        (row, overrides.get(row["condition_id"], defaults[question_group(row)]))
        for row in scope
    ]


def validate_study(study):
    require(bool(study["note"]), f"Missing audit note: {study['group']}")
    if "precision" in study:
        require(study.get("id") and "reason" not in study, "Verified study cannot carry a null reason")
    else:
        require(study.get("reason") in REASONS, f"Invalid reason: {study['group']}")
    if "id" in study:
        require(re.fullmatch(r"U\d{3}", study["id"]), f"Invalid ID: {study['id']}")
        require(any(s["role"] == "cited" for s in study["sources"]),
                f"No cited evidence to log: {study['id']}")
    if "a71_id" in study:
        require("precision" in study and re.fullmatch(r"W\d{3}", study["a71_id"]),
                f"Invalid A71 cross-reference: {study['id']}")
    for source in study.get("sources", []):
        require(source["url"].startswith("https://"), "Evidence URLs must be HTTPS")
        require(len(source.get("quote", "").split()) <= 15, f"Quote too long: {source['url']}")
        require(source["role"] in {"cited", "independent", "context"}, "Invalid source role")
        if source.get("time"):
            require(source["precision"] in PRECISION and source.get("stated"),
                    f"Missing raw clock or precision: {source['url']}")


def read_git_csv(revision, path):
    result = subprocess.run(
        ["git", "show", f"{revision}:{path}"],
        cwd=HERE, capture_output=True, text=True,
    )
    require(result.returncode == 0, f"Missing snapshot {revision}:{path}")
    return list(csv.DictReader(StringIO(result.stdout)))


def load_a71_updates(path):
    return read_csv(path) if path is not None else read_git_csv(A71_REVISION, A71_PATH)


def validate_a71(assessment, study, updates):
    key = row_key(assessment)
    record = updates.get(key, {})
    cited = next(s["url"] for s in study["sources"] if s["role"] == "cited")
    cut = assessment["cut_utc"]
    expected = {
        "t_news_verification_id": study["a71_id"],
        "t_news_precise_verified": "true",
        "t_news_market_method": "case_time",
        "t_news_market_utc": cut,
        "t_news_precise_utc": cut,
        "t_news_precise_precision": assessment["cut_precision"],
        "t_news_precise_source": cited,
    }
    require(assessment["status"] == "verified" and
            all(record.get(k) == v for k, v in expected.items()),
            f"A71 mismatch for {key}: expected {study['a71_id']} to set the verified cut")


def audit(scope, inputs, a71_updates):
    require(len(unique(scope, row_key, "scope key")) == 356, "Unexpected baseline scope size")
    official_groups = unique(read_csv(HERE / "question_groups.csv"), row_key, "frozen group key")
    require({row_key(r): question_group(r) for r in scope} ==
            {k: r["question_group"] for k, r in official_groups.items()}, "Regrouped after freeze")
    studies = inputs["groups"] + inputs["overrides"]
    unique((s for s in studies if "id" in s), lambda s: s["id"], "verification ID")
    for study in studies:
        validate_study(study)
    updates = unique(a71_updates, row_key, "A71 market key")
    assessments, used, verifications = [], defaultdict(list), []
    for row, study in match_studies(scope, inputs):
        verified, earliest = verify_sources(study)
        assessment = evaluate(row, study, verified, earliest)
        if study.get("a71_id"):
            validate_a71(assessment, study, updates)
        assessments.append(assessment)
        used[study.get("id", "")].append(assessment)
    for study in sorted(studies, key=lambda s: s.get("id", "")):
        if study.get("id"):
            require(study["id"] in used, f"Unused verification ID: {study['id']}")
            verified, _ = verify_sources(study)
            verifications.extend(source_rows(study, used[study["id"]], verified, inputs["access_date"]))
    by_condition = defaultdict(list)
    for row in assessments:
        by_condition[row["condition_id"]].append(row)
    for condition, rows in by_condition.items():
        require(len({(r["status"], r["cut_utc"]) for r in rows}) == 1,
                f"Shared condition has inconsistent cuts: {condition}")
    return assessments, verifications


def counts(rows, cases):
    fields = ("subset", "status", "reason_code", "market_rows", "distinct_conditions",
              "cases", "independent_groups")
    group_by = {r["case_id"]: r["benchmark_group_id"] for r in cases}
    output = []
    for label, excluded in [("all", set()), ("without_headline_groups", HEADLINE_GROUPS)]:
        bins = defaultdict(list)
        for row in rows:
            if group_by[row["case_id"]] not in excluded:
                bins[("all", "")].append(row)
                bins[(row["status"], row["reason_code"])].append(row)
                if row["status"] == "verified":
                    bins[("verified_a71" if row["a71_verification_id"] else "verified_a72", "")].append(row)
                else:
                    bins[("retained_unreliable", "")].append(row)
        for (status, reason), selected in sorted(bins.items()):
            ids = {r["case_id"] for r in selected}
            output.append(dict(zip(fields, (
                label, status, reason, len(selected), len({r["condition_id"] for r in selected}),
                len(ids), len({group_by[case] for case in ids}),
            ))))
    return fields, output


def write(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fields, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=HERE)
    parser.add_argument("--cases", type=Path, default=HERE.parents[2] / "release/data/cases.csv")
    parser.add_argument("--a71-updates", type=Path)
    args = parser.parse_args()
    with (HERE / "audit_inputs.json").open(encoding="utf-8") as stream:
        inputs = json.load(stream)
    rows, verifications = audit(read_csv(HERE / "scope.csv"), inputs, load_a71_updates(args.a71_updates))
    no_cut = [r for r in rows if r["status"] == "unreliable"]
    fields, summary = counts(rows, read_csv(args.cases))
    write(args.output_dir / "cut_decisions.csv", AUDIT_FIELDS, rows)
    write(args.output_dir / "no_cut_reasons.csv", NO_CUT_FIELDS, no_cut)
    write(args.output_dir / "cut_verification_v21.csv", VERIFICATION_FIELDS, verifications)
    write(args.output_dir / "audit_counts.csv", fields, summary)
    statuses = Counter(r["status"] for r in rows)
    print("A72:", ", ".join(f"{n} {status}" for status, n in sorted(statuses.items())))


if __name__ == "__main__":
    main()

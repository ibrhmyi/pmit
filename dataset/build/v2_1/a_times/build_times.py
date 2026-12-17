"""Reproduce A71 market groups and, after evidence entry, the verification outputs."""

import argparse
import csv
import io
import json
import re
import subprocess
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = "88d233c99989542c28fa14e7ff614cc7601a0297"
MAPPING = "event_time_verification_markets_v21.csv"
LOG = "event_time_verification_v21.csv"
BASE_CATALOG = ("verification_id", "cases", "market_question_type", "resolves_on",
                "n_markets", "current_cut_utc")
EXCLUDED_GROUPS = {"bubblemaps-military-cluster", "zachxbt-axiom-2026-02"}
UPDATE_FIELDS = (
    "case_id", "condition_id", "t_news_verification_id", "t_news_precise_utc",
    "t_news_precise_precision", "t_news_precise_source", "t_news_precise_verified",
    "t_news_market_utc", "t_news_market_day_utc", "t_news_market_method",
)

# Alternatives in a single ranking or election share the same result report.
SHARED = {
    "draftkings-pm-launch": ("launch", "Launch of the prediction market"),
    "election-2024": ("presidential election", "Winner of the US presidential election"),
    "inca-lord-miles-fast-2025": ("fast", "Completion of the specified 40-day fast"),
    "openai-browser-2025-10": ("browser release", "Public release of the browser"),
    "polymarket-journalist-pressure-2026-03": ("strike", "Iran strikes Israel on the specified date"),
    "romania-2024": ("presidential election", "Winner of the 2024 Romanian presidential election"),
    "spotify-wrapped-2025": ("streaming ranking", "Release of the third-ranked global artist result"),
    "super-bowl-halftime-2025": ("halftime appearance", "Live report of the halftime performer lineup"),
    "survivor-50-2026": ("series winner", "Public disclosure of the season winner"),
    "taylor-swift-engagement": ("engagement", "Public announcement of the engagement"),
    "vance-vp-2024": ("VP nominee", "Selection of the Republican VP nominee"),
    "walz-vp-2024": ("VP nominee", "Selection of the Democratic VP nominee"),
}


def frozen(path):
    return subprocess.check_output(["git", "show", f"{BASE}:{path}"], cwd=ROOT, text=True)


def read(name):
    with (HERE / name).open(newline="") as f:
        return list(csv.DictReader(f))


def write(name, fields, rows):
    with (HERE / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def classify(r):
    c, q, event = r["case_id"], r["question"], r["event_id"]
    if not q:
        return "withheld question", "Question unavailable in the frozen release"
    if c in SHARED:
        return SHARED[c]
    if c == "trump-pardon-cz-2025":
        return (f"individual pardon ({r['condition_id'][-8:]})",
                "Grant of the specified presidential pardon, commutation or reprieve")
    if c == "biden-pardons" or (
        c == "ftx-sbf" and "pardon" in q.lower()
    ):
        return f"individual pardon ({r['condition_id'][-8:]})", "Grant of the specific pardon"
    if c == "ballon-dor-2026":
        if "finish higher" in q:
            return "relative ranking", "Relative final award ranking of the two specified players"
        return "award winner", "Announcement of the 2026 award winner"
    if c == "fed-chair-nomination-2026":
        return "Fed chair nomination", "Public report of the selection of the Fed chair nominee"
    if c == "ftx-sbf":
        if "sentenced" in q:
            return "sentencing", "Public report of the specified sentence length threshold"
        return f"payout window ({r['deadline_utc'][:10]})", "Payout start or absence in the question's window"
    if c == "google-yis-2025":
        if "Top 5" in q:
            return "top-five search ranking", "Release of the top-five most searched people"
        return "top search ranking", "Release of the most searched person"
    if c == "kpmg-earnings-2025-26":
        issuer = re.search(r"\(([A-Z.]+)\)", q)
        return f"quarterly earnings ({issuer[1] if issuer else event})", "Reported quarterly earnings relative to expectations"
    windows = {
        "mstr-btc-sale": ("bitcoin sale", "Company sells Bitcoin"),
        "openai-gpt52-2025-12": ("model release", "Public release of a new frontier model"),
        "trump-zelensky-meeting-2025-12": ("meeting", "Presidents meet"),
        "uma-ukraine-minerals-2025": ("minerals agreement", "Ukraine agrees to the minerals deal"),
        "us-iran-ceasefire-2026-03": ("ceasefire", "US and Iran agree to a ceasefire"),
    }
    if c in windows:
        kind, fact = windows[c]
        window = re.search(r"\b(?:by|before|in) ([^?]+)", q, re.IGNORECASE)
        return f"{kind} ({window[1] if window else event})", f"{fact} in the specified window"
    if c == "super-bowl-halftime-2026":
        if "be played" in q:
            return "halftime song", "Live report of the halftime set list"
        return "halftime appearance", "Live report of the halftime performer lineup"
    if c == "world-cup-2026-06":
        if "O/U" in q or "Both Teams to Score" in q or "Spread:" in q:
            period = "first half" if re.search(r"1st Half|First Half", q) else (
                "second half" if re.search(r"2nd Half|Second Half", q) else "full time"
            )
            return f"score prop ({event}, {period})", f"Score facts through {period} of the specified match"
        return f"match result ({event})", "Final result of the specified match"
    raise ValueError(f"Unclassified question in {c}")


def groups():
    scope = {r["case_id"]: int(r["n_day_fallback_markets"]) for r in read("scope.csv")}
    buckets = defaultdict(list)
    rows = csv.DictReader(io.StringIO(frozen("dataset/release/data/markets.csv")))
    for r in rows:
        if r["t_news_precise_precision"] == "day_fallback":
            kind, fact = classify(r)
            buckets[(r["case_id"], kind, fact, r["t_news_market_day_utc"])].append(r)
    assert Counter(r["case_id"] for rs in buckets.values() for r in rs) == scope
    return {f"W{i:03}": (key, rs) for i, (key, rs) in enumerate(sorted(buckets.items()), 1)}


def group_outputs(grouped):
    mapping, catalog = [], []
    for wid, ((case, kind, fact, day), rows) in grouped.items():
        cuts = sorted({r["t_news_market_utc"] for r in rows})
        catalog.append(dict(verification_id=wid, cases=case, market_question_type=kind,
                            resolves_on=fact, n_markets=len(rows), current_cut_utc=";".join(cuts),
                            current_day_cut_utc=day))
        for row in sorted(rows, key=lambda r: r["condition_id"]):
            mapping.append(dict(condition_id=row["condition_id"], case_id=case, verification_id=wid))
    write(MAPPING, list(mapping[0]), mapping)
    write("question_groups.csv", list(catalog[0]), catalog)
    return catalog


def utc(value):
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def sources_by_id(grouped):
    evidence = defaultdict(list)
    for row in read("sources.csv"):
        for wid in row["verification_ids"].split(";"):
            assert wid in grouped, wid
            assert row["source_role"] in {"cited", "independent"}, wid
            assert row["evidence_via"] in {"page_read", "search_result_text"}, wid
            assert row["publisher"] and urlsplit(row["url"]).scheme == "https", wid
            assert 0 < len(row["quote"].split()) <= 15, wid
            datetime.strptime(row["accessed_utc"], "%Y-%m-%d")
            t = utc(row["source_time_utc"])
            p = row["source_time_precision"]
            assert t.second == 0 and (
                p == "minute" or p == "quarter_hour" and t.minute % 15 == 0 or
                p == "hour" and t.minute == 0
            ), wid
            evidence[wid].append(row)
    return evidence


def verified_time(wid, day, sources, accept):
    if not accept:
        return "", "", ""
    cited = [s for s in sources if s["source_role"] == "cited"]
    other = [s for s in sources if s["source_role"] == "independent"]
    assert len(cited) == 1 and other, wid
    s = cited[0]
    t, p = s["source_time_utc"], s["source_time_precision"]
    assert utc(t).date() <= utc(day).date(), wid
    for o in other:
        assert (o["source_time_utc"], o["source_time_precision"]) == (t, p), wid
        assert o["publisher"] != s["publisher"] and (
            urlsplit(o["url"]).hostname != urlsplit(s["url"]).hostname
        ), wid
    return t, p, s["url"]


def projected_update(row, wid, t, precision, url):
    old_cut = row["t_news_market_utc"]
    structural = row["t_news_market_method"] in {"market_deadline", "scheduled_start"}
    keep = structural and old_cut <= t
    cut = old_cut if keep else t
    return dict(
        case_id=row["case_id"], condition_id=row["condition_id"], t_news_verification_id=wid,
        t_news_precise_utc=t, t_news_precise_precision=precision, t_news_precise_source=url,
        t_news_precise_verified="true", t_news_market_utc=cut,
        t_news_market_day_utc=cut[:10] + "T00:00:00Z",
        t_news_market_method=row["t_news_market_method"] if keep else "case_time",
    )


def contradiction(case, wid, day, new_day, t, url, accessed, claims, scope):
    candidates = [c for c in claims[case] if (
        c["event_date"] and scope[case]["t_news_utc"].startswith(c["event_date"].split("/")[0])
    )]
    if not candidates:
        candidates = [c for c in claims[case] if (
            c["claim_date"] and scope[case]["t_news_utc"].startswith(c["claim_date"].split("/")[0])
        )]
    assert candidates, (case, wid)
    claim = min(candidates, key=lambda c: (c["run"].isdigit() is False,
                                           int(c["run"]) if c["run"].isdigit() else 0,
                                           c["claim_id"]))
    return dict(verification_id=wid, claim_id=claim["claim_id"], case_id=case,
                field="t_news_precise", claimed_value=day, observed_value=t,
                evidence=f"A71 {wid}: the independently verified time moves the UTC day cut to {new_day}.",
                evidence_file=url, phase="A71", found_utc=accessed)


def summaries(grouped, statuses, updates):
    cases = csv.DictReader(io.StringIO(frozen("dataset/release/data/cases.csv")))
    ids = {c["case_id"]: c["benchmark_group_id"] for c in cases}
    report = {}
    for name, excluded in (("all", set()), ("without_two_groups", EXCLUDED_GROUPS)):
        included = {wid for wid, ((case, _, _, _), _) in grouped.items() if ids[case] not in excluded}
        assert all(ids[grouped[w][0][0]] for w in included)
        sets = {s: {grouped[w][0][0] for w in included if statuses[w] == s}
                for s in ("verified", "unverified", "pending")}
        all_cases = set.union(*sets.values())
        old = {(r["case_id"], r["condition_id"]): r for w in included for r in grouped[w][1]}
        changed = [u for u in updates if u["t_news_verification_id"] in included
                   and u["t_news_market_utc"] != old[(u["case_id"], u["condition_id"])]["t_news_market_utc"]]
        report[name] = dict(
            scope_independent_groups=len({ids[c] for c in all_cases}),
            scope_cases=len(all_cases),
            scope_question_groups=len(included),
            scope_case_market_rows=len(old),
            verified_independent_groups=len({ids[c] for c in sets["verified"]}),
            verified_cases=len(sets["verified"]),
            unverified_only_cases=len(sets["unverified"] - sets["verified"] - sets["pending"]),
            pending_cases=len(sets["pending"]),
            verified_question_groups=sum(statuses[w] == "verified" for w in included),
            null_question_groups=sum(statuses[w] == "unverified" for w in included),
            verified_case_market_rows=sum(u["t_news_verification_id"] in included for u in updates),
            changed_cut_case_market_rows=len(changed),
            changed_day_cut_case_market_rows=sum(
                u["t_news_market_day_utc"] != old[(u["case_id"], u["condition_id"])]["t_news_market_day_utc"]
                for u in changed
            ),
        )
    (HERE / "summary.json").write_text(json.dumps(report, indent=2) + "\n")


def evidence_outputs(grouped, catalog, allow_partial):
    scope = {r["case_id"]: r for r in read("scope.csv")}
    research_rows = read("research.csv")
    research = {r["key"]: r for r in research_rows}
    assert len(research) == len(research_rows), "Duplicate research key"
    assert research.keys() <= grouped.keys(), "Research keys must be question group IDs"
    if not allow_partial:
        missing = grouped.keys() - research.keys()
        assert not missing, f"Missing research rows: {', '.join(sorted(missing))}"
    sources = sources_by_id(grouped)
    claims = defaultdict(list)
    for c in csv.DictReader(io.StringIO(frozen("dataset/data/claims.csv"))):
        claims[c["case_id"]].append(c)
    log, updates, contradictions, statuses = [], [], [], {}
    log_fields = next(csv.reader(io.StringIO(frozen("dataset/logs/event_time_verification.csv"))))
    for wid, base in zip(grouped, catalog):
        (case, kind, _, day), rows = grouped[wid]
        check = research.get(wid)
        if not check and allow_partial:
            statuses[wid] = "pending"
            continue
        assert check and check["reason"] and check["status"] in {"verified", "unverified"}, wid
        if kind == "withheld question":
            assert check["status"] == "unverified", wid
        statuses[wid] = check["status"]
        t, precision, url = verified_time(wid, day, sources[wid], check["status"] == "verified")
        new_cuts = set()
        if t:
            for row in rows:
                update = projected_update(row, wid, t, precision, url)
                updates.append(update)
                new_cuts.add(update["t_news_market_utc"])
            days = {cut[:10] + "T00:00:00Z" for cut in new_cuts}
            assert len(days) == 1, wid
            new_day = days.pop()
            if new_day < day:
                contradictions.append(contradiction(case, wid, day, new_day, t, url,
                                                    sources[wid][0]["accessed_utc"], claims, scope))
        for s in sources[wid] or [{}]:
            item = {k: base[k] for k in BASE_CATALOG}
            item.update({k: v for k, v in s.items() if k in log_fields})
            item.update(verified_time_utc=t, verdict=("earlier" if t[:10] < day[:10] else "confirm")
                        if t else "unverified", new_cut_utc=";".join(sorted(new_cuts)),
                        note=check["reason"], audit_note=check["reviewed_urls"])
            log.append(item)
    write(LOG, log_fields, log)
    write("market_time_updates.csv", UPDATE_FIELDS, updates)
    write("contradictions_candidates.csv",
          ("verification_id", "claim_id", "case_id", "field", "claimed_value", "observed_value",
           "evidence", "evidence_file", "phase", "found_utc"), contradictions)
    summaries(grouped, statuses, updates)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--groups-only", action="store_true")
    parser.add_argument("--allow-partial", action="store_true")
    args = parser.parse_args()
    grouped = groups()
    catalog = group_outputs(grouped)
    if not args.groups_only:
        evidence_outputs(grouped, catalog, args.allow_partial)


if __name__ == "__main__":
    main()

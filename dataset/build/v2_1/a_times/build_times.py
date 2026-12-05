"""Reproduce A71 market groups and, after evidence entry, the verification outputs."""

import argparse
import csv
import io
import re
import subprocess
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = "88d233c99989542c28fa14e7ff614cc7601a0297"
MAPPING = "event_time_verification_markets_v21.csv"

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
    if c in ("biden-pardons", "trump-pardon-cz-2025") or (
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--groups-only", action="store_true")
    args = parser.parse_args()
    grouped = groups()
    group_outputs(grouped)
    if not args.groups_only:
        evidence_outputs(grouped)


if __name__ == "__main__":
    main()

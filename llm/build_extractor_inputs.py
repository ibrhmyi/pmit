"""Export only blank blind-form metadata and opening-time market information."""

import csv
import hashlib
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

LLM = Path(__file__).resolve().parent
DATASET = LLM.parent / "dataset"
DATA = DATASET / "release/data"
FORMS = {
    "v15": DATASET / "release_prep/blind_check_v15/form.csv",
    "v2": DATASET / "v2/merged/blind_check_v2/form.csv",
}
MARKETS = (
    ("markets", "polymarket", "condition_id", "question", "created_utc", "question"),
    ("kalshi_markets", "kalshi", "ticker", "title", "open_time_utc", "title"),
    ("twin_markets", "polymarket", "twin_condition_id", "twin_slug", "twin_opens_utc", "slug"),
    ("placebo_markets", "polymarket", "placebo_condition_id", "placebo_slug", "placebo_opens_utc", "slug"),
)


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def contains_withheld_name(text, hashes):
    words = re.findall(r"[a-z0-9']+", text.lower())
    return any(
        hashlib.sha256(" ".join(words[i:i+n]).encode()).hexdigest() in hashes
        for n in (1, 2, 3) for i in range(len(words) - n + 1)
    )


def market_id(venue, identifier):
    return hashlib.sha256(f"{venue}:{identifier}".encode()).hexdigest()[:24]


def source_id(url):
    return hashlib.sha256(url.encode()).hexdigest()[:24]


def utc(value):
    if not value:
        return None
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def market_inputs(data=DATA):
    candidates = defaultdict(list)
    withheld = set()
    cases = {row["case_id"]: row for row in read_csv(data / "cases.csv")}
    hashes = frozenset((DATASET / "tests/name_hashes.txt").read_text().splitlines())
    for table, venue, id_col, text_col, open_col, text_type in MARKETS:
        for row in read_csv(data / f"{table}.csv"):
            key = (venue, row[id_col])
            if not key[1]:
                if text_type == "slug" and not row[text_col]:
                    continue
                raise ValueError(f"Missing market identity in {table}")
            if row.get("title_withheld", "").lower() == "true" or contains_withheld_name(row[text_col], hashes):
                withheld.add(key)
            case = cases[row["case_id"]]
            case_cut = case["event_occurred_utc"] or case["event_date_earliest"] or case["first_claim_date_earliest"]
            cutoff = (row.get("t_news_market_utc") or row.get("t_ref_precise_utc")
                      or row.get("t_ref_day_utc") or (case_cut if text_type != "slug" else ""))
            candidates[key].append((text_type, row[text_col], row[open_col], cutoff))
    for (venue, identifier), sources in sorted(candidates.items()):
        key = (venue, identifier)
        kind, text, opened, _ = min(
            sources, key=lambda s: (not s[1], s[0] == "slug", not s[2], s)
        )
        if key in withheld or not text:
            kind, text = "", ""
        cuts = [utc(cut) for _, _, _, cut in sources if cut]
        opens = [utc(op) for _, _, op, _ in sources if op]
        cutoff = min(cuts, default=None)
        creation = max(opens, default=None)
        yield dict(input_id=market_id(venue, identifier), venue=venue, public_text_type=kind,
                   market_open_utc=creation.isoformat() if creation else "",
                   news_cutoff_utc=cutoff.isoformat() if cutoff else "")


def main():
    columns = ("item_id", "section", "source_id")
    for kit, form in FORMS.items():
        rows = [dict(item_id=row["item_id"], section=row["section"], source_id=source_id(row["source_url"]))
                for row in read_csv(form)]
        write_csv(LLM / "second_opinion/inputs" / f"{kit}.csv", columns, rows)
        print(f"{kit}: {len(rows)} rows")
    rows = list(market_inputs())
    write_csv(LLM / "know_early/inputs/markets.csv", tuple(rows[0]), rows)
    print(f"markets: {len(rows)} rows; {sum(not r['public_text_type'] for r in rows)} without text")


if __name__ == "__main__":
    main()

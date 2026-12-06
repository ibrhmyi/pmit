"""Collect and validate post-freeze candidates without changing release data."""
import argparse
import csv
import datetime
import hashlib
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
ITEMS, QLOG = HERE / "intake_after_freeze.csv", HERE / "intake_query_log.csv"
FREEZE = "2026-11-30"
ITEM_COLS = ["first_seen_utc", "url", "claim_date", "venue", "summary", "query_id", "decision", "reason_code", "screened_utc", "notes"]
QLOG_COLS = ["utc", "query_id", "source", "query", "n_hits", "n_screened", "n_included", "n_excluded", "notes", "phase"]
INC = {"INC_OFFICIAL", "INC_PLATFORM", "INC_ONCHAIN_TX", "INC_PATTERN", "INC_CLEARED", "INC_MANIPULATION", "INC_BETTING_EXCHANGE", "INC_AGGREGATE", "INC_EXISTING_NEW_INFO"}
EXC = {"SPORTS_BETTING", "NO_PREDICTION_MARKET", "NOT_INSIDER_CONDUCT", "KNOWN_V1_NO_NEW_INFO", "DUPLICATE_A", "OUT_OF_WINDOW", "AFTER_FREEZE", "ANONYMOUS",
       "AUTOMATED_ALERT", "PAID_PROMO", "RETRACTED", "OPINION_ONLY", "LAW_FIRM_SECONDARY", "HYPOTHETICAL"}
TERMS = re.compile(r"prediction market|event contract|polymarket|kalshi|forecastex|predictit|insider|disciplinary|enforcement", re.I)
VENUE_TERMS = re.compile(r"\b(?:prediction[ -]markets?|event[ -]contracts?|polymarket|kalshi|forecastex|predictit)\b", re.I)
DISC = re.compile(r"(KDA|KE|KD)-\d{4}-\d{4}|disciplin|enforcement|violation", re.I)
NOW = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "pmitc-intake/1.0"}), timeout=60).read()


def kalshi_s3():
    """W01: Kalshi public-docs bucket, regulatory/ prefix (the source of the KDA/KE disciplinary notices); items modified after the freeze
    whose key names a disciplinary file."""
    out, token = [], None
    while True:
        q = {"list-type": "2", "prefix": "regulatory/", "max-keys": "1000"} | ({"continuation-token": token} if token else {})
        root = ET.fromstring(get("https://kalshi-public-docs.s3.amazonaws.com/?" + urllib.parse.urlencode(q)))
        ns = {"s": root.tag.split("}")[0][1:]} if root.tag.startswith("{") else {}
        f = (lambda e, k: e.find(f"s:{k}", ns)) if ns else (lambda e, k: e.find(k))
        for c in root.findall("s:Contents", ns) if ns else root.findall("Contents"):
            key, mod = f(c, "Key").text, f(c, "LastModified").text
            out.append((key, mod))
        t = f(root, "NextContinuationToken")
        if t is None or not t.text:
            break
        token = t.text
    hits = [(k, m) for k, m in out if m[:10] > FREEZE]
    items = [dict(url="https://kalshi-public-docs.s3.amazonaws.com/" + urllib.parse.quote(k), claim_date=m[:10], venue="kalshi",
                  summary="Kalshi regulatory document; date is S3 modification date, not a verified claim date") for k, m in hits if DISC.search(k)]
    return len(out), len(hits), items


def cftc_rss():
    """W02: CFTC general press-release RSS; items after the freeze whose title or description matches the PROTOCOL_v2 C01 terms."""
    root = ET.fromstring(get("https://www.cftc.gov/RSS/RSSGP/rssgp.xml"))
    its = root.findall(".//item")
    rows = []
    for it in its:
        title, link = (it.findtext("title") or ""), (it.findtext("link") or "")
        d = it.findtext("pubDate") or ""
        try:
            day = datetime.datetime.strptime(d[:16], "%a, %d %b %Y").strftime("%Y-%m-%d")
        except ValueError:
            day = ""
        link_parts = urllib.parse.urlsplit(link)
        if (day > FREEZE and link_parts.scheme == "https" and link_parts.netloc == "www.cftc.gov"
                and re.fullmatch(r"/PressRoom/PressReleases/\d+-\d+", link_parts.path)
                and not link_parts.query and not link_parts.fragment
                and TERMS.search(title + " " + (it.findtext("description") or ""))):
            rows.append(dict(url=link, claim_date=day, venue="", summary="CFTC press release matched the intake query; relevance not verified"))
    return len(its), len(rows), rows


def sec_rss():
    root = ET.fromstring(get("https://www.sec.gov/news/pressreleases.rss"))
    items = root.findall(".//item")
    candidates = []
    for item in items:
        link = item.findtext("link", "")
        parts = urllib.parse.urlsplit(link)
        text = item.findtext("title", "") + " " + item.findtext("description", "")
        try:
            day = datetime.datetime.strptime(item.findtext("pubDate", "")[:16], "%a, %d %b %Y").date()
        except ValueError:
            continue
        if (FREEZE < day.isoformat() <= NOW[:10] and parts.scheme == "https" and parts.netloc == "www.sec.gov"
                and re.fullmatch(r"/newsroom/press-releases/20\d{2}-\d+(?:-[a-z0-9-]+)?", parts.path)
                and not parts.query and not parts.fragment and VENUE_TERMS.search(text)):
            candidates.append(dict(url=link, claim_date=day.isoformat(), venue="",
                                   summary="SEC press release mentions a prediction-market term; relevance not verified"))
    return len(items), len(candidates), candidates


QUERIES = [("W01", "Kalshi", "kalshi-public-docs S3 regulatory/ listing; keys modified after 2026-11-30 naming a disciplinary file", kalshi_s3),
           ("W02", "CFTC", "cftc.gov general press-release RSS; items after 2026-11-30 matching the C01 terms", cftc_rss)]
SEC_QUERY = ("W03", "SEC", "sec.gov press-release RSS; post-freeze items explicitly mentioning a prediction-market term", sec_rss)


def read(p, cols):
    with open(p, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        if r.fieldnames != cols:
            raise ValueError(f"Invalid CSV header: {p.name}")
        rows = list(r)
    if any(set(row) != set(cols) or None in row.values() for row in rows):
        raise ValueError(f"Invalid CSV row width: {p.name}")
    return rows


def validate(items):
    errs, seen = [], set()
    for i, r in enumerate(items, 2):
        if r["url"] in seen:
            errs.append(f"line {i}: duplicate url")
        seen.add(r["url"])
        d, code = r["decision"], r["reason_code"]
        if d not in ("pending_screen", "include", "exclude"):
            errs.append(f"line {i}: decision {d!r}")
        if d == "include" and code not in INC:
            errs.append(f"line {i}: include needs an INC_* code, got {code!r}")
        if d == "exclude" and code not in EXC:
            errs.append(f"line {i}: exclude needs an exclusion code, got {code!r}")
        if d == "pending_screen" and code:
            errs.append(f"line {i}: pending row has a reason code")
        if r["claim_date"] and r["claim_date"][:10] <= FREEZE and code != "OUT_OF_WINDOW":
            errs.append(f"line {i}: claim_date {r['claim_date']} is not after the freeze")
    return errs


def discover(known, canonical_url=None, queries=None):
    new_items, new_log = [], []
    for qid, src, query, fetch in QUERIES if queries is None else queries:
        log = dict(utc=NOW, query_id=qid, source=src, query=query, n_hits="", n_screened="",
                   n_included="", n_excluded="", phase="intake_weekly")
        try:
            hits, screened, found = fetch()
            added = 0
            for row in found:
                url = canonical_url(row["url"]) if canonical_url else row["url"]
                if url in known:
                    continue
                known.add(url)
                new_items.append(dict(first_seen_utc=NOW, query_id=qid, decision="pending_screen",
                                      reason_code="", screened_utc="", notes="", **row))
                added += 1
            log.update(n_hits=hits, n_screened=screened, n_included=0, n_excluded=0,
                       notes=f"{added} new item(s) to screen; {len(found) - added} already listed")
        except Exception as exc:  # one source failure must not suppress the other query
            log["notes"] = "query failed: " + type(exc).__name__
            if isinstance(exc, urllib.error.HTTPError):
                log["notes"] += f" (HTTP {exc.code})"
        new_log.append(log)
    return new_items, new_log


def write(path, columns, rows, append=False):
    header = not append or not path.exists()
    with path.open("a" if append else "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, columns, lineterminator="\n")
        if header:
            writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    from staged_extraction import CLAIM_COLS, propose, source_reference, validate_claims

    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="search live, no writes or model calls")
    mode.add_argument("--offline", action="store_true", help="validate and print the plan without network")
    mode.add_argument("--validate", action="store_true", help="validate only without network or writes")
    parser.add_argument("--stage", type=Path, help="write pending candidates, proposals and logs here, not the intake ledgers")
    parser.add_argument("--exploratory-sec", action="store_true", help="include the unregistered SEC feed in a dry run only")
    args = parser.parse_args(argv)
    if args.exploratory_sec and not args.dry_run:
        parser.error("--exploratory-sec requires --dry-run")
    items = read(ITEMS, ITEM_COLS)
    read(QLOG, QLOG_COLS)
    pending = []
    if args.stage:
        candidates = args.stage / "pending.csv"
        proposals = args.stage / "claim_proposals.csv"
        log = args.stage / "query_log.csv"
        pending = read(candidates, ITEM_COLS) if candidates.exists() else []
        if any(row["decision"] != "pending_screen" for row in pending):
            parser.error("the automation staging area may contain only pending candidates")
        if log.exists():
            read(log, QLOG_COLS)
        if proposals.exists():
            validate_claims(read(proposals, CLAIM_COLS), pending)
    errors = validate(items + pending)
    if errors:
        print("VALIDATION ERRORS:", *errors, sep="\n  ")
        return 1
    new_items, new_log = [], []
    if args.offline:
        for qid, source, query, _ in QUERIES:
            print(f"[plan] {qid} {source}: {query}")
    elif not args.validate:
        known = {row["url"] for row in items + pending}
        if args.stage:
            known |= {source_reference(url) for url in known if url.startswith(
                ("https://kalshi-public-docs.s3.amazonaws.com/", "https://www.sec.gov/"))}
        queries = [*QUERIES, SEC_QUERY] if args.exploratory_sec else QUERIES
        new_items, new_log = discover(known, source_reference if args.stage else None, queries)
    errors = validate(items + pending + new_items)
    if errors:
        print("VALIDATION ERRORS:", *errors, sep="\n  ")
        return 1
    for row in new_log:
        print("[log]", row["query_id"], row["notes"])
    if args.dry_run:
        for row in new_items:
            ref = source_reference(row["url"])
            if ref.startswith("https://"):
                ref = "source-sha256:" + hashlib.sha256(ref.encode()).hexdigest()
            print("[candidate]", ref)
    validate_only = args.dry_run or args.offline or args.validate
    if not validate_only:
        if args.stage:
            source_urls = {}
            for item in new_items:
                raw = item["url"]
                reference = source_reference(raw)
                source_urls[reference] = raw
                item["url"] = reference
            guesses = propose(new_items, source_urls)
            validate_claims(guesses, new_items)
            args.stage.mkdir(parents=True, exist_ok=True)
            write(candidates, ITEM_COLS, new_items, append=True)
            write(proposals, CLAIM_COLS, guesses, append=True)
            write(log, QLOG_COLS, new_log, append=True)
        else:
            write(ITEMS, ITEM_COLS, new_items, append=True)
            write(QLOG, QLOG_COLS, new_log, append=True)
    print(f"ok: {len(items) + len(pending)} listed, {len(new_items)} new, {len(new_log)} queries"
          + (" (no writes)" if validate_only else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

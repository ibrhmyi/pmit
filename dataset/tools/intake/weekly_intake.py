"""PMITC weekly post-freeze intake (v2.0 freeze 2026-11-30; PROTOCOL_v2.md sections 4, 6, 7). Zero tokens: only public, unauthenticated
listings are read; nothing is uploaded and no API key is used or stored.
Each run:
  1. queries the fixed weekly sources below (logged-query format of PROTOCOL_v2: one row per query in intake_query_log.csv, phase =
     intake_weekly, with n_hits / n_screened / n_included / n_excluded and a note; a blocked or failed host is logged, never skipped silently);
  2. appends every new item (URL not seen before, dated after the freeze) to intake_after_freeze.csv with decision = pending_screen;
  3. validates both files: columns, decisions in {pending_screen, include, exclude}, reason codes from PROTOCOL_v2 section 6, include rows
     need an INC_* code and exclude rows an exclusion code, claim_date after 2026-11-30 for AFTER_FREEZE intake, no duplicate URL.
A human (or a later searcher run under PROTOCOL_v2) screens pending rows by reading the page: snippets are screening only.
Usage: python3 dataset/tools/intake/weekly_intake.py [--dry-run] [--offline]
  --dry-run  run the queries but write nothing (prints the rows it would add)
  --offline  no network: only the validation step (and the query plan) runs"""
import csv, datetime, os, re, sys, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ITEMS, QLOG = os.path.join(HERE, "intake_after_freeze.csv"), os.path.join(HERE, "intake_query_log.csv")
FREEZE = "2026-11-30"
DRY, OFFLINE = "--dry-run" in sys.argv, "--offline" in sys.argv
ITEM_COLS = ["first_seen_utc", "url", "claim_date", "venue", "summary", "query_id", "decision", "reason_code", "screened_utc", "notes"]
QLOG_COLS = ["utc", "query_id", "source", "query", "n_hits", "n_screened", "n_included", "n_excluded", "notes", "phase"]
INC = {"INC_OFFICIAL", "INC_PLATFORM", "INC_ONCHAIN_TX", "INC_PATTERN", "INC_CLEARED", "INC_MANIPULATION", "INC_BETTING_EXCHANGE", "INC_AGGREGATE", "INC_EXISTING_NEW_INFO"}
EXC = {"SPORTS_BETTING", "NO_PREDICTION_MARKET", "NOT_INSIDER_CONDUCT", "KNOWN_V1_NO_NEW_INFO", "DUPLICATE_A", "OUT_OF_WINDOW", "AFTER_FREEZE", "ANONYMOUS",
       "AUTOMATED_ALERT", "PAID_PROMO", "RETRACTED", "OPINION_ONLY", "LAW_FIRM_SECONDARY", "HYPOTHETICAL"}
TERMS = re.compile(r"prediction market|event contract|polymarket|kalshi|forecastex|predictit|insider|disciplinary|enforcement", re.I)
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
                  summary=f"Kalshi public document {k.split('/')[-1]} (modified {m[:10]})") for k, m in hits if DISC.search(k)]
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
        if day > FREEZE and TERMS.search(title + " " + (it.findtext("description") or "")):
            rows.append(dict(url=link, claim_date=day, venue="", summary=f"CFTC release: {title[:140]}"))
    return len(its), len(rows), rows


QUERIES = [("W01", "Kalshi", "kalshi-public-docs S3 regulatory/ listing; keys modified after 2026-11-30 naming a disciplinary file", kalshi_s3),
           ("W02", "CFTC", "cftc.gov general press-release RSS; items after 2026-11-30 matching the C01 terms", cftc_rss)]


def read(p, cols):
    with open(p, newline="") as f:
        r = csv.DictReader(f)
        assert r.fieldnames == cols, (p, r.fieldnames)
        return list(r)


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


items, qlog = read(ITEMS, ITEM_COLS), read(QLOG, QLOG_COLS)
known = {r["url"] for r in items}
new_items, new_log = [], []
for qid, src, q, fn in QUERIES:
    if OFFLINE:
        print(f"[plan] {qid} {src}: {q}"); continue
    try:
        n_hits, n_screened, found = fn()
        add = [r for r in found if r["url"] not in known]
        for r in add:
            known.add(r["url"])
            new_items.append(dict(first_seen_utc=NOW, query_id=qid, decision="pending_screen", reason_code="", screened_utc="", notes="", **r))
        new_log.append(dict(utc=NOW, query_id=qid, source=src, query=q, n_hits=n_hits, n_screened=n_screened, n_included=0, n_excluded=0,
                            notes=f"{len(add)} new item(s) to screen; {len(found) - len(add)} already listed", phase="intake_weekly"))
    except Exception as ex:  # a blocked or failed host is logged, never skipped silently
        new_log.append(dict(utc=NOW, query_id=qid, source=src, query=q, n_hits="", n_screened="", n_included="", n_excluded="",
                            notes=f"query failed: {type(ex).__name__}: {str(ex)[:120]}", phase="intake_weekly"))
errs = validate(items + new_items)
for r in new_log:
    print("[log]", r["query_id"], r["notes"])
for r in new_items:
    print("[new]", r["query_id"], r["claim_date"], r["url"])
if errs:
    print("VALIDATION ERRORS:", *errs, sep="\n  "); sys.exit(1)
if not DRY and not OFFLINE:
    with open(ITEMS, "a", newline="") as f:
        csv.DictWriter(f, fieldnames=ITEM_COLS).writerows(new_items)
    with open(QLOG, "a", newline="") as f:
        csv.DictWriter(f, fieldnames=QLOG_COLS).writerows(new_log)
print(f"ok: {len(items)} listed, {len(new_items)} new, {len(new_log)} queries", "(dry run, nothing written)" if DRY or OFFLINE else "")

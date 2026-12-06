"""Fetch the A73 queue; keep only metadata and separately reviewed observations."""

import argparse
import csv
import hashlib
import io
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader
from pypdf.errors import PyPdfError

from run_intake import DATASET, HERE, write_csv

QUEUE = DATASET / "logs" / "needs_page_read.csv"
STAGING = DATASET / "v2" / "staging" / "v2_1"
REVIEW = HERE / "page_review.csv"
FIELDS = [
    "queue_row", "claim_id_or_lead", "url_sha256", "attempted_utc", "http_status",
    "fetch_status", "read_via", "published_date", "read_status", "observation",
]
DATE = re.compile(r"\b20\d\d-\d\d-\d\d\b")
NAMES = {
    line.strip() for line in (DATASET / "tests" / "name_hashes.txt").read_text().splitlines()
    if re.fullmatch(r"[a-f0-9]{64}", line.strip())
}


def redact(text):
    words = list(re.finditer(r"[A-Za-z]+", text))
    spans = set()
    for i, word in enumerate(words):
        for n in range(1, min(3, len(words) - i) + 1):
            group = words[i : i + n]
            key = " ".join(m.group().lower() for m in group)
            if hashlib.sha256(key.encode()).hexdigest() in NAMES:
                spans.update(m.span() for m in group)
    for start, end in reversed(sorted(spans)):
        text = text[:start] + "[withheld]" + text[end:]
    return text


def direct(url):
    parsed = urlsplit(url)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def review_matches(review, url):
    return review.get("url_sha256_prefix") == url_hash(url)[:12]


def url_hash(url):
    return hashlib.sha256(url.encode()).hexdigest() if direct(url) else ""


def apply_review(row, review, url):
    if row["fetch_status"] not in {"text_retrieved", "no_substantive_text"} or not review_matches(review, url):
        return
    row.update({k: review[k] for k in ("published_date", "read_via", "read_status", "observation") if review[k]})


def apply_round2_review(records):
    with (HERE / "round2_queue_review.csv").open(newline="", encoding="utf-8") as stream:
        reviews = list(csv.DictReader(stream))
    snapshots = {}
    for review in reviews:
        snapshot = review["snapshot"]
        if snapshot not in snapshots:
            with (HERE / f"{snapshot}.csv").open(newline="", encoding="utf-8") as stream:
                snapshots[snapshot] = {
                    (r["query_id"], r["target"], r["method"]): r for r in csv.DictReader(stream)
                }
        attempt = snapshots[snapshot][tuple(review[k] for k in ("query_id", "target", "method"))]
        row = records[int(review["queue_row"]) - 1]
        target = records[int(review["target"]) - 1]
        if (row["url_sha256"] != target["url_sha256"]
                or (attempt["method"] == "chrome" and attempt["url_sha256"] != row["url_sha256"])):
            raise ValueError(f"stale round-two URL evidence at row {review['queue_row']}")
        if attempt["method"] == "wayback_chrome":
            meta = snapshots[snapshot][(review["query_id"], review["target"], "wayback_availability")]
            if (meta["status"] != "capture_listed" or not attempt["archive_timestamp"]
                    or meta["archive_timestamp"] != attempt["archive_timestamp"]):
                raise ValueError(f"round-two archive attempt is not tied to a listed capture: {review['queue_row']}")
        status = review["read_status"]
        if status in {"read", "index_only"} and (attempt["status"] != "text_visible" or not attempt["rendered_sha256"]):
            raise ValueError(f"round-two read lacks rendered evidence at row {review['queue_row']}")
        row.update(read_status=status, read_via=review["method"] if status in {"read", "index_only"} else "",
                   observation=f"{review['query_id']}/{review['target']}: {review['observation']}")


def lead_ref(row_number, value):
    return value if re.fullmatch(r"CL\d+", value) else f"queue lead {row_number}"


def first_date(soup):
    for name in ("article:published_time", "datePublished", "pubdate", "date"):
        for attr in ("property", "itemprop", "name"):
            tag = soup.find("meta", attrs={attr: name})
            if tag and (m := DATE.search(tag.get("content", ""))):
                return m.group()
    for script in soup.find_all("script", type="application/ld+json"):
        match = re.search(r'"datePublished"\s*:\s*"(20\d\d-\d\d-\d\d)', script.get_text())
        if match:
            return match.group(1)
    return ""


def fetch(url):
    result = {"attempted_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "http_status": "", "fetch_status": "", "read_via": "",
              "published_date": "", "response_sha256": "", "document_links": [], "text": ""}
    if not direct(url):
        return result | {"fetch_status": "no_direct_url"}
    try:
        res = requests.get(url, timeout=(12, 25))
        result["http_status"] = res.status_code
        result["response_sha256"] = hashlib.sha256(res.content).hexdigest()
        if res.status_code != 200:
            return result | {"fetch_status": f"http_{res.status_code}"}
        content_type = res.headers.get("content-type", "")
        if "pdf" in content_type or res.content.startswith(b"%PDF"):
            pdf = PdfReader(io.BytesIO(res.content))
            body = "\n".join(page.extract_text() or "" for page in pdf.pages)
            via = "http_pdf_text"
        elif "html" in content_type:
            soup = BeautifulSoup(res.content, "html.parser")
            result["published_date"] = first_date(soup)
            result["document_links"] = [
                urljoin(res.url, a["href"]) for a in soup.find_all("a", href=True)
                if re.search(r"\border\b", a.get_text(" ", strip=True), re.I)
                and "/media/" in a["href"]
            ]
            title = soup.title.get_text(" ", strip=True) if soup.title else ""
            for tag in soup.select("script, style, header, footer, nav, noscript, svg"):
                tag.decompose()
            parts = urlsplit(res.url)
            is_profile = parts.netloc in {"x.com", "www.x.com"} and parts.path.strip("/").count("/") == 0
            section = None if is_profile else soup.find("article")
            section = section or soup.find("main") or soup.body or soup
            body = title + "\n" + section.get_text(" ", strip=True)
            via = "http_html"
            if re.search(r"^(just a moment|access denied|attention required|request blocked)", title, re.I):
                return result | {"fetch_status": "bot_or_access_gate"}
        elif content_type.startswith("text/"):
            body, via = res.text, "http_text"
        else:
            return result | {"fetch_status": "unsupported_content_type"}
        status = "text_retrieved" if len(body.strip()) >= 120 else "no_substantive_text"
        return result | {"fetch_status": status, "text": body,
                         "read_via": via if status == "text_retrieved" else ""}
    except (requests.RequestException, OSError, ValueError, PyPdfError) as exc:
        return result | {"fetch_status": type(exc).__name__}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inspect", nargs="*", type=int, help="print transient redacted evidence for selected rows (empty means all)")
    parser.add_argument("--apply-review", action="store_true", help="join review observations onto an existing fetch ledger without retrying")
    parser.add_argument("--snapshot", help="new filename stem for an immutable live fetch snapshot")
    args = parser.parse_args()
    ledger = STAGING / "page_reads_v21.csv"
    if not args.apply_review:
        if not re.fullmatch(r"[a-z0-9_-]+", args.snapshot or ""):
            parser.error("live retries require --snapshot with a new filename stem")
        ledger = HERE / f"{args.snapshot}.csv"
        if ledger.exists():
            parser.error("snapshot already exists")
    with QUEUE.open(newline="", encoding="utf-8") as stream:
        queue = list(enumerate(csv.DictReader(stream), 1))
    reviews = {}
    if REVIEW.exists():
        with REVIEW.open(newline="", encoding="utf-8") as stream:
            reviews = {int(r["queue_row"]): r for r in csv.DictReader(stream)}
    if args.apply_review:
        with (HERE / "page_reads_original.csv").open(newline="", encoding="utf-8") as stream:
            records = list(csv.DictReader(stream))
        with (HERE / "queue_followup_review.csv").open(newline="", encoding="utf-8") as stream:
            followups = {int(r["queue_row"]): r for r in csv.DictReader(stream)}
        with (HERE / "review_http.csv").open(newline="", encoding="utf-8") as stream:
            primary = {r["query_id"] for r in csv.DictReader(stream)
                       if r["fetch_status"] == "text_retrieved" and r["response_sha256"]}
        with (HERE / "page_reader_attempts.csv").open(newline="", encoding="utf-8") as stream:
            reader_checks = {int(r["target"]): r for r in csv.DictReader(stream) if r["query_id"] == "P01"}
        for row, (i, source) in zip(records, queue, strict=True):
            digest = url_hash(source["url"])
            if int(row["queue_row"]) != i or row["url_sha256"] != digest:
                raise ValueError(f"stale fetch ledger at queue row {i}")
            row["claim_id_or_lead"] = lead_ref(i, source["claim_id_or_lead"])
            if row["fetch_status"] == "no_direct_url":
                row["observation"] = "Grouped lead has no supplied page URL."
            review = reviews.get(i, {})
            apply_review(row, review, source["url"])
            if i in followups:
                followup = followups[i]
                row["observation"] = f"{followup['attempts']}: {followup['observation']}"
            if i == 40:
                if not {"H01", "H02"} <= primary:
                    raise ValueError("row 40 public alternative evidence is incomplete")
                row.update(read_status="read", read_via="public_alternative", published_date="2026-08-28")
            if i in reader_checks:
                reader = reader_checks[i]
                if reader["url_sha256"] != digest or reader["status"] != "read" or not reader["rendered_sha256"]:
                    raise ValueError(f"stale page-reader evidence at queue row {i}")
                row["observation"] += " Verified separately in page_reader_attempts.csv (P01)."
        apply_round2_review(records)
        write_csv(ledger, FIELDS, records)
        print(f"{sum(r['read_status'] == 'read' for r in records)} verified page-read rows")
        return
    urls = list(dict.fromkeys(row["url"] for _, row in queue))
    with ThreadPoolExecutor(max_workers=7) as executor:
        fetched = dict(zip(urls, executor.map(fetch, urls)))
    records = []
    for i, row in queue:
        url = row["url"]
        data = fetched[url]
        status = data["fetch_status"]
        if args.inspect is not None and (not args.inspect or i in args.inspect):
            print(f"[{i}] {data['http_status']} {status} {data['published_date']}", flush=True)
            if data["text"]:
                print(redact(data["text"])[:3500], flush=True)
        records.append({"queue_row": i, "claim_id_or_lead": lead_ref(i, row["claim_id_or_lead"]),
                        "url_sha256": url_hash(url),
                        **{k: data[k] for k in ("attempted_utc", "http_status", "fetch_status", "read_via", "published_date", "response_sha256")},
                        "read_status": "pending_review" if status == "text_retrieved" else status,
                        "observation": "Grouped lead has no supplied page URL." if status == "no_direct_url" else ""})
    write_csv(ledger, [*FIELDS, "response_sha256"], records)
    print(f"{len(records)} queue rows; {sum(map(direct, urls))} distinct direct URLs")


if __name__ == "__main__":
    main()

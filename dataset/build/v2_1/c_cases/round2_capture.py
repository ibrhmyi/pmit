"""Record ordinary browser navigation and existing public archive attempts."""

import argparse
import asyncio
import csv
import hashlib
import re
from datetime import datetime, timezone
from urllib.parse import urlsplit

import requests
from playwright.async_api import Error, async_playwright

from read_queue import QUEUE, fetch, redact, url_hash
from run_intake import HERE, write_csv

FIELDS = ("query_id", "target", "method", "attempted_utc", "url_sha256",
          "final_url_sha256", "http_status", "status", "response_sha256",
          "rendered_sha256", "body_chars", "archive_timestamp")
QUEUE_ROWS = (1, 5, 8, 10, 11, 12, 13, 19, 23, 26, 30, 34, 35, 36, 42)
EXPECTED = {
    1: r"wallets?.{0,100}profit|Venezuela.{0,100}Polymarket",
    5: r"ceasefire", 8: r"tweet|insider betting", 10: r"Axiom|70,?000",
    11: r"ceasefire", 12: r"ceasefire", 13: r"Polymarket",
    19: r"Vanderbilt|Siena", 23: r"Vanderbilt|Siena",
    26: r"Nobel", 30: r"Public Citizen", 34: r"RECAP|Opinions|Dockets",
    35: r"RECAP|Opinions|Dockets", 36: r"RECAP|Opinions|Dockets", 42: r"disciplinary|enforcement",
}
GATE = re.compile(
    r"just a moment|checking your browser|verify you are human|attention required|access denied|"
    r"enable javascript and cookies to continue|why did this happen\?|checking if the site connection is secure|"
    r"complete the security check|performing security verification",
    re.I,
)


def read(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def digest(value):
    return hashlib.sha256(value).hexdigest()


def record(query, target, method, url):
    return dict.fromkeys(FIELDS, "") | {
        "query_id": query, "target": target, "method": method, "url_sha256": url_hash(url),
        "attempted_utc": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
    }


async def navigate(context, query, target, method, url):
    row = record(query, target, method, url)
    page = await context.new_page()
    try:
        response = await page.goto(url, wait_until="domcontentloaded", timeout=14000)
        try:
            await page.locator("body").wait_for(timeout=3500)
            visible = await page.locator("body").inner_text(timeout=3500)
        except Error:
            visible = ""
        article = page.locator("article")
        if await article.count():
            visible_article = await article.first.inner_text(timeout=3500)
        else:
            visible_article = ""
        title = await page.title()
        row.update(final_url_sha256=url_hash(page.url), http_status=response.status if response else "",
                   rendered_sha256=digest(visible.encode()), body_chars=len(visible))
        if response:
            try:
                row["response_sha256"] = digest(await asyncio.wait_for(response.body(), timeout=4))
            except (Error, asyncio.TimeoutError):
                pass
        if response and response.status >= 400:
            status = f"http_{response.status}"
        elif GATE.search(title + "\n" + visible[:550]):
            status = "access_gate"
        elif len(visible.strip()) < 350:
            status = "shell_or_short"
        elif str(target).isdigit() and not re.search(EXPECTED[int(target)], visible, re.I):
            status = "target_not_visible"
        else:
            status = "text_visible"
        row["status"] = status
        return row, title, visible_article if len(visible_article) >= 350 else visible
    except Error as exc:
        row["status"] = type(exc).__name__
        return row, "", ""
    finally:
        await page.close()


def availability(query, target, url):
    endpoint = "https://archive.org/wayback/available"
    req = requests.Request("GET", endpoint, params={"url": url}).prepare()
    row = record(query, target, "wayback_availability", req.url)
    capture = ""
    try:
        with requests.Session() as session:
            response = session.send(req, timeout=12)
        row.update(http_status=response.status_code, response_sha256=digest(response.content),
                   final_url_sha256=url_hash(response.url))
        if response.ok:
            closest = response.json().get("archived_snapshots", {}).get("closest", {})
            archive_url = closest.get("url", "")
            if closest.get("available") and urlsplit(archive_url).hostname == "web.archive.org":
                capture = archive_url.replace("http://", "https://", 1)
                row["archive_timestamp"] = closest.get("timestamp", "")
            row["status"] = "capture_listed" if capture else "no_capture_listed"
        else:
            row["status"] = f"http_{response.status_code}"
    except (requests.RequestException, ValueError) as exc:
        row["status"] = type(exc).__name__
    return row, capture


async def main(args):
    queue = read(QUEUE)
    plan = {r["query_id"]: r for r in read(HERE / "round2_queries.csv")}
    jobs = [(q, q, r["query"]) for q, r in plan.items() if r["channel"] in {"browser", "wayback"} and q != "B02"]
    jobs += [("B01", i, queue[i - 1]["url"]) for i in (args.queue_rows or QUEUE_ROWS)]
    if args.targets:
        jobs = [(r["query_id"], r["query_id"], r["url"]) for r in read(HERE / "round2_targets.csv")]
    if args.only:
        jobs = [r for r in jobs if r[0] in args.only]

    async with async_playwright() as runner:
        chrome = await runner.chromium.connect_over_cdp("http://localhost:29229")
        context = await chrome.new_context(accept_downloads=False)
        semaphore = asyncio.Semaphore(5)

        async def check(query, target, url):
            async with semaphore:
                rows = []
                if url.endswith((".pdf", "/dl", ".xml")) or query == "T31":
                    http = await asyncio.to_thread(fetch, url)
                    row = record(query, target, "http_document", url)
                    row.update(attempted_utc=http["attempted_utc"], http_status=http["http_status"],
                               response_sha256=http["response_sha256"], status=http["fetch_status"],
                               body_chars=len(http["text"]))
                    if args.inspect:
                        print(query, redact(http["text"])[:args.inspect], flush=True)
                    return [row]
                if query != "B07":
                    browser_row, title, body = await navigate(context, query, target, "chrome", url)
                    rows.append(browser_row)
                    print(query, target, browser_row["status"], "body", len(body), flush=True)
                    if args.inspect and body:
                        print(query, target, redact(title + "\n" + body)[:args.inspect], flush=True)
                if query == "B07" or (query == "B01" and (browser_row["status"] != "text_visible" or args.archives)):
                    subquery = "B07" if query == "B07" else "B02"
                    meta, capture = await asyncio.to_thread(availability, subquery, target, url)
                    rows.append(meta)
                    if capture:
                        cached, title, body = await navigate(context, subquery, target, "wayback_chrome", capture)
                        cached["archive_timestamp"] = meta["archive_timestamp"]
                        rows.append(cached)
                        if args.inspect and body:
                            print(subquery, target, redact(title + "\n" + body)[:args.inspect], flush=True)
                    if query == "B01" and not any(r["status"] == "text_visible" for r in rows[1:]):
                        cached, title, body = await navigate(
                            context, "B03", target, "archive_today_lookup", "https://archive.today/" + url,
                        )
                        if cached["status"] == "text_visible":
                            cached["status"] = "lookup_only"
                        if args.inspect and body:
                            print("B03", target, redact(title + "\n" + body)[:args.inspect], flush=True)
                        rows.append(cached)
                return rows

        rows = [row for group in await asyncio.gather(*(check(*job) for job in jobs)) for row in group]
        await context.close()
    write_csv(args.output, FIELDS, rows)
    print(f"{len(rows)} browser and archive attempts")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot")
    parser.add_argument("--only", nargs="+")
    parser.add_argument("--queue-rows", nargs="+", type=int, choices=QUEUE_ROWS)
    parser.add_argument("--targets", action="store_true")
    parser.add_argument("--inspect", type=int, nargs="?", const=850, default=0,
                        help="print up to this many redacted characters per attempt")
    parser.add_argument("--archives", action="store_true", help="also check archive availability for unreviewed text")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9_-]+", args.snapshot):
        parser.error("invalid snapshot name")
    args.output = HERE / f"{args.snapshot}.csv"
    if args.output.exists():
        parser.error("snapshot exists")
    asyncio.run(main(args))

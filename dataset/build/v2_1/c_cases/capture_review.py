"""Capture browser and document observations for registered hostile-review probes."""

import argparse
import asyncio
import re

from playwright.async_api import async_playwright

from read_queue import fetch
from round2_capture import FIELDS, navigate, read, record
from run_intake import HERE, write_csv


async def capture(path, wanted):
    jobs = [r for r in read(HERE / "review_queries.csv")
            if r["channel"] in {"pdf", "browser"} and (not wanted or r["query_id"] in wanted)]
    semaphore = asyncio.Semaphore(8)
    async with async_playwright() as runner:
        browser = await runner.chromium.connect_over_cdp("http://localhost:29229")
        context = await browser.new_context()

        async def check(job):
            q, url = job["query_id"], job["query"]
            async with semaphore:
                if job["channel"] == "pdf":
                    raw = await asyncio.to_thread(fetch, url)
                    row = record(q, q, "http_pdf_text", url)
                    row.update(attempted_utc=raw["attempted_utc"], http_status=raw["http_status"],
                               status=raw["fetch_status"], response_sha256=raw["response_sha256"],
                               body_chars=len(raw["text"]))
                else:
                    row, _, body = await navigate(context, q, q, "chrome", url)
                    if row["status"] == "shell_or_short" and len(body.strip()) > 60:
                        row["status"] = "short_text"
                return row

        rows = await asyncio.gather(*(check(job) for job in jobs))
        await context.close()
    write_csv(path, FIELDS, rows)
    print(f"{len(rows)} review source attempts")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot")
    parser.add_argument("--only", nargs="+")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9_-]+", args.snapshot):
        parser.error("invalid snapshot")
    path = HERE / f"{args.snapshot}.csv"
    if path.exists():
        parser.error("choose an unused snapshot name")
    asyncio.run(capture(path, args.only))

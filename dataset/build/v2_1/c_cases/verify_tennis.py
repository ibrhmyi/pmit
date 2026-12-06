"""Verify public analyst links, Gamma IDs and Data API fills without saving player names."""

import argparse
import asyncio
import hashlib
import re
from datetime import datetime, timezone
from urllib.parse import urlparse

import requests
from playwright.async_api import TimeoutError, async_playwright

from round2_capture import read
from run_intake import HERE, write_csv

LEADS = {
    "hua-hin": ("2026-11-15", ("U1", "U3", "U5"), ("7fe210", "869909")),
    "lisbon": ("2026-10-18", ("U7", "U9"), ("16a5aa", "443971")),
    "palermo": ("2026-10-06", ("U7", "U9"), ("7d2b8e",)),
    "serbia": ("2026-08-05", ("U11", "U13"), ("e30e74",)),
    "maanshan": ("2026-08-18", ("U11", "U13"), ("e30e74",)),
    "sharm-el-sheikh": ("2026-12-02", ("U15", "U17"), ("0a456e",)),
    "december-1-retirement": ("2026-12-01", ("U15", "U17"), ("0a456e",)),
    "nonthaburi": ("2026-12-06", ("U19",), ("3b9723",)),
}
FIELDS = ("lead", "query_id", "utc", "status", "result", "slug_sha256", "condition_id",
          "event_id", "wallet", "trade_utc", "transaction_hash", "side", "price", "size",
          "response_sha256")
UNLINKED_SLUG_DIGEST = {
    "serbia": "a1922720a51077abaef5e5b6f1291da7a7372f0e1e734631253779b4c522e0ca",
    "maanshan": "4428bc595fa51cc9052d3e2199c752e960a1723632c079e6205d121e967cc868",
}


def digest(value):
    return hashlib.sha256(value).hexdigest()


async def links(plan):
    async with async_playwright() as runner:
        browser = await runner.chromium.connect_over_cdp("http://localhost:29229")
        context = await browser.new_context()

        async def get(q):
            page = await context.new_page()
            try:
                await page.goto(plan[q], wait_until="domcontentloaded", timeout=18000)
                return q, await page.locator("a[href]").evaluate_all("(xs)=>xs.map(a=>a.href)")
            except TimeoutError:
                return q, []
            finally:
                await page.close()

        result = await asyncio.gather(*(get(q) for q in dict.fromkeys(q for _, qs, _ in LEADS.values() for q in qs)))
        await context.close()
    return dict(result)


def verify(plan, link_sets):
    rows = []

    def api(lead, q, params, **fields):
        row = dict.fromkeys(FIELDS, "") | dict(lead=lead, query_id=q, **fields)
        rows.append(row)
        row["utc"] = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
        try:
            res = requests.get(plan[q], params=params, timeout=14)
            row.update(status=res.status_code, response_sha256=digest(res.content))
            if res.ok:
                return res.json(), row
        except (requests.RequestException, ValueError) as exc:
            row["result"] = type(exc).__name__
        return None, row

    for lead, (day, qs, prefixes) in LEADS.items():
        market_ids = {}
        wallets = {}
        for q in qs:
            for link in link_sets[q]:
                u = urlparse(link)
                if u.hostname not in {"polymarket.com", "polymorphterminal.com", "www.polymarket.com"}:
                    continue
                if (wallet := re.search(r"/(?:profile|wallet)/(0x[0-9a-f]{40})(?:/|$)", u.path.lower())):
                    if wallet[1][2:8] in prefixes:
                        wallets.setdefault(wallet[1], q)
                slug = u.path.rstrip("/").rsplit("/", 1)[-1]
                if u.path.startswith("/event/") and slug.endswith(day):
                    market_ids.setdefault(slug, q)
        for wallet, q in wallets.items():
            rows.append(dict.fromkeys(FIELDS, "") | dict(lead=lead, query_id=q, wallet=wallet,
                                                        result="full_address_in_source_link"))
        for slug, q in market_ids.items():
            rows.append(dict.fromkeys(FIELDS, "") | dict(lead=lead, query_id=q,
                              result="market_in_source_link", slug_sha256=digest(slug.encode())))
        # Two markets are described in the thread but not linked. Recover their
        # exact slugs from this wallet's fills, then verify them independently in Gamma.
        preloaded = {}
        if not market_ids and lead in UNLINKED_SLUG_DIGEST:
            for wallet in wallets:
                data, attempt = api(lead, "U38", {"user": wallet, "limit": 500}, wallet=wallet)
                if isinstance(data, dict) and isinstance(data.get("data"), list):
                    preloaded[wallet] = data["data"]
                    attempt["result"] = f"{len(data['data'])} wallet rows"
                    for trade in data["data"]:
                        slug = trade.get("event_slug", "")
                        if (slug.endswith(day) and digest(slug.encode()) == UNLINKED_SLUG_DIGEST[lead]
                                and trade.get("proxy_wallet", "").lower() == wallet):
                            market_ids.setdefault(slug, "U38")
        mapped = {}
        for slug in market_ids:
            data, row = api(lead, "U34", {"slug": slug}, slug_sha256=digest(slug.encode()))
            for event in data or []:
                for market in event.get("markets", []):
                    if market.get("slug") == slug and market.get("conditionId"):
                        condition = market["conditionId"]
                        row.update(result="exact_market", condition_id=condition, event_id=event["id"])
                        mapped[condition] = event["id"]
        for wallet in wallets:
            for condition, event in (mapped or {"": ""}).items():
                params = {"user": wallet, "limit": 500}
                if condition:
                    params["condition"] = condition
                if not condition and wallet in preloaded:
                    continue
                data, attempt = api(lead, "U37", params, wallet=wallet, condition_id=condition, event_id=event)
                if not isinstance(data, dict) or not isinstance(data.get("data"), list):
                    continue
                data = data["data"]
                matched = [trade for trade in data
                           if trade.get("proxy_wallet", "").lower() == wallet
                           and (not condition or trade.get("condition_id") == condition)]
                attempt["result"] = f"{len(matched)} matching rows in {len(data)} returned"
                for trade in matched if condition else []:
                    rows.append(attempt | dict(result="fill",
                                trade_utc=datetime.fromtimestamp(trade["timestamp"], timezone.utc).isoformat(),
                                transaction_hash=trade.get("transaction_hash", ""),
                                side=trade["side"], price=trade["price"], size=trade["size"]))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9_-]+", args.snapshot):
        parser.error("invalid snapshot")
    path = HERE / f"{args.snapshot}.csv"
    if path.exists():
        parser.error("choose an unused snapshot")
    plan = {r["query_id"]: r["query"] for r in read(HERE / "review_queries.csv")}
    write_csv(path, FIELDS, verify(plan, asyncio.run(links(plan))))

"""A75: freeze market-level comparisons using public Kalshi metadata only."""

import argparse
import csv
import hashlib
import json
import random
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from kalshi_client import KalshiClient, cache_options

HERE = Path(__file__).resolve().parent
DATASET = HERE.parents[2]
DAY = timedelta(days=1)
BANDS = ("<1d", "1-7d", "7-30d", "30-90d", "90-365d", ">=365d")
SETS = ("twin", "placebo")
WINDOW_DAYS = (7, 30, 90, 180, 365)
EXCLUDED_GROUPS = {"bubblemaps-military-cluster", "zachxbt-axiom-2026-02"}
CRYPTO, WEATHER = "Crypto", "Climate and Weather"
ASSETS = "bitcoin|btc|ethereum|eth|solana|sol|xrp|doge|dogecoin|bnb|cardano|ada|avax|link|ltc|litecoin|hype|sui"
ASSET = re.compile(rf"\b(?:{ASSETS})\b")
ASSET_TICKER = re.compile(rf"^(?:kx)?(?:{ASSETS})(?=$|d$|w$|m$|y$|price|range|max|min|above|below)")
PRICE = re.compile(
    r"\bprice (?:range|of|high|low)\b|\b(?:highest|lowest|maximum|minimum|max|min) (?:traded |market )?price\b"
    r"|\bhow (?:high|low) will\b"
)
THRESHOLD = re.compile(r"(?:\b(?:above|below|between|less than|greater than|exceed|reach|dip to|hit)\b|[<>]=?)\s*\$?\s*\d")
PRICE_CONTEXT = re.compile(r"\$\s*\d|\b(?:price|traded|trimmed mean)\b")
OTHER_CRYPTO_QUANTITY = re.compile(
    r"\b(?:trading volume|transaction volume|hash rate|holdings|price ratio|relative performance|"
    r"market share|open interest|outperform|vs|versus)\b"
)
CRYPTO_EXCLUDE = re.compile(
    r"\b(?:etf|airdrop|launch|listing|list on|fdv|market cap(?:italization)?|marketcap|dominance|token sale|"
    r"exploit|hack(?:ed|s)?|reserve|treasury|approv(?:e|al|ed)|sec|halving|fork|unlock|staking|governance|vote)\b"
)
DIRECTIONAL = re.compile(r"\b(?:up or down|updown|price (?:up|down) (?:in|over) (?:the )?next)\b")
INTERVAL = re.compile(r"\bbetween\s*\$?\s*\d[\d,.]*\s*(?:and|to|[-–])\s*\$?\s*\d")
MALFORMED_PRICE = re.compile(r"\$\s*(?![\d\s])")
THRESHOLD_RACE = re.compile(r"\$\s*\d[\d,.]*\s+before\s+\$\s*\d")
BARE_THRESHOLD = re.compile(r"(?:(?:above|below|between|less than|greater than|[<>]=?)\s*)?\$?\s*\d[\d,.]*(?:\s*(?:inches|°[cf]?))?\??")
WEATHER_READING = re.compile(
    r"\b(?:(?:highest|lowest|maximum|minimum|max|min|high|low) temperature|precipitation|rainfall|snowfall|"
    r"inches of (?:rain|snow)|hottest day|temperature in)\b"
)
WEATHER_TICKER = re.compile(r"^kx(?P<kind>high|low|rain|snow)[a-z0-9]+$")
WEATHER_MEASUREMENT = {
    "high": re.compile(r"\b(?:max(?:imum)?|highest|high) (?:temperature|temp)\b"),
    "low": re.compile(r"\b(?:min(?:imum)?|lowest|low) (?:temperature|temp)\b"),
    "rain": re.compile(r"\brain(?:fall)?\b"),
    "snow": re.compile(r"\bsnow(?:fall| accumulation)?\b"),
}
WEATHER_EXCLUDE = re.compile(
    r"\b(?:policy|legislation|bill|ban|regulation|disaster|hurricane|storm|landfall|named storm|tornado|"
    r"earthquake|wildfire|record(?:s| breaking)?|all time)\b"
)
UTC_MS = pa.timestamp("ms", tz="UTC")
VERIFIED_PRECISIONS = {"exact", "hour", "minute"}
RELIABLE_PRECISIONS = VERIFIED_PRECISIONS | {"day"}
SCHEMA = pa.schema([
    ("case_id", pa.string()), ("case_ticker", pa.string()), ("comparison_ticker", pa.string()),
    ("market_set", pa.string()), ("rule", pa.string()), ("relaxation", pa.string()), ("t_ref_utc", UTC_MS),
    ("t_ref_precision", pa.string()), ("t_ref_reliable", pa.bool_()),
    ("case_series_ticker", pa.string()), ("case_event_ticker", pa.string()),
    ("case_duration_band", pa.string()), ("comparison_series_ticker", pa.string()),
    ("comparison_event_ticker", pa.string()), ("comparison_category", pa.string()),
    ("comparison_open_time_utc", UTC_MS), ("comparison_close_time_utc", UTC_MS),
    ("comparison_duration_band", pa.string()), ("close_diff_days", pa.float64()),
    ("selection_rank", pa.int64()), ("case_benchmark_group_id", pa.string()),
])


def utc(value):
    if not value:
        return None
    try:
        ts = datetime.fromisoformat(value) if isinstance(value, str) else value
        return ts.astimezone(timezone.utc) if ts.tzinfo is not None else None
    except (ValueError, OverflowError):
        return None


def duration_band(opened, closed):
    if not opened or not closed or opened >= closed:
        return None
    return BANDS[sum(closed - opened >= limit * DAY for limit in (1, 7, 30, 90, 365))]


def normalized(title):
    return " ".join(re.sub(r"(?<=[a-z])[-/](?=[a-z])", " ", (title or "").lower()).split())


def weather_reading(ticker, title):
    kind = WEATHER_TICKER.fullmatch(ticker)
    return bool(WEATHER_READING.search(title) or (kind and WEATHER_MEASUREMENT[kind["kind"]].search(title)))


def placebo_series(series):
    title, ticker = normalized(series.get("title")), series["ticker"].lower()
    if series["category"] == CRYPTO:
        return not (CRYPTO_EXCLUDE.search(title) or OTHER_CRYPTO_QUANTITY.search(title)) and bool(
            ASSET.search(title) or ASSET_TICKER.match(ticker)
        )
    return series["category"] == WEATHER and not WEATHER_EXCLUDE.search(title) and (
        weather_reading(ticker, title) or bool(WEATHER_TICKER.fullmatch(ticker))
    )


def placebo_rule(series, market):
    title, series_title = normalized(market.get("title")), normalized(series.get("title"))
    ticker = series["ticker"].lower()
    if not title or not placebo_series(series):
        return None
    if series["category"] == CRYPTO and not (CRYPTO_EXCLUDE.search(title) or OTHER_CRYPTO_QUANTITY.search(title)):
        if MALFORMED_PRICE.search(title) or THRESHOLD_RACE.search(title):
            return None
        if (DIRECTIONAL.search(title) or DIRECTIONAL.search(series_title)) and not INTERVAL.search(title):
            return None
        if PRICE.search(title) and (ASSET.search(title) or ASSET_TICKER.match(ticker)):
            return "crypto_price"
        series_price = PRICE.search(series_title) or (
            ASSET_TICKER.match(ticker) and re.search(r"\b(?:price|range|max|min|above|below|one touch)\b", series_title)
        )
        if THRESHOLD.search(title) and (PRICE_CONTEXT.search(title) or series_price) and (
            ASSET.search(title) or (series_price and BARE_THRESHOLD.fullmatch(title))
        ):
            return "crypto_price"
        if series_price and BARE_THRESHOLD.fullmatch(title):
            return "crypto_price"
    if series["category"] == WEATHER and not WEATHER_EXCLUDE.search(title):
        if weather_reading(ticker, title) or (weather_reading(ticker, series_title) and BARE_THRESHOLD.fullmatch(title)):
            return "weather_reading"
    return None


@dataclass(frozen=True, slots=True)
class Market:
    ticker: str
    series: str
    event: str
    category: str
    opened: datetime
    closed: datetime
    band: str
    placebo: str | None = None


@dataclass(frozen=True, slots=True)
class Case:
    case_id: str
    ticker: str
    series: str
    event: str
    opened: datetime
    closed: datetime
    group: str
    day_cut: datetime | None = None
    day_precision: str | None = None

    @property
    def key(self):
        return self.case_id, self.ticker

    @property
    def band(self):
        return duration_band(self.opened, self.closed)


def masked_identifier(value, blocked_hashes):
    pieces = re.findall(r"[a-z0-9']+", value.lower().replace("-", " ").replace("_", " "))
    return any(
        hashlib.sha256(" ".join(pieces[i:i + n]).encode()).hexdigest() in blocked_hashes
        for n in (1, 2, 3) for i in range(len(pieces) - n + 1)
    )


def read_cases(release, case_dates_path):
    groups = {
        r["case_id"]: r["benchmark_group_id"]
        for r in pq.read_table(release / "cases.parquet", columns=["case_id", "benchmark_group_id"]).to_pylist()
    }
    with case_dates_path.open(encoding="utf-8", newline="") as stream:
        case_dates = {
            r["case_id"]: (
                datetime.combine(date.fromisoformat(r["event_date_earliest"]), time.min, timezone.utc)
                if r["event_date_earliest"] else None,
                r["event_date_precision"] or None,
            )
            for r in csv.DictReader(stream)
        }
    columns = ["case_id", "ticker", "series_ticker", "event_ticker", "open_time_utc", "close_time_utc"]
    cases = [
        Case(r["case_id"], r["ticker"], r["series_ticker"], r["event_ticker"], r["open_time_utc"],
             r["close_time_utc"], groups[r["case_id"]], *case_dates[r["case_id"]])
        for r in pq.read_table(release / "kalshi_markets.parquet", columns=columns).to_pylist()
    ]
    if len({c.key for c in cases}) != len(cases) or any(not (c.event and c.group and c.band) for c in cases):
        raise ValueError("Invalid frozen Kalshi case keys, times, groups or events")
    return sorted(cases, key=lambda c: c.key)


def read_cuts(path, cases):
    cuts = {}
    if path is None:
        return cuts
    keys = {c.key for c in cases}
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if not {"case_id", "case_ticker", "t_news_utc"} <= set(reader.fieldnames or ()):
            raise ValueError("Cuts CSV requires case_id, case_ticker, t_news_utc")
        for row in reader:
            key = row["case_id"], row["case_ticker"]
            ts = utc(row["t_news_utc"])
            if key not in keys or key in cuts or ts is None:
                raise ValueError("Cuts CSV contains an unknown or duplicate key or a missing/unzoned cut")
            precision = row.get("t_news_precision") or "exact"
            if precision not in VERIFIED_PRECISIONS:
                raise ValueError("Verified cut precision must be exact, hour or minute")
            cuts[key] = ts, precision
    return cuts


def filter_markets(rows, series, blocked_hashes, needed_bands):
    markets = {}
    blocked = set()
    ticker = series["ticker"]
    for row in rows:
        if row.get("status") not in ("finalized", "settled"):
            continue
        key, event = row.get("ticker"), row.get("event_ticker")
        opened, closed = utc(row.get("open_time")), utc(row.get("close_time"))
        band = duration_band(opened, closed)
        if not key or not event or not band or band not in needed_bands or key in markets:
            continue
        if any(masked_identifier(x, blocked_hashes) for x in (key, event, ticker)):
            blocked.add(key)
            continue
        markets[key] = Market(key, ticker, event, series["category"], opened, closed, band,
                              placebo_rule(series, row) if series["category"] in (CRYPTO, WEATHER) else None)
    return markets, len(blocked)


def fetch_markets(client, series, blocked_hashes, needed_bands):
    return filter_markets(client.settled_markets(series["ticker"]), series, blocked_hashes, needed_bands)


def primary_candidates(case, markets, case_tickers):
    return [
        m for m in markets if m.ticker not in case_tickers and m.event != case.event
        and m.series == case.series and abs(m.closed - case.closed) <= 365 * DAY
    ]


def merge_windows(windows):
    merged = []
    for lower, upper in sorted(windows):
        if merged and lower <= merged[-1][1] + 1:
            merged[-1] = merged[-1][0], max(upper, merged[-1][1])
        else:
            merged.append((lower, upper))
    return merged


def new_windows(windows, covered):
    for lower, upper in merge_windows(windows):
        for start, end in covered:
            if end < lower:
                continue
            if start > upper:
                break
            if lower < start:
                yield lower, start - 1
            lower = end + 1
            if lower > upper:
                break
        if lower <= upper:
            yield lower, upper


def event_series(event, series):
    while event:
        if event in series:
            return event
        event, _, _ = event.rpartition("-")
    return None


def live_fallback(client, cases, fallback, categories, markets, info, needed, blocked_hashes, workers, snapshot=None):
    if not fallback:
        return {}, 0
    inventory = {s["ticker"] for s in client.pages("/series", "series")}
    if not needed.keys() <= {info[t]["category"] for t in inventory if t in info}:
        raise ValueError("Missing fallback categories in the official series inventory")
    covered, searched, unmatched = [], [], set()
    winners = defaultdict(list)
    pending = sorted(fallback, key=lambda c: c.key)
    live = {}
    blocked = 0

    limits = {
        (w["lower_unix_seconds"], w["upper_unix_seconds"]): w["pages"] for w in snapshot or ()
    }

    def read_window(bounds):
        lower, upper = bounds
        batch = defaultdict(list)
        unknown = set()
        for row in client.live_window(lower, upper, max_pages=limits.get(bounds)):
            closed = utc(row.get("close_time"))
            if closed is None or not lower <= closed.timestamp() < upper + 1:
                raise ValueError("Live Kalshi window returned a close outside its requested bounds")
            event = row.get("event_ticker")
            ticker = event_series(event, inventory) if event else None
            category = info[ticker]["category"] if ticker in info else None
            if category in needed:
                if duration_band(utc(row.get("open_time")), closed) in needed[category]:
                    batch[ticker].append(row)
            elif ticker is None and duration_band(utc(row.get("open_time")), closed) in bands_needed:
                unknown.add(event)
        return batch, unknown

    bands_needed = set().union(*needed.values())
    for radius in WINDOW_DAYS:
        delta = radius * 86400
        windows = [
            (int(c.closed.timestamp()) - delta, int(c.closed.timestamp()) + delta + 1)
            for c in pending
        ]
        uncovered = sorted(limits) if snapshot is not None else list(new_windows(windows, covered))
        print(f"Fallback live ±{radius}d: {len(pending)} rows, {len(uncovered)} new close windows",
              file=sys.stderr, flush=True)
        for batch, unknown in workers.map(read_window, uncovered):
            unmatched.update(unknown)
            for ticker, rows in batch.items():
                accepted, rejected = filter_markets(rows, info[ticker], blocked_hashes, needed[info[ticker]["category"]])
                live.update(accepted)
                blocked += rejected
        covered = merge_windows(covered + windows) if snapshot is None else merge_windows(
            (w["lower_unix_seconds"], w["upper_unix_seconds"]) for w in snapshot if w["complete"]
        )
        winners.clear()
        rows, _ = select(cases, markets | live, categories, {})
        for row in rows:
            if row["rule"] == "same_category_duration_band":
                winners[row["case_id"], row["case_ticker"]].append(row["comparison_close_time_utc"])
        # Recheck earlier rows: adding options can change global round-robin allocation.
        pending = []
        for case in fallback:
            picks = winners[case.key]
            if len(picks) == 3:
                distance = max(abs((closed - case.closed).total_seconds()) for closed in picks)
                center = case.closed.timestamp()
                if any(lower < center - distance and center + distance < upper for lower, upper in covered):
                    continue
            pending.append(case)
        searched.append({"radius_days": radius, "new_close_windows_unix_seconds": uncovered,
                         "rows_without_three_proven_live_window_matches": len(pending)})
        if not pending or snapshot is not None:
            break
    markets.update(live)
    return {"endpoint": "/markets", "window_rounds": searched,
            "frozen_page_scope": snapshot,
            "unassigned_series_events_in_needed_bands": len(unmatched),
            "series_assignment": "longest official series ticker at an event ticker hyphen boundary"}, blocked


def collect(client, cases, blocked_hashes):
    case_series = sorted({c.series for c in cases})
    case_tickers = {c.ticker for c in cases}
    markets, blocked, info = {}, {}, {}
    completed = set()
    case_bands = {c.band for c in cases}
    with ThreadPoolExecutor(max_workers=12) as workers:
        def load(tickers):
            pending = sorted(set(tickers) - completed)
            batches = workers.map(
                lambda s: fetch_markets(client, info[s], blocked_hashes, BANDS if s in case_series else case_bands),
                pending,
            )
            for i, (s, (rows, n_blocked)) in enumerate(zip(pending, batches, strict=True), 1):
                markets[s] = rows
                blocked[s] = n_blocked
                completed.add(s)
                if i % 500 == 0:
                    print(f"Processed {i}/{len(pending)} series", file=sys.stderr, flush=True)

        for ticker, series in zip(case_series, workers.map(client.series, case_series), strict=True):
            if series["ticker"] != ticker or not series["category"]:
                raise ValueError(f"Invalid official series metadata for {ticker}")
            info[ticker] = series
        load(case_series)
        case_categories = {s: info[s]["category"] for s in case_series}
        fallback = [c for c in cases if not primary_candidates(c, markets[c.series].values(), case_tickers)]
        needed = defaultdict(set)
        for case in fallback:
            needed[case_categories[case.series]].add(case.band)
        categories = sorted(needed.keys() | {CRYPTO, WEATHER})
        placebo_tickers = set()
        inventories = {}
        for category, entries in zip(categories, workers.map(client.category_series, categories), strict=True):
            if not entries:
                raise ValueError(f"No series metadata returned for category {category}")
            inventories[category] = set()
            for series in entries:
                if series.get("category") != category:
                    continue
                ticker = series["ticker"]
                inventories[category].add(ticker)
                info.setdefault(ticker, series)
                if placebo_series(info[ticker]):
                    placebo_tickers.add(ticker)
        print(f"Reading full live/archive listings for {len(placebo_tickers)} screened placebo series",
              file=sys.stderr, flush=True)
        load(placebo_tickers)
        all_markets = {}
        for s in sorted(markets):
            for ticker, market in markets[s].items():
                if ticker in all_markets and market != all_markets[ticker]:
                    raise ValueError("Conflicting series for a market ticker")
                all_markets[ticker] = market
        manifest = json.loads((HERE / "fallback_archive_series.json").read_text())
        archive = {
            category: sorted(set(manifest[category]) & inventories[category] - completed)
            for category in sorted(needed)
        }
        archive_tickers = sorted(set().union(*archive.values()))
        print(f"Reading {len(archive_tickers)} frozen fallback archive series", file=sys.stderr, flush=True)

        def read_archive(ticker):
            series = info[ticker]
            return filter_markets(client.archive_markets(ticker), series, blocked_hashes, needed[series["category"]])

        for ticker, (rows, n_blocked) in zip(archive_tickers, workers.map(read_archive, archive_tickers), strict=True):
            for key, market in rows.items():
                all_markets.setdefault(key, market)
            blocked[ticker] = n_blocked
        live_scope, live_blocked = live_fallback(
            client, cases, fallback, case_categories, all_markets, info, needed, blocked_hashes, workers,
            snapshot=json.loads((HERE / "fallback_live_scope.json").read_text()),
        )
    scope = {
        "case_series_fully_paged": len(case_series),
        "placebo_series_fully_paged": dict(sorted(Counter(info[t]["category"] for t in placebo_tickers).items())),
        "fallback_archive": {
            "exhaustive": False, "endpoint": "/historical/markets", "manifest": "fallback_archive_series.json",
            "scope": "Official-category series with complete archived pagination in the stopped run's cache",
            "categories": {
                c: {"duration_bands": sorted(needed[c]), "official_series": len(inventories[c]),
                    "manifest_series": len(archive[c]), "already_fully_paged_series": len(inventories[c] & completed)}
                for c in sorted(needed)
            },
        },
        "fallback_live": live_scope,
    }
    return all_markets, case_categories, sum(blocked.values()) + live_blocked, scope


def select(cases, markets, categories, cuts):
    case_tickers = {c.ticker for c in cases}
    series, bands, placebo = defaultdict(list), defaultdict(list), defaultdict(list)
    for market in markets.values():
        if market.ticker in case_tickers:
            continue
        series[market.series].append(market)
        bands[market.category, market.band].append(market)
        if market.placebo:
            placebo[market.band].append(market)
    keys = sorted(cases, key=lambda c: c.key)
    ranked = {}
    rng = random.Random(192)
    for case in keys:
        primary = primary_candidates(case, series[case.series], case_tickers)
        twins = primary if primary else [
            m for m in bands[categories[case.series], case.band]
            if m.series != case.series and m.event != case.event
        ]
        for kind, pool in (("twin", twins), ("placebo", placebo[case.band])):
            ranked[kind, case.key] = (
                iter(sorted(sorted(pool, key=lambda m: m.ticker),
                            key=lambda m: (abs(m.closed - case.closed), m.ticker, rng.random()))),
                len(pool),
                "same_series" if primary else "same_category_duration_band",
            )
    used, rows, counts = set(), [], Counter()
    for kind in SETS:
        for rank in range(1, 4):
            for case in keys:
                pool, _, twin_rule = ranked[kind, case.key]
                comp = next((m for m in pool if m.ticker not in used), None)
                if comp is None:
                    continue
                used.add(comp.ticker)
                counts[kind, case.key] += 1
                rule = twin_rule if kind == "twin" else comp.placebo
                t_ref, precision = cuts.get(case.key, (case.day_cut, case.day_precision))
                rows.append(dict(
                    case_id=case.case_id, case_ticker=case.ticker, comparison_ticker=comp.ticker,
                    market_set=kind, rule=rule,
                    relaxation="series_to_category_duration_band" if rule == "same_category_duration_band" else "none",
                    t_ref_utc=t_ref, t_ref_precision=precision,
                    t_ref_reliable=t_ref is not None and precision in RELIABLE_PRECISIONS,
                    case_series_ticker=case.series, case_event_ticker=case.event, case_duration_band=case.band,
                    comparison_series_ticker=comp.series, comparison_event_ticker=comp.event,
                    comparison_category=comp.category, comparison_open_time_utc=comp.opened,
                    comparison_close_time_utc=comp.closed, comparison_duration_band=comp.band,
                    close_diff_days=abs(comp.closed - case.closed) / DAY, selection_rank=rank,
                    case_benchmark_group_id=case.group,
                ))
    shortfalls = []
    for kind in SETS:
        for case in keys:
            _, eligible, twin_rule = ranked[kind, case.key]
            n = counts[kind, case.key]
            if n < 3:
                shortfalls.append(dict(
                    case_id=case.case_id, case_ticker=case.ticker, case_series_ticker=case.series,
                    benchmark_group_id=case.group, case_duration_band=case.band, market_set=kind,
                    rule=twin_rule if kind == "twin" else "strict_a14_same_band",
                    eligible_before_allocation=eligible, selected=n, missing=3 - n,
                    reason="no_eligible_market" if not eligible else (
                        "global_pool_exhausted" if n < min(eligible, 3) else "fewer_than_three_eligible"
                    ),
                ))
    return rows, shortfalls


def summarize(cases, selected, shortfalls, excluded):
    cases = [c for c in cases if c.group not in excluded]
    return {
        "case_rows": len(cases), "case_tickers": len({c.ticker for c in cases}),
        "independent_case_groups": len({c.group for c in cases}),
        "market_sets": {
            kind: counts_for_set(cases, [r for r in selected if r["market_set"] == kind
                                        and r["case_benchmark_group_id"] not in excluded],
                                 [r for r in shortfalls if r["market_set"] == kind and r["benchmark_group_id"] not in excluded])
            for kind in SETS
        },
    }


def counts_for_set(cases, selected, shortfalls):
    bands = Counter(c.band for c in cases)
    matched = Counter(r["case_duration_band"] for r in selected)
    return {
        "selected": len(selected), "slots": 3 * len(cases), "shortfall": sum(r["missing"] for r in shortfalls),
        "independent_case_groups_with_match": len({r["case_benchmark_group_id"] for r in selected}),
        "by_case_duration_band": {
            b: {"selected": matched[b], "slots": 3 * bands[b], "missing": 3 * bands[b] - matched[b]} for b in BANDS
        },
        **{"by_" + key: dict(Counter(r[key] for r in selected)) for key in (
            "rule", "relaxation", "comparison_duration_band", "case_series_ticker",
            "comparison_series_ticker", "case_benchmark_group_id",
        )},
        "null_t_ref_utc": sum(r["t_ref_utc"] is None for r in selected),
        "reliable_t_ref": sum(r["t_ref_reliable"] for r in selected),
        "fallback_case_series": sorted({r["case_series_ticker"] for r in selected + shortfalls
                                         if r["rule"] == "same_category_duration_band"}),
        "shortfalls": shortfalls,
    }


def write_outputs(out, cases, rows, shortfalls, blocked, scope):
    out.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pylist(rows, schema=SCHEMA)
    pq.write_table(table, out / "kalshi_comparison_markets.parquet", compression="zstd")
    with (out / "kalshi_comparison_markets.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, SCHEMA.names, lineterminator="\n")
        writer.writeheader()
        for row in table.to_pylist():
            writer.writerow({k: v.isoformat(timespec="milliseconds").replace("+00:00", "Z") if isinstance(v, datetime) else v
                             for k, v in row.items()})
    summary = {
        "candidate_scope": scope, "markets_excluded_by_identifier_name_gate": blocked,
        "all": summarize(cases, rows, shortfalls, set()),
        "excluded_groups": sorted(EXCLUDED_GROUPS),
        "without_named_groups": summarize(cases, rows, shortfalls, EXCLUDED_GROUPS),
    }
    (out / "selection_summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cache_options(parser)
    parser.add_argument("--cuts-csv", type=Path)
    parser.add_argument("--release-data", type=Path, default=DATASET / "release/data")
    parser.add_argument("--case-dates-csv", type=Path, default=DATASET / "data/cases.csv")
    parser.add_argument("--output-dir", type=Path, default=HERE)
    args = parser.parse_args()
    cases = read_cases(args.release_data, args.case_dates_csv)
    cuts = read_cuts(args.cuts_csv, cases)
    blocked_hashes = set((DATASET / "tests/name_hashes.txt").read_text().splitlines())
    client = KalshiClient(args.cache_dir, no_cache=args.no_cache)
    markets, categories, blocked, scope = collect(client, cases, blocked_hashes)
    rows, shortfalls = select(cases, markets, categories, cuts)
    write_outputs(args.output_dir, cases, rows, shortfalls, blocked, scope)
    print(dict(Counter(r["market_set"] for r in rows)))


if __name__ == "__main__":
    main()

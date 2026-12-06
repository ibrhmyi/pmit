"""Unauthenticated Kalshi public metadata API."""

import hashlib
import json
import threading
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from uuid import uuid4

BASE_URL = "https://api.elections.kalshi.com/trade-api/v2"
DEFAULT_CACHE = Path.home() / ".local/pmit-e-cache/api_v1"


def cache_options(parser):
    parser.add_argument("--cache-dir", type=Path, default=DEFAULT_CACHE)
    parser.add_argument("--no-cache", action="store_true", help="Do not read or write the API cache")


def retry_seconds(value):
    if not value:
        return 0.0
    try:
        return max(0.0, float(value))
    except ValueError:
        try:
            return max(0.0, (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds())
        except (TypeError, ValueError, OverflowError):
            return 0.0


class KalshiClient:
    def __init__(self, cache_dir=DEFAULT_CACHE, *, no_cache=False):
        self.cache_dir = None if no_cache else Path(cache_dir).expanduser()
        if self.cache_dir is not None:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.next_request = 0.0
        self.spacing = 0.075

    def _pace(self):
        while True:
            with self.lock:
                now = time.monotonic()
                wait = self.next_request - now
                if wait <= 0:
                    self.next_request = now + self.spacing
                    return
            time.sleep(wait)

    def _observe(self, headers, *, throttled=False, backoff=0.0):
        delay = max(backoff, retry_seconds(headers.get("Retry-After")))
        try:
            remaining = float(headers.get("X-RateLimit-Remaining", "inf"))
            cost = float(headers.get("X-RateLimit-Cost", "0"))
            limit = float(headers.get("X-RateLimit-Limit", "0"))
            reset = float(headers.get("X-RateLimit-Reset", "0"))
        except ValueError:
            remaining, cost, limit, reset = float("inf"), 0.0, 0.0, 0.0
        with self.lock:
            if throttled:
                self.spacing = min(1.0, self.spacing * 1.5)
                delay = max(delay, reset if 0 < reset <= 60 else 0.0)
            elif remaining <= 2 * cost:
                self.spacing = min(1.0, self.spacing * 1.15)
            elif remaining > limit / 2:
                self.spacing = max(0.075, self.spacing * 0.98)
            self.next_request = max(self.next_request, time.monotonic() + delay)

    def get(self, path, **params):
        if not path.startswith("/") or path.startswith("//"):
            raise ValueError("Expected a Kalshi API path")
        query = urlencode(sorted(params.items()))
        target = path + ("?" + query if query else "")
        cache = self._cache_path(target)
        if cache is not None and cache.is_file():
            return json.loads(cache.read_bytes())
        request = Request(BASE_URL + target, headers={"Accept": "application/json", "User-Agent": "PMIT-Kalshi-A75"})
        for attempt in range(6):
            self._pace()
            try:
                with urlopen(request, timeout=30) as response:
                    body = response.read()
                    self._observe(response.headers)
                data = json.loads(body)
                if not isinstance(data, dict):
                    raise ValueError(f"Unexpected Kalshi response for {path}")
                if cache is not None:
                    temp = cache.with_suffix(f".{uuid4().hex}.tmp")
                    temp.write_bytes(body)
                    temp.replace(cache)
                return data
            except HTTPError as exc:
                if attempt == 5 or (exc.code != 429 and not 500 <= exc.code < 600):
                    raise
                self._observe(exc.headers, throttled=exc.code == 429, backoff=2**attempt)
            except (URLError, TimeoutError):
                if attempt == 5:
                    raise
                time.sleep(2**attempt)

    def _cache_path(self, target):
        if self.cache_dir is not None:
            return self.cache_dir / (hashlib.sha256(target.encode()).hexdigest() + ".json")
        return None

    def _market_page_limit(self, path, params):
        legacy_query = urlencode(sorted((params | {"limit": 200}).items()))
        cached = self._cache_path(path + "?" + legacy_query)
        return 200 if cached is not None and cached.is_file() else 1000

    def pages(self, path, field, *, market_pages=False, max_pages=None, deadline=None, **params):
        seen = set()
        count = 0
        while True:
            if deadline is not None and time.monotonic() >= deadline:
                raise TimeoutError("Pagination deadline exceeded")
            page_params = params | {"limit": self._market_page_limit(path, params)} if market_pages else params
            data = self.get(path, **page_params)
            rows = data.get(field)
            if not isinstance(rows, list):
                raise ValueError(f"Missing {field} list in {path}")
            yield from rows
            count += 1
            if count == max_pages:
                return
            cursor = data.get("cursor")
            if not cursor:
                return
            if cursor in seen:
                raise ValueError(f"Repeated cursor in {path}")
            seen.add(cursor)
            params["cursor"] = cursor

    def series(self, ticker):
        return self.get(f"/series/{ticker}")["series"]

    def category_series(self, category):
        return list(self.pages("/series", "series", category=category))

    def archive_markets(self, ticker):
        return self.pages("/historical/markets", "markets", market_pages=True, series_ticker=ticker)

    def live_window(self, lower, upper, max_pages=None):
        return self.pages(
            "/markets", "markets", status="settled", min_close_ts=lower, max_close_ts=upper, limit=1000,
            max_pages=max_pages,
        )

    def settled_markets(self, ticker):
        yield from self.pages("/markets", "markets", market_pages=True, series_ticker=ticker, status="settled")
        yield from self.archive_markets(ticker)

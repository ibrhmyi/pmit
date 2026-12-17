from dataclasses import replace
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import pyarrow.parquet as pq
import pytest

from kalshi_client import KalshiClient
from select_comparisons import (
    Case, Market, duration_band, event_series, live_fallback, merge_windows, new_windows, placebo_rule, read_cuts,
    select, write_outputs,
)

START = datetime(2026, 1, 1, tzinfo=timezone.utc)
DAY = timedelta(days=1)


def case(key, series, event):
    return Case(key, "case-" + key, series, event, START, START + DAY, key)


def market(key, series="S", event="B", close=1, band="1-7d", placebo=None):
    end = START + DAY * close
    return Market(key, series, event, "test", end - DAY, end, band, placebo)


def test_round_robin_fallback_and_unique_controls():
    cases = [case("a", "S", "A"), case("b", "S", "A"), case("c", "other", "A")]
    markets = {m.ticker: m for m in (
        market("same-1"), market("same-2"), market("same-3"), market("case-b"),
        market("other-event", event="A", series="X"),
        market("fallback", series="X", close=2),
        market("cross-set", series="X", close=3, placebo="crypto_price"),
        market("placebo-a", series="P", close=4, placebo="crypto_price"),
        market("placebo-b", series="P", close=4, placebo="crypto_price"),
        market("wrong-band-placebo", series="P", band="7-30d", placebo="crypto_price"),
    )}
    rows, shortfalls = select(cases[::-1], dict(reversed(list(markets.items()))), {"other": "test", "S": "test"}, {})
    pairs = [(r["case_id"], r["comparison_ticker"]) for r in rows if r["market_set"] == "twin"]
    assert pairs == [("a", "same-1"), ("b", "same-2"), ("c", "same-3"), ("c", "fallback"), ("c", "cross-set")]
    assert [r["comparison_ticker"] for r in rows if r["market_set"] == "placebo"] == ["placebo-a", "placebo-b"]
    assert len({r["comparison_ticker"] for r in rows}) == len(rows)
    assert next(r for r in shortfalls if r["case_id"] == "a" and r["market_set"] == "twin")["reason"] == "global_pool_exhausted"
    assert all(r["relaxation"] == "series_to_category_duration_band" for r in rows if r["case_id"] == "c")


@pytest.mark.parametrize(("days", "expected"), list(zip((0.5, 1, 7, 30, 90, 365), (
    "<1d", "1-7d", "7-30d", "30-90d", "90-365d", ">=365d",
))))
def test_duration_boundaries(days, expected):
    assert duration_band(START, START + days * DAY) == expected


@pytest.mark.parametrize(("category", "series", "title", "result"), [
    ("Crypto", ("KXBTC", "Bitcoin range"), "Bitcoin price range on July 1?", "crypto_price"),
    ("Crypto", ("KXBTC", "Bitcoin range"), "Will Bitcoin be above $80,000?", "crypto_price"),
    ("Crypto", ("KXBTC", "Bitcoin range"), "Will Bitcoin ETF trading be above $40?", None),
    ("Crypto", ("KXBTC", "Bitcoin range"), "Bitcoin price up in next 15 mins?", None),
    ("Crypto", ("KXBTC", "Bitcoin range"), "Bitcoin trading volume above $1 billion?", None),
    ("Crypto", ("KXBTC", "Bitcoin range"), "Will Bitcoin hit $60,000 before $100,000?", None),
    ("Crypto", ("KXSOLMAXM", "Maximum Solana price"), "Will the spot price of Solana be above $ before October?", None),
    ("Climate and Weather", ("KXHIGHNY", "Highest temperature in NYC"), "Will the maximum temperature be >63°?", "weather_reading"),
    ("Climate and Weather", ("KXRAINSEAM", "RAIN SEATTLE"), "Rain in Seattle in October?", "weather_reading"),
    ("Climate and Weather", ("KXHIGHNY", "Highest temperature in NYC"), "Will the all-time temperature record fall?", None),
    ("Financials", ("KXLOW", "Retail KPI"), "Below $653.50?", None),
])
def test_placebo_market_screen(category, series, title, result):
    ticker, series_title = series
    assert placebo_rule({"category": category, "ticker": ticker, "title": series_title}, {"title": title}) == result


def test_reference_time_typed_null(tmp_path):
    c, m = case("a", "S", "A"), market("match", close=4)
    rows, missing = select([c], {m.ticker: m}, {"S": "test"}, {})
    write_outputs(tmp_path, [c], rows, missing, 0, {})
    table = pq.read_table(tmp_path / "kalshi_comparison_markets.parquet")
    assert str(table.schema.field("t_ref_utc").type) == "timestamp[ms, tz=UTC]"
    assert table["t_ref_utc"].to_pylist() == [None]
    assert table["t_ref_reliable"].to_pylist() == [False]


def test_pagination_and_repeated_cursor():
    client = KalshiClient(no_cache=True)
    client.get = Mock(side_effect=[{"markets": [1], "cursor": "a"}, {"markets": [2], "cursor": "b"}, {"markets": [3]}])
    assert list(client.pages("/markets", "markets", series_ticker="S")) == [1, 2, 3]
    assert [c.kwargs.get("cursor") for c in client.get.call_args_list] == [None, "a", "b"]
    client.get = Mock(return_value={"markets": [], "cursor": "again"})
    with pytest.raises(ValueError, match="Repeated cursor"):
        list(client.pages("/markets", "markets"))


def test_market_pagination_resumes_cached_pages(tmp_path):
    client = KalshiClient(tmp_path)
    cache = client._cache_path("/markets?limit=200&series_ticker=S&status=settled")
    cache.touch()
    client.get = Mock(side_effect=[{"markets": [1], "cursor": "next"}, {"markets": [2]}, {"markets": [3]}])
    assert list(client.settled_markets("S")) == [1, 2, 3]
    assert [c.kwargs["limit"] for c in client.get.call_args_list] == [200, 1000, 1000]


def test_window_shells_and_official_event_prefix():
    covered = merge_windows([(3, 5), (5, 7), (11, 12)])
    assert list(new_windows([(1, 13), (12, 14)], covered)) == [(1, 2), (8, 10), (13, 14)]
    assert event_series("KXS-SUB-26MAR05", {"KXS", "KXS-SUB"}) == "KXS-SUB"
    assert event_series("KXS2-26MAR05", {"KXS"}) is None


def test_live_fallback_stops_after_three_globally_available_nearby_matches():
    c = case("a", "S", "A")
    series = {"ticker": "F", "category": "test"}
    live_rows = [
        {"ticker": f"F-{i}", "status": "finalized", "event_ticker": "F-26",
         "open_time": START.isoformat(), "close_time": (START + DAY * i).isoformat()}
        for i in range(1, 4)
    ]
    client = Mock()
    client.pages.return_value = [series]
    client.live_window.return_value = live_rows
    markets = {}
    with ThreadPoolExecutor() as workers:
        scope, blocked = live_fallback(
            client, [c], [c], {"S": "test"}, markets, {"F": series}, {"test": {"1-7d"}}, set(), workers,
        )
    assert list(markets) == ["F-1", "F-2", "F-3"]
    assert blocked == 0
    assert [r["radius_days"] for r in scope["window_rounds"]] == [7]
    assert scope["window_rounds"][0]["rows_without_three_proven_live_window_matches"] == 0


@pytest.mark.parametrize(("precision", "reliable"), [
    ("day", True), ("month", False), ("quarter", False), ("year", False), ("range", False),
])
def test_day_cut_and_verified_override(tmp_path, precision, reliable):
    c = replace(case("a", "S", "A"), day_cut=START, day_precision=precision)
    m = market("match", close=4)
    rows, _ = select([c], {m.ticker: m}, {"S": "test"}, {})
    assert (rows[0]["t_ref_utc"], rows[0]["t_ref_precision"], rows[0]["t_ref_reliable"]) == (
        START, precision, reliable,
    )
    path = tmp_path / "cuts.csv"
    path.write_text("case_id,case_ticker,t_news_utc,t_news_precision\na,case-a,2026-01-01T06:00:00Z,hour\n")
    rows, _ = select([c], {m.ticker: m}, {"S": "test"}, read_cuts(path, [c]))
    assert (rows[0]["t_ref_utc"], rows[0]["t_ref_precision"], rows[0]["t_ref_reliable"]) == (
        START + DAY / 4, "hour", True,
    )

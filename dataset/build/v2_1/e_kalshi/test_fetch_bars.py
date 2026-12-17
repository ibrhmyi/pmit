from unittest.mock import Mock
from urllib.error import HTTPError

from fetch_bars import MIXED_SOURCE, SOURCES, minute_bars, pull

COMPARISON = {"case_id": "case-a", "comparison_ticker": "ticker-a",
              "comparison_series_ticker": "series-a", "market_set": "placebo",
              "t_ref_utc": "2026-01-01T12:00:00Z"}


def trade(key, price, count, second):
    return {"trade_id": key, "created_time": f"2026-01-01T12:00:{second}.100Z",
            "yes_price_dollars": price, "count_fp": count}


def test_deduplication_ohlc_and_notional_use_full_minute():
    a, b, c = trade("a", ".2", "1.5", "02"), trade("b", ".6", "2", "02"), trade("c", ".4", "1.5", "59")
    live, archive = SOURCES.values()
    (bar,) = minute_bars(COMPARISON, [(live, [b, a]), (archive, [a, c])])
    assert bar["minute_utc"].isoformat() == "2026-01-01T12:00:00+00:00"
    assert bar["market_set"] == "placebo" and bar["data_source"] == MIXED_SOURCE
    assert (bar["n_trades"], bar["n_contracts_traded"], bar["notional_usd"], bar["vwap_yes_price_usd"]) == (3, 5, 2.1, 0.42)
    assert tuple(bar[f"{field}_yes_price_usd"] for field in ("open", "high", "low", "close")) == (.2, .6, .2, .4)


def test_incomplete_archive_discards_partial_live_history():
    client = Mock()
    client.pages.side_effect = [[trade("a", ".2", "1", "02")], HTTPError("", 503, "", {}, None)]
    assert pull(client, COMPARISON, float("inf"), 60) == ([], "http_503", "/historical/trades")
    assert all(c.kwargs["ticker"] == "ticker-a" and not any(k.endswith("_ts") for k in c.kwargs)
               for c in client.pages.call_args_list)


def test_empty_public_history_is_not_imputed():
    client = Mock()
    client.pages.return_value = []
    assert pull(client, COMPARISON, float("inf"), 60) == ([], "no_public_trades", None)

import copy
import json
from pathlib import Path

import pytest

from pmit_app.forward import clean_trade, history_for, is_open, score_pretrade, trade_key
from pmit_app.ledger import append, read_log
from pmit_app.resolve import report, resolution


def trade(ts=1000000, price=.2, size=100, token="yes", wallet="0x" + "a" * 40, side="BUY"):
    return dict(timestamp=ts, price=price, size=size, token_id=token, proxy_wallet=wallet,
                side=side, condition_id="0x" + "c" * 64, transaction_hash="0x" + str(ts))


def test_same_second_and_future_information_cannot_enter():
    trigger = trade()
    past = [trade(100), trade(200)]
    expected = score_pretrade(trigger, past, True)
    poison = [trade(trigger["timestamp"], price=.99, size=1e12), trade(trigger["timestamp"] + 1)]
    assert score_pretrade(trigger, past + poison, True) == expected
    changed = trigger | {"price": .99, "size": 1e12, "outcome": "WINNER", "pnl_post": 1000000}
    assert score_pretrade(changed, past, True) == expected
    assert expected["max_input_trade_timestamp"] < trigger["timestamp"]


def test_other_wallets_do_not_enter_score():
    past = [trade(10), trade(100)]
    assert score_pretrade(trade(), past, True) == score_pretrade(trade(), past + [trade(1, wallet="0x" + "b" * 40)], True)


def test_baseline_is_released_negative_age_formula_not_probability():
    history = [trade(1, token="other"), trade(86401)]
    score = score_pretrade(trade(), history, True)
    assert score["baseline_score"] == -1
    assert score["baseline_domain"] == "public_v2_raw_history_reconstruction"
    assert score["gate1_score"] is None
    assert score["gate2b"] is None and score["orca"] is None


def test_truncated_history_abstains_instead_of_assuming_fresh():
    score = score_pretrade(trade(), [trade(999999)], False)
    assert score["baseline_score"] is None
    assert score["gate2a_raw"] is None
    assert score["acdc_longshot_preresolution_raw"] is None
    assert score["abstention_reason"] == "history_page_budget_exhausted"


def test_new_token_abstains_instead_of_using_triggering_buy():
    score = score_pretrade(trade(), [trade(1, token="other")], True)
    assert score["baseline_score"] is None
    assert score["abstention_reason"] == "no_prior_buy_on_token"


def test_acdc_clock_hour_boundary_and_gate2a():
    trigger = trade(7200 + 500)
    old = trade(7199, size=200000)
    current = trade(7201, size=12500)
    score = score_pretrade(trigger, [old, current], True)
    assert score["acdc_longshot_preresolution_raw"] is True
    assert score_pretrade(trigger, [old], True)["acdc_longshot_preresolution_raw"] is False
    assert score_pretrade(trigger, [old, current | {"price": .2999}], True)["gate2a_raw"] is False
    assert score_pretrade(trigger, [old, current | {"price": .3}], True)["gate2a_raw"] is True
    assert score_pretrade(trigger, [old, current | {"price": .3001}], True)["gate2a_raw"] is True
    assert score_pretrade(trigger, [old, current | {"price": .31}], True)["gate2a_raw"] is True
    assert score["acdc_longshot"] is None


def test_v2_pagination_repeats_strict_user_bounds():
    calls = []
    def fetch(url, **params):
        calls.append(params)
        if len(calls) == 1:
            return dict(data=[trade(200), trade(1000000)], pagination=dict(has_more=True, next_cursor="next"))
        return dict(data=[trade(100), trade(200)], pagination=dict(has_more=False))
    rows, complete = history_for(trade(), 2, fetch)
    assert complete and len(rows) == 2
    assert all(p["start"] == 1 and p["end"] == 999999 and p["taker_only"] == "false" for p in calls)
    assert calls[1]["cursor"] == "next"


def test_missing_or_repeated_cursor_is_incomplete():
    def fetch(url, **params):
        return dict(data=[trade(200)], pagination=dict(has_more=True, next_cursor="same"))
    assert history_for(trade(), 5, fetch)[1] is False


def test_dedup_includes_role_wallet_token_size():
    a = trade()
    assert trade_key(a) == trade_key(a | {"name": "NOT AN INPUT"})
    for update in [{"side": "SELL"}, {"proxy_wallet": "other"}, {"size": 200}, {"token_id": "other"}]:
        assert trade_key(a) != trade_key(a | update)


@pytest.mark.parametrize("update", [{"price": float("nan")}, {"size": -1}, {"price": 2}, {"side": "UNKNOWN"}])
def test_invalid_trade_rejected(update):
    with pytest.raises(ValueError):
        clean_trade(trade() | update)


def test_hash_chain_detects_edits_and_truncated_lines(tmp_path):
    path = tmp_path / "scores.jsonl"
    append(path, {"score": 1})
    append(path, {"score": 2})
    assert len(read_log(path)) == 2
    original = path.read_text()
    path.write_text(original.replace('"score":1', '"score":3'))
    with pytest.raises(ValueError):
        read_log(path)
    path.write_text(original[:-3])
    with pytest.raises(ValueError):
        append(path, {"score": 4})
    path.write_text(original[:-1])  # valid JSON but missing the append boundary
    with pytest.raises(ValueError, match="incomplete final"):
        append(path, {"score": 4})


def settled():
    return dict(closed=True, active=False, umaResolutionStatus="resolved", closedTime="2026-12-06T00:00:00Z",
                outcomePrices='["1", "0"]', clobTokenIds='["yes", "no"]')


def test_append_reuses_verified_head_but_rechecks_external_changes(tmp_path, monkeypatch):
    from pmit_app import ledger
    path = tmp_path / "scores.jsonl"
    calls = []
    original = ledger._read_log
    def counted(path):
        calls.append(path)
        return original(path)
    monkeypatch.setattr(ledger, "_read_log", counted)
    for value in range(50):
        append(path, {"score": value})
    assert len(calls) == 1
    assert len(read_log(path)) == 50
    # Another writer causes a full recheck, not blind trust in a cached prefix.
    ledger._HEADS.clear()
    append(path, {"score": 50})
    assert len(read_log(path)) == 51
    path.write_text(path.read_text().replace('"score":0', '"score":9', 1))
    with pytest.raises(ValueError, match="digest mismatch"):
        append(path, {"score": 51})


def test_resolution_requires_final_not_just_closed_or_near_one():
    score = {"recorded_at": "2026-12-05T20:00:00Z", "trigger": trade()}
    assert resolution(settled(), score)["won"] is True
    for update in [{"umaResolutionStatus": "proposed"}, {"outcomePrices": '[".999", ".001"]'},
                   {"closedTime": "2026-12-05T19:00:00Z"}, {"clobTokenIds": '["notyes", "notno"]'}, {"closed": False}]:
        assert resolution(settled() | update, score) is None


def test_gamma_status_guard_never_accepts_expired_or_closed():
    market = dict(active=True, closed=False, endDate="2030-01-01T00:00:00Z")
    assert is_open(market, 1000000)
    assert not is_open(market | {"closed": True}, 1000000)
    assert not is_open(market | {"endDate": "1970-01-01T00:00:00Z"}, 1000000)


def test_unresolved_results_are_null_not_zero(tmp_path):
    result = report(tmp_path)
    assert result["resolved_scores"] == 0
    assert result["screens"]["gate2a_raw"]["market_weighted_hit_rate"] is None
    assert result["independent_case_groups"] is None

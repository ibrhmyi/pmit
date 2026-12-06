"""Risk-path tests: real ledger boundaries, delayed joins and private evidence."""
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import pytest

from pmit_app import audit_site, forward
from pmit_app.build import DISCLAIMER
from pmit_app.evidence import export
from pmit_app.ledger import append, read_log
from pmit_app.placebo import estimate
from pmit_app.resolve import join, report
from test_forward import settled, trade


def score(path, *, wallet="a", token="yes", market="market-1", won=True,
          baseline=0., price=.2, flagged=True, at="2026-12-05T20:00:00.123456Z"):
    trigger = trade(wallet="0x" + wallet * 40, token=token, price=price) | {"condition_id": market}
    row = append(path / "scores.jsonl", dict(kind="score", recorded_at=at, trigger=trigger,
        trade_id=str(len(read_log(path / "scores.jsonl"))), features_cutoff_timestamp=trigger["timestamp"],
        eligibility_checked_at=at, baseline_score=baseline, baseline_name="account_age_heuristic",
        baseline_domain="public_v2_raw_history_reconstruction", gate1=None, gate1_score=None,
        gate2a_raw=flagged, acdc_longshot_preresolution_raw=False, history_complete=True,
        history_rows=1, max_input_trade_timestamp=999999, abstention_reason=None))
    if won is not None:
        append(path / "resolutions.jsonl", dict(score_sha256=row["sha256"], won=won))
    return row


def test_real_gamma_postgres_timestamp_supported_and_timezone_required():
    assert forward.epoch("2026-12-05 20:11:08.857053+00") == forward.epoch("2026-12-05T20:11:08.857053Z")
    with pytest.raises(ValueError, match="timezone"):
        forward.epoch("2026-12-05T20:11:08")


@pytest.mark.parametrize("fraction", ["6", "63", "634", "6346", "63468", "634680"])
def test_gamma_trimmed_fractions_match_microseconds(fraction):
    assert forward.epoch(f"2026-12-05 20:11:17.{fraction}+00") == forward.epoch(
        f"2026-12-05T20:11:17.{fraction.ljust(6, '0')}Z")


def test_poll_skips_stale_closed_and_errors_but_logs_fresh_pretrade(monkeypatch, tmp_path):
    monkeypatch.setattr(forward.time, "time", lambda: 1000000)
    candidates = [trade(1000000 - n, wallet="0x" + ch * 40) for n, ch in [(0,"a"),(1,"b"),(2,"c"),(601,"d")]]
    calls = []
    def fetch(url, **params):
        calls.append((url, params))
        if url == forward.DATA and "user" not in params:
            return dict(data=candidates, pagination=dict(has_more=False))
        if url == forward.DATA:
            if params["user"] == "0x" + "c" * 40:
                raise TimeoutError("test timeout")
            return dict(data=[trade(1, wallet=params["user"])], pagination=dict(has_more=False))
        # Treat resolution fields as poison; nothing from them may enter scores.
        return [dict(conditionId=candidates[0]["condition_id"], active=True,
                     closed=len([x for x in calls if x[0] == forward.GAMMA]) == 2,
                     endDate="2030-01-01T00:00:00Z", outcomePrices="POISON", winner="POISON")]
    result = forward.poll_once(tmp_path, batch=4, fetch=fetch)
    assert result["counts"] == dict(logged=1, baseline_scored=1, not_open_before_log=1, errors=1, stale_or_future=1)
    rows = read_log(tmp_path / "scores.jsonl")
    assert len(rows) == 1 and rows[0]["max_input_trade_timestamp"] < rows[0]["features_cutoff_timestamp"]
    assert "winner" not in rows[0] and "outcomePrices" not in rows[0]
    # Repeat feed cannot append the same score twice.
    forward.poll_once(tmp_path, batch=1, fetch=fetch)
    assert len([s for s in read_log(tmp_path / "scores.jsonl") if s["trade_id"] == rows[0]["trade_id"]]) == 1


def test_join_is_delayed_idempotent_and_never_rewrites_scores(tmp_path):
    score(tmp_path, market=trade()["condition_id"], won=None)
    original = (tmp_path / "scores.jsonl").read_bytes()
    market = settled() | {"conditionId": trade()["condition_id"]}
    def fetch(url, **params):
        assert params["closed"] == "true"  # Gamma otherwise hides settled rows
        return [market]
    assert join(tmp_path, fetch)["new_resolutions"] == 1
    assert join(tmp_path, lambda *a, **kw: [market])["new_resolutions"] == 0
    assert (tmp_path / "scores.jsonl").read_bytes() == original
    assert len(read_log(tmp_path / "resolutions.jsonl")) == 1


def test_feed_repeats_within_batch_cannot_append_duplicate_scores(monkeypatch, tmp_path):
    monkeypatch.setattr(forward.time, "time", lambda: 1000000)
    def fetch(url, **params):
        if url == forward.DATA:
            rows = [trade(1)] if "user" in params else [trade(), trade()]
            return dict(data=rows, pagination=dict(has_more=False))
        return [dict(conditionId=trade()["condition_id"], active=True, closed=False,
                     endDate="2030-01-01T00:00:00Z")]
    poll = forward.poll_once(tmp_path, batch=8, fetch=fetch)
    assert poll["duplicate_feed_rows"] == 1
    assert poll["counts"]["logged"] == 1
    forward.poll_once(tmp_path, batch=8, fetch=fetch)
    assert len(read_log(tmp_path / "scores.jsonl")) == 1


def test_legacy_duplicate_scores_keep_first_snapshot_without_rewriting_ledger(tmp_path):
    first = score(tmp_path, market=trade()["condition_id"], won=None)
    append(tmp_path / "scores.jsonl", {k: v for k, v in first.items() if k not in ["sha256", "previous_sha256"]} |
           {"recorded_at": "2026-12-05T22:01:00Z", "baseline_score": -123})
    original = (tmp_path / "scores.jsonl").read_bytes()
    market = settled() | {"conditionId": trade()["condition_id"]}
    assert join(tmp_path, lambda *a, **kw: [market])["new_resolutions"] == 1
    result = report(tmp_path)
    assert result["total_scores"] == 1 and result["ledger_score_rows"] == 2
    assert result["duplicate_score_rows_ignored"] == 1
    assert result["baseline"]["resolved_scores"] == 1
    public = tmp_path / "public"
    summary = export(tmp_path, public)
    assert summary["distinct_trade_scores"] == 1 and summary["duplicate_score_rows"] == 1
    assert summary["live_score_span_seconds_lower_bound"] == 0
    assert summary["meets_two_hour_requirement"] is False  # repeat cannot extend the span
    hours = json.loads((public / "live-hourly-counts.json").read_text())
    assert sum(h.get("score_rows", 0) for h in hours.values()) == summary["score_rows"]
    assert sum(h.get("distinct_trade_scores", 0) for h in hours.values()) == summary["distinct_trade_scores"]
    assert (tmp_path / "scores.jsonl").read_bytes() == original


def test_closed_market_lookup_leaves_open_or_unavailable_scores_unknown(tmp_path):
    score(tmp_path, won=None)
    counts = join(tmp_path, lambda *a, **kw: [])
    assert counts == dict(new_resolutions=0, unresolved_or_ineligible=1, errors=0)
    assert report(tmp_path)["resolved_scores"] == 0


def test_report_weights_wallet_tokens_then_markets_and_includes_base_rates(tmp_path):
    score(tmp_path, price=.2, baseline=0)
    score(tmp_path, price=.4, baseline=0)  # repeated wallet-token, not another unit
    score(tmp_path, wallet="b", won=False, baseline=-2, price=.8)
    score(tmp_path, wallet="c", market="market-2", baseline=-1, price=.5)
    score(tmp_path, wallet="d", market="market-3", baseline=None, flagged=False, price=.9)
    result = report(tmp_path)
    flagged = result["screens"]["gate2a_raw"]
    assert flagged["resolved_flagged_scores"] == 4 and flagged["wallet_token_units"] == 3
    assert flagged["market_weighted_hit_rate"] == .75
    assert flagged["market_weighted_trigger_price"] == pytest.approx(.525)
    assert flagged["observed_minus_price"] == pytest.approx(.225)
    assert flagged["unflagged_comparator"]["market_weighted_hit_rate"] == 1
    assert result["baseline"]["market_weighted_auc"] == 1


def test_auc_ties_and_single_class_are_not_invented(tmp_path):
    score(tmp_path, baseline=0, won=True)
    assert report(tmp_path)["baseline"]["market_weighted_auc"] is None
    score(tmp_path, wallet="b", baseline=0, won=False)
    assert report(tmp_path)["baseline"]["market_weighted_auc"] == .5


def test_public_evidence_is_aggregate_not_linkable_rows(tmp_path):
    private, output = tmp_path / "private", tmp_path / "public"
    private.mkdir()
    first = score(private, won=None)
    last = score(private, won=None, at="2026-12-05T22:00:01.123456Z")
    append(private / "events.jsonl", dict(kind="start", at="2026-12-05T20:00:00Z",
           version="synthetic", configuration={}, source_sha256="synthetic"))
    for minute in range(0, 121, 2):
        at = datetime(2026, 12, 5, 20, tzinfo=timezone.utc) + timedelta(minutes=minute)
        append(private / "events.jsonl", dict(kind="poll", started_at=at.isoformat(),
               ended_at=(at + timedelta(seconds=2)).isoformat(), counts={"logged": 0}))
    append(private / "events.jsonl", dict(kind="stop", at="2026-12-05T22:00:03Z"))
    output.mkdir()
    (output / "placebo-rates.json").write_text(json.dumps({"source": "synthetic historical fixture"}))
    result = export(private, output)
    assert result["meets_two_hour_requirement"] is True
    assert result["live_score_span_seconds_lower_bound"] == 7200
    assert not list(output.glob("*.jsonl"))
    published = "".join(p.read_text() for p in output.iterdir())
    for secret in [first["recorded_at"], last["recorded_at"], first["trigger"]["proxy_wallet"],
                   first["trigger"]["transaction_hash"], "private_row_sha256", "features_cutoff_timestamp"]:
        assert secret not in published
    assert "market-1" not in published
    assert json.loads((output / "forward-report.json").read_text())["historical_placebo"]["source"] == "synthetic historical fixture"


def test_suspension_gap_cannot_satisfy_two_hour_capture(tmp_path):
    score(tmp_path, won=None)
    score(tmp_path, won=None, at="2026-12-06T20:00:01Z")
    for at in ["2026-12-05T20:00:00Z", "2026-12-05T20:01:00Z", "2026-12-06T20:00:00Z"]:
        append(tmp_path / "events.jsonl", dict(kind="poll", started_at=at, counts={}))
    append(tmp_path / "events.jsonl", dict(kind="stop"))
    result = export(tmp_path, tmp_path / "public")
    assert result["meets_two_hour_requirement"] is False
    assert result["observed_poll_seconds_excluding_gaps"] == 60
    assert result["longest_contiguous_poll_span_seconds"] == 60
    assert result["gaps_over_five_minutes"] == 1


def test_ineligible_feed_rotates_without_fetching_history(monkeypatch, tmp_path):
    monkeypatch.setattr(forward.time, "time", lambda: 1000000)
    monkeypatch.setattr(forward, "utc", lambda: datetime.fromtimestamp(1000000, timezone.utc).isoformat())
    candidates = [trade() | {"condition_id": "m1"}, trade() | {"condition_id": "m2"}]
    checked = []
    def fetch(url, **params):
        if url == forward.DATA:
            assert "user" not in params, "closed markets must not consume history budget"
            return dict(data=candidates, pagination=dict(has_more=False))
        checked.append(params["condition_ids"])
        return [dict(conditionId=params["condition_ids"], closed=True)]
    forward.poll_once(tmp_path, batch=1, fetch=fetch)
    forward.poll_once(tmp_path, batch=1, fetch=fetch)
    assert checked == ["m1", "m2"]


def test_scores_must_span_the_same_continuous_polling_segment(tmp_path):
    score(tmp_path, won=None)
    score(tmp_path, won=None, at="2026-12-06T20:00:01Z")
    for minute in range(0, 121, 2):
        at = datetime(2026, 12, 5, 21, tzinfo=timezone.utc) + timedelta(minutes=minute)
        append(tmp_path / "events.jsonl", dict(kind="poll", started_at=at.isoformat(), counts={}))
    append(tmp_path / "events.jsonl", dict(kind="stop", at="2026-12-06T20:00:02Z"))
    result = export(tmp_path, tmp_path / "public")
    assert result["longest_contiguous_poll_span_seconds"] == 7200
    assert result["longest_contiguous_scored_span_seconds_lower_bound"] == 0
    assert result["meets_two_hour_requirement"] is False


def test_restarted_collection_does_not_inherit_an_old_stop(tmp_path):
    score(tmp_path, won=None)
    score(tmp_path, won=None, at="2026-12-05T22:00:00Z")
    for minute in range(0, 121, 2):
        at = datetime(2026, 12, 5, 20, tzinfo=timezone.utc) + timedelta(minutes=minute)
        append(tmp_path / "events.jsonl", dict(kind="poll", started_at=at.isoformat(), counts={}))
    append(tmp_path / "events.jsonl", dict(kind="stop", at="2026-12-05T22:00:01Z"))
    append(tmp_path / "events.jsonl", dict(kind="start", at="2026-12-05T22:01:00Z",
           version="synthetic", configuration={}, source_sha256="synthetic"))
    result = export(tmp_path, tmp_path / "public")
    assert result["collection_stopped"] is False
    assert result["meets_two_hour_requirement"] is False


def test_later_stop_cannot_certify_interrupted_run(tmp_path):
    score(tmp_path, won=None)
    score(tmp_path, won=None, at="2026-12-05T22:00:01Z")
    for hour, minutes in [(20, range(0, 121, 2)), (23, range(0, 6))]:
        append(tmp_path / "events.jsonl", dict(kind="start", at=f"2026-12-05T{hour}:00:00Z",
               version="synthetic", configuration={}, source_sha256="synthetic"))
        for minute in minutes:
            at = datetime(2026, 12, 5, hour, tzinfo=timezone.utc) + timedelta(minutes=minute)
            append(tmp_path / "events.jsonl", dict(kind="poll", started_at=at.isoformat(),
                   ended_at=(at + timedelta(seconds=2)).isoformat(), counts={}))
    append(tmp_path / "events.jsonl", dict(kind="stop", at="2026-12-05T23:05:03Z"))
    assert export(tmp_path, tmp_path / "public")["meets_two_hour_requirement"] is False


def test_mid_poll_suspension_does_not_bridge_start_to_start_gap():
    from pmit_app.evidence import poll_segments
    polls = [dict(started_at="2026-12-05T20:50:00Z", ended_at="2026-12-05T20:59:00Z"),
             dict(started_at="2026-12-05T21:00:00Z", ended_at="2026-12-05T21:00:02Z")]
    assert len(poll_segments(polls)) == 2


def test_export_refuses_same_second_or_future_features(tmp_path):
    private = tmp_path / "private"
    private.mkdir()
    row = score(private, won=None)
    # A correctly chained row can still violate the prospective contract.
    append(private / "scores.jsonl", {k: v for k, v in row.items() if k not in ["sha256", "previous_sha256"]} |
           {"trade_id": "different", "max_input_trade_timestamp": row["features_cutoff_timestamp"]})
    with pytest.raises(ValueError, match="timestamp invariant"):
        export(private, tmp_path / "public")


def test_rejected_legacy_export_leaves_previous_artifacts_unchanged(tmp_path):
    public = tmp_path / "public"
    public.mkdir()
    for name in ["live-summary.json", "live-hourly-counts.json", "forward-report.json", "live-polls.jsonl"]:
        (public / name).write_text("previous output\n")
    before = {p.name: p.read_bytes() for p in public.iterdir()}
    with pytest.raises(ValueError, match="unsafe legacy"):
        export(tmp_path / "private", public)
    assert {p.name: p.read_bytes() for p in public.iterdir()} == before


def test_historical_placebo_fixture_uses_case_groups_and_exclusion(tmp_path):
    positions = tmp_path / "positions.parquet"
    pd.DataFrame([dict(case_id=case, condition_id=market, asset_id="yes", wallet=wallet,
                      gate1=flag, gate2a=flag, market_set="placebo", t_news_version="precise", t_news_reliable=True)
        for case, market, wallet, flag in [("arbitrum-airdrop-2023","m1","a",True),
            ("arbitrum-airdrop-2023","m1","b",False), ("arbitrum-airdrop-2023","m2","c",True),
            ("bubblemaps-military-cluster","m3","d",False)]]).to_parquet(positions)
    result = estimate(positions, tmp_path / "rates.json")["variants"]
    assert result["all_groups"]["screens"]["gate1"]["group_weighted_placebo_false_positive_rate"] == .375
    assert result["without_two_groups"]["screens"]["gate1"]["group_weighted_placebo_false_positive_rate"] == .75


@pytest.mark.parametrize("poison,match", [("wallet", "wallet without"), ("name", "withheld-name"),
                                         ("link", "broken/escaping"), ("private", "private forward")])
def test_audit_rejects_privacy_and_link_regressions(tmp_path, monkeypatch, poison, match):
    # Synthetic withheld name, never an actual alleged actor's identity.
    repo = tmp_path / "repo"
    (repo / "dataset/tests").mkdir(parents=True)
    (repo / "dataset/tests/name_hashes.txt").write_text(hashlib.sha256(b"synthetic withheld").hexdigest())
    monkeypatch.setattr(audit_site, "REPO", repo)
    public = tmp_path / "release"
    public.mkdir()
    (public / "claims.csv").write_text("claim_id,url\n")
    (public / "claim_wallet_links.csv").write_text("case_id,wallet,claim_id,link_type\n")
    output = tmp_path / "site"
    output.mkdir()
    extra = {"wallet": "0x" + "a" * 40, "name": "synthetic withheld", "link": '<a href="../outside">bad</a>', "private": ""}[poison]
    (output / "index.html").write_text(f"<p>{DISCLAIMER}</p><p>{extra}</p>")
    if poison == "private":
        (output / ".private").mkdir()
    with pytest.raises(ValueError, match=match):
        audit_site.audit(output, public)

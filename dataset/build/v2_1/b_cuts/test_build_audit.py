import json

import pytest

from build_audit import HERE, audit, evaluate, load_a71_updates, main, read_csv, utc
from round2 import compare_counts, snowflake_time


def test_later_report_does_not_confirm_by_rounding():
    row = {"case_id": "ballon-dor-2026", "condition_id": "c",
           "question": "Will someone win the Ballon d'Or?",
           "t_news_market_utc": "2026-10-26T22:00:00Z"}
    study = {"id": "U001", "precision": "hour", "note": "later report"}
    result = evaluate(row, study, utc("2026-10-26T22:00:00Z"), utc("2026-10-26T22:13:00Z"))
    assert result["status"] == "later"
    assert result["reason_code"] == "later_than_cut"
    assert not result["cut_utc"]


def test_reproduce_audit(tmp_path, monkeypatch):
    monkeypatch.setattr("sys.argv", ["build_audit.py", "--output-dir", str(tmp_path)])
    main()
    for path in tmp_path.glob("*.csv"):
        assert path.read_bytes() == (HERE / path.name).read_bytes()

    decisions = read_csv(tmp_path / "cut_decisions.csv")
    nulls = read_csv(tmp_path / "no_cut_reasons.csv")

    def key(row):
        return row["case_id"], row["condition_id"]

    assert len(decisions) == len({key(r) for r in decisions}) == 356
    assert {key(r) for r in decisions} == {key(r) for r in read_csv(HERE / "scope.csv")}
    assert {key(r): r["reason_code"] for r in nulls} == {
        key(r): r["reason_code"] for r in decisions if r["status"] == "unreliable"
    }
    assert all(bool(r["cut_utc"]) == (r["status"] == "verified") for r in decisions)
    winners = [r for r in decisions if r["verification_id"] == "U001"]
    assert len(winners) == 89
    assert all(r["status"] == "verified" and not r["reason_code"]
               and r["cut_utc"] == "2026-10-26T22:47:00Z"
               and r["cut_precision"] == "minute"
               and not r["a71_verification_id"] for r in winners)
    assert {r["a71_verification_id"] for r in decisions if r["a71_verification_id"]} == {
        "W016", "W080",
    }


def test_round2_counts(tmp_path):
    output = tmp_path / "round2_counts.csv"
    compare_counts(output)
    assert output.read_bytes() == (HERE / output.name).read_bytes()


def test_snowflake_time():
    assert snowflake_time(2114852397130596538) == "2026-10-26T22:51:18.190+00:00"


@pytest.mark.parametrize(("column", "value"), [
    ("t_news_verification_id", "W999"),
    ("t_news_market_utc", "2025-12-19T13:01:00Z"),
    ("t_news_market_method", "market_deadline"),
])
def test_a71_record_must_match(column, value):
    updates = load_a71_updates(None)
    draftkings = next(r for r in updates if r["t_news_verification_id"] == "W016")
    draftkings[column] = value
    inputs = json.loads((HERE / "audit_inputs.json").read_text())
    with pytest.raises(ValueError, match="A71 mismatch.*W016"):
        audit(read_csv(HERE / "scope.csv"), inputs, updates)

from build_audit import HERE, evaluate, main, read_csv, utc


def test_later_report_does_not_confirm_by_rounding():
    row = {"case_id": "ballon-dor-2026", "condition_id": "c",
           "question": "Will someone win the Ballon d'Or?",
           "t_news_market_utc": "2026-10-26T22:00:00Z"}
    study = {"id": "U001", "precision": "hour", "note": "later report"}
    result = evaluate(row, study, utc("2026-10-26T22:00:00Z"), utc("2026-10-26T22:13:00Z"))
    assert result["status"] == "later"
    assert result["reason_code"] == "no_public_time"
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
        key(r): r["reason_code"] for r in decisions if r["status"] != "verified"
    }
    assert all(bool(r["cut_utc"]) == (r["status"] == "verified") for r in decisions)

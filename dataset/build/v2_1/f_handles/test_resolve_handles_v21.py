import csv
import json
from pathlib import Path

import pytest

import resolve_handles_v21 as a76


HANDLE = "ExampleHandle"
ADDRESS = "0x" + "a1" * 20
OTHER = "0x" + "b2" * 20
CASE = {"case_id": "case", "event_date": "2026-01-03", "family": "informed_trading", "is_positive": "true"}
MARKETS = {"target": {"case_id": "case", "condition_id": "target", "created_utc": "2026-01-02T12:00:00Z"}}
CLAIMS = [{"case_id": "case", "claim_id": "CL1", "subject": f"account {HANDLE}",
           "subject_type": "handle", "stance": "alleges"}]
POSITIONS = [{"case_id": "case", "claim_id": "CL1", "condition_id": "target", "side": "Yes"}]
QUEUE = {"handle": HANDLE, "case_id": "case", "source_url": "https://example.org/claim",
         "resolved_address": "", "resolved_via": "", "status": "failed_no_exact_match", "notes": OTHER}
PROFILE = {"name": HANDLE, "proxyWallet": ADDRESS}
START = a76.utc_timestamp(MARKETS["target"]["created_utc"])
END = a76.utc_timestamp("2026-01-04T00:00:00Z")


def fill(condition_id="target", side="BUY", outcome="Yes", ts=START):
    return dict(type="TRADE", condition_id=condition_id, side=side, outcome=outcome, timestamp=ts)


def page(fills, cursor=None):
    return {"data": fills, "pagination": {"has_more": cursor is not None, "next_cursor": cursor}}


class Client:
    def __init__(self, profiles, activity=()):
        self.profiles = profiles
        self.activity = iter(activity)
        self.calls = []

    def __call__(self, endpoint, params):
        self.calls.append((endpoint, params))
        response = self.profiles if endpoint == a76.GAMMA else next(self.activity)
        if isinstance(response, Exception):
            raise response
        return response if isinstance(response, dict) else {"profiles": response}


def check(client, markets=MARKETS, claims=CLAIMS, positions=POSITIONS, existing=(), case=CASE):
    return a76.check_handle(QUEUE, "group", case, markets, claims, positions, existing, client, "now")


@pytest.mark.parametrize(("profiles", "decision"), [
    ([], "no_name_match"),
    ([{"name": "DifferentHandle", "pseudonym": HANDLE, "proxyWallet": ADDRESS}], "no_name_match"),
    ([PROFILE, {"name": HANDLE, "proxyWallet": OTHER}], "ambiguous_name"),
    ([PROFILE, {"name": HANDLE.lower(), "proxyWallet": OTHER}], "ambiguous_name"),
    ([{"name": HANDLE.lower(), "proxyWallet": ADDRESS}, {"name": HANDLE.upper(), "proxyWallet": OTHER}],
     "ambiguous_name"),
    ([PROFILE] + [{"name": "Unrelated"}] * (a76.PROFILE_LIMIT - 1), "incomplete_search"),
    ([{"name": HANDLE, "proxyWallet": "invalid"}], "invalid_proxy_wallet"),
    ({"profiles": "invalid"}, "search_unavailable"),
    (a76.EvidenceError("http_429"), "search_unavailable"),
])
def test_search_rejections_make_one_name_query(profiles, decision):
    client = Client(profiles)
    row = check(client)
    assert row["decision"] == decision
    assert row["resolved_address"] == row["already_in_wallets"] == ""
    assert ADDRESS not in str(row) and OTHER not in str(row)
    assert client.calls == [(a76.GAMMA, {"q": HANDLE, "search_profiles": "true", "limit_per_type": 50})]


@pytest.mark.parametrize(("overrides", "decision"), [
    ({"markets": {}}, "no_case_markets"),
    ({"positions": []}, "no_claimed_market_side"),
    ({"claims": [dict(CLAIMS[0], stance="context")]}, "no_claimed_market_side"),
    ({"claims": [dict(CLAIMS[0], subject=HANDLE + "Suffix")]}, "no_claimed_market_side"),
    ({"case": dict(CASE, event_date="2026-01")}, "invalid_evidence_window"),
    ({"markets": {"target": dict(MARKETS["target"], created_utc="2026-01-04T00:00:00Z")}},
     "invalid_evidence_window"),
])
def test_missing_evidence_never_queries_activity(overrides, decision):
    client = Client([PROFILE])
    row = check(client, **overrides)
    assert row["decision"] == decision
    assert row["resolved_address"] == ""
    assert len(client.calls) == 1


@pytest.mark.parametrize(("pages", "decision", "counts", "note"), [
    ([page([{"type": "REDEEM"}])], "no_fills", (0, 0, 0), ""),
    ([page([fill(condition_id="other")])], "no_case_fills", (1, 0, 0), ""),
    ([page([fill(side="SELL"), fill(outcome="No"), fill(ts=START - 1), fill(ts=END)])],
     "no_confirming_buy", (4, 4, 0), ""),
    ([a76.EvidenceError(ADDRESS)], "fills_unavailable", ("", "", ""), "client_error"),
    ([RuntimeError(ADDRESS)], "fills_unavailable", ("", "", ""), "client_error"),
    ([{"data": []}], "fills_unavailable", ("", "", ""), "invalid_activity_pagination"),
    ([page([], "repeat"), page([], "repeat")], "fills_unavailable", ("", "", ""), "invalid_activity_cursor"),
    ([page([fill()], "next"), a76.EvidenceError("http_502")], "fills_unavailable", ("", "", ""), "http_502"),
])
def test_fill_rejections_never_expose_address(pages, decision, counts, note):
    row = check(Client([PROFILE], pages))
    assert row["decision"] == decision and row["notes"] == note
    assert tuple(row[k] for k in ("fills_found", "case_fills_found", "confirming_buys")) == counts
    assert row["resolved_address"] == row["already_in_wallets"] == ""
    assert ADDRESS not in str(row)


@pytest.mark.parametrize(("name", "tier", "existing", "decision"), [
    (HANDLE, "exact", {(ADDRESS, "other_case")}, "resolved_new"),
    (HANDLE.lower(), "case_insensitive", {(ADDRESS, "case")}, "resolved_existing"),
])
def test_accepts_boundary_buys_and_distinguishes_duplicate_wallet(name, tier, existing, decision):
    client = Client([dict(PROFILE, name=name, pseudonym="unrelated")], [
        page([fill(ts=START)], "second"), page([fill(ts=END - 1), fill(ts=END)]),
    ])
    row = check(client, existing=existing)
    assert row["decision"] == decision
    assert row["resolved_address"] == ADDRESS and row["match_tier"] == tier
    assert row["already_in_wallets"] == ("true" if decision == "resolved_existing" else "false")
    assert row["confirming_buys"] == 2
    assert client.calls[1:] == [
        (a76.ACTIVITY, {"user": ADDRESS, "limit": 500, "start": 1}),
        (a76.ACTIVITY, {"user": ADDRESS, "limit": 500, "start": 1, "cursor": "second"}),
    ]


def test_timestamp_event_bound_includes_equal_in_offset_timezone():
    row = check(Client([PROFILE], [page([fill(ts=START), fill(ts=START + 1)])]),
                case=dict(CASE, event_date="2026-01-02T13:00:00+01:00"))
    assert row["decision"] == "resolved_new"
    assert row["confirming_buys"] == 1


@pytest.fixture
def dataset(tmp_path):
    source, release = tmp_path / "data", tmp_path / "release" / "data"
    source.mkdir()
    release.mkdir(parents=True)
    for filename, rows in (
        (source / "handles_to_resolve.csv", [QUEUE, dict(QUEUE, handle="Skip", status="resolved_legacy")]),
        (source / "cases.csv", [CASE]), (source / "markets.csv", list(MARKETS.values())),
        (source / "claims.csv", CLAIMS), (release / "claim_positions.csv", POSITIONS),
        (release / "cases.csv", [{"case_id": "case", "benchmark_group_id": min(a76.EXCLUDED)}]),
    ):
        a76.write_csv(filename, rows[0].keys(), rows)
    wallet_fields = ("wallet", "case_id", "handle", "role", "label_tier", "trade_confirmed",
                     "polarity", "label_family", "source", "source_url", "verification", "label_strict")
    return tmp_path, release / "wallets.csv", wallet_fields


def records(path: Path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


@pytest.mark.parametrize(("already", "trade"), [(False, True), (True, True), (False, False)])
def test_output_files_privacy_duplicates_and_group_counts(dataset, already, trade):
    root, wallets, fields = dataset
    a76.write_csv(wallets, fields, [{"wallet": ADDRESS, "case_id": "case"}] if already else [])
    client = Client([PROFILE], [page([fill()] if trade else [])])
    out = root / "out"
    out.mkdir()
    assert a76.run(root, out, client, dry_run=True) == {"eligible_rows": 1}
    assert not client.calls and not list(out.iterdir())
    summary = a76.run(root, out, client)
    checks = records(out / "handle_checks_v21.csv")
    new = records(out / "resolved_wallets_v21.csv")
    updates = records(out / "queue_updates_v21.csv")
    assert len(checks) == 1 and len(new) == int(trade and not already) and len(updates) == int(trade)
    assert summary["all"]["retried"] == {"rows": 1, "independent_groups": 1}
    assert summary["excluding_groups"]["retried"] == {"rows": 0, "independent_groups": 0}
    assert json.loads((out / "summary_v21.json").read_text()) == summary
    assert all(OTHER not in p.read_text() for p in out.iterdir())
    if trade:
        assert updates[0]["resolved_address"] == ADDRESS
        if not already:
            assert new[0]["wallet"] == ADDRESS
            assert new[0]["source"] == "A76 handle match" and new[0]["trade_confirmed"] == "true"
            assert not new[0]["label_strict"]
    else:
        assert all(ADDRESS not in p.read_text() for p in out.iterdir())

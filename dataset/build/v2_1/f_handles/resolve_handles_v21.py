"""Retry the PMIT A76 queue once and write address-minimized evidence."""

import argparse
import csv
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
DATASET = HERE.parents[2]
GAMMA = "https://gamma-api.polymarket.com/public-search"
ACTIVITY = "https://data-api.polymarket.com/v2/activity"
PROFILE_LIMIT = 50
ACTIVITY_LIMIT = 500
ACTIVITY_PAGES = 200
WALLET = re.compile(r"0x[0-9a-f]{40}")
EXCLUDED = {"bubblemaps-military-cluster", "zachxbt-axiom-2026-02"}
CHECK_FIELDS = (
    "handle", "case_id", "benchmark_group_id", "prior_status", "query",
    "candidate_count", "match_tier", "fills_found", "case_fills_found",
    "confirming_buys", "decision", "resolved_address", "already_in_wallets",
    "checked_utc", "notes",
)


class EvidenceError(Exception):
    pass


def http_json(endpoint, params):
    req = Request(f"{endpoint}?{urlencode(params)}", headers={"User-Agent": "curl/8.5.0"})
    try:
        with urlopen(req, timeout=45) as response:
            return json.load(response)
    except HTTPError as exc:
        raise EvidenceError(f"http_{exc.code}") from None
    except (URLError, OSError):
        raise EvidenceError("connection_error") from None
    except (ValueError, UnicodeError):
        raise EvidenceError("invalid_json") from None


def request_evidence(client, endpoint, params):
    try:
        return client(endpoint, params)
    except EvidenceError:
        raise
    except Exception:
        raise EvidenceError("client_error") from None


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        return reader.fieldnames, list(reader)


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def utc_timestamp(value):
    if not isinstance(value, str):
        raise ValueError("missing timestamp")
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("missing timezone")
    return parsed.timestamp()


def event_bound(value):
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        next_day = date.fromisoformat(value) + timedelta(days=1)
        return datetime.combine(next_day, datetime.min.time(), timezone.utc).timestamp(), False
    return utc_timestamp(value), True


def evidence_windows(handle, case, markets, claims, positions):
    if not markets:
        return {}, "no_case_markets"
    token = re.compile(r"(?<![\w.-])" + re.escape(handle) + r"(?![\w.-])", re.IGNORECASE)
    ids = {
        c["claim_id"] for c in claims
        if c["stance"] in {"alleges", "confirms"}
        and c["subject_type"] not in {"aggregate", "market"} and token.search(c["subject"])
    }
    sides = {
        (p["condition_id"].lower(), p["side"].casefold()) for p in positions
        if p["claim_id"] in ids and p["condition_id"].lower() in markets and p["side"]
    }
    if not sides:
        return {}, "no_claimed_market_side"
    windows = {}
    try:
        end, inclusive = event_bound(case["event_date"])
    except (ValueError, OverflowError):
        return {}, "invalid_evidence_window"
    for cid, side in sides:
        try:
            start = utc_timestamp(markets[cid]["created_utc"])
        except (ValueError, OverflowError):
            continue
        if start < end or inclusive and start == end:
            windows[cid, side] = (start, end, inclusive)
    return windows, "" if windows else "invalid_evidence_window"


def candidate_profiles(payload, handle):
    if not isinstance(payload, dict):
        raise EvidenceError("invalid_search_response")
    profiles = payload.get("profiles")
    if profiles is None:
        return [], False
    if not isinstance(profiles, list) or any(
        not isinstance(p, dict) or not isinstance(p.get("name"), (str, type(None)))
        for p in profiles
    ):
        raise EvidenceError("invalid_search_response")
    matches = [p for p in profiles if (p.get("name") or "").casefold() == handle.casefold()]
    return matches, len(profiles) >= PROFILE_LIMIT


def activity(client, address):
    params = {"user": address, "limit": ACTIVITY_LIMIT, "start": 1}
    seen = set()
    for _ in range(ACTIVITY_PAGES):
        payload = request_evidence(client, ACTIVITY, params.copy())
        if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
            raise EvidenceError("invalid_activity_response")
        for fill in payload["data"]:
            if not isinstance(fill, dict) or not isinstance(fill.get("type"), str):
                raise EvidenceError("invalid_activity_row")
            if fill["type"] == "TRADE":
                yield fill
        pagination = payload.get("pagination")
        if not isinstance(pagination, dict) or not isinstance(pagination.get("has_more"), bool):
            raise EvidenceError("invalid_activity_pagination")
        if not pagination["has_more"]:
            return
        cursor = pagination.get("next_cursor")
        if not isinstance(cursor, str) or not cursor or cursor in seen:
            raise EvidenceError("invalid_activity_cursor")
        seen.add(cursor)
        params["cursor"] = cursor
    raise EvidenceError("activity_page_limit")


def count_fills(client, address, markets, windows):
    total = in_case = confirming = 0
    for fill in activity(client, address):
        cid, side, outcome, ts = (fill.get(k) for k in ("condition_id", "side", "outcome", "timestamp"))
        if not isinstance(cid, str):
            raise EvidenceError("invalid_trade_market")
        total += 1
        cid = cid.lower()
        if cid not in markets:
            continue
        in_case += 1
        if side not in {"BUY", "SELL"} or not isinstance(outcome, str) or type(ts) not in {int, float}:
            raise EvidenceError("invalid_case_trade")
        window = windows.get((cid, outcome.casefold()))
        if side == "BUY" and window:
            start, end, inclusive = window
            confirming += start <= ts and (ts < end or inclusive and ts == end)
    return total, in_case, confirming


def check_handle(row, group, case, markets, claims, positions, existing, client, checked_utc):
    handle, case_id = row["handle"], row["case_id"]
    params = {"q": handle, "search_profiles": "true", "limit_per_type": PROFILE_LIMIT}
    check = dict.fromkeys(CHECK_FIELDS, "")
    check.update(
        handle=handle, case_id=case_id, benchmark_group_id=group, prior_status=row["status"],
        query=f"{GAMMA}?{urlencode(params)}", checked_utc=checked_utc,
    )
    try:
        matches, saturated = candidate_profiles(request_evidence(client, GAMMA, params), handle)
    except EvidenceError as exc:
        return dict(check, decision="search_unavailable", notes=safe_error(exc))
    check["candidate_count"] = len(matches)
    if len(matches) > 1:
        return dict(check, decision="ambiguous_name")
    if saturated:
        return dict(check, decision="incomplete_search")
    if not matches:
        return dict(check, decision="no_name_match")
    profile = matches[0]
    check["match_tier"] = "exact" if profile["name"] == handle else "case_insensitive"
    address = profile.get("proxyWallet")
    if not isinstance(address, str) or not WALLET.fullmatch(address.lower()):
        return dict(check, decision="invalid_proxy_wallet")
    address = address.lower()
    windows, problem = evidence_windows(handle, case, markets, claims, positions)
    if problem:
        return dict(check, decision=problem)
    try:
        total, in_case, confirming = count_fills(client, address, markets, windows)
    except EvidenceError as exc:
        return dict(check, decision="fills_unavailable", notes=safe_error(exc))
    check.update(fills_found=total, case_fills_found=in_case, confirming_buys=confirming)
    if not total:
        return dict(check, decision="no_fills")
    if not in_case:
        return dict(check, decision="no_case_fills")
    if not confirming:
        return dict(check, decision="no_confirming_buy")
    present = (address, case_id) in existing
    return dict(check, resolved_address=address, already_in_wallets=str(present).lower(),
                decision="resolved_existing" if present else "resolved_new")


def safe_error(exc):
    code = str(exc)
    if re.fullmatch(r"http_[1-5]\d\d", code) or code in {
        "connection_error", "invalid_json", "client_error", "invalid_search_response",
        "invalid_activity_response", "invalid_activity_row", "invalid_activity_pagination",
        "invalid_activity_cursor", "activity_page_limit", "invalid_trade_market", "invalid_case_trade",
    }:
        return code
    return "client_error"


def grouped(rows):
    return {"rows": len(rows), "independent_groups": len({r["benchmark_group_id"] for r in rows})}


def summarize(checks):
    decisions = sorted({c["decision"] for c in checks})
    result = {"excluded_group_ids": sorted(EXCLUDED)}
    for scope, rows in (("all", checks), ("excluding_groups", [
        c for c in checks if c["benchmark_group_id"] not in EXCLUDED
    ])):
        result[scope] = {
            "retried": grouped(rows),
            "resolved": grouped([c for c in rows if c["resolved_address"]]),
            "unresolved": grouped([c for c in rows if not c["resolved_address"]]),
            "net_new_wallets": grouped([c for c in rows if c["decision"] == "resolved_new"]),
            "by_decision": {d: grouped([c for c in rows if c["decision"] == d]) for d in decisions},
        }
    return result


def run(dataset=DATASET, out=HERE, client=http_json, dry_run=False):
    source, release = dataset / "data", dataset / "release" / "data"
    queue_fields, queue = read_csv(source / "handles_to_resolve.csv")
    retry = [r for r in queue if not r["status"].startswith("resolved")]
    if dry_run:
        return {"eligible_rows": len(retry)}
    cases = {r["case_id"]: r for r in read_csv(source / "cases.csv")[1]}
    groups = {r["case_id"]: r["benchmark_group_id"] for r in read_csv(release / "cases.csv")[1]}
    markets = read_csv(source / "markets.csv")[1]
    claims = read_csv(source / "claims.csv")[1]
    positions = read_csv(release / "claim_positions.csv")[1]
    wallet_fields, wallets = read_csv(release / "wallets.csv")
    existing = {(r["wallet"].lower(), r["case_id"]) for r in wallets}
    if any(not groups.get(r["case_id"]) or r["case_id"] not in cases for r in retry):
        raise ValueError("retry queue has a missing case or benchmark group")
    checks, new, updates = [], [], []
    checked_utc = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    for row in retry:
        cid = row["case_id"]
        case = cases[cid]
        check = check_handle(
            row, groups[cid], case,
            {r["condition_id"].lower(): r for r in markets if r["case_id"] == cid},
            [r for r in claims if r["case_id"] == cid],
            [r for r in positions if r["case_id"] == cid],
            existing, client, checked_utc,
        )
        checks.append(check)
        address = check["resolved_address"]
        if not address:
            continue
        method = "A76 Gamma " + check["match_tier"] + " name and Data API v2 confirming BUY"
        updates.append(dict(row, resolved_address=address, resolved_via=method,
                            status="resolved" if check["match_tier"] == "exact"
                            else "resolved_case_insensitive_with_fills",
                            notes="Verified in handle_checks_v21.csv"))
        if check["decision"] == "resolved_new":
            manipulation = case["family"] == "manipulation"
            polarity = "suspected" if case["is_positive"] == "true" else "non_positive_case"
            new.append(dict(wallet=address, case_id=cid, handle=row["handle"], role="trader",
                            label_tier="M_manipulation" if manipulation else "L3_handle_resolved",
                            trade_confirmed="True", polarity="manipulation" if manipulation else polarity,
                            label_family=case["family"], source="A76 handle match",
                            source_url=row["source_url"], verification=method))
            existing.add((address, cid))
    summary = summarize(checks)
    write_csv(out / "handle_checks_v21.csv", CHECK_FIELDS, checks)
    write_csv(out / "resolved_wallets_v21.csv", wallet_fields, new)
    write_csv(out / "queue_updates_v21.csv", queue_fields, updates)
    (out / "summary_v21.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="count eligible queue rows without requests or writes")
    args = parser.parse_args()
    print(json.dumps(run(dry_run=args.dry_run), indent=2))


if __name__ == "__main__":
    main()

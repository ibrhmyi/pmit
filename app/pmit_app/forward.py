"""Read-only public endpoints; prospective scores stay outside the static build."""
import argparse
import fcntl
import hashlib
import json
import math
import os
import re
import time
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from .ledger import append, canonical, read_log

DATA = "https://data-api.polymarket.com/v2/trades"
GAMMA = "https://gamma-api.polymarket.com/markets"
VERSION = "pmit-forward-v1"


def utc():
    return datetime.now(timezone.utc).isoformat()


def epoch(value):
    # Gamma also emits PostgreSQL timestamps ending '+00' (Python 3.10 rejects it).
    value = re.sub(r"([+-]\d{2})$", r"\1:00", value.replace("Z", "+00:00"))
    # PostgreSQL omits trailing fractional zeros; 3.10 accepts only 3/6 digits.
    value = re.sub(r"\.(\d{1,6})(?=[+-])", lambda m: "." + m[1].ljust(6, "0"), value)
    result = datetime.fromisoformat(value)
    if result.tzinfo is None:
        raise ValueError("timezone required")
    return result.timestamp()


def get_json(url, **params):
    req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params),
                                 headers={"User-Agent": "PMIT-forward-test/1.0 (research; no alerts)"})
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.load(response)


def trade_key(t):
    # V2 does not expose its internal sequence_id. Exact same-transaction,
    # same-wallet, same-token, same-size legs cannot be disambiguated here.
    fields = ["transaction_hash", "proxy_wallet", "condition_id", "token_id", "side", "size", "price", "timestamp"]
    return hashlib.sha256(canonical({k: t[k] for k in fields}).encode()).hexdigest()


def first_scores(rows):
    """Evaluate the first frozen score only; never rewrite legacy repeats."""
    first = {}
    for row in rows:
        first.setdefault(row["trade_id"], row)
    return list(first.values())


def clean_trade(t):
    keys = ["transaction_hash", "proxy_wallet", "condition_id", "token_id", "side", "size", "price", "timestamp"]
    row = {k: t[k] for k in keys}
    row["proxy_wallet"] = row["proxy_wallet"].lower()
    row["timestamp"] = int(row["timestamp"])
    row["price"], row["size"] = float(row["price"]), float(row["size"])
    if not (0 <= row["price"] <= 1 and row["size"] > 0 and math.isfinite(row["size"])):
        raise ValueError("invalid price/size")
    if row["side"] not in ("BUY", "SELL"):
        raise ValueError("invalid side")
    return row


def history_for(trade, max_pages, fetch=get_json):
    """Full wallet history ending STRICTLY before the trigger second.

    Bounds must be repeated because only user-shaped v2 requests honor end.
    An exhausted budget is not silently interpreted as complete history.
    """
    rows, cursor = [], None
    for _ in range(max_pages):
        params = dict(user=trade["proxy_wallet"], start=1, end=trade["timestamp"] - 1,
                      taker_only="false", limit=1000)
        if cursor:
            params["cursor"] = cursor
        page = fetch(DATA, **params)
        rows.extend(clean_trade(t) for t in page["data"]
                    if t["proxy_wallet"].lower() == trade["proxy_wallet"].lower()
                    and int(t["timestamp"]) < trade["timestamp"])
        pagination = page["pagination"]
        if not pagination["has_more"]:
            return list({trade_key(t): t for t in rows}.values()), True
        next_cursor = pagination.get("next_cursor")
        if not next_cursor or next_cursor == cursor:
            break
        cursor = next_cursor
    return list({trade_key(t): t for t in rows}.values()), False


def score_pretrade(trade, history, complete):
    """Only explicitly allowlisted, strictly older trade fields enter scores.

    account_age_heuristic is the released baseline's -age formula, reconstructed
    on public-v2 raw history, not a released trained model or guilt probability.
    Gate 1 cannot be ported faithfully: A16.1 uses lifetime counts and the
    remainder of the cut day, and the release restricts it to the frozen HF tape.
    No protocol amendment or new feature definition is smuggled in here.
    """
    older = [clean_trade(t) for t in history if int(t["timestamp"]) < trade["timestamp"]
             and t["proxy_wallet"].lower() == trade["proxy_wallet"].lower()]
    buys = sorted((t for t in older if t["condition_id"] == trade["condition_id"]
                   and t["token_id"] == trade["token_id"] and t["side"] == "BUY"),
                  key=lambda t: (t["timestamp"], trade_key(t)))
    age = (buys[0]["timestamp"] - min(t["timestamp"] for t in older)) / 86400 if buys and complete else None
    clock_hour = trade["timestamp"] // 3600
    hourly = [t for t in buys if t["timestamp"] // 3600 == clock_hour]
    amount = sum(t["price"] * t["size"] for t in hourly)
    shares = sum(t["size"] for t in hourly)
    longshot = amount >= 2500 and amount / shares <= .35 if shares and complete else (False if complete else None)
    signal_a = any(t["timestamp"] > buys[0]["timestamp"] and
                   2 * Decimal(str(t["price"])) >= 3 * Decimal(str(buys[0]["price"]))
                   for t in buys) if buys and complete else None
    return dict(baseline_name="account_age_heuristic", baseline_domain="public_v2_raw_history_reconstruction",
                baseline_score=-age if age is not None else None,
                account_age_days_at_first_buy=age,
                gate1_score=None, gate1=None,
                gate1_unavailable="A16.1 end-of-day/lifetime inputs and frozen HF eligibility unavailable prospectively",
                gate2a_raw=signal_a, gate2b=None,
                acdc_longshot_preresolution_raw=longshot, acdc_longshot=None,
                orca=None, military_orca=None, inca=None,
                outcome_screens_unavailable="require resolution; forbidden in prospective inputs",
                history_complete=complete, history_rows=len(older),
                max_input_trade_timestamp=max((t["timestamp"] for t in older), default=None),
                abstention_reason=None if age is not None else
                ("history_page_budget_exhausted" if not complete else "no_prior_buy_on_token"))


def market_snapshot(condition, fetch=get_json, *, closed=None):
    # Gamma's default query hides closed markets, even with condition_ids.
    params = {} if closed is None else {"closed": str(closed).lower()}
    markets = fetch(GAMMA, condition_ids=condition, limit=2, **params)
    exact = [m for m in markets if m.get("conditionId") == condition]
    if closed is True and not exact:
        return None  # still open / unavailable, not a resolved negative
    if len(exact) != 1:
        raise ValueError("missing/ambiguous Gamma market")
    return exact[0]


def is_open(market, now):
    # No score based on Gamma prices, resolution data, question text or volume.
    # This guard is an eligibility check only, never a model input.
    end = market.get("endDate")
    return market.get("closed") is False and market.get("active") is True and bool(end) and epoch(end) > now


def poll_once(directory, batch=8, max_pages=2, fetch=get_json):
    directory = Path(directory)
    scores_path = directory / "scores.jsonl"
    existing = read_log(scores_path)
    seen = {r["trade_id"] for r in existing}
    # Briefly rotate away from recently attempted rows, including ineligible
    # markets and API failures, rather than starving the rest of the feed.
    now = time.time()
    recent = {e["trade_id"] for e in read_log(directory / "events.jsonl")
              if e["kind"] == "attempt" and 0 <= now - epoch(e["at"]) < 120}
    started = utc()
    page = fetch(DATA, limit=100, taker_only="false")
    trades = [clean_trade(t) for t in page["data"]]
    # The feed can repeat a trade within this very response, not just polls.
    candidates = list({trade_key(t): t for t in trades
                       if t["side"] == "BUY" and trade_key(t) not in seen | recent}.values())
    # Deliberately bounded, latest-feed convenience sample, not a full firehose.
    selected = candidates[:batch]
    counts = Counter()
    for trade in selected:
        try:
            append(directory / "events.jsonl", dict(kind="attempt", at=utc(), trade_id=trade_key(trade)))
            if not 0 <= time.time() - trade["timestamp"] <= 600:
                counts["stale_or_future"] += 1
                continue
            market = market_snapshot(trade["condition_id"], fetch)
            if not is_open(market, time.time()):
                counts["not_open_before_history"] += 1
                continue
            history, complete = history_for(trade, max_pages, fetch)
            score = score_pretrade(trade, history, complete)
            # Recheck after history acquisition; earlier eligibility can expire.
            market = market_snapshot(trade["condition_id"], fetch)
            checked_at = utc()
            if not is_open(market, time.time()):
                counts["not_open_before_log"] += 1
                continue
            row = append(scores_path, dict(kind="score", version=VERSION, trade_id=trade_key(trade),
                         recorded_at=utc(), trigger=trade, features_cutoff_timestamp=trade["timestamp"],
                         eligibility_checked_at=checked_at, market_end=market["endDate"], **score))
            seen.add(row["trade_id"])
            counts["logged"] += 1
            counts["baseline_scored" if score["baseline_score"] is not None else "baseline_abstained"] += 1
        except Exception as exc:
            counts["errors"] += 1
            append(directory / "events.jsonl", dict(kind="error", at=utc(), trade_id=trade_key(trade),
                                                     error_type=type(exc).__name__, message=str(exc)[:300]))
    report = dict(kind="poll", started_at=started, ended_at=utc(), feed_rows=len(trades),
                  duplicate_feed_rows=len(trades) - len({trade_key(t) for t in trades}),
                  candidate_rows=len(candidates), selected_rows=len(selected), counts=dict(counts),
                  feed_has_more=page["pagination"]["has_more"],
                  coverage="latest 100 rows sampled; skipped rows are NOT scored; not a full firehose")
    append(directory / "events.jsonl", report)
    return report


def run(directory, duration, interval, batch, max_pages):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (directory / "worker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        deadline = time.monotonic() + duration
        append(directory / "events.jsonl", dict(kind="start", at=utc(), version=VERSION,
                    configuration=dict(duration=duration, interval=interval, batch=batch, max_pages=max_pages),
                    source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()))
        while time.monotonic() < deadline:
            try:
                print(canonical(poll_once(directory, batch, max_pages)), flush=True)
            except Exception as exc:
                append(directory / "events.jsonl", dict(kind="poll_error", at=utc(), error_type=type(exc).__name__, message=str(exc)[:300]))
            remaining = deadline - time.monotonic()
            if remaining > 0:
                time.sleep(min(interval, remaining))
        append(directory / "events.jsonl", dict(kind="stop", at=utc()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", default="app/.private/forward")
    parser.add_argument("--duration", type=float, default=7500)
    parser.add_argument("--interval", type=float, default=30)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--max-pages", type=int, default=2)
    args = parser.parse_args()
    if min(args.duration, args.interval, args.batch, args.max_pages) <= 0:
        parser.error("duration, interval, batch and max-pages must be positive")
    os.umask(0o077)
    run(args.directory, args.duration, args.interval, args.batch, args.max_pages)


if __name__ == "__main__":
    main()

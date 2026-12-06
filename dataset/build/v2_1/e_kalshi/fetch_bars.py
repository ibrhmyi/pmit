"""Pull full public Kalshi trade histories and build A75/A80 minute bars."""

import argparse
import csv
import json
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.error import HTTPError, URLError

import pyarrow as pa
import pyarrow.parquet as pq

from kalshi_client import KalshiClient, cache_options
from select_comparisons import DATASET, EXCLUDED_GROUPS, HERE, read_cases, utc

SOURCES = {
    "/markets/trades": "kalshi_markets_trades",
    "/historical/trades": "kalshi_historical_trades",
}
MIXED_SOURCE = "kalshi_live_and_historical_trades"


def minute_bars(comparison, partitions):
    trades = {}
    for source, rows in partitions:
        for row in rows:
            trade_id = row["trade_id"]
            created = utc(row["created_time"])
            count = Decimal(row["count_fp"])
            price = Decimal(row["yes_price_dollars"])
            if not trade_id or created is None or not count.is_finite() or not price.is_finite() or count <= 0 or not 0 <= price <= 1:
                raise ValueError("Invalid public trade")
            trade = created, count, price
            if trade_id in trades:
                if trades[trade_id][:3] != trade:
                    raise ValueError("Conflicting duplicate public trade")
                continue
            trades[trade_id] = (*trade, source)
    minutes = defaultdict(list)
    for _, (created, count, price, source) in sorted(trades.items(), key=lambda item: (item[1][0], item[0])):
        minutes[created.replace(second=0, microsecond=0)].append((count, price, source))
    bars = []
    for minute, group in minutes.items():
        counts, prices, sources = zip(*group)
        contracts = sum(counts)
        notional = sum(count * price for count, price, _ in group)
        bars.append(dict(
            case_id=comparison["case_id"], ticker=comparison["comparison_ticker"], minute_utc=minute,
            series_ticker=comparison["comparison_series_ticker"], market_set=comparison["market_set"],
            n_trades=len(group), n_contracts_traded=float(contracts), notional_usd=float(notional),
            open_yes_price_usd=float(prices[0]), high_yes_price_usd=float(max(prices)),
            low_yes_price_usd=float(min(prices)), close_yes_price_usd=float(prices[-1]),
            vwap_yes_price_usd=float(notional / contracts),
            data_source=sources[0] if len(set(sources)) == 1 else MIXED_SOURCE,
        ))
    return bars


def pull(client, row, run_deadline, per_market_seconds):
    deadline = min(run_deadline, time.monotonic() + per_market_seconds)
    endpoint = None

    def partitions():
        nonlocal endpoint
        for endpoint, source in SOURCES.items():
            yield source, client.pages(endpoint, "trades", ticker=row["comparison_ticker"], limit=1000, deadline=deadline)

    try:
        bars = minute_bars(row, partitions())
    except HTTPError as error:
        return [], f"http_{error.code}", endpoint
    except TimeoutError:
        return [], "deadline_or_timeout", endpoint
    except URLError:
        return [], "network_error", endpoint
    except (KeyError, TypeError, ValueError, InvalidOperation):
        return [], "invalid_or_incomplete_response", endpoint
    return bars, None if bars else "no_public_trades", None


def coverage(keys, group, counts, excluded):
    keys = {key for key in keys if group[key] not in excluded}
    with_bars = {key for key in keys if counts.get(key, 0)}
    return {
        "selected": len(keys), "with_bars": len(with_bars), "unavailable": len(keys - with_bars),
        "total_bars": sum(counts.get(key, 0) for key in keys),
        "independent_case_groups": len({group[key] for key in keys}),
        "independent_case_groups_with_bars": len({group[key] for key in with_bars}),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cache_options(parser)
    parser.add_argument("--comparisons", type=Path, default=HERE / "kalshi_comparison_markets.parquet")
    parser.add_argument("--release-data", type=Path, default=DATASET / "release/data")
    parser.add_argument("--output-dir", type=Path, default=HERE)
    parser.add_argument("--per-market-seconds", type=int, default=150)
    parser.add_argument("--run-seconds", type=int, default=2400)
    args = parser.parse_args()
    if min(args.per_market_seconds, args.run_seconds) <= 0:
        parser.error("Time budgets must be positive")
    comparisons = pq.read_table(args.comparisons, columns=[
        "case_id", "comparison_ticker", "comparison_series_ticker", "market_set", "case_benchmark_group_id",
    ]).to_pylist()
    cases = read_cases(args.release_data, DATASET / "data/cases.csv")
    original = pq.read_table(args.release_data / "kalshi_market_minutes.parquet")
    frozen = original.append_column("market_set", pa.array(["case"] * original.num_rows, type=pa.string()))
    groups = {("case", *case.key): case.group for case in cases}
    counts = defaultdict(int)
    for case_id, ticker in zip(original["case_id"].to_pylist(), original["ticker"].to_pylist(), strict=True):
        key = "case", case_id, ticker
        if key not in groups:
            raise ValueError("Frozen bars have no case-market owner")
        counts[key] += 1
    used = {c.ticker for c in cases}
    for row in comparisons:
        key = row["market_set"], row["case_id"], row["comparison_ticker"]
        if key[0] not in {"twin", "placebo"} or key[2] in used:
            raise ValueError("Invalid comparison set or duplicate ticker")
        groups[key] = row["case_benchmark_group_id"]
        used.add(key[2])
    client = KalshiClient(args.cache_dir, no_cache=args.no_cache)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    run_deadline = time.monotonic() + args.run_seconds
    failures = []
    output = args.output_dir / "kalshi_market_minutes.parquet"
    partial = output.with_suffix(".partial")
    with pq.ParquetWriter(partial, frozen.schema, compression="zstd") as writer, ThreadPoolExecutor(max_workers=12) as workers:
        writer.write_table(frozen)
        results = workers.map(lambda row: pull(client, row, run_deadline, args.per_market_seconds), comparisons)
        for row, (bars, reason, endpoint) in zip(comparisons, results, strict=True):
            key = row["market_set"], row["case_id"], row["comparison_ticker"]
            counts[key] = len(bars)
            if bars:
                writer.write_table(pa.Table.from_pylist(bars, schema=frozen.schema))
            else:
                failures.append(dict(market_set=key[0], case_id=key[1], comparison_ticker=key[2],
                                     reason=reason, endpoint=endpoint))
    partial.replace(output)
    with (args.output_dir / "unavailable_history.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, ["market_set", "case_id", "comparison_ticker", "reason", "endpoint"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(failures)
    summary = {
        scope: {
            kind: coverage((k for k in groups if k[0] == kind), groups, counts, excluded)
            for kind in ("case", "twin", "placebo")
        } for scope, excluded in (("all", set()), ("without_named_groups", EXCLUDED_GROUPS))
    }
    summary["excluded_groups"] = sorted(EXCLUDED_GROUPS)
    (args.output_dir / "bar_summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(json.dumps(summary["all"], sort_keys=True))


if __name__ == "__main__":
    main()

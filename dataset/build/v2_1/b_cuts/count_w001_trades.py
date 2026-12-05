"""Reproduce the historical impact of the withdrawn 22:50 U001 proposal."""

import argparse
import csv
import sys
from pathlib import Path

import duckdb

from build_audit import A71_PATH, read_git_csv, require, row_key, utc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", required=True, type=Path)
    args = parser.parse_args()
    historical = read_git_csv("0c00974", "dataset/build/v2_1/b_cuts/cut_decisions.csv")
    markets = [r for r in historical if r["verification_id"] == "U001"]
    old = {row_key(r): r["t_news_market_utc"] for r in read_git_csv("4ad6786", A71_PATH)
           if r["t_news_verification_id"] == "W001"}
    require(markets and {row_key(r) for r in markets} == old.keys(), "U001/W001 scope mismatch")
    require(all(r["status"] == "verified" and not r["a71_verification_id"] for r in markets),
            "U001 must be settled independently before counting trades")
    start, = {r["cut_utc"] for r in markets}
    end, = set(old.values())
    require(utc(start) < utc(end), "Expected U001 to move the cut earlier")
    parts = sorted(args.data_dir.glob("fills_part*_case_*.parquet"))
    require(parts, "No release case-tape partitions found")

    with duckdb.connect() as con:
        trades, conditions = con.execute(
            """
            SELECT count(DISTINCT (source, fill_id)), count(DISTINCT condition_id)
            FROM read_parquet(?)
            WHERE condition_id IN (SELECT unnest(?)) AND ts_utc >= ? AND ts_utc < ?
            """,
            [[str(p) for p in parts], [r["condition_id"] for r in markets],
             utc(start), utc(end)],
        ).fetchone()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("new_cut_utc", "w001_cut_utc", "market_conditions", "conditions_with_trades",
                     "distinct_trades"))
    writer.writerow((start, end, len(markets), conditions, trades))


if __name__ == "__main__":
    main()

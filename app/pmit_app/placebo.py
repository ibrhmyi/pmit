"""Historical placebo screen rates from the unmodified release; no model fitting."""
import argparse
import hashlib
import json
from pathlib import Path

import duckdb

from .build import EXCLUDED, REPO


def estimate(positions, output):
    positions = Path(positions).resolve()
    connection = duckdb.connect()
    connection.execute("SET threads=2")
    connection.execute("SET memory_limit='3GB'")
    # Read only fields required for denominator and frozen screen output.
    frame = connection.execute("""SELECT case_id, condition_id, asset_id, wallet, gate1, gate2a
        FROM read_parquet(?) WHERE market_set='placebo' AND t_news_version='precise'
        AND t_news_reliable=true""", [str(positions)]).df()
    case_groups = {c["case_id"]: c["benchmark_group_id"] or c["case_id"] for c in
                   __import__("csv").DictReader((REPO / "dataset/release/data/cases.csv").open())}
    frame["group"] = frame.case_id.map(case_groups)
    if frame.group.isna().any():
        raise ValueError("unknown case group")
    result = dict(source="released precise reliable placebo positions; frozen economic view",
                  denominator="Pre-cut placebo wallet-token positions; assumed uninformed by placebo-market construction, not proven individual negatives.",
                  aggregation="equal weight to independent matched case groups, then equal weight to markets in a group; rows are not independent samples",
                  comparison_warning="These historical rates are NOT directly comparable to live raw-view winning-trade hit rates.", variants={})
    for label, subset in [("all_groups", frame), ("without_two_groups", frame[~frame.group.isin(EXCLUDED)])]:
        variant = dict(independent_case_groups=int(subset.group.nunique()), positions=len(subset),
                       placebo_markets=int(subset.condition_id.nunique()), screens={})
        for screen in ["gate1", "gate2a"]:
            valid = subset[subset[screen].notna()].copy()
            valid[screen] = valid[screen].astype(float)
            markets = valid.groupby(["group", "condition_id"])[screen].mean()
            groups = markets.groupby(level="group").mean()
            variant["screens"][screen] = dict(eligible_positions=len(valid), flagged_positions=int(valid[screen].sum()),
                independent_case_groups=len(groups), group_weighted_placebo_false_positive_rate=float(groups.mean()) if len(groups) else None,
                per_group={g: float(v) for g, v in groups.items()})
        result["variants"][label] = variant
    digest = hashlib.sha256()
    with positions.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    result["positions_sha256"] = digest.hexdigest()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: {x: y for x, y in v.items() if x != "screens"} for k, v in result["variants"].items()}))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--positions", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("app/evidence/placebo-rates.json"))
    args = parser.parse_args()
    estimate(args.positions, args.output)


if __name__ == "__main__":
    main()

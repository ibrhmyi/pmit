"""Run 14: compare every release table of v1.4.0 (git tag) with the rebuilt v1.5.0 tables. Per table: SHA-256 before/after, rows,
rows added/removed/changed on a natural key, changed columns, and whether every difference lies inside the units the run-14 amendments
change (A61/A62 cut changes and their twins/placebos; A63 new column; small fixes). Writes logs/run14_compare.json.
Usage: python3 build/v1/run14_compare.py <v14_release_data_dir>"""
import hashlib, json, os, sys
import numpy as np, pandas as pd

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OLD = sys.argv[1]; NEW = os.path.join(D, "release", "data")
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest() if os.path.exists(p) else None
CH = pd.read_csv(os.path.join(D, "logs", "a62_cut_changes.csv"))
UNITS = {("gemini3-release-2025", "day")} | {(k, "precise") for k in CH.case_id} | {(k, "day") for k, a, b in zip(CH.case_id, CH.old_day_utc, CH.new_day_utc) if a != b}
CASES = {k for k, _ in UNITS}
KEYS = {"episodes": ["t_news_version", "control_design", "case_id", "condition_id", "asset_id", "wallet", "role", "control_of"],
        "controls": ["t_news_version", "control_design", "episode_id", "wallet", "control_type"],
        "market_minutes": ["market_set", "case_id", "condition_id", "t_news_version", "minute_unix"],
        "markets": ["case_id", "condition_id"], "cases": ["case_id"], "claims": ["claim_id"], "wallets": ["wallet", "case_id"],
        "contradictions": ["contradiction_id"], "edges": ["edge_id"], "claim_positions": ["claim_id", "condition_id", "side"],
        "claim_wallet_links": ["claim_id", "wallet", "case_id", "link_type"], "placebo_markets": ["placebo_row_id"], "twin_markets": ["twin_row_id"],
        "hard_negatives": ["rule", "case_id", "condition_id", "wallet", "t_news_version"]}
IGNORE = {"episodes": ["row_id"], "hard_negatives": ["hard_negative_id"]}


def eq(a, b):
    if a.dtype.kind in "fc" or b.dtype.kind in "fc":
        x, y = pd.to_numeric(a, errors="coerce").astype(float), pd.to_numeric(b, errors="coerce").astype(float)
        return (np.isclose(x, y, rtol=1e-9, atol=1e-9) | (x.isna() & y.isna())).values
    return ((a.astype(object) == b.astype(object)) | (a.isna() & b.isna())).values


out = {}
for t, k in KEYS.items():
    po, pn = os.path.join(OLD, f"{t}.parquet"), os.path.join(NEW, f"{t}.parquet")
    o, n = pd.read_parquet(po), pd.read_parquet(pn)
    k = [c for c in k if c in o.columns and c in n.columns]
    for d in (o, n):
        for c in k:
            d[c] = d[c].astype(str)
    common = [c for c in o.columns if c in n.columns and c not in k and c not in IGNORE.get(t, [])]
    m = o.merge(n, on=k, how="outer", suffixes=("_o", "_n"), indicator=True)
    both = m[m._merge == "both"]
    ch_cols, ch_rows = {}, np.zeros(len(both), bool)
    for c in common:
        d = ~eq(both[c + "_o"], both[c + "_n"]); ch_rows |= d
        if d.any():
            ch_cols[c] = int(d.sum())
    changed = both[ch_rows]; added = m[m._merge == "right_only"]; removed = m[m._merge == "left_only"]
    def unit_ok(df):
        if "case_id" not in df.columns:
            return None
        if "t_news_version" in df.columns:
            return bool(all((a, v) in UNITS for a, v in zip(df.case_id, df.t_news_version)))
        return bool(df.case_id.isin(CASES).all())
    def by_unit(df):
        if "case_id" not in df.columns:
            return {}
        g = df.groupby(["case_id"] + (["t_news_version"] if "t_news_version" in df.columns else [])).size()
        return {"/".join(map(str, i if isinstance(i, tuple) else (i,))): int(v) for i, v in g.items()}
    out[t] = dict(sha_v140=sha(po), sha_v150=sha(pn), rows_v140=len(o), rows_v150=len(n), new_columns=[c for c in n.columns if c not in o.columns],
                  dropped_columns=[c for c in o.columns if c not in n.columns], added=len(added), removed=len(removed), changed=len(changed),
                  changed_columns=ch_cols, added_by_unit=by_unit(added), removed_by_unit=by_unit(removed), changed_by_unit=by_unit(changed),
                  all_inside_run14_units=dict(added=unit_ok(added), removed=unit_ok(removed), changed=unit_ok(changed)))
    print(t, {x: out[t][x] for x in ["rows_v140", "rows_v150", "added", "removed", "changed", "new_columns"]}, out[t]["all_inside_run14_units"], flush=True)
json.dump(dict(units=sorted("/".join(u) for u in UNITS), tables=out), open(os.path.join(D, "logs", "run14_compare.json"), "w"), indent=1, default=str)

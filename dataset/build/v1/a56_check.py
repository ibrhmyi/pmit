"""PROTOCOL A56: compare two runs of build/v1/episodes.py on identical inputs (controls and episodes). Required: identical control wallets and rows;
floats equal within 1e-9 relative (|a-b| <= 1e-9*max(1,|a|,|b|), note to A56). Writes logs/a56_determinism.json. Usage: python3 build/v1/a56_check.py <ct1> <ct2> <ep1> <ep2>"""
import json, os, sys
import numpy as np, pandas as pd

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def compare(a, b, name):
    r = dict(rows_run1=int(len(a)), rows_run2=int(len(b)), same_columns=list(a.columns) == list(b.columns))
    a = a.reset_index(drop=True); b = b.reset_index(drop=True)
    if len(a) != len(b) or not r["same_columns"]:
        r["identical"] = False; return r
    diffs = {}
    for col in a.columns:
        x, y = a[col], b[col]
        if pd.api.types.is_float_dtype(x) and pd.api.types.is_float_dtype(y):
            xa, ya = x.to_numpy(float), y.to_numpy(float)
            bad = ~((np.abs(xa - ya) <= 1e-9 * np.maximum(1, np.maximum(np.abs(xa), np.abs(ya)))) | (np.isnan(xa) & np.isnan(ya)))  # note to A56: relative
            md = float(np.nanmax(np.abs(x.to_numpy(float) - y.to_numpy(float)))) if len(x) else 0.0
            if bad.any() or md > 0:
                diffs[col] = {"cells_over_1e-9": int(bad.sum()), "max_abs_diff": md}
        else:
            bad = ~((x.astype(str) == y.astype(str)) | (x.isna() & y.isna()))
            if bad.any():
                diffs[col] = dict(cells_differ=int(bad.sum()))
    r["column_diffs"] = diffs
    r["identical"] = all(v.get("cells_over_1e-9", 0) == 0 and v.get("cells_differ", 0) == 0 for v in diffs.values())
    return r


ct1, ct2, ep1, ep2 = [pd.read_parquet(p) for p in sys.argv[1:5]]
k = ["episode_id", "control_type", "wallet", "condition_id", "asset_id"]
out = dict(rule="A56", task="episodes.py precise standard, run twice on identical inputs",
           control_wallet_rows_identical=bool(set(map(tuple, ct1[k].values)) == set(map(tuple, ct2[k].values))),
           controls=compare(ct1, ct2, "controls"), episodes=compare(ep1, ep2, "episodes"))
out["pass_controls"] = bool(out["control_wallet_rows_identical"] and out["controls"]["identical"])  # the A56 requirement (control selection)
out["pass_episode_features"] = bool(out["episodes"]["identical"])
out["episode_feature_cells_outside_tolerance"] = {k: v.get("cells_over_1e-9", v.get("cells_differ", 0)) for k, v in out["episodes"]["column_diffs"].items()
                                                  if v.get("cells_over_1e-9", v.get("cells_differ", 0))}
out["pass"] = out["pass_controls"] and out["pass_episode_features"]
json.dump(out, open(os.path.join(D, "logs", "a56_determinism.json"), "w"), indent=1)
print(json.dumps(out, indent=1))

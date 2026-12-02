"""A70 P4(d): deterministic double run. Builds every headline design (precise and day x standard, age_matched, winrate_matched, open;
seed 192) and positions twice from identical inputs and compares: 0 row differences on keys and every float within
|a - b| <= 1e-9 * max(1, |a|, |b|) (A56 reading). Writes logs/p4_determinism_v2.json; exit 1 on failure (blocks the release).
Run 1 is the build's own output (out/v1/*.parquet); run 2 is rebuilt into a copy and compared, then run 1 is restored.
Usage: python3 build/v2/p4_determinism.py <hf_pass_work_dir> <tmp_dir> [--skip-positions] [--skip-weak-labels] [--designs precise/standard,day/open] [--dry-run]
  (--designs limits the check; --dry-run writes logs/p4_determinism_v2_dryrun.json)"""
import json, os, shutil, subprocess, sys
import duckdb, pandas as pd

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
V1 = os.path.join(D, "out", "v1"); B1 = os.path.join(D, "build", "v1")
WORK, TMP = sys.argv[1], sys.argv[2]
sys.path.insert(0, B1)
import numpy as np


def compare(a, b, name):
    """As build/v1/a56_check.py: column by column; floats within |a-b| <= 1e-9*max(1,|a|,|b|), others exactly."""
    r = dict(rows_run1=int(len(a)), rows_run2=int(len(b)), same_columns=list(a.columns) == list(b.columns))
    a = a.reset_index(drop=True); b = b.reset_index(drop=True)
    if len(a) != len(b) or not r["same_columns"]:
        r["identical"] = False; return r
    diffs = {}
    for col in a.columns:
        x, y = a[col], b[col]
        if pd.api.types.is_float_dtype(x) and pd.api.types.is_float_dtype(y):
            xa, ya = x.to_numpy(float), y.to_numpy(float)
            bad = ~((np.abs(xa - ya) <= 1e-9 * np.maximum(1, np.maximum(np.abs(xa), np.abs(ya)))) | (np.isnan(xa) & np.isnan(ya)))
            if bad.any():
                diffs[col] = {"cells_over_1e-9": int(bad.sum()), "max_abs_diff": float(np.nanmax(np.abs(xa - ya)))}
        else:
            bad = ~((x.astype(str) == y.astype(str)) | (x.isna() & y.isna()))
            if bad.any():
                diffs[col] = dict(cells_differ=int(bad.sum()))
    r["column_diffs"] = diffs; r["identical"] = not diffs
    return r
DES = ["standard", "age_matched", "winrate_matched", "open"]
KEYS = dict(episodes=["episode_id", "control_type", "wallet"], controls=["episode_id", "control_type", "wallet", "condition_id", "asset_id"],
            positions=["market_set", "case_id", "condition_id", "t_news_version", "wallet", "asset_id"])
SAVE = os.path.join(TMP, "p4_run1"); os.makedirs(SAVE, exist_ok=True)
out = dict(rule="A70 P4(d)", tolerance="|a-b| <= 1e-9*max(1,|a|,|b|)", designs={})


def keyed(df, k):
    k = [c for c in k if c in df.columns]
    return df.sort_values(k, kind="mergesort").reset_index(drop=True), k


def cmp(p1, p2, kind):
    a, k = keyed(pd.read_parquet(p1), KEYS[kind]); b, _ = keyed(pd.read_parquet(p2), KEYS[kind])
    r = compare(a, b, kind)
    ka, kb = set(map(tuple, a[k].astype(str).values)), set(map(tuple, b[k].astype(str).values))
    r["key_rows_only_run1"], r["key_rows_only_run2"] = len(ka - kb), len(kb - ka)
    r["pass"] = bool(r.get("identical") and not (ka ^ kb))
    return r


SEL = None
if "--designs" in sys.argv:
    SEL = set(sys.argv[sys.argv.index("--designs") + 1].split(","))
def cmp_duck(p1, p2, k):
    """Large tables (positions, 17 M rows): keyed full outer join in DuckDB; floats within 1e-9 relative, other columns exactly."""
    con = duckdb.connect(); con.sql("SET memory_limit='8GB'; SET threads=2; SET preserve_insertion_order=false")
    cols = [(r[0], r[1]) for r in con.sql(f"DESCRIBE SELECT * FROM read_parquet('{p1}')").fetchall()]
    on = " AND ".join(f"a.{c} IS NOT DISTINCT FROM b.{c}" for c in k)
    r = dict(rows_run1=con.sql(f"SELECT count(*) FROM '{p1}'").fetchall()[0][0], rows_run2=con.sql(f"SELECT count(*) FROM '{p2}'").fetchall()[0][0])
    r["key_rows_only_run1"] = con.sql(f"SELECT count(*) FROM '{p1}' a ANTI JOIN '{p2}' b ON {on}").fetchall()[0][0]
    r["key_rows_only_run2"] = con.sql(f"SELECT count(*) FROM '{p2}' a ANTI JOIN '{p1}' b ON {on}").fetchall()[0][0]
    exprs = []
    for c, t in cols:
        if c in k:
            continue
        if t in ("DOUBLE", "FLOAT"):
            exprs.append(f"count(*) FILTER (WHERE NOT ((a.{c} IS NULL AND b.{c} IS NULL) OR (isnan(a.{c}) AND isnan(b.{c})) OR abs(a.{c} - b.{c}) <= 1e-9 * greatest(1, abs(a.{c}), abs(b.{c})))) AS {c}")
        else:
            exprs.append(f"count(*) FILTER (WHERE a.{c} IS DISTINCT FROM b.{c}) AS {c}")
    res = con.sql(f"SELECT {', '.join(exprs)} FROM '{p1}' a JOIN '{p2}' b ON {on}").df().iloc[0]
    r["column_diffs"] = {c: int(v) for c, v in res.items() if v}
    r["pass"] = r["rows_run1"] == r["rows_run2"] and not r["key_rows_only_run1"] and not r["key_rows_only_run2"] and not r["column_diffs"]
    return r


if "--resume-large" in sys.argv:  # the designs already passed in a previous run (logs/p4_determinism_v2_partial.json); compare positions / weak_labels only
    out = json.load(open(os.path.join(D, "logs", "p4_determinism_v2_partial.json")))
    SEL = {"__none__"}
for v in ["precise", "day"]:
    for d in DES:
        if SEL and f"{v}/{d}" not in SEL:
            continue
        if not os.path.exists(os.path.join(V1, f"episodes_{v}_{d}.parquet")):  # run 1 not built yet: build it
            subprocess.run([sys.executable, os.path.join(B1, "episodes.py"), WORK, v, d], check=True, stdout=subprocess.DEVNULL)
        files = [f"episodes_{v}_{d}.parquet", f"controls_{v}_{d}.parquet"]
        for f in files:
            shutil.copy(os.path.join(V1, f), os.path.join(SAVE, f))
        subprocess.run([sys.executable, os.path.join(B1, "episodes.py"), WORK, v, d], check=True, stdout=subprocess.DEVNULL)
        res = {f.split("_")[0]: cmp(os.path.join(SAVE, f), os.path.join(V1, f), f.split("_")[0]) for f in files}
        for f in files:  # restore run 1 (the build's output)
            shutil.copy(os.path.join(SAVE, f), os.path.join(V1, f))
        out["designs"][f"{v}/{d}"] = res
        json.dump(out, open(os.path.join(D, "logs", "p4_determinism_v2_partial.json"), "w"), indent=1, default=str)  # survives a later OOM
        print(v, d, {k: r["pass"] for k, r in res.items()}, flush=True)
if "--skip-positions" not in sys.argv:
    if not os.environ.get("PMITC_P4_RUN2_DONE"):  # run 1 = the build's positions (saved before run 2 overwrites it)
        shutil.copy(os.path.join(V1, "positions.parquet"), os.path.join(SAVE, "positions.parquet"))
    if "--resume-large" not in sys.argv or not os.environ.get("PMITC_P4_RUN2_DONE"):
        subprocess.run([sys.executable, os.path.join(B1, "positions_buckets.py"), WORK, os.path.join(TMP, "p4pos"), "6"], check=True, stdout=subprocess.DEVNULL)
    out["positions"] = cmp_duck(os.path.join(SAVE, "positions.parquet"), os.path.join(V1, "positions.parquet"), KEYS["positions"])
    shutil.copy(os.path.join(SAVE, "positions.parquet"), os.path.join(V1, "positions.parquet"))
    print("positions", out["positions"]["pass"], flush=True)
if "--skip-weak-labels" not in sys.argv:  # A70 P4(d): weak_labels (pass output out/weak_labels.parquet) built twice
    W0 = os.path.join(D, "out", "weak_labels.parquet")
    shutil.copy(W0, os.path.join(SAVE, "weak_labels.parquet"))
    subprocess.run([sys.executable, os.path.join(D, "build", "weak_labels.py"), WORK], check=True, stdout=subprocess.DEVNULL)
    KEYS["weak_labels"] = ["address"]
    out["weak_labels"] = cmp(os.path.join(SAVE, "weak_labels.parquet"), W0, "weak_labels")
    out["weak_labels"]["bytes_identical"] = open(os.path.join(SAVE, "weak_labels.parquet"), "rb").read() == open(W0, "rb").read()
    shutil.copy(os.path.join(SAVE, "weak_labels.parquet"), W0)
    print("weak_labels", out["weak_labels"]["pass"], flush=True)
out["pass"] = all(r["pass"] for x in out["designs"].values() for r in x.values()) and out.get("positions", {"pass": True})["pass"] and out.get("weak_labels", {"pass": True})["pass"]
json.dump(out, open(os.path.join(D, "logs", "p4_determinism_v2_dryrun.json" if "--dry-run" in sys.argv else "p4_determinism_v2.json"), "w"), indent=1, default=str)
print("P4 determinism", "PASS" if out["pass"] else "FAIL")
sys.exit(0 if out["pass"] else 1)

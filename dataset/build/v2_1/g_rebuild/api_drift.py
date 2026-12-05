"""A77: Data API v2 drift. Compares each re-pulled trades_<condition_id>.json.gz with the v2.0.0 pull manifests
logs/data_api_snapshot_*.csv (rows, SHA-256 of the gzip; the gzip header has no mtime only if written the same way, so
rows and the decoded-row multiset are the real test). Writes <out>.csv (per market) and prints totals per pull.
Usage: python3 api_drift.py <dataset_dir> <case_dir> <twin_dir> <out_csv>"""
import csv, glob, gzip, hashlib, json, os, sys
from collections import defaultdict

DS, CASE, TWIN, OUT = sys.argv[1:5]
rows, tot = [], defaultdict(lambda: defaultdict(int))
for p in sorted(glob.glob(os.path.join(DS, "logs", "data_api_snapshot_*.csv"))):
    for r in csv.DictReader(open(p)):
        d = CASE if r["pull"].startswith("case") else TWIN
        f = os.path.join(d, f"trades_{r['condition_id']}.json.gz")
        o = {"snapshot": os.path.basename(p), "pull": r["pull"], "condition_id": r["condition_id"], "rows_v200": int(r["n_rows"]),
             "sha_v200": r["sha256"]}
        if os.path.exists(f):
            b = open(f, "rb").read(); x = json.loads(gzip.decompress(b))
            o.update(rows_now=len(x), sha_now=hashlib.sha256(b).hexdigest(), max_ts_now=max((t["timestamp"] for t in x), default=None))
            o["sha_match"] = o["sha_now"] == o["sha_v200"]; o["row_delta"] = o["rows_now"] - o["rows_v200"]
        else:
            o.update(rows_now=None, sha_match=False, row_delta=None, missing=True)
        rows.append(o); t = tot[r["pull"]]
        t["markets"] += 1; t["rows_v200"] += o["rows_v200"]; t["rows_now"] += o["rows_now"] or 0; t["missing"] += o.get("missing", False)
        t["sha_match"] += o["sha_match"]; t["markets_more_rows"] += (o["row_delta"] or 0) > 0; t["markets_fewer_rows"] += (o["row_delta"] or 0) < 0
fields = ["snapshot", "pull", "condition_id", "rows_v200", "rows_now", "row_delta", "sha_match", "max_ts_now", "sha_v200", "sha_now", "missing"]
with open(OUT, "w", newline="") as f:
    w = csv.DictWriter(f, fields); w.writeheader(); w.writerows(rows)
for k, t in tot.items():
    print(k, dict(t))

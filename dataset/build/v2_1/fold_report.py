"""A77: evaluable leave-one-case-out folds per version x label set x task, from a pmitc_bench.py baselines.json.
A fold is evaluable under A64 (folds[f]['evaluable']). Counts are also given without the two dominant case groups
(bubblemaps-military-cluster, zachxbt-axiom-2026-02). Model-independent: fold membership is read from the first model's fold list.
Usage: python3 build/v2_1/fold_report.py <baselines.json> <out.csv>"""
import csv, json, sys

BIG = {"loco:bubblemaps-military-cluster", "loco:zachxbt-axiom-2026-02"}
b = json.load(open(sys.argv[1]))
rows = []
for v in ("precise", "day"):
    for s, tasks in b.get(v, {}).items():
        for t, r in tasks.items():
            if not isinstance(r, dict) or "folds" not in r:
                continue
            loco = {f: x for f, x in r["folds"].items() if f.startswith("loco:")}
            ev = sorted(f for f, x in loco.items() if x.get("evaluable"))
            rows.append(dict(version=v, label_set=s, task=t, n_loco_folds=len(loco), n_evaluable=len(ev),
                             n_evaluable_excl_big2=len([f for f in ev if f not in BIG]), n_pos_eval=r.get("n_pos_eval"),
                             evaluable_folds=";".join(f[5:] for f in ev)))
with open(sys.argv[2], "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows), "rows ->", sys.argv[2])

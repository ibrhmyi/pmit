"""v1.5.1: content check of the rebuilt gitignored tables (positions, weak_labels) against the shipped v1.5.0 benchmark results.
The rebuilt files have the v1.5.0 row counts but not its bytes; this recomputes every positions-derived quantity in
release/benchmarks/baselines.json that needs no model tuning (excluded_unreliable; T1s eval rows, positives, univariate AUCs and
the fold ranges of gate1_rule, account_age_heuristic and logistic_regression, precise, label_standard and label_strict) and
compares them exactly. Writes logs/v151_content_check.json. Usage: python3 build/v1/v151_content_check.py"""
import json, os, sys
import pandas as pd

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.dont_write_bytecode = True  # never leave __pycache__ in the package (gate R3)
BD = os.path.join(D, "release", "benchmarks"); sys.path.insert(0, BD); sys.argv = ["x"]
import pmitc_bench as pb  # noqa: E402
B = json.load(open(os.path.join(BD, "baselines.json"))); data = os.path.join(D, "release", "data")
splits = pd.read_csv(os.path.join(BD, "splits.csv"))[["case_id", "split", "group_id"]]
out = dict(excluded_unreliable_identical=json.dumps(pb.excluded_unreliable(data), sort_keys=True, default=str) == json.dumps(B["excluded_unreliable"], sort_keys=True, default=str))
for s in ["label_standard", "label_strict"]:
    r = pb.t1(data, splits, "precise", s, False, False, size_band=True); o = B["precise"][s]["T1s"]
    out[f"T1s/{s}"] = dict(n_rows_eval=[r["n_rows_eval"], o["n_rows_eval"]], n_pos_eval=[r["n_pos_eval"], o["n_pos_eval"]],
                           univariate_auc_identical=r["univariate_auc"] == o["univariate_auc"],
                           models={m: dict(rebuilt=[r["summary"][m].get("loco_min"), r["summary"][m].get("loco_max")], shipped=[o["summary"][m].get("loco_min"), o["summary"][m].get("loco_max")])
                                   for m in ["gate1_rule", "account_age_heuristic", "logistic_regression"]})
out["pass"] = out["excluded_unreliable_identical"] and all(v["n_rows_eval"][0] == v["n_rows_eval"][1] and v["n_pos_eval"][0] == v["n_pos_eval"][1] and v["univariate_auc_identical"]
                                                         and all(m["rebuilt"] == m["shipped"] for m in v["models"].values()) for k, v in out.items() if k.startswith("T1s/"))
json.dump(out, open(os.path.join(D, "logs", "v151_content_check.json"), "w"), indent=1)
print(json.dumps(out, indent=1))

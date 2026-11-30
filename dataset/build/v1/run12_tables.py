"""Run-12 report: before/after benchmark tables, v1.2.1 (logs/baselines_v1.2.1.json) vs v1.3.0 (release/benchmarks/baselines.json), per task,
label set and model (precise cut). v1.2.1 ranges are over all leave-one-group-out folds; v1.3.0 ranges are over evaluable folds only (A51).
The v1.3.0 headline T2 tasks (A52, *_same_side) are compared with the v1.2.1 task of the same design on all alleged episodes.
Writes logs/run12_tables.md. Usage: python3 build/v1/run12_tables.py"""
import json, os

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OLD = json.load(open(os.path.join(D, "logs", "baselines_v1.2.1.json")))
NEW = json.load(open(os.path.join(D, "release", "benchmarks", "baselines.json")))
SETS = ["label_standard", "label_strict", "label_broad"]
MODELS = ["prevalence", "gate1_rule", "account_age_heuristic", "logistic_regression", "gradient_boosting_tuned"]
PAIRS = [("T1s", "T1s"), ("T2s", "T2s_same_side"), ("T2w", "T2w_same_side"), ("T2open", "T2open_same_side"), ("T2s", "T2s"), ("T2w", "T2w"),
         ("T2open", "T2open"), ("T1", "T1"), ("T2", "T2"), ("T3", "T3"), ("T3b", "T3b")]
f = lambda x: "n/a" if x is None else f"{x:.3f}"


def old_cell(t, s, m):
    r = OLD["precise"][s].get(t, {}).get("summary", {}).get(m)
    if not r or r.get("loco_min") is None:
        return "n/a"
    return f"{f(r['loco_min'])}-{f(r['loco_max'])} ({r['n_loco_folds']})"


def new_cell(t, s, m):
    r = NEW["precise"][s].get(t, {}).get("summary", {}).get(m)
    if not r:
        return "n/a"
    if r.get("loco_min") is None:
        return f"none evaluable (0 of {r['n_loco_folds_all']})"
    return f"{f(r['loco_min'])}-{f(r['loco_max'])} ({r['n_loco_folds']} of {r['n_loco_folds_all']})"


out = ["v1.2.1 cells: range over all leave-one-group-out folds (number of folds). v1.3.0 cells: range over evaluable folds (A51: >= "
       f"{NEW['min_test_positives']} positives in the test group) (evaluable of all folds). No time split in either for the alleged-position tasks. Precise cut.\n"]
for s in SETS:
    out.append(f"\n### {s}\n\n| v1.3.0 task (v1.2.1 task) | Model | v1.2.1 | v1.3.0 |\n|---|---|---|---|")
    for o, n in PAIRS:
        for m in MODELS:
            if m in NEW["precise"][s].get(n, {}).get("summary", {}) or m in OLD["precise"][s].get(o, {}).get("summary", {}):
                tag = "headline" if n in NEW["headline_tasks"] else "secondary"
                out.append(f"| {n} ({o}; {tag}) | {m} | {old_cell(o, s, m)} | {new_cell(n, s, m)} |")
out.append("\n### Folds and n+ (v1.3.0, precise, logistic regression)\n")
for s in SETS:
    for t in NEW["headline_tasks"] + ["T3"]:
        F = NEW["precise"][s][t]["folds"]
        out.append(f"- {s} {t}: " + "; ".join(f"`{k}` n+={v['n_test_positives']}{'' if v['evaluable'] else ' (not evaluable)'} = "
                                               f"{f(v.get('logistic_regression', {}).get('primary'))}" for k, v in F.items()))
out.append("\n### A52: alleged episodes kept and dropped (precise)\n\n| Label set | Design | In label set | Kept | Dropped |\n|---|---|---|---|---|")
for s in SETS:
    for t in ["T2s_same_side", "T2w_same_side", "T2open_same_side"]:
        a = NEW["precise"][s][t]["a52"]
        out.append(f"| {s} | {NEW['precise'][s][t]['control_design']} | {a['episodes_in_label_set']} | {a['kept']} | {a['dropped']} |")
out.append("\n### Wallet-level secondary (precise, logistic regression; time split kept, A54)\n")
for s in SETS:
    for t in ["T1s", "T2s"]:
        o = OLD["precise"][s]["wallet_level"][t]["summary"]["logistic_regression"]; n = NEW["precise"][s]["wallet_level"][t]["summary"]["logistic_regression"]
        out.append(f"- {s} {t}: v1.2.1 {f(o['loco_min'])}-{f(o['loco_max'])} ({o['n_loco_folds']}), time split {f(o['time_split'])}; "
                   f"v1.3.0 {f(n['loco_min'])}-{f(n['loco_max'])} ({n['n_loco_folds']} of {n['n_loco_folds_all']}), time split {f(n['time_split'])}")
o = OLD["precise"]["all_case_markets"]["T3"]; n = NEW["precise"]["all_case_markets"]["T3"]
out.append(f"\nT3 over all matched case markets: v1.2.1 {o['n_case_markets']} case vs {o['n_comparison_markets']} twins; v1.3.0 {n['n_case_markets']} case vs {n['n_comparison_markets']} twins. "
           f"Logistic regression v1.2.1 {f(o['summary']['logistic_regression']['loco_min'])}-{f(o['summary']['logistic_regression']['loco_max'])}"
           f" ({o['summary']['logistic_regression']['n_loco_folds']}), time split {f(o['summary']['logistic_regression']['time_split'])}; v1.3.0 "
           f"{f(n['summary']['logistic_regression']['loco_min'])}-{f(n['summary']['logistic_regression']['loco_max'])} ({n['summary']['logistic_regression']['n_loco_folds']} of "
           f"{n['summary']['logistic_regression']['n_loco_folds_all']}), time split {f(n['summary']['logistic_regression']['time_split'])}.")
open(os.path.join(D, "logs", "run12_tables.md"), "w").write("\n".join(out) + "\n")
print("\n".join(out[:40]))

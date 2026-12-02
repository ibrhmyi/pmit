"""Run-13 report tables: v1.3.0 (logs/baselines_v1.3.0.json, = 7d07f20 release/benchmarks/baselines.json) vs v1.4.0
(release/benchmarks/baselines.json), precise cut, evaluable folds only (A51) in both. Then the A56 seed spread, the A57 deltas and n+ per fold.
Writes logs/run13_tables.md. Usage: python3 build/v1/run13_tables.py"""
import json, os

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OLD = json.load(open(os.path.join(D, "logs", "baselines_v1.3.0.json")))
NEW = json.load(open(os.path.join(D, "release", "benchmarks", "baselines.json")))
SETS = ["label_standard", "label_strict", "label_broad"]
MODELS = ["prevalence", "gate1_rule", "account_age_heuristic", "logistic_regression", "gradient_boosting_tuned"]
# (v1.4.0 task, v1.3.0 task, what changed)
PAIRS = [("T1s", "T1s", "headline both"), ("T2s_vs_same", "T2s_same_side", "A55 headline vs A52 headline (age_matched)"),
         ("T2w_vs_same", "T2w_same_side", "A55 headline vs A52 headline (winrate_matched)"),
         ("T2open_vs_same", "T2open_same_side", "A55 headline vs A52 headline (open)")]
SEC = ["T2s_same_side", "T2w_same_side", "T2open_same_side", "T2s", "T2w", "T2open", "T2", "T1"]
f = lambda x: "n/a" if x is None else f"{x:.3f}"


def cell(B, t, s, m):
    r = B["precise"][s].get(t, {}).get("summary", {}).get(m)
    if not r:
        return "n/a"
    if r.get("loco_min") is None:
        return f"none evaluable (0 of {r['n_loco_folds_all']})"
    return f"{f(r['loco_min'])}-{f(r['loco_max'])} ({r['n_loco_folds']} of {r['n_loco_folds_all']})"


def apcell(t, s, m):
    r = NEW["precise"][s].get(t, {}).get("summary", {}).get(m, {})
    if r.get("ap_min") is None:
        return "n/a"
    return f"{f(r['ap_min'])}-{f(r['ap_max'])} ({f(r['prevalence_min'])}-{f(r['prevalence_max'])})"


out = ["All cells: range of the primary metric over evaluable leave-one-group-out folds (A51: >= "
       f"{NEW['min_test_positives']} positives of the label set in the test group), (evaluable of all folds). Precise cut, seed 192. "
       "T1s primary metric: case-weighted AP; T2 tasks: case-weighted AUC.\n",
       "\n## 1. Before/after: headline cells\n"]
for s in SETS:
    out.append(f"\n### {s}\n\n| v1.4.0 task (v1.3.0 task) | Model | v1.3.0 | v1.4.0 | v1.4.0 AP (prevalence) |\n|---|---|---|---|---|")
    for n, o, _ in PAIRS:
        for m in MODELS:
            if m in NEW["precise"][s].get(n, {}).get("summary", {}) or m in OLD["precise"][s].get(o, {}).get("summary", {}):
                out.append(f"| {n} ({o}) | {m} | {cell(OLD, o, s, m)} | {cell(NEW, n, s, m)} | {apcell(n, s, m) if n != 'T1s' else '-'} |")
out.append("\n## 1b. Before/after: secondary tasks (logistic regression, gate1_rule)\n\n| Task | Label set | Model | v1.3.0 | v1.4.0 |\n|---|---|---|---|---|")
for t in SEC:
    for s in SETS:
        for m in ["gate1_rule", "logistic_regression"]:
            out.append(f"| {t} | {s} | {m} | {cell(OLD, t, s, m)} | {cell(NEW, t, s, m)} |")
o = OLD["precise"]["all_case_markets"]["T3"]; n = NEW["precise"]["all_case_markets"]["T3"]
lo, ln = o["summary"]["logistic_regression"], n["summary"]["logistic_regression"]
out.append(f"\nT3 over all matched case markets (A59: the only T3): v1.3.0 {o['n_case_markets']} case vs {o['n_comparison_markets']} twins, LR "
           f"{f(lo['loco_min'])}-{f(lo['loco_max'])} ({lo['n_loco_folds']} of {lo['n_loco_folds_all']}), time split {f(lo['time_split'])}; v1.4.0 "
           f"{n['n_case_markets']} case vs {n['n_comparison_markets']} twins, LR {f(ln['loco_min'])}-{f(ln['loco_max'])} ({ln['n_loco_folds']} of "
           f"{ln['n_loco_folds_all']}), time split {f(ln['time_split'])}.")
out.append("\n## 2. A56 seed spread (seeds 192-196, precise; endpoints of the evaluable-fold range: mean [min-max] over seeds)\n\n"
           "| Task | Label set | Model | seeds | range min | range max |\n|---|---|---|---|---|---|")
for t in list(NEW["headline_tasks"][1:]) + ["T2s_same_side", "T2w_same_side", "T2open_same_side", "T2s", "T2w", "T2open", "T2"]:
    for s in SETS:
        for m, r in NEW["precise"][s][t].get("seed_spread", {}).items():
            out.append(f"| {t} | {s} | {m} | {r['n_seeds']} | {f(r['loco_min_mean'])} [{f(r['loco_min_range'][0])}-{f(r['loco_min_range'][1])}] | "
                       f"{f(r['loco_max_mean'])} [{f(r['loco_max_range'][0])}-{f(r['loco_max_range'][1])}] |")
out.append("\n## 3. A57 shortcut report (precise, seed 192): headline cell, and without each feature\n\n"
           "| Task | Label set | Model | headline | without prior_net_long_win_rate | without share_on_this_ladder_market |\n|---|---|---|---|---|---|")


def sub(r, m):
    if r.get("not_a_model_input"):
        return "= headline (not a model input)"
    x = r["summary"].get(m)
    if not x:
        return "n/a"
    return "none evaluable" if x.get("loco_min") is None else f"{f(x['loco_min'])}-{f(x['loco_max'])} ({x['n_loco_folds']} of {x['n_loco_folds_all']})"


for t in NEW["headline_tasks"]:
    for s in SETS:
        R = NEW["precise"][s][t]
        for m in ["logistic_regression", "gradient_boosting_tuned"]:
            out.append(f"| {t} | {s} | {m} | {cell(NEW, t, s, m)} | {sub(R['a57']['without_prior_net_long_win_rate'], m)} | "
                       f"{sub(R['a57']['without_share_on_this_ladder_market'], m)} |")
out.append("\n## 4. Folds and n+ (v1.4.0, precise, logistic regression)\n")
for s in SETS:
    for t in NEW["headline_tasks"]:
        F = NEW["precise"][s][t]["folds"]
        out.append(f"- {s} {t}: " + "; ".join(f"`{k}` n+={v['n_test_positives']}{'' if v['evaluable'] else ' (not evaluable)'} = "
                                               f"{f(v.get('logistic_regression', {}).get('primary'))}" for k, v in F.items()))
out.append("\n## 5. A55 rows (precise, label_standard)\n")
for t in NEW["headline_tasks"][1:]:
    R = NEW["precise"]["label_standard"][t]
    out.append(f"- {t} ({R['control_design']}): {R['n_rows_eval']} rows, {R['n_pos_eval']} alleged positions, other-side control rows {R['n_other_side_control_rows']}; "
               f"univariate AUC first_price_usdc {R['univariate_auc'].get('first_price_usdc')}, share_on_this_ladder_market {R['univariate_auc'].get('share_on_this_ladder_market')}, "
               f"prior_net_long_win_rate {R['univariate_auc'].get('prior_net_long_win_rate')}")
open(os.path.join(D, "logs", "run13_tables.md"), "w").write("\n".join(out) + "\n")
print("\n".join(out))

"""Writes the dataset card release/README.md (GitHub, Kaggle, Hugging Face; HF YAML header with one config per table) from the
built tables and benchmarks/baselines.json, and a copy at release/docs/README.md. Usage: python3 build/v1/card.py"""
import json, os, sys
import duckdb, numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from schema import TABLES  # noqa

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
REL = os.path.join(D, "release"); DATA = os.path.join(REL, "data")
rp = lambda t: pd.read_parquet(os.path.join(DATA, f"{t}.parquet"))
n = lambda t: duckdb.sql(f"SELECT count(*) FROM read_parquet('{DATA}/{t}*.parquet')").fetchall()[0][0]
cases, claims, wallets, markets = rp("cases"), rp("claims"), rp("wallets"), rp("markets")
hn, tw, pl = rp("hard_negatives"), rp("twin_markets"), rp("placebo_markets")
B = json.load(open(os.path.join(REL, "benchmarks", "baselines.json")))
ls = {s: int(wallets[s].sum()) for s in ["label_strict", "label_standard", "label_broad"]}
lsc = {s: int(wallets[wallets[s]].case_id.nunique()) for s in ls}
exact = markets.groupby("case_id").t_news_precise_precision.agg(lambda s: (s != "day_fallback").any())  # A71: per question group
n_exact = int(exact.sum())
fmt = lambda x: "n/a" if x is None else f"{x:.3f}"
VERSION, LAST_A = "2.1.0", "A79"


HEAD = ["T1s", "T2s_vs_same", "T2w_vs_same", "T2open_vs_same"]  # A55
SECT = [("T2s_same_side", "AUC"), ("T2w_same_side", "AUC"), ("T2open_same_side", "AUC"), ("T2s", "AUC"), ("T2w", "AUC"), ("T2open", "AUC"),
        ("T1", "AP"), ("T2", "AUC")]
MINP = B["min_test_positives"]  # A51
MINN = B["min_test_negatives_a64"]  # A64
A62_MOVED = len(pd.read_csv(os.path.join(D, "logs", "a62_cut_changes.csv")))
SETS3 = ["label_standard", "label_strict", "label_broad"]
MODELS = ["prevalence", "gate1_rule", "account_age_heuristic", "logistic_regression", "gradient_boosting_tuned"]


def rng_(r, key="loco"):
    if not r or r.get(f"{key}_min") is None:
        return "n/a"
    return f"{fmt(r[f'{key}_min'])}-{fmt(r[f'{key}_max'])}"


def cell(task, s, model, res=None, key="summary"):
    """A64 (key="summary") or A51 (key="summary_a51"): range over evaluable folds only, (evaluable of all folds)."""
    r = (res or B["precise"][s][task]).get(key, {}).get(model)
    if not r:
        return "n/a"
    if r.get("loco_min") is None:
        return f"no evaluable fold (0 of {r['n_loco_folds_all']})"
    return f"{rng_(r)} ({r['n_loco_folds']} of {r['n_loco_folds_all']})"


def a57_cell(task, s, model, feat, kind="without"):
    v = B["precise"][s][task].get("a57", {}).get(f"{kind}_{feat}", {})
    if v.get("not_a_model_input"):
        return "= headline (not an input)"
    return cell(task, s, model, res=v) if v else "n/a"


XU = B["excluded_unreliable"]
EC = json.load(open(os.path.join(D, "logs", "econ_positions_compare.json")))  # A34 comparison (build/v1/econ_compare.py)
ec = lambda ms: f"{EC[ms + '/precise']['all']['directional_econ_only_share']:.0%}"
LBL = pd.read_csv(os.path.join(D, "logs", "econ_labelled_prenews.csv"))
n_std_dir = int(LBL[LBL.label_standard.astype(str).str.lower() == "true"].econ_pre.sum())
MAD_TXT = "- In the strict Maduro fold (one positive), results rest on a single wallet; under A51 that fold is not evaluable (its value is still listed in `baselines.json`)."
A35 = json.load(open(os.path.join(D, "logs", "a35_report.json")))["precise"]  # build/v1/a35_report.py
a35l = A35["label_sets"]
_lbr = A35.get("losing_by_role", {})
A35_LOSS_TXT = (f"All {A35['losing_positions']} losing suspected-side positions are labelled-other positions; no alleged position lost." if not _lbr.get("suspected")
                else f"Of the {A35['losing_positions']} losing suspected-side positions, {_lbr.get('labelled_other_position', 0)} are labelled-other positions and **{_lbr['suspected']} are alleged positions** (v2.0: alleged positions can lose; in v1.5.1 none did).")
_ep = rp("episodes"); _lo = _ep[_ep.role == "labelled_other_position"]
_lo_ps = _lo[(_lo.t_news_version == "precise") & (_lo.control_design == "standard")]
LO_STD_ALL, LO_STD_PS = int(_lo.label_standard.sum()), int(_lo_ps.label_standard.sum())
_lost = _lo_ps[_lo_ps.won_post == False]  # noqa: E712
LOST_N, LOST_STD, LOST_BROAD, LOST_STRICT = len(_lost), int(_lost.label_standard.sum()), int(_lost.label_broad.sum()), int(_lost.label_strict.sum())


def _folds(s_, t):
    return {f: v for f, v in B["precise"][s_][t]["folds"].items() if f.startswith("loco:")}


_SPLG = pd.read_csv(os.path.join(REL, "benchmarks", "splits.csv"))[["case_id", "group_id"]]
_DES = {"T2s_vs_same": "age_matched", "T2w_vs_same": "winrate_matched", "T2open_vs_same": "open"}


def n_controls(s_, t):
    """Same-side control rows (A44 dedup) in the cases of each group that hold both classes, i.e. the rows the case-weighted AUC uses."""
    e = _ep[(_ep.t_news_version == "precise") & (_ep.control_design == _DES[t]) & _ep.t_news_reliable].merge(_SPLG, on="case_id")
    sus = e[(e.role == "suspected") & e[s_]]
    c = e[(e.role == "control_same_side") & e.control_of.isin(set(sus.episode_id))].drop_duplicates(["case_id", "condition_id", "asset_id", "wallet"])
    both = set(sus.case_id) & set(c.case_id)
    return c[c.case_id.isin(both)].groupby("group_id").size().to_dict()


def npos_line(s_, t):
    """A64: n+ and n- counted in the fold's cases that hold both classes (n- = control rows after the A44 dedup)."""
    F = _folds(s_, t)
    return (f"- {t}, {s_}: " + "; ".join(f"`{f[5:]}` n+={v['n_pos_both_classes']}, n-={v['n_neg_both_classes']}"
                                         + ("" if v["evaluable"] else (" (A51 only)" if v["evaluable_a51"] else " (not evaluable)")) for f, v in F.items())
            + f" ({sum(v['evaluable'] for v in F.values())} A64-evaluable, {sum(v['evaluable_a51'] for v in F.values())} A51-evaluable)")


def a63_missing():
    """v1.5.1 (doc fix (a) under A65): NULL counts of prior_net_long_win_rate_excl_case on label_standard alleged precise episodes
    (age_matched design, the T2s_vs_same rows; t_news_reliable), per A37 group, and on their same-side controls."""
    e = _ep[(_ep.t_news_version == "precise") & (_ep.control_design == "age_matched") & _ep.t_news_reliable].merge(_SPLG, on="case_id", how="left")
    p = e[(e.role == "suspected") & e.label_standard & e.is_alleged_position]
    c_all = e[e.role == "control_same_side"]
    c = c_all[c_all.control_of.isin(set(p.episode_id))]
    old_ = p.prior_net_long_win_rate.notna(); new_ = p.prior_net_long_win_rate_excl_case.notna()
    by = p.groupby("group_id").prior_net_long_win_rate_excl_case.agg(n="size", n_null=lambda x: int(x.isna().sum()))
    byc = c.groupby("group_id").prior_net_long_win_rate_excl_case.agg(nc="size", nc_null=lambda x: int(x.isna().sum()))
    return dict(n=len(p), n_null=int((~new_).sum()), n_hist=int(old_.sum()), n_lost=int((old_ & ~new_).sum()), n_nonnull=int(new_.sum()),
                n_no_hist=int((~old_).sum()), nc=len(c), nca=len(c_all), nca_nonnull=int(c_all.prior_net_long_win_rate_excl_case.notna().sum()), nc_nonnull=int(c.prior_net_long_win_rate_excl_case.notna().sum()),
                by=by.join(byc, how="left").fillna(0).astype(int).sort_values("n", ascending=False),
                by_case=p.groupby("case_id").prior_net_long_win_rate_excl_case.agg(n="size", n_null=lambda x: int(x.isna().sum())))


A63M = a63_missing()
_U = B["precise"]["label_standard"]["T2s_vs_same"].get("univariate_auc", {})
_bc = A63M["by_case"]
_allnull = [f"`{k}` {r.n_null}/{r.n}" for k, r in _bc.sort_values("n", ascending=False).iterrows() if r.n_null == r.n and r.n >= 5]
A63_TXT = (f"**A63 missingness (read before using `prior_net_long_win_rate_excl_case`).** Of the {A63M['n']} `label_standard` alleged precise episodes "
           f"(T2s_vs_same rows, reliable cuts), **{A63M['n_null']} ({A63M['n_null'] / A63M['n']:.1%}) have `NULL` `prior_net_long_win_rate_excl_case`**: "
           f"{A63M['n_no_hist']} had no prior net-long history at all, and {A63M['n_lost']} of the {A63M['n_hist']} with prior history lose all of it once PMITC case "
           f"markets are excluded. Only {A63M['n_nonnull']} positives ({A63M['n_nonnull'] / A63M['n']:.1%}) have a value, against {A63M['nca_nonnull']:,} of {A63M['nca']:,} "
           f"({A63M['nca_nonnull'] / A63M['nca']:.1%}) same-side control rows of the age-matched design ({A63M['nc_nonnull']:,} of {A63M['nc']:,}, "
           f"{A63M['nc_nonnull'] / A63M['nc']:.1%}, among the controls of these {A63M['n']} positives). Cases whose positives are all `NULL`: {', '.join(_allnull)}. "
           f"Per benchmark fold (A37 group; positives `NULL`/all; their same-side control rows `NULL`/all, before the A44 dedup): "
           + "; ".join(f"`{g}` {r.n_null}/{r.n}, {r.nc_null}/{r.nc}" for g, r in A63M["by"].iterrows())
           + f". The univariate AUC in `baselines.json` (`univariate_auc`, {_U.get('prior_net_long_win_rate_excl_case', 'n/a')} in T2s_vs_same) is computed on non-null rows only, "
           f"i.e. on {A63M['n_nonnull']} positives; `logistic_regression` median-imputes the missing values and `gradient_boosting_tuned` routes them to a learned "
           f"missing-value branch, so in both models a missing value is itself informative and its rate differs between classes. Treat this feature as mostly missing for positives.")
BENCH_MD = os.path.join(REL, "benchmarks", "README.md")
_bm = open(BENCH_MD).read()
_M0, _M1 = "<!-- A63-missingness:start (written by build/v1/card.py) -->", "<!-- A63-missingness:end -->"
_blk = f"{_M0}\n{A63_TXT}\n{_M1}"
if _M0 in _bm:
    _bm = _bm.split(_M0)[0] + _blk + _bm.split(_M1, 1)[1]
else:
    _anchor = "**No time split for the alleged-position tasks (A54):**"
    assert _anchor in _bm
    _bm = _bm.replace(_anchor, _blk + "\n\n" + _anchor, 1)
open(BENCH_MD, "w").write(_bm)
NPOS = "\n".join(npos_line(s_, t) for t in HEAD for s_ in SETS3)
EVAL_GROUPS = sorted({f[5:] for s_ in SETS3 for t in HEAD for f, v in _folds(s_, t).items() if v["evaluable"]})
_SPL = pd.read_csv(os.path.join(REL, "benchmarks", "splits.csv"))
_std_npos = {f: v["n_test_positives"] for f, v in _folds("label_standard", "T2s_vs_same").items()}
BIG_G = max(_std_npos, key=_std_npos.get); BIG_N = _std_npos[BIG_G]; BIG_G = BIG_G[5:]
STD_POS = B["precise"]["label_standard"]["T2s_vs_same"]["n_pos_eval"]
BIG_CASES = sorted(_SPL[_SPL.group_id == BIG_G].case_id); BIG_DATE = _SPL[_SPL.group_id == BIG_G].group_first_claim_date.iloc[0]
TWO_GROUPS = sorted({f[5:] for t in HEAD for f, v in _folds("label_strict", t).items() if v["evaluable"]})  # the only evaluable strict folds
TWO_N = sum(_std_npos.get("loco:" + g, 0) for g in TWO_GROUPS)
_SMALL = {g: n for g, n in ((f[5:], v["n_test_positives"]) for f, v in _folds("label_standard", "T2s_vs_same").items() if v["evaluable_a51"]) if g not in TWO_GROUPS}
_NC_S = n_controls("label_standard", "T2s_vs_same"); _NC_W = n_controls("label_standard", "T2w_vs_same")
ea = claims[claims.claim_timing == "ex_ante"]; eaw = ea[ea.alleged_side_won.notna()]
ea_full = eaw[eaw.claim_day_contains_resolution == False]  # noqa: E712  (A49)
TW_CM = int(tw[tw.twin_id.notna()].case_condition_id.nunique())
TW53 = tw[(tw.category_source == "gamma_tag_map_A53") & tw.twin_id.notna()]
head_rows = []
for task in HEAD:
    metric = "AP" if task == "T1s" else "AUC"
    for model in MODELS:
        if any(model in B["precise"][s_][task]["summary"] for s_ in SETS3):
            r = B["precise"]["label_standard"][task]["summary"].get(model, {})
            ap = f"{rng_(r, 'ap')} (prev. {rng_(r, 'prevalence')})" if task != "T1s" and r.get("ap_min") is not None else ""
            head_rows.append(f"| {task} | {metric} | {model} | {cell(task, 'label_standard', model)} | {cell(task, 'label_standard', model, key='summary_a51')} | "
                             f"{a57_cell(task, 'label_standard', model, 'prior_net_long_win_rate_excl_case')} | "
                             f"{a57_cell(task, 'label_standard', model, 'old_prior_net_long_win_rate', kind='with') if task != 'T1s' else '= headline (not an input)'} | "
                             f"{a57_cell(task, 'label_standard', model, 'share_on_this_ladder_market')} | {a57_cell(task, 'label_standard', model, 'ladder_rank')} | {ap} | {cell(task, 'label_strict', model)} | {cell(task, 'label_broad', model)} |")
seed_rows = []
for task in HEAD[1:] + ["T2s_same_side", "T2s"]:
    for model in ["logistic_regression", "gate1_rule", "account_age_heuristic"]:
        sp = B["precise"]["label_standard"][task].get("seed_spread", {}).get(model)
        if sp:
            seed_rows.append(f"| {task} | {model} | {sp['loco_min_mean']:.3f} [{sp['loco_min_range'][0]:.3f}, {sp['loco_min_range'][1]:.3f}] | "
                             f"{sp['loco_max_mean']:.3f} [{sp['loco_max_range'][0]:.3f}, {sp['loco_max_range'][1]:.3f}] | {sp['n_seeds']} |")
sec_rows = []
for task, metric in SECT:
    for model in ["gate1_rule", "account_age_heuristic", "logistic_regression"]:
        if model in B["precise"]["label_standard"][task]["summary"]:
            sec_rows.append(f"| {task} | {metric} | {model} | " + " | ".join(cell(task, s_, model) for s_ in SETS3) + " |")
T3A = B["precise"]["all_case_markets"]["T3"]
yaml_cfg = []
for t in TABLES:
    files = "data/fills_part*.parquet" if t == "fills" else f"data/{t}.parquet"
    yaml_cfg.append(f"- config_name: {t}\n  data_files: \"{files}\"" + ("\n  default: true" if t == "cases" else ""))
# ---------------- v2.0 (A66-A70)
sys.path.insert(0, os.path.join(D, "build", "v2"))
import card_v2  # noqa: E402
V2 = card_v2.sections(D, REL)
_lb = wallets[wallets.label_broad].groupby("case_id").size().sort_values(ascending=False)
TOP2 = int(_lb.head(2).sum())
_nt = tw[tw.twin_id.isna()]
NOTWIN = ", ".join(f"{k} {v}" for k, v in _nt.relaxation.value_counts().items())
_mk_new = markets[markets.found_via == "v2_market_map"] if "found_via" in markets.columns else markets.iloc[0:0]
_tape_end = pd.Timestamp("2026-04-28 11:00:40", tz="UTC")
_post = _mk_new[(_mk_new.resolved_utc.fillna(_mk_new.deadline_utc) > _tape_end)] if len(_mk_new) else _mk_new
A53GAP = int(_post.condition_id.isin(set(_nt.case_condition_id)).sum()) if len(_post) else 0
_bp = B["precise"]["label_standard"]
P2_ROWS = "\n".join(f"| {t}_restricted | {cell(t + '_restricted', 'label_standard', 'logistic_regression')} | {cell(t, 'label_standard', 'logistic_regression')} | {_bp[t + '_restricted'].get('a52', {}).get('kept', 'n/a')} of {_bp[t + '_restricted'].get('a52', {}).get('episodes_in_label_set', 'n/a')} |"
                     for t in HEAD[1:] if t + "_restricted" in _bp)
_T3P = B["precise"]["all_case_markets"]
P3B = _T3P.get("P3_market_type_flag", {})
P3_TXT = (f"T3 market-type check (A70 P3): the same procedure separates twins from placebo markets with logistic regression up to {fmt(P3B.get('twin_vs_placebo_lr_loco_max'))} "
          f"(case vs twin up to {fmt(P3B.get('case_vs_twin_lr_loco_max'))}; case vs placebo {cell('T3', '', 'logistic_regression', res=_T3P['T3_case_vs_placebo_P3']) if 'T3_case_vs_placebo_P3' in _T3P else 'n/a'}); "
          + ("**twin vs placebo reaches within 0.05 of case vs twin, so T3 largely measures market type, not informed flow.**" if P3B.get("flag") else "twin vs placebo stays more than 0.05 below case vs twin.")) if P3B else ""
guide = "\n".join(f"| `{t}` | {n(t if t != 'fills' else 'fills_part'):,} | {TABLES[t]['desc']} |" for t in TABLES)
grade = cases.case_grade.value_counts().sort_index().to_dict(); outc = cases.investigation_outcome.value_counts().to_dict()
card = f"""---
license: cc-by-4.0
pretty_name: "PMITC: Prediction-Market Informed-Trading Casebook"
language: [en]
tags: [prediction-markets, polymarket, kalshi, market-integrity, anomaly-detection, tabular, finance]
task_categories: [tabular-classification]
size_categories: [10M<n<100M]
configs:
{chr(10).join(yaml_cfg)}
---

# PMITC v{VERSION}: Prediction-Market Informed-Trading Casebook

PMITC is a source-traced register of **publicly documented, suspected** informed trading on prediction markets (Polymarket and Kalshi): {len(cases)} cases and {len(claims)} claims from courts, regulators, platforms, researchers, journalists and on-chain analysts, each graded E1 (adjudicated) to E6 (rule-based screen), joined to the trades. For every case market it ships every fill, every buyer before the news, matched controls, hard negatives, same-category "twin" markets and placebo markets where nobody can know the outcome early, so that detection methods can be trained and tested honestly. **Every label is an allegation by a named source ("flagged by <source>"), not a finding.** No table contains a personal name.

![Cases on a timeline by evidence grade](docs/cases_timeline.png)

> **Read first.** (1) Labels are allegations; only E1 is adjudicated, and E1 is mostly Kalshi discipline without public wallets. (2) Positives are few and clustered: {ls['label_strict']} wallets in `label_strict`, {ls['label_broad']} in `label_broad`, and two cases hold {TOP2} of the {ls['label_broad']} broad positives. (3) The collection over-represents fresh wallets making large, cheap, well-timed bets on viral markets; do not estimate prevalence from it.

## Quick start

```python
import pandas as pd; positions = pd.read_parquet("data/positions.parquet", filters=[("t_news_version", "==", "precise"), ("t_news_reliable", "==", True)])  # A29 default
from datasets import load_dataset; wallets = load_dataset("ibrhmyi/pmit", "wallets", split="train")   # Hugging Face
print(positions.groupby("market_set").label_strict.sum(), wallets.num_rows)
```

Notebooks: `notebooks/01_quickstart.ipynb` (load, join, plot), `02_case_study.ipynb` (the Maduro market: price path, the wallet's buys, matched controls), `03_benchmarks.ipynb`. Requirements: `requirements.txt` (pinned); rebuilding from scratch takes about 7 hours and 45 GB of disk (`docs/REBUILD.md`).

## Tables

| Table | Rows | One row is |
|---|---|---|
{guide}

Every column has a type, unit, allowed values, source and leakage note in `docs/CODEBOOK.md`. Parquet for all tables; CSV for tables under 50 MB. Keys: every table has a declared primary key; ids are stable (`case_id`, `claim_id`, `condition_id`, `asset_id`, `wallet`, `episode_id`). Timestamps are UTC; amounts carry units in their names (`_usdc`, `_shares`, `_price_usdc`, `_unix`, `_days`, `_hours`).

## Label sets (PROTOCOL A20)

| Set | Definition | Wallets | Cases |
|---|---|---|---|
| `label_standard` (main training label) | trade-confirmed, informed trading, case grade E1-E4 (includes cluster members linked by money flows) | {ls['label_standard']} | {lsc['label_standard']} |
| `label_strict` (evaluation only) | label_standard, linked to an E1-E3 claim or named by address or resolved handle in an E4 claim, with a buy before the precise news time | {ls['label_strict']} | {lsc['label_strict']} |
| `label_broad` | trade-confirmed, informed trading, case grade E1-E5 (= `is_documented`) | {ls['label_broad']} | {lsc['label_broad']} |

**`label_standard` is the main training label; `label_strict` is evaluation-only** (models are trained on `label_standard` and scored on strict positives, A26). `label_strict` also needs a buy before the market's precise news time; {int(wallets.strict_no_prenews.sum())} wallet(s) meet the rest of the rule without one (`strict_no_prenews`). Other label columns are kept separate and never merged: `hard_negative` (A21: {len(hn):,} rows; look-alike losers, look-alike winners in placebo markets, cleared cases), `coordinated_rule_fired` (rule output; about 1/3 expected by chance; may include copy-traders; not an allegation), `gate1`/`gate2a`/`gate2b` (frozen screens), `acdc_class` (reconstruction, not a label), `inca_flag` (published rule only; broader than Inca's list), `is_control`, `is_placebo_market`, `is_twin_market`.

**Positives are alleged positions (A35).** A wallet's alleged positions are the (market, side) pairs its own claims, or its cluster's claims, describe (`claim_positions`, mapped from claim text and market questions only; A35.1, A48). Of {A35['suspected_side_positions']} pre-news positions of labelled wallets in their own cases (precise cut), {A35['alleged_positions']} are alleged; the other {A35['labelled_other_positions']} are `role = labelled_other_position` in `episodes` and are not positives. {A35_LOSS_TXT} On alleged positions: `label_strict` {a35l['label_strict']['alleged_positions']} positions from {a35l['label_strict']['wallets_with_alleged_position']} wallets in {a35l['label_strict']['cases_with_alleged_position']} cases, `label_standard` {a35l['label_standard']['alleged_positions']} from {a35l['label_standard']['wallets_with_alleged_position']} wallets in {a35l['label_standard']['cases_with_alleged_position']} cases, `label_broad` {a35l['label_broad']['alleged_positions']} from {a35l['label_broad']['wallets_with_alleged_position']} wallets in {a35l['label_broad']['cases_with_alleged_position']} cases. {A35['dropouts']['wallets']} labelled wallets drop out ({A35['dropouts']['by_reason'].get('no_linked_or_cluster_claim_names_market_or_side', 0)} because no claim names a market or side, e.g. all of `kpmg-earnings-2025-26` and `world-cup-2026-06`; {A35['dropouts']['by_reason'].get('alleged_market_or_side_not_held_before_cut', 0)} because they held no alleged market and side before the cut; `logs/a35_dropouts.csv`). The wallet-level version (any position of a labelled wallet) is reported as secondary (`baselines.json`, `wallet_level`). **The benchmark target is `label_<set> & is_alleged_position`, not `label_<set>` alone:** the `label_*` columns are also true on `role = labelled_other_position` rows ({LO_STD_ALL:,} rows for `label_standard` in `episodes` over both news-time versions and the four control designs; {LO_STD_PS} in the precise, standard-design rows, including {LOST_STD} of the {LOST_N} losing positions; all {LOST_N} are `label_broad`).

## News times

Every time-dependent table exists for two cut times (`t_news_version`): `day` and `precise`. Cuts are **per market** (A25): a Gamma scheduled start (matches, earnings releases), a market deadline inside a coarse case date, or else the case time; the case-level `t_news_utc` (00:00 UTC of the earliest documented day) and `t_news_precise_utc` (a sourced minute- or hour-level time, A10, inside the coarse date, A18) are kept. {n_exact} of {markets.case_id.nunique()} market-bearing cases have an exact time; the rest fall back to the day. A scheduled start is used only if it is before the market's close (A30). Since v1.5.0 a coarse case date never sets the day cut of a market with a sourced exact time: the day cut is the day of the precise cut (A61; it moved the 26 Gemini 3 markets from 2025-11-01 to 2025-11-18). Every pending exact time that sets a reliable cut was checked against the cited source and at least one independent source (A62, `logs/event_time_verification.csv`, read as search-result text); where the fact a market resolves on was reported earlier, the cut moved earlier ({A62_MOVED} market rows), and `markets.t_news_precise_verified` and `t_news_verification_id` record the verdict. In v2.1.0 the day-fallback cases were re-sourced per market question group under the same two-source rule (A71, `build/v2_1/a_times/`), and every unreliable cut was re-audited (A72, `build/v2_1/b_cuts/`): a verified market-specific time has `t_news_market_method = verified_market_time`, and every cut still unreliable has one logged reason; changed cuts are in `build/v2_1/report/cut_changes_v21.csv`.

**`t_news_reliable` (A29, A29.1).** A market whose cut came from the deadline rule (a coarse case date and nothing better for that market) has no trustworthy cut: `t_news_reliable = false` (the deadline time is kept as `markets.t_news_deadline_rule_utc`). Sourced exact times and checked scheduled starts are reliable; markets that fall back to the case date keep `true` (their cut is the start of the documented period, earlier than the news). **Default analyses and every benchmark use `t_news_reliable = true` only.** This removes {XU['n_markets']} of {XU['n_markets_total']} markets: whole cases {", ".join(f"`{c}`" for c in XU['cases_fully_removed'])}{("; part of " + ", ".join(f"`{c}`" for c in XU['cases_partly_removed'])) if XU['cases_partly_removed'] else "; no case is removed only in part"}. Of the documented wallets with a pre-news position it keeps {XU['positives']['label_strict']['kept']} of {XU['positives']['label_strict']['with_prenews_position']} strict, {XU['positives']['label_standard']['kept']} of {XU['positives']['label_standard']['with_prenews_position']} standard and {XU['positives']['label_broad']['kept']} of {XU['positives']['label_broad']['with_prenews_position']} broad.

## Benchmarks (PROTOCOL A23, A26, A27, A29, A32-A35, A37, A51, A54-A57, A59, A63, A64; `benchmarks/`)

Leave-one-group-out over connected case groups (A37) with at least 3 `label_standard` wallets. Positives are alleged positions (A35): the target is `label_<set> & is_alleged_position`. Only `t_news_reliable = true` markets (A29) and directional pre-news positions in the economic view (A34). Precise news times; controls from seed 192 (A56); models train on `label_standard` (`label_broad` for its own column) and the `label_strict` column scores the same models on strict positives. A fold counts only if its test group holds at least {MINP} positives **and** at least {MINN} control rows (after the A44 dedup), both counted in the test cases that hold both classes (A64; before v1.5.0, A51 counted positives only); every cell is the range over evaluable folds, "(evaluable of all folds)", because no label set has 6 evaluable folds (A32). The A51 range is shown next to the A64 range; folds below either threshold are listed with their values in `baselines.json` (`below_threshold_folds_a64`). The T2 tasks use `prior_net_long_win_rate_excl_case` (A63: the prior win rate with every PMITC case market removed from the history; a feature may not use outcomes of labelled markets) instead of `prior_net_long_win_rate`. There is no time split for these tasks (A54).

{A63_TXT}

**Two groups carry every headline result: {" and ".join(f"`{g}`" for g in TWO_GROUPS)} hold {TWO_N} of the {STD_POS} `label_standard` alleged positives ({BIG_N} in `{BIG_G}` alone: {", ".join(f"`{c}`" for c in BIG_CASES)}) and are the only evaluable `label_strict` folds, while the other A51-evaluable `label_standard` folds ({", ".join(f"`{g}` n+={n}" for g, n in _SMALL.items())}) had {" and ".join(str(_NC_S.get(g, 0)) for g in _SMALL)} same-side controls respectively in T2s_vs_same and {" and ".join(str(_NC_W.get(g, 0)) for g in _SMALL)} in T2w_vs_same (A64 excludes folds with fewer than {MINN}), so these numbers are not evidence of a general detector.**

**Headline tasks.** **T1s** ranks pre-news buyers within the size band of the market's positives (A27). **T2s_vs_same, T2w_vs_same, T2open_vs_same** (A55) compare alleged positions with *same-side* controls only (age-matched, win-rate-matched and open designs); other-side controls are excluded because their price separates them from alleged positions almost perfectly. The A57 columns repeat each `label_standard` cell without a shortcut feature, and with the old `prior_net_long_win_rate` in place of the A63 feature; `share_on_this_ladder_market` is not a model input of any task (it is 1 for every control by construction), and T1s uses neither feature.

| Task | Metric | Model | label_standard (A64) | label_standard (A51) | without prior_net_long_win_rate_excl_case (A57) | with old prior_net_long_win_rate (A63) | without share_on_this_ladder_market (A57) | without ladder_rank (A70 P3) | AP (prevalence), label_standard | label_strict (eval only) | label_broad |
|---|---|---|---|---|---|---|---|---|---|---|---|
{chr(10).join(head_rows)}

n+ and n- per fold (alleged positives and control rows, or for T1s other candidates, in the fold's cases that hold both classes, which the case-weighted metric uses; A64 needs at least {MINP} of each):
{NPOS}

**Seed spread (A56; controls drawn with seeds 192-196; precise, `label_standard`).** Mean [min, max] over the seeds of the lower and upper ends of each cell's range:

| Task | Model | Range low end | Range high end | Seeds |
|---|---|---|---|---|
{chr(10).join(seed_rows)}

**Secondary tasks** (no gradient boosting): the A52 tasks (alleged episodes with a same-side control, compared with same-side and other-side controls), the A27/A33 tasks on all alleged episodes, T1 and T2.

| Task | Metric | Model | label_standard | label_strict | label_broad |
|---|---|---|---|---|---|
{chr(10).join(sec_rows)}

**P2 (A70, secondary): headline tasks restricted to alleged episodes with at least one same-side control** (logistic regression, `label_standard`, A64 ranges):

| Task | Restricted (A64) | Headline (A64) | Alleged episodes kept |
|---|---|---|---|
{P2_ROWS}

{P3_TXT}

T3 (case vs twin markets) is reported only over all matched case markets (A59): {T3A['n_case_markets']} case markets vs {T3A['n_comparison_markets']} twins, logistic regression {cell('T3', '', 'logistic_regression', res=T3A)}, time split {fmt(T3A['summary']['logistic_regression']['time_split'])}. T3b is dropped. Full per-fold results, the leakage lists and known shortcuts are in `benchmarks/README.md` and `benchmarks/baselines.json`.

## Coverage

- Cases by grade: {", ".join(f"{k} {v}" for k, v in grade.items())}. Investigation outcome: {", ".join(f"{k} {v}" for k, v in outc.items())}.
- Claims: {len(claims)} ({int((claims.verified == 'true').sum())} verified by reading the source page, {int((claims.verified == 'pending').sum())} pending).
- Twin markets: {int(tw.twin_id.notna().sum()):,} for {TW_CM} case markets ({int((~markets.ever_traded).sum())} of {len(markets)} case-market rows never traded, `markets.ever_traded`; A46: chosen from the full Polymarket-v1 catalog with the A38 question-type and subject rules; plus A53: {len(TW53)} twins for {TW53.case_condition_id.nunique()} case markets after the tape end, categories from the Gamma tag map `data/gamma_tag_map.csv`, fills from the Data API; case-market rows without a twin, by reason: {NOTWIN}; A58 checked the zero-volume rows against the dated snapshot; v2.0 (note to A66): twins for the new case markets were selected incrementally with every v1 twin kept, 9 v1 twins that are now case markets were removed, and {A53GAP} post-tape new case-market rows have no twin because the dated Gamma closed-events snapshot A53 needs was not available); placebo markets: {int(pl.placebo_id.notna().sum()):,}.
- Claim timing (A42, A49): {len(ea)} claims were published before their alleged market resolved (`ex_ante`); the alleged side won in {int((eaw.alleged_side_won == True).sum())} of {len(eaw)}. Only {len(ea_full)} of them are dated a full day before the resolution ({int((ea_full.alleged_side_won == True).sum())} won); the others are dated on the resolution day (`claim_day_contains_resolution`). The March 31 ceasefire flag (CL0031) is the clearest ex-ante claim, and its market resolved No.
- Trades: Polymarket-v1 (Hugging Face, 746 M fills to 2026-04-28) and the Polymarket Data API v2 after that. Kalshi: public market-level trades only (`kalshi_market_minutes`), no accounts or trader identifiers (A68).

{V2["coverage"]}

{V2["sources"]}

{V2["venues"]}

{V2["conduct"]}

## Limitations

- Labels are allegations by sources; grades say how strong the source is, not whether trading was informed.
- Selection bias (PROTOCOL 8): what was noticed and published. Ordinary-looking informed trading is missing.
- Few, clustered positives; results on 1-6 test cases are noisy. Report per case and case-weighted.
- Cluster members (`label_standard`) are linked by money flows, not flagged one by one.
- The money graph is not built (no archive Polygon RPC); funding features are empty.
- {int((claims.verified == "pending").sum())} claims are pending (pages blocked or unread); the blind second-extractor check (A4) is pending.
- Rule outputs (coordinated-buyer rule, Gate 1, ACDC, Inca) are screens with known false-positive rates, not labels.
{MAD_TXT}
- Under A51 (v1.4.0) a fold counted with at least {MINP} positives whatever its number of controls; in T2s_vs_same and T2w_vs_same the {" and ".join(f"`{g}`" for g in _SMALL if _NC_S.get(g, 0) < MINN)} fold(s) hold only {", ".join(str(_NC_S.get(g, 0)) for g in _SMALL if _NC_S.get(g, 0) < MINN)} same-side control(s). A64 (v1.5.0) drops folds with fewer than {MINN} controls from the ranges; their values are still listed (`below_threshold_folds_a64`).
- Positions are economic and net of full sets (A34-A34.2): a SELL of a token the wallet did not hold is read as a BUY of the other token, and a held Yes + No pair counts as no direction. The raw fills are unchanged and the raw view stays comparable (`raw_view_prenews_buy`, `econ_inferred_buy_usdc_pre`). Merges cannot be inferred from fills, so some full sets come from buys of both tokens. In this view {n_std_dir} of {ls['label_standard']} `label_standard` wallets have a directional pre-news position in their case. The share of directional pre-news positions that exist only in the economic view is {ec('case')} in case markets, {ec('twin')} in twins and {ec('placebo')} in placebos (precise cut; the same for non-market-makers): the re-reading is market mechanics, not a case-market signal.
- `is_market_maker` is a reporting flag with a simple rule (both tokens traded in most active minutes); it also flags some large one-way buyers (see the run-11 report).

{V2["placeholders"]}

{V2["limits"]}

## Ethics, data protection and removal

No personal names; no identity work; market titles naming listed people are withheld. Pseudonymous addresses can be personal data: see `docs/DATA_PROTECTION.md` (lawful basis, minimisation, retention, rights). To submit a case, correct a row or request removal, see `CONTRIBUTING.md`. A subject's reply is recorded in `claims.right_of_reply`. How claims were extracted (an AI model under a written protocol) and the blind-check status: `docs/EXTRACTION.md`.

## Licence

CC-BY-4.0 for PMITC tables and docs; MIT for code. Polymarket-v1 (TimeSeventeen, CC-BY-4.0) for `source = hf_polymarket_v1` fills. Upstream licences: `docs/LICENSES_UPSTREAM.md`.

## How to cite

> Yildiz, I. (2026). *Prediction-Market Informed-Trading Casebook (PMITC)*, version {VERSION} [dataset]. Protocol v1.0 with amendments A1 to {LAST_A}. https://github.com/ibrhmyi/insider

See `docs/CITATION.cff`. Please also cite Polymarket-v1 for the fills.
"""
open(os.path.join(REL, "README.md"), "w").write(card)
open(os.path.join(REL, "docs", "README.md"), "w").write(card.split("---\n", 2)[2].lstrip().replace("](docs/", "]("))
print("card written")

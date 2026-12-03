"""PMITC v2.0.0 benchmark tasks. v2.0.0 (A70): P2 T2*_vs_same_restricted (secondary), P3 A57 without ladder_rank, wallet-level headline T2
(mapping effect), T3 case-vs-placebo and twin-vs-placebo with the market-type flag. v1.5.0: A63 the T2 history input is prior_net_long_win_rate_excl_case (case markets
removed; the old feature is an A57 column); A64 a fold is evaluable only with >= 5 positives and >= 5 control rows in the cases holding
both classes (summary_a51 keeps the A51 ranges). v1.4.0: A55 headline T2 = alleged positions vs same-side controls only (T2s_vs_same, T2w_vs_same,
T2open_vs_same; AUC, AP next to prevalence); A56 seed spread (seeds 192-196, precise); A57 shortcut report; A59 T3 only over all case markets.
Earlier: v1.3.0 (PROTOCOL A15, A23, A26, A27, A29, A32, A33, A34, A35, A37, A44, A51, A52, A54).
v1.3.0: A51 a fold is evaluable only with >= 5 positives of its label set in the test part; every fold is reported with n+, summaries use
evaluable folds only. A52 headline T2 tasks (T2s_same_side, T2w_same_side, T2open_same_side) keep only alleged episodes with >= 1 same-side
control; T2s, T2w, T2open (all alleged episodes) are secondary. A54 no time split for the alleged-position (A35) tasks; kept for wallet_level.
A34-A34.2: positions are in the economic view, net of full sets; T1 candidates are directional pre-news positions. Runs on the released files only (../data).
  python3 pmitc_bench.py [--data ../data] [--out baselines.json] [--quick]
Folds: leave-one-case-out over cases with >= 3 label_standard wallets in the task's rows, plus the A15 time split (splits.csv).
Label sets: label_strict, label_standard, label_broad (A20). A26: models train on label_standard (label_broad for the broad run); label_strict is
evaluation-only. Documented wallets outside the evaluated set are dropped from evaluation (and outside the training set from training).
Headline tasks (A27, A33): T1s (rank within the positives' size band), T2s (controls also matched on account-age band), T2w (account-age and
prior win-rate bands), T2-open (Orca/Inca wallets may be controls). A29: every task uses only rows with t_news_reliable = true.
A32: a task / label set with fewer than 6 leave-one-case-out folds is reported per fold with min and max only (no mean, SD or headline number).
Secondary: T1, T2 (logistic regression and baselines only), T3 (case vs twin), T3b (case vs placebo; market-type sensitive).
Baselines: prevalence, Gate 1 rule, account-age heuristic, logistic regression; gradient boosting with case-grouped tuning (precise only).
Seed 192.
"""
import argparse, itertools, json, os, warnings
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")
SEED = 192
SETS = ["label_strict", "label_standard", "label_broad"]
GRID = [dict(max_depth=d, learning_rate=lr, max_iter=it, l2_regularization=l2) for d, lr, it, l2 in itertools.product([3, None], [0.05, 0.1], [100, 300], [0.0, 1.0])]
T1_FEATURES = ["log_buy_usdc_pre", "vwap_price_usdc_pre", "first_buy_price_usdc", "max_buy_price_usdc", "log_n_buy_fills_pre", "taker_share_pre",
               "log_account_age_days", "log_market_usdc_pre", "f2_share", "log_n_lifetime_markets", "f5_conviction_ratio", "f6_hours_median_buy_to_tnews",
               "gate1_score", "gate2a_int", "sell_share_pre", "hours_first_buy_to_cut", "hours_last_buy_to_cut"]
T2_FEATURES = ["account_age_days_at_first_buy", "n_prior_markets", "prior_net_long_win_rate_excl_case", "first_price_usdc", "vwap_price_usdc", "max_price_paid_usdc",
               "n_buy_fills", "median_fill_usdc", "fill_size_cv_ratio", "taker_share", "hour_of_day_first_buy", "pre_buy_usdc", "signal_a_rebuy_1_5x",
               "size_price_slope_usdc", "hours_last_buy_to_tnews", "ladder_rank", "hours_first_buy_to_tnews"]
T3_FEATURES = ["log_usdc_48h", "log_usdc_24h", "log_usdc_1h", "usdc_share_last_6h", "log_n_wallets_48h", "new_wallet_share_48h", "price_change_24h",
               "price_change_6h", "price_change_1h", "abs_max_minute_move_24h", "taker_buy_share_24h", "log_n_buyers", "top10_buy_share",
               "fresh_buyer_share", "gate1_rate", "longshot_buy_share"]
LEAKAGE = dict(
    T1=["is_documented", "doc_grade", "label_*", "hard_negative*", "coordinated_rule_fired", "triggering_suspect", "placebo_rate", "is_control", "is_placebo_market",
        "is_twin_market", "gate1 (a label)", "gate2b and is_shortest_sufficient (use the resolution)", "every _post column", "ids", "absolute times (t_cut_unix,"
        " first_buy_unix, last_buy_unix) except as differences to the cut", "source_pre", "vol_to_day_usdc (includes the rest of the cut's day)"],
    T2=["share_on_this_ladder_market (construction artifact: controls are drawn one market at a time, so it is 1 for them; AUC 0.97 alone)", "role", "episode_id",
        "control_of", "wallet", "label_*", "case_share_of_lifetime_volume (lifetime denominator)", "is_shortest_sufficient",
        "n_follower_wallets_60m / follower_buy_usdc_60m (window can pass t_news)", "every _post column", "the empty funding columns"],
    T3=["market_set / is_placebo_market / is_twin_market (the label)", "any minute at or after the cut", "_post columns", "placebo_category, category_refined",
        "resolution, outcome and volume fields (total volume includes post-cut trading)", "question / slug text"])
SHORTCUTS = {
    "T2.share_on_this_ladder_market": "controls are sampled one market at a time, so the value is always 1 for a control (excluded)",
    "T2.hours_first_buy_to_tnews": "controls are matched on first-buy time within 24-72 h, so this cannot separate classes much (kept; check its univariate AUC)",
    "T3b.*": "placebo markets are crypto-price and weather markets: volume shape, price path and buyer mix differ by market type, not by informed trading",
    'T1.log_buy_usdc_pre / log_market_usdc_pre / log_n_buy_fills_pre': 'selection by the sources, not construction: sources flag large bets, so pre-cut size alone ranks positives highly (univariate AUC 0.93-0.98). A detector that learns size learns what the press notices.',
    'T2.prior_net_long_win_rate / n_prior_markets': 'selection, not construction (run 10): allowing Orca/Inca wallets as controls (T2-open) leaves it at univariate AUC 0.88; sources find wallets that won before. T2w matches controls on its band.',
    "T3.log_usdc_*": "twins are matched on total volume decile, so total volume is controlled only coarsely; pre-cut volume can still differ by market age",
}


def prep_t1(p):
    p = p.copy()
    p["log_buy_usdc_pre"] = np.log1p(p.buy_usdc_pre); p["log_n_buy_fills_pre"] = np.log1p(p.n_buy_fills_pre)
    p["log_account_age_days"] = np.log1p(p.account_age_days_at_first_buy.clip(lower=0)); p["log_market_usdc_pre"] = np.log1p(p.market_usdc_pre)
    p["log_n_lifetime_markets"] = np.log1p(p.n_lifetime_markets_v1); p["gate2a_int"] = p.gate2a.astype(float)
    p["sell_share_pre"] = p.sell_shares_pre / p.buy_shares_pre
    p["hours_first_buy_to_cut"] = (p.t_cut_unix - p.first_buy_unix) / 3600; p["hours_last_buy_to_cut"] = (p.t_cut_unix - p.last_buy_unix) / 3600
    return p


def lr_model():
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(C=1.0, max_iter=2000, random_state=SEED))


def subsample(df, n_neg, rng):
    neg = df.index[df.y == 0]
    keep = neg if len(neg) <= n_neg else rng.choice(neg, n_neg, replace=False)
    return df.loc[df.index[df.y == 1].union(pd.Index(keep))]


def fit_gb(tr, feats, params):
    """drops features that are entirely missing in this training set (HistGradientBoosting cannot bin them)"""
    use = [f for f in feats if tr[f].notna().any()]
    m = HistGradientBoostingClassifier(random_state=SEED, **params).fit(tr[use], tr.y)
    m.used_features_ = use
    return m


def tuned_gb(train, feats, score_fn, rng, n_neg):
    """Inner leave-cases-out (3 groups) over GRID; returns the model refit on all training cases with the best parameters."""
    cases = train.case_id.unique()
    if len(cases) < 3:
        best = GRID[0]
    else:
        res = []
        for g in GRID:
            s = []
            for a, b in GroupKFold(3).split(train, train.y, train.case_id):
                tr = subsample(train.iloc[a], n_neg, rng); te = train.iloc[b]
                if te.y.nunique() < 2:
                    continue
                try:
                    m = fit_gb(tr, feats, g)
                    s.append(score_fn(te.assign(score=m.predict_proba(te[m.used_features_])[:, 1])))
                except ValueError:
                    s.append(np.nan)
            res.append((np.nanmean(s) if s else -1, g))
        res = [(x if x == x else -1, g) for x, g in res]
        best = max(res, key=lambda x: x[0])[1]
    tr = subsample(train, n_neg, rng)
    return fit_gb(tr, feats, best), best


def market_ap(df):
    """T1 metric for one test set: per-market AP / P@10 / R@10 / R@100, averaged per case, then over cases (case-weighted)."""
    out = []
    for (case, cid), g in df.groupby(["case_id", "condition_id"]):
        y = g.y.values
        if y.sum() == 0:
            continue
        o = np.argsort(-g.score.values, kind="stable"); ys = y[o]
        out.append(dict(case_id=case, ap=average_precision_score(y, g.score.values), p10=ys[:10].sum() / min(10, len(y)), r10=ys[:10].sum() / y.sum(), r100=ys[:100].sum() / y.sum()))
    if not out:
        return dict(ap=np.nan)
    m = pd.DataFrame(out).groupby("case_id").mean(numeric_only=True)
    return {k: float(v) for k, v in m.mean().items()}


def t1_ap(df):
    return market_ap(df)["ap"]


def ap_cw(df):
    """A55: case-weighted average precision and prevalence (share of positives) over cases with both classes."""
    g = [(average_precision_score(x.y, x.score), x.y.mean()) for _, x in df.groupby("case_id") if x.y.nunique() == 2]
    return dict(ap=float(np.mean([a for a, _ in g])), prevalence=float(np.mean([b for _, b in g]))) if g else dict(ap=np.nan, prevalence=np.nan)


def auc_cw(df):
    """case-weighted AUC: per case with both classes, then mean."""
    v = [roc_auc_score(g.y, g.score) for _, g in df.groupby("case_id") if g.y.nunique() == 2]
    return float(np.mean(v)) if v else np.nan


def folds_for(df, std_counts):
    """A37: leave-one-group-out over connected groups (splits.csv group_id) with >= 3 label_standard wallets; A54: the time split only
    for the wallet-level secondary results (ALLEGED = False)."""
    grp = df.drop_duplicates("case_id").set_index("case_id").group_id
    gc = {}
    for c, n in std_counts.items():
        if c in grp.index:
            gc[grp[c]] = gc.get(grp[c], 0) + n
    loco = sorted([g for g, n in gc.items() if n >= 3])
    f = [("loco:" + g, df.group_id != g, df.group_id == g) for g in loco]
    if not ALLEGED:  # A54
        f.append(("time_split", df.split == "train", df.split == "test"))
    return f


MIN_FOLDS = 6  # A32
MIN_POS = 5  # A51: a fold is evaluable only with at least this many positives of its label set in the test part
MIN_NEG = 5  # A64 (v1.5.0): and at least this many control rows (negatives), both counted in the test cases that hold both classes
ALLEGED = True  # A35: alleged positions are the positives; False = the wallet-level secondary version


def summarise(per_fold, npos, nneg=None):
    """A64 (v1.5.0; A51 when nneg is None): min, max, mean and fold counts over evaluable folds only (>= MIN_POS positives and, for A64,
    >= MIN_NEG negatives in the test cases holding both classes); fold_values lists every fold."""
    ok = lambda f: npos.get(f, 0) >= MIN_POS and (nneg is None or nneg.get(f, 0) >= MIN_NEG)
    out = {}
    for model in sorted({m for f in per_fold.values() for m in f}):
        vals = {f: r[model] for f, r in per_fold.items() if model in r}
        loco = [v["primary"] for f, v in vals.items() if f.startswith("loco:") and not np.isnan(v["primary"]) and ok(f)]
        out[model] = dict(loco_mean=round(float(np.mean(loco)), 4) if loco else None, loco_sd=round(float(np.std(loco)), 4) if loco else None,
                          loco_min=round(float(np.min(loco)), 4) if loco else None, loco_max=round(float(np.max(loco)), 4) if loco else None,
                          n_loco_folds=len(loco), n_loco_folds_all=len([f for f in vals if f.startswith("loco:")]),
                          time_split=round(vals["time_split"]["primary"], 4) if "time_split" in vals and not np.isnan(vals["time_split"]["primary"]) else None)
        if len(loco) < MIN_FOLDS:  # A32: per-fold values with min and max only
            out[model].pop("loco_mean"); out[model].pop("loco_sd")
            out[model]["fold_values"] = {f: round(float(v["primary"]), 4) for f, v in vals.items() if not np.isnan(v["primary"])}  # every fold, evaluable or not
            out[model]["reporting"] = "per_fold_only_A32"
    return out


def run_task(df, feats, metric, std_counts, rule_col, age_col, tune, n_neg, rng, task, extra=None):
    per_fold = {}
    for name, trm, tem in folds_for(df, std_counts):
        train = df[trm & df.use_tr].assign(y=lambda d: d.y_tr)
        test = df[tem & df.use_ev]
        if test.y.sum() == 0 or train.y.sum() == 0 or test.y.nunique() < 2:
            continue
        r = {}; sc = {}
        sc["prevalence"] = test.assign(score=0.0); r["prevalence"] = dict(primary=metric(sc["prevalence"]))
        if rule_col is not None:
            sc["gate1_rule"] = test.assign(score=test[rule_col].fillna(-1) + 1e-9 * test.get("tie", 0)); r["gate1_rule"] = dict(primary=metric(sc["gate1_rule"]))
        if age_col is not None:
            sc["account_age_heuristic"] = test.assign(score=-test[age_col].fillna(test[age_col].median()).fillna(0.0))  # a test case with no known ages ranks as ties
            r["account_age_heuristic"] = dict(primary=metric(sc["account_age_heuristic"]))
        tr = subsample(train, n_neg, rng)
        m = lr_model().fit(tr[feats], tr.y); sc["logistic_regression"] = test.assign(score=m.predict_proba(test[feats])[:, 1])
        r["logistic_regression"] = dict(primary=metric(sc["logistic_regression"]))
        if tune:
            try:
                gb, best = tuned_gb(train, feats, metric, rng, n_neg)
                sc["gradient_boosting_tuned"] = test.assign(score=gb.predict_proba(test[gb.used_features_])[:, 1])
                r["gradient_boosting_tuned"] = dict(primary=metric(sc["gradient_boosting_tuned"]), params=best)
            except ValueError as ex:
                r["gradient_boosting_tuned"] = dict(primary=np.nan, error=str(ex)[:80])
        per_fold[name] = {k: dict(v, primary=float(v["primary"]) if v["primary"] == v["primary"] else np.nan) for k, v in r.items()}
        if extra is not None:  # T1: P@10, R@10, R@100; A55 T2: case-weighted AP and prevalence; recomputed on the same scores, every model
            for mname, sdf in sc.items():
                per_fold[name][mname]["extra"] = {k: round(x, 4) for k, x in extra(sdf).items()}
        both = test[test.groupby("case_id").y.transform("nunique") == 2]  # A64: cases of the fold holding both classes
        per_fold[name]["_n"] = dict(primary=float(test.y.sum()), pos_both=int(both.y.sum()), neg_both=int((both.y == 0).sum()))
    clean = {f: {m: v for m, v in r.items() if m != "_n"} for f, r in per_fold.items()}
    npos = {f: int(r["_n"]["primary"]) for f, r in per_fold.items()}
    npb = {f: r["_n"]["pos_both"] for f, r in per_fold.items()}; nnb = {f: r["_n"]["neg_both"] for f, r in per_fold.items()}
    s = summarise(clean, npb, nnb)  # A64 (headline)
    s_a51 = summarise(clean, npos)  # A51, kept next to it (card)
    ev64 = lambda f: npb[f] >= MIN_POS and nnb[f] >= MIN_NEG
    for mname in s:  # ranges of the extra metrics over evaluable folds (A64)
        ex = [per_fold[f][mname].get("extra", {}) for f in per_fold if f.startswith("loco:") and ev64(f) and mname in per_fold[f]]
        for key in sorted({k for e_ in ex for k in e_}):
            v = [e_[key] for e_ in ex if key in e_ and e_[key] == e_[key]]
            if v:
                s[mname][f"{key}_min"], s[mname][f"{key}_max"] = round(min(v), 4), round(max(v), 4)
    if "gradient_boosting_tuned" in s and "prevalence" in s and s["gradient_boosting_tuned"].get("loco_mean") is not None and s["prevalence"].get("loco_mean") is not None:
        s["gradient_boosting_tuned"]["below_prevalence"] = s["gradient_boosting_tuned"]["loco_mean"] < s["prevalence"]["loco_mean"]
    below = {f: dict(n_pos_both=npb[f], n_neg_both=nnb[f], values={m: round(v["primary"], 4) for m, v in clean[f].items() if v["primary"] == v["primary"]})
             for f in clean if f.startswith("loco:") and not ev64(f)}  # A64: folds below either threshold, reported separately
    return dict(summary=s, summary_a51=s_a51, min_test_positives=MIN_POS, min_test_negatives=MIN_NEG, below_threshold_folds_a64=below,
                folds={f: {m: {k: (round(x, 4) if isinstance(x, float) else x) for k, x in v.items()} for m, v in r.items() if m != "_n"}
                       | {"n_test_positives": npos[f], "n_pos_both_classes": npb[f], "n_neg_both_classes": nnb[f], "evaluable": ev64(f),
                          "evaluable_a51": npos[f] >= MIN_POS} for f, r in per_fold.items()})


def univariate(df, feats):
    out = {}
    for f in feats:
        x = df[f].astype(float); m = x.notna()
        if m.sum() > 10 and df.y[m].nunique() == 2:
            a = roc_auc_score(df.y[m], x[m]); out[f] = round(max(a, 1 - a), 4)
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


def train_set(lset):
    """A26: label_standard is the training label; label_broad trains on itself; label_strict is evaluation-only."""
    return "label_broad" if lset == "label_broad" else "label_standard"


def t1(data, splits, version, lset, tune, quick, size_band=False, feats=None):
    """T1 (secondary) or T1s (A27 headline, size_band=True: candidates within [0.5 x min, 2 x max] of the market's positives' pre-cut BUY)."""
    p = pd.read_parquet(os.path.join(data, "positions.parquet"), filters=[("market_set", "==", "case"), ("t_news_version", "==", version), ("is_directional_position", "==", True), ("t_news_reliable", "==", True)])  # A34.2
    p = prep_t1(p).merge(splits, on="case_id")
    tr = train_set(lset)
    al = p.is_alleged_position if ALLEGED else True  # A35: positives are alleged positions; other positions of labelled wallets are dropped
    p["y"] = (p[lset] & al).astype(int); p["y_tr"] = (p[tr] & al).astype(int); p["tie"] = p.buy_usdc_pre
    p["use_ev"] = ~(p.is_documented & ~(p[lset] & al)); p["use_tr"] = ~(p.is_documented & ~(p[tr] & al))
    k = ["case_id", "condition_id"]
    if size_band:
        for lab, use in [("y", "use_ev"), ("y_tr", "use_tr")]:
            b = p[p[lab] == 1].groupby(k).buy_usdc_pre.agg(["min", "max"])
            lo = p.set_index(k).index.map(lambda x: b["min"].get(x, np.nan) * 0.5).values
            hi = p.set_index(k).index.map(lambda x: b["max"].get(x, np.nan) * 2).values
            p[use] = p[use] & (p.buy_usdc_pre >= lo) & (p.buy_usdc_pre <= hi)
    p = p[(p.groupby(k).y.transform("max") > 0) | (p.groupby(k).y_tr.transform("max") > 0)].reset_index(drop=True)
    std = p[p.label_standard].groupby("case_id").wallet.nunique().to_dict()
    feats = feats or T1_FEATURES
    res = run_task(p, feats, t1_ap, std, "gate1_score", "account_age_days_at_first_buy", tune, 20000 if quick else 60000, np.random.default_rng(SEED), "T1s" if size_band else "T1", extra=market_ap)
    ev = p[p.use_ev]
    res.update(n_rows_eval=int(len(ev)), n_pos_eval=int(ev.y.sum()), n_cases_with_pos=int(ev[ev.y == 1].case_id.nunique()), train_label=tr,
               univariate_auc=univariate(ev, T1_FEATURES))
    return res


def t2(data, splits, version, lset, tune, quick, design="standard", same_side_only=False, vs_same=False, episodes_file=None, feats=None):
    """T2 (standard controls), T2s (A27: age_matched), T2w (A33: winrate_matched) or T2-open (A27: open)."""
    ef = episodes_file or os.path.join(data, "episodes.parquet")  # A56: seed tables in benchmarks/seeds/
    e = pd.read_parquet(ef, filters=[("t_news_version", "==", version), ("control_design", "==", design), ("t_news_reliable", "==", True)]).merge(splits, on="case_id")
    feats = feats or T2_FEATURES
    tr = train_set(lset)
    if not ALLEGED:  # wallet-level (secondary): every position of a labelled wallet counts as suspected
        e.loc[e.role == "labelled_other_position", "role"] = "suspected"
    e = e[e.role != "labelled_other_position"]  # A35: positives are alleged positions only
    if vs_same:  # A55: alleged positions vs same-side controls only
        e = e[e.role != "control_other_side_large_buyer"]
    a52 = None
    if same_side_only:  # A52: keep alleged episodes with >= 1 same-side control, with all their controls
        has_ss = set(e[e.role == "control_same_side"].control_of)
        sus = e[(e.role == "suspected") & e[lset]]
        a52 = dict(rule="A52", episodes_in_label_set=int(sus.episode_id.nunique()), kept=int(sus.episode_id.isin(has_ss).sum()),
                   dropped=int((~sus.episode_id.isin(has_ss)).sum()))
        e = e[((e.role == "suspected") & e.episode_id.isin(has_ss)) | ((e.role != "suspected") & e.control_of.isin(has_ss))]
    ep_tr = set(e[(e.role == "suspected") & e[tr]].episode_id); ep_ev = set(e[(e.role == "suspected") & e[lset]].episode_id)
    owner = np.where(e.role == "suspected", e.episode_id, e.control_of)
    e["use_tr"] = pd.Series(owner).isin(ep_tr).values; e["use_ev"] = pd.Series(owner).isin(ep_ev).values
    e = e[e.use_tr | e.use_ev]
    # A44: a control (case, market, token, wallet) matched to several episodes counts once
    # coverage counted before the A44 dedup (v1.3.0 fix; see the note to A52)
    _s = e[e.role == "suspected"]
    cov_pre = dict(n_episodes=int(_s.episode_id.nunique()), n_episodes_with_same_side=int(_s.episode_id.isin(set(e[e.role == "control_same_side"].control_of)).sum()),
                   n_control_rows_before_dedup=int((e.role != "suspected").sum()))
    k = ["case_id", "condition_id", "asset_id", "wallet"]; ctl = e[e.role != "suspected"]
    fl = ctl.groupby(k)[["use_tr", "use_ev"]].transform("max")
    ctl = ctl.assign(use_tr=fl.use_tr.values, use_ev=fl.use_ev.values).drop_duplicates(k)
    e = pd.concat([e[e.role == "suspected"], ctl]).reset_index(drop=True)
    pos = pd.read_parquet(os.path.join(data, "positions.parquet"), columns=["market_set", "case_id", "condition_id", "asset_id", "wallet", "t_news_version", "gate1_score"],
                          filters=[("market_set", "==", "case"), ("t_news_version", "==", version)])
    e = e.merge(pos.drop(columns=["market_set", "t_news_version"]), on=["case_id", "condition_id", "asset_id", "wallet"], how="left")
    e["y"] = (e.role == "suspected").astype(int); e["y_tr"] = e.y; e["tie"] = e.pre_buy_usdc
    W = pd.read_parquet(os.path.join(data, "wallets.parquet"), columns=["wallet", "case_id", "label_standard"])
    std = {c: n for c, n in W[W.label_standard].groupby("case_id").wallet.nunique().items() if c in set(e.case_id)}
    res = run_task(e, feats, auc_cw, std, "gate1_score", "account_age_days_at_first_buy", tune, 10**9, np.random.default_rng(SEED), "T2",
                   extra=ap_cw if vs_same else None)
    ev = e[e.use_ev]
    sus = e[e.role == "suspected"]; ctl = e[e.role != "suspected"]
    cov = dict(cov_pre, n_control_rows=int(len(ctl)), n_relaxed_band_control_rows=int(ctl.relaxed_band.sum()) if "relaxed_band" in ctl else 0,
               n_episodes_relaxed_band=int(ctl[ctl.relaxed_band == True].control_of.nunique()) if "relaxed_band" in ctl else 0)  # noqa: E712
    res.update(control_design=design, same_side_only=same_side_only, vs_same_side_only=vs_same, features=list(feats),
               n_other_side_control_rows=int((e.role == "control_other_side_large_buyer").sum()), a52=a52, train_label=tr, coverage=cov, n_rows_eval=int(len(ev)), n_pos_eval=int(ev.y.sum()),
               won_post_rate_by_role={k: round(float(v), 4) for k, v in ev.groupby("role").won_post.mean().items()},
               base_result="matched same-side controls win about as often as documented episodes: outcome alone does not separate them",
               univariate_auc=univariate(ev, T2_FEATURES + ["share_on_this_ladder_market", "prior_net_long_win_rate"]))
    return res


def market_features(data, version, sets):
    mm = pd.read_parquet(os.path.join(data, "market_minutes.parquet"), filters=[("t_news_version", "==", version), ("t_news_reliable", "==", True)])
    mm = mm[mm.minutes_from_cut < 0]
    k = ["market_set", "case_id", "condition_id"]
    def agg(g):
        g = g.sort_values("minute_unix"); last = lambda h: g[g.minutes_from_cut >= -60 * h]
        def chg(h):
            a = g[g.minutes_from_cut < -60 * h]
            return (g.last_price_usdc.iloc[-1] - a.last_price_usdc.iloc[-1]) if len(a) else np.nan
        tb, ts_ = last(24).taker_buy_usdc.sum(), last(24).taker_sell_usdc.sum()
        return pd.Series(dict(log_usdc_48h=np.log1p(g.usdc.sum()), log_usdc_24h=np.log1p(last(24).usdc.sum()), log_usdc_1h=np.log1p(last(1).usdc.sum()),
            usdc_share_last_6h=last(6).usdc.sum() / g.usdc.sum() if g.usdc.sum() else np.nan, log_n_wallets_48h=np.log1p(g.n_wallets.sum()),
            new_wallet_share_48h=g.n_new_wallets.sum() / g.n_wallets.sum() if g.n_wallets.sum() else np.nan,
            price_change_24h=chg(24), price_change_6h=chg(6), price_change_1h=chg(1), abs_max_minute_move_24h=last(24).last_price_usdc.diff().abs().max(),
            taker_buy_share_24h=tb / (tb + ts_) if (tb + ts_) else np.nan))
    f = mm.groupby(k).apply(agg, include_groups=False).reset_index()
    p = pd.read_parquet(os.path.join(data, "positions.parquet"), columns=k + ["t_news_version", "wallet", "buy_usdc_pre", "account_age_days_at_first_buy", "gate1", "vwap_price_usdc_pre", "is_alleged_position"] + sets,
                        filters=[("t_news_version", "==", version), ("t_news_reliable", "==", True), ("is_directional_position", "==", True)])  # A34.2
    def pagg(g):
        tot = g.buy_usdc_pre.sum(); w = g.groupby("wallet").buy_usdc_pre.sum().sort_values(ascending=False)
        d = dict(log_n_buyers=np.log1p(g.wallet.nunique()), top10_buy_share=w.head(10).sum() / tot if tot else np.nan,
                 fresh_buyer_share=(g.account_age_days_at_first_buy <= 7).mean(), gate1_rate=g.gate1.astype(float).mean(),
                 longshot_buy_share=g.loc[g.vwap_price_usdc_pre <= 0.35, "buy_usdc_pre"].sum() / tot if tot else np.nan)
        d.update({f"has_{s}": bool((g[s] & g.is_alleged_position).any()) for s in sets})  # A35
        return pd.Series(d)
    q = p.groupby(k).apply(pagg, include_groups=False).reset_index()
    return f.merge(q, on=k, how="outer")


def excluded_unreliable(data):
    """A29/A29.1: what the per-market t_news_reliable filter removes (markets, cases fully or partly removed, positives, suspected episodes)."""
    m = pd.read_parquet(os.path.join(data, "markets.parquet"), columns=["case_id", "condition_id", "t_news_reliable"])
    by = m.groupby("case_id").t_news_reliable.agg(["sum", "size"])
    p = pd.read_parquet(os.path.join(data, "positions.parquet"), columns=["case_id", "wallet", "t_news_reliable"] + SETS,
                        filters=[("market_set", "==", "case"), ("t_news_version", "==", "precise"), ("is_directional_position", "==", True)])
    pos = {}
    for s in SETS:
        q = p[p[s]].groupby(["case_id", "wallet"]).t_news_reliable.any()
        pos[s] = dict(with_prenews_position=int(len(q)), kept=int(q.sum()), removed=int((~q).sum()),
                      removed_by_case={k: int(v) for k, v in (~q).groupby(level=0).sum().items() if v})
    e = pd.read_parquet(os.path.join(data, "episodes.parquet"), columns=["t_news_version", "t_news_reliable"],
                        filters=[("control_design", "==", "standard"), ("role", "==", "suspected")])
    return dict(rule="A29.1: per market; false only for deadline-rule cuts", n_markets=int((~m.t_news_reliable).sum()), n_markets_total=int(len(m)),
                cases_fully_removed=sorted(by[by["sum"] == 0].index), cases_partly_removed=sorted(by[(by["sum"] > 0) & (by["sum"] < by["size"])].index),
                markets_by_case={c: dict(reliable=int(r["sum"]), unreliable=int(r["size"] - r["sum"])) for c, r in by[by["sum"] < by["size"]].iterrows()},
                positives=pos, suspected_episodes_removed={v: int((~g.t_news_reliable).sum()) for v, g in e.groupby("t_news_version")})


def t3(data, splits, version, comp, lset, tune, feats_cache):
    key = (version,)
    if key not in feats_cache:
        feats_cache[key] = market_features(data, version, SETS)
    f = feats_cache[key]
    ref = pd.read_csv(os.path.join(data, "twin_markets.csv" if comp == "twin" else "placebo_markets.csv"))
    cid_col = "twin_condition_id" if comp == "twin" else "placebo_condition_id"
    ref = ref[ref[cid_col].notna()]
    case = f[f.market_set == "case"].merge(ref[["case_id", "case_condition_id"]].drop_duplicates(), left_on=["case_id", "condition_id"], right_on=["case_id", "case_condition_id"])
    if lset == "all":
        case["use_ev"] = True; case["use_tr"] = True
    else:
        case["use_ev"] = case[f"has_{lset}"] == True; case["use_tr"] = case[f"has_{train_set(lset)}"] == True  # noqa: E712
        case = case[case.use_ev | case.use_tr]
    other = f[f.market_set == comp].merge(ref[["case_id", "case_condition_id", cid_col]], left_on=["case_id", "condition_id"], right_on=["case_id", cid_col])
    other = other.merge(case[["case_condition_id", "use_ev", "use_tr"]].drop_duplicates("case_condition_id"), on="case_condition_id")
    d = pd.concat([case.assign(y=1), other.assign(y=0)], ignore_index=True).merge(splits, on="case_id")
    d["tie"] = 0; d["y_tr"] = d.y
    W = pd.read_parquet(os.path.join(data, "wallets.parquet"), columns=["wallet", "case_id", "label_standard"])
    std = {c: n for c, n in W[W.label_standard].groupby("case_id").wallet.nunique().items() if c in set(d.case_id)}
    res = run_task(d, T3_FEATURES, auc_cw, std, "gate1_rate", None, tune, 10**9, np.random.default_rng(SEED), "T3")
    ev = d[d.use_ev]
    res.update(n_case_markets=int(ev.y.sum()), n_comparison_markets=int((ev.y == 0).sum()), univariate_auc=univariate(ev, T3_FEATURES))
    return res


def t3_twin_vs_placebo(data, splits, version, feats_cache):
    """A70 P3(b): the T3 procedure (features, folds, models) with twins (y = 1) vs placebo markets (y = 0) of the same case markets."""
    key = (version,)
    if key not in feats_cache:
        feats_cache[key] = market_features(data, version, SETS)
    f = feats_cache[key]
    tw = pd.read_csv(os.path.join(data, "twin_markets.csv")); tw = tw[tw.twin_condition_id.notna()]
    pl = pd.read_csv(os.path.join(data, "placebo_markets.csv")); pl = pl[pl.placebo_condition_id.notna()]
    both = set(tw.case_condition_id) & set(pl.case_condition_id)
    a = f[f.market_set == "twin"].merge(tw[tw.case_condition_id.isin(both)][["case_id", "case_condition_id", "twin_condition_id"]], left_on=["case_id", "condition_id"], right_on=["case_id", "twin_condition_id"])
    b = f[f.market_set == "placebo"].merge(pl[pl.case_condition_id.isin(both)][["case_id", "case_condition_id", "placebo_condition_id"]], left_on=["case_id", "condition_id"], right_on=["case_id", "placebo_condition_id"])
    d = pd.concat([a.assign(y=1), b.assign(y=0)], ignore_index=True).merge(splits, on="case_id")
    d["tie"] = 0; d["y_tr"] = d.y; d["use_ev"] = True; d["use_tr"] = True
    W = pd.read_parquet(os.path.join(data, "wallets.parquet"), columns=["wallet", "case_id", "label_standard"])
    std = {c: n for c, n in W[W.label_standard].groupby("case_id").wallet.nunique().items() if c in set(d.case_id)}
    res = run_task(d, T3_FEATURES, auc_cw, std, "gate1_rate", None, False, 10**9, np.random.default_rng(SEED), "T3")
    res.update(n_twin_markets=int(d.y.sum()), n_placebo_markets=int((d.y == 0).sum()), univariate_auc=univariate(d, T3_FEATURES))
    return res


SEED_FILES = {sd: os.path.join(os.path.dirname(os.path.abspath(__file__)), "seeds", f"episodes_seed{sd}.parquet") for sd in [193, 194, 195, 196]}  # A56
HEAD_T2 = {"T2s_vs_same": "age_matched", "T2w_vs_same": "winrate_matched", "T2open_vs_same": "open"}  # A55
A57_DROP = ["share_on_this_ladder_market", "prior_net_long_win_rate_excl_case", "ladder_rank"]  # A63; A70 P3(a): and the ladder feature


def a57_variants(fn, feats, **kw):
    """A57: the headline cell without each shortcut feature, where the task uses it as a model input; A63: and with the old
    prior_net_long_win_rate (case markets in the history) in place of prior_net_long_win_rate_excl_case."""
    out = {}
    if "prior_net_long_win_rate_excl_case" in feats:
        out["with_old_prior_net_long_win_rate"] = fn(feats=[("prior_net_long_win_rate" if x == "prior_net_long_win_rate_excl_case" else x) for x in feats], **kw)
    for f in A57_DROP:
        if f in feats:
            out[f"without_{f}"] = fn(feats=[x for x in feats if x != f], **kw)
        else:
            out[f"without_{f}"] = dict(not_a_model_input=True, note=f"{f} is not a model input of this task; the cell equals the headline cell")
    return out


def seed_spread(results):
    """A56: per model, the evaluable-fold range endpoints over the 5 seeds (mean and min-max)."""
    out = {}
    for m in ["logistic_regression", "gate1_rule", "account_age_heuristic"]:
        lo = [r["summary"][m]["loco_min"] for r in results if m in r["summary"] and r["summary"][m].get("loco_min") is not None]
        hi = [r["summary"][m]["loco_max"] for r in results if m in r["summary"] and r["summary"][m].get("loco_max") is not None]
        if lo:
            out[m] = dict(n_seeds=len(lo), loco_min_mean=round(float(np.mean(lo)), 4), loco_min_range=[round(min(lo), 4), round(max(lo), 4)],
                          loco_max_mean=round(float(np.mean(hi)), 4), loco_max_range=[round(min(hi), 4), round(max(hi), 4)])
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--data", default=os.path.join(here, "..", "data")); ap.add_argument("--out", default=os.path.join(here, "baselines.json"))
    ap.add_argument("--quick", action="store_true", help="no gradient-boosting tuning, smaller negative samples (for the notebook)")
    a = ap.parse_args()
    splits = pd.read_csv(os.path.join(here, "splits.csv"))[["case_id", "split", "group_id"]]
    out = dict(seed=SEED, protocol="A15, A23, A26, A27, A29, A32-A35, A37, A44, A51, A52, A54, A55, A56, A57, A59, A63, A64, A70", positives="alleged positions (A35); wallet_level = secondary",
               label_sets=SETS, training_label="label_standard (label_broad for the broad run); label_strict evaluation-only (A26)",
               headline_tasks=["T1s"] + list(HEAD_T2), secondary_tasks=["T2s_vs_same_restricted", "T2w_vs_same_restricted", "T2open_vs_same_restricted", "all_case_markets.T3_case_vs_placebo_P3", "all_case_markets.T3_twin_vs_placebo_P3", "T2s_same_side", "T2w_same_side", "T2open_same_side", "T2s", "T2w", "T2open", "T1", "T2", "all_case_markets.T3"],
               min_test_positives=MIN_POS, min_test_negatives_a64=MIN_NEG, time_split="A54: not computed for the alleged-position tasks; kept for wallet_level and all_case_markets",
               seeds=dict(shipped=192, spread=[192] + sorted(SEED_FILES), version="precise", models=["logistic_regression", "gate1_rule", "account_age_heuristic"]),
               dropped_tasks="A59: per-label-set T3 and T3b dropped; T3 only over all matched case markets",
               leakage=LEAKAGE, known_shortcuts=SHORTCUTS, features=dict(T1=T1_FEATURES, T2=T2_FEATURES, T3=T3_FEATURES), gb_grid=GRID, min_folds_for_summary=MIN_FOLDS,
               excluded_unreliable=excluded_unreliable(a.data))
    cache = {}
    # v2.0.0: checkpoint after each (version, label set) block so that a restarted build resumes (the blocks are independent; the
    # checkpoint is serialised exactly as the final file, so a resumed run writes the same baselines.json)
    _ser = lambda x: None if (isinstance(x, float) and np.isnan(x)) else (bool(x) if isinstance(x, np.bool_) else float(x))
    CKPT = a.out + ".partial.json"
    done = json.load(open(CKPT)) if os.path.exists(CKPT) else {}
    for v in ["precise", "day"]:
        tune = (v == "precise") and not a.quick
        out[v] = {}
        for s_ in SETS:
            if s_ in done.get(v, {}):
                out[v][s_] = done[v][s_]; print(v, s_, "resumed from checkpoint", flush=True); continue
            r = {}
            r["T1s"] = t1(a.data, splits, v, s_, tune, a.quick, size_band=True)
            for t, d in HEAD_T2.items():  # A55 headline, gradient boosting tuned
                r[t] = t2(a.data, splits, v, s_, tune, a.quick, d, vs_same=True)
            if v == "precise":  # A57 shortcut report on the headline cells
                r["T1s"]["a57"] = a57_variants(lambda feats: t1(a.data, splits, v, s_, tune, a.quick, size_band=True, feats=feats), T1_FEATURES)
                for t, d in HEAD_T2.items():
                    r[t]["a57"] = a57_variants(lambda feats, d=d: t2(a.data, splits, v, s_, tune, a.quick, d, vs_same=True, feats=feats), T2_FEATURES)
            for t, d in HEAD_T2.items():  # A70 P2 (secondary): headline vs-same tasks restricted to episodes with >= 1 same-side control
                r[t + "_restricted"] = t2(a.data, splits, v, s_, False, a.quick, d, vs_same=True, same_side_only=True)
            for t, d in [("T2s_same_side", "age_matched"), ("T2w_same_side", "winrate_matched"), ("T2open_same_side", "open")]:  # A52, secondary
                r[t] = t2(a.data, splits, v, s_, False, a.quick, d, same_side_only=True)
            for t, d in [("T2s", "age_matched"), ("T2w", "winrate_matched"), ("T2open", "open"), ("T2", "standard")]:
                r[t] = t2(a.data, splits, v, s_, False, a.quick, d)
            r["T1"] = t1(a.data, splits, v, s_, False, a.quick)
            if v == "precise":  # A56 seed spread for every T2 task (no gradient boosting)
                for t, d, kw in [(t, d, dict(vs_same=True)) for t, d in HEAD_T2.items()] + [
                        ("T2s_same_side", "age_matched", dict(same_side_only=True)), ("T2w_same_side", "winrate_matched", dict(same_side_only=True)),
                        ("T2open_same_side", "open", dict(same_side_only=True)), ("T2s", "age_matched", {}), ("T2w", "winrate_matched", {}),
                        ("T2open", "open", {}), ("T2", "standard", {})]:
                    runs = [r[t]] + [t2(a.data, splits, v, s_, False, a.quick, d, episodes_file=f, **kw) for sd, f in sorted(SEED_FILES.items()) if os.path.exists(f)]
                    r[t]["seed_spread"] = seed_spread(runs)
            ALLEGED = False  # A35 secondary: wallet-level positives (any position of a labelled wallet), no gradient boosting; time split kept (A54)
            r["wallet_level"] = dict(T1s=t1(a.data, splits, v, s_, False, a.quick, size_band=True), T2s=t2(a.data, splits, v, s_, False, a.quick, "age_matched"),
                                     **{t: t2(a.data, splits, v, s_, False, a.quick, d, vs_same=True) for t, d in HEAD_T2.items()})  # A70 P3(a): A35 mapping effect
            ALLEGED = True
            out[v][s_] = json.loads(json.dumps(r, default=_ser))
            done.setdefault(v, {})[s_] = out[v][s_]; json.dump(done, open(CKPT, "w"), default=_ser)
            print(v, s_, "done", flush=True)
        if "all_case_markets" in done.get(v, {}):
            out[v]["all_case_markets"] = done[v]["all_case_markets"]; print(v, "all_case_markets resumed from checkpoint", flush=True); continue
        ALLEGED = False  # A54/A59: every matched case market is a positive here, so the time split is kept
        out[v]["all_case_markets"] = dict(T3=t3(a.data, splits, v, "twin", "all", tune, cache),
                                          T3_case_vs_placebo_P3=t3(a.data, splits, v, "placebo", "all", False, cache),  # A70 P3(b)
                                          T3_twin_vs_placebo_P3=t3_twin_vs_placebo(a.data, splits, v, cache))
        _a, _b = (out[v]["all_case_markets"][k_]["summary"].get("logistic_regression", {}).get("loco_max") for k_ in ("T3", "T3_twin_vs_placebo_P3"))
        out[v]["all_case_markets"]["P3_market_type_flag"] = dict(rule="A70 P3(b): twin-vs-placebo AUC within 0.05 of case-vs-twin -> T3 measures market type",
                                                                  case_vs_twin_lr_loco_max=_a, twin_vs_placebo_lr_loco_max=_b,
                                                                  flag=(None if _a is None or _b is None else bool(_b >= _a - 0.05)))
        out[v]["all_case_markets"] = json.loads(json.dumps(out[v]["all_case_markets"], default=_ser))
        done.setdefault(v, {})["all_case_markets"] = out[v]["all_case_markets"]; json.dump(done, open(CKPT, "w"), default=_ser)
        ALLEGED = True
    json.dump(out, open(a.out, "w"), indent=1, default=lambda x: None if (isinstance(x, float) and np.isnan(x)) else (bool(x) if isinstance(x, np.bool_) else float(x)))
    if os.path.exists(CKPT):
        os.remove(CKPT)
    for s_ in SETS:
        for t in out["headline_tasks"]:
            print("precise", s_, t, {m: (r.get("loco_min"), r.get("loco_max"), r["n_loco_folds"]) for m, r in out["precise"][s_][t]["summary"].items()})

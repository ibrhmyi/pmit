# PMITC v2.0.0 benchmark tasks

Rules: PROTOCOL A15, A23, A26, A27, A29, A32, A33, A34-A34.2, A35, A37, A44, A46, A51-A59, A63, A64. Run `python3 pmitc_bench.py` (writes `baselines.json`, seed 192; several hours with gradient-boosting tuning on 4 CPUs) or `python3 pmitc_bench.py --quick`; `notebooks/03_benchmarks.ipynb` shows the results.

Labels are allegations by named sources. Positives are sparse and clustered: 74 of the 119 `label_broad` wallets come from two cases (52 Feb-28 2026 Iran strike, 22 KPMG), and 87 are cluster members linked by money flows. Every task therefore runs on three nested label sets (`label_strict` ⊆ `label_standard` ⊆ `label_broad`, A20) and every metric is reported per fold, per case and case-weighted. **Training and evaluation labels (A26):** every model is trained on `label_standard` (the main training label; `label_broad` for its own column) and scored on the label set of the column; `label_strict` is evaluation-only and is never used to fit or tune. In an evaluation on a smaller set, documented wallets outside the set are dropped from the test rows (neither positive nor negative). `label_strict` requires a buy before the market's precise news time; `wallets.strict_no_prenews` marks the wallets that meet the rest of the rule without one.

**Reliable news times only (A29, A29.1):** every task drops markets whose cut came from the deadline rule (`t_news_reliable = false`, per market); `baselines.json` (`excluded_unreliable`) lists what that removes.

**Positives are alleged positions (A35):** `y = label set AND is_alleged_position`: the (market, side) a wallet's own claims or its cluster's claims describe (`claim_positions`, A35.1, A48). Other positions of labelled wallets (`episodes.role = labelled_other_position`) are dropped from T2 and are neither positive nor negative in T1. The wallet-level version (any position of a labelled wallet) is the secondary result `wallet_level` in `baselines.json` (T1s, T2s; no gradient boosting).

**Economic view (A34-A34.2):** T1 candidates are directional pre-news positions (`is_directional_position`): sells of tokens never held are read as buys of the other token, and full sets are netted out. Episodes and controls follow the same rule.

**Evaluable folds (A51):** a fold is evaluable for a label set only if its test part holds at least 5 positives of that set (alleged positions; for T3, case markets with an alleged position). Every fold is reported with its value, `n_test_positives` and `evaluable`; `loco_min`, `loco_max`, `n_loco_folds` (evaluable) and any mean use evaluable folds only (`n_loco_folds_all` counts all).

**Evaluable folds from v1.5.0 (A64):** a fold is evaluable only if the test cases that hold both classes contain at least 5 positives and at least 5 control rows (after the A44 dedup). `summary` uses A64-evaluable folds; `summary_a51` keeps the A51 ranges; folds that fail A64 are listed with their values under `below_threshold_folds_a64`.

**T2 history input from v1.5.0 (A63):** the T2 models use `prior_net_long_win_rate_excl_case` (the prior net-long win rate with every PMITC case market removed). The old `prior_net_long_win_rate` stays in `episodes` and is reported as the A57 column `with_old_prior_net_long_win_rate`.

<!-- A63-missingness:start (written by build/v1/card.py) -->
**A63 missingness (read before using `prior_net_long_win_rate_excl_case`).** Of the 168 `label_standard` alleged precise episodes (T2s_vs_same rows, reliable cuts), **131 (78.0%) have `NULL` `prior_net_long_win_rate_excl_case`**: 38 had no prior net-long history at all, and 93 of the 130 with prior history lose all of it once PMITC case markets are excluded. Only 37 positives (22.0%) have a value, against 1,448 of 2,745 (52.8%) same-side control rows of the age-matched design (472 of 749, 63.0%, among the controls of these 168 positives). Cases whose positives are all `NULL`: `zachxbt-axiom-2026-02` 11/11, `nobel-peace-2025` 8/8. Per benchmark fold (A37 group; positives `NULL`/all; their same-side control rows `NULL`/all, before the A44 dedup): `bubblemaps-military-cluster` 102/135, 247/707; `zachxbt-axiom-2026-02` 11/11, 27/29; `nobel-peace-2025` 8/8, 0/0; `israel-rising-lion-2025-06` 5/6, 3/10; `maduro-2026-01` 4/5, 0/1; `biden-pardons` 1/2, 0/0; `cftc-foia-google-yis-other-traders-2026-07` 0/1, 0/2. The univariate AUC in `baselines.json` (`univariate_auc`, 0.8174 in T2s_vs_same) is computed on non-null rows only, i.e. on 37 positives; `logistic_regression` median-imputes the missing values and `gradient_boosting_tuned` routes them to a learned missing-value branch, so in both models a missing value is itself informative and its rate differs between classes. Treat this feature as mostly missing for positives.
<!-- A63-missingness:end -->

**No time split for the alleged-position tasks (A54):** the A15/A37 time split had no alleged positive in its test groups, so it is not computed for them; it is kept for the wallet-level secondary results and for T3/T3b over all matched case markets.

**Few folds (A32):** a task and label set with fewer than 6 evaluable leave-one-group-out folds is summarised by its fold values with min and max only (`reporting = per_fold_only_A32`); no mean, SD or single headline number. This applies to every `label_strict` result.

News times are per market (A25): `positions.t_cut_ts` is the market's own cut (scheduled start, deadline or case time, `markets.t_news_market_method`).

## Folds
- **Leave-one-group-out (A37)** over connected case groups (`splits.csv` `group_id`: cases that share any `condition_id` or Gamma event are one group) with at least 3 `label_standard` wallets: the model is trained on all other groups and tested on that group. Reported as mean, SD, minimum and maximum over folds. A fold with no positive of the label set in its test group is skipped (strict has fewer folds). Fold names keep the `loco:` prefix and the group id (the alphabetically first case of the group).
- **Time split** (A15, A37, `splits.csv`): whole groups; train = groups first claimed before 2026-03-01, test = on or after.
- **Repeated controls (A44):** in T2 tasks a control (case, market, token, wallet) matched to several episodes counts once per fold.

## Baselines
- `prevalence`: constant score (AP equals prevalence; AUC 0.5). It replaces the random baseline, whose expectation is the prevalence and whose single draws vary widely (run 9 report: random AP over 100 seeds on the old test split had mean 0.020, SD 0.044).
- `gate1_rule`: the frozen Gate 1 score (ties by size); for T3 the market's Gate 1 rate.
- `account_age_heuristic`: younger account (first Polymarket-v1 fill) ranks higher (T1, T2).
- `logistic_regression`: standardised, L2, C = 1.
- `gradient_boosting_tuned`: HistGradientBoosting tuned by inner leave-cases-out CV on the training cases (grid in `baselines.json`), precise version only. Flagged `below_prevalence` when it scores under the prevalence baseline.

## Headline tasks: selection-controlled (A27, A55)
- **T2s_vs_same, T2w_vs_same, T2open_vs_same (A55, headline T2 from v1.4.0).** Alleged positions against same-side controls only; other-side controls are excluded, because a buyer of the other token is separated by price almost perfectly (`first_price_usdc` AUC 0.98 against other-side controls, 0.53-0.59 against same-side ones). Primary metric AUC; average precision is reported next to its prevalence (`ap_min/ap_max`, `prevalence_min/prevalence_max`; per fold under `extra`). Over seeds 192-196 (A56, precise) each cell's range endpoints are reported as mean and min-max (`seed_spread`). A57: each headline cell is also computed without `prior_net_long_win_rate` (`a57`); `share_on_this_ladder_market` is not a model input of any task.
- **T2s_same_side, T2w_same_side, T2open_same_side (A52; secondary from v1.4.0).** As T2s, T2w and T2-open, but only alleged episodes with at least one same-side control are kept (with all their controls); `a52` gives the episodes kept and dropped. A52's stated reason was a counting error; see the correction note to A52 in PROTOCOL.md.
Sources flag large bets on fresh wallets; T1 and T2 partly reward learning that selection rule. The headline tasks remove it by design.
- **T1s, size-banded ranking.** As T1, but each case market's candidates are only the pre-news buyers whose `buy_usdc_pre` lies within [0.5 × smallest, 2 × largest] positive in that market. Size alone no longer separates the classes. Metric: per-market AP, case-weighted.
- **T2s, age-matched episodes.** As T2, with controls from `episodes` rows of `control_design = age_matched`: controls also share the episode's account-age band (`lt_1d`, `1_7d`, `7_30d`, `30_180d`, `ge_180d`, `unknown`; never relaxed). Metric: AUC, case-weighted.
- **T2w, win-rate-matched episodes (A33).** As T2s, and controls also share the prior win-rate band (`none`, `lt_0.25`, `0.25_0.5`, `0.5_0.75`, `ge_0.75`; computed as `prior_net_long_win_rate`). It targets the run-10 finding that past wins separate the classes under every other design.
- **Adjacent-band retry (A33, T2s and T2w).** If the exact band(s) give no same-side control, the selection is repeated once with the neighbouring band(s); those controls have `relaxed_band = true`. Coverage per design is in `baselines.json` (`coverage`).
- **T2-open, open control pool.** As T2, with `control_design = open`: Orca- and Inca-flagged wallets may be controls (A6.10 exclusion lifted), which removes the construction part of the past-performance shortcut.

## Secondary tasks
- **T1, within-market ranking.** Unit: (case market, wallet) on the wallet's main token, from `positions`. Rank all pre-news buyers; positives = the label set. Metric: per-market AP (and P@10, R@10, R@100), averaged within case, then over cases.
- **T2, episode classification.** Unit: `episodes` rows of `control_design = standard`, documented episodes vs their matched controls (same side and large other-side buyers). Metric: AUC within each test case, case-weighted. Base result: matched same-side controls win about as often as documented episodes, so outcomes cannot separate them.
- **T3, case vs twin markets** (A22, A38, A46, A59): every matched case market vs its same-category, same-volume-decile, same-duration, same-year twins, from pre-cut flow (`market_minutes` before the cut, `positions`); `all_case_markets` in `baselines.json`, with the time split (A54). Metric: AUC, case-weighted. Per-label-set T3 is dropped from v1.4.0 (A59).
- **T3b** (case vs crypto/weather placebo markets) is dropped from v1.4.0 (A59): placebos differ from case markets in kind, so it measured market type.

## Leakage: do not use
- T1: `is_documented`, `doc_grade`, `label_*`, `hard_negative*`, `coordinated_rule_fired`, `triggering_suspect`, `placebo_rate`, `is_control`, `is_placebo_market`, `is_twin_market`, `gate1` (a label), `gate2b` and `is_shortest_sufficient` (use the resolution), every `_post` column, ids, absolute times (`t_cut_unix`, `first_buy_unix`, `last_buy_unix`) except as differences to the cut, `source_pre`, `vol_to_day_usdc` (includes the rest of the cut's day).
- T2: `share_on_this_ladder_market`, `role`, `episode_id`, `control_of`, `wallet`, `label_*`, `case_share_of_lifetime_volume` (lifetime denominator), `is_shortest_sufficient`, `n_follower_wallets_60m` / `follower_buy_usdc_60m` (window can pass t_news), every `_post` column, the empty funding columns.
- T3/T3b: `market_set`, `is_placebo_market`, `is_twin_market`, any minute at or after the cut, `_post` columns, category fields, resolution, outcome and total-volume fields, question and slug text.

## Known shortcuts (features that separate classes for construction reasons)
- **T2 `share_on_this_ladder_market`**: controls are sampled one market at a time, so the value is 1 for every control; alone it gives AUC about 0.97. Excluded.
- **T2 `hours_first_buy_to_tnews`**: controls are matched on first-buy time (24-72 h), so this feature is controlled by design; its univariate AUC should be near 0.5 (reported).
- **T2 `prior_net_long_win_rate`, `n_prior_markets` (univariate AUC 0.82-0.92)**: selection and leakage. Run 10: allowing Orca/Inca-flagged wallets as controls (T2-open) leaves `prior_net_long_win_rate` at univariate AUC 0.88, so the construction explanation was mostly wrong; sources find wallets that won before. A63 (v1.5.0) found that 48% of the prior net-long markets behind it are PMITC case markets, so it partly re-uses labelled outcomes; from v1.5.0 the T2 input is `prior_net_long_win_rate_excl_case`, which is `NULL` for most positives (see the A63 missingness note above): its univariate AUC uses the non-null rows only, and its missingness rate itself differs between classes. T2w matches on the win-rate band (old definition); T2s on account age.
- **T2 `account_age_days_at_first_buy`**: the source bias, not construction: sources flag fresh wallets, so the one-feature account-age heuristic matches or beats the models. A detector that only learns "new wallet" learns the selection rule of the press.
- **T1 size features (`buy_usdc_pre`, `market_usdc_pre`, `n_buy_fills_pre`; univariate AUC 0.93-0.98)**: selection, not construction: sources flag large bets, so size alone ranks positives highly within a market (T1s restricts to the positives' size band).
- **T3b (all features)**: placebo markets are crypto and weather markets; volume shape and buyer mix differ by market type.
- **T3 volume features**: twins are matched on total-volume decile only; pre-cut volume can still differ by market age and by where the cut falls.
The univariate AUC of every feature per task and label set is in `baselines.json` (`univariate_auc`).

Results: `baselines.json` (both news-time versions, all label sets, per fold), summarised in the dataset card.

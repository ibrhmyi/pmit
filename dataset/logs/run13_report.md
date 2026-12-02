# Run 13 report: PMITC v1.4.0 (2026-11-30)

Branch `claude/pmitc-v1`, from 7d07f20 (v1.3.0). Pre-registered amendments A55-A60 (PROTOCOL, committed before use; motivated by the v1.3.0 diagnostics in the reviewer's audit of run 12). One rebuild and one benchmark run; no rule was changed after results were seen. Not uploaded, not tagged.

## 1. Before/after: v1.3.0 vs v1.4.0 (headline cells)

Each cell is the range of the primary metric over evaluable leave-one-group-out folds (A51: at least 5 positives of the label set in the test group). The parenthesis gives evaluable folds out of all folds. Precise cut, controls from seed 192. Metrics: T1s uses case-weighted AP; the T2 tasks use case-weighted AUC. The v1.3.0 headline T2 tasks were the A52 `*_same_side` tasks; v1.4.0 replaces them with the A55 `*_vs_same` tasks. The last column gives the v1.4.0 AP range with the prevalence range in brackets.

### label_standard

| v1.4.0 task (v1.3.0 task) | Model | v1.3.0 | v1.4.0 | v1.4.0 AP (prevalence) |
|---|---|---|---|---|
| T1s (T1s) | prevalence | 0.020-0.148 (4 of 4) | 0.020-0.148 (4 of 4) | - |
| T1s (T1s) | gate1_rule | 0.216-0.844 (4 of 4) | 0.216-0.844 (4 of 4) | - |
| T1s (T1s) | account_age_heuristic | 0.088-0.696 (4 of 4) | 0.088-0.696 (4 of 4) | - |
| T1s (T1s) | logistic_regression | 0.312-0.729 (4 of 4) | 0.312-0.729 (4 of 4) | - |
| T1s (T1s) | gradient_boosting_tuned | 0.128-0.975 (4 of 4) | 0.128-0.975 (4 of 4) | - |
| T2s_vs_same (T2s_same_side) | prevalence | 0.500-0.500 (2 of 4) | 0.500-0.500 (4 of 4) | 0.468-0.833 (0.468-0.833) |
| T2s_vs_same (T2s_same_side) | gate1_rule | 0.635-0.819 (2 of 4) | 0.250-1.000 (4 of 4) | 0.627-1.000 (0.468-0.833) |
| T2s_vs_same (T2s_same_side) | account_age_heuristic | 0.590-0.609 (2 of 4) | 0.438-0.600 (4 of 4) | 0.498-0.927 (0.468-0.833) |
| T2s_vs_same (T2s_same_side) | logistic_regression | 0.765-0.832 (2 of 4) | 0.375-1.000 (4 of 4) | 0.689-1.000 (0.468-0.833) |
| T2s_vs_same (T2s_same_side) | gradient_boosting_tuned | 0.829-0.948 (2 of 4) | 0.000-1.000 (4 of 4) | 0.616-1.000 (0.468-0.833) |
| T2w_vs_same (T2w_same_side) | prevalence | 0.500-0.500 (2 of 4) | 0.500-0.500 (4 of 4) | 0.500-0.833 (0.500-0.833) |
| T2w_vs_same (T2w_same_side) | gate1_rule | 0.620-0.862 (2 of 4) | 0.250-1.000 (4 of 4) | 0.671-1.000 (0.500-0.833) |
| T2w_vs_same (T2w_same_side) | account_age_heuristic | 0.525-0.723 (2 of 4) | 0.426-1.000 (4 of 4) | 0.476-1.000 (0.500-0.833) |
| T2w_vs_same (T2w_same_side) | logistic_regression | 0.710-0.844 (2 of 4) | 0.375-1.000 (4 of 4) | 0.715-1.000 (0.500-0.833) |
| T2w_vs_same (T2w_same_side) | gradient_boosting_tuned | 0.864-0.920 (2 of 4) | 0.000-0.930 (4 of 4) | 0.643-0.967 (0.500-0.833) |
| T2open_vs_same (T2open_same_side) | prevalence | 0.500-0.500 (3 of 4) | 0.500-0.500 (4 of 4) | 0.176-0.333 (0.176-0.333) |
| T2open_vs_same (T2open_same_side) | gate1_rule | 0.827-0.926 (3 of 4) | 0.788-0.938 (4 of 4) | 0.482-0.810 (0.176-0.333) |
| T2open_vs_same (T2open_same_side) | account_age_heuristic | 0.784-0.950 (3 of 4) | 0.742-0.953 (4 of 4) | 0.363-0.903 (0.176-0.333) |
| T2open_vs_same (T2open_same_side) | logistic_regression | 0.665-0.851 (3 of 4) | 0.614-0.920 (4 of 4) | 0.381-0.885 (0.176-0.333) |
| T2open_vs_same (T2open_same_side) | gradient_boosting_tuned | 0.787-0.936 (3 of 4) | 0.752-1.000 (4 of 4) | 0.420-1.000 (0.176-0.333) |

### label_strict

| v1.4.0 task (v1.3.0 task) | Model | v1.3.0 | v1.4.0 | v1.4.0 AP (prevalence) |
|---|---|---|---|---|
| T1s (T1s) | prevalence | 0.004-0.024 (2 of 3) | 0.004-0.024 (2 of 3) | - |
| T1s (T1s) | gate1_rule | 0.090-0.308 (2 of 3) | 0.090-0.308 (2 of 3) | - |
| T1s (T1s) | account_age_heuristic | 0.043-0.105 (2 of 3) | 0.043-0.105 (2 of 3) | - |
| T1s (T1s) | logistic_regression | 0.144-0.440 (2 of 3) | 0.144-0.440 (2 of 3) | - |
| T1s (T1s) | gradient_boosting_tuned | 0.073-0.203 (2 of 3) | 0.073-0.203 (2 of 3) | - |
| T2s_vs_same (T2s_same_side) | prevalence | 0.500-0.500 (2 of 2) | 0.500-0.500 (2 of 2) | 0.323-0.450 (0.323-0.450) |
| T2s_vs_same (T2s_same_side) | gate1_rule | 0.635-0.869 (2 of 2) | 0.636-0.864 (2 of 2) | 0.635-0.712 (0.323-0.450) |
| T2s_vs_same (T2s_same_side) | account_age_heuristic | 0.472-0.609 (2 of 2) | 0.401-0.525 (2 of 2) | 0.468-0.622 (0.323-0.450) |
| T2s_vs_same (T2s_same_side) | logistic_regression | 0.763-0.765 (2 of 2) | 0.768-0.950 (2 of 2) | 0.629-0.954 (0.323-0.450) |
| T2s_vs_same (T2s_same_side) | gradient_boosting_tuned | 0.826-0.948 (2 of 2) | 0.301-0.939 (2 of 2) | 0.469-0.936 (0.323-0.450) |
| T2w_vs_same (T2w_same_side) | prevalence | 0.500-0.500 (2 of 2) | 0.500-0.500 (2 of 2) | 0.226-0.474 (0.226-0.474) |
| T2w_vs_same (T2w_same_side) | gate1_rule | 0.620-0.778 (2 of 2) | 0.678-0.762 (2 of 2) | 0.600-0.680 (0.226-0.474) |
| T2w_vs_same (T2w_same_side) | account_age_heuristic | 0.525-0.764 (2 of 2) | 0.444-0.827 (2 of 2) | 0.448-0.781 (0.226-0.474) |
| T2w_vs_same (T2w_same_side) | logistic_regression | 0.615-0.710 (2 of 2) | 0.458-0.911 (2 of 2) | 0.437-0.919 (0.226-0.474) |
| T2w_vs_same (T2w_same_side) | gradient_boosting_tuned | 0.742-0.920 (2 of 2) | 0.580-0.922 (2 of 2) | 0.349-0.909 (0.226-0.474) |
| T2open_vs_same (T2open_same_side) | prevalence | 0.500-0.500 (2 of 2) | 0.500-0.500 (2 of 2) | 0.096-0.196 (0.096-0.196) |
| T2open_vs_same (T2open_same_side) | gate1_rule | 0.851-0.862 (2 of 2) | 0.844-0.889 (2 of 2) | 0.580-0.662 (0.096-0.196) |
| T2open_vs_same (T2open_same_side) | account_age_heuristic | 0.765-0.884 (2 of 2) | 0.714-0.904 (2 of 2) | 0.241-0.567 (0.096-0.196) |
| T2open_vs_same (T2open_same_side) | logistic_regression | 0.824-0.828 (2 of 2) | 0.792-0.835 (2 of 2) | 0.476-0.537 (0.096-0.196) |
| T2open_vs_same (T2open_same_side) | gradient_boosting_tuned | 0.864-0.942 (2 of 2) | 0.748-0.943 (2 of 2) | 0.568-0.788 (0.096-0.196) |

### label_broad

| v1.4.0 task (v1.3.0 task) | Model | v1.3.0 | v1.4.0 | v1.4.0 AP (prevalence) |
|---|---|---|---|---|
| T1s (T1s) | prevalence | 0.020-0.148 (4 of 4) | 0.020-0.148 (4 of 4) | - |
| T1s (T1s) | gate1_rule | 0.216-0.844 (4 of 4) | 0.216-0.844 (4 of 4) | - |
| T1s (T1s) | account_age_heuristic | 0.088-0.696 (4 of 4) | 0.088-0.696 (4 of 4) | - |
| T1s (T1s) | logistic_regression | 0.319-0.725 (4 of 4) | 0.319-0.725 (4 of 4) | - |
| T1s (T1s) | gradient_boosting_tuned | 0.137-0.925 (4 of 4) | 0.137-0.925 (4 of 4) | - |
| T2s_vs_same (T2s_same_side) | prevalence | 0.500-0.500 (2 of 4) | 0.500-0.500 (4 of 4) | 0.468-0.833 (0.468-0.833) |
| T2s_vs_same (T2s_same_side) | gate1_rule | 0.635-0.819 (2 of 4) | 0.250-1.000 (4 of 4) | 0.627-1.000 (0.468-0.833) |
| T2s_vs_same (T2s_same_side) | account_age_heuristic | 0.590-0.609 (2 of 4) | 0.438-0.600 (4 of 4) | 0.498-0.927 (0.468-0.833) |
| T2s_vs_same (T2s_same_side) | logistic_regression | 0.765-0.855 (2 of 4) | 0.312-1.000 (4 of 4) | 0.696-1.000 (0.468-0.833) |
| T2s_vs_same (T2s_same_side) | gradient_boosting_tuned | 0.814-0.948 (2 of 4) | 0.125-1.000 (4 of 4) | 0.628-1.000 (0.468-0.833) |
| T2w_vs_same (T2w_same_side) | prevalence | 0.500-0.500 (2 of 4) | 0.500-0.500 (4 of 4) | 0.500-0.833 (0.500-0.833) |
| T2w_vs_same (T2w_same_side) | gate1_rule | 0.620-0.862 (2 of 4) | 0.250-1.000 (4 of 4) | 0.671-1.000 (0.500-0.833) |
| T2w_vs_same (T2w_same_side) | account_age_heuristic | 0.525-0.723 (2 of 4) | 0.426-1.000 (4 of 4) | 0.476-1.000 (0.500-0.833) |
| T2w_vs_same (T2w_same_side) | logistic_regression | 0.680-0.860 (2 of 4) | 0.312-1.000 (4 of 4) | 0.725-1.000 (0.500-0.833) |
| T2w_vs_same (T2w_same_side) | gradient_boosting_tuned | 0.858-0.860 (2 of 4) | 0.000-1.000 (4 of 4) | 0.643-1.000 (0.500-0.833) |
| T2open_vs_same (T2open_same_side) | prevalence | 0.500-0.500 (3 of 4) | 0.500-0.500 (4 of 4) | 0.176-0.333 (0.176-0.333) |
| T2open_vs_same (T2open_same_side) | gate1_rule | 0.827-0.926 (3 of 4) | 0.788-0.938 (4 of 4) | 0.482-0.810 (0.176-0.333) |
| T2open_vs_same (T2open_same_side) | account_age_heuristic | 0.784-0.950 (3 of 4) | 0.742-0.953 (4 of 4) | 0.363-0.903 (0.176-0.333) |
| T2open_vs_same (T2open_same_side) | logistic_regression | 0.669-0.849 (3 of 4) | 0.619-0.920 (4 of 4) | 0.359-0.885 (0.176-0.333) |
| T2open_vs_same (T2open_same_side) | gradient_boosting_tuned | 0.757-0.913 (3 of 4) | 0.812-1.000 (4 of 4) | 0.510-1.000 (0.176-0.333) |

**Reading this table.**
- **T1s and T3 are identical to v1.3.0.** Neither depends on control selection. T3: 484 case markets vs 2,292 twins, logistic regression 0.504-0.980 (5 of 6), time split 0.825.
- **The A55 ranges are wider than the A52 ranges.** This is not a model change. A55 keeps all 140 alleged positions, including the 18 (age-matched) and 23 (win-rate-matched) with no same-side control. So the Maduro and Nobel folds now reach the A51 threshold (n+ 5 and 8) and count as evaluable. In `T2s_vs_same` and `T2w_vs_same`, though, they face only **1** and **2** same-side controls (5 and 16 positive-control pairs). Their AUCs are therefore close to arbitrary: 1.000, 0.375, 0.250, and 0.000 for tuned GB on Nobel, where both controls outrank all 8 positives. In `T2open_vs_same` they have 10 and 24 controls.
- **Bubblemaps and ZachXBT carry the evaluable signal.** Together they hold 124 of the 140 `label_standard` positives (114 in Bubblemaps), and they are the only evaluable strict folds. Their LR AUCs in `T2s_vs_same` are 0.810 and 0.955 (n- 162 and 11); in `T2w_vs_same` 0.744 and 0.920; in `T2open_vs_same` 0.614 and 0.833.
- **AP next to prevalence:** `T2open_vs_same` LR AP is 0.381-0.885 against a prevalence of 0.176-0.333. In `T2s_vs_same` and `T2w_vs_same`, the prevalence in the small folds is 0.83, so a high AP there means little.
- **The A55 rows contain no other-side control** (0 rows in every headline T2 cell; gate `test_a55_headline_t2_has_no_other_side_controls`). The construction leak is gone: on the A55 rows, `first_price_usdc` has univariate AUC 0.529 (T2s), 0.534 (T2w) and 0.593 (open).
- **Two other features still separate strongly.** `prior_net_long_win_rate` has univariate AUC 0.922 (T2s), 0.832 (T2w) and 0.916 (open). `share_on_this_ladder_market` has 0.896, but it is not a model input (section 3).

### Secondary tasks (logistic regression and gate1_rule; v1.3.0 vs v1.4.0)

The secondary tasks moved by at most about 0.03. The cause is the new control draws and the net-long definition change (section 4), not the models.

| Task | Label set | Model | v1.3.0 | v1.4.0 |
|---|---|---|---|---|
| T2s_same_side | label_standard | gate1_rule | 0.635-0.819 (2 of 4) | 0.618-0.818 (2 of 4) |
| T2s_same_side | label_standard | logistic_regression | 0.765-0.832 (2 of 4) | 0.754-0.833 (2 of 4) |
| T2s_same_side | label_strict | gate1_rule | 0.635-0.869 (2 of 2) | 0.618-0.868 (2 of 2) |
| T2s_same_side | label_strict | logistic_regression | 0.763-0.765 (2 of 2) | 0.754-0.767 (2 of 2) |
| T2s_same_side | label_broad | gate1_rule | 0.635-0.819 (2 of 4) | 0.618-0.818 (2 of 4) |
| T2s_same_side | label_broad | logistic_regression | 0.765-0.855 (2 of 4) | 0.754-0.853 (2 of 4) |
| T2w_same_side | label_standard | gate1_rule | 0.620-0.862 (2 of 4) | 0.620-0.862 (2 of 4) |
| T2w_same_side | label_standard | logistic_regression | 0.710-0.844 (2 of 4) | 0.700-0.844 (2 of 4) |
| T2w_same_side | label_strict | gate1_rule | 0.620-0.778 (2 of 2) | 0.620-0.778 (2 of 2) |
| T2w_same_side | label_strict | logistic_regression | 0.615-0.710 (2 of 2) | 0.615-0.700 (2 of 2) |
| T2w_same_side | label_broad | gate1_rule | 0.620-0.862 (2 of 4) | 0.620-0.862 (2 of 4) |
| T2w_same_side | label_broad | logistic_regression | 0.680-0.860 (2 of 4) | 0.680-0.860 (2 of 4) |
| T2open_same_side | label_standard | gate1_rule | 0.827-0.926 (3 of 4) | 0.827-0.926 (3 of 4) |
| T2open_same_side | label_standard | logistic_regression | 0.665-0.851 (3 of 4) | 0.680-0.854 (3 of 4) |
| T2open_same_side | label_strict | gate1_rule | 0.851-0.862 (2 of 2) | 0.854-0.890 (2 of 2) |
| T2open_same_side | label_strict | logistic_regression | 0.824-0.828 (2 of 2) | 0.809-0.850 (2 of 2) |
| T2open_same_side | label_broad | gate1_rule | 0.827-0.926 (3 of 4) | 0.827-0.926 (3 of 4) |
| T2open_same_side | label_broad | logistic_regression | 0.669-0.849 (3 of 4) | 0.680-0.843 (3 of 4) |
| T2s | label_standard | gate1_rule | 0.697-0.994 (4 of 4) | 0.688-0.994 (4 of 4) |
| T2s | label_standard | logistic_regression | 0.552-1.000 (4 of 4) | 0.531-1.000 (4 of 4) |
| T2s | label_strict | gate1_rule | 0.736-0.869 (2 of 3) | 0.728-0.868 (2 of 3) |
| T2s | label_strict | logistic_regression | 0.772-0.878 (2 of 3) | 0.775-0.878 (2 of 3) |
| T2s | label_broad | gate1_rule | 0.697-0.994 (4 of 4) | 0.688-0.994 (4 of 4) |
| T2s | label_broad | logistic_regression | 0.521-1.000 (4 of 4) | 0.510-1.000 (4 of 4) |
| T2w | label_standard | gate1_rule | 0.716-1.000 (4 of 4) | 0.716-1.000 (4 of 4) |
| T2w | label_standard | logistic_regression | 0.450-1.000 (4 of 4) | 0.450-1.000 (4 of 4) |
| T2w | label_strict | gate1_rule | 0.752-0.889 (2 of 3) | 0.752-0.889 (2 of 3) |
| T2w | label_strict | logistic_regression | 0.809-0.856 (2 of 3) | 0.808-0.852 (2 of 3) |
| T2w | label_broad | gate1_rule | 0.716-1.000 (4 of 4) | 0.716-1.000 (4 of 4) |
| T2w | label_broad | logistic_regression | 0.442-1.000 (4 of 4) | 0.442-1.000 (4 of 4) |
| T2open | label_standard | gate1_rule | 0.819-0.972 (4 of 4) | 0.820-0.972 (4 of 4) |
| T2open | label_standard | logistic_regression | 0.673-0.967 (4 of 4) | 0.684-0.967 (4 of 4) |
| T2open | label_strict | gate1_rule | 0.851-0.854 (2 of 3) | 0.854-0.883 (2 of 3) |
| T2open | label_strict | logistic_regression | 0.838-0.845 (2 of 3) | 0.810-0.849 (2 of 3) |
| T2open | label_broad | gate1_rule | 0.819-0.972 (4 of 4) | 0.820-0.972 (4 of 4) |
| T2open | label_broad | logistic_regression | 0.676-0.967 (4 of 4) | 0.684-0.967 (4 of 4) |
| T2 | label_standard | gate1_rule | 0.827-0.990 (4 of 4) | 0.836-0.990 (4 of 4) |
| T2 | label_standard | logistic_regression | 0.671-0.969 (4 of 4) | 0.676-0.964 (4 of 4) |
| T2 | label_strict | gate1_rule | 0.854-0.891 (2 of 3) | 0.859-0.889 (2 of 3) |
| T2 | label_strict | logistic_regression | 0.833-0.843 (2 of 3) | 0.833-0.859 (2 of 3) |
| T2 | label_broad | gate1_rule | 0.827-0.990 (4 of 4) | 0.836-0.990 (4 of 4) |
| T2 | label_broad | logistic_regression | 0.661-0.969 (4 of 4) | 0.669-0.969 (4 of 4) |
| T1 | label_standard | gate1_rule | 0.052-0.830 (4 of 4) | 0.052-0.830 (4 of 4) |
| T1 | label_standard | logistic_regression | 0.180-0.908 (4 of 4) | 0.180-0.908 (4 of 4) |
| T1 | label_strict | gate1_rule | 0.005-0.304 (2 of 3) | 0.005-0.304 (2 of 3) |
| T1 | label_strict | logistic_regression | 0.071-0.444 (2 of 3) | 0.071-0.444 (2 of 3) |
| T1 | label_broad | gate1_rule | 0.052-0.830 (4 of 4) | 0.052-0.830 (4 of 4) |
| T1 | label_broad | logistic_regression | 0.185-0.853 (4 of 4) | 0.185-0.853 (4 of 4) |

T3 over all matched case markets (A59: the only T3): v1.3.0 484 case vs 2292 twins, LR 0.504-0.980 (5 of 6), time split 0.825; v1.4.0 484 case vs 2292 twins, LR 0.504-0.980 (5 of 6), time split 0.825.

## 2. A56 seed spread (seeds 192-196, precise)

Controls were drawn five times. Each entry gives the low and high ends of the evaluable-fold range as mean [min-max] over the seeds. Tuned GB runs only on seed 192, per A56. The full table, including the secondary tasks and label_broad, is in `logs/run13_tables.md`.

| Task | Label set | Model | Seeds | Range low end | Range high end |
|---|---|---|---|---|---|
| T2s_vs_same | label_standard | logistic_regression | 5 | 0.350 [0.312-0.375] | 1.000 [1.000-1.000] |
| T2s_vs_same | label_standard | gate1_rule | 5 | 0.250 [0.250-0.250] | 1.000 [1.000-1.000] |
| T2s_vs_same | label_standard | account_age_heuristic | 5 | 0.438 [0.438-0.438] | 0.600 [0.600-0.600] |
| T2s_vs_same | label_strict | logistic_regression | 5 | 0.767 [0.758-0.777] | 0.956 [0.944-0.972] |
| T2s_vs_same | label_strict | gate1_rule | 5 | 0.669 [0.636-0.692] | 0.866 [0.861-0.869] |
| T2s_vs_same | label_strict | account_age_heuristic | 5 | 0.399 [0.397-0.401] | 0.548 [0.525-0.556] |
| T2w_vs_same | label_standard | logistic_regression | 5 | 0.375 [0.375-0.375] | 1.000 [1.000-1.000] |
| T2w_vs_same | label_standard | gate1_rule | 5 | 0.250 [0.250-0.250] | 1.000 [1.000-1.000] |
| T2w_vs_same | label_standard | account_age_heuristic | 5 | 0.427 [0.426-0.429] | 1.000 [1.000-1.000] |
| T2w_vs_same | label_strict | logistic_regression | 5 | 0.458 [0.458-0.458] | 0.915 [0.911-0.922] |
| T2w_vs_same | label_strict | gate1_rule | 5 | 0.678 [0.678-0.678] | 0.762 [0.762-0.762] |
| T2w_vs_same | label_strict | account_age_heuristic | 5 | 0.444 [0.444-0.444] | 0.827 [0.827-0.827] |
| T2open_vs_same | label_standard | logistic_regression | 5 | 0.611 [0.608-0.614] | 0.916 [0.900-0.940] |
| T2open_vs_same | label_standard | gate1_rule | 5 | 0.782 [0.776-0.788] | 0.940 [0.938-0.942] |
| T2open_vs_same | label_standard | account_age_heuristic | 5 | 0.750 [0.742-0.755] | 0.955 [0.953-0.957] |
| T2open_vs_same | label_strict | logistic_regression | 5 | 0.786 [0.780-0.792] | 0.831 [0.823-0.840] |
| T2open_vs_same | label_strict | gate1_rule | 5 | 0.833 [0.818-0.844] | 0.850 [0.821-0.889] |
| T2open_vs_same | label_strict | account_age_heuristic | 5 | 0.725 [0.713-0.733] | 0.886 [0.870-0.904] |

- **The seed spread is small next to the fold spread.** Across seeds, the range endpoints move by at most 0.06 (LR, `T2s_vs_same` low end 0.312-0.375); most cells move by less than 0.03. The ranges themselves span 0.4-0.6.
- **The extreme ends do not move with the seed.** The 1.0 and 0.25 come from the Maduro and Nobel folds, which keep the same one or two controls in every draw (their candidate pools are that small).

## 3. A57 shortcut report (precise, seed 192)

`share_on_this_ladder_market` is not a model input of any task, so its "without" column equals the headline cell; this is confirmed in `baselines.json` (`not_a_model_input`). T1s uses neither feature. Below, per evaluable fold: the headline AUC, then the AUC without `prior_net_long_win_rate`.

| Task | Label set | Model | Per fold: headline -> without (delta) |
|---|---|---|---|
| T2s_vs_same | label_standard | logistic_regression | bubblemaps 0.810->0.554 (-0.257); maduro 1.000->0.800 (-0.200); nobel 0.375->0.312 (-0.062); zachxbt 0.955->0.900 (-0.054) |
| T2s_vs_same | label_standard | gradient_boosting_tuned | bubblemaps 0.640->0.640 (+0.000); maduro 1.000->1.000 (+0.000); nobel 0.000->0.000 (+0.000); zachxbt 0.946->0.918 (-0.027) |
| T2w_vs_same | label_standard | logistic_regression | bubblemaps 0.744->0.635 (-0.109); maduro 1.000->1.000 (+0.000); nobel 0.375->0.312 (-0.062); zachxbt 0.920->0.920 (+0.000) |
| T2w_vs_same | label_standard | gradient_boosting_tuned | bubblemaps 0.810->0.810 (+0.000); maduro 0.800->1.000 (+0.200); nobel 0.000->0.000 (+0.000); zachxbt 0.930->0.880 (-0.050) |
| T2open_vs_same | label_standard | logistic_regression | bubblemaps 0.614->0.537 (-0.077); maduro 0.920->0.500 (-0.420); nobel 0.688->0.651 (-0.036); zachxbt 0.833->0.897 (+0.064) |
| T2open_vs_same | label_standard | gradient_boosting_tuned | bubblemaps 0.752->0.691 (-0.061); maduro 1.000->0.800 (-0.200); nobel 0.833->0.802 (-0.031); zachxbt 0.928->0.873 (-0.055) |
| T2s_vs_same | label_strict | logistic_regression | bubblemaps 0.768->0.256 (-0.512); zachxbt 0.950->0.889 (-0.061) |
| T2s_vs_same | label_strict | gradient_boosting_tuned | bubblemaps 0.301->0.301 (+0.000); zachxbt 0.939->0.919 (-0.020) |
| T2w_vs_same | label_strict | logistic_regression | bubblemaps 0.458->0.559 (+0.101); zachxbt 0.911->0.911 (+0.000) |
| T2w_vs_same | label_strict | gradient_boosting_tuned | bubblemaps 0.580->0.580 (+0.000); zachxbt 0.922->0.867 (-0.055) |
| T2open_vs_same | label_strict | logistic_regression | bubblemaps 0.792->0.816 (+0.024); zachxbt 0.835->0.907 (+0.072) |
| T2open_vs_same | label_strict | gradient_boosting_tuned | bubblemaps 0.748->0.686 (-0.062); zachxbt 0.943->0.890 (-0.052) |

- **Without `prior_net_long_win_rate`, logistic regression on the largest fold (Bubblemaps) falls toward chance.** In `T2s_vs_same` it drops 0.810 -> 0.554 (strict: 0.768 -> 0.256); in `T2w_vs_same` 0.744 -> 0.635; in `T2open_vs_same` 0.614 -> 0.537. The win-rate is the main thing LR uses to tell alleged positions from age-matched same-side buyers in that group. Whether this is a real signal (wallets that were right before) or a mapping effect (claims name wallets because they won repeatedly) is not settled by this run.
- **Tuned GB barely moves where the feature is dropped.** It changes by 0.000 in several folds, so its trees did not rely on the feature there, and it is weaker than LR on Bubblemaps in `T2s_vs_same` (0.640).
- **ZachXBT holds up:** 0.88-0.92 without the feature in every T2 task.
- **`share_on_this_ladder_market` stays untested as a shortcut, because it is not an input.** Its univariate AUC is 0.896 on the A55 rows. A55's other-side exclusion does not remove it, since every same-side control has share 1 by construction (card, A57 note). `ladder_rank` is an input; its univariate AUC is 0.53-0.56.

## 4. Determinism (A56)

- **Two runs of `episodes.py precise standard` on identical inputs (13:26:37-13:28:35 UTC) gave identical control wallets and rows** (9,211; `size_usdc` within 1.4e-8 absolute). See `logs/a56_determinism.json`.
- **Five episode-feature cells stay outside the tolerance |a-b| <= 1e-9*max(1,|a|,|b|).**
  - `prior_net_long_win_rate`, 3 cells: one same-side control wallet (`0xb8ad2849…`, `us-iran-strike-2026-02-28`), three rows, 0.6788/0.6796, 0.6763/0.6771 and 0.6852/0.6859 (at most 0.0008). The wallet has a long market history. The most likely cause is summation order over its history at the 1e-6 net-long threshold; it was not reproducible in-process, so this is not confirmed. The feature is a T2 model input, so these cells can move a T2 score slightly.
  - `size_price_slope`, 2 cells: a same-side control (`0xeb68c0e1…`, 1.0721e+11) and an other-side control (`0x9e7fa1eb…`, -2.9278e+09) in the same case. Both are ill-conditioned regressions with absolute differences of about 6e3, i.e. 6e-8 relative. The released feature is `size_price_slope_usdc`; these cells are noise in a degenerate fit.
- **A first double run failed the feature check** (281 `prior_net_long_win_rate` cells up to 0.045; 5 `first_price` cells). That led to the dated note to A56, written before the rebuild:
  - The net-long test became `buy_shares - sell_shares > 1e-6`.
  - First price breaks timestamp ties by `leg_id`.
  - Floats are compared relatively.
- **The follow-up note to A56 (committed ac8450f) records that the 1e-6 tolerance is a small feature-definition change, not determinism only.** A wallet that fully exited a market now counts as not net long even when its float sums differ by rounding. This touches the A33 win-rate band and `prior_net_long_win_rate`. Measured against v1.3.0: the 964 suspected episode rows are the same, `prior_net_long_win_rate` changed in 12 of them (at most 0.0019) and in 192 `labelled_other_position` cells (at most 0.022), and no other numeric feature of a suspected episode changed beyond 1e-9 relative.
- **Rebuild deltas:** controls 56,399 -> 56,411 rows; episodes 60,163 -> 60,175 (+9 other-side, +3 same-side control rows).

## 5. Twin coverage (A58)

- **A58 added 0 twins.** The 141 case-market rows without twins all have zero volume, and none has a fill in the tape or the Data API: these markets never traded.
  - (a) 65 post-tape rows: 62 are in the dated Gamma snapshot, all with volume 0; 3 are absent from it. Their relaxation is now `not_matched_zero_volume_snapshot_A58`.
  - (b) 76 pre-tape rows missing from the tape: the tag map gave each a category (`gamma_tag_map_A58`), but all have zero Gamma volume, so A22 does not match them (`not_matched_zero_volume_or_dates`).
- **Tag map:** 6 tags were added (committed alone, f3db222): "New Pope" and "ZachXBT" mapped; "Best of 2025", "Catholocism", "conclave" and "papal" unmapped.
- **Correction of v1.3.0.** The run-12 report and the v1.3.0 notes said the 65 rows were "cached before the markets traded". That was wrong: they never traded. The CHANGELOG and the card now say so.
- **The existing 2,791 twins are unchanged** (gate `test_a58_existing_twins_unchanged` against `logs/twins_v1.3.0.csv`). Twins total 2,791 for 525 case markets.

## 6. Release checks

- **Known answers (A40), exact:** Maduro 436,759.61 Yes shares for 32,538.34 USDC; AlphaRaccoon d4vd Yes buys 10,650.04 USDC.
- **All 10 fill parts are byte-identical to v1.3.0** (SHA-256 against the v1.3.0 MANIFEST), including the three case parts (`fills_part001/002_case_hf_polymarket_v1`, `fills_part003_case_data_api_v2`).
- **Gates:**

| Copy | Result |
|---|---|
| release | 128 passed |
| release_safe | 126 passed, 2 skipped (they need the withheld Data API fills) |
| upload/hf | 128 passed |
| upload/zenodo zip | SHA-256 OK; 128 passed |
| upload/kaggle folder view | 127 passed; 1 expected failure (`test_manifest_hashes`: Kaggle's `dataset-metadata.json` differs by design) |

  The new gates for A55, A56, A58 and A59 pass on every copy.
- **The first gate run had 2 failures per copy.** Both were in definitions written this run, and both were fixed before the second run:
  - The A56 seed-schema gate compared timestamp units literally (`ms` vs `s`); the main schema gate normalises them, and the released v1.3.0 episodes are `ms` too.
  - `twin_markets.category_source` did not allow the A58 value `gamma_tag_map_A58` (schema and CODEBOOK updated).
  No data changed. Details: `logs/v14_release_checks.json`.
- **A60:** the rebuild script reproduces the released econ columns exactly on all 2,606,784 Data API rows (`logs/a60_check.json`).
- **"44 of 140" in shipped files** appears only in `docs/CHANGELOG.md` and `docs/PROTOCOL.md`. In PROTOCOL.md it occurs in the note to A52 and also in A52's own original rationale (line 458), which I did not edit because it is the pre-registration record (decision D3). It also appears in the unshipped historical `logs/run11_report.md` and `logs/run12_report.md`.

## 7. Weaknesses

1. **A51 counts positives, not controls.** In `T2s_vs_same` and `T2w_vs_same`, two of the four evaluable `label_standard` folds rest on 1 and 2 controls, so the reported ranges (0.250-1.000 for gate1, 0.000-1.000 for GB) mostly measure those two folds' noise. The card lists n- per fold and states this, but the headline range itself is not informative at its ends.
2. **Two groups carry everything.** Bubblemaps (114 of 140 positives, five cases in one connected group) and ZachXBT (10) are the only folds with real numbers of pairs, and the only evaluable strict folds. Nothing here supports a general detector.
3. **The age- and win-rate-matched LR results on Bubblemaps depend on `prior_net_long_win_rate`** (section 3). Without it, `T2s_vs_same` LR on Bubblemaps is 0.554 (strict 0.256).
4. **`share_on_this_ladder_market` separates at AUC 0.90 on the A55 rows** and is excluded only because it is not an input. A model given ladder information in another form could recover it. Whether it is a mapping effect (claims name the market a wallet concentrated on) is still not shown.
5. **Five feature cells are still not reproducible run to run** (section 4), one of them in a model input.
6. **The net-long tolerance changed a feature definition after A56 was pre-registered.** It was recorded before the rebuild in a dated note, and the follow-up note now describes it accurately, but the first note had described it as determinism only.
7. **Tuned GB is unstable on small folds:** 0.000 on Nobel in `T2s_vs_same`/`T2w_vs_same`, and below LR on Bubblemaps in `T2s_vs_same`.
8. **The 141 untwinned case markets never traded.** They contribute nothing to T3, but they still sit in `markets` as case markets; analyses that count case markets should filter on traded volume.

## 8. Proposals for v1.5 (not applied)

- **P1. Controls in A51.** A fold is evaluable only with at least 5 positives *and* at least 5 controls (or at least 25 positive-control pairs) in cases that hold both classes. Report folds below either threshold separately.
- **P2. Report `T2*_vs_same` restricted to episodes with a same-side control** (the A52 population, same-side controls only) as a secondary task. This separates the A55 leak fix from the population change.
- **P3. A57 for ladder information:** run the headline T2 cells without `ladder_rank` too. Test the mapping-effect hypothesis directly: share of claims that name a market where the wallet's ladder share is above 0.9, compared with random markets of the same wallets.
- **P4. Residual nondeterminism:** compute `prior_net_long_win_rate` from per-market sums aggregated in a fixed order (sort by `condition_id` before the sum), and fit `size_price_slope` on centred inputs or report it as NULL when the design is degenerate. Also fix the `arg_min` tie-break in `positions.py`, as was done in `episodes.py`.
- **P5. Mark never-traded case markets** (`markets.ever_traded`), so the 141 are visible without the twin table.

## 9. Decisions needed

- **D1. Headline cells under A51 as it stands.** Keep the A55 headline ranges with the 1- and 2-control folds as they are (current release, with n- shown), or pre-register P1 for v1.5 and re-run.
- **D2. Interpretation of `prior_net_long_win_rate`.** Keep it as a model input in the headline tasks, or move it to the A57 "shortcut" list so that the "without" column becomes the headline.
- **D3. "44 of 140" in A52's own rationale.** You asked for it only in the note to A52 and the CHANGELOG. Options: leave A52's text as the amendment record (current state), or add an inline marker such as "[counting error: see the note to A52]" next to it. I made no edit without your call.
- **D4. Release:** whether to tag v1.4.0 and upload (not done, per instructions).

## 10. Wall-clock time per stage (UTC, 2026-11-30)

| Stage | Start | End | Duration |
|---|---|---|---|
| Pre-registration A55-A60 (commit before computing) | 13:11:02 | 13:12:35 | 1.5 min |
| A56 code + determinism double run (incl. a slow first attempt, the note to A56, and the final double run 13:26:37-13:28:35) | 13:13:01 | 13:30:02 | 17.0 min |
| A58 tag map, selection | 13:30:11 | 13:31:04 | 0.9 min |
| Rebuild: episodes/controls day (4 designs) + precise (4 designs x seeds 192-196), tables, A35 report | 13:31:39 | 14:30:20 | 58.7 min |
| A60 offline check | 14:31:37 | 14:34:17 | 2.7 min |
| Benchmarks (one run) | 14:34:28 | 17:03:32 | 2 h 29.1 min |
| Card, notebooks (executed), figure, CHANGELOG, CODEBOOK, MANIFEST, release_safe, upload copies | 17:04:47 | 17:10:03 | 5.3 min |
| Gates on every copy (two runs, with the definition fixes), known answers, byte-identity | 17:10:06 | 17:25:50 | 15.7 min |
| Report (tables generator, write-up, checks of its figures) | 17:25:50 | 17:28:25 | 2.6 min |

Total from start to report: 4 h 17 min (13:11:02-17:28:25).

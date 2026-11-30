All cells: range of the primary metric over evaluable leave-one-group-out folds (A51: >= 5 positives of the label set in the test group), (evaluable of all folds). Precise cut, seed 192. T1s primary metric: case-weighted AP; T2 tasks: case-weighted AUC.


## 1. Before/after: headline cells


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

## 1b. Before/after: secondary tasks (logistic regression, gate1_rule)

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

## 2. A56 seed spread (seeds 192-196, precise; endpoints of the evaluable-fold range: mean [min-max] over seeds)

| Task | Label set | Model | seeds | range min | range max |
|---|---|---|---|---|---|
| T2s_vs_same | label_standard | logistic_regression | 5 | 0.350 [0.312-0.375] | 1.000 [1.000-1.000] |
| T2s_vs_same | label_standard | gate1_rule | 5 | 0.250 [0.250-0.250] | 1.000 [1.000-1.000] |
| T2s_vs_same | label_standard | account_age_heuristic | 5 | 0.438 [0.438-0.438] | 0.600 [0.600-0.600] |
| T2s_vs_same | label_strict | logistic_regression | 5 | 0.767 [0.758-0.777] | 0.956 [0.944-0.972] |
| T2s_vs_same | label_strict | gate1_rule | 5 | 0.669 [0.636-0.692] | 0.866 [0.861-0.869] |
| T2s_vs_same | label_strict | account_age_heuristic | 5 | 0.399 [0.397-0.401] | 0.548 [0.525-0.556] |
| T2s_vs_same | label_broad | logistic_regression | 5 | 0.325 [0.312-0.375] | 1.000 [1.000-1.000] |
| T2s_vs_same | label_broad | gate1_rule | 5 | 0.250 [0.250-0.250] | 1.000 [1.000-1.000] |
| T2s_vs_same | label_broad | account_age_heuristic | 5 | 0.438 [0.438-0.438] | 0.600 [0.600-0.600] |
| T2w_vs_same | label_standard | logistic_regression | 5 | 0.375 [0.375-0.375] | 1.000 [1.000-1.000] |
| T2w_vs_same | label_standard | gate1_rule | 5 | 0.250 [0.250-0.250] | 1.000 [1.000-1.000] |
| T2w_vs_same | label_standard | account_age_heuristic | 5 | 0.427 [0.426-0.429] | 1.000 [1.000-1.000] |
| T2w_vs_same | label_strict | logistic_regression | 5 | 0.458 [0.458-0.458] | 0.915 [0.911-0.922] |
| T2w_vs_same | label_strict | gate1_rule | 5 | 0.678 [0.678-0.678] | 0.762 [0.762-0.762] |
| T2w_vs_same | label_strict | account_age_heuristic | 5 | 0.444 [0.444-0.444] | 0.827 [0.827-0.827] |
| T2w_vs_same | label_broad | logistic_regression | 5 | 0.338 [0.312-0.375] | 1.000 [1.000-1.000] |
| T2w_vs_same | label_broad | gate1_rule | 5 | 0.250 [0.250-0.250] | 1.000 [1.000-1.000] |
| T2w_vs_same | label_broad | account_age_heuristic | 5 | 0.427 [0.426-0.429] | 1.000 [1.000-1.000] |
| T2open_vs_same | label_standard | logistic_regression | 5 | 0.611 [0.608-0.614] | 0.916 [0.900-0.940] |
| T2open_vs_same | label_standard | gate1_rule | 5 | 0.782 [0.776-0.788] | 0.940 [0.938-0.942] |
| T2open_vs_same | label_standard | account_age_heuristic | 5 | 0.750 [0.742-0.755] | 0.955 [0.953-0.957] |
| T2open_vs_same | label_strict | logistic_regression | 5 | 0.786 [0.780-0.792] | 0.831 [0.823-0.840] |
| T2open_vs_same | label_strict | gate1_rule | 5 | 0.833 [0.818-0.844] | 0.850 [0.821-0.889] |
| T2open_vs_same | label_strict | account_age_heuristic | 5 | 0.725 [0.713-0.733] | 0.886 [0.870-0.904] |
| T2open_vs_same | label_broad | logistic_regression | 5 | 0.617 [0.616-0.619] | 0.916 [0.900-0.940] |
| T2open_vs_same | label_broad | gate1_rule | 5 | 0.782 [0.776-0.788] | 0.940 [0.938-0.942] |
| T2open_vs_same | label_broad | account_age_heuristic | 5 | 0.750 [0.742-0.755] | 0.955 [0.953-0.957] |
| T2s_same_side | label_standard | logistic_regression | 5 | 0.760 [0.750-0.765] | 0.834 [0.833-0.836] |
| T2s_same_side | label_standard | gate1_rule | 5 | 0.634 [0.618-0.650] | 0.818 [0.817-0.819] |
| T2s_same_side | label_standard | account_age_heuristic | 5 | 0.589 [0.588-0.590] | 0.604 [0.591-0.609] |
| T2s_same_side | label_strict | logistic_regression | 5 | 0.760 [0.750-0.765] | 0.766 [0.761-0.770] |
| T2s_same_side | label_strict | gate1_rule | 5 | 0.634 [0.618-0.650] | 0.869 [0.867-0.870] |
| T2s_same_side | label_strict | account_age_heuristic | 5 | 0.471 [0.470-0.471] | 0.604 [0.591-0.609] |
| T2s_same_side | label_broad | logistic_regression | 5 | 0.756 [0.748-0.765] | 0.854 [0.853-0.857] |
| T2s_same_side | label_broad | gate1_rule | 5 | 0.634 [0.618-0.650] | 0.818 [0.817-0.819] |
| T2s_same_side | label_broad | account_age_heuristic | 5 | 0.589 [0.588-0.590] | 0.604 [0.591-0.609] |
| T2w_same_side | label_standard | logistic_regression | 5 | 0.708 [0.700-0.710] | 0.844 [0.844-0.844] |
| T2w_same_side | label_standard | gate1_rule | 5 | 0.620 [0.620-0.620] | 0.862 [0.862-0.863] |
| T2w_same_side | label_standard | account_age_heuristic | 5 | 0.525 [0.525-0.525] | 0.725 [0.725-0.726] |
| T2w_same_side | label_strict | logistic_regression | 5 | 0.615 [0.615-0.615] | 0.708 [0.700-0.710] |
| T2w_same_side | label_strict | gate1_rule | 5 | 0.620 [0.620-0.620] | 0.778 [0.778-0.778] |
| T2w_same_side | label_strict | account_age_heuristic | 5 | 0.525 [0.525-0.525] | 0.764 [0.764-0.764] |
| T2w_same_side | label_broad | logistic_regression | 5 | 0.682 [0.680-0.690] | 0.860 [0.860-0.860] |
| T2w_same_side | label_broad | gate1_rule | 5 | 0.620 [0.620-0.620] | 0.862 [0.862-0.863] |
| T2w_same_side | label_broad | account_age_heuristic | 5 | 0.525 [0.525-0.525] | 0.725 [0.725-0.726] |
| T2open_same_side | label_standard | logistic_regression | 5 | 0.679 [0.670-0.698] | 0.846 [0.843-0.854] |
| T2open_same_side | label_standard | gate1_rule | 5 | 0.824 [0.822-0.827] | 0.929 [0.926-0.931] |
| T2open_same_side | label_standard | account_age_heuristic | 5 | 0.787 [0.784-0.789] | 0.952 [0.950-0.953] |
| T2open_same_side | label_strict | logistic_regression | 5 | 0.808 [0.797-0.817] | 0.826 [0.815-0.850] |
| T2open_same_side | label_strict | gate1_rule | 5 | 0.848 [0.841-0.854] | 0.866 [0.848-0.890] |
| T2open_same_side | label_strict | account_age_heuristic | 5 | 0.765 [0.759-0.769] | 0.884 [0.875-0.895] |
| T2open_same_side | label_broad | logistic_regression | 5 | 0.680 [0.665-0.694] | 0.842 [0.840-0.843] |
| T2open_same_side | label_broad | gate1_rule | 5 | 0.824 [0.822-0.827] | 0.929 [0.926-0.931] |
| T2open_same_side | label_broad | account_age_heuristic | 5 | 0.787 [0.784-0.789] | 0.952 [0.950-0.953] |
| T2s | label_standard | logistic_regression | 5 | 0.546 [0.531-0.552] | 1.000 [1.000-1.000] |
| T2s | label_standard | gate1_rule | 5 | 0.699 [0.688-0.706] | 0.994 [0.994-0.994] |
| T2s | label_standard | account_age_heuristic | 5 | 0.566 [0.559-0.569] | 0.644 [0.643-0.644] |
| T2s | label_strict | logistic_regression | 5 | 0.776 [0.772-0.779] | 0.879 [0.869-0.885] |
| T2s | label_strict | gate1_rule | 5 | 0.737 [0.728-0.744] | 0.869 [0.867-0.870] |
| T2s | label_strict | account_age_heuristic | 5 | 0.471 [0.470-0.471] | 0.567 [0.559-0.569] |
| T2s | label_broad | logistic_regression | 5 | 0.527 [0.510-0.542] | 1.000 [1.000-1.000] |
| T2s | label_broad | gate1_rule | 5 | 0.699 [0.688-0.706] | 0.994 [0.994-0.994] |
| T2s | label_broad | account_age_heuristic | 5 | 0.566 [0.559-0.569] | 0.644 [0.643-0.644] |
| T2w | label_standard | logistic_regression | 5 | 0.450 [0.450-0.450] | 1.000 [1.000-1.000] |
| T2w | label_standard | gate1_rule | 5 | 0.716 [0.716-0.716] | 1.000 [1.000-1.000] |
| T2w | label_standard | account_age_heuristic | 5 | 0.464 [0.464-0.464] | 0.700 [0.700-0.700] |
| T2w | label_strict | logistic_regression | 5 | 0.808 [0.808-0.808] | 0.853 [0.852-0.856] |
| T2w | label_strict | gate1_rule | 5 | 0.752 [0.752-0.752] | 0.889 [0.889-0.889] |
| T2w | label_strict | account_age_heuristic | 5 | 0.432 [0.432-0.432] | 0.459 [0.459-0.459] |
| T2w | label_broad | logistic_regression | 5 | 0.445 [0.442-0.450] | 1.000 [1.000-1.000] |
| T2w | label_broad | gate1_rule | 5 | 0.716 [0.716-0.716] | 1.000 [1.000-1.000] |
| T2w | label_broad | account_age_heuristic | 5 | 0.464 [0.464-0.464] | 0.700 [0.700-0.700] |
| T2open | label_standard | logistic_regression | 5 | 0.686 [0.676-0.691] | 0.967 [0.967-0.967] |
| T2open | label_standard | gate1_rule | 5 | 0.817 [0.815-0.820] | 0.972 [0.972-0.972] |
| T2open | label_standard | account_age_heuristic | 5 | 0.780 [0.777-0.782] | 0.977 [0.977-0.977] |
| T2open | label_strict | logistic_regression | 5 | 0.815 [0.804-0.832] | 0.842 [0.838-0.849] |
| T2open | label_strict | gate1_rule | 5 | 0.848 [0.840-0.854] | 0.859 [0.841-0.883] |
| T2open | label_strict | account_age_heuristic | 5 | 0.765 [0.759-0.769] | 0.868 [0.858-0.879] |
| T2open | label_broad | logistic_regression | 5 | 0.683 [0.673-0.698] | 0.967 [0.963-0.967] |
| T2open | label_broad | gate1_rule | 5 | 0.817 [0.815-0.820] | 0.972 [0.972-0.972] |
| T2open | label_broad | account_age_heuristic | 5 | 0.780 [0.777-0.782] | 0.977 [0.977-0.977] |
| T2 | label_standard | logistic_regression | 5 | 0.689 [0.673-0.708] | 0.967 [0.964-0.969] |
| T2 | label_standard | gate1_rule | 5 | 0.833 [0.830-0.836] | 0.990 [0.990-0.990] |
| T2 | label_standard | account_age_heuristic | 5 | 0.789 [0.787-0.791] | 0.980 [0.980-0.980] |
| T2 | label_strict | logistic_regression | 5 | 0.839 [0.833-0.850] | 0.856 [0.841-0.878] |
| T2 | label_strict | gate1_rule | 5 | 0.855 [0.849-0.859] | 0.887 [0.884-0.889] |
| T2 | label_strict | account_age_heuristic | 5 | 0.785 [0.781-0.789] | 0.883 [0.876-0.889] |
| T2 | label_broad | logistic_regression | 5 | 0.686 [0.669-0.701] | 0.968 [0.964-0.969] |
| T2 | label_broad | gate1_rule | 5 | 0.833 [0.830-0.836] | 0.990 [0.990-0.990] |
| T2 | label_broad | account_age_heuristic | 5 | 0.789 [0.787-0.791] | 0.980 [0.980-0.980] |

## 3. A57 shortcut report (precise, seed 192): headline cell, and without each feature

| Task | Label set | Model | headline | without prior_net_long_win_rate | without share_on_this_ladder_market |
|---|---|---|---|---|---|
| T1s | label_standard | logistic_regression | 0.312-0.729 (4 of 4) | = headline (not a model input) | = headline (not a model input) |
| T1s | label_standard | gradient_boosting_tuned | 0.128-0.975 (4 of 4) | = headline (not a model input) | = headline (not a model input) |
| T1s | label_strict | logistic_regression | 0.144-0.440 (2 of 3) | = headline (not a model input) | = headline (not a model input) |
| T1s | label_strict | gradient_boosting_tuned | 0.073-0.203 (2 of 3) | = headline (not a model input) | = headline (not a model input) |
| T1s | label_broad | logistic_regression | 0.319-0.725 (4 of 4) | = headline (not a model input) | = headline (not a model input) |
| T1s | label_broad | gradient_boosting_tuned | 0.137-0.925 (4 of 4) | = headline (not a model input) | = headline (not a model input) |
| T2s_vs_same | label_standard | logistic_regression | 0.375-1.000 (4 of 4) | 0.312-0.900 (4 of 4) | = headline (not a model input) |
| T2s_vs_same | label_standard | gradient_boosting_tuned | 0.000-1.000 (4 of 4) | 0.000-1.000 (4 of 4) | = headline (not a model input) |
| T2s_vs_same | label_strict | logistic_regression | 0.768-0.950 (2 of 2) | 0.256-0.889 (2 of 2) | = headline (not a model input) |
| T2s_vs_same | label_strict | gradient_boosting_tuned | 0.301-0.939 (2 of 2) | 0.301-0.919 (2 of 2) | = headline (not a model input) |
| T2s_vs_same | label_broad | logistic_regression | 0.312-1.000 (4 of 4) | 0.312-0.909 (4 of 4) | = headline (not a model input) |
| T2s_vs_same | label_broad | gradient_boosting_tuned | 0.125-1.000 (4 of 4) | 0.062-1.000 (4 of 4) | = headline (not a model input) |
| T2w_vs_same | label_standard | logistic_regression | 0.375-1.000 (4 of 4) | 0.312-1.000 (4 of 4) | = headline (not a model input) |
| T2w_vs_same | label_standard | gradient_boosting_tuned | 0.000-0.930 (4 of 4) | 0.000-1.000 (4 of 4) | = headline (not a model input) |
| T2w_vs_same | label_strict | logistic_regression | 0.458-0.911 (2 of 2) | 0.559-0.911 (2 of 2) | = headline (not a model input) |
| T2w_vs_same | label_strict | gradient_boosting_tuned | 0.580-0.922 (2 of 2) | 0.580-0.867 (2 of 2) | = headline (not a model input) |
| T2w_vs_same | label_broad | logistic_regression | 0.312-1.000 (4 of 4) | 0.375-1.000 (4 of 4) | = headline (not a model input) |
| T2w_vs_same | label_broad | gradient_boosting_tuned | 0.000-1.000 (4 of 4) | 0.000-1.000 (4 of 4) | = headline (not a model input) |
| T2open_vs_same | label_standard | logistic_regression | 0.614-0.920 (4 of 4) | 0.500-0.897 (4 of 4) | = headline (not a model input) |
| T2open_vs_same | label_standard | gradient_boosting_tuned | 0.752-1.000 (4 of 4) | 0.691-0.873 (4 of 4) | = headline (not a model input) |
| T2open_vs_same | label_strict | logistic_regression | 0.792-0.835 (2 of 2) | 0.816-0.907 (2 of 2) | = headline (not a model input) |
| T2open_vs_same | label_strict | gradient_boosting_tuned | 0.748-0.943 (2 of 2) | 0.686-0.890 (2 of 2) | = headline (not a model input) |
| T2open_vs_same | label_broad | logistic_regression | 0.619-0.920 (4 of 4) | 0.480-0.895 (4 of 4) | = headline (not a model input) |
| T2open_vs_same | label_broad | gradient_boosting_tuned | 0.812-1.000 (4 of 4) | 0.745-0.890 (4 of 4) | = headline (not a model input) |

## 4. Folds and n+ (v1.4.0, precise, logistic regression)

- label_standard T1s: `loco:bubblemaps-military-cluster` n+=114 = 0.312; `loco:maduro-2026-01` n+=5 = 0.729; `loco:nobel-peace-2025` n+=8 = 0.554; `loco:zachxbt-axiom-2026-02` n+=10 = 0.419
- label_standard T2s_vs_same: `loco:bubblemaps-military-cluster` n+=114 = 0.810; `loco:maduro-2026-01` n+=5 = 1.000; `loco:nobel-peace-2025` n+=8 = 0.375; `loco:zachxbt-axiom-2026-02` n+=10 = 0.955
- label_standard T2w_vs_same: `loco:bubblemaps-military-cluster` n+=114 = 0.744; `loco:maduro-2026-01` n+=5 = 1.000; `loco:nobel-peace-2025` n+=8 = 0.375; `loco:zachxbt-axiom-2026-02` n+=10 = 0.920
- label_standard T2open_vs_same: `loco:bubblemaps-military-cluster` n+=114 = 0.614; `loco:maduro-2026-01` n+=5 = 0.920; `loco:nobel-peace-2025` n+=8 = 0.688; `loco:zachxbt-axiom-2026-02` n+=10 = 0.833
- label_strict T1s: `loco:bubblemaps-military-cluster` n+=8 = 0.144; `loco:maduro-2026-01` n+=1 (not evaluable) = 1.000; `loco:zachxbt-axiom-2026-02` n+=9 = 0.440
- label_strict T2s_vs_same: `loco:bubblemaps-military-cluster` n+=8 = 0.768; `loco:zachxbt-axiom-2026-02` n+=9 = 0.950
- label_strict T2w_vs_same: `loco:bubblemaps-military-cluster` n+=8 = 0.458; `loco:zachxbt-axiom-2026-02` n+=9 = 0.911
- label_strict T2open_vs_same: `loco:bubblemaps-military-cluster` n+=8 = 0.792; `loco:zachxbt-axiom-2026-02` n+=9 = 0.835
- label_broad T1s: `loco:bubblemaps-military-cluster` n+=114 = 0.319; `loco:maduro-2026-01` n+=5 = 0.725; `loco:nobel-peace-2025` n+=8 = 0.525; `loco:zachxbt-axiom-2026-02` n+=10 = 0.416
- label_broad T2s_vs_same: `loco:bubblemaps-military-cluster` n+=114 = 0.832; `loco:maduro-2026-01` n+=5 = 1.000; `loco:nobel-peace-2025` n+=8 = 0.312; `loco:zachxbt-axiom-2026-02` n+=10 = 0.946
- label_broad T2w_vs_same: `loco:bubblemaps-military-cluster` n+=114 = 0.772; `loco:maduro-2026-01` n+=5 = 1.000; `loco:nobel-peace-2025` n+=8 = 0.312; `loco:zachxbt-axiom-2026-02` n+=10 = 0.910
- label_broad T2open_vs_same: `loco:bubblemaps-military-cluster` n+=114 = 0.619; `loco:maduro-2026-01` n+=5 = 0.920; `loco:nobel-peace-2025` n+=8 = 0.672; `loco:zachxbt-axiom-2026-02` n+=10 = 0.836

## 5. A55 rows (precise, label_standard)

- T2s_vs_same (age_matched): 320 rows, 140 alleged positions, other-side control rows 0; univariate AUC first_price_usdc 0.5293, share_on_this_ladder_market 0.8964, prior_net_long_win_rate 0.922
- T2w_vs_same (winrate_matched): 256 rows, 140 alleged positions, other-side control rows 0; univariate AUC first_price_usdc 0.534, share_on_this_ladder_market 0.8964, prior_net_long_win_rate 0.8317
- T2open_vs_same (open): 606 rows, 140 alleged positions, other-side control rows 0; univariate AUC first_price_usdc 0.5925, share_on_this_ladder_market 0.8964, prior_net_long_win_rate 0.9156

# Run 12 report (2026-11-30): PMITC v1.3.0, pre-registered amendments A50-A54

v1.3.0 computes the amendments pre-registered for v1.3 (A50-A54), after the owner decisions of 2026-11-29 (CL0079 unchanged, the A48 ceasefire cut kept, the strict column kept per fold with n+). Every rule was committed before the tables it governs were computed; one rebuild of everything downstream and one benchmark run. Three dated notes record what the amendments left open or got wrong:
- the note to A53 fixes its scope, combination rule and volume basis;
- the note to A52 corrects A52's rationale (the "44 of 140" figure was a counting error);
- the owner decisions note.

No claim was edited. Nothing was uploaded, and the branch is not tagged.

## 1. Before/after benchmark tables (v1.2.1 vs v1.3.0)

Precise cut, reliable markets, alleged positions as positives.
- **v1.2.1 cells:** range over all leave-one-group-out folds (number of folds).
- **v1.3.0 cells:** range over evaluable folds (A51: at least 5 positives of the label set in the test group), shown as (evaluable of all folds).
- **No time split** in either version for these tasks.
- **Headline T2 tasks (A52, `*_same_side`)** are compared with the v1.2.1 task of the same control design on all alleged episodes.


### label_standard

| v1.3.0 task (v1.2.1 task) | Model | v1.2.1 | v1.3.0 |
|---|---|---|---|
| T1s (T1s; headline) | prevalence | 0.020-0.148 (4) | 0.020-0.148 (4 of 4) |
| T1s (T1s; headline) | gate1_rule | 0.216-0.844 (4) | 0.216-0.844 (4 of 4) |
| T1s (T1s; headline) | account_age_heuristic | 0.088-0.696 (4) | 0.088-0.696 (4 of 4) |
| T1s (T1s; headline) | logistic_regression | 0.312-0.729 (4) | 0.312-0.729 (4 of 4) |
| T1s (T1s; headline) | gradient_boosting_tuned | 0.128-0.975 (4) | 0.128-0.975 (4 of 4) |
| T2s_same_side (T2s; headline) | prevalence | 0.500-0.500 (4) | 0.500-0.500 (2 of 4) |
| T2s_same_side (T2s; headline) | gate1_rule | 0.706-0.994 (4) | 0.635-0.819 (2 of 4) |
| T2s_same_side (T2s; headline) | account_age_heuristic | 0.566-0.645 (4) | 0.590-0.609 (2 of 4) |
| T2s_same_side (T2s; headline) | logistic_regression | 0.552-1.000 (4) | 0.765-0.832 (2 of 4) |
| T2s_same_side (T2s; headline) | gradient_boosting_tuned | 0.552-1.000 (4) | 0.829-0.948 (2 of 4) |
| T2w_same_side (T2w; headline) | prevalence | 0.500-0.500 (4) | 0.500-0.500 (2 of 4) |
| T2w_same_side (T2w; headline) | gate1_rule | 0.716-1.000 (4) | 0.620-0.862 (2 of 4) |
| T2w_same_side (T2w; headline) | account_age_heuristic | 0.464-0.700 (4) | 0.525-0.723 (2 of 4) |
| T2w_same_side (T2w; headline) | logistic_regression | 0.450-1.000 (4) | 0.710-0.844 (2 of 4) |
| T2w_same_side (T2w; headline) | gradient_boosting_tuned | 0.583-1.000 (4) | 0.864-0.920 (2 of 4) |
| T2open_same_side (T2open; headline) | prevalence | 0.500-0.500 (4) | 0.500-0.500 (3 of 4) |
| T2open_same_side (T2open; headline) | gate1_rule | 0.821-0.972 (4) | 0.827-0.926 (3 of 4) |
| T2open_same_side (T2open; headline) | account_age_heuristic | 0.783-0.977 (4) | 0.784-0.950 (3 of 4) |
| T2open_same_side (T2open; headline) | logistic_regression | 0.655-0.963 (4) | 0.665-0.851 (3 of 4) |
| T2open_same_side (T2open; headline) | gradient_boosting_tuned | 0.792-0.995 (4) | 0.787-0.936 (3 of 4) |
| T2s (T2s; secondary) | prevalence | 0.500-0.500 (4) | 0.500-0.500 (4 of 4) |
| T2s (T2s; secondary) | gate1_rule | 0.706-0.994 (4) | 0.697-0.994 (4 of 4) |
| T2s (T2s; secondary) | account_age_heuristic | 0.566-0.645 (4) | 0.569-0.645 (4 of 4) |
| T2s (T2s; secondary) | logistic_regression | 0.552-1.000 (4) | 0.552-1.000 (4 of 4) |
| T2s (T2s; secondary) | gradient_boosting_tuned | 0.552-1.000 (4) | 0.375-1.000 (4 of 4) |
| T2w (T2w; secondary) | prevalence | 0.500-0.500 (4) | 0.500-0.500 (4 of 4) |
| T2w (T2w; secondary) | gate1_rule | 0.716-1.000 (4) | 0.716-1.000 (4 of 4) |
| T2w (T2w; secondary) | account_age_heuristic | 0.464-0.700 (4) | 0.464-0.700 (4 of 4) |
| T2w (T2w; secondary) | logistic_regression | 0.450-1.000 (4) | 0.450-1.000 (4 of 4) |
| T2w (T2w; secondary) | gradient_boosting_tuned | 0.583-1.000 (4) | 0.575-1.000 (4 of 4) |
| T2open (T2open; secondary) | prevalence | 0.500-0.500 (4) | 0.500-0.500 (4 of 4) |
| T2open (T2open; secondary) | gate1_rule | 0.821-0.972 (4) | 0.819-0.972 (4 of 4) |
| T2open (T2open; secondary) | account_age_heuristic | 0.783-0.977 (4) | 0.778-0.977 (4 of 4) |
| T2open (T2open; secondary) | logistic_regression | 0.655-0.963 (4) | 0.673-0.967 (4 of 4) |
| T2open (T2open; secondary) | gradient_boosting_tuned | 0.792-0.995 (4) | 0.790-0.977 (4 of 4) |
| T1 (T1; secondary) | prevalence | 0.001-0.005 (4) | 0.001-0.005 (4 of 4) |
| T1 (T1; secondary) | gate1_rule | 0.052-0.830 (4) | 0.052-0.830 (4 of 4) |
| T1 (T1; secondary) | account_age_heuristic | 0.002-0.058 (4) | 0.002-0.058 (4 of 4) |
| T1 (T1; secondary) | logistic_regression | 0.180-0.908 (4) | 0.180-0.908 (4 of 4) |
| T2 (T2; secondary) | prevalence | 0.500-0.500 (4) | 0.500-0.500 (4 of 4) |
| T2 (T2; secondary) | gate1_rule | 0.835-0.990 (4) | 0.827-0.990 (4 of 4) |
| T2 (T2; secondary) | account_age_heuristic | 0.788-0.980 (4) | 0.783-0.980 (4 of 4) |
| T2 (T2; secondary) | logistic_regression | 0.686-0.969 (4) | 0.671-0.969 (4 of 4) |
| T3 (T3; secondary) | prevalence | 0.500-0.500 (3) | 0.500-0.500 (1 of 3) |
| T3 (T3; secondary) | gate1_rule | 0.333-1.000 (3) | 0.863-0.863 (1 of 3) |
| T3 (T3; secondary) | logistic_regression | 1.000-1.000 (3) | 1.000-1.000 (1 of 3) |
| T3 (T3; secondary) | gradient_boosting_tuned | 0.500-1.000 (3) | 0.500-0.500 (1 of 3) |
| T3b (T3b; secondary) | prevalence | 0.500-0.500 (4) | 0.500-0.500 (1 of 4) |
| T3b (T3b; secondary) | gate1_rule | 0.200-1.000 (4) | 0.503-0.503 (1 of 4) |
| T3b (T3b; secondary) | logistic_regression | 0.900-1.000 (4) | 0.987-0.987 (1 of 4) |
| T3b (T3b; secondary) | gradient_boosting_tuned | 0.950-1.000 (4) | 0.965-0.965 (1 of 4) |

### label_strict

| v1.3.0 task (v1.2.1 task) | Model | v1.2.1 | v1.3.0 |
|---|---|---|---|
| T1s (T1s; headline) | prevalence | 0.004-0.059 (3) | 0.004-0.024 (2 of 3) |
| T1s (T1s; headline) | gate1_rule | 0.090-1.000 (3) | 0.090-0.308 (2 of 3) |
| T1s (T1s; headline) | account_age_heuristic | 0.043-0.333 (3) | 0.043-0.105 (2 of 3) |
| T1s (T1s; headline) | logistic_regression | 0.144-1.000 (3) | 0.144-0.440 (2 of 3) |
| T1s (T1s; headline) | gradient_boosting_tuned | 0.073-1.000 (3) | 0.073-0.203 (2 of 3) |
| T2s_same_side (T2s; headline) | prevalence | 0.500-0.500 (3) | 0.500-0.500 (2 of 2) |
| T2s_same_side (T2s; headline) | gate1_rule | 0.744-1.000 (3) | 0.635-0.869 (2 of 2) |
| T2s_same_side (T2s; headline) | account_age_heuristic | 0.100-0.566 (3) | 0.472-0.609 (2 of 2) |
| T2s_same_side (T2s; headline) | logistic_regression | 0.774-1.000 (3) | 0.763-0.765 (2 of 2) |
| T2s_same_side (T2s; headline) | gradient_boosting_tuned | 0.920-1.000 (3) | 0.826-0.948 (2 of 2) |
| T2w_same_side (T2w; headline) | prevalence | 0.500-0.500 (3) | 0.500-0.500 (2 of 2) |
| T2w_same_side (T2w; headline) | gate1_rule | 0.752-1.000 (3) | 0.620-0.778 (2 of 2) |
| T2w_same_side (T2w; headline) | account_age_heuristic | 0.000-0.459 (3) | 0.525-0.764 (2 of 2) |
| T2w_same_side (T2w; headline) | logistic_regression | 0.809-1.000 (3) | 0.615-0.710 (2 of 2) |
| T2w_same_side (T2w; headline) | gradient_boosting_tuned | 0.885-1.000 (3) | 0.742-0.920 (2 of 2) |
| T2open_same_side (T2open; headline) | prevalence | 0.500-0.500 (3) | 0.500-0.500 (2 of 2) |
| T2open_same_side (T2open; headline) | gate1_rule | 0.849-1.000 (3) | 0.851-0.862 (2 of 2) |
| T2open_same_side (T2open; headline) | account_age_heuristic | 0.766-1.000 (3) | 0.765-0.884 (2 of 2) |
| T2open_same_side (T2open; headline) | logistic_regression | 0.834-1.000 (3) | 0.824-0.828 (2 of 2) |
| T2open_same_side (T2open; headline) | gradient_boosting_tuned | 0.827-1.000 (3) | 0.864-0.942 (2 of 2) |
| T2s (T2s; secondary) | prevalence | 0.500-0.500 (3) | 0.500-0.500 (2 of 3) |
| T2s (T2s; secondary) | gate1_rule | 0.744-1.000 (3) | 0.736-0.869 (2 of 3) |
| T2s (T2s; secondary) | account_age_heuristic | 0.100-0.566 (3) | 0.472-0.569 (2 of 3) |
| T2s (T2s; secondary) | logistic_regression | 0.774-1.000 (3) | 0.772-0.878 (2 of 3) |
| T2s (T2s; secondary) | gradient_boosting_tuned | 0.920-1.000 (3) | 0.907-0.976 (2 of 3) |
| T2w (T2w; secondary) | prevalence | 0.500-0.500 (3) | 0.500-0.500 (2 of 3) |
| T2w (T2w; secondary) | gate1_rule | 0.752-1.000 (3) | 0.752-0.889 (2 of 3) |
| T2w (T2w; secondary) | account_age_heuristic | 0.000-0.459 (3) | 0.432-0.459 (2 of 3) |
| T2w (T2w; secondary) | logistic_regression | 0.809-1.000 (3) | 0.809-0.856 (2 of 3) |
| T2w (T2w; secondary) | gradient_boosting_tuned | 0.885-1.000 (3) | 0.885-0.952 (2 of 3) |
| T2open (T2open; secondary) | prevalence | 0.500-0.500 (3) | 0.500-0.500 (2 of 3) |
| T2open (T2open; secondary) | gate1_rule | 0.849-1.000 (3) | 0.851-0.854 (2 of 3) |
| T2open (T2open; secondary) | account_age_heuristic | 0.766-1.000 (3) | 0.765-0.867 (2 of 3) |
| T2open (T2open; secondary) | logistic_regression | 0.834-1.000 (3) | 0.838-0.845 (2 of 3) |
| T2open (T2open; secondary) | gradient_boosting_tuned | 0.827-1.000 (3) | 0.843-0.944 (2 of 3) |
| T1 (T1; secondary) | prevalence | 0.000-0.003 (3) | 0.000-0.003 (2 of 3) |
| T1 (T1; secondary) | gate1_rule | 0.005-0.500 (3) | 0.005-0.304 (2 of 3) |
| T1 (T1; secondary) | account_age_heuristic | 0.000-0.032 (3) | 0.000-0.032 (2 of 3) |
| T1 (T1; secondary) | logistic_regression | 0.071-1.000 (3) | 0.071-0.444 (2 of 3) |
| T2 (T2; secondary) | prevalence | 0.500-0.500 (3) | 0.500-0.500 (2 of 3) |
| T2 (T2; secondary) | gate1_rule | 0.855-1.000 (3) | 0.854-0.891 (2 of 3) |
| T2 (T2; secondary) | account_age_heuristic | 0.783-1.000 (3) | 0.782-0.880 (2 of 3) |
| T2 (T2; secondary) | logistic_regression | 0.839-1.000 (3) | 0.833-0.843 (2 of 3) |
| T3 (T3; secondary) | prevalence | 0.500-0.500 (2) | none evaluable (0 of 2) |
| T3 (T3; secondary) | gate1_rule | 0.200-0.975 (2) | none evaluable (0 of 2) |
| T3 (T3; secondary) | logistic_regression | 1.000-1.000 (2) | none evaluable (0 of 2) |
| T3 (T3; secondary) | gradient_boosting_tuned | 0.500-1.000 (2) | none evaluable (0 of 2) |
| T3b (T3b; secondary) | prevalence | 0.500-0.500 (3) | none evaluable (0 of 3) |
| T3b (T3b; secondary) | gate1_rule | 0.200-1.000 (3) | none evaluable (0 of 3) |
| T3b (T3b; secondary) | logistic_regression | 1.000-1.000 (3) | none evaluable (0 of 3) |
| T3b (T3b; secondary) | gradient_boosting_tuned | 0.971-1.000 (3) | none evaluable (0 of 3) |

### label_broad

| v1.3.0 task (v1.2.1 task) | Model | v1.2.1 | v1.3.0 |
|---|---|---|---|
| T1s (T1s; headline) | prevalence | 0.020-0.148 (4) | 0.020-0.148 (4 of 4) |
| T1s (T1s; headline) | gate1_rule | 0.216-0.844 (4) | 0.216-0.844 (4 of 4) |
| T1s (T1s; headline) | account_age_heuristic | 0.088-0.696 (4) | 0.088-0.696 (4 of 4) |
| T1s (T1s; headline) | logistic_regression | 0.319-0.725 (4) | 0.319-0.725 (4 of 4) |
| T1s (T1s; headline) | gradient_boosting_tuned | 0.137-0.925 (4) | 0.137-0.925 (4 of 4) |
| T2s_same_side (T2s; headline) | prevalence | 0.500-0.500 (4) | 0.500-0.500 (2 of 4) |
| T2s_same_side (T2s; headline) | gate1_rule | 0.706-0.994 (4) | 0.635-0.819 (2 of 4) |
| T2s_same_side (T2s; headline) | account_age_heuristic | 0.566-0.645 (4) | 0.590-0.609 (2 of 4) |
| T2s_same_side (T2s; headline) | logistic_regression | 0.521-1.000 (4) | 0.765-0.855 (2 of 4) |
| T2s_same_side (T2s; headline) | gradient_boosting_tuned | 0.406-1.000 (4) | 0.814-0.948 (2 of 4) |
| T2w_same_side (T2w; headline) | prevalence | 0.500-0.500 (4) | 0.500-0.500 (2 of 4) |
| T2w_same_side (T2w; headline) | gate1_rule | 0.716-1.000 (4) | 0.620-0.862 (2 of 4) |
| T2w_same_side (T2w; headline) | account_age_heuristic | 0.464-0.700 (4) | 0.525-0.723 (2 of 4) |
| T2w_same_side (T2w; headline) | logistic_regression | 0.442-1.000 (4) | 0.680-0.860 (2 of 4) |
| T2w_same_side (T2w; headline) | gradient_boosting_tuned | 0.375-1.000 (4) | 0.858-0.860 (2 of 4) |
| T2open_same_side (T2open; headline) | prevalence | 0.500-0.500 (4) | 0.500-0.500 (3 of 4) |
| T2open_same_side (T2open; headline) | gate1_rule | 0.821-0.972 (4) | 0.827-0.926 (3 of 4) |
| T2open_same_side (T2open; headline) | account_age_heuristic | 0.783-0.977 (4) | 0.784-0.950 (3 of 4) |
| T2open_same_side (T2open; headline) | logistic_regression | 0.655-0.967 (4) | 0.669-0.849 (3 of 4) |
| T2open_same_side (T2open; headline) | gradient_boosting_tuned | 0.841-1.000 (4) | 0.757-0.913 (3 of 4) |
| T2s (T2s; secondary) | prevalence | 0.500-0.500 (4) | 0.500-0.500 (4 of 4) |
| T2s (T2s; secondary) | gate1_rule | 0.706-0.994 (4) | 0.697-0.994 (4 of 4) |
| T2s (T2s; secondary) | account_age_heuristic | 0.566-0.645 (4) | 0.569-0.645 (4 of 4) |
| T2s (T2s; secondary) | logistic_regression | 0.521-1.000 (4) | 0.521-1.000 (4 of 4) |
| T2s (T2s; secondary) | gradient_boosting_tuned | 0.406-1.000 (4) | 0.469-1.000 (4 of 4) |
| T2w (T2w; secondary) | prevalence | 0.500-0.500 (4) | 0.500-0.500 (4 of 4) |
| T2w (T2w; secondary) | gate1_rule | 0.716-1.000 (4) | 0.716-1.000 (4 of 4) |
| T2w (T2w; secondary) | account_age_heuristic | 0.464-0.700 (4) | 0.464-0.700 (4 of 4) |
| T2w (T2w; secondary) | logistic_regression | 0.442-1.000 (4) | 0.442-1.000 (4 of 4) |
| T2w (T2w; secondary) | gradient_boosting_tuned | 0.375-1.000 (4) | 0.400-1.000 (4 of 4) |
| T2open (T2open; secondary) | prevalence | 0.500-0.500 (4) | 0.500-0.500 (4 of 4) |
| T2open (T2open; secondary) | gate1_rule | 0.821-0.972 (4) | 0.819-0.972 (4 of 4) |
| T2open (T2open; secondary) | account_age_heuristic | 0.783-0.977 (4) | 0.778-0.977 (4 of 4) |
| T2open (T2open; secondary) | logistic_regression | 0.655-0.967 (4) | 0.676-0.967 (4 of 4) |
| T2open (T2open; secondary) | gradient_boosting_tuned | 0.841-1.000 (4) | 0.816-1.000 (4 of 4) |
| T1 (T1; secondary) | prevalence | 0.001-0.005 (4) | 0.001-0.005 (4 of 4) |
| T1 (T1; secondary) | gate1_rule | 0.052-0.830 (4) | 0.052-0.830 (4 of 4) |
| T1 (T1; secondary) | account_age_heuristic | 0.002-0.058 (4) | 0.002-0.058 (4 of 4) |
| T1 (T1; secondary) | logistic_regression | 0.185-0.853 (4) | 0.185-0.853 (4 of 4) |
| T2 (T2; secondary) | prevalence | 0.500-0.500 (4) | 0.500-0.500 (4 of 4) |
| T2 (T2; secondary) | gate1_rule | 0.835-0.990 (4) | 0.827-0.990 (4 of 4) |
| T2 (T2; secondary) | account_age_heuristic | 0.788-0.980 (4) | 0.783-0.980 (4 of 4) |
| T2 (T2; secondary) | logistic_regression | 0.689-0.969 (4) | 0.661-0.969 (4 of 4) |
| T3 (T3; secondary) | prevalence | 0.500-0.500 (3) | 0.500-0.500 (1 of 3) |
| T3 (T3; secondary) | gate1_rule | 0.333-1.000 (3) | 0.863-0.863 (1 of 3) |
| T3 (T3; secondary) | logistic_regression | 0.833-1.000 (3) | 0.998-0.998 (1 of 3) |
| T3 (T3; secondary) | gradient_boosting_tuned | 0.500-1.000 (3) | 0.500-0.500 (1 of 3) |
| T3b (T3b; secondary) | prevalence | 0.500-0.500 (4) | 0.500-0.500 (1 of 4) |
| T3b (T3b; secondary) | gate1_rule | 0.200-1.000 (4) | 0.503-0.503 (1 of 4) |
| T3b (T3b; secondary) | logistic_regression | 0.900-1.000 (4) | 0.986-0.986 (1 of 4) |
| T3b (T3b; secondary) | gradient_boosting_tuned | 0.962-1.000 (4) | 0.962-0.962 (1 of 4) |

### Folds and n+ (v1.3.0, precise, logistic regression)

- label_standard T1s: `loco:bubblemaps-military-cluster` n+=114 = 0.312; `loco:maduro-2026-01` n+=5 = 0.729; `loco:nobel-peace-2025` n+=8 = 0.554; `loco:zachxbt-axiom-2026-02` n+=10 = 0.419
- label_standard T2s_same_side: `loco:bubblemaps-military-cluster` n+=109 = 0.832; `loco:maduro-2026-01` n+=1 (not evaluable) = 1.000; `loco:nobel-peace-2025` n+=4 (not evaluable) = 0.375; `loco:zachxbt-axiom-2026-02` n+=5 = 0.765
- label_standard T2w_same_side: `loco:bubblemaps-military-cluster` n+=106 = 0.844; `loco:maduro-2026-01` n+=1 (not evaluable) = 1.000; `loco:nobel-peace-2025` n+=3 (not evaluable) = 0.083; `loco:zachxbt-axiom-2026-02` n+=5 = 0.710
- label_standard T2open_same_side: `loco:bubblemaps-military-cluster` n+=112 = 0.851; `loco:maduro-2026-01` n+=3 (not evaluable) = 0.938; `loco:nobel-peace-2025` n+=8 = 0.665; `loco:zachxbt-axiom-2026-02` n+=9 = 0.832
- label_standard T3: `loco:bubblemaps-military-cluster` n+=17 = 1.000; `loco:maduro-2026-01` n+=2 (not evaluable) = 1.000; `loco:nobel-peace-2025` n+=1 (not evaluable) = 1.000
- label_strict T1s: `loco:bubblemaps-military-cluster` n+=8 = 0.144; `loco:maduro-2026-01` n+=1 (not evaluable) = 1.000; `loco:zachxbt-axiom-2026-02` n+=9 = 0.440
- label_strict T2s_same_side: `loco:bubblemaps-military-cluster` n+=8 = 0.763; `loco:zachxbt-axiom-2026-02` n+=5 = 0.765
- label_strict T2w_same_side: `loco:bubblemaps-military-cluster` n+=7 = 0.615; `loco:zachxbt-axiom-2026-02` n+=5 = 0.710
- label_strict T2open_same_side: `loco:bubblemaps-military-cluster` n+=8 = 0.824; `loco:zachxbt-axiom-2026-02` n+=8 = 0.828
- label_strict T3: `loco:bubblemaps-military-cluster` n+=4 (not evaluable) = 1.000; `loco:maduro-2026-01` n+=1 (not evaluable) = 1.000
- label_broad T1s: `loco:bubblemaps-military-cluster` n+=114 = 0.319; `loco:maduro-2026-01` n+=5 = 0.725; `loco:nobel-peace-2025` n+=8 = 0.525; `loco:zachxbt-axiom-2026-02` n+=10 = 0.416
- label_broad T2s_same_side: `loco:bubblemaps-military-cluster` n+=109 = 0.855; `loco:maduro-2026-01` n+=1 (not evaluable) = 1.000; `loco:nobel-peace-2025` n+=4 (not evaluable) = 0.375; `loco:zachxbt-axiom-2026-02` n+=5 = 0.765
- label_broad T2w_same_side: `loco:bubblemaps-military-cluster` n+=106 = 0.860; `loco:maduro-2026-01` n+=1 (not evaluable) = 1.000; `loco:nobel-peace-2025` n+=3 (not evaluable) = 0.083; `loco:zachxbt-axiom-2026-02` n+=5 = 0.680
- label_broad T2open_same_side: `loco:bubblemaps-military-cluster` n+=112 = 0.849; `loco:maduro-2026-01` n+=3 (not evaluable) = 0.927; `loco:nobel-peace-2025` n+=8 = 0.669; `loco:zachxbt-axiom-2026-02` n+=9 = 0.825
- label_broad T3: `loco:bubblemaps-military-cluster` n+=17 = 0.998; `loco:maduro-2026-01` n+=2 (not evaluable) = 0.833; `loco:nobel-peace-2025` n+=1 (not evaluable) = 1.000

### Wallet-level secondary (precise, logistic regression; time split kept, A54)

- label_standard T1s: v1.2.1 0.227-0.942 (6), time split 0.840; v1.3.0 0.227-0.942 (6 of 6), time split 0.840
- label_standard T2s: v1.2.1 0.494-0.932 (6), time split 0.847; v1.3.0 0.488-0.934 (6 of 6), time split 0.846
- label_strict T1s: v1.2.1 0.067-0.804 (4), time split 0.917; v1.3.0 0.067-0.804 (3 of 4), time split 0.917
- label_strict T2s: v1.2.1 0.494-0.777 (4), time split 0.796; v1.3.0 0.488-0.770 (3 of 4), time split 0.797
- label_broad T1s: v1.2.1 0.256-0.944 (6), time split 0.827; v1.3.0 0.256-0.944 (6 of 6), time split 0.827
- label_broad T2s: v1.2.1 0.435-0.936 (6), time split 0.797; v1.3.0 0.429-0.935 (6 of 6), time split 0.797

T3 over all matched case markets: v1.2.1 443 case vs 2089 twins; v1.3.0 484 case vs 2292 twins. Logistic regression v1.2.1 0.583-1.000 (6), time split 0.878; v1.3.0 0.504-0.980 (5 of 6), time split 0.825.

### Reading the tables
- **A51 shrinks every T2 headline to 2 or 3 evaluable folds.** Even for `label_standard`, the same-side tasks keep only `bubblemaps-military-cluster` (n+ = 109) and `zachxbt-axiom-2026-02` (n+ = 5), and T2open_same_side also keeps `nobel-peace-2025`. Strict keeps the same 2 groups everywhere. The Maduro fold disappears from the strict same-side tasks (its one alleged episode has no same-side control), and it is not evaluable elsewhere (n+ = 1).
- **Against same-side controls only (A52), the models still beat Gate 1 and account age in T2s** (`label_standard`: logistic regression 0.765-0.832, tuned GB 0.829-0.948, Gate 1 0.635-0.819, account age 0.590-0.609). Two folds, and one of them holds 109 of the positives: this is not evidence of a general detector.
- **Small folds no longer set the ranges.** In strict, the 1.000 maxima of v1.2.1 came from the Maduro fold (n+ = 1). Under A51 that fold is not evaluable, so the strict T1s range for logistic regression falls from 0.144-1.000 to 0.144-0.440.
- **The secondary T2s/T2w on all alleged episodes** keep their v1.2.1 ranges within about 0.01 for Gate 1, account age and logistic regression. Tuned GB moves more (`label_standard` T2s: 0.552 → 0.375 at the low end) because the controls differ between builds (section 3).
- **T1s is unchanged** (all `label_standard` folds evaluable, identical values): T1s does not use controls.
- **T3 and T3b per label set are nearly empty under A51** (1 evaluable fold for standard and broad, 0 for strict). T3 over all matched case markets keeps 5 of 6 folds: 484 case markets against 2,292 twins (v1.2.1: 443 against 2,089); logistic regression 0.504-0.980, time split 0.825 (v1.2.1: 0.583-1.000, 0.878).
- **The wallet-level secondary results keep the time split (A54)** and change by at most 0.006.

## 2. Coverage

### A53: twins after the tape end
| | Rows / markets |
|---|---|
| Case-market rows with no Polymarket-v1 category before v1.3.0 | 203 |
| ... ending after the tape end (A53 scope, note to A53) | 127 |
| ... ending inside the tape period but missing from it (outside A53) | 76 (spotify-wrapped-2025 26, nobel-peace-2025 14, fed-chair-nomination-2026 12, zachxbt-axiom-2026-02 12, google-yis-2025 9, pope-conclave-2025 3) |
| In-scope rows matched | **61** (ballon-dor-2026 19, world-cup-2026-06 37, nvidia-ceo-return-2026-11 4, mstr-btc-sale 1) |
| ... unmatched: zero volume in the cached Gamma record | 65 (ballon-dor-2026 46, survivor-50-2026 16, bubblemaps-military-cluster 1, fed-chair-nomination-2026 1, us-iran-strike-2026-02-28 1) |
| ... unmatched: no eligible twin | 1 |
| New twins | 305 (Sports 280, Tech 20, Crypto 5; ladder step exact 205, adjacent band 90, adjacent decile 10) |
| Twins in total | 2,791 for 525 case markets (v1.2.1: 2,486 for 464) |

- **Of the 203 rows, 61 now have twins.** 65 in-scope rows stay unmatched only because their cached Gamma records (fetched in earlier runs, before the markets traded) show zero volume; A22 does not match zero-volume case markets, and this was not changed after the result was seen (v1.4 proposal P2).
- **Tag map.** 3,074 tags were seen on the 127 in-scope case markets and the 4,868,662 post-tape candidates: 533 mapped, **2,541 unmapped** (administrative tags, and labels that are not a Polymarket-v1 category). On the case markets, 8 tags are unmapped (Ballon d'Or, FIFA, Jensen Huang, NVIDIA Earnings, MicroStrategy, HFC, Hide From New, Parent For Derivative); every in-scope case market still had at least one mapped tag.
- **Snapshots.** Gamma: 10,257 pages, 1,025,621 events, 2.1 GB (`logs/gamma_snapshot_20261129.csv`). Data API: 305 twin markets, 469,047 rows, pulled 2026-11-29, and the 267 case markets, 2,231,433 rows, pulled 2026-11-28 (`logs/data_api_snapshot_20261129.csv`). Raw files are in `out/snapshots/`, outside git (each listed with SHA-256).
- **Twin fills.** 13,385,415 legs (v1.2.1: 12,916,368): the tape part is byte-identical; the Data API part adds the 469,047 legs. `label_other` loses 112 Data API legs that now fall in twin markets.
- **What `release_safe` loses.** It withholds every `data_api_v2` fill part: the case part (2,131,706 legs), the new twin part (469,047 legs, all fills of the 305 A53 twins) and the `label_other` part. The derived tables (positions, minute paths, hard negatives) for those twins stay in `release_safe`; only their fills are missing. `scripts/rebuild_data_api_fills.py` now also rebuilds the twin part (it did not before), but the rebuilt parts lack the econ columns (pre-existing).

### A50: deterministic outcome labels
- Rows compared: 26,768 distinct (version, design, case, role, wallet, market, token) rows present in both builds.
- **`n_prior_markets`: 0 cells changed.**
- **`prior_net_long_win_rate`: 623 cells changed**, all on control rows (420 other-side, 203 same-side), by at most 0.029 (`logs/a50_changes.csv`).
- **A33 win-rate band assignments: 0 changed.**
- About 2,265 rows exist in only one of the two builds. They are not an A50 effect: control selection is not reproducible (section 3).

### A52: episodes kept and dropped
Kept = alleged episodes with at least one same-side control (headline T2, A52); precise cut, reliable markets.

| Label set | Design | In label set | Kept | Dropped |
|---|---|---|---|---|
| label_standard | age_matched | 140 | 122 | 18 |
| label_standard | winrate_matched | 140 | 117 | 23 |
| label_standard | open | 140 | 135 | 5 |
| label_strict | age_matched | 21 | 16 | 5 |
| label_strict | winrate_matched | 21 | 14 | 7 |
| label_strict | open | 21 | 19 | 2 |
| label_broad | age_matched | 142 | 123 | 19 |
| label_broad | winrate_matched | 142 | 118 | 24 |
| label_broad | open | 142 | 136 | 6 |

### Other counts
- Positions: 15,264,694 rows (v1.2.1: 15,158,094). Case and placebo position rows are identical; twin positions rose by 106,600 (precise 1,690,505 → 1,762,693; day 1,632,665 → 1,667,077). Directional positions in case and placebo markets differ by 1-2 rows (most likely floating-point summation order at the 1e-6 threshold; not confirmed).
- Hard negatives: 11,593 → 11,631 (+37 twin look-alike losers in A53 twins; +1 case look-alike loser, consistent with the directional ±1-row difference).
- Claims, cases, wallets, label sets, claim_positions, markets: unchanged.

## 3. Reproducibility
- **Byte-identical to v1.2.1:** the case-market fill parts (including the Data API part), the placebo parts and the tape twin part.
- **Known answers (A40), exact:** Maduro 436,759.61 Yes shares for 32,538.34 USDC; AlphaRaccoon 10,650.04 USDC.
- **Control selection is not reproducible.** Two back-to-back runs of `episodes.py precise standard` on identical inputs gave different controls: 1,975 of 9,211 control rows (21%) differ.
  - The cause is seeded sampling (`rng.choice`) over candidate rows whose order comes from a DuckDB query without `ORDER BY`, and `nlargest` ties.
  - The suspected episodes are identical; the controls drawn for them vary, so T2 results carry run-to-run noise. This affects v1.2.1 as much as v1.3.0.
  - Not fixed here (v1.4 proposal P1).
- **A52 rationale corrected.** The "44 of 140" figure was a counting error (note to A52).

## 3b. Gates and checks
| Copy | Result |
|---|---|
| `release/` | 124 passed (3 new gates: A51 evaluable folds, A52 kept + dropped, A54 no time split) |
| `release_safe/` | 122 passed, 2 skipped (they need the withheld Data API parts) |
| `upload/hf/` | 124 passed |
| `upload/kaggle/` (folder view) | 123 passed, 1 expected failure (`dataset-metadata.json` uses flat names by design) |
| `upload/zenodo/pmitc-v1.3.0.zip` (3.62 GB; SHA-256 verified, unpacked) | 124 passed |

- **Known answers (A40):** exact.
- **Byte-identical to v1.2.1:** the case-market fill parts (`fills_part001-003`, Data API part included), the placebo parts and the tape twin part.

## 4. Results that tempted a rule change (not changed; v1.4 proposals)
- **P1. Deterministic control selection.** Sort the candidate pool (by wallet) before `rng.choice`, and break `nlargest` ties by wallet, in `build/v1/episodes.py`. Two identical runs differed in 21% of control rows, so every T2 result has unmeasured run-to-run variance. Needs pre-registration: it changes the controls.
- **P2. Case-market volume for A53 from the same snapshot date.** 65 of the 127 in-scope case markets are unmatched only because their cached Gamma records, fetched before they traded, show zero volume. Use a fresh Gamma fetch dated like the candidate snapshot, or the Data API traded volume, for case markets and candidates alike.
- **P3. A53 for the 76 pre-tape markets missing from the tape** (Spotify, Nobel, Fed chair, Axiom, Google, pope). Categorise them through the same Gamma tag map and match them against the catalog pool by the mapped category.
- **P4. Reconsider A52 with the corrected premise.** A52 was motivated by "44 of 140"; the true counts are 122, 117 and 135 of 140. The headline same-side tasks drop 5-23 episodes and remove the Maduro fold from strict. Decide whether the headline T2 should stay `*_same_side`.
- **P5. A51 at 5 positives empties T3 per label set** (at most 1 evaluable fold). Report T3 only over all matched case markets, or set a market-level threshold.
- **P6. Econ columns in rebuilt Data API parts.** `rebuild_data_api_fills.py` writes parts without the econ columns, so `release_safe` users who rebuild cannot use the econ view. Run `econ.py` logic in the rebuild script.

## 5. The 10 biggest remaining weaknesses (ranked), each with its fix
1. **Two evaluable folds carry every headline result.** One group (`bubblemaps-military-cluster`) holds 109-114 of the standard positives, and the second evaluable group holds 5-10. *Fix:* new independent cases with published wallets (dockets, CFTC/Kalshi orders); no detector claim until at least 4 evaluable folds exist.
2. **Control selection is not reproducible** (21% of control rows differ between identical runs). *Fix:* P1, then rerun the benchmarks several times or with fixed controls.
3. **Positives are outcome-selected.** Every alleged episode won; same-side controls won and other-side controls lost. *Fix:* cases found without looking at outcomes; outcome-blind features only.
4. **Coarse dates still make 355 of 1,107 case-market rows unreliable** (11 cases). *Fix:* sourced first-report times per case.
5. **141 of the 203 uncategorised case-market rows still have no twins** (76 pre-tape markets missing from the tape, 65 post-tape markets with zero cached volume). *Fix:* P2, P3.
6. **The claim mapping rests on one AI extractor**, and 17 claims have no recorded extractor version. *Fix:* the human blind check (both sections of `logs/blind_check_sample.csv`).
7. **Cluster links are unverified** (87 of 112 `label_standard` wallets). *Fix:* an archive Polygon RPC for the money graph (A8).
8. **The A53 categories are coarse**: Sports alone has 1.2 M of the 1.22 M narrowed candidates, so Sports twins match on decile, duration band and year only. *Fix:* a finer tag level (league or competition) as a second matching key, pre-registered.
9. **`release_safe` cannot reproduce the econ view of Data API rows** (P6), and Data API pulls are only as stable as the dated snapshot. *Fix:* P6; ship the snapshot manifests (done) and, if licensing allows, the raw snapshots.
10. **Kalshi remains a blind spot**, and the Data-API-era cases (World Cup, Nvidia, Ballon d'Or) have no Polymarket-v1 history features (account age from the tape, Gate 1). *Fix:* Kalshi trade data; Data-API-based wallet histories.

## 6. Decisions needed
1. **P1 (deterministic controls):** pre-register for v1.4, yes or no.
2. **P4 (headline T2):** keep `*_same_side` as the headline after the corrected premise, or return to T2s/T2w.
3. **P2 and P3 (more twins):** fresh case-market volumes; A53 for the 76 pre-tape markets.
4. **P5 (T3 under A51):** report T3 only over all matched case markets?
5. **Owner placeholders** (unchanged): contact e-mail, Hugging Face and Kaggle ids, upload timing.
6. **Human blind check:** who extracts both sections.

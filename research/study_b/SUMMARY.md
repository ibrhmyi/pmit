# Study (b): Luck base rate and implied false-positive rate

Placebo firing rates measure how often a screening rule raises an alert in the matched crypto-price and weather controls, under the registry's assumption of zero informed-trading prevalence. Recall below is on publicly alleged positions, not proven insider trades.

Rates are means across matched case groups; brackets show 95% cluster-bootstrap intervals (2,000 draws). Implied precision uses standard allegations and unconditional placebo firing on the same unit (positions). Market-level estimates, broad-label PPV, threshold sensitivities and alternative weights are in the outputs.

## Full sample

| Population | Groups | Cases | Markets | Positions |
|---|---:|---:|---:|---:|
| placebo | 30 | 42 | 3,489 | 2,238,709 |
| placebo crypto price | 30 | 42 | 3,273 | 2,207,998 |
| placebo weather reading | 13 | 16 | 216 | 30,711 |
| twin | 28 | 39 | 3,052 | 1,177,405 |
| case non alleged | 34 | 47 | 664 | 1,497,175 |
| alleged standard | 6 | 8 | 25 | 166 |
| alleged broad | 14 | 18 | 34 | 182 |

| Rule | Placebo FPR [95% CI] | Placebo winning alerts | Standard TPR | Broad TPR | PPV at 0.01% | PPV at 0.1% |
|---|---:|---:|---:|---:|---:|---:|
| Fresh ≤7d | 17.720% [14.548%, 21.397%] | 228,155 | 77.593% | 72.540% | 0.044% | 0.436% |
| Price ≤35¢ | 18.422% [16.063%, 21.034%] | 32,268 | 77.510% | 68.338% | 0.042% | 0.419% |
| Buy ≥$2,500 | 2.500% [1.986%, 3.112%] | 34,889 | 93.704% | 88.968% | 0.374% | 3.617% |
| Classic flags | 0.031% [0.016%, 0.049%] | 52 | 47.381% | 44.711% | 13.366% | 60.695% |
| Exact classic | 0.035% [0.020%, 0.054%] | 45 | 50.658% | 46.115% | 12.529% | 58.909% |
| Gate 1, no F2 | 1.837% [1.396%, 2.323%] | 3,600 | 70.426% | 67.088% | 0.382% | 3.695% |
| Gate 1, no F2 + 2a | 0.024% [0.015%, 0.034%] | 102 | 15.394% | 28.026% | 5.941% | 38.734% |
| Gate 1 (frozen) | 3.305% [2.522%, 4.200%] | 22,651 | 73.457% | 71.958% | 0.222% | 2.177% |
| Gate 1 + 2a (frozen) | 0.031% [0.020%, 0.045%] | 111 | 16.909% | 30.461% | 5.138% | 35.153% |

| Rule | Alerted placebo markets per 1,000 | Alerts per 100,000 placebo positions |
|---|---:|---:|
| `classic_flags` | 105.7 | 30.7 |
| `classic_directional` | 114.8 | 35.4 |
| `gate1` | 768.6 | 3304.8 |
| `gate1_no_f2` | 711.3 | 1837.2 |

The classic flag rule fired on 0.031% of crypto positions, 0.001% of weather positions, 0.044% of twin positions, and 0.291% of non-alleged case positions. Among winning placebo positions it fired at 0.005%, with at least one winning alert in 39 markets.

Hard-negative release rows (all cuts and scopes): `cleared_case_lookalike` 630; `cleared_case_wallet` 84; `lookalike_loser` 11,611; `placebo_lookalike_winner` 342.

## Excluding the two dominant groups

| Population | Groups | Cases | Markets | Positions |
|---|---:|---:|---:|---:|
| placebo | 28 | 36 | 2,600 | 1,439,995 |
| placebo crypto price | 28 | 36 | 2,395 | 1,412,270 |
| placebo weather reading | 11 | 12 | 205 | 27,725 |
| twin | 26 | 33 | 2,547 | 845,325 |
| case non alleged | 32 | 41 | 563 | 832,452 |
| alleged standard | 4 | 4 | 6 | 20 |
| alleged broad | 12 | 14 | 15 | 36 |

| Rule | Placebo FPR [95% CI] | Placebo winning alerts | Standard TPR | Broad TPR | PPV at 0.01% | PPV at 0.1% |
|---|---:|---:|---:|---:|---:|---:|
| Fresh ≤7d | 17.347% [13.970%, 21.248%] | 130,925 | 70.833% | 69.444% | 0.041% | 0.407% |
| Price ≤35¢ | 18.352% [15.800%, 21.003%] | 16,176 | 73.958% | 65.625% | 0.040% | 0.402% |
| Buy ≥$2,500 | 2.435% [1.912%, 3.052%] | 22,891 | 100.000% | 90.278% | 0.409% | 3.948% |
| Classic flags | 0.033% [0.017%, 0.050%] | 41 | 44.792% | 43.403% | 12.094% | 57.931% |
| Exact classic | 0.038% [0.022%, 0.057%] | 34 | 44.792% | 43.403% | 10.665% | 54.440% |
| Gate 1, no F2 | 1.728% [1.290%, 2.219%] | 1,492 | 66.667% | 65.278% | 0.384% | 3.718% |
| Gate 1, no F2 + 2a | 0.022% [0.013%, 0.033%] | 35 | 11.458% | 28.819% | 4.867% | 33.863% |
| Gate 1 (frozen) | 3.167% [2.358%, 4.071%] | 14,033 | 66.667% | 69.444% | 0.210% | 2.064% |
| Gate 1 + 2a (frozen) | 0.030% [0.017%, 0.044%] | 41 | 11.458% | 30.903% | 3.713% | 27.851% |

| Rule | Alerted placebo markets per 1,000 | Alerts per 100,000 placebo positions |
|---|---:|---:|
| `classic_flags` | 110.7 | 32.6 |
| `classic_directional` | 120.2 | 37.5 |
| `gate1` | 783.4 | 3166.9 |
| `gate1_no_f2` | 724.2 | 1728.0 |

The classic flag rule fired on 0.033% of crypto positions, 0.002% of weather positions, 0.043% of twin positions, and 0.301% of non-alleged case positions. Among winning placebo positions it fired at 0.005%, with at least one winning alert in 30 markets.

Hard-negative release rows (all cuts and scopes): `cleared_case_lookalike` 630; `cleared_case_wallet` 84; `lookalike_loser` 8,598; `placebo_lookalike_winner` 264.

## Interpretation and checks

Weak labels are an unlinked population of 2,651,672 wallets: 1,599 Orca, 11,446 longshot_wallet, 2,638,627 unclassified. The Inca flag is true for 9,285 wallets. These are weak labels, not allegations.

The preregistered released Gate 1 includes F2, which is not strictly pre-news (cut-day and lifetime data). We report the frozen Gate 1 and Gate 1 + 2a comparisons separately, and plot conservative pre-news-only versions that require four of the other five flags. `won_post` is used only to evaluate winning positions and simulate retrospective winner selection, never to calculate a pre-news score.

Non-alleged case rows are not verified negatives. Missing signals are non-alerts; missing outcomes are excluded from winner-conditioned denominators. Standard-label recall after the dominant-group exclusion is low power (four independent groups). Even with high alleged recall, the fresh-wallet and frozen Gate 1 rules have low implied precision at both highlighted priors. The rarer classic rule has much higher implied precision at 0.1%; that figure depends on the assumed prevalence and on placebo rates and alleged recall transferring to the target setting. Undefined PPV grid cells: 0. See `results.json` for low-power flags, denominators, nulls and further caveats.

**No wallet-level result is evidence of a general live detector.**

`common.check_no_personal_names` returned 0 hits.

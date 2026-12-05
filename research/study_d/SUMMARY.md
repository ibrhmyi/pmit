# Study (d) — Who pays?

Counts are groups / cases / markets / fills (API counts are reported wallet legs). Brackets give 95% group-bootstrap intervals. See `results.json` for SEs, p-values, counts for each estimand, and all paired comparisons.

## Alleged pre-news raw buys and matched sellers

| Label / sample | Target buys (counts) | HF fills / USDC | API legs / USDC | HF fill / USDC coverage | PnL sample (counts) | Net seller loss (USD) | Loss / PnL-sample USDC |
|---|---:|---:|---:|---:|---:|---:|---:|
| Standard / Full | 6 / 8 / 25 / 7,633 | 7,633 / $1,595,863.92 | 0 / $0.00 | 100.00% / 100.00% | 6 / 8 / 25 / 7,633 | 5,569,734 [769,209, 13,046,279] | 3.490 [2.122, 4.871] |
| Standard / Excl. dominant | 4 / 4 / 6 / 603 | 603 / $176,812.46 | 0 / $0.00 | 100.00% / 100.00% | 4 / 4 / 6 / 603 | 553,682 [431,070, 676,293] | 3.131 [1.164, 13.758] |
| Broad / Full | 14 / 18 / 34 / 8,983 | 8,971 / $2,248,694.62 | 12 / $4,878.00 | 99.87% / 99.78% | 13 / 17 / 33 / 8,969 | 7,003,759 [1,603,825, 14,840,472] | 3.121 [1.797, 3.790] |
| Broad / Excl. dominant | 12 / 14 / 15 / 1,953 | 1,941 / $829,643.16 | 12 / $4,878.00 | 99.39% / 99.42% | 11 / 13 / 14 / 1,939 | 1,987,707 [775,946, 3,787,428] | 2.409 [1.286, 4.314] |

| Label / sample | Alleged taker / maker notional | MM / high-activity / casual seller notional | Mean counterparties / HHI / top-5 share | Net loss by seller role, maker / taker (USD) | Net loss by seller type, MM / non-MM (USD) |
|---|---:|---:|---:|---:|---:|
| Standard / Full | 36.3% / 63.7% | 7.6% / 81.9% / 10.5% | 622.5 / 0.094 / 50.9% | 2,060,227 / 3,509,507 | 442,696 / 5,127,038 |
| Standard / Excl. dominant | 33.8% / 66.2% | 0.3% / 82.1% / 17.6% | 64.2 / 0.127 / 62.7% | 330,042 / 223,640 | 1,975 / 551,706 |
| Broad / Full | 28.2% / 71.8% | 5.5% / 76.7% / 17.8% | 329.1 / 0.131 / 58.5% | 2,176,342 / 4,827,417 | 444,972 / 6,558,787 |
| Broad / Excl. dominant | 13.6% / 86.4% | 0.3% / 67.8% / 31.9% | 72.7 / 0.149 / 64.2% | 446,156 / 1,541,550 | 4,251 / 1,983,456 |

Complement-side coverage audit (full and partial A34 inferences; outside the raw estimand):

- Standard / Full: 3,276 full legs ($979,289.77); 9 partial legs ($8,064.00). Separately, 3,435 full and 257 partial complement inferences appear on the paired raw HF SELL legs.
- Standard / Excl. dominant: 851 full legs ($204,101.61); 2 partial legs ($2,959.40). Separately, 238 full and 13 partial complement inferences appear on the paired raw HF SELL legs.
- Broad / Full: 3,688 full legs ($1,087,457.27); 12 partial legs ($9,383.29). Separately, 4,277 full and 286 partial complement inferences appear on the paired raw HF SELL legs.
- Broad / Excl. dominant: 1,263 full legs ($312,269.12); 5 partial legs ($4,278.69). Separately, 1,080 full and 42 partial complement inferences appear on the paired raw HF SELL legs.

The HF tape pairs a `:t` and `:m` leg on the same token; only the raw buyer leg enters, keyed by source and fill ID. Data API rows have no counterparties and are never paired or imputed. Case attributions repeated within a group do not add fills.

## Post-news activity

The first three columns of estimates are ratios of hourly activity; trade size is a ratio of pooled-window USDC per recorded fill or API leg. A ratio below 1 indicates less post-news activity or smaller trades.

| Eligibility / sample | Market set | Counts | Volume | Wallet-minutes | Fill count | Trade size |
|---|---|---:|---:|---:|---:|---:|
| Open >6h / Full | Case | 22 / 28 / 313 / 429,297 | 6.19 [1.83, 98.50] | 2.01 [1.45, 3.26] | 2.28 [1.64, 3.81] | 2.71 [0.97, 28.69] |
| Open >6h / Full | Twin | 23 / 31 / 882 / 126,267 | 8.96 [1.20, 15.51] | 1.69 [1.09, 2.68] | 1.92 [1.14, 3.14] | 4.67 [0.99, 6.86] |
| Open >6h / Full | Placebo | 23 / 33 / 608 / 368,794 | 7.11 [2.57, 18.91] | 3.57 [1.56, 6.95] | 7.00 [1.87, 15.65] | 1.02 [0.64, 2.21] |
| Open >6h / Excl. dominant | Case | 21 / 24 / 309 / 319,901 | 2.48 [1.74, 29.85] | 1.74 [1.36, 3.14] | 1.95 [1.51, 3.65] | 1.27 [0.90, 11.13] |
| Open >6h / Excl. dominant | Twin | 21 / 25 / 770 / 107,249 | 9.03 [0.99, 16.16] | 1.60 [0.98, 2.95] | 1.89 [1.02, 3.52] | 4.78 [0.92, 7.20] |
| Open >6h / Excl. dominant | Placebo | 21 / 27 / 463 / 204,922 | 4.95 [2.06, 17.89] | 2.89 [1.36, 8.58] | 5.16 [1.44, 19.36] | 0.96 [0.56, 2.51] |
| All reliable / Full | Case | 35 / 48 / 589 / 785,792 | 6.16 [2.03, 22.14] | 1.24 [0.66, 1.95] | 1.63 [0.71, 3.09] | 3.77 [1.10, 18.67] |
| All reliable / Full | Twin | 27 / 37 / 1,913 / 315,701 | 4.06 [1.40, 9.69] | 0.91 [0.53, 1.77] | 0.99 [0.55, 2.10] | 4.12 [1.20, 8.75] |
| All reliable / Full | Placebo | 31 / 43 / 3,259 / 1,124,744 | 1.95 [1.04, 3.84] | 1.46 [0.58, 2.50] | 3.42 [0.92, 6.05] | 0.57 [0.38, 1.80] |
| All reliable / Excl. dominant | Case | 33 / 42 / 527 / 540,599 | 2.96 [1.87, 15.68] | 1.44 [0.70, 2.49] | 1.98 [0.72, 4.17] | 1.49 [0.93, 9.80] |
| All reliable / Excl. dominant | Twin | 25 / 31 / 1,620 / 240,271 | 5.59 [1.97, 11.61] | 0.81 [0.48, 2.11] | 0.90 [0.48, 2.52] | 6.21 [2.11, 9.91] |
| All reliable / Excl. dominant | Placebo | 29 / 37 / 2,327 / 402,710 | 1.61 [0.69, 3.93] | 0.82 [0.36, 1.84] | 1.44 [0.51, 3.81] | 1.12 [0.50, 2.63] |

On matched parent markets, the difference in post/pre ratios for volume and wallet-minutes was:

| Open >6h sample | Case minus twin volume / wallets | Case minus placebo volume / wallets |
|---|---:|---:|
| Full | 69.60 [-3.43, 113.75] / 1.36 [-0.04, 2.81] | 5.37 [-7.63, 113.63] / -0.31 [-4.49, 1.62] |
| Excl. dominant | 12.60 [-10.31, 32.52] / 1.02 [-0.38, 3.72] | 0.16 [-10.36, 75.65] / -0.65 [-5.93, 2.58] |

### Interpretation and coverage limits

- Reliable case-market panels absent from the minute release: 210 / 110 (full / excl. dominant). The released minute data cannot establish these were zero-activity panels.
- The standard-label exclusion sample has only 4 PnL clusters and is low power.
- Labels are public allegations, not findings of misconduct.
- Only the HF tape through 2026-04-28 identifies both sides; Data API v2 supplies only a reported wallet leg per released row. Actual matched execution counts cannot be inferred for API rows; these rows contribute only to coverage.
- The estimand is the raw BUY of the alleged token. Full and partial A34 complement BUY inferences are counted separately, never treated as additional buyers or same-token sellers. Matched HF seller legs with A34 full/partial complement inference are flagged as possible mint matches, not confirmed inventory flows. Merges cannot be reconstructed from these rows. Loss is the raw seller's marked fill payoff to resolution, not its portfolio loss, cash realized after unwinding, or evidence it was uninformed.
- PnL excludes self-matches, non-interior prices, nonpositive shares, and markets without a released binary winning outcome; fee and inventory effects are not measured. Positive loss means negative seller PnL.
- Market-maker status uses the released A34.1 reporting tag in positions, with weak_labels as a fallback if absent. High activity means at least 10 distinct lifetime markets on the Polymarket-v1 tape. Casual means below that cutoff or no recorded lifetime count, not proof of a retail identity. The released tags are descriptive, not pre-news predictors.
- PMIT has no L2 order-book depth. Realized volume, participation, fill frequency and average trade size are proxies, not direct depth or price-impact measures. Released minute bars cover the Yes (or first) token, and the same wallet can count in many minutes; period-unique wallets cannot be recovered.
- Liquidity uses published minute-relative cut offsets; controls use their own matched reference cuts. Pre is [-48h, -24h), post is [+1h, +24h). Volume, wallet-minute counts and fills are normalized by nominal hours (24 pre, 23 post); trade size is USDC/fill. Earlier market end within a window is retained as part of the event response.
- Liquidity uses reliable precise panels with at least one published minute in the 72h panel; periods without a minute in those panels are counted as zero recorded activity. Markets without a panel cannot be distinguished from entirely inactive markets. The primary sample requires the market to have opened by the cut and its recorded end to exceed cut + 6h. End is resolution if known, otherwise the released end/deadline proxy.
- Group-mean concentration is unweighted. Other aggregate levels are pooled; post/pre ratios and paired contrasts are recomputed after resampling clusters. Paired contrasts use case markets and their released controls within the same parent market and group, with positive observed baseline on both sides. Counts of distinct markets use condition_id; minute measures allow the same market to appear at different case-relative event cuts.
- Bootstrap intervals are percentile intervals. Two-sided bootstrap tail p-values use null 0 for additive estimates and shares and 1 for ratios; one-cluster or undefined estimates have no p-value. Treat fewer than six groups as low power; selection and reporting gaps preclude causal claims.

Anonymity verification: `common.check_no_personal_names` returned 0 hits.

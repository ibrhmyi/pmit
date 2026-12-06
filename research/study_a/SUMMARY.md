# Study (a): Leakage event study

PMIT v2.0.0 · Polymarket only · public allegations, not findings of guilt.

Cells show estimate [95% pointwise cluster-bootstrap CI]; two-sided bootstrap p-value; **groups/cases/distinct markets**. For paired contrasts the market count includes both legs; for standalone matched-arm means it counts controls. Price changes are in probability units. Bootstrap p-values are descriptive, not adjusted for multiple comparisons. NA marks missing estimates or inference.

| Primary precise sample | Full | Excluding the two dominant groups |
|---|---:|---:|
| Price drift, last 24h | 0.122 [0.0538, 0.203]; p=<.001; 30/42/494 | 0.117 [0.0474, 0.196]; p=<.001; 28/36/438 |
| ↳ Twin mean | 0.0378 [0.0162, 0.0658]; p=<.001; 24/33/1058 | 0.0403 [0.015, 0.0713]; p=<.001; 22/27/942 |
| ↳ Case minus twin | 0.0982 [0.0186, 0.192]; p=0.010; 24/33/1374 | 0.0919 [0.00518, 0.196]; p=0.032; 22/27/1228 |
| ↳ Placebo mean | 0.0486 [0.0276, 0.0702]; p=<.001; 27/38/1651 | 0.0509 [0.0318, 0.074]; p=<.001; 25/32/1389 |
| ↳ Case minus placebo | 0.0877 [0.0138, 0.176]; p=0.014; 27/38/2009 | 0.0816 [0.00335, 0.171]; p=0.043; 25/32/1706 |
| Price drift, last 6h | 0.0816 [0.0197, 0.157]; p=0.001; 30/42/419 | 0.0781 [0.0138, 0.156]; p=0.006; 28/36/363 |
| ↳ Twin mean | 0.0205 [0.0037, 0.0444]; p=0.003; 24/33/790 | 0.0232 [0.00524, 0.0491]; p=0.001; 22/27/685 |
| ↳ Case minus twin | 0.0716 [0.000554, 0.154]; p=0.050; 24/33/1033 | 0.0651 [-0.00732, 0.164]; p=0.100; 22/27/899 |
| ↳ Placebo mean | 0.0379 [0.0216, 0.0558]; p=<.001; 27/38/1136 | 0.0393 [0.023, 0.0606]; p=<.001; 25/32/910 |
| ↳ Case minus placebo | 0.0521 [-0.0118, 0.132]; p=0.130; 27/38/1436 | 0.0475 [-0.0205, 0.132]; p=0.212; 25/32/1172 |
| Price drift, last 1h | 0.0391 [-0.00239, 0.091]; p=0.071; 28/39/335 | 0.0347 [-0.00647, 0.0928]; p=0.126; 26/33/279 |
| ↳ Twin mean | 0.00558 [-0.00337, 0.0171]; p=0.253; 21/30/446 | 0.00714 [-0.00268, 0.0193]; p=0.199; 19/24/379 |
| ↳ Case minus twin | 0.0315 [-0.00658, 0.078]; p=0.119; 21/30/621 | 0.0224 [-0.0153, 0.0677]; p=0.293; 19/24/527 |
| ↳ Placebo mean | 0.0136 [0.00417, 0.0256]; p=0.004; 26/37/562 | 0.0143 [0.00416, 0.0269]; p=0.001; 24/31/420 |
| ↳ Case minus placebo | 0.0302 [-0.0156, 0.0878]; p=0.239; 26/37/761 | 0.0245 [-0.0199, 0.0834]; p=0.369; 24/31/582 |
| Price drift, fallback baseline | 0.122 [0.0537, 0.202]; p=<.001; 30/42/514 | 0.117 [0.0474, 0.195]; p=<.001; 28/36/457 |
| ↳ Twin mean | 0.0367 [0.0158, 0.0633]; p=<.001; 24/33/1152 | 0.0393 [0.0147, 0.0695]; p=<.001; 22/27/1035 |
| ↳ Case minus twin | 0.099 [0.0204, 0.193]; p=0.009; 24/33/1486 | 0.0927 [0.00719, 0.196]; p=0.031; 22/27/1339 |
| ↳ Placebo mean | 0.0495 [0.0295, 0.0704]; p=<.001; 27/38/1800 | 0.051 [0.0321, 0.0739]; p=<.001; 25/32/1497 |
| ↳ Case minus placebo | 0.0866 [0.0121, 0.176]; p=0.019; 27/38/2186 | 0.0809 [0.00211, 0.17]; p=0.044; 25/32/1832 |
| Share of final move, raw | 0.308 [0.182, 0.436]; p=<.001; 30/42/232 | 0.304 [0.172, 0.444]; p=<.001; 28/36/200 |
| Share of final move, winsorized | 0.313 [0.184, 0.441]; p=<.001; 30/42/232 | 0.309 [0.175, 0.449]; p=<.001; 28/36/200 |
| Share of final move, unfloored median | 0.121 [0, 0.343]; p=0.095; 30/42/494 | 0.0491 [0, 0.327]; p=0.201; 28/36/438 |
| Share of observed 48h move | 0.374 [0.0996, 0.603]; p=0.014; 30/42/363 | 0.373 [0.0599, 0.606]; p=0.018; 28/36/311 |
| 24h log volume ratio | 1.57 [0.927, 2.3]; p=<.001; 32/44/561 | 1.62 [0.953, 2.4]; p=<.001; 30/38/503 |
| ↳ Twin mean | 0.504 [0.00991, 1.18]; p=0.042; 26/35/1483 | 0.555 [0.0355, 1.27]; p=0.030; 24/29/1348 |
| ↳ Case minus twin | 1.09 [0.429, 1.88]; p=<.001; 26/35/1869 | 1.12 [0.423, 1.94]; p=0.001; 24/29/1703 |
| ↳ Placebo mean | 1.45 [0.778, 2.21]; p=<.001; 28/39/2326 | 1.39 [0.66, 2.19]; p=<.001; 26/33/1910 |
| ↳ Case minus placebo | 0.0908 [-0.806, 1.03]; p=0.831; 28/39/2769 | 0.207 [-0.755, 1.19]; p=0.642; 26/33/2295 |
| 24h volume multiple | 247 [63.3, 531]; p=<.001; 32/44/561 | 142 [47.2, 267]; p=<.001; 30/38/503 |
| ↳ Twin mean | 975 [97, 2.51e+03]; p=<.001; 26/35/1483 | 1.05e+03 [108, 2.81e+03]; p=<.001; 24/29/1348 |
| ↳ Case minus twin | -804 [-2.28e+03, 39.7]; p=0.097; 26/35/1869 | -867 [-2.58e+03, 44.3]; p=0.119; 24/29/1703 |
| ↳ Placebo mean | 1.39e+03 [503, 2.69e+03]; p=<.001; 28/39/2326 | 1.34e+03 [375, 2.72e+03]; p=<.001; 26/33/1910 |
| ↳ Case minus placebo | -1.12e+03 [-2.4e+03, -265]; p=<.001; 28/39/2769 | -1.19e+03 [-2.58e+03, -251]; p=0.004; 26/33/2295 |
| 6h hourly volume rate ratio | 185 [38.5, 393]; p=<.001; 30/42/512 | 197 [40.4, 412]; p=<.001; 28/36/455 |
| ↳ Twin mean | 483 [13.1, 1.37e+03]; p=<.001; 24/33/1228 | 527 [11, 1.54e+03]; p=<.001; 22/27/1099 |
| ↳ Case minus twin | -205 [-1.05e+03, 409]; p=0.684; 24/33/1572 | -224 [-1.29e+03, 448]; p=0.713; 22/27/1412 |
| ↳ Placebo mean | 468 [152, 869]; p=<.001; 27/38/1812 | 407 [86, 844]; p=<.001; 25/32/1535 |
| ↳ Case minus placebo | -267 [-714, 144]; p=0.203; 27/38/2188 | -191 [-656, 219]; p=0.404; 25/32/1869 |

## Sensitivity checks

Every estimand and hourly path is available by split for these samples. The table shows the strict 24h drift and paired 24h drift contrasts.

| Sensitivity | Full | Excluding the two dominant groups |
|---|---:|---:|
| All reliable cases | 0.143 [0.0667, 0.232]; p=<.001; 32/45/502 | 0.14 [0.0628, 0.234]; p=<.001; 30/39/446 |
| ↳ Case minus twin | 0.132 [0.0396, 0.245]; p=0.004; 25/35/1399 | 0.129 [0.0271, 0.248]; p=0.009; 23/29/1253 |
| ↳ Case minus placebo | 0.113 [0.0278, 0.209]; p=0.004; 29/41/2066 | 0.109 [0.019, 0.219]; p=0.013; 27/35/1763 |
| Claim-mapped markets | 0.236 [0.116, 0.367]; p=<.001; 16/27/55 | 0.23 [0.0964, 0.389]; p=<.001; 14/21/25 |
| ↳ Case minus twin | 0.224 [0.0607, 0.408]; p=0.007; 11/18/211 | 0.212 [0.036, 0.42]; p=0.010; 10/13/84 |
| ↳ Case minus placebo | 0.178 [0.0436, 0.329]; p=0.004; 14/24/365 | 0.168 [0.0253, 0.327]; p=0.020; 13/19/131 |
| Day cuts | 0.0232 [-0.00506, 0.0491]; p=0.098; 30/41/487 | 0.0206 [-0.0106, 0.0479]; p=0.168; 28/35/432 |
| ↳ Case minus twin | 0.0244 [-0.000399, 0.0506]; p=0.054; 24/33/1315 | 0.0233 [-0.00411, 0.0525]; p=0.099; 22/27/1169 |
| ↳ Case minus placebo | -0.0114 [-0.0556, 0.0277]; p=0.609; 27/37/1978 | -0.0134 [-0.0612, 0.0288]; p=0.570; 25/31/1674 |
| E1–E4 cases | 0.127 [0.0195, 0.245]; p=<.001; 11/13/260 | 0.11 [0.0125, 0.249]; p=<.001; 9/9/204 |
| ↳ Case minus twin | 0.0883 [-0.0288, 0.223]; p=0.163; 11/13/829 | 0.069 [-0.0605, 0.227]; p=0.358; 9/9/699 |
| ↳ Case minus placebo | 0.0823 [-0.0109, 0.186]; p=0.082; 10/12/932 | 0.0601 [-0.0362, 0.181]; p=0.286; 8/8/668 |
| E5 cases | 0.142 [0.0537, 0.249]; p=0.001; 21/27/293 | 0.137 [0.0407, 0.249]; p=0.001; 20/25/284 |
| ↳ Case minus twin | 0.137 [0.0255, 0.269]; p=0.011; 15/19/601 | 0.13 [0.0148, 0.271]; p=0.020; 14/17/578 |
| ↳ Case minus placebo | 0.0965 [-0.00866, 0.223]; p=0.080; 19/24/1065 | 0.0908 [-0.023, 0.217]; p=0.140; 18/22/1017 |

## Coverage, nulls and interpretation

- **Full:** candidate markets before filters 41/54/891; excluded dominant reliable resolved 0/0/0; unreliable 8/9/181; unresolved or nonbinary 1/2/1; reliable resolved 33/45/709; no reliable in window tape 12/14/131; missing baseline price with tape 16/19/66; missing pre price with tape 11/15/35; missing post price with tape 12/14/65; fallback price used 6/6/20; final share floor excluded 17/19/262; zero baseline volume with tape 16/19/66; no pre tape with post tape 6/8/17.
  Primary-sample metrics without null exclusion or estimable inference: drift_1h, share_final_unfloored_median, twin_drift_1h, case_minus_twin_drift_1h, case_minus_twin_volume_multiple_24h, case_minus_twin_volume_rate_ratio_6h, case_minus_placebo_drift_6h, case_minus_placebo_drift_1h, case_minus_placebo_volume_log_ratio_24h, case_minus_placebo_volume_rate_ratio_6h. Metrics with fewer than six groups: none.
- **Excluding dominant groups:** candidate markets before filters 39/48/773; excluded dominant reliable resolved 2/6/117; unreliable 8/9/181; unresolved or nonbinary 0/0/0; reliable resolved 31/39/592; no reliable in window tape 10/11/76; missing baseline price with tape 14/15/61; missing pre price with tape 10/11/30; missing post price with tape 11/12/64; fallback price used 5/5/19; final share floor excluded 15/16/238; zero baseline volume with tape 14/15/61; no pre tape with post tape 5/5/13.
  Primary-sample metrics without null exclusion or estimable inference: drift_1h, share_final_unfloored_median, case_minus_twin_drift_6h, twin_drift_1h, case_minus_twin_drift_1h, case_minus_twin_volume_multiple_24h, case_minus_twin_volume_rate_ratio_6h, case_minus_placebo_drift_6h, case_minus_placebo_drift_1h, case_minus_placebo_volume_log_ratio_24h, case_minus_placebo_volume_rate_ratio_6h. Metrics with fewer than six groups: none.
- `results.json` logs missingness, match exclusions, nulls and low power for each sample/split. `event_path.csv` reports the same diagnostics and per-hour sample sizes. A CI containing the null is not evidence of no effect; one-group intervals are degenerate.
- Group means equally weight case-market anchors; available resolved matched markets are averaged inside each anchor before pairing. A repeated control can support multiple anchors but counts only once as a distinct market. The unfloored statistic is the median of group medians; the observed-move share uses the last post-cut print and a nonzero signed denominator, so the ratio can lie outside [0, 1].
- Strict drift uses the last baseline and last pre-cut prints. Short-window drift requires a print inside the sub-window and a preceding print within the 24h pre-news window. Fallback uses the earliest print in [−48h, −12h) only when the strict baseline is empty and a later pre-cut print exists. Case grades outside E1–E5 remain eligible for the primary sample but are not assigned to either grade stratum.
- Minute offsets are the released offsets, not reconstructed exact trade timestamps. Volume is released tracked-token USDC, not order-book liquidity: an empty pre-cut window is zero recorded volume, not proof of no trading. Scalar volume requires some pre-cut tape; the 6h rate ratio and hourly relative volume require a positive baseline rate. Ratios can be very large where baseline volume is small, particularly for raw multiples. Volume-multiple contrasts subtract the matched mean rather than divide by it.
- Hours are right-labeled; 0 is the last strictly pre-cut hour, +24 includes the released +24h boundary, and −48 is a price-only endpoint when observed. No price is carried across an unobserved hour. Hourly composition can change; absence of an observed price is not a zero price. The figure shows the full primary sample; all exclusion and sensitivity paths and intervals are in the CSV.
- Sample selection, uneven tape coverage and market matching limit generalization. Outcome alignment is ex-post; the study does not identify informed traders, show that any named allegation is true, or validate a live detector.
- `common.check_no_personal_names`: **0 hits** across the script and deliverables, including rendered figure text.

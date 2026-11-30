---
license: cc-by-4.0
pretty_name: "PMITC: Prediction-Market Informed-Trading Casebook"
language: [en]
tags: [prediction-markets, polymarket, kalshi, market-integrity, anomaly-detection, tabular, finance]
task_categories: [tabular-classification]
size_categories: [10M<n<100M]
configs:
- config_name: cases
  data_files: "data/cases.parquet"
  default: true
- config_name: claims
  data_files: "data/claims.parquet"
- config_name: wallets
  data_files: "data/wallets.parquet"
- config_name: markets
  data_files: "data/markets.parquet"
- config_name: placebo_markets
  data_files: "data/placebo_markets.parquet"
- config_name: fills
  data_files: "data/fills_part*.parquet"
- config_name: positions
  data_files: "data/positions.parquet"
- config_name: episodes
  data_files: "data/episodes.parquet"
- config_name: controls
  data_files: "data/controls.parquet"
- config_name: weak_labels
  data_files: "data/weak_labels.parquet"
- config_name: market_minutes
  data_files: "data/market_minutes.parquet"
- config_name: contradictions
  data_files: "data/contradictions.parquet"
- config_name: edges
  data_files: "data/edges.parquet"
- config_name: twin_markets
  data_files: "data/twin_markets.parquet"
- config_name: hard_negatives
  data_files: "data/hard_negatives.parquet"
- config_name: claim_positions
  data_files: "data/claim_positions.parquet"
- config_name: claim_wallet_links
  data_files: "data/claim_wallet_links.parquet"
---

# PMITC v1.4.0: Prediction-Market Informed-Trading Casebook

PMITC is a source-traced register of **publicly documented, suspected** informed trading on prediction markets (Polymarket and Kalshi): 66 cases and 124 claims from courts, regulators, platforms, researchers, journalists and on-chain analysts, each graded E1 (adjudicated) to E6 (rule-based screen), joined to the trades. For every case market it ships every fill, every buyer before the news, matched controls, hard negatives, same-category "twin" markets and placebo markets where nobody can know the outcome early, so that detection methods can be trained and tested honestly. **Every label is an allegation by a named source ("flagged by <source>"), not a finding.** No table contains a personal name.

![Cases on a timeline by evidence grade](docs/cases_timeline.png)

> **Read first.** (1) Labels are allegations; only E1 is adjudicated, and E1 is mostly Kalshi discipline without public wallets. (2) Positives are few and clustered: 19 wallets in `label_strict`, 119 in `label_broad`, and two cases hold 74 of the 119 broad positives. (3) The collection over-represents fresh wallets making large, cheap, well-timed bets on viral markets; do not estimate prevalence from it.

## Quick start

```python
import pandas as pd; positions = pd.read_parquet("data/positions.parquet", filters=[("t_news_version", "==", "precise"), ("t_news_reliable", "==", True)])  # A29 default
from datasets import load_dataset; wallets = load_dataset("<hf-user>/pmitc", "wallets", split="train")   # Hugging Face
print(positions.groupby("market_set").label_strict.sum(), wallets.num_rows)
```

Notebooks: `notebooks/01_quickstart.ipynb` (load, join, plot), `02_case_study.ipynb` (the Maduro market: price path, the wallet's buys, matched controls), `03_benchmarks.ipynb`. Requirements: `requirements.txt` (pinned); rebuilding from scratch takes about 7 hours and 45 GB of disk (`docs/REBUILD.md`).

## Tables

| Table | Rows | One row is |
|---|---|---|
| `cases` | 66 | One row per case (underlying event). Derived from claims (build/build_cases.py) plus market and wallet counts. |
| `claims` | 124 | One row per claim: one statement by one source at one time (PROTOCOL 2, 6). Claims are never edited; contradictions go to contradictions. |
| `wallets` | 260 | One row per (wallet, case) label. Labels are allegations by the named source, not findings. |
| `markets` | 1,107 | One row per (case, market). Ladders are full Gamma events (A6.5). Titles withheld where they name the alleged trader (A12.6). |
| `placebo_markets` | 4,440 | One row per placebo market (A14) with its matched case market; case-market rows that could not be matched appear with NULL placebo fields. |
| `fills` | 66,064,533 | Every leg of every fill in case and placebo markets, plus every leg of labelled wallets elsewhere. Parquet only (split into parts). |
| `positions` | 15,264,694 | All-buyer positions before the cut (C2): the full population a detector must search, case and placebo markets. |
| `episodes` | 60,175 | Per (wallet, market, token) episode of documented wallets and their matched controls; pre-news features, then _post outcomes. |
| `controls` | 56,411 | Matched controls (A6.10, seed 192) with relaxation flags, per t_news version. |
| `weak_labels` | 2,651,672 | Per wallet in Polymarket-v1: ACDC reconstruction and Inca rule (A6.9, E6), and Gate 1/2 counts (A16). Rule outputs, never merged with claims. |
| `market_minutes` | 1,823,465 | One row per market, version and UTC minute with fills, cut - 48 h to + 24 h (A9.3, A10.2, A14). Prices (vwap, last_price) are of the Yes token, or of the first listed outcome where there is no Yes (A44); volumes cover both tokens; raw fills. |
| `contradictions` | 5 | Places where the trades disagree with a claim (the claim is never edited), incl. the run-7 amount checks (gap > 10%). |
| `edges` | 416 | Money links between addresses from the seed sources (funding, Relay handoff, Safe owner, cash-out). Not expanded (A12.2). |
| `twin_markets` | 3,333 | One row per twin market (A22, A38): a resolved market of the same category and question type, volume decile, duration band and year as a case market, never a placebo category or the same subject, in no claim; unmatched case-market rows have NULL twin fields. |
| `hard_negatives` | 11,631 | One row per hard negative (A21): a position or wallet that matches the suspect profile but is a negative. |
| `claim_positions` | 178 | A35: one row per (claim, market, side) a claim describes, mapped by hand from claim text and market questions without looking at outcomes. |
| `claim_wallet_links` | 58 | One row per (claim, wallet, link type): how a claim names a wallet (A20). Used for wallet_grade and label_strict. |

Every column has a type, unit, allowed values, source and leakage note in `docs/CODEBOOK.md`. Parquet for all tables; CSV for tables under 50 MB. Keys: every table has a declared primary key; ids are stable (`case_id`, `claim_id`, `condition_id`, `asset_id`, `wallet`, `episode_id`). Timestamps are UTC; amounts carry units in their names (`_usdc`, `_shares`, `_price_usdc`, `_unix`, `_days`, `_hours`).

## Label sets (PROTOCOL A20)

| Set | Definition | Wallets | Cases |
|---|---|---|---|
| `label_standard` (main training label) | trade-confirmed, informed trading, case grade E1-E4 (includes cluster members linked by money flows) | 112 | 11 |
| `label_strict` (evaluation only) | label_standard, linked to an E1-E3 claim or named by address or resolved handle in an E4 claim, with a buy before the precise news time | 19 | 7 |
| `label_broad` | trade-confirmed, informed trading, case grade E1-E5 (= `is_documented`) | 119 | 18 |

**`label_standard` is the main training label; `label_strict` is evaluation-only** (models are trained on `label_standard` and scored on strict positives, A26). `label_strict` also needs a buy before the market's precise news time; 0 wallet(s) meet the rest of the rule without one (`strict_no_prenews`). Other label columns are kept separate and never merged: `hard_negative` (A21: 11,631 rows; look-alike losers, look-alike winners in placebo markets, cleared cases), `coordinated_rule_fired` (rule output; about 1/3 expected by chance; may include copy-traders; not an allegation), `gate1`/`gate2a`/`gate2b` (frozen screens), `acdc_class` (reconstruction, not a label), `inca_flag` (published rule only; broader than Inca's list), `is_control`, `is_placebo_market`, `is_twin_market`.

**Positives are alleged positions (A35).** A wallet's alleged positions are the (market, side) pairs its own claims, or its cluster's claims, describe (`claim_positions`, mapped from claim text and market questions only; A35.1, A48). Of 527 pre-news positions of labelled wallets in their own cases (precise cut), 143 are alleged; the other 384 are `role = labelled_other_position` in `episodes` and are not positives. All 39 losing suspected-side positions are labelled-other positions; no alleged position lost. On alleged positions: `label_strict` 21 positions from 16 wallets in 6 cases, `label_standard` 140 from 79 wallets in 8 cases, `label_broad` 143 from 82 wallets in 11 cases. 35 labelled wallets drop out (30 because no claim names a market or side, e.g. all of `kpmg-earnings-2025-26` and `world-cup-2026-06`; 5 because they held no alleged market and side before the cut; `logs/a35_dropouts.csv`). The wallet-level version (any position of a labelled wallet) is reported as secondary (`baselines.json`, `wallet_level`). **The benchmark target is `label_<set> & is_alleged_position`, not `label_<set>` alone:** the `label_*` columns are also true on `role = labelled_other_position` rows (2,648 rows for `label_standard` in `episodes` over both news-time versions and the four control designs; 365 in the precise, standard-design rows, including 35 of the 39 losing positions; all 39 are `label_broad`).

## News times

Every time-dependent table exists for two cut times (`t_news_version`): `day` and `precise`. Cuts are **per market** (A25): a Gamma scheduled start (matches, earnings releases), a market deadline inside a coarse case date, or else the case time; the case-level `t_news_utc` (00:00 UTC of the earliest documented day) and `t_news_precise_utc` (a sourced minute- or hour-level time, A10, inside the coarse date, A18) are kept. 17 of 42 market-bearing cases have an exact time; the rest fall back to the day. A scheduled start is used only if it is before the market's close (A30).

**`t_news_reliable` (A29, A29.1).** A market whose cut came from the deadline rule (a coarse case date and nothing better for that market) has no trustworthy cut: `t_news_reliable = false` (the deadline time is kept as `markets.t_news_deadline_rule_utc`). Sourced exact times and checked scheduled starts are reliable; markets that fall back to the case date keep `true` (their cut is the start of the documented period, earlier than the news). **Default analyses and every benchmark use `t_news_reliable = true` only.** This removes 355 of 1107 markets: whole cases `ballon-dor-2026`, `biden-pardons`, `draftkings-pm-launch`, `fed-chair-nomination-2026`, `ftx-sbf`, `mstr-btc-sale`, `openai-browser-2025-10`, `romania-2024`, `spotify-wrapped-2025`, `trump-pardon-cz-2025`, `tweet-count-self-2026-03`; part of . Of the documented wallets with a pre-news position it keeps 19 of 19 strict, 109 of 111 standard and 112 of 117 broad.

## Benchmarks (PROTOCOL A23, A26, A27, A29, A32-A35, A37, A51, A54-A57, A59; `benchmarks/`)

Leave-one-group-out over connected case groups (A37) with at least 3 `label_standard` wallets. Positives are alleged positions (A35): the target is `label_<set> & is_alleged_position`. Only `t_news_reliable = true` markets (A29) and directional pre-news positions in the economic view (A34). Precise news times; controls from seed 192 (A56); models train on `label_standard` (`label_broad` for its own column) and the `label_strict` column scores the same models on strict positives. A fold counts only if its test group holds at least 5 positives of the label set (A51); every cell is the range over evaluable folds, "(evaluable of all folds)", because no label set has 6 evaluable folds (A32). There is no time split for these tasks (A54).

**Two groups carry every headline result: `bubblemaps-military-cluster` and `zachxbt-axiom-2026-02` hold 124 of the 140 `label_standard` alleged positives (114 in `bubblemaps-military-cluster` alone: `bubblemaps-military-cluster`, `khamenei-removal-2026`, `us-iran-ceasefire-2026-03`, `us-iran-ceasefire-2026-04-07`, `us-iran-strike-2026-02-28`) and are the only evaluable `label_strict` folds, while the other evaluable `label_standard` folds (`maduro-2026-01` n+=5, `nobel-peace-2025` n+=8) are scored against 1 and 2 same-side controls respectively in T2s_vs_same and 1 and 2 in T2w_vs_same, so these numbers are not evidence of a general detector.**

**Headline tasks.** **T1s** ranks pre-news buyers within the size band of the market's positives (A27). **T2s_vs_same, T2w_vs_same, T2open_vs_same** (A55) compare alleged positions with *same-side* controls only (age-matched, win-rate-matched and open designs); other-side controls are excluded because their price separates them from alleged positions almost perfectly. The A57 columns repeat each `label_standard` cell without a shortcut feature; `share_on_this_ladder_market` is not a model input of any task (it is 1 for every control by construction), and T1s uses neither feature.

| Task | Metric | Model | label_standard | without prior_net_long_win_rate (A57) | without share_on_this_ladder_market (A57) | AP (prevalence), label_standard | label_strict (eval only) | label_broad |
|---|---|---|---|---|---|---|---|---|
| T1s | AP | prevalence | 0.020-0.148 (4 of 4) | = headline (not an input) | = headline (not an input) |  | 0.004-0.024 (2 of 3) | 0.020-0.148 (4 of 4) |
| T1s | AP | gate1_rule | 0.216-0.844 (4 of 4) | = headline (not an input) | = headline (not an input) |  | 0.090-0.308 (2 of 3) | 0.216-0.844 (4 of 4) |
| T1s | AP | account_age_heuristic | 0.088-0.696 (4 of 4) | = headline (not an input) | = headline (not an input) |  | 0.043-0.105 (2 of 3) | 0.088-0.696 (4 of 4) |
| T1s | AP | logistic_regression | 0.312-0.729 (4 of 4) | = headline (not an input) | = headline (not an input) |  | 0.144-0.440 (2 of 3) | 0.319-0.725 (4 of 4) |
| T1s | AP | gradient_boosting_tuned | 0.128-0.975 (4 of 4) | = headline (not an input) | = headline (not an input) |  | 0.073-0.203 (2 of 3) | 0.137-0.925 (4 of 4) |
| T2s_vs_same | AUC | prevalence | 0.500-0.500 (4 of 4) | 0.500-0.500 (4 of 4) | = headline (not an input) | 0.468-0.833 (prev. 0.468-0.833) | 0.500-0.500 (2 of 2) | 0.500-0.500 (4 of 4) |
| T2s_vs_same | AUC | gate1_rule | 0.250-1.000 (4 of 4) | 0.250-1.000 (4 of 4) | = headline (not an input) | 0.627-1.000 (prev. 0.468-0.833) | 0.636-0.864 (2 of 2) | 0.250-1.000 (4 of 4) |
| T2s_vs_same | AUC | account_age_heuristic | 0.438-0.600 (4 of 4) | 0.438-0.600 (4 of 4) | = headline (not an input) | 0.498-0.927 (prev. 0.468-0.833) | 0.401-0.525 (2 of 2) | 0.438-0.600 (4 of 4) |
| T2s_vs_same | AUC | logistic_regression | 0.375-1.000 (4 of 4) | 0.312-0.900 (4 of 4) | = headline (not an input) | 0.689-1.000 (prev. 0.468-0.833) | 0.768-0.950 (2 of 2) | 0.312-1.000 (4 of 4) |
| T2s_vs_same | AUC | gradient_boosting_tuned | 0.000-1.000 (4 of 4) | 0.000-1.000 (4 of 4) | = headline (not an input) | 0.616-1.000 (prev. 0.468-0.833) | 0.301-0.939 (2 of 2) | 0.125-1.000 (4 of 4) |
| T2w_vs_same | AUC | prevalence | 0.500-0.500 (4 of 4) | 0.500-0.500 (4 of 4) | = headline (not an input) | 0.500-0.833 (prev. 0.500-0.833) | 0.500-0.500 (2 of 2) | 0.500-0.500 (4 of 4) |
| T2w_vs_same | AUC | gate1_rule | 0.250-1.000 (4 of 4) | 0.250-1.000 (4 of 4) | = headline (not an input) | 0.671-1.000 (prev. 0.500-0.833) | 0.678-0.762 (2 of 2) | 0.250-1.000 (4 of 4) |
| T2w_vs_same | AUC | account_age_heuristic | 0.426-1.000 (4 of 4) | 0.426-1.000 (4 of 4) | = headline (not an input) | 0.476-1.000 (prev. 0.500-0.833) | 0.444-0.827 (2 of 2) | 0.426-1.000 (4 of 4) |
| T2w_vs_same | AUC | logistic_regression | 0.375-1.000 (4 of 4) | 0.312-1.000 (4 of 4) | = headline (not an input) | 0.715-1.000 (prev. 0.500-0.833) | 0.458-0.911 (2 of 2) | 0.312-1.000 (4 of 4) |
| T2w_vs_same | AUC | gradient_boosting_tuned | 0.000-0.930 (4 of 4) | 0.000-1.000 (4 of 4) | = headline (not an input) | 0.643-0.967 (prev. 0.500-0.833) | 0.580-0.922 (2 of 2) | 0.000-1.000 (4 of 4) |
| T2open_vs_same | AUC | prevalence | 0.500-0.500 (4 of 4) | 0.500-0.500 (4 of 4) | = headline (not an input) | 0.176-0.333 (prev. 0.176-0.333) | 0.500-0.500 (2 of 2) | 0.500-0.500 (4 of 4) |
| T2open_vs_same | AUC | gate1_rule | 0.788-0.938 (4 of 4) | 0.788-0.938 (4 of 4) | = headline (not an input) | 0.482-0.810 (prev. 0.176-0.333) | 0.844-0.889 (2 of 2) | 0.788-0.938 (4 of 4) |
| T2open_vs_same | AUC | account_age_heuristic | 0.742-0.953 (4 of 4) | 0.742-0.953 (4 of 4) | = headline (not an input) | 0.363-0.903 (prev. 0.176-0.333) | 0.714-0.904 (2 of 2) | 0.742-0.953 (4 of 4) |
| T2open_vs_same | AUC | logistic_regression | 0.614-0.920 (4 of 4) | 0.500-0.897 (4 of 4) | = headline (not an input) | 0.381-0.885 (prev. 0.176-0.333) | 0.792-0.835 (2 of 2) | 0.619-0.920 (4 of 4) |
| T2open_vs_same | AUC | gradient_boosting_tuned | 0.752-1.000 (4 of 4) | 0.691-0.873 (4 of 4) | = headline (not an input) | 0.420-1.000 (prev. 0.176-0.333) | 0.748-0.943 (2 of 2) | 0.812-1.000 (4 of 4) |

n+ per fold (alleged positives in the test group; folds under 5 are listed but not evaluable); for the T2 tasks also n- (same-side control rows in the fold's cases that hold both classes, which the case-weighted AUC uses; A51 counts positives only):
- T1s, label_standard: `bubblemaps-military-cluster` n+=114; `maduro-2026-01` n+=5; `nobel-peace-2025` n+=8; `zachxbt-axiom-2026-02` n+=10 (4 evaluable)
- T1s, label_strict: `bubblemaps-military-cluster` n+=8; `maduro-2026-01` n+=1 (not evaluable); `zachxbt-axiom-2026-02` n+=9 (2 evaluable)
- T1s, label_broad: `bubblemaps-military-cluster` n+=114; `maduro-2026-01` n+=5; `nobel-peace-2025` n+=8; `zachxbt-axiom-2026-02` n+=10 (4 evaluable)
- T2s_vs_same, label_standard: `bubblemaps-military-cluster` n+=114, n-=162; `maduro-2026-01` n+=5, n-=1; `nobel-peace-2025` n+=8, n-=2; `zachxbt-axiom-2026-02` n+=10, n-=11 (4 evaluable)
- T2s_vs_same, label_strict: `bubblemaps-military-cluster` n+=8, n-=42; `zachxbt-axiom-2026-02` n+=9, n-=11 (2 evaluable)
- T2s_vs_same, label_broad: `bubblemaps-military-cluster` n+=114, n-=162; `maduro-2026-01` n+=5, n-=1; `nobel-peace-2025` n+=8, n-=2; `zachxbt-axiom-2026-02` n+=10, n-=11 (4 evaluable)
- T2w_vs_same, label_standard: `bubblemaps-military-cluster` n+=114, n-=100; `maduro-2026-01` n+=5, n-=1; `nobel-peace-2025` n+=8, n-=2; `zachxbt-axiom-2026-02` n+=10, n-=10 (4 evaluable)
- T2w_vs_same, label_strict: `bubblemaps-military-cluster` n+=8, n-=24; `zachxbt-axiom-2026-02` n+=9, n-=10 (2 evaluable)
- T2w_vs_same, label_broad: `bubblemaps-military-cluster` n+=114, n-=100; `maduro-2026-01` n+=5, n-=1; `nobel-peace-2025` n+=8, n-=2; `zachxbt-axiom-2026-02` n+=10, n-=10 (4 evaluable)
- T2open_vs_same, label_standard: `bubblemaps-military-cluster` n+=114, n-=383; `maduro-2026-01` n+=5, n-=10; `nobel-peace-2025` n+=8, n-=24; `zachxbt-axiom-2026-02` n+=10, n-=39 (4 evaluable)
- T2open_vs_same, label_strict: `bubblemaps-military-cluster` n+=8, n-=73; `zachxbt-axiom-2026-02` n+=9, n-=37 (2 evaluable)
- T2open_vs_same, label_broad: `bubblemaps-military-cluster` n+=114, n-=383; `maduro-2026-01` n+=5, n-=10; `nobel-peace-2025` n+=8, n-=24; `zachxbt-axiom-2026-02` n+=10, n-=39 (4 evaluable)

**Seed spread (A56; controls drawn with seeds 192-196; precise, `label_standard`).** Mean [min, max] over the seeds of the lower and upper ends of each cell's range:

| Task | Model | Range low end | Range high end | Seeds |
|---|---|---|---|---|
| T2s_vs_same | logistic_regression | 0.350 [0.312, 0.375] | 1.000 [1.000, 1.000] | 5 |
| T2s_vs_same | gate1_rule | 0.250 [0.250, 0.250] | 1.000 [1.000, 1.000] | 5 |
| T2s_vs_same | account_age_heuristic | 0.438 [0.438, 0.438] | 0.600 [0.600, 0.600] | 5 |
| T2w_vs_same | logistic_regression | 0.375 [0.375, 0.375] | 1.000 [1.000, 1.000] | 5 |
| T2w_vs_same | gate1_rule | 0.250 [0.250, 0.250] | 1.000 [1.000, 1.000] | 5 |
| T2w_vs_same | account_age_heuristic | 0.427 [0.426, 0.429] | 1.000 [1.000, 1.000] | 5 |
| T2open_vs_same | logistic_regression | 0.611 [0.608, 0.614] | 0.916 [0.900, 0.940] | 5 |
| T2open_vs_same | gate1_rule | 0.782 [0.776, 0.788] | 0.940 [0.938, 0.942] | 5 |
| T2open_vs_same | account_age_heuristic | 0.750 [0.742, 0.755] | 0.955 [0.953, 0.957] | 5 |
| T2s_same_side | logistic_regression | 0.760 [0.750, 0.765] | 0.834 [0.833, 0.836] | 5 |
| T2s_same_side | gate1_rule | 0.634 [0.618, 0.650] | 0.818 [0.817, 0.819] | 5 |
| T2s_same_side | account_age_heuristic | 0.589 [0.588, 0.590] | 0.604 [0.591, 0.609] | 5 |
| T2s | logistic_regression | 0.546 [0.531, 0.552] | 1.000 [1.000, 1.000] | 5 |
| T2s | gate1_rule | 0.699 [0.688, 0.706] | 0.994 [0.994, 0.994] | 5 |
| T2s | account_age_heuristic | 0.566 [0.559, 0.569] | 0.644 [0.643, 0.644] | 5 |

**Secondary tasks** (no gradient boosting): the A52 tasks (alleged episodes with a same-side control, compared with same-side and other-side controls), the A27/A33 tasks on all alleged episodes, T1 and T2.

| Task | Metric | Model | label_standard | label_strict | label_broad |
|---|---|---|---|---|---|
| T2s_same_side | AUC | gate1_rule | 0.618-0.818 (2 of 4) | 0.618-0.868 (2 of 2) | 0.618-0.818 (2 of 4) |
| T2s_same_side | AUC | account_age_heuristic | 0.589-0.591 (2 of 4) | 0.471-0.591 (2 of 2) | 0.589-0.591 (2 of 4) |
| T2s_same_side | AUC | logistic_regression | 0.754-0.833 (2 of 4) | 0.754-0.767 (2 of 2) | 0.754-0.853 (2 of 4) |
| T2w_same_side | AUC | gate1_rule | 0.620-0.862 (2 of 4) | 0.620-0.778 (2 of 2) | 0.620-0.862 (2 of 4) |
| T2w_same_side | AUC | account_age_heuristic | 0.525-0.725 (2 of 4) | 0.525-0.764 (2 of 2) | 0.525-0.725 (2 of 4) |
| T2w_same_side | AUC | logistic_regression | 0.700-0.844 (2 of 4) | 0.615-0.700 (2 of 2) | 0.680-0.860 (2 of 4) |
| T2open_same_side | AUC | gate1_rule | 0.827-0.926 (3 of 4) | 0.854-0.890 (2 of 2) | 0.827-0.926 (3 of 4) |
| T2open_same_side | AUC | account_age_heuristic | 0.784-0.950 (3 of 4) | 0.760-0.895 (2 of 2) | 0.784-0.950 (3 of 4) |
| T2open_same_side | AUC | logistic_regression | 0.680-0.854 (3 of 4) | 0.809-0.850 (2 of 2) | 0.680-0.843 (3 of 4) |
| T2s | AUC | gate1_rule | 0.688-0.994 (4 of 4) | 0.728-0.868 (2 of 3) | 0.688-0.994 (4 of 4) |
| T2s | AUC | account_age_heuristic | 0.559-0.644 (4 of 4) | 0.471-0.559 (2 of 3) | 0.559-0.644 (4 of 4) |
| T2s | AUC | logistic_regression | 0.531-1.000 (4 of 4) | 0.775-0.878 (2 of 3) | 0.510-1.000 (4 of 4) |
| T2w | AUC | gate1_rule | 0.716-1.000 (4 of 4) | 0.752-0.889 (2 of 3) | 0.716-1.000 (4 of 4) |
| T2w | AUC | account_age_heuristic | 0.464-0.700 (4 of 4) | 0.432-0.459 (2 of 3) | 0.464-0.700 (4 of 4) |
| T2w | AUC | logistic_regression | 0.450-1.000 (4 of 4) | 0.808-0.852 (2 of 3) | 0.442-1.000 (4 of 4) |
| T2open | AUC | gate1_rule | 0.820-0.972 (4 of 4) | 0.854-0.883 (2 of 3) | 0.820-0.972 (4 of 4) |
| T2open | AUC | account_age_heuristic | 0.777-0.977 (4 of 4) | 0.760-0.879 (2 of 3) | 0.777-0.977 (4 of 4) |
| T2open | AUC | logistic_regression | 0.684-0.967 (4 of 4) | 0.810-0.849 (2 of 3) | 0.684-0.967 (4 of 4) |
| T1 | AP | gate1_rule | 0.052-0.830 (4 of 4) | 0.005-0.304 (2 of 3) | 0.052-0.830 (4 of 4) |
| T1 | AP | account_age_heuristic | 0.002-0.058 (4 of 4) | 0.000-0.032 (2 of 3) | 0.002-0.058 (4 of 4) |
| T1 | AP | logistic_regression | 0.180-0.908 (4 of 4) | 0.071-0.444 (2 of 3) | 0.185-0.853 (4 of 4) |
| T2 | AUC | gate1_rule | 0.836-0.990 (4 of 4) | 0.859-0.889 (2 of 3) | 0.836-0.990 (4 of 4) |
| T2 | AUC | account_age_heuristic | 0.789-0.980 (4 of 4) | 0.789-0.878 (2 of 3) | 0.789-0.980 (4 of 4) |
| T2 | AUC | logistic_regression | 0.676-0.964 (4 of 4) | 0.833-0.859 (2 of 3) | 0.669-0.969 (4 of 4) |

T3 (case vs twin markets) is reported only over all matched case markets (A59): 484 case markets vs 2292 twins, logistic regression 0.504-0.980 (5 of 6), time split 0.825. T3b is dropped. Full per-fold results, the leakage lists and known shortcuts are in `benchmarks/README.md` and `benchmarks/baselines.json`.

## Coverage

- Cases by grade: E1 4, E2 3, E3 10, E4 13, E5 28, E6 8. Investigation outcome: unresolved 44, under_investigation 10, sanctioned 4, charged 3, cleared_analyst 2, disputed 2, cleared_official 1.
- Claims: 124 (109 verified by reading the source page, 15 pending).
- Twin markets: 2,791 for 525 case markets (A46: chosen from the full Polymarket-v1 catalog with the A38 question-type and subject rules; plus A53: 305 twins for 61 case markets after the tape end, categories from the Gamma tag map `data/gamma_tag_map.csv`, fills from the Data API; 141 case markets have no twins because they never traded: no fills and zero Gamma volume, 76 inside the tape period and 65 after it; A58 checked them against the dated snapshot); placebo markets: 4,172.
- Claim timing (A42, A49): 9 claims were published before their alleged market resolved (`ex_ante`); the alleged side won in 8 of 9. Only 2 of them are dated a full day before the resolution (1 won); the others are dated on the resolution day (`claim_day_contains_resolution`). The March 31 ceasefire flag (CL0031) is the clearest ex-ante claim, and its market resolved No.
- Trades: Polymarket-v1 (Hugging Face, 746 M fills to 2026-04-28) and the Polymarket Data API v2 after that. Kalshi trades and accounts are not public here.

## Limitations

- Labels are allegations by sources; grades say how strong the source is, not whether trading was informed.
- Selection bias (PROTOCOL 8): what was noticed and published. Ordinary-looking informed trading is missing.
- Few, clustered positives; results on 1-6 test cases are noisy. Report per case and case-weighted.
- Cluster members (`label_standard`) are linked by money flows, not flagged one by one.
- The money graph is not built (no archive Polygon RPC); funding features are empty.
- 15 claims are pending (pages blocked or unread); the blind second-extractor check (A4) is pending.
- Rule outputs (coordinated-buyer rule, Gate 1, ACDC, Inca) are screens with known false-positive rates, not labels.
- In the strict Maduro fold (one positive), results rest on a single wallet; under A51 that fold is not evaluable (its value is still listed in `baselines.json`).
- In the A55 tasks a fold is evaluable with at least 5 positives whatever its number of controls (A51). In T2s_vs_same and T2w_vs_same the `maduro-2026-01` and `nobel-peace-2025` folds hold only 1, 2 same-side controls, so their AUCs (0, 0.25, 0.375 or 1 in several cells) rest on a handful of pairs; read the ranges with the n+ and n- lists.
- Positions are economic and net of full sets (A34-A34.2): a SELL of a token the wallet did not hold is read as a BUY of the other token, and a held Yes + No pair counts as no direction. The raw fills are unchanged and the raw view stays comparable (`raw_view_prenews_buy`, `econ_inferred_buy_usdc_pre`). Merges cannot be inferred from fills, so some full sets come from buys of both tokens. In this view 111 of 112 `label_standard` wallets have a directional pre-news position in their case. The share of directional pre-news positions that exist only in the economic view is 35% in case markets, 38% in twins and 51% in placebos (precise cut; the same for non-market-makers): the re-reading is market mechanics, not a case-market signal.
- `is_market_maker` is a reporting flag with a simple rule (both tokens traded in most active minutes); it also flags some large one-way buyers (see the run-11 report).

## Ethics, data protection and removal

No personal names; no identity work; market titles naming listed people are withheld. Pseudonymous addresses can be personal data: see `docs/DATA_PROTECTION.md` (lawful basis, minimisation, retention, rights). To submit a case, correct a row or request removal, see `CONTRIBUTING.md`. A subject's reply is recorded in `claims.right_of_reply`. How claims were extracted (an AI model under a written protocol) and the blind-check status: `docs/EXTRACTION.md`.

## Licence

CC-BY-4.0 for PMITC tables and docs; MIT for code. Polymarket-v1 (TimeSeventeen, CC-BY-4.0) for `source = hf_polymarket_v1` fills. Upstream licences: `docs/LICENSES_UPSTREAM.md`.

## How to cite

> Yildiz, I. (2026). *Prediction-Market Informed-Trading Casebook (PMITC)*, version 1.4.0 [dataset]. Protocol v1.0 with amendments A1 to A60. https://github.com/ibrhmyi/insider

See `docs/CITATION.cff`. Please also cite Polymarket-v1 for the fills.

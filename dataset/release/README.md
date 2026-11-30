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

# PMITC v1.3.0: Prediction-Market Informed-Trading Casebook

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
| `episodes` | 60,163 | Per (wallet, market, token) episode of documented wallets and their matched controls; pre-news features, then _post outcomes. |
| `controls` | 56,399 | Matched controls (A6.10, seed 192) with relaxation flags, per t_news version. |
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

## Benchmarks (PROTOCOL A23, A26, A27, A29, A32-A35, A37, A51, A52, A54; `benchmarks/`)

Leave-one-group-out over connected case groups (A37: cases sharing a market or Gamma event are one group) with at least 3 `label_standard` wallets. Positives are alleged positions (A35): the target is `label_<set> & is_alleged_position`. Only `t_news_reliable = true` markets (A29) and directional pre-news positions in the economic view (A34-A34.2). Precise news times; seed 192. Models train on `label_standard` (`label_broad` for its own column); the `label_strict` column scores the same models on strict positives.

- **Evaluable folds (A51).** A fold counts only if its test group holds at least 5 positives of the evaluated label set. Every cell gives the range over evaluable folds and "(evaluable of all folds)"; with fewer than 6 evaluable folds (A32) there is no mean, SD or single number. Every fold, evaluable or not, is listed with its value and n+ in `baselines.json`.
- **Headline T2 (A52).** `T2s_same_side`, `T2w_same_side` and `T2open_same_side` keep only alleged episodes that have at least one same-side control (with all their controls). The A27/A33 tasks on all alleged episodes (`T2s`, `T2w`, `T2open`) are secondary. Episodes kept and dropped (`label_standard`): T2s: 122 kept, 18 dropped (strict 16/5); T2w: 117 kept, 23 dropped (strict 14/7); T2open: 135 kept, 5 dropped (strict 19/2).
- **No time split (A54).** The time split is retired for the alleged-position tasks: 114 of the 140 `label_standard` alleged positives are in one group, `bubblemaps-military-cluster` (`bubblemaps-military-cluster`, `khamenei-removal-2026`, `us-iran-ceasefire-2026-03`, `us-iran-ceasefire-2026-04-07`, `us-iran-strike-2026-02-28`), dated by its first claim (2026-02-28), so its test part had no alleged positive. It is kept for the wallet-level secondary results and for T3/T3b over all matched case markets.

| Task | Metric | Model | label_standard | label_strict (eval only) | label_broad |
|---|---|---|---|---|---|
| T1s (headline) | AP | prevalence | 0.020-0.148 (4 of 4) | 0.004-0.024 (2 of 3) | 0.020-0.148 (4 of 4) |
| T1s (headline) | AP | gate1_rule | 0.216-0.844 (4 of 4) | 0.090-0.308 (2 of 3) | 0.216-0.844 (4 of 4) |
| T1s (headline) | AP | account_age_heuristic | 0.088-0.696 (4 of 4) | 0.043-0.105 (2 of 3) | 0.088-0.696 (4 of 4) |
| T1s (headline) | AP | logistic_regression | 0.312-0.729 (4 of 4) | 0.144-0.440 (2 of 3) | 0.319-0.725 (4 of 4) |
| T1s (headline) | AP | gradient_boosting_tuned | 0.128-0.975 (4 of 4) | 0.073-0.203 (2 of 3) | 0.137-0.925 (4 of 4) |
| T2s_same_side (headline) | AUC | prevalence | 0.500-0.500 (2 of 4) | 0.500-0.500 (2 of 2) | 0.500-0.500 (2 of 4) |
| T2s_same_side (headline) | AUC | gate1_rule | 0.635-0.819 (2 of 4) | 0.635-0.869 (2 of 2) | 0.635-0.819 (2 of 4) |
| T2s_same_side (headline) | AUC | account_age_heuristic | 0.590-0.609 (2 of 4) | 0.472-0.609 (2 of 2) | 0.590-0.609 (2 of 4) |
| T2s_same_side (headline) | AUC | logistic_regression | 0.765-0.832 (2 of 4) | 0.763-0.765 (2 of 2) | 0.765-0.855 (2 of 4) |
| T2s_same_side (headline) | AUC | gradient_boosting_tuned | 0.829-0.948 (2 of 4) | 0.826-0.948 (2 of 2) | 0.814-0.948 (2 of 4) |
| T2w_same_side (headline) | AUC | prevalence | 0.500-0.500 (2 of 4) | 0.500-0.500 (2 of 2) | 0.500-0.500 (2 of 4) |
| T2w_same_side (headline) | AUC | gate1_rule | 0.620-0.862 (2 of 4) | 0.620-0.778 (2 of 2) | 0.620-0.862 (2 of 4) |
| T2w_same_side (headline) | AUC | account_age_heuristic | 0.525-0.723 (2 of 4) | 0.525-0.764 (2 of 2) | 0.525-0.723 (2 of 4) |
| T2w_same_side (headline) | AUC | logistic_regression | 0.710-0.844 (2 of 4) | 0.615-0.710 (2 of 2) | 0.680-0.860 (2 of 4) |
| T2w_same_side (headline) | AUC | gradient_boosting_tuned | 0.864-0.920 (2 of 4) | 0.742-0.920 (2 of 2) | 0.858-0.860 (2 of 4) |
| T2open_same_side (headline) | AUC | prevalence | 0.500-0.500 (3 of 4) | 0.500-0.500 (2 of 2) | 0.500-0.500 (3 of 4) |
| T2open_same_side (headline) | AUC | gate1_rule | 0.827-0.926 (3 of 4) | 0.851-0.862 (2 of 2) | 0.827-0.926 (3 of 4) |
| T2open_same_side (headline) | AUC | account_age_heuristic | 0.784-0.950 (3 of 4) | 0.765-0.884 (2 of 2) | 0.784-0.950 (3 of 4) |
| T2open_same_side (headline) | AUC | logistic_regression | 0.665-0.851 (3 of 4) | 0.824-0.828 (2 of 2) | 0.669-0.849 (3 of 4) |
| T2open_same_side (headline) | AUC | gradient_boosting_tuned | 0.787-0.936 (3 of 4) | 0.864-0.942 (2 of 2) | 0.757-0.913 (3 of 4) |
| T2s (secondary) | AUC | prevalence | 0.500-0.500 (4 of 4) | 0.500-0.500 (2 of 3) | 0.500-0.500 (4 of 4) |
| T2s (secondary) | AUC | gate1_rule | 0.697-0.994 (4 of 4) | 0.736-0.869 (2 of 3) | 0.697-0.994 (4 of 4) |
| T2s (secondary) | AUC | account_age_heuristic | 0.569-0.645 (4 of 4) | 0.472-0.569 (2 of 3) | 0.569-0.645 (4 of 4) |
| T2s (secondary) | AUC | logistic_regression | 0.552-1.000 (4 of 4) | 0.772-0.878 (2 of 3) | 0.521-1.000 (4 of 4) |
| T2s (secondary) | AUC | gradient_boosting_tuned | 0.375-1.000 (4 of 4) | 0.907-0.976 (2 of 3) | 0.469-1.000 (4 of 4) |
| T2w (secondary) | AUC | prevalence | 0.500-0.500 (4 of 4) | 0.500-0.500 (2 of 3) | 0.500-0.500 (4 of 4) |
| T2w (secondary) | AUC | gate1_rule | 0.716-1.000 (4 of 4) | 0.752-0.889 (2 of 3) | 0.716-1.000 (4 of 4) |
| T2w (secondary) | AUC | account_age_heuristic | 0.464-0.700 (4 of 4) | 0.432-0.459 (2 of 3) | 0.464-0.700 (4 of 4) |
| T2w (secondary) | AUC | logistic_regression | 0.450-1.000 (4 of 4) | 0.809-0.856 (2 of 3) | 0.442-1.000 (4 of 4) |
| T2w (secondary) | AUC | gradient_boosting_tuned | 0.575-1.000 (4 of 4) | 0.885-0.952 (2 of 3) | 0.400-1.000 (4 of 4) |
| T2open (secondary) | AUC | prevalence | 0.500-0.500 (4 of 4) | 0.500-0.500 (2 of 3) | 0.500-0.500 (4 of 4) |
| T2open (secondary) | AUC | gate1_rule | 0.819-0.972 (4 of 4) | 0.851-0.854 (2 of 3) | 0.819-0.972 (4 of 4) |
| T2open (secondary) | AUC | account_age_heuristic | 0.778-0.977 (4 of 4) | 0.765-0.867 (2 of 3) | 0.778-0.977 (4 of 4) |
| T2open (secondary) | AUC | logistic_regression | 0.673-0.967 (4 of 4) | 0.838-0.845 (2 of 3) | 0.676-0.967 (4 of 4) |
| T2open (secondary) | AUC | gradient_boosting_tuned | 0.790-0.977 (4 of 4) | 0.843-0.944 (2 of 3) | 0.816-1.000 (4 of 4) |
| T1 (secondary) | AP | prevalence | 0.001-0.005 (4 of 4) | 0.000-0.003 (2 of 3) | 0.001-0.005 (4 of 4) |
| T1 (secondary) | AP | gate1_rule | 0.052-0.830 (4 of 4) | 0.005-0.304 (2 of 3) | 0.052-0.830 (4 of 4) |
| T1 (secondary) | AP | account_age_heuristic | 0.002-0.058 (4 of 4) | 0.000-0.032 (2 of 3) | 0.002-0.058 (4 of 4) |
| T1 (secondary) | AP | logistic_regression | 0.180-0.908 (4 of 4) | 0.071-0.444 (2 of 3) | 0.185-0.853 (4 of 4) |
| T2 (secondary) | AUC | prevalence | 0.500-0.500 (4 of 4) | 0.500-0.500 (2 of 3) | 0.500-0.500 (4 of 4) |
| T2 (secondary) | AUC | gate1_rule | 0.827-0.990 (4 of 4) | 0.854-0.891 (2 of 3) | 0.827-0.990 (4 of 4) |
| T2 (secondary) | AUC | account_age_heuristic | 0.783-0.980 (4 of 4) | 0.782-0.880 (2 of 3) | 0.783-0.980 (4 of 4) |
| T2 (secondary) | AUC | logistic_regression | 0.671-0.969 (4 of 4) | 0.833-0.843 (2 of 3) | 0.661-0.969 (4 of 4) |
| T3 (secondary) | AUC | prevalence | 0.500-0.500 (1 of 3) | no evaluable fold (0 of 2) | 0.500-0.500 (1 of 3) |
| T3 (secondary) | AUC | gate1_rule | 0.863-0.863 (1 of 3) | no evaluable fold (0 of 2) | 0.863-0.863 (1 of 3) |
| T3 (secondary) | AUC | logistic_regression | 1.000-1.000 (1 of 3) | no evaluable fold (0 of 2) | 0.998-0.998 (1 of 3) |
| T3 (secondary) | AUC | gradient_boosting_tuned | 0.500-0.500 (1 of 3) | no evaluable fold (0 of 2) | 0.500-0.500 (1 of 3) |
| T3b (secondary) | AUC | prevalence | 0.500-0.500 (1 of 4) | no evaluable fold (0 of 3) | 0.500-0.500 (1 of 4) |
| T3b (secondary) | AUC | gate1_rule | 0.503-0.503 (1 of 4) | no evaluable fold (0 of 3) | 0.503-0.503 (1 of 4) |
| T3b (secondary) | AUC | logistic_regression | 0.987-0.987 (1 of 4) | no evaluable fold (0 of 3) | 0.986-0.986 (1 of 4) |
| T3b (secondary) | AUC | gradient_boosting_tuned | 0.965-0.965 (1 of 4) | no evaluable fold (0 of 3) | 0.962-0.962 (1 of 4) |

**Evaluable strict folds (headline tasks): T1s 2, T2s_same_side 2, T2w_same_side 2, T2open_same_side 2.** n+ per fold:
- T1s: `loco:bubblemaps-military-cluster` n+=8; `loco:maduro-2026-01` n+=1 (not evaluable); `loco:zachxbt-axiom-2026-02` n+=9 (2 evaluable)
- T2s_same_side: `loco:bubblemaps-military-cluster` n+=8; `loco:zachxbt-axiom-2026-02` n+=5 (2 evaluable)
- T2w_same_side: `loco:bubblemaps-military-cluster` n+=7; `loco:zachxbt-axiom-2026-02` n+=5 (2 evaluable)
- T2open_same_side: `loco:bubblemaps-military-cluster` n+=8; `loco:zachxbt-axiom-2026-02` n+=8 (2 evaluable)
- T2s: `loco:bubblemaps-military-cluster` n+=8; `loco:maduro-2026-01` n+=1 (not evaluable); `loco:zachxbt-axiom-2026-02` n+=9 (2 evaluable)
- T2w: `loco:bubblemaps-military-cluster` n+=8; `loco:maduro-2026-01` n+=1 (not evaluable); `loco:zachxbt-axiom-2026-02` n+=9 (2 evaluable)
- T2open: `loco:bubblemaps-military-cluster` n+=8; `loco:maduro-2026-01` n+=1 (not evaluable); `loco:zachxbt-axiom-2026-02` n+=9 (2 evaluable)
- T1: `loco:bubblemaps-military-cluster` n+=8; `loco:maduro-2026-01` n+=1 (not evaluable); `loco:zachxbt-axiom-2026-02` n+=9 (2 evaluable)
- T2: `loco:bubblemaps-military-cluster` n+=8; `loco:maduro-2026-01` n+=1 (not evaluable); `loco:zachxbt-axiom-2026-02` n+=9 (2 evaluable)
- T3: `loco:bubblemaps-military-cluster` n+=4 (not evaluable); `loco:maduro-2026-01` n+=1 (not evaluable) (0 evaluable)
- T3b: `loco:bubblemaps-military-cluster` n+=4 (not evaluable); `loco:maduro-2026-01` n+=1 (not evaluable); `loco:zachxbt-axiom-2026-02` n+=1 (not evaluable) (0 evaluable)

`label_standard`, headline tasks:
- T1s: `loco:bubblemaps-military-cluster` n+=114; `loco:maduro-2026-01` n+=5; `loco:nobel-peace-2025` n+=8; `loco:zachxbt-axiom-2026-02` n+=10 (4 evaluable)
- T2s_same_side: `loco:bubblemaps-military-cluster` n+=109; `loco:maduro-2026-01` n+=1 (not evaluable); `loco:nobel-peace-2025` n+=4 (not evaluable); `loco:zachxbt-axiom-2026-02` n+=5 (2 evaluable)
- T2w_same_side: `loco:bubblemaps-military-cluster` n+=106; `loco:maduro-2026-01` n+=1 (not evaluable); `loco:nobel-peace-2025` n+=3 (not evaluable); `loco:zachxbt-axiom-2026-02` n+=5 (2 evaluable)
- T2open_same_side: `loco:bubblemaps-military-cluster` n+=112; `loco:maduro-2026-01` n+=3 (not evaluable); `loco:nobel-peace-2025` n+=8; `loco:zachxbt-axiom-2026-02` n+=9 (3 evaluable)

## Coverage

- Cases by grade: E1 4, E2 3, E3 10, E4 13, E5 28, E6 8. Investigation outcome: unresolved 44, under_investigation 10, sanctioned 4, charged 3, cleared_analyst 2, disputed 2, cleared_official 1.
- Claims: 124 (109 verified by reading the source page, 15 pending).
- Twin markets: 2,791 for 525 case markets (A46: chosen from the full Polymarket-v1 catalog with the A38 question-type and subject rules; plus A53: 305 twins for 61 case markets after the tape end, categories from the Gamma tag map `data/gamma_tag_map.csv`, fills from the Data API; 76 case markets missing from the tape that ended inside it, and 65 post-tape ones with zero volume in their cached Gamma record, still have no twins); placebo markets: 4,172.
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
- Positions are economic and net of full sets (A34-A34.2): a SELL of a token the wallet did not hold is read as a BUY of the other token, and a held Yes + No pair counts as no direction. The raw fills are unchanged and the raw view stays comparable (`raw_view_prenews_buy`, `econ_inferred_buy_usdc_pre`). Merges cannot be inferred from fills, so some full sets come from buys of both tokens. In this view 111 of 112 `label_standard` wallets have a directional pre-news position in their case. The share of directional pre-news positions that exist only in the economic view is 35% in case markets, 38% in twins and 51% in placebos (precise cut; the same for non-market-makers): the re-reading is market mechanics, not a case-market signal.
- `is_market_maker` is a reporting flag with a simple rule (both tokens traded in most active minutes); it also flags some large one-way buyers (see the run-11 report).

## Ethics, data protection and removal

No personal names; no identity work; market titles naming listed people are withheld. Pseudonymous addresses can be personal data: see `docs/DATA_PROTECTION.md` (lawful basis, minimisation, retention, rights). To submit a case, correct a row or request removal, see `CONTRIBUTING.md`. A subject's reply is recorded in `claims.right_of_reply`. How claims were extracted (an AI model under a written protocol) and the blind-check status: `docs/EXTRACTION.md`.

## Licence

CC-BY-4.0 for PMITC tables and docs; MIT for code. Polymarket-v1 (TimeSeventeen, CC-BY-4.0) for `source = hf_polymarket_v1` fills. Upstream licences: `docs/LICENSES_UPSTREAM.md`.

## How to cite

> Yildiz, I. (2026). *Prediction-Market Informed-Trading Casebook (PMITC)*, version 1.3.0 [dataset]. Protocol v1.0 with amendments A1 to A54. https://github.com/ibrhmyi/insider

See `docs/CITATION.cff`. Please also cite Polymarket-v1 for the fills.

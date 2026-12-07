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
- config_name: aggregate_disclosures
  data_files: "data/aggregate_disclosures.parquet"
- config_name: kalshi_markets
  data_files: "data/kalshi_markets.parquet"
- config_name: kalshi_market_minutes
  data_files: "data/kalshi_market_minutes.parquet"
- config_name: kalshi_comparison_markets
  data_files: "data/kalshi_comparison_markets.parquet"
- config_name: funding_edges
  data_files: "data/funding_edges.parquet"
- config_name: wallet_funding
  data_files: "data/wallet_funding.parquet"
---

# PMITC v2.1.0: Prediction-Market Informed-Trading Casebook

PMITC is a source-traced register of **publicly documented, suspected** informed trading on prediction markets (Polymarket and Kalshi): 111 cases and 280 claims from courts, regulators, platforms, researchers, journalists and on-chain analysts, each graded E1 (adjudicated) to E6 (rule-based screen), joined to the trades. For every case market it ships every fill, every buyer before the news, matched controls, hard negatives, same-category "twin" markets and placebo markets where nobody can know the outcome early, so that detection methods can be trained and tested honestly. **Every label is an allegation by a named source ("flagged by <source>"), not a finding.** No table contains a personal name.

![Cases on a timeline by evidence grade](docs/cases_timeline.png)

> **Read first.** (1) Labels are allegations; only E1 is adjudicated, and E1 is mostly Kalshi discipline without public wallets. (2) Positives are few and clustered: 30 wallets in `label_strict`, 153 in `label_broad`, and two cases hold 74 of the 153 broad positives. (3) The collection over-represents fresh wallets making large, cheap, well-timed bets on viral markets; do not estimate prevalence from it.

## Quick start

```python
import pandas as pd; positions = pd.read_parquet("data/positions.parquet", filters=[("t_news_version", "==", "precise"), ("t_news_reliable", "==", True)])  # A29 default
from datasets import load_dataset; wallets = load_dataset("ibrhmyi/pmit", "wallets", split="train")   # Hugging Face
print(positions.groupby("market_set").label_strict.sum(), wallets.num_rows)
```

Notebooks: `notebooks/01_quickstart.ipynb` (load, join, plot), `02_case_study.ipynb` (the Maduro market: price path, the wallet's buys, matched controls), `03_benchmarks.ipynb`. Requirements: `requirements.txt` (pinned); rebuilding from scratch takes about 7 hours and 45 GB of disk (`docs/REBUILD.md`).

## Tables

| Table | Rows | One row is |
|---|---|---|
| `cases` | 111 | One row per case (underlying event). Derived from claims (build/build_cases.py) plus market and wallet counts. |
| `claims` | 280 | One row per claim: one statement by one source at one time (PROTOCOL 2, 6). Claims are never edited; contradictions go to contradictions. |
| `wallets` | 308 | One row per (wallet, case) label. Labels are allegations by the named source, not findings. |
| `markets` | 1,287 | One row per (case, market). Ladders are full Gamma events (A6.5). Titles withheld where they name the alleged trader (A12.6). |
| `placebo_markets` | 5,174 | One row per placebo market (A14) with its matched case market; case-market rows that could not be matched appear with NULL placebo fields. |
| `fills` | 72,728,952 | Every leg of every fill in case and placebo markets, plus every leg of labelled wallets elsewhere. Parquet only (split into parts). |
| `positions` | 16,994,187 | All-buyer positions before the cut (C2): the full population a detector must search, case and placebo markets. |
| `episodes` | 64,962 | Per (wallet, market, token) episode of documented wallets and their matched controls; pre-news features, then _post outcomes. |
| `controls` | 60,846 | Matched controls (A6.10, seed 192) with relaxation flags, per t_news version. |
| `weak_labels` | 2,651,672 | Per wallet in Polymarket-v1: ACDC reconstruction and Inca rule (A6.9, E6), and Gate 1/2 counts (A16). Rule outputs, never merged with claims. |
| `market_minutes` | 2,217,325 | One row per market, version and UTC minute with fills, cut - 48 h to + 24 h (A9.3, A10.2, A14). Prices (vwap, last_price) are of the Yes token, or of the first listed outcome where there is no Yes (A44); volumes cover both tokens; raw fills. |
| `contradictions` | 42 | Places where the trades disagree with a claim (the claim is never edited), incl. the run-7 amount checks (gap > 10%). |
| `edges` | 416 | Money links between addresses from the seed sources (funding, Relay handoff, Safe owner, cash-out). Not expanded (A12.2). |
| `twin_markets` | 4,120 | One row per twin market (A22, A38): a resolved market of the same category and question type, volume decile, duration band and year as a case market, never a placebo category or the same subject, in no claim; unmatched case-market rows have NULL twin fields. |
| `hard_negatives` | 12,667 | One row per hard negative (A21): a position or wallet that matches the suspect profile but is a negative. |
| `claim_positions` | 292 | A35: one row per (claim, market, side) a claim describes, mapped by hand from claim text and market questions without looking at outcomes. |
| `claim_wallet_links` | 144 | One row per (claim, wallet, link type): how a claim names a wallet (A20). Used for wallet_grade and label_strict. |
| `aggregate_disclosures` | 37 | A66: one row per aggregate statement (counts of investigations, referrals, screens, advisories); never a case and never a label. |
| `kalshi_markets` | 42 | A68: one row per (case, Kalshi market) with public market metadata (no authentication, no trader identifiers); market-level tasks only, never wallet-level. |
| `kalshi_market_minutes` | 222,346 | A68: one row per (case, Kalshi market, UTC minute) with at least one public trade: counts, volume and Yes-price bars. No trader identifiers exist in the source. A75 (v2.1.0): also the twin and placebo Kalshi markets of kalshi_comparison_markets (market_set); full public history, never filtered by t_ref, never imputed. |
| `kalshi_comparison_markets` | 223 | A75/A80 (v2.1.0): one row per (Kalshi case market, twin or placebo Kalshi market), selected before any comparison price was read (build/v2_1/e_kalshi). Market-level analysis only; never in wallet-level tasks. |
| `funding_edges` | 19 | A74 (v2.1.0), build/v2_1/d_moneygraph: descriptive only, never a model input or score input (exists only for labelled wallets). One row per verified Polygon USDC / USDC.e / POL transfer between two flagged wallets or from a flagged funder; no unflagged third party is expanded or named. |
| `wallet_funding` | 153 | A74 (v2.1.0), build/v2_1/d_moneygraph: descriptive only, never a model input or score input (exists only for labelled wallets). One row per (labelled wallet, case): first inbound USDC / USDC.e funding before the wallet's first case-market buy, and the bet as a share of the deposit. |

Every column has a type, unit, allowed values, source and leakage note in `docs/CODEBOOK.md`. Parquet for all tables; CSV for tables under 50 MB. Keys: every table has a declared primary key; ids are stable (`case_id`, `claim_id`, `condition_id`, `asset_id`, `wallet`, `episode_id`). Timestamps are UTC; amounts carry units in their names (`_usdc`, `_shares`, `_price_usdc`, `_unix`, `_days`, `_hours`).

## Label sets (PROTOCOL A20)

| Set | Definition | Wallets | Cases |
|---|---|---|---|
| `label_standard` (main training label) | trade-confirmed, informed trading, case grade E1-E4 (includes cluster members linked by money flows) | 125 | 12 |
| `label_strict` (evaluation only) | label_standard, linked to an E1-E3 claim or named by address or resolved handle in an E4 claim, with a buy before the precise news time | 30 | 9 |
| `label_broad` | trade-confirmed, informed trading, case grade E1-E5 (= `is_documented`) | 153 | 31 |

**`label_standard` is the main training label; `label_strict` is evaluation-only** (models are trained on `label_standard` and scored on strict positives, A26). `label_strict` also needs a buy before the market's precise news time; 0 wallet(s) meet the rest of the rule without one (`strict_no_prenews`). Other label columns are kept separate and never merged: `hard_negative` (A21: 12,667 rows; look-alike losers, look-alike winners in placebo markets, cleared cases), `coordinated_rule_fired` (rule output; about 1/3 expected by chance; may include copy-traders; not an allegation), `gate1`/`gate2a`/`gate2b` (frozen screens), `acdc_class` (reconstruction, not a label), `inca_flag` (published rule only; broader than Inca's list), `is_control`, `is_placebo_market`, `is_twin_market`.

**Positives are alleged positions (A35).** A wallet's alleged positions are the (market, side) pairs its own claims, or its cluster's claims, describe (`claim_positions`, mapped from claim text and market questions only; A35.1, A48). Of 577 pre-news positions of labelled wallets in their own cases (precise cut), 193 are alleged; the other 384 are `role = labelled_other_position` in `episodes` and are not positives. Of the 43 losing suspected-side positions, 36 are labelled-other positions and **7 are alleged positions** (v2.0: alleged positions can lose; in v1.5.1 none did). On alleged positions: `label_strict` 57 positions from 24 wallets in 8 cases, `label_standard` 175 from 90 wallets in 9 cases, `label_broad` 193 from 107 wallets in 21 cases. 41 labelled wallets drop out (32 because no claim names a market or side, e.g. all of `kpmg-earnings-2025-26` and `world-cup-2026-06`; 9 because they held no alleged market and side before the cut; `logs/a35_dropouts.csv`). The wallet-level version (any position of a labelled wallet) is reported as secondary (`baselines.json`, `wallet_level`). **The benchmark target is `label_<set> & is_alleged_position`, not `label_<set>` alone:** the `label_*` columns are also true on `role = labelled_other_position` rows (2,600 rows for `label_standard` in `episodes` over both news-time versions and the four control designs; 359 in the precise, standard-design rows, including 32 of the 36 losing positions; all 36 are `label_broad`).

## News times

Every time-dependent table exists for two cut times (`t_news_version`): `day` and `precise`. Cuts are **per market** (A25): a Gamma scheduled start (matches, earnings releases), a market deadline inside a coarse case date, or else the case time; the case-level `t_news_utc` (00:00 UTC of the earliest documented day) and `t_news_precise_utc` (a sourced minute- or hour-level time, A10, inside the coarse date, A18) are kept. 39 of 60 market-bearing cases have an exact time; the rest fall back to the day. A scheduled start is used only if it is before the market's close (A30). Since v1.5.0 a coarse case date never sets the day cut of a market with a sourced exact time: the day cut is the day of the precise cut (A61; it moved the 26 Gemini 3 markets from 2025-11-01 to 2025-11-18). Every pending exact time that sets a reliable cut was checked against the cited source and at least one independent source (A62, `logs/event_time_verification.csv`, read as search-result text); where the fact a market resolves on was reported earlier, the cut moved earlier (72 market rows), and `markets.t_news_precise_verified` and `t_news_verification_id` record the verdict. In v2.1.0 the day-fallback cases were re-sourced per market question group under the same two-source rule (A71, `build/v2_1/a_times/`), and every unreliable cut was re-audited (A72, `build/v2_1/b_cuts/`): a verified market-specific time has `t_news_market_method = verified_market_time`, and every cut still unreliable has one logged reason; changed cuts are in `build/v2_1/report/cut_changes_v21.csv`.

**`t_news_reliable` (A29, A29.1).** A market whose cut came from the deadline rule (a coarse case date and nothing better for that market) has no trustworthy cut: `t_news_reliable = false` (the deadline time is kept as `markets.t_news_deadline_rule_utc`). Sourced exact times and checked scheduled starts are reliable; markets that fall back to the case date keep `true` (their cut is the start of the documented period, earlier than the news). **Default analyses and every benchmark use `t_news_reliable = true` only.** This removes 316 of 1287 markets: whole cases `ballon-dor-2026`, `fed-chair-nomination-2026`, `inca-dior-director-2025`, `mstr-btc-sale`, `romania-2024`, `trump-pardon-cz-2025`, `tweet-count-self-2026-03`; part of `biden-pardons`, `ftx-sbf`. Of the documented wallets with a pre-news position it keeps 30 of 30 strict, 123 of 124 standard and 146 of 149 broad.

## Benchmarks (PROTOCOL A23, A26, A27, A29, A32-A35, A37, A51, A54-A57, A59, A63, A64; `benchmarks/`)

Leave-one-group-out over connected case groups (A37) with at least 3 `label_standard` wallets. Positives are alleged positions (A35): the target is `label_<set> & is_alleged_position`. Only `t_news_reliable = true` markets (A29) and directional pre-news positions in the economic view (A34). Precise news times; controls from seed 192 (A56); models train on `label_standard` (`label_broad` for its own column) and the `label_strict` column scores the same models on strict positives. A fold counts only if its test group holds at least 5 positives **and** at least 5 control rows (after the A44 dedup), both counted in the test cases that hold both classes (A64; before v1.5.0, A51 counted positives only); every cell is the range over evaluable folds, "(evaluable of all folds)", because no label set has 6 evaluable folds (A32). The A51 range is shown next to the A64 range; folds below either threshold are listed with their values in `baselines.json` (`below_threshold_folds_a64`). The T2 tasks use `prior_net_long_win_rate_excl_case` (A63: the prior win rate with every PMITC case market removed from the history; a feature may not use outcomes of labelled markets) instead of `prior_net_long_win_rate`. There is no time split for these tasks (A54).

**A63 missingness (read before using `prior_net_long_win_rate_excl_case`).** Of the 168 `label_standard` alleged precise episodes (T2s_vs_same rows, reliable cuts), **131 (78.0%) have `NULL` `prior_net_long_win_rate_excl_case`**: 38 had no prior net-long history at all, and 93 of the 130 with prior history lose all of it once PMITC case markets are excluded. Only 37 positives (22.0%) have a value, against 1,447 of 2,744 (52.7%) same-side control rows of the age-matched design (471 of 748, 63.0%, among the controls of these 168 positives). Cases whose positives are all `NULL`: `zachxbt-axiom-2026-02` 11/11, `nobel-peace-2025` 8/8. Per benchmark fold (A37 group; positives `NULL`/all; their same-side control rows `NULL`/all, before the A44 dedup): `bubblemaps-military-cluster` 102/135, 247/707; `zachxbt-axiom-2026-02` 11/11, 27/29; `nobel-peace-2025` 8/8, 0/0; `israel-rising-lion-2025-06` 5/6, 3/10; `maduro-2026-01` 4/5, 0/1; `biden-pardons` 1/2, 0/0; `cftc-foia-google-yis-other-traders-2026-07` 0/1, 0/1. The univariate AUC in `baselines.json` (`univariate_auc`, 0.8186 in T2s_vs_same) is computed on non-null rows only, i.e. on 37 positives; `logistic_regression` median-imputes the missing values and `gradient_boosting_tuned` routes them to a learned missing-value branch, so in both models a missing value is itself informative and its rate differs between classes. Treat this feature as mostly missing for positives.

**Two groups carry every headline result: `bubblemaps-military-cluster` and `zachxbt-axiom-2026-02` hold 146 of the 168 `label_standard` alleged positives (135 in `bubblemaps-military-cluster` alone: `bubblemaps-military-cluster`, `khamenei-removal-2026`, `us-iran-ceasefire-2026-03`, `us-iran-ceasefire-2026-04-07`, `us-iran-strike-2026-02-28`) and are the only evaluable `label_strict` folds, while the other A51-evaluable `label_standard` folds (`israel-rising-lion-2025-06` n+=6, `maduro-2026-01` n+=5) had 9 and 1 same-side controls respectively in T2s_vs_same and 7 and 1 in T2w_vs_same (A64 excludes folds with fewer than 5), so these numbers are not evidence of a general detector.**

**Headline tasks.** **T1s** ranks pre-news buyers within the size band of the market's positives (A27). **T2s_vs_same, T2w_vs_same, T2open_vs_same** (A55) compare alleged positions with *same-side* controls only (age-matched, win-rate-matched and open designs); other-side controls are excluded because their price separates them from alleged positions almost perfectly. The A57 columns repeat each `label_standard` cell without a shortcut feature, and with the old `prior_net_long_win_rate` in place of the A63 feature; `share_on_this_ladder_market` is not a model input of any task (it is 1 for every control by construction), and T1s uses neither feature.

| Task | Metric | Model | label_standard (A64) | label_standard (A51) | without prior_net_long_win_rate_excl_case (A57) | with old prior_net_long_win_rate (A63) | without share_on_this_ladder_market (A57) | without ladder_rank (A70 P3) | AP (prevalence), label_standard | label_strict (eval only) | label_broad |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T1s | AP | prevalence | 0.022-0.148 (5 of 5) | 0.022-0.148 (5 of 5) | = headline (not an input) | = headline (not an input) | = headline (not an input) | = headline (not an input) |  | 0.010-0.027 (2 of 5) | 0.022-0.148 (5 of 5) |
| T1s | AP | gate1_rule | 0.197-0.844 (5 of 5) | 0.197-0.844 (5 of 5) | = headline (not an input) | = headline (not an input) | = headline (not an input) | = headline (not an input) |  | 0.167-0.537 (2 of 5) | 0.197-0.844 (5 of 5) |
| T1s | AP | account_age_heuristic | 0.085-0.696 (5 of 5) | 0.085-0.696 (5 of 5) | = headline (not an input) | = headline (not an input) | = headline (not an input) | = headline (not an input) |  | 0.082-0.109 (2 of 5) | 0.085-0.696 (5 of 5) |
| T1s | AP | logistic_regression | 0.315-0.729 (5 of 5) | 0.315-0.729 (5 of 5) | = headline (not an input) | = headline (not an input) | = headline (not an input) | = headline (not an input) |  | 0.318-0.602 (2 of 5) | 0.308-0.729 (5 of 5) |
| T1s | AP | gradient_boosting_tuned | 0.165-0.846 (5 of 5) | 0.165-0.846 (5 of 5) | = headline (not an input) | = headline (not an input) | = headline (not an input) | = headline (not an input) |  | 0.175-0.408 (2 of 5) | 0.198-0.931 (5 of 5) |
| T2s_vs_same | AUC | prevalence | 0.500-0.500 (3 of 4) | 0.500-0.500 (4 of 4) | 0.500-0.500 (3 of 4) | 0.500-0.500 (3 of 4) | = headline (not an input) | 0.500-0.500 (3 of 4) | 0.354-0.500 (prev. 0.354-0.500) | 0.500-0.500 (2 of 3) | 0.500-0.500 (3 of 4) |
| T2s_vs_same | AUC | gate1_rule | 0.667-0.710 (3 of 4) | 0.667-1.000 (4 of 4) | 0.667-0.710 (3 of 4) | 0.667-0.710 (3 of 4) | = headline (not an input) | 0.667-0.710 (3 of 4) | 0.572-0.780 (prev. 0.354-0.500) | 0.721-0.727 (2 of 3) | 0.667-0.710 (3 of 4) |
| T2s_vs_same | AUC | account_age_heuristic | 0.579-0.676 (3 of 4) | 0.579-0.676 (4 of 4) | 0.579-0.676 (3 of 4) | 0.579-0.676 (3 of 4) | = headline (not an input) | 0.579-0.676 (3 of 4) | 0.466-0.550 (prev. 0.354-0.500) | 0.566-0.691 (2 of 3) | 0.579-0.676 (3 of 4) |
| T2s_vs_same | AUC | logistic_regression | 0.699-0.901 (3 of 4) | 0.699-1.000 (4 of 4) | 0.688-0.917 (3 of 4) | 0.704-0.967 (3 of 4) | = headline (not an input) | 0.784-0.917 (3 of 4) | 0.584-0.917 (prev. 0.354-0.500) | 0.662-0.919 (2 of 3) | 0.698-0.884 (3 of 4) |
| T2s_vs_same | AUC | gradient_boosting_tuned | 0.780-0.975 (3 of 4) | 0.780-1.000 (4 of 4) | 0.780-0.959 (3 of 4) | 0.780-0.930 (3 of 4) | = headline (not an input) | 0.780-0.971 (3 of 4) | 0.628-0.975 (prev. 0.354-0.500) | 0.768-0.980 (2 of 3) | 0.762-0.975 (3 of 4) |
| T2w_vs_same | AUC | prevalence | 0.500-0.500 (3 of 4) | 0.500-0.500 (4 of 4) | 0.500-0.500 (3 of 4) | 0.500-0.500 (3 of 4) | = headline (not an input) | 0.500-0.500 (3 of 4) | 0.462-0.524 (prev. 0.462-0.524) | 0.500-0.500 (2 of 3) | 0.500-0.500 (3 of 4) |
| T2w_vs_same | AUC | gate1_rule | 0.619-0.758 (3 of 4) | 0.619-1.000 (4 of 4) | 0.619-0.758 (3 of 4) | 0.619-0.758 (3 of 4) | = headline (not an input) | 0.619-0.758 (3 of 4) | 0.732-0.807 (prev. 0.462-0.524) | 0.756-0.762 (2 of 3) | 0.619-0.758 (3 of 4) |
| T2w_vs_same | AUC | account_age_heuristic | 0.455-0.642 (3 of 4) | 0.455-1.000 (4 of 4) | 0.455-0.642 (3 of 4) | 0.455-0.642 (3 of 4) | = headline (not an input) | 0.455-0.642 (3 of 4) | 0.502-0.648 (prev. 0.462-0.524) | 0.444-0.729 (2 of 3) | 0.455-0.642 (3 of 4) |
| T2w_vs_same | AUC | logistic_regression | 0.660-0.918 (3 of 4) | 0.660-1.000 (4 of 4) | 0.667-0.918 (3 of 4) | 0.727-0.918 (3 of 4) | = headline (not an input) | 0.722-0.918 (3 of 4) | 0.654-0.934 (prev. 0.462-0.524) | 0.622-0.922 (2 of 3) | 0.675-0.900 (3 of 4) |
| T2w_vs_same | AUC | gradient_boosting_tuned | 0.751-0.955 (3 of 4) | 0.751-1.000 (4 of 4) | 0.714-0.918 (3 of 4) | 0.667-0.909 (3 of 4) | = headline (not an input) | 0.714-0.936 (3 of 4) | 0.735-0.954 (prev. 0.462-0.524) | 0.688-0.944 (2 of 3) | 0.738-0.955 (3 of 4) |
| T2open_vs_same | AUC | prevalence | 0.500-0.500 (5 of 5) | 0.500-0.500 (5 of 5) | 0.500-0.500 (5 of 5) | 0.500-0.500 (5 of 5) | = headline (not an input) | 0.500-0.500 (5 of 5) | 0.188-0.333 (prev. 0.188-0.333) | 0.500-0.500 (2 of 3) | 0.500-0.500 (5 of 5) |
| T2open_vs_same | AUC | gate1_rule | 0.746-1.000 (5 of 5) | 0.746-1.000 (5 of 5) | 0.746-1.000 (5 of 5) | 0.746-1.000 (5 of 5) | = headline (not an input) | 0.746-1.000 (5 of 5) | 0.395-1.000 (prev. 0.188-0.333) | 0.738-0.859 (2 of 3) | 0.746-1.000 (5 of 5) |
| T2open_vs_same | AUC | account_age_heuristic | 0.704-1.000 (5 of 5) | 0.704-1.000 (5 of 5) | 0.704-1.000 (5 of 5) | 0.704-1.000 (5 of 5) | = headline (not an input) | 0.704-1.000 (5 of 5) | 0.289-1.000 (prev. 0.188-0.333) | 0.727-0.844 (2 of 3) | 0.704-1.000 (5 of 5) |
| T2open_vs_same | AUC | logistic_regression | 0.575-0.836 (5 of 5) | 0.575-0.836 (5 of 5) | 0.560-0.829 (5 of 5) | 0.569-0.940 (5 of 5) | = headline (not an input) | 0.597-0.836 (5 of 5) | 0.253-0.708 (prev. 0.188-0.333) | 0.620-0.893 (2 of 3) | 0.600-0.855 (5 of 5) |
| T2open_vs_same | AUC | gradient_boosting_tuned | 0.754-1.000 (5 of 5) | 0.754-1.000 (5 of 5) | 0.763-0.941 (5 of 5) | 0.768-1.000 (5 of 5) | = headline (not an input) | 0.754-0.978 (5 of 5) | 0.413-1.000 (prev. 0.188-0.333) | 0.771-0.896 (2 of 3) | 0.730-0.949 (5 of 5) |

n+ and n- per fold (alleged positives and control rows, or for T1s other candidates, in the fold's cases that hold both classes, which the case-weighted metric uses; A64 needs at least 5 of each):
- T1s, label_standard: `bubblemaps-military-cluster` n+=135, n-=13735; `israel-rising-lion-2025-06` n+=6, n-=165; `maduro-2026-01` n+=5, n-=193; `nobel-peace-2025` n+=8, n-=46; `zachxbt-axiom-2026-02` n+=11, n-=321 (5 A64-evaluable, 5 A51-evaluable)
- T1s, label_strict: `bubblemaps-military-cluster` n+=34, n-=5642; `israel-rising-lion-2025-06` n+=2, n-=93 (not evaluable); `maduro-2026-01` n+=1, n-=16 (not evaluable); `nobel-peace-2025` n+=1, n-=11 (not evaluable); `zachxbt-axiom-2026-02` n+=9, n-=321 (2 A64-evaluable, 2 A51-evaluable)
- T1s, label_broad: `bubblemaps-military-cluster` n+=135, n-=13735; `israel-rising-lion-2025-06` n+=6, n-=165; `maduro-2026-01` n+=5, n-=193; `nobel-peace-2025` n+=8, n-=46; `zachxbt-axiom-2026-02` n+=11, n-=321 (5 A64-evaluable, 5 A51-evaluable)
- T2s_vs_same, label_standard: `bubblemaps-military-cluster` n+=135, n-=198; `israel-rising-lion-2025-06` n+=6, n-=9; `maduro-2026-01` n+=5, n-=1 (A51 only); `zachxbt-axiom-2026-02` n+=11, n-=11 (3 A64-evaluable, 4 A51-evaluable)
- T2s_vs_same, label_strict: `bubblemaps-military-cluster` n+=34, n-=81; `israel-rising-lion-2025-06` n+=2, n-=3 (not evaluable); `zachxbt-axiom-2026-02` n+=9, n-=11 (2 A64-evaluable, 2 A51-evaluable)
- T2s_vs_same, label_broad: `bubblemaps-military-cluster` n+=135, n-=198; `israel-rising-lion-2025-06` n+=6, n-=9; `maduro-2026-01` n+=5, n-=1 (A51 only); `zachxbt-axiom-2026-02` n+=11, n-=11 (3 A64-evaluable, 4 A51-evaluable)
- T2w_vs_same, label_standard: `bubblemaps-military-cluster` n+=135, n-=112; `israel-rising-lion-2025-06` n+=6, n-=7; `maduro-2026-01` n+=5, n-=1 (A51 only); `zachxbt-axiom-2026-02` n+=11, n-=10 (3 A64-evaluable, 4 A51-evaluable)
- T2w_vs_same, label_strict: `bubblemaps-military-cluster` n+=34, n-=39; `israel-rising-lion-2025-06` n+=2, n-=2 (not evaluable); `zachxbt-axiom-2026-02` n+=9, n-=10 (2 A64-evaluable, 2 A51-evaluable)
- T2w_vs_same, label_broad: `bubblemaps-military-cluster` n+=135, n-=112; `israel-rising-lion-2025-06` n+=6, n-=7; `maduro-2026-01` n+=5, n-=1 (A51 only); `zachxbt-axiom-2026-02` n+=11, n-=10 (3 A64-evaluable, 4 A51-evaluable)
- T2open_vs_same, label_standard: `bubblemaps-military-cluster` n+=135, n-=475; `israel-rising-lion-2025-06` n+=6, n-=24; `maduro-2026-01` n+=5, n-=10; `nobel-peace-2025` n+=8, n-=17; `zachxbt-axiom-2026-02` n+=11, n-=35 (5 A64-evaluable, 5 A51-evaluable)
- T2open_vs_same, label_strict: `bubblemaps-military-cluster` n+=34, n-=190; `israel-rising-lion-2025-06` n+=2, n-=7 (not evaluable); `zachxbt-axiom-2026-02` n+=9, n-=30 (2 A64-evaluable, 2 A51-evaluable)
- T2open_vs_same, label_broad: `bubblemaps-military-cluster` n+=135, n-=475; `israel-rising-lion-2025-06` n+=6, n-=24; `maduro-2026-01` n+=5, n-=10; `nobel-peace-2025` n+=8, n-=17; `zachxbt-axiom-2026-02` n+=11, n-=35 (5 A64-evaluable, 5 A51-evaluable)

**Seed spread (A56; controls drawn with seeds 192-196; precise, `label_standard`).** Mean [min, max] over the seeds of the lower and upper ends of each cell's range:

| Task | Model | Range low end | Range high end | Seeds |
|---|---|---|---|---|
| T2s_vs_same | logistic_regression | 0.688 [0.681, 0.699] | 0.882 [0.874, 0.901] | 5 |
| T2s_vs_same | gate1_rule | 0.667 [0.667, 0.667] | 0.728 [0.710, 0.734] | 5 |
| T2s_vs_same | account_age_heuristic | 0.565 [0.559, 0.579] | 0.676 [0.676, 0.676] | 5 |
| T2w_vs_same | logistic_regression | 0.661 [0.660, 0.662] | 0.918 [0.918, 0.918] | 5 |
| T2w_vs_same | gate1_rule | 0.619 [0.619, 0.619] | 0.755 [0.753, 0.758] | 5 |
| T2w_vs_same | account_age_heuristic | 0.455 [0.455, 0.455] | 0.640 [0.639, 0.642] | 5 |
| T2open_vs_same | logistic_regression | 0.573 [0.572, 0.575] | 0.850 [0.836, 0.861] | 5 |
| T2open_vs_same | gate1_rule | 0.745 [0.742, 0.750] | 1.000 [1.000, 1.000] | 5 |
| T2open_vs_same | account_age_heuristic | 0.710 [0.701, 0.719] | 1.000 [1.000, 1.000] | 5 |
| T2s_same_side | logistic_regression | 0.804 [0.790, 0.828] | 0.932 [0.929, 0.938] | 5 |
| T2s_same_side | gate1_rule | 0.775 [0.775, 0.775] | 0.835 [0.828, 0.839] | 5 |
| T2s_same_side | account_age_heuristic | 0.596 [0.596, 0.596] | 0.636 [0.635, 0.637] | 5 |
| T2s | logistic_regression | 0.325 [0.312, 0.338] | 1.000 [1.000, 1.000] | 5 |
| T2s | gate1_rule | 0.781 [0.775, 0.782] | 0.994 [0.994, 0.994] | 5 |
| T2s | account_age_heuristic | 0.564 [0.562, 0.568] | 0.662 [0.662, 0.662] | 5 |

**Secondary tasks** (no gradient boosting): the A52 tasks (alleged episodes with a same-side control, compared with same-side and other-side controls), the A27/A33 tasks on all alleged episodes, T1 and T2.

| Task | Metric | Model | label_standard | label_strict | label_broad |
|---|---|---|---|---|---|
| T2s_same_side | AUC | gate1_rule | 0.775-0.828 (3 of 4) | 0.736-0.807 (2 of 3) | 0.775-0.828 (3 of 4) |
| T2s_same_side | AUC | account_age_heuristic | 0.596-0.636 (3 of 4) | 0.614-0.681 (2 of 3) | 0.596-0.636 (3 of 4) |
| T2s_same_side | AUC | logistic_regression | 0.828-0.933 (3 of 4) | 0.736-0.808 (2 of 3) | 0.828-0.954 (3 of 4) |
| T2w_same_side | AUC | gate1_rule | 0.839-0.859 (2 of 4) | 0.740-0.836 (2 of 3) | 0.839-0.859 (2 of 4) |
| T2w_same_side | AUC | account_age_heuristic | 0.518-0.695 (2 of 4) | 0.525-0.743 (2 of 3) | 0.518-0.695 (2 of 4) |
| T2w_same_side | AUC | logistic_regression | 0.804-0.861 (2 of 4) | 0.700-0.825 (2 of 3) | 0.792-0.880 (2 of 4) |
| T2open_same_side | AUC | gate1_rule | 0.759-0.963 (4 of 5) | 0.774-0.897 (2 of 3) | 0.759-0.963 (4 of 5) |
| T2open_same_side | AUC | account_age_heuristic | 0.761-0.978 (4 of 5) | 0.785-0.860 (2 of 3) | 0.761-0.978 (4 of 5) |
| T2open_same_side | AUC | logistic_regression | 0.549-0.847 (4 of 5) | 0.810-0.845 (2 of 3) | 0.636-0.853 (4 of 5) |
| T2s | AUC | gate1_rule | 0.775-0.994 (5 of 5) | 0.799-0.825 (2 of 5) | 0.775-0.994 (5 of 5) |
| T2s | AUC | account_age_heuristic | 0.568-0.662 (5 of 5) | 0.574-0.669 (2 of 5) | 0.568-0.662 (5 of 5) |
| T2s | AUC | logistic_regression | 0.312-1.000 (5 of 5) | 0.799-0.824 (2 of 5) | 0.312-1.000 (5 of 5) |
| T2w | AUC | gate1_rule | 0.798-1.000 (5 of 5) | 0.815-0.854 (2 of 5) | 0.798-1.000 (5 of 5) |
| T2w | AUC | account_age_heuristic | 0.467-0.700 (5 of 5) | 0.459-0.699 (2 of 5) | 0.467-0.700 (5 of 5) |
| T2w | AUC | logistic_regression | 0.317-1.000 (5 of 5) | 0.777-0.833 (2 of 5) | 0.317-1.000 (5 of 5) |
| T2open | AUC | gate1_rule | 0.780-0.972 (5 of 5) | 0.774-0.880 (2 of 5) | 0.780-0.972 (5 of 5) |
| T2open | AUC | account_age_heuristic | 0.755-0.979 (5 of 5) | 0.785-0.841 (2 of 5) | 0.755-0.979 (5 of 5) |
| T2open | AUC | logistic_regression | 0.602-0.963 (5 of 5) | 0.755-0.848 (2 of 5) | 0.685-0.967 (5 of 5) |
| T1 | AP | gate1_rule | 0.060-0.830 (5 of 5) | 0.060-0.532 (2 of 5) | 0.060-0.830 (5 of 5) |
| T1 | AP | account_age_heuristic | 0.002-0.058 (5 of 5) | 0.001-0.032 (2 of 5) | 0.002-0.058 (5 of 5) |
| T1 | AP | logistic_regression | 0.181-0.906 (5 of 5) | 0.187-0.679 (2 of 5) | 0.236-0.906 (5 of 5) |
| T2 | AUC | gate1_rule | 0.795-0.990 (5 of 5) | 0.783-0.911 (2 of 5) | 0.795-0.990 (5 of 5) |
| T2 | AUC | account_age_heuristic | 0.767-0.980 (5 of 5) | 0.802-0.862 (2 of 5) | 0.767-0.980 (5 of 5) |
| T2 | AUC | logistic_regression | 0.565-1.000 (5 of 5) | 0.766-0.872 (2 of 5) | 0.602-1.000 (5 of 5) |

**P2 (A70, secondary): headline tasks restricted to alleged episodes with at least one same-side control** (logistic regression, `label_standard`, A64 ranges):

| Task | Restricted (A64) | Headline (A64) | Alleged episodes kept |
|---|---|---|---|
| T2s_vs_same_restricted | 0.600-0.814 (3 of 4) | 0.699-0.901 (3 of 4) | 139 of 168 |
| T2w_vs_same_restricted | 0.717-0.756 (2 of 4) | 0.660-0.918 (3 of 4) | 131 of 168 |
| T2open_vs_same_restricted | 0.550-0.823 (4 of 5) | 0.575-0.836 (5 of 5) | 159 of 168 |

T3 market-type check (A70 P3): the same procedure separates twins from placebo markets with logistic regression up to 0.840 (case vs twin up to 0.987; case vs placebo 0.337-0.816 (6 of 7)); twin vs placebo stays more than 0.05 below case vs twin.

T3 (case vs twin markets) is reported only over all matched case markets (A59): 653 case markets vs 3114 twins, logistic regression 0.480-0.987 (5 of 7), time split 0.608. T3b is dropped. Full per-fold results, the leakage lists and known shortcuts are in `benchmarks/README.md` and `benchmarks/baselines.json`.

## Coverage

- Cases by grade: E1 13, E2 3, E3 10, E4 17, E5 61, E6 7. Investigation outcome: unresolved 78, sanctioned 13, under_investigation 10, cleared_analyst 4, charged 3, disputed 2, cleared_official 1.
- Claims: 280 (220 verified by reading the source page, 60 pending).
- Twin markets: 3,555 for 608 case markets (150 of 1287 case-market rows never traded, `markets.ever_traded`; A46: chosen from the full Polymarket-v1 catalog with the A38 question-type and subject rules; plus A53: 305 twins for 61 case markets after the tape end, categories from the Gamma tag map `data/gamma_tag_map.csv`, fills from the Data API; case-market rows without a twin, by reason: not_matched_none_available 281, not_matched_same_subject_case_A39 132, not_matched_zero_volume_or_dates 76, not_matched_zero_volume_snapshot_A58 65, not_matched_no_category 11; A58 checked the zero-volume rows against the dated snapshot; v2.0 (note to A66): twins for the new case markets were selected incrementally with every v1 twin kept, 9 v1 twins that are now case markets were removed, and 2 post-tape new case-market rows have no twin because the dated Gamma closed-events snapshot A53 needs was not available); placebo markets: 4,865.
- Claim timing (A42, A49): 10 claims were published before their alleged market resolved (`ex_ante`); the alleged side won in 8 of 10. Only 3 of them are dated a full day before the resolution (1 won); the others are dated on the resolution day (`claim_day_contains_resolution`). The March 31 ceasefire flag (CL0031) is the clearest ex-ante claim, and its market resolved No.
- Trades: Polymarket-v1 (Hugging Face, 746 M fills to 2026-04-28) and the Polymarket Data API v2 after that. Kalshi: public market-level trades only (`kalshi_market_minutes`), no accounts or trader identifiers (A68).

## Coverage (how much of the documented universe this is)

**Capture-recapture lower bound (Chapman).** Two independent searchers ran the same pre-registered query matrix (PROTOCOL_v2). Over the **new and v1-split positive actor-cases found in the matrix sweep**, searcher A found 20 and B found 16, 10 by both (26 distinct). Chapman's estimate is **N̂ = 31.45** (SE 3.84; 95% CI 27.57-44.92 log-transformed, 26.00-38.98 Wald), i.e. the sweep observed about 83% of the estimated population. Over all positive actor-cases of the sweep (existing v1 cases included): A 28, B 37, both 17, N̂ = 60.22 (52.74-79.54). **Read N̂ as a lower bound**: the searchers shared the query matrix, the official anchor documents (CFTC releases, the Kalshi notice bucket) and an open-source seed list, so their captures are positively dependent, which biases Chapman downward; it also counts only what is publicly documented. Numbers recomputed from `actor_cases` and equal to the frozen manifest.

**Outside-list check.** 60 items from 10 outside lists were looked up: 53 are in PMITC; the 7 that are not are out of scope or unreadable (reasons below).

| Outside list | Items | In PMITC | Not in PMITC (reason) |
|---|---|---|---|
| Inca_Digital_PDF | 11 | 11 | - |
| LawFirm_Reg_Roundups | 11 | 7 | SPORTS_BETTING 1; SNIPPET_ONLY 1; NOT_INSIDER_CONDUCT 1; AGGREGATE_ONLY 1 |
| GitHub_searadacunha | 10 | 9 | NOT_INSIDER_CONDUCT 1 |
| Kalshi_Regulatory_Notices | 10 | 10 | - |
| ForesightFlow_FFIC_v1 | 8 | 8 | - |
| GitHub_Vedant29 | 5 | 5 | - |
| Polysights | 2 | 1 | BLOCKED_CLIENT_SPA 1 |
| GitHub_ESCFent | 1 | 1 | - |
| GitHub_xpertknight | 1 | 1 | - |
| GitHub_prophetwatch | 1 | 0 | TOOL_NO_CASES 1 |


## Source concentration

Of the 56 positive cases with a v2 actor-case, the largest source family is **onchain_analyst** (20, 35.7%); then investigative_press 11 (19.6%), watchdog_ngo 10 (17.9%), exchange_disciplinary 8 (14.3%), regulator_prosecutor 7 (12.5%). The largest single primary source organisations are **Inca Digital** and **Kalshi Exchange** with 8 of 56 positive actor-cases (14.3%) each. No single organisation dominates, but each family brings its own selection rule (exchanges see their own KYC traders; on-chain analysts see fresh wallets with large longshot bets; watchdog screens see rule hits).

## Venues, venue tiers and the Kalshi scope

| Venue | Tier | Cases (with a v2 actor-case) | Positive |
|---|---|---|---|
| betfair | betting_exchange | 1 | 1 |
| kalshi | regulated_event_contract | 16 | 14 |
| polymarket | crypto_prediction_market | 53 | 39 |
| uk_bookmakers | betting_exchange | 2 | 2 |

Wallet-level tables (fills, positions, episodes, controls, labels on addresses) cover **Polymarket only**. Kalshi cases have no public trader identifiers: they appear in `cases`, `claims` and, at market level only, in `kalshi_markets` (42 markets in 12 cases) and `kalshi_market_minutes` (222,346 minute bars of public trades: counts, volume and Yes-price bars, no account field). These two tables are for market-level analysis and are excluded from every wallet-level task (A68). Betting-exchange and UK bookmaker cases appear in `cases` and `claims` only.

## Conduct type versus charge basis

`cases.conduct_type` is the v2 merge's classification of the alleged conduct (R1-R5: insider MNPI or outcome control are positive; manipulation without MNPI, wash or self trading, oracle disputes and unclear cases are not). `cases.charge_basis` is the regulator's, court's or exchange's own legal label, quoted where available. They are kept apart on purpose: an exchange can fine a trader under a rule named for manipulation for trading on a race they control, and a press "insider" story can carry no charge at all. Use `conduct_type` (and `is_positive`) for labels; use `charge_basis` only to describe the enforcement record.

| conduct_type | Cases | Positive | With a charge_basis |
|---|---|---|---|
| insider_mnpi | 47 | 47 | 10 |
| manipulation | 1 | 0 | 0 |
| oracle_resolution | 1 | 0 | 0 |
| outcome_control | 8 | 8 | 8 |
| public_data_leak | 1 | 0 | 0 |
| resolution_tampering | 4 | 1 | 2 |
| unclear | 6 | 0 | 0 |
| wash_or_self_trading | 4 | 0 | 1 |

## Limitations

- Labels are allegations by sources; grades say how strong the source is, not whether trading was informed.
- Selection bias (PROTOCOL 8): what was noticed and published. Ordinary-looking informed trading is missing.
- Few, clustered positives; results on 1-6 test cases are noisy. Report per case and case-weighted.
- Cluster members (`label_standard`) are linked by money flows, not flagged one by one.
- The money graph is not built (no archive Polygon RPC); funding features are empty.
- 60 claims are pending (pages blocked or unread); the blind second-extractor check (A4) is pending.
- Rule outputs (coordinated-buyer rule, Gate 1, ACDC, Inca) are screens with known false-positive rates, not labels.
- In the strict Maduro fold (one positive), results rest on a single wallet; under A51 that fold is not evaluable (its value is still listed in `baselines.json`).
- Under A51 (v1.4.0) a fold counted with at least 5 positives whatever its number of controls; in T2s_vs_same and T2w_vs_same the `maduro-2026-01` fold(s) hold only 1 same-side control(s). A64 (v1.5.0) drops folds with fewer than 5 controls from the ranges; their values are still listed (`below_threshold_folds_a64`).
- Positions are economic and net of full sets (A34-A34.2): a SELL of a token the wallet did not hold is read as a BUY of the other token, and a held Yes + No pair counts as no direction. The raw fills are unchanged and the raw view stays comparable (`raw_view_prenews_buy`, `econ_inferred_buy_usdc_pre`). Merges cannot be inferred from fills, so some full sets come from buys of both tokens. In this view 124 of 125 `label_standard` wallets have a directional pre-news position in their case. The share of directional pre-news positions that exist only in the economic view is 35% in case markets, 39% in twins and 51% in placebos (precise cut; the same for non-market-makers): the re-reading is market mechanics, not a case-market signal.
- `is_market_maker` is a reporting flag with a simple rule (both tokens traded in most active minutes); it also flags some large one-way buyers (see the run-11 report).

## Human verification (pending; placeholders)

| Check | Items | Status | Extraction error rate | Wilson 95% CI |
|---|---|---|---|---|
| Blind second extraction, v1.5 kit (`dataset/release_prep/blind_check_v15/form.csv`, 54 items; `logs/blind_check_sample.csv` 57) | 54 | pending (human reader) | _to be filled_ | _to be filled_ |
| Blind second extraction, v2.0 kit (`dataset/v2/merged/blind_check_v2/`, Cohen's kappa + Wilson CI script) | 40 | pending (human reader) | _to be filled_ | _to be filled_ |
| `dataset/tools/moneygraph/moneygraph.py` funding-link verification | - | not run (needs Etherscan V2 key or Polygon archive RPC) | verified links: _to be filled_ | - |

Until these are filled, the extraction error rate of the claims is unknown.

## Explicit limits (read before using the labels)

- **Labels are selected allegations.** A row is a positive because a named source alleged it and the case passed the protocol, not because informed trading was proven; only E1 is adjudicated, and most E1 cases are Kalshi KYC traders without public wallets.
- **Almost every alleged bet won.** 317 of 331 alleged episodes (standard design, both news-time versions) won, 14 lost; sources notice winners. Outcome-based features therefore cannot be validated as detectors here, and controls are matched to remove the outcome.
- **No trader identifiers on Kalshi.** Kalshi cases support market-level analysis only.
- **Unpublished enforcement is invisible.** Platforms and regulators handle cases they never publish (see `aggregate_disclosures`: e.g. hundreds of investigations announced without case detail); PMITC holds only what was made public, so prevalence cannot be estimated from it.
- **Coverage is a lower bound** (Chapman above), concentrated in a few source families and in viral, fresh-wallet, longshot patterns.

## Ethics, data protection and removal

No personal names; no identity work; market titles naming listed people are withheld. Pseudonymous addresses can be personal data: see `docs/DATA_PROTECTION.md` (lawful basis, minimisation, retention, rights). To submit a case, correct a row or request removal, see `CONTRIBUTING.md`. A subject's reply is recorded in `claims.right_of_reply`. How claims were extracted (an AI model under a written protocol) and the blind-check status: `docs/EXTRACTION.md`.

## Licence

CC-BY-4.0 for PMITC tables and docs; MIT for code. Polymarket-v1 (TimeSeventeen, CC-BY-4.0) for `source = hf_polymarket_v1` fills. Upstream licences: `docs/LICENSES_UPSTREAM.md`.

## How to cite

> Yildiz, I. (2026). *Prediction-Market Informed-Trading Casebook (PMITC)*, version 2.1.0 [dataset]. Protocol v1.0 with amendments A1 to A79. https://github.com/ibrhmyi/insider

See `docs/CITATION.cff`. Please also cite Polymarket-v1 for the fills.

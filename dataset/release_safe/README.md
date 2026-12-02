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
---

# PMITC v2.0.0: Prediction-Market Informed-Trading Casebook

PMITC is a source-traced register of **publicly documented, suspected** informed trading on prediction markets (Polymarket and Kalshi): 111 cases and 280 claims from courts, regulators, platforms, researchers, journalists and on-chain analysts, each graded E1 (adjudicated) to E6 (rule-based screen), joined to the trades. For every case market it ships every fill, every buyer before the news, matched controls, hard negatives, same-category "twin" markets and placebo markets where nobody can know the outcome early, so that detection methods can be trained and tested honestly. **Every label is an allegation by a named source ("flagged by <source>"), not a finding.** No table contains a personal name.

![Cases on a timeline by evidence grade](docs/cases_timeline.png)

> **Read first.** (1) Labels are allegations; only E1 is adjudicated, and E1 is mostly Kalshi discipline without public wallets. (2) Positives are few and clustered: 30 wallets in `label_strict`, 153 in `label_broad`, and two cases hold 74 of the 153 broad positives. (3) The collection over-represents fresh wallets making large, cheap, well-timed bets on viral markets; do not estimate prevalence from it.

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
| `cases` | 111 | One row per case (underlying event). Derived from claims (build/build_cases.py) plus market and wallet counts. |
| `claims` | 280 | One row per claim: one statement by one source at one time (PROTOCOL 2, 6). Claims are never edited; contradictions go to contradictions. |
| `wallets` | 308 | One row per (wallet, case) label. Labels are allegations by the named source, not findings. |
| `markets` | 1,287 | One row per (case, market). Ladders are full Gamma events (A6.5). Titles withheld where they name the alleged trader (A12.6). |
| `placebo_markets` | 5,174 | One row per placebo market (A14) with its matched case market; case-market rows that could not be matched appear with NULL placebo fields. |
| `fills` | 72,728,608 | Every leg of every fill in case and placebo markets, plus every leg of labelled wallets elsewhere. Parquet only (split into parts). |
| `positions` | 16,994,666 | All-buyer positions before the cut (C2): the full population a detector must search, case and placebo markets. |
| `episodes` | 64,963 | Per (wallet, market, token) episode of documented wallets and their matched controls; pre-news features, then _post outcomes. |
| `controls` | 60,847 | Matched controls (A6.10, seed 192) with relaxation flags, per t_news version. |
| `weak_labels` | 2,651,672 | Per wallet in Polymarket-v1: ACDC reconstruction and Inca rule (A6.9, E6), and Gate 1/2 counts (A16). Rule outputs, never merged with claims. |
| `market_minutes` | 2,210,333 | One row per market, version and UTC minute with fills, cut - 48 h to + 24 h (A9.3, A10.2, A14). Prices (vwap, last_price) are of the Yes token, or of the first listed outcome where there is no Yes (A44); volumes cover both tokens; raw fills. |
| `contradictions` | 40 | Places where the trades disagree with a claim (the claim is never edited), incl. the run-7 amount checks (gap > 10%). |
| `edges` | 416 | Money links between addresses from the seed sources (funding, Relay handoff, Safe owner, cash-out). Not expanded (A12.2). |
| `twin_markets` | 4,120 | One row per twin market (A22, A38): a resolved market of the same category and question type, volume decile, duration band and year as a case market, never a placebo category or the same subject, in no claim; unmatched case-market rows have NULL twin fields. |
| `hard_negatives` | 12,668 | One row per hard negative (A21): a position or wallet that matches the suspect profile but is a negative. |
| `claim_positions` | 292 | A35: one row per (claim, market, side) a claim describes, mapped by hand from claim text and market questions without looking at outcomes. |
| `claim_wallet_links` | 144 | One row per (claim, wallet, link type): how a claim names a wallet (A20). Used for wallet_grade and label_strict. |
| `aggregate_disclosures` | 37 | A66: one row per aggregate statement (counts of investigations, referrals, screens, advisories); never a case and never a label. |
| `kalshi_markets` | 42 | A68: one row per (case, Kalshi market) with public market metadata (no authentication, no trader identifiers); market-level tasks only, never wallet-level. |
| `kalshi_market_minutes` | 48,677 | A68: one row per (case, Kalshi market, UTC minute) with at least one public trade: counts, volume and Yes-price bars. No trader identifiers exist in the source. |

Every column has a type, unit, allowed values, source and leakage note in `docs/CODEBOOK.md`. Parquet for all tables; CSV for tables under 50 MB. Keys: every table has a declared primary key; ids are stable (`case_id`, `claim_id`, `condition_id`, `asset_id`, `wallet`, `episode_id`). Timestamps are UTC; amounts carry units in their names (`_usdc`, `_shares`, `_price_usdc`, `_unix`, `_days`, `_hours`).

## Label sets (PROTOCOL A20)

| Set | Definition | Wallets | Cases |
|---|---|---|---|
| `label_standard` (main training label) | trade-confirmed, informed trading, case grade E1-E4 (includes cluster members linked by money flows) | 125 | 12 |
| `label_strict` (evaluation only) | label_standard, linked to an E1-E3 claim or named by address or resolved handle in an E4 claim, with a buy before the precise news time | 30 | 9 |
| `label_broad` | trade-confirmed, informed trading, case grade E1-E5 (= `is_documented`) | 153 | 31 |

**`label_standard` is the main training label; `label_strict` is evaluation-only** (models are trained on `label_standard` and scored on strict positives, A26). `label_strict` also needs a buy before the market's precise news time; 0 wallet(s) meet the rest of the rule without one (`strict_no_prenews`). Other label columns are kept separate and never merged: `hard_negative` (A21: 12,668 rows; look-alike losers, look-alike winners in placebo markets, cleared cases), `coordinated_rule_fired` (rule output; about 1/3 expected by chance; may include copy-traders; not an allegation), `gate1`/`gate2a`/`gate2b` (frozen screens), `acdc_class` (reconstruction, not a label), `inca_flag` (published rule only; broader than Inca's list), `is_control`, `is_placebo_market`, `is_twin_market`.

**Positives are alleged positions (A35).** A wallet's alleged positions are the (market, side) pairs its own claims, or its cluster's claims, describe (`claim_positions`, mapped from claim text and market questions only; A35.1, A48). Of 577 pre-news positions of labelled wallets in their own cases (precise cut), 193 are alleged; the other 384 are `role = labelled_other_position` in `episodes` and are not positives. Of the 43 losing suspected-side positions, 36 are labelled-other positions and **7 are alleged positions** (v2.0: alleged positions can lose; in v1.5.1 none did). On alleged positions: `label_strict` 57 positions from 24 wallets in 8 cases, `label_standard` 175 from 90 wallets in 9 cases, `label_broad` 193 from 107 wallets in 21 cases. 41 labelled wallets drop out (32 because no claim names a market or side, e.g. all of `kpmg-earnings-2025-26` and `world-cup-2026-06`; 9 because they held no alleged market and side before the cut; `logs/a35_dropouts.csv`). The wallet-level version (any position of a labelled wallet) is reported as secondary (`baselines.json`, `wallet_level`). **The benchmark target is `label_<set> & is_alleged_position`, not `label_<set>` alone:** the `label_*` columns are also true on `role = labelled_other_position` rows (2,600 rows for `label_standard` in `episodes` over both news-time versions and the four control designs; 359 in the precise, standard-design rows, including 32 of the 36 losing positions; all 36 are `label_broad`).

## News times

Every time-dependent table exists for two cut times (`t_news_version`): `day` and `precise`. Cuts are **per market** (A25): a Gamma scheduled start (matches, earnings releases), a market deadline inside a coarse case date, or else the case time; the case-level `t_news_utc` (00:00 UTC of the earliest documented day) and `t_news_precise_utc` (a sourced minute- or hour-level time, A10, inside the coarse date, A18) are kept. 33 of 60 market-bearing cases have an exact time; the rest fall back to the day. A scheduled start is used only if it is before the market's close (A30). Since v1.5.0 a coarse case date never sets the day cut of a market with a sourced exact time: the day cut is the day of the precise cut (A61; it moved the 26 Gemini 3 markets from 2025-11-01 to 2025-11-18). Every pending exact time that sets a reliable cut was checked against the cited source and at least one independent source (A62, `logs/event_time_verification.csv`, read as search-result text); where the fact a market resolves on was reported earlier, the cut moved earlier (72 market rows), and `markets.t_news_precise_verified` and `t_news_verification_id` record the verdict.

**`t_news_reliable` (A29, A29.1).** A market whose cut came from the deadline rule (a coarse case date and nothing better for that market) has no trustworthy cut: `t_news_reliable = false` (the deadline time is kept as `markets.t_news_deadline_rule_utc`). Sourced exact times and checked scheduled starts are reliable; markets that fall back to the case date keep `true` (their cut is the start of the documented period, earlier than the news). **Default analyses and every benchmark use `t_news_reliable = true` only.** This removes 355 of 1107 markets: whole cases `ballon-dor-2026`, `biden-pardons`, `draftkings-pm-launch`, `fed-chair-nomination-2026`, `ftx-sbf`, `mstr-btc-sale`, `openai-browser-2025-10`, `romania-2024`, `spotify-wrapped-2025`, `trump-pardon-cz-2025`, `tweet-count-self-2026-03`; no case is removed only in part. Of the documented wallets with a pre-news position it keeps 19 of 19 strict, 109 of 111 standard and 112 of 117 broad.

## Benchmarks (PROTOCOL A23, A26, A27, A29, A32-A35, A37, A51, A54-A57, A59, A63, A64; `benchmarks/`)

Leave-one-group-out over connected case groups (A37) with at least 3 `label_standard` wallets. Positives are alleged positions (A35): the target is `label_<set> & is_alleged_position`. Only `t_news_reliable = true` markets (A29) and directional pre-news positions in the economic view (A34). Precise news times; controls from seed 192 (A56); models train on `label_standard` (`label_broad` for its own column) and the `label_strict` column scores the same models on strict positives. A fold counts only if its test group holds at least 5 positives **and** at least 5 control rows (after the A44 dedup), both counted in the test cases that hold both classes (A64; before v1.5.0, A51 counted positives only); every cell is the range over evaluable folds, "(evaluable of all folds)", because no label set has 6 evaluable folds (A32). The A51 range is shown next to the A64 range; folds below either threshold are listed with their values in `baselines.json` (`below_threshold_folds_a64`). The T2 tasks use `prior_net_long_win_rate_excl_case` (A63: the prior win rate with every PMITC case market removed from the history; a feature may not use outcomes of labelled markets) instead of `prior_net_long_win_rate`. There is no time split for these tasks (A54).

**A63 missingness (read before using `prior_net_long_win_rate_excl_case`).** Of the 166 `label_standard` alleged precise episodes (T2s_vs_same rows, reliable cuts), **130 (78.3%) have `NULL` `prior_net_long_win_rate_excl_case`**: 38 had no prior net-long history at all, and 92 of the 128 with prior history lose all of it once PMITC case markets are excluded. Only 36 positives (21.7%) have a value, against 1,446 of 2,743 (52.7%) same-side control rows of the age-matched design (471 of 748, 63.0%, among the controls of these 166 positives). Cases whose positives are all `NULL`: `zachxbt-axiom-2026-02` 11/11, `nobel-peace-2025` 8/8. Per benchmark fold (A37 group; positives `NULL`/all; their same-side control rows `NULL`/all, before the A44 dedup): `bubblemaps-military-cluster` 102/135, 247/707; `zachxbt-axiom-2026-02` 11/11, 27/29; `nobel-peace-2025` 8/8, 0/0; `israel-rising-lion-2025-06` 5/6, 3/10; `maduro-2026-01` 4/5, 0/1; `cftc-foia-google-yis-other-traders-2026-07` 0/1, 0/1. The univariate AUC in `baselines.json` (`univariate_auc`, 0.7304 in T2s_vs_same) is computed on non-null rows only, i.e. on 36 positives; `logistic_regression` median-imputes the missing values and `gradient_boosting_tuned` routes them to a learned missing-value branch, so in both models a missing value is itself informative and its rate differs between classes. Treat this feature as mostly missing for positives.

**Two groups carry every headline result: `bubblemaps-military-cluster` and `zachxbt-axiom-2026-02` hold 124 of the 140 `label_standard` alleged positives (114 in `bubblemaps-military-cluster` alone: `bubblemaps-military-cluster`, `khamenei-removal-2026`, `us-iran-ceasefire-2026-03`, `us-iran-ceasefire-2026-04-07`, `us-iran-strike-2026-02-28`) and are the only evaluable `label_strict` folds, while the other A51-evaluable `label_standard` folds (`maduro-2026-01` n+=5, `nobel-peace-2025` n+=8) had 1 and 0 same-side controls respectively in T2s_vs_same and 1 and 0 in T2w_vs_same (A64 excludes folds with fewer than 5), so these numbers are not evidence of a general detector.**

**Headline tasks.** **T1s** ranks pre-news buyers within the size band of the market's positives (A27). **T2s_vs_same, T2w_vs_same, T2open_vs_same** (A55) compare alleged positions with *same-side* controls only (age-matched, win-rate-matched and open designs); other-side controls are excluded because their price separates them from alleged positions almost perfectly. The A57 columns repeat each `label_standard` cell without a shortcut feature, and with the old `prior_net_long_win_rate` in place of the A63 feature; `share_on_this_ladder_market` is not a model input of any task (it is 1 for every control by construction), and T1s uses neither feature.

| Task | Metric | Model | label_standard (A64) | label_standard (A51) | without prior_net_long_win_rate_excl_case (A57) | with old prior_net_long_win_rate (A63) | without share_on_this_ladder_market (A57) | without ladder_rank (A70 P3) | AP (prevalence), label_standard | label_strict (eval only) | label_broad |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T1s | AP | prevalence | 0.020-0.148 (4 of 4) | 0.020-0.148 (4 of 4) | = headline (not an input) | = headline (not an input) | = headline (not an input) | n/a |  | 0.004-0.027 (2 of 3) | 0.020-0.148 (4 of 4) |
| T1s | AP | gate1_rule | 0.216-0.844 (4 of 4) | 0.216-0.844 (4 of 4) | = headline (not an input) | = headline (not an input) | = headline (not an input) | n/a |  | 0.090-0.523 (2 of 3) | 0.216-0.844 (4 of 4) |
| T1s | AP | account_age_heuristic | 0.088-0.696 (4 of 4) | 0.088-0.696 (4 of 4) | = headline (not an input) | = headline (not an input) | = headline (not an input) | n/a |  | 0.043-0.108 (2 of 3) | 0.088-0.696 (4 of 4) |
| T1s | AP | logistic_regression | 0.313-0.729 (4 of 4) | 0.313-0.729 (4 of 4) | = headline (not an input) | = headline (not an input) | = headline (not an input) | n/a |  | 0.140-0.644 (2 of 3) | 0.320-0.725 (4 of 4) |
| T1s | AP | gradient_boosting_tuned | 0.166-0.938 (4 of 4) | 0.166-0.938 (4 of 4) | = headline (not an input) | = headline (not an input) | = headline (not an input) | n/a |  | 0.191-0.488 (2 of 3) | 0.178-0.885 (4 of 4) |
| T2s_vs_same | AUC | prevalence | 0.500-0.500 (2 of 4) | 0.500-0.500 (4 of 4) | 0.500-0.500 (2 of 4) | 0.500-0.500 (2 of 4) | = headline (not an input) | n/a | 0.468-0.476 (prev. 0.468-0.476) | 0.500-0.500 (2 of 2) | 0.500-0.500 (2 of 4) |
| T2s_vs_same | AUC | gate1_rule | 0.666-0.673 (2 of 4) | 0.250-1.000 (4 of 4) | 0.666-0.673 (2 of 4) | 0.666-0.673 (2 of 4) | = headline (not an input) | n/a | 0.640-0.740 (prev. 0.468-0.476) | 0.727-0.864 (2 of 2) | 0.666-0.673 (2 of 4) |
| T2s_vs_same | AUC | account_age_heuristic | 0.532-0.565 (2 of 4) | 0.438-0.600 (4 of 4) | 0.532-0.565 (2 of 4) | 0.532-0.565 (2 of 4) | = headline (not an input) | n/a | 0.498-0.563 (prev. 0.468-0.476) | 0.401-0.525 (2 of 2) | 0.532-0.565 (2 of 4) |
| T2s_vs_same | AUC | logistic_regression | 0.644-0.891 (2 of 4) | 0.312-1.000 (4 of 4) | 0.526-0.900 (2 of 4) | 0.811-0.955 (2 of 4) | = headline (not an input) | n/a | 0.561-0.916 (prev. 0.468-0.476) | 0.756-0.879 (2 of 2) | 0.597-0.900 (2 of 4) |
| T2s_vs_same | AUC | gradient_boosting_tuned | 0.647-0.873 (2 of 4) | 0.000-1.000 (4 of 4) | 0.647-0.918 (2 of 4) | 0.647-0.955 (2 of 4) | = headline (not an input) | n/a | 0.620-0.774 (prev. 0.468-0.476) | 0.310-0.869 (2 of 2) | 0.655-0.864 (2 of 4) |
| T2w_vs_same | AUC | prevalence | 0.500-0.500 (2 of 4) | 0.500-0.500 (4 of 4) | 0.500-0.500 (2 of 4) | 0.500-0.500 (2 of 4) | = headline (not an input) | n/a | 0.500-0.572 (prev. 0.500-0.572) | 0.500-0.500 (2 of 2) | 0.500-0.500 (2 of 4) |
| T2w_vs_same | AUC | gate1_rule | 0.664-0.700 (2 of 4) | 0.250-1.000 (4 of 4) | 0.664-0.700 (2 of 4) | 0.664-0.700 (2 of 4) | = headline (not an input) | n/a | 0.747-0.770 (prev. 0.500-0.572) | 0.756-0.762 (2 of 2) | 0.664-0.700 (2 of 4) |
| T2w_vs_same | AUC | account_age_heuristic | 0.426-0.450 (2 of 4) | 0.426-1.000 (4 of 4) | 0.426-0.450 (2 of 4) | 0.426-0.450 (2 of 4) | = headline (not an input) | n/a | 0.476-0.650 (prev. 0.500-0.572) | 0.444-0.827 (2 of 2) | 0.426-0.450 (2 of 4) |
| T2w_vs_same | AUC | logistic_regression | 0.636-0.920 (2 of 4) | 0.312-0.920 (4 of 4) | 0.636-0.920 (2 of 4) | 0.741-0.920 (2 of 4) | = headline (not an input) | n/a | 0.655-0.937 (prev. 0.500-0.572) | 0.482-0.911 (2 of 2) | 0.651-0.920 (2 of 4) |
| T2w_vs_same | AUC | gradient_boosting_tuned | 0.811-0.950 (2 of 4) | 0.000-0.950 (4 of 4) | 0.811-0.920 (2 of 4) | 0.811-0.950 (2 of 4) | = headline (not an input) | n/a | 0.737-0.956 (prev. 0.500-0.572) | 0.580-0.944 (2 of 2) | 0.790-0.900 (2 of 4) |
| T2open_vs_same | AUC | prevalence | 0.500-0.500 (4 of 4) | 0.500-0.500 (4 of 4) | 0.500-0.500 (4 of 4) | 0.500-0.500 (4 of 4) | = headline (not an input) | n/a | 0.176-0.333 (prev. 0.176-0.333) | 0.500-0.500 (2 of 2) | 0.500-0.500 (4 of 4) |
| T2open_vs_same | AUC | gate1_rule | 0.788-0.938 (4 of 4) | 0.788-0.938 (4 of 4) | 0.788-0.938 (4 of 4) | 0.788-0.938 (4 of 4) | = headline (not an input) | n/a | 0.482-0.810 (prev. 0.176-0.333) | 0.844-0.868 (2 of 2) | 0.788-0.938 (4 of 4) |
| T2open_vs_same | AUC | account_age_heuristic | 0.742-0.953 (4 of 4) | 0.742-0.953 (4 of 4) | 0.742-0.953 (4 of 4) | 0.742-0.953 (4 of 4) | = headline (not an input) | n/a | 0.363-0.903 (prev. 0.176-0.333) | 0.714-0.872 (2 of 2) | 0.742-0.953 (4 of 4) |
| T2open_vs_same | AUC | logistic_regression | 0.548-0.900 (4 of 4) | 0.548-0.900 (4 of 4) | 0.520-0.885 (4 of 4) | 0.630-0.940 (4 of 4) | = headline (not an input) | n/a | 0.332-0.754 (prev. 0.176-0.333) | 0.784-0.910 (2 of 2) | 0.559-0.900 (4 of 4) |
| T2open_vs_same | AUC | gradient_boosting_tuned | 0.733-0.900 (4 of 4) | 0.733-0.900 (4 of 4) | 0.733-0.882 (4 of 4) | 0.761-1.000 (4 of 4) | = headline (not an input) | n/a | 0.358-0.843 (prev. 0.176-0.333) | 0.763-0.917 (2 of 2) | 0.753-0.879 (4 of 4) |

n+ and n- per fold (alleged positives and control rows, or for T1s other candidates, in the fold's cases that hold both classes, which the case-weighted metric uses; A64 needs at least 5 of each):
- T1s, label_standard: `bubblemaps-military-cluster` n+=114, n-=11579; `maduro-2026-01` n+=5, n-=193; `nobel-peace-2025` n+=8, n-=46; `zachxbt-axiom-2026-02` n+=10, n-=322 (4 A64-evaluable, 4 A51-evaluable)
- T1s, label_strict: `bubblemaps-military-cluster` n+=8, n-=2988; `maduro-2026-01` n+=1, n-=16 (not evaluable); `zachxbt-axiom-2026-02` n+=9, n-=322 (2 A64-evaluable, 2 A51-evaluable)
- T1s, label_broad: `bubblemaps-military-cluster` n+=114, n-=11579; `maduro-2026-01` n+=5, n-=193; `nobel-peace-2025` n+=8, n-=46; `zachxbt-axiom-2026-02` n+=10, n-=322 (4 A64-evaluable, 4 A51-evaluable)
- T2s_vs_same, label_standard: `bubblemaps-military-cluster` n+=114, n-=162; `maduro-2026-01` n+=5, n-=1 (A51 only); `nobel-peace-2025` n+=8, n-=2 (A51 only); `zachxbt-axiom-2026-02` n+=10, n-=11 (2 A64-evaluable, 4 A51-evaluable)
- T2s_vs_same, label_strict: `bubblemaps-military-cluster` n+=8, n-=42; `zachxbt-axiom-2026-02` n+=9, n-=11 (2 A64-evaluable, 2 A51-evaluable)
- T2s_vs_same, label_broad: `bubblemaps-military-cluster` n+=114, n-=162; `maduro-2026-01` n+=5, n-=1 (A51 only); `nobel-peace-2025` n+=8, n-=2 (A51 only); `zachxbt-axiom-2026-02` n+=10, n-=11 (2 A64-evaluable, 4 A51-evaluable)
- T2w_vs_same, label_standard: `bubblemaps-military-cluster` n+=114, n-=100; `maduro-2026-01` n+=5, n-=1 (A51 only); `nobel-peace-2025` n+=8, n-=2 (A51 only); `zachxbt-axiom-2026-02` n+=10, n-=10 (2 A64-evaluable, 4 A51-evaluable)
- T2w_vs_same, label_strict: `bubblemaps-military-cluster` n+=7, n-=24; `zachxbt-axiom-2026-02` n+=9, n-=10 (2 A64-evaluable, 2 A51-evaluable)
- T2w_vs_same, label_broad: `bubblemaps-military-cluster` n+=114, n-=100; `maduro-2026-01` n+=5, n-=1 (A51 only); `nobel-peace-2025` n+=8, n-=2 (A51 only); `zachxbt-axiom-2026-02` n+=10, n-=10 (2 A64-evaluable, 4 A51-evaluable)
- T2open_vs_same, label_standard: `bubblemaps-military-cluster` n+=114, n-=383; `maduro-2026-01` n+=5, n-=10; `nobel-peace-2025` n+=8, n-=24; `zachxbt-axiom-2026-02` n+=10, n-=34 (4 A64-evaluable, 4 A51-evaluable)
- T2open_vs_same, label_strict: `bubblemaps-military-cluster` n+=8, n-=73; `zachxbt-axiom-2026-02` n+=9, n-=32 (2 A64-evaluable, 2 A51-evaluable)
- T2open_vs_same, label_broad: `bubblemaps-military-cluster` n+=114, n-=383; `maduro-2026-01` n+=5, n-=10; `nobel-peace-2025` n+=8, n-=24; `zachxbt-axiom-2026-02` n+=10, n-=34 (4 A64-evaluable, 4 A51-evaluable)

**Seed spread (A56; controls drawn with seeds 192-196; precise, `label_standard`).** Mean [min, max] over the seeds of the lower and upper ends of each cell's range:

| Task | Model | Range low end | Range high end | Seeds |
|---|---|---|---|---|
| T2s_vs_same | logistic_regression | 0.651 [0.644, 0.659] | 0.898 [0.883, 0.917] | 5 |
| T2s_vs_same | gate1_rule | 0.668 [0.664, 0.673] | 0.696 [0.673, 0.708] | 5 |
| T2s_vs_same | account_age_heuristic | 0.554 [0.532, 0.562] | 0.564 [0.562, 0.565] | 5 |
| T2w_vs_same | logistic_regression | 0.637 [0.631, 0.642] | 0.920 [0.920, 0.920] | 5 |
| T2w_vs_same | gate1_rule | 0.664 [0.664, 0.666] | 0.700 [0.700, 0.700] | 5 |
| T2w_vs_same | account_age_heuristic | 0.427 [0.426, 0.429] | 0.450 [0.450, 0.450] | 5 |
| T2open_vs_same | logistic_regression | 0.545 [0.533, 0.555] | 0.893 [0.877, 0.903] | 5 |
| T2open_vs_same | gate1_rule | 0.782 [0.776, 0.788] | 0.940 [0.938, 0.942] | 5 |
| T2open_vs_same | account_age_heuristic | 0.750 [0.742, 0.755] | 0.955 [0.953, 0.957] | 5 |
| T2s_same_side | logistic_regression | 0.725 [0.713, 0.736] | 0.778 [0.777, 0.780] | 5 |
| T2s_same_side | gate1_rule | 0.748 [0.736, 0.758] | 0.818 [0.817, 0.819] | 5 |
| T2s_same_side | account_age_heuristic | 0.589 [0.588, 0.590] | 0.604 [0.591, 0.609] | 5 |
| T2s | logistic_regression | 0.371 [0.365, 0.385] | 1.000 [1.000, 1.000] | 5 |
| T2s | gate1_rule | 0.755 [0.749, 0.757] | 0.994 [0.994, 0.994] | 5 |
| T2s | account_age_heuristic | 0.566 [0.559, 0.569] | 0.644 [0.643, 0.644] | 5 |

**Secondary tasks** (no gradient boosting): the A52 tasks (alleged episodes with a same-side control, compared with same-side and other-side controls), the A27/A33 tasks on all alleged episodes, T1 and T2.

| Task | Metric | Model | label_standard | label_strict | label_broad |
|---|---|---|---|---|---|
| T2s_same_side | AUC | gate1_rule | 0.736-0.818 (2 of 4) | 0.736-0.868 (2 of 2) | 0.736-0.818 (2 of 4) |
| T2s_same_side | AUC | account_age_heuristic | 0.589-0.591 (2 of 4) | 0.471-0.591 (2 of 2) | 0.589-0.591 (2 of 4) |
| T2s_same_side | AUC | logistic_regression | 0.736-0.777 (2 of 4) | 0.728-0.736 (2 of 2) | 0.736-0.809 (2 of 4) |
| T2w_same_side | AUC | gate1_rule | 0.740-0.862 (2 of 4) | 0.740-0.778 (2 of 2) | 0.740-0.862 (2 of 4) |
| T2w_same_side | AUC | account_age_heuristic | 0.525-0.725 (2 of 4) | 0.525-0.764 (2 of 2) | 0.525-0.725 (2 of 4) |
| T2w_same_side | AUC | logistic_regression | 0.710-0.803 (2 of 4) | 0.556-0.710 (2 of 2) | 0.710-0.843 (2 of 4) |
| T2open_same_side | AUC | gate1_rule | 0.827-0.926 (3 of 4) | 0.854-0.901 (2 of 2) | 0.827-0.926 (3 of 4) |
| T2open_same_side | AUC | account_age_heuristic | 0.784-0.950 (3 of 4) | 0.760-0.875 (2 of 2) | 0.784-0.950 (3 of 4) |
| T2open_same_side | AUC | logistic_regression | 0.596-0.851 (3 of 4) | 0.822-0.839 (2 of 2) | 0.588-0.849 (3 of 4) |
| T2s | AUC | gate1_rule | 0.749-0.994 (4 of 4) | 0.799-0.868 (2 of 3) | 0.749-0.994 (4 of 4) |
| T2s | AUC | account_age_heuristic | 0.559-0.644 (4 of 4) | 0.471-0.559 (2 of 3) | 0.559-0.644 (4 of 4) |
| T2s | AUC | logistic_regression | 0.375-1.000 (4 of 4) | 0.754-0.850 (2 of 3) | 0.365-1.000 (4 of 4) |
| T2w | AUC | gate1_rule | 0.769-1.000 (4 of 4) | 0.815-0.889 (2 of 3) | 0.769-1.000 (4 of 4) |
| T2w | AUC | account_age_heuristic | 0.464-0.700 (4 of 4) | 0.432-0.459 (2 of 3) | 0.464-0.700 (4 of 4) |
| T2w | AUC | logistic_regression | 0.358-1.000 (4 of 4) | 0.812-0.856 (2 of 3) | 0.358-0.990 (4 of 4) |
| T2open | AUC | gate1_rule | 0.820-0.972 (4 of 4) | 0.854-0.885 (2 of 3) | 0.820-0.972 (4 of 4) |
| T2open | AUC | account_age_heuristic | 0.777-0.977 (4 of 4) | 0.760-0.857 (2 of 3) | 0.777-0.977 (4 of 4) |
| T2open | AUC | logistic_regression | 0.599-0.907 (4 of 4) | 0.829-0.834 (2 of 3) | 0.588-0.902 (4 of 4) |
| T1 | AP | gate1_rule | 0.052-0.830 (4 of 4) | 0.005-0.518 (2 of 3) | 0.052-0.830 (4 of 4) |
| T1 | AP | account_age_heuristic | 0.002-0.058 (4 of 4) | 0.000-0.032 (2 of 3) | 0.002-0.058 (4 of 4) |
| T1 | AP | logistic_regression | 0.174-0.875 (4 of 4) | 0.095-0.682 (2 of 3) | 0.181-0.877 (4 of 4) |
| T2 | AUC | gate1_rule | 0.836-0.990 (4 of 4) | 0.859-0.911 (2 of 3) | 0.836-0.990 (4 of 4) |
| T2 | AUC | account_age_heuristic | 0.789-0.980 (4 of 4) | 0.789-0.862 (2 of 3) | 0.789-0.980 (4 of 4) |
| T2 | AUC | logistic_regression | 0.588-0.954 (4 of 4) | 0.815-0.858 (2 of 3) | 0.592-0.954 (4 of 4) |

**P2 (A70, secondary): headline tasks restricted to alleged episodes with at least one same-side control** (logistic regression, `label_standard`, A64 ranges):

| Task | Restricted (A64) | Headline (A64) | Alleged episodes kept |
|---|---|---|---|




T3 (case vs twin markets) is reported only over all matched case markets (A59): 484 case markets vs 2292 twins, logistic regression 0.500-0.980 (5 of 6), time split 0.825. T3b is dropped. Full per-fold results, the leakage lists and known shortcuts are in `benchmarks/README.md` and `benchmarks/baselines.json`.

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

Wallet-level tables (fills, positions, episodes, controls, labels on addresses) cover **Polymarket only**. Kalshi cases have no public trader identifiers: they appear in `cases`, `claims` and, at market level only, in `kalshi_markets` (42 markets in 12 cases) and `kalshi_market_minutes` (48,677 minute bars of public trades: counts, volume and Yes-price bars, no account field). These two tables are for market-level analysis and are excluded from every wallet-level task (A68). Betting-exchange and UK bookmaker cases appear in `cases` and `claims` only.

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
- Under A51 (v1.4.0) a fold counted with at least 5 positives whatever its number of controls; in T2s_vs_same and T2w_vs_same the `maduro-2026-01` and `nobel-peace-2025` folds hold only 1, 0 same-side controls. A64 (v1.5.0) drops such folds from the ranges; their values are still listed (`below_threshold_folds_a64`).
- Positions are economic and net of full sets (A34-A34.2): a SELL of a token the wallet did not hold is read as a BUY of the other token, and a held Yes + No pair counts as no direction. The raw fills are unchanged and the raw view stays comparable (`raw_view_prenews_buy`, `econ_inferred_buy_usdc_pre`). Merges cannot be inferred from fills, so some full sets come from buys of both tokens. In this view 124 of 125 `label_standard` wallets have a directional pre-news position in their case. The share of directional pre-news positions that exist only in the economic view is 35% in case markets, 39% in twins and 51% in placebos (precise cut; the same for non-market-makers): the re-reading is market mechanics, not a case-market signal.
- `is_market_maker` is a reporting flag with a simple rule (both tokens traded in most active minutes); it also flags some large one-way buyers (see the run-11 report).

## Human verification (pending; placeholders)

| Check | Items | Status | Extraction error rate | Wilson 95% CI |
|---|---|---|---|---|
| Blind second extraction, v1.5 sample (`logs/blind_check_sample.csv`) | 57 | pending (human reader) | _to be filled_ | _to be filled_ |
| Blind second extraction, v2.0 kit (`blind_check_v2/`, Cohen's kappa + Wilson CI script) | 40 | pending (human reader) | _to be filled_ | _to be filled_ |
| `money_graph.py` funding-link verification | - | not run (needs an archive Polygon RPC) | verified links: _to be filled_ | - |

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

> Yildiz, I. (2026). *Prediction-Market Informed-Trading Casebook (PMITC)*, version 2.0.0 [dataset]. Protocol v1.0 with amendments A1 to A70. https://github.com/ibrhmyi/insider

See `docs/CITATION.cff`. Please also cite Polymarket-v1 for the fills.

# PMITC v1.0 codebook

Generated from `build/v1/schema.py`. Every released column is listed with its type, unit, allowed values, source and a
leakage note. Missing values are NULL (never empty strings). Timestamps are UTC (`timestamp[s, tz=UTC]` in parquet, ISO-8601 `...Z` in CSV).
Addresses are lower-case `0x` + 40 hex. `PK` marks primary-key columns.

Leakage notes: `pre` = computed only from data before the row's cut time; `post` = outcome column; `label` = label or target; `static` = known at creation; `meta` = id/provenance.

## cases

One row per case (underlying event). Derived from claims (build/build_cases.py) plus market and wallet counts.

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `case_id` | string (PK) |  |  | claims | meta | case key |
| `title` | string |  |  | hand-written | meta | short title; no names of alleged traders |
| `category` | string |  |  | hand-written | meta | topic category |
| `platform` | string |  | polymarket, kalshi, multi, betfair, betfair_exchange, uk_bookmakers, uk_bookmakers_and_exchanges |  | meta | platforms in the case's claims, ';'-joined (one separator since v1.5.0; v2 venue tokens, A66) |
| `family` | string |  | informed_trading, public_data_leak, manipulation, negative_control, oracle_manipulation, pre_taped_leak, resolution_event, contested, wash_or_self_trading, outcome_control, reference_data_tampering, oracle_resolution, resolution_pressure, resolution_tampering |  | meta | families in the case's claims, ';'-joined (PROTOCOL 2; v2 families, A66) |
| `case_grade` | string |  | E1, E2, E3, E4, E5, E6 |  | label | strongest evidence grade among the case's claims |
| `grades_present` | string |  |  |  | meta | all grades present, ';'-joined |
| `investigation_outcome` | string |  | sanctioned, charged, cleared_official, cleared_analyst, disputed, under_investigation, unresolved |  | label | PROTOCOL A9.2 |
| `event_occurred_utc` | timestamp |  |  |  | label | A44: earliest documented occurrence of the event (= the case-level t_news_utc) |
| `market_deadline_utc` | timestamp |  |  |  | meta | A44: deadline of the case's alleged market (claim_positions), the earliest if several; NULL without a mapped market |
| `event_date_earliest` | date |  |  |  | meta | earliest possible day of the event date as written |
| `event_date_precision` | string |  | day, month, quarter, year, range |  | meta | precision of the event date as written |
| `first_claim_date` | string |  |  |  | meta | earliest claim_date as written |
| `first_claim_date_earliest` | date |  |  |  | meta | earliest possible day of the first claim (used for the A15 time split) |
| `first_claim_date_precision` | string |  | day, month, quarter, year, range |  | meta | precision of first_claim_date |
| `n_claims` | int64 |  |  |  | meta | number of claims |
| `n_sources` | int64 |  |  |  | meta | distinct source URLs |
| `n_markets` | int64 |  |  |  | meta | case markets in markets |
| `n_wallets_suspected` | int64 |  |  |  | meta | suspected wallets (any trade confirmation) |
| `n_documented_by_case` | int64 |  |  |  | label | documented wallets in this case (is_documented: suspected, trade_confirmed, informed_trading). Two cases hold 74 of 119 (A19) |
| `n_wallets_coordinated_rule` | int64 |  |  |  | label | distinct wallets for which the A13 rule fired in this case (rule output, not an allegation; A17) |
| `max_amount_claimed_usd` | float64 | USD |  |  | meta | largest amount any claim states |
| `amounts_disagree` | bool |  |  |  | meta | claims state different amounts |
| `benchmark_split` | string |  | train, test |  | meta | PROTOCOL A15/A37 split (by connected group) |
| `benchmark_group_id` | string |  |  |  | meta | A37: connected group of cases sharing a market or Gamma event (splits and folds assign whole groups) |
| `n_claims_ex_ante` | int64 |  |  |  | label | A42: claims made before their alleged market resolved |
| `ex_ante_win_rate` | float64 |  |  |  | post | A42: share of ex-ante claims whose alleged side won (NULL without ex-ante claims) |
| `status_note` | string |  |  |  | meta | free note |
| `actor_case_id` | string |  |  |  | meta | A66: v2 actor_case (one alleged actor x information event x venue) this row is or enriches; NULL for v1 cases with no v2 actor_case |
| `venue` | string |  | polymarket, kalshi, betfair, uk_bookmakers |  | meta | A66: venue of the actor_case (v1 cases without one: their single platform) |
| `venue_tier` | string |  | crypto_prediction_market, regulated_event_contract, betting_exchange |  | meta | A66: venue tier |
| `event_type` | string |  | award_leak, corporate_disclosure, crypto_project, entertainment, military_geopolitics, other, political_decision, political_election, sports_adjacent, weather_science |  | meta | A66: information-event type |
| `conduct_type` | string |  | insider_mnpi, manipulation, oracle_resolution, outcome_control, public_data_leak, resolution_tampering, unclear, wash_or_self_trading |  | label | A66: conduct as classified by the v2 merge (R1-R5), separate from charge_basis |
| `charge_basis` | string |  |  |  | label | A66: the regulator's, court's or exchange's own legal label, quoted where available (not a conduct finding) |
| `source_family` | string |  | exchange_disciplinary, investigative_press, onchain_analyst, regulator_prosecutor, watchdog_ngo |  | meta | A66: family of the case's primary source |
| `is_positive` | bool |  |  |  | label | A66: only true cases can carry positive labels; false = non-positive register (cleared, wash/self trading, manipulation without MNPI or outcome control, undecided) |
| `split_from_case_id` | string |  |  |  | meta | A66: for a v1_split_actor_case, the v1 case it was split from (the v1 row is kept) |
| `v2_dedupe` | string |  | existing_v1_actor_case, new_actor_case, v1_split_actor_case |  | meta | A66: existing_v1_actor_case, new_actor_case or v1_split_actor_case; NULL for v1 cases without a v2 actor_case |

## claims

One row per claim: one statement by one source at one time (PROTOCOL 2, 6). Claims are never edited; contradictions go to contradictions.

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `claim_id` | string (PK) |  |  |  | meta | CLnnnn, stable |
| `case_id` | string |  |  |  | meta | case (FK cases) |
| `platform` | string |  | polymarket, kalshi, multi, betfair, betfair_exchange, uk_bookmakers, uk_bookmakers_and_exchanges |  | meta | platforms named by the claim, ';'-joined (one separator since v1.5.1, A65; v2 venue tokens, A66) |
| `family` | string |  |  |  | meta | family (PROTOCOL 2) |
| `subject_type` | string |  | address, handle, account, cluster, market, aggregate, notice |  | meta | what the claim points at |
| `subject` | string |  |  |  | meta | subject as the source gives it (prefixes kept as prefixes); notice or release ID for official notices; never a personal name |
| `claim_text` | string |  |  |  | meta | our paraphrase, under 30 words |
| `evidence_grade` | string |  | E1, E2, E3, E4, E5, E6 |  | label | PROTOCOL 5 (A12.1 for employer findings) |
| `stance` | string |  | alleges, confirms, disputes, clears, context, neutral |  | meta | PROTOCOL A9.1 (v2 adds confirms and neutral) |
| `verified` | string |  | true, pending, false |  | meta | A6.1: true = page text read and supports the claim |
| `run_number` | int64 |  |  |  | meta | collection run that added the row (A6.2) |
| `amount_claimed_usd` | float64 | USD |  |  | meta | amount the source states |
| `n_accounts_claimed` | int64 |  |  |  | meta | accounts the source names |
| `event_date` | string |  |  |  | meta | event date as written (A6.3) |
| `claim_date` | string |  |  |  | meta | claim date as written (A6.3) |
| `source_class` | string |  | S1, S2, S3, S4, S5 |  | meta | PROTOCOL 3 |
| `source_name` | string |  |  |  | meta | outlet or author ('X via Y') |
| `url` | string |  |  |  | meta | source URL; may contain names chosen by the source (official file names, article slugs) |
| `post_url` | string |  |  |  | meta | X post URL recovered from the page (from notes) |
| `accessed_date` | date |  |  |  | meta | date accessed |
| `extractor` | string |  |  |  | meta | who extracted the row |
| `notes` | string |  |  |  | meta | free notes |
| `right_of_reply` | string |  |  |  | meta | reply received from the subject, verbatim summary and date (A24); NULL if none. not_built: no reply recorded yet (A43) |
| `claim_timing` | string |  | ex_ante, ex_post |  | label | A42: ex_ante if claim_date is before the earliest resolution of the claim's alleged markets (claim_positions), else ex_post; NULL without a mapped market |
| `claim_day_contains_resolution` | bool |  |  |  | label | A49: the first resolution of the claim's alleged markets falls inside the claim's UTC day (a same-day 'ex_ante' claim may describe the event after the fact); NULL where claim_timing is NULL |
| `alleged_side_won` | bool |  |  |  | post | A42: the alleged side won in every mapped market (NULL without a mapped market or if one is unresolved) |
| `duplicate_of` | string |  |  |  | meta | A44: claim this one repeats (same source and wallets); NULL otherwise |
| `origin` | string |  |  |  | meta | A66: v1 or v2_merge_<commit> (the frozen v2 metadata the row came from) |
| `read_level` | string |  | page, page_v1, snippet |  | meta | A66: v2 claims: page, page_v1 or snippet (snippet = screening only, graded no higher than E6); NULL for v1 claims |

## wallets

One row per (wallet, case) label. Labels are allegations by the named source, not findings.

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `wallet` | string (PK) |  |  |  | meta | Polymarket proxy (or owner key) address, lower-case 0x + 40 hex |
| `case_id` | string (PK) |  |  |  | meta | case (FK cases) |
| `handle` | string |  |  |  | meta | public username or label as the source gives it |
| `role` | string |  |  |  | meta | trader, owner_key, ... |
| `label_tier` | string |  |  |  | meta | L2 official-case wallet, L3 analyst full address / resolved handle, L4 cluster member, L4_coordinated (A13 rule), A ambiguous, NC negative control, M manipulation |
| `polarity` | string |  | suspected, ambiguous, negative_control, manipulation, context, candidate, non_positive_case |  | label | label polarity (A66: non_positive_case = wallet of an is_positive = false case; never a positive, never a control) |
| `trade_confirmed` | bool |  |  |  | label | A12.5: >= 1 fill in a market of its case (from fills) |
| `label_family` | string |  | informed_trading, public_data_leak, manipulation, negative_control, oracle_manipulation, pre_taped_leak, resolution_event, contested, wash_or_self_trading, outcome_control, reference_data_tampering, oracle_resolution, resolution_pressure, resolution_tampering, multi_account |  | label | A19: manipulation for manipulation rows, else the family of the case's claims |
| `is_documented` | bool |  |  |  | label | polarity = suspected and trade_confirmed and label_family = informed_trading (default positive label, A19) |
| `doc_grade` | string |  | E1, E2, E3, E4, E5, E6 |  | label | strongest grade among the case's claims about accounts, addresses, handles or clusters (not aggregates or markets) |
| `wallet_grade` | string |  | E1, E2, E3, E4, E5, E6 |  | label | A20: strongest grade among the claims that name this wallet (data/claim_wallet_links.csv); NULL = link_only |
| `label_broad` | bool |  |  |  | label | A20: trade_confirmed, informed_trading, doc_grade E1-E5 (= is_documented) |
| `label_standard` | bool |  |  |  | label | A20: label_broad and doc_grade E1-E4 (includes cluster members) |
| `label_strict` | bool |  |  |  | label | A20: label_standard and (wallet_grade E1-E3, or named by address or resolved handle in an E4 claim) |
| `strict_no_prenews` | bool |  |  |  | label | A26: meets the rest of the strict rule but has no BUY before its case markets' precise cuts (so not strict) |
| `strict_basis` | string |  | wallet_grade_E1, wallet_grade_E2, wallet_grade_E3, named_in_E4_claim |  | label | why label_strict holds |
| `hard_negative` | bool |  |  |  | label | A21 cleared_case_wallet: a wallet in a case cleared by an official, platform or analyst |
| `hard_negative_rule` | string |  | cleared_case_wallet |  | label | A21 rule |
| `source` | string |  |  |  | meta | file or method the row came from |
| `source_url` | string |  |  |  | meta | source URL |
| `verification` | string |  |  |  | meta | how the address was obtained |
| `first_case_fill_utc` | timestamp |  |  | fills | post | first fill in a case market |
| `case_buy_usdc` | float64 | USD |  |  | post | BUY USDC in case markets, all time |
| `case_redeem_usdc` | float64 | USD |  |  | post | redemptions in case markets (Data API) |
| `notes` | string |  |  |  | meta | free notes |

## markets

One row per (case, market). Ladders are full Gamma events (A6.5). Titles withheld where they name the alleged trader (A12.6).

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `case_id` | string (PK) |  |  |  | meta | case (FK cases) |
| `condition_id` | string (PK) |  |  |  | meta | market condition id, lower-case hex |
| `question` | string |  |  |  | static | market question; NULL when title_withheld |
| `slug` | string |  |  |  | meta | market slug; NULL when title_withheld |
| `event_id` | string |  |  |  | meta | Gamma event id (or withheld-week-<date>) |
| `event_slug` | string |  |  |  | meta | Gamma event slug; NULL when title_withheld |
| `selected_as` | string |  |  |  | meta | how the market was selected |
| `found_via` | string |  |  |  | meta | A6.5 method |
| `reason` | string |  |  |  | meta | why the market belongs to the case |
| `selection_level` | string |  | event, market, ladder |  | meta | event, market or ladder |
| `created_utc` | timestamp |  |  |  | static | market creation |
| `deadline_utc` | timestamp |  |  |  | static | market end date |
| `resolved_utc` | timestamp |  |  |  | post | resolution / close time |
| `outcome` | string |  |  |  | post | winning outcome label |
| `outcomes` | string |  |  |  | meta | outcome labels, ';'-joined |
| `token_ids` | string |  |  |  | meta | outcome token ids, ';'-joined |
| `neg_risk` | bool |  |  |  | meta | Gamma negRisk |
| `volume_gamma_usdc` | float64 | USD |  |  | post | Gamma volume |
| `volume_hf_usdc` | float64 | USD |  |  | post | Polymarket-v1 USDC volume |
| `in_hf` | bool |  |  |  | meta | market has fills in Polymarket-v1 |
| `ladder_rank` | int64 |  |  |  | static | deadline rank within the event (1 = earliest) |
| `t_news_utc` | timestamp |  |  |  | label | day-level news time (A6.6, A7) |
| `t_news_method` | string |  |  |  | meta | claim_min, ff_tier1, ff_tier3 |
| `t_news_precision` | string |  | day, month, quarter, year, range, timestamp |  | meta | precision of t_news_utc |
| `t_news_precise_utc` | timestamp |  |  |  | label | exact news time (A10); equals t_news_utc where no exact time is sourced; A71 (v2.1.0): set per market question group, so it can differ between markets of one case |
| `t_news_precise_precision` | string |  | minute, quarter_hour, hour, window, day_fallback |  | meta | A10.1 |
| `t_news_precise_source` | string |  |  |  | meta | URL of the event_times row; day_fallback; or rejected_outside_coarse_date (A18) |
| `t_news_precise_verified` | string |  | true, pending, superseded_A62, later_A62 |  | meta | verified flag of the event_times row; A62 (v1.5.0) per market: true (confirmed), superseded_A62 (an earlier verified time is the cut), later_A62 (verified time later; cut kept), pending |
| `t_news_verification_id` | string |  |  |  | meta | A62: row of logs/event_time_verification.csv (V ids) covering this market's cut; A71 (v2.1.0): W ids, build/v2_1/a_times/event_time_verification_v21.csv; A72: U ids, build/v2_1/b_cuts/cut_verification_v21.csv; NULL if not covered |
| `ever_traded` | bool |  |  |  | meta | v1.5.0: the market has at least one fill in the Polymarket-v1 tape or the Data API v2 rows of the release |
| `title_withheld` | bool |  |  |  | meta | A12.6 |
| `t_news_market_utc` | timestamp |  |  |  | label | A25: per-market exact cut (precise version): Gamma scheduled start, market deadline inside a coarse case date, or the case time |
| `t_news_market_day_utc` | timestamp |  |  |  | label | A25: per-market day-level cut (day version) |
| `t_news_market_method` | string |  | scheduled_start, market_deadline, case_time, verified_market_time |  | meta | A25 method (A30: a scheduled start is used only if before the market's close); A72 (v2.1.0): verified_market_time, a market-specific time verified against two sources |
| `is_placebo_market` | bool |  |  |  | meta | always false here |
| `t_news_reliable` | bool |  |  |  | label | A29.1/A29.2: false for deadline-rule cuts and for case-date fallbacks of month/quarter/year/range-dated cases; excluded from default analyses and benchmarks; A71/A72 (v2.1.0): true where a verified time replaced such a cut |
| `t_news_market_source_case` | string |  |  |  | label | A36.1: the case whose per-market time this market takes (its own case unless the market is shared) |
| `question_type` | string |  | weather, crypto_price, sports, legal_action, appointment, election, award, military_action, corporate_release, crypto_project, other |  | meta | A38 keyword type of the question |
| `t_news_deadline_rule_utc` | timestamp |  |  |  | label | A29: the A25 rule-2 deadline time where it set the cut; NULL otherwise |
| `ff_tier` | string |  |  |  | meta | ForesightFlow tier if listed |
| `ff_tier2_tnews` | timestamp |  |  |  | meta | ForesightFlow tier-2 proxy (stored, not used) |

## placebo_markets

One row per placebo market (A14) with its matched case market; case-market rows that could not be matched appear with NULL placebo fields.

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `placebo_row_id` | string (PK) |  |  |  | meta | row key: PRnnnnn (every row, matched or not) |
| `placebo_id` | string |  |  |  | meta | PLnnnnn; NULL for unmatched case-market rows |
| `case_id` | string |  |  |  | meta | matched case (FK cases) |
| `case_condition_id` | string |  |  |  | meta | matched case market (FK markets) |
| `placebo_condition_id` | string |  |  |  | meta | placebo market condition id (unique) |
| `placebo_category` | string |  | crypto_price, weather_reading |  | meta | A14 category |
| `placebo_slug` | string |  |  |  | meta | placebo market slug |
| `placebo_token_ids` | string |  |  |  | meta | outcome token ids |
| `placebo_outcomes` | string |  |  |  | meta | outcome labels |
| `placebo_outcome` | string |  |  |  | post | winning outcome |
| `placebo_opens_utc` | timestamp |  |  |  | meta | opens_at |
| `placebo_close_utc` | timestamp |  |  |  | meta | close_at |
| `placebo_resolved_utc` | timestamp |  |  |  | post | resolved_at (often NULL for weather) |
| `placebo_end_utc` | timestamp |  |  |  | meta | resolved_at else close_at (A14.1) |
| `placebo_volume_usdc` | float64 | USD |  |  | post | Polymarket-v1 USDC volume |
| `case_volume_usdc` | float64 | USD |  |  | post | case-market volume used for matching |
| `case_volume_basis` | string |  | hf, gamma |  | meta | hf or gamma |
| `volume_decile` | int64 |  |  |  | post | case market's volume decile (1-10) |
| `duration_band` | string |  |  |  | meta | case market's duration band |
| `resolution_month` | string |  |  |  | meta | case market's end month YYYY-MM |
| `placebo_duration_band` | string |  |  |  | meta | placebo duration band |
| `placebo_resolution_month` | string |  |  |  | meta | placebo end month |
| `relaxation` | string |  |  |  | meta | A14 relaxation step or reason unmatched |
| `n_eligible` | int64 |  |  |  | meta | placebos eligible at that step |
| `case_tnews_position_day_ratio` | float64 |  |  |  | meta | position of t_news in the case market's life (0-1) |
| `case_tnews_position_precise_ratio` | float64 |  |  |  | meta | same for t_news_precise |
| `t_ref_day_utc` | timestamp |  |  |  | label | placebo cut time, day version (A14) |
| `t_ref_precise_utc` | timestamp |  |  |  | label | placebo cut time, precise version |
| `benchmark_split` | string |  | train, test |  | meta | split of the matched case (A15) |

## fills

Every leg of every fill in case and placebo markets, plus every leg of labelled wallets elsewhere. Parquet only (split into parts).

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `market_set` | string |  | case, placebo, twin, label_other |  | meta | which part of the fills table |
| `leg_id` | string (PK) |  |  |  | meta | unique leg id: <fill_id>:t/m (HF) or the API row id |
| `source` | string |  | hf_polymarket_v1, data_api_v2 |  | meta | A6.4 |
| `fill_id` | string |  |  |  | meta | HF <day file>:<row>; API <tx hash>:<row index> |
| `tx_hash` | string |  |  |  | meta | transaction hash (Data API rows only) |
| `ts_unix` | int64 | Unix seconds UTC |  |  | meta | block time |
| `ts_utc` | timestamp |  |  |  | meta | block time |
| `condition_id` | string |  |  |  | meta | market |
| `asset_id` | string |  |  |  | meta | outcome token id |
| `outcome_label` | string |  |  |  | meta | label of the traded token |
| `outcome_seq` | int64 |  |  |  | meta | outcome position (HF 1/2; API 0/1) |
| `price_usdc` | float64 | USDC |  |  | meta | price per share |
| `usdc` | float64 | USDC |  |  | meta | notional |
| `shares` | float64 | shares |  |  | meta | shares (HF: usdc / price) |
| `fee_usdc` | float64 | USDC |  |  | meta | fee (HF only) |
| `wallet` | string |  |  |  | meta | wallet this leg belongs to |
| `wallet_role` | string |  | maker, taker |  | meta | maker or taker (Polymarket-v1); NULL on Data API rows (A24) |
| `role_fields_available` | bool |  |  |  | meta | true for Polymarket-v1 rows; false for Data API rows, whose wallet_role, aggressor_side, maker, taker and fee are NULL (A24) |
| `wallet_side` | string |  | BUY, SELL |  | meta | BUY or SELL of this token by this wallet (A6.4) |
| `aggressor_side` | string |  | BUY, SELL |  | meta | taker_direction (HF only) |
| `maker` | string |  |  |  | meta | maker address (HF only) |
| `taker` | string |  |  |  | meta | taker address (HF only) |
| `market_slug` | string |  |  |  | meta | market slug; NULL for withheld markets |
| `econ_side` | string |  | BUY, SELL |  | meta | A34 economic side: BUY for an inferred leg (SELL of a token the wallet held none of = BUY of the complement), else wallet_side |
| `econ_asset_id` | string |  |  |  | meta | A34 economic token (the complement for an inferred leg) |
| `econ_outcome_label` | string |  |  |  | meta | A34 label of econ_asset_id |
| `econ_price_usdc` | float64 |  |  |  | meta | A34 economic price (1 - price_usdc for an inferred leg) |
| `econ_size_usdc` | float64 | USDC |  |  | meta | A34 economic size: shares x econ_price_usdc for an inferred leg, else usdc |
| `econ_inferred` | bool |  |  |  | meta | A34: leg re-read as an economic BUY of the complement (split or mint inferred); raw columns unchanged |
| `econ_partial` | bool |  |  |  | meta | A34.1: SELL larger than the econ holding; the econ_* columns give the held SELL part, econ_excess_* the inferred BUY |
| `econ_excess_shares` | float64 | shares |  |  | meta | A34.1: shares beyond the holding, re-read as an economic BUY of the complement |
| `econ_excess_asset_id` | string |  |  |  | meta | A34.1: the complement token |
| `econ_excess_outcome_label` | string |  |  |  | meta | A34.1: its label |
| `econ_excess_price_usdc` | float64 |  |  |  | meta | A34.1: 1 - price_usdc |
| `econ_excess_size_usdc` | float64 | USDC |  |  | meta | A34.1: econ_excess_shares x econ_excess_price_usdc |

## positions

All-buyer positions before the cut (C2): the full population a detector must search, case and placebo markets.

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `market_set` | string (PK) |  | case, placebo, twin |  | meta | case, placebo (A14) or twin (A22) market |
| `case_id` | string (PK) |  |  |  | meta | case (placebo: matched case) |
| `condition_id` | string (PK) |  |  |  | meta | market |
| `asset_id` | string (PK) |  |  |  | meta | outcome token |
| `wallet` | string (PK) |  |  |  | meta | buyer |
| `t_news_version` | string (PK) |  | day, precise |  | meta | A10.2 |
| `outcome_label` | string |  |  |  | meta | token label |
| `t_cut_unix` | int64 | Unix s |  |  | label | cut time: the per-market cut (A25; case) or t_ref (placebo, twin) |
| `is_shortest_sufficient` | bool |  |  |  | post | this market is its event's shortest deadline that resolved Yes |
| `n_buy_fills_pre` | int64 |  |  |  | pre | BUY legs before the cut |
| `buy_usdc_pre` | float64 | USDC |  |  | pre | BUY USDC before the cut |
| `buy_shares_pre` | float64 |  |  |  | pre | BUY shares before the cut |
| `first_buy_unix` | int64 | Unix s |  |  | pre | first pre-cut BUY |
| `last_buy_unix` | int64 | Unix s |  |  | pre | last pre-cut BUY |
| `first_buy_price_usdc` | float64 |  |  |  | pre | price of the first pre-cut BUY |
| `max_buy_price_usdc` | float64 |  |  |  | pre | highest pre-cut BUY price |
| `median_buy_fill_usdc` | float64 | USDC |  |  | pre | median pre-cut BUY leg |
| `sell_usdc_pre` | float64 | USDC |  |  | pre | SELL USDC before the cut |
| `sell_shares_pre` | float64 |  |  |  | pre | SELL shares before the cut |
| `taker_share_pre` | float64 |  |  |  | pre | share of pre-cut BUY legs as taker (HF only) |
| `source_pre` | string |  |  |  | pre | sources of pre-cut legs |
| `econ_inferred_buy_usdc_pre` | float64 | USDC |  |  | pre | A34: part of buy_usdc_pre from inferred economic buys (econ view is the default) |
| `raw_view_prenews_buy` | bool |  |  |  | pre | A34: the position also exists in the raw BUY-only view (a raw BUY before the cut) |
| `full_sets_pre_shares` | float64 | shares |  |  | pre | A34.2: min(econ Yes holding, econ No holding) of this wallet in this market before the cut (full sets carry no direction) |
| `directional_shares_pre` | float64 | shares |  |  | pre | A34.2: /econ Yes holding - econ No holding/ before the cut (wallet-market level) |
| `directional_cost_usdc_pre` | float64 | USDC |  |  | pre | A34.2: FIFO cost of the excess shares on the directional token (0 on the other token); a FIFO accounting figure, not an entry price or time (A34.3) |
| `directional_first_buy_utc` | timestamp |  |  |  | pre | A34.3: first econ BUY of the directional token before the cut (entry time; use for timing features) |
| `directional_first_buy_price` | float64 |  |  |  | pre | A34.3: price of that first econ BUY |
| `directional_vwap_price_usdc_pre` | float64 |  |  |  | pre | A34.3: VWAP of econ BUYs of the directional token before the cut |
| `directional_hours_first_buy_to_cut` | float64 | hours |  |  | pre | A34.3: hours from that first econ BUY to the cut |
| `is_directional_position` | bool |  |  |  | pre | A34.2: this token is the wallet's directional token here and directional_shares_pre > 0; the pre-news position used by label sets, benchmarks, episodes, hard negatives and the coordinated rule |
| `is_market_maker` | bool |  |  |  | meta | A34.1 reporting flag, NOT a label: >= 20 active (market, minute) pairs with both tokens traded in > 50% of them; not used by any rule or benchmark |
| `vwap_price_usdc_pre` | float64 |  |  |  | pre | pre-cut BUY VWAP |
| `is_main_side` | bool |  |  |  | pre | token with the wallet's largest pre-cut BUY in this market |
| `account_age_days_at_first_buy` | float64 | days |  |  | pre | days from first Polymarket-v1 fill to first pre-cut BUY (NULL if no v1 history) |
| `first_fill_in_market_unix` | int64 | Unix s |  |  | pre | first pre-cut fill in this market (any side) |
| `market_usdc_pre` | float64 | USDC |  |  | pre | all pre-cut USDC in this market (both sides, both tokens) |
| `market_buy_usdc_pre` | float64 | USDC |  |  | pre | pre-cut BUY USDC in this market, both tokens (F4) |
| `f5_conviction_ratio` | float64 |  |  |  | pre | F5 /net YES USDC/ / gross USDC, pre-cut |
| `vol_to_day_usdc` | float64 | USDC |  |  | pre | Polymarket-v1 volume, all markets, up to the end of the cut's UTC day (A16 F2 denominator; includes the rest of that day as frozen v1 does) |
| `n_lifetime_markets_v1` | int64 |  |  |  | pre | lifetime distinct Polymarket-v1 markets (F2 market branch, as frozen v1; A16.1: ex-post count that can only understate the flag) |
| `f1_days_account_to_first_fill` | float64 | days |  |  | pre | F1 freshness (A16 substitution) |
| `f2_share` | float64 |  |  |  | pre | F2 focus share |
| `f3_main_vwap_price_usdc` | float64 |  |  |  | pre | F3 main-side VWAP |
| `f6_hours_median_buy_to_tnews` | float64 | hours |  |  | pre | F6 hours from USD-weighted median main-side buy to the cut |
| `flag_f1` | bool |  |  |  | pre | F1 <= 7 days |
| `flag_f2` | bool |  |  |  | pre | F2 share >= 0.8 or markets <= 2 |
| `flag_f3` | bool |  |  |  | pre | F3 <= 0.35 |
| `flag_f4` | bool |  |  |  | pre | F4 >= $2,500 |
| `flag_f5` | bool |  |  |  | pre | F5 >= 0.8 |
| `flag_f6` | bool |  |  |  | pre | F6 <= 72 h |
| `gate1_score` | int64 |  |  |  | pre | number of F1-F6 flags (NULL outside Polymarket-v1) |
| `gate1` | bool |  |  |  | label | gate1_score >= 4 (A16) |
| `gate2a` | bool |  |  |  | pre | Signal A: a later pre-cut BUY at >= 1.5x the first price |
| `gate2b` | bool |  |  |  | post | Signal B: largest pre-cut BUY in the event is on the shortest Yes deadline, Yes token (uses resolution: label only) |
| `is_documented` | bool |  |  |  | label | wallet is documented for this case |
| `doc_grade` | string |  | E1, E2, E3, E4, E5, E6 |  | label | wallet's doc_grade |
| `label_strict` | bool |  |  |  | label | wallet in label_strict for this case (A20); NOT the benchmark target: also true on non-alleged positions of the wallet; the A35 target is label_<set> AND is_alleged_position |
| `label_standard` | bool |  |  |  | label | label_standard (A20); NOT the benchmark target: also true on non-alleged positions of the wallet; the A35 target is label_<set> AND is_alleged_position |
| `label_broad` | bool |  |  |  | label | label_broad (A20); NOT the benchmark target: also true on non-alleged positions of the wallet; the A35 target is label_<set> AND is_alleged_position |
| `hard_negative` | bool |  |  |  | label | A21: position matches the suspect profile but is a negative (loser, cleared case, or placebo winner) |
| `hard_negative_rule` | string |  | lookalike_loser, cleared_case_lookalike, placebo_lookalike_winner |  | label | A21 rule |
| `coordinated_rule_fired` | bool |  |  |  | label | A13 rule fired for this wallet, token, market, case and version. Rule output; about 1/3 expected by chance; may include copy-traders; not an allegation (A17) |
| `triggering_suspect` | string |  |  |  | label | documented wallet of the earliest A13 trigger (NULL if the rule did not fire) |
| `placebo_rate` | float64 |  |  |  | label | A13 placebo-to-real ratio of this version (share of hits expected by chance); NULL if the rule did not fire |
| `is_control` | bool |  |  |  | label | selected as a matched control in this market, version |
| `is_placebo_market` | bool |  |  |  | label | market_set = placebo |
| `is_twin_market` | bool |  |  |  | label | market_set = twin (A22) |
| `t_news_reliable` | bool |  |  |  | label | A29: the (matched) case's news time is reliable; default analyses and benchmarks use true only |
| `is_alleged_position` | bool |  |  |  | label | A35: a labelled wallet's position on a (market, side) its claims describe (claim_positions); benchmark positives |
| `buy_usdc_post` | float64 | USDC |  |  | post | BUY USDC at or after the cut |
| `buy_shares_post` | float64 |  |  |  | post | BUY shares at or after the cut |
| `sell_usdc_post` | float64 | USDC |  |  | post | SELL USDC at or after the cut |
| `sell_shares_post` | float64 |  |  |  | post | SELL shares at or after the cut |
| `won_post` | bool |  |  |  | post | token won |
| `pnl_usdc_post` | float64 | USDC |  |  | post | sells - buys + winning shares held (no redemptions, fees) |

## episodes

Per (wallet, market, token) episode of documented wallets and their matched controls; pre-news features, then _post outcomes.

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `row_id` | string (PK) |  |  |  | meta | row id within version |
| `episode_id` | string |  |  |  | meta | stable id of a documented episode (hash of case, wallet, market, token); NULL on control rows |
| `t_news_version` | string (PK) |  | day, precise |  | meta | A10.2 |
| `control_design` | string (PK) |  | standard, age_matched, winrate_matched, open |  | meta | A27/A33: standard (A6.10), age_matched (plus account-age band; T2s), winrate_matched (plus prior win-rate band; T2w) or open (Orca/Inca wallets allowed; T2-open) |
| `t_news_reliable` | bool |  |  |  | label | A29: the case's news time is reliable (default analyses use true only) |
| `relaxed_band` | bool |  |  |  | label | A33: control chosen after the adjacent age / win-rate band was allowed; false on suspected rows and exact-band controls |
| `role` | string |  | suspected, labelled_other_position, control_same_side, control_other_side_large_buyer |  | label | A35: suspected (an alleged position of a labelled wallet), labelled_other_position (another position of a labelled wallet), control_same_side, control_other_side_large_buyer |
| `is_alleged_position` | bool |  |  |  | label | A35: this (market, side) is one the wallet's claims describe (claim_positions) |
| `label_strict` | bool |  |  |  | label | suspected-side row (suspected or labelled_other_position) of a label_strict wallet (A20); false on control rows; NOT the benchmark target: also true on role = labelled_other_position rows (2,648 such rows for label_standard over both versions and four designs; 365 in precise/standard, including 35 of the 39 losing positions); the A35 target is label_<set> AND is_alleged_position |
| `label_standard` | bool |  |  |  | label | label_standard (A20); false on control rows; NOT the benchmark target: also true on role = labelled_other_position rows (2,648 such rows for label_standard over both versions and four designs; 365 in precise/standard, including 35 of the 39 losing positions); the A35 target is label_<set> AND is_alleged_position |
| `label_broad` | bool |  |  |  | label | label_broad (A20); false on control rows; NOT the benchmark target: also true on role = labelled_other_position rows (2,648 such rows for label_standard over both versions and four designs; 365 in precise/standard, including 35 of the 39 losing positions); the A35 target is label_<set> AND is_alleged_position |
| `control_of` | string |  |  |  | meta | row_id... of the episode this control is matched to (its episode_id via controls) |
| `case_id` | string |  |  |  | meta | case |
| `condition_id` | string |  |  |  | meta | market |
| `event_slug` | string |  |  |  | meta | Gamma event |
| `asset_id` | string |  |  |  | meta | token |
| `outcome_label` | string |  |  |  | meta | token label |
| `wallet` | string |  |  |  | meta | wallet |
| `source_pre` | string |  |  |  | pre | source of pre-news legs |
| `econ_inferred_buy_usdc_pre` | float64 | USDC |  |  | pre | A34: pre-news BUY USDC from inferred economic buys |
| `raw_view_prenews_buy` | bool |  |  |  | pre | A34: the episode also exists in the raw BUY-only view |
| `directional_shares_pre` | float64 | shares |  |  | pre | A34.2: directional shares of this wallet in this market before the cut |
| `full_sets_pre_shares` | float64 | shares |  |  | pre | A34.2: full sets held before the cut |
| `directional_cost_usdc_pre` | float64 | USDC |  |  | pre | A34.2: FIFO cost of the directional shares (FIFO accounting figure, not entry timing; A34.3) |
| `directional_first_buy_utc` | timestamp |  |  |  | pre | A34.3: first econ BUY of the directional token before the cut (entry time; use for timing features) |
| `directional_first_buy_price` | float64 |  |  |  | pre | A34.3: price of that first econ BUY |
| `directional_vwap_price_usdc_pre` | float64 |  |  |  | pre | A34.3: VWAP of econ BUYs of the directional token before the cut |
| `directional_hours_first_buy_to_cut` | float64 | hours |  |  | pre | A34.3: hours from that first econ BUY to the cut |
| `account_age_days_at_first_buy` | float64 | days |  |  | pre | days from first Polymarket-v1 fill to first pre-news buy |
| `n_prior_markets` | int64 |  |  |  | pre | distinct Polymarket-v1 markets before the first buy |
| `prior_net_long_win_rate` | float64 |  |  |  | pre | win rate on earlier resolved net-long positions |
| `prior_net_long_win_rate_excl_case` | float64 |  |  |  | pre | A63 (v1.5.0): prior_net_long_win_rate with every PMITC case market removed from the history; the T2 model input |
| `case_share_of_lifetime_volume` | float64 |  |  |  | post | this market-token's raw Polymarket-v1 USDC / the wallet's lifetime raw Polymarket-v1 USDC (A43: same source, in [0, 1]; lifetime denominator is ex post) |
| `first_price_usdc` | float64 |  |  |  | pre | first pre-news buy price |
| `vwap_price_usdc` | float64 |  |  |  | pre | pre-news buy VWAP |
| `max_price_paid_usdc` | float64 |  |  |  | pre | max pre-news price |
| `n_buy_fills` | int64 |  |  |  | pre | pre-news buy legs |
| `median_fill_usdc` | float64 | USDC |  |  | pre | median pre-news buy leg |
| `fill_size_cv_ratio` | float64 |  |  |  | pre | coefficient of variation of pre-news buy legs |
| `taker_share` | float64 |  |  |  | pre | share of pre-news buys as taker |
| `hour_of_day_first_buy` | int64 |  |  |  | pre | UTC hour of first buy |
| `pre_buy_usdc` | float64 | USDC |  |  | pre | pre-news buy USDC |
| `pre_buy_shares` | float64 |  |  |  | pre | pre-news buy shares |
| `signal_a_rebuy_1_5x` | bool |  |  |  | pre | Signal A |
| `size_price_slope_usdc` | float64 |  |  |  | pre | slope of buy size on price |
| `hours_last_buy_to_tnews` | float64 | hours |  |  | pre | hours from last pre-news buy to t_news |
| `ladder_rank` | int64 |  |  |  | static | deadline rank |
| `is_shortest_sufficient` | bool |  |  |  | post | market is the event's shortest deadline that resolved Yes |
| `share_on_this_ladder_market` | float64 |  |  |  | label | share of event buys on this market. LEAKY for suspected-vs-control tasks: controls are matched one market at a time, so it is 1 for every control |
| `hours_first_buy_to_tnews` | float64 | hours |  |  | pre | hours from first buy to t_news |
| `n_follower_wallets_60m` | int64 |  |  |  | post | other wallets buying the token within 60 min after a pre-news buy (may extend past t_news) |
| `follower_buy_usdc_60m` | float64 | USDC |  |  | post | their buy USDC (may extend past t_news) |
| `share_sold_before_resolution_post` | float64 |  |  |  | post | share of shares sold before resolution |
| `won_post` | bool |  |  |  | post | token won |
| `pnl_usdc_post` | float64 | USDC |  |  | post | realised + held winning value |
| `redemption_delay_hours_post` | float64 | hours |  |  | post | hours from resolution to first redemption (suspected only) |

## controls

Matched controls (A6.10, seed 192) with relaxation flags, per t_news version.

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `t_news_version` | string (PK) |  | day, precise |  | meta | A10.2 |
| `control_design` | string (PK) |  | standard, age_matched, winrate_matched, open |  | meta | A27/A33 design |
| `episode_id` | string (PK) |  |  |  | meta | documented episode |
| `wallet` | string (PK) |  |  |  | meta | control wallet |
| `relaxed_band` | bool |  |  |  | meta | A33: chosen with the adjacent age / win-rate band allowed |
| `control_type` | string (PK) |  | same_side, other_side_large_buyer |  | meta | same_side or other_side_large_buyer |
| `relaxation` | string |  | base, window_72h, price_0.10, size_0.25_4x |  | meta | A6.10 relaxation used |
| `n_eligible` | int64 |  |  |  | meta | eligible controls at that step |
| `case_id` | string |  |  |  | meta | case |
| `condition_id` | string |  |  |  | meta | market |
| `asset_id` | string |  |  |  | meta | token |
| `outcome_label` | string |  |  |  | meta | token label |
| `first_buy_unix` | int64 | Unix s |  |  | pre | control's first pre-news buy |
| `first_buy_price_usdc` | float64 |  |  |  | pre | its price |
| `size_usdc` | float64 | USDC |  |  | pre | its pre-news buy USDC |
| `n_buys` | int64 |  |  |  | pre | its pre-news buy legs |

## weak_labels

Per wallet in Polymarket-v1: ACDC reconstruction and Inca rule (A6.9, E6), and Gate 1/2 counts (A16). Rule outputs, never merged with claims.

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `wallet` | string (PK) |  |  |  | meta | address |
| `n_markets` | int64 |  |  |  | meta | distinct markets (Polymarket-v1) |
| `n_fills` | int64 |  |  |  | meta | legs |
| `buy_usdc` | float64 | USDC |  |  | meta | BUY USDC |
| `sell_usdc` | float64 | USDC |  |  | meta | SELL USDC |
| `first_fill_utc` | timestamp |  |  |  | meta | first Polymarket-v1 fill |
| `last_fill_utc` | timestamp |  |  |  | meta | last Polymarket-v1 fill |
| `n_longshots` | int64 |  |  |  | meta | ACDC longshot bets (reconstruction) |
| `longshot_win_rate` | float64 |  |  |  | meta | share of longshots won |
| `n_longshot_types` | int64 |  |  |  | meta | market types of longshots |
| `military_longshot_share` | float64 |  |  |  | meta | share on military slugs |
| `acdc_class` | string |  | Orca, longshot_wallet |  | label | reconstruction only: Orca or longshot_wallet; NOT a label (misses the A6.9 5% bar) |
| `acdc_military_orca` | bool |  |  |  | label | reconstruction only |
| `realised_pnl_usdc` | float64 | USDC |  |  | meta | A6.9 realised PnL (no splits, merges, redemptions, fees) |
| `inca_flag` | bool |  |  |  | label | published rule only; broader than Inca's list (9,285 vs 39) (A12.4) |
| `n_gate1` | int64 |  |  |  | label | positions with gate1 (precise version) |
| `n_gate2a` | int64 |  |  |  | label | positions with gate2a (precise) |
| `n_gate2b` | int64 |  |  |  | label | positions with gate2b (precise) |
| `n_gate1_day` | int64 |  |  |  | label | gate1 (day version) |
| `n_gate2a_day` | int64 |  |  |  | label | gate2a (day) |
| `n_gate2b_day` | int64 |  |  |  | label | gate2b (day) |
| `coordinated_rule_fired` | bool |  |  |  | label | A13 rule fired for this wallet in any case, precise version (rule output; about 1/3 expected by chance; may include copy-traders; not an allegation) |
| `coordinated_rule_fired_day` | bool |  |  |  | label | same, day version |
| `triggering_suspect` | string |  |  |  | label | documented wallet of the earliest trigger (precise version first) |
| `placebo_rate` | float64 |  |  |  | label | placebo-to-real ratio of that version |
| `gate_scope` | string |  |  |  | meta | case_placebo_or_twin_markets or not_in_case_placebo_or_twin_markets |
| `is_market_maker` | bool |  |  |  | meta | A34.1 reporting flag, NOT a label: >= 20 active (market, minute) pairs in case, twin and placebo markets with both tokens traded in > 50% of them |
| `evidence_grade` | string |  | E6 |  | meta | E6 |
| `data_scope` | string |  |  |  | meta | data window |

## market_minutes

One row per market, version and UTC minute with fills, cut - 48 h to + 24 h (A9.3, A10.2, A14). Prices (vwap, last_price) are of the Yes token, or of the first listed outcome where there is no Yes (A44); volumes cover both tokens; raw fills.

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `market_set` | string (PK) |  | case, placebo, twin |  | meta | case, placebo or twin |
| `case_id` | string (PK) |  |  |  | meta | case |
| `condition_id` | string (PK) |  |  |  | meta | market |
| `t_news_version` | string (PK) |  | day, precise |  | meta | A10.2 |
| `minute_unix` | int64 (PK) | Unix s |  |  | meta | minute start |
| `minute_utc` | timestamp |  |  |  | meta | minute start |
| `minutes_from_cut` | int64 | minutes |  |  | meta | minutes relative to the cut (negative = before) |
| `source` | string |  |  |  | meta | sources in the minute |
| `n_fills_hf` | int64 |  |  |  | meta | HF fills (taker legs) |
| `n_legs_api` | int64 |  |  |  | meta | Data API legs |
| `usdc` | float64 | USDC |  |  | meta | volume |
| `vwap_price_usdc` | float64 |  |  |  | meta | volume-weighted price |
| `last_price_usdc` | float64 |  |  |  | meta | last price |
| `taker_buy_usdc` | float64 | USDC |  |  | meta | aggressor buy volume (HF) |
| `taker_sell_usdc` | float64 | USDC |  |  | meta | aggressor sell volume (HF) |
| `n_wallets` | int64 |  |  |  | meta | distinct wallets |
| `n_new_wallets` | int64 |  |  |  | meta | wallets with first Polymarket-v1 fill in the previous 7 days |
| `n_wallets_age_unknown` | int64 |  |  |  | meta | wallets with no Polymarket-v1 history |
| `t_news_reliable` | bool |  |  |  | label | A29: the (matched) case's news time is reliable |

## contradictions

Places where the trades disagree with a claim (the claim is never edited), incl. the run-7 amount checks (gap > 10%).

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `contradiction_id` | string (PK) |  |  |  | meta | CXnnn |
| `claim_id` | string |  |  |  | meta | claim (FK claims) |
| `case_id` | string |  |  |  | meta | case |
| `field` | string |  |  |  | meta | claim field |
| `claimed_value` | string |  |  |  | meta | value in the claim |
| `observed_value` | string |  |  |  | meta | value observed |
| `evidence` | string |  |  |  | meta | how it was observed |
| `evidence_file` | string |  |  |  | meta | raw file or table |
| `phase` | string |  |  |  | meta | run / phase |
| `found_utc` | timestamp |  |  |  | meta | when recorded |

## edges

Money links between addresses from the seed sources (funding, Relay handoff, Safe owner, cash-out). Not expanded (A12.2).

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `edge_id` | string (PK) |  |  |  | meta | row key EDnnnn |
| `src` | string |  |  |  | meta | sender |
| `dst` | string |  |  |  | meta | receiver |
| `kind` | string |  |  |  | meta | link type |
| `case_id` | string |  |  |  | meta | case |
| `chain` | string |  |  |  | meta | chain or route |
| `amount_usd` | float64 | USD |  |  | meta | amount |
| `tx` | string |  |  |  | meta | transaction hash or evidence |
| `utc` | timestamp |  |  |  | meta | time (NULL where the source gives only a block number) |
| `block_number` | int64 |  |  |  | meta | Polygon block number where the source gives one instead of a time |
| `source` | string |  |  |  | meta | source file |
| `source_url` | string |  |  |  | meta | source URL |

## twin_markets

One row per twin market (A22, A38): a resolved market of the same category and question type, volume decile, duration band and year as a case market, never a placebo category or the same subject, in no claim; unmatched case-market rows have NULL twin fields.

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `twin_row_id` | string (PK) |  |  |  | meta | row key TRnnnnn |
| `twin_id` | string |  |  |  | meta | TWnnnnn; NULL when unmatched |
| `case_id` | string |  |  |  | meta | matched case (FK cases) |
| `case_condition_id` | string |  |  |  | meta | matched case market (FK markets) |
| `twin_condition_id` | string |  |  |  | meta | twin market condition id (unique) |
| `category_refined` | string |  |  |  | meta | category shared by case market and twin: Polymarket-v1 category_refined, or for markets after the tape end the A53 Gamma tag-map category (category_source); NULL if it names a withheld person, A39 |
| `category_source` | string |  | polymarket_v1, gamma_tag_map_A53, gamma_tag_map_A58 |  | meta | polymarket_v1 (catalog category_refined, A22) or gamma_tag_map_A53 (data/gamma_tag_map.csv, broadest mapped tag; twins after the tape end, fills from the Data API) or gamma_tag_map_A58 (the same map, for case markets missing from the tape; A58 rows, none matched: the markets never traded) |
| `question_type` | string |  | sports, legal_action, appointment, election, award, military_action, corporate_release, crypto_project, other |  | meta | A38: question type shared by case market and twin |
| `twin_slug` | string |  |  |  | meta | twin market slug (NULL if it names a withheld person, A39) |
| `twin_token_ids` | string |  |  |  | meta | token ids |
| `twin_outcomes` | string |  |  |  | meta | outcome labels |
| `twin_outcome` | string |  |  |  | post | winning outcome |
| `twin_opens_utc` | timestamp |  |  |  | meta | opens_at (A53 twins: Gamma createdAt, else startDate) |
| `twin_end_utc` | timestamp |  |  |  | meta | resolved_at else close_at (A53 twins: Gamma closedTime, else endDate) |
| `twin_volume_usdc` | float64 | USDC |  |  | post | Polymarket-v1 volume (A53 twins: Gamma volumeNum at the 2026-11-29 snapshot) |
| `volume_decile` | int64 |  |  |  | post | case market's volume decile |
| `duration_band` | string |  |  |  | meta | case market's duration band |
| `resolution_year` | int64 |  |  |  | meta | case market's end year |
| `twin_duration_band` | string |  |  |  | meta | twin duration band |
| `twin_year` | int64 |  |  |  | meta | twin end year |
| `relaxation` | string |  |  |  | meta | A22 step or reason unmatched |
| `n_eligible` | int64 |  |  |  | meta | twins eligible at that step |
| `case_tnews_position_day_ratio` | float64 |  |  |  | meta | position of t_news in the case market's life (0-1) |
| `case_tnews_position_precise_ratio` | float64 |  |  |  | meta | same for t_news_precise |
| `t_ref_day_utc` | timestamp |  |  |  | label | twin cut time, day version |
| `t_ref_precise_utc` | timestamp |  |  |  | label | twin cut time, precise version |
| `benchmark_split` | string |  | train, test |  | meta | split of the matched case (A15) |

## hard_negatives

One row per hard negative (A21): a position or wallet that matches the suspect profile but is a negative.

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `hard_negative_id` | string (PK) |  |  |  | meta | row key HNnnnnnn |
| `rule` | string |  | lookalike_loser, cleared_case_lookalike, placebo_lookalike_winner, cleared_case_wallet |  | label | A21 rule |
| `market_set` | string |  | case, twin, placebo |  | meta | case, twin, placebo, or NULL for wallet-level rows |
| `case_id` | string |  |  |  | meta | case |
| `condition_id` | string |  |  |  | meta | market (NULL for wallet-level rows) |
| `asset_id` | string |  |  |  | meta | token |
| `wallet` | string |  |  |  | meta | wallet |
| `t_news_version` | string |  | day, precise |  | meta | A10.2 |
| `pre_buy_usdc` | float64 | USDC |  |  | pre | pre-cut BUY |
| `vwap_price_usdc_pre` | float64 |  |  |  | pre | pre-cut BUY VWAP |
| `profile_created_utc` | timestamp |  |  |  | pre | Gamma profile createdAt |
| `first_buy_utc` | timestamp |  |  |  | pre | first pre-cut BUY on the token |
| `won_post` | bool |  |  |  | post | token won |

## claim_positions

A35: one row per (claim, market, side) a claim describes, mapped by hand from claim text and market questions without looking at outcomes.

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `claim_id` | string (PK) |  |  |  | meta | claim (FK claims) |
| `case_id` | string |  |  |  | meta | case |
| `condition_id` | string (PK) |  |  |  | meta | market (FK markets) |
| `side` | string (PK) |  |  |  | meta | outcome label the claim says was bought |
| `mapping_basis` | string |  | named_market, event_ladder_rungs_after_event_date, only_case_market, v2_claim_positions |  | meta | how the market was picked |
| `mapping_note` | string |  |  |  | meta | what in the claim text picks it |

## claim_wallet_links

One row per (claim, wallet, link type): how a claim names a wallet (A20). Used for wallet_grade and label_strict.

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `claim_id` | string (PK) |  |  |  | meta | claim (FK claims) |
| `wallet` | string (PK) |  |  |  | meta | wallet |
| `case_id` | string (PK) |  |  |  | meta | case |
| `link_type` | string (PK) |  | address_in_claim, resolved_handle, label_source_handle, source_url, official_figures_match |  | meta | A20 link |
| `evidence_grade` | string |  | E1, E2, E3, E4, E5, E6 |  | label | the claim's grade |
| `subject_type` | string |  |  |  | meta | the claim's subject type |

## aggregate_disclosures

A66: one row per aggregate statement (counts of investigations, referrals, screens, advisories); never a case and never a label.

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `agg_id` | string (PK) |  |  |  | meta | merged aggregate id (M-AGGnnn) |
| `source_agg_ids` | string |  |  |  | meta | searcher ids merged into this row, ';'-joined |
| `venue` | string |  |  |  | meta | venue(s) as the source names them |
| `discloser_or_source` | string |  |  |  | meta | who made the statement (organisation, via outlet) |
| `disclosure_type` | string |  | aggregate_disclosure, platform_aggregate, screen_study, enforcement_advisory, regulator_speech, congressional_inquiry, regulator_research |  | meta | kind of statement |
| `statement` | string |  |  |  | meta | paraphrase of the statement, no personal names |
| `metric_or_n` | string |  |  |  | meta | the number or metric stated, as written |
| `period` | string |  |  |  | meta | period the statement covers, as written |
| `claim_date` | string |  |  |  | meta | date of the statement as written |
| `url` | string |  |  |  | meta | source URL |
| `read_level` | string |  | page, snippet |  | meta | page or snippet (snippet = screening only) |
| `read_via` | string |  |  |  | meta | how the page was read |
| `status` | string |  | read, verified, pending_page_read |  | meta | read state |
| `related_case_id` | string |  |  |  | meta | v1 case the statement relates to, if any |
| `notes` | string |  |  |  | meta | free notes |

## kalshi_markets

A68: one row per (case, Kalshi market) with public market metadata (no authentication, no trader identifiers); market-level tasks only, never wallet-level.

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `case_id` | string (PK) |  |  |  | meta | case (FK cases) |
| `ticker` | string (PK) |  |  |  | meta | Kalshi market ticker |
| `series_ticker` | string |  |  |  | meta | Kalshi series ticker |
| `event_ticker` | string |  |  |  | meta | Kalshi event ticker |
| `title` | string |  |  |  | meta | market title (A39 name test applied) |
| `status` | string |  | finalized, closed, settled, active |  | meta | market status at pull |
| `open_time_utc` | timestamp |  |  |  | meta | market open time |
| `close_time_utc` | timestamp |  |  |  | post | market close time |
| `n_contracts` | float64 | contracts |  |  | post | lifetime volume |
| `n_trades_pulled` | int64 |  |  |  | meta | public trades pulled for the minute bars |
| `n_minute_bars` | int64 |  |  |  | meta | rows in kalshi_market_minutes |
| `api_endpoint` | string |  |  |  | meta | public endpoint used |
| `notes` | string |  |  |  | meta | free notes |

## kalshi_market_minutes

A68: one row per (case, Kalshi market, UTC minute) with at least one public trade: counts, volume and Yes-price bars. No trader identifiers exist in the source. A75 (v2.1.0): also the twin and placebo Kalshi markets of kalshi_comparison_markets (market_set); full public history, never filtered by t_ref, never imputed.

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `case_id` | string (PK) |  |  |  | meta | case (FK cases) |
| `ticker` | string (PK) |  |  |  | meta | Kalshi market ticker |
| `minute_utc` | timestamp (PK) |  |  |  | meta | UTC minute (start) |
| `series_ticker` | string |  |  |  | meta | Kalshi series ticker |
| `n_trades` | int64 |  |  |  | meta | public trades in the minute |
| `n_contracts_traded` | float64 | contracts |  |  | meta | contracts traded in the minute |
| `notional_usd` | float64 | USD |  |  | meta | notional traded |
| `open_yes_price_usd` | float64 | USD per contract (0-1) |  |  | meta | first Yes price |
| `high_yes_price_usd` | float64 | USD per contract (0-1) |  |  | meta | highest Yes price |
| `low_yes_price_usd` | float64 | USD per contract (0-1) |  |  | meta | lowest Yes price |
| `close_yes_price_usd` | float64 | USD per contract (0-1) |  |  | meta | last Yes price |
| `vwap_yes_price_usd` | float64 | USD per contract (0-1) |  |  | meta | volume-weighted Yes price |
| `data_source` | string |  |  |  | meta | public endpoint the bars were built from |
| `market_set` | string |  | case, twin, placebo |  | meta | A75 (v2.1.0): case = a kalshi_markets row; twin / placebo = a comparison market of kalshi_comparison_markets |

## kalshi_comparison_markets

A75/A80 (v2.1.0): one row per (Kalshi case market, twin or placebo Kalshi market), selected before any comparison price was read (build/v2_1/e_kalshi). Market-level analysis only; never in wallet-level tasks.

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `case_id` | string (PK) |  |  |  | meta | case (FK cases) |
| `case_ticker` | string (PK) |  |  |  | meta | Kalshi case market ticker (FK kalshi_markets.ticker) |
| `comparison_ticker` | string (PK) |  |  |  | meta | twin or placebo Kalshi market ticker |
| `market_set` | string |  | twin, placebo |  | meta | A75 comparison type |
| `rule` | string |  | same_series, same_category_duration_band, crypto_price, weather_reading |  | meta | A75 selection rule |
| `relaxation` | string |  | none, series_to_category_duration_band |  | meta | A75 relaxation applied (none, or the series-to-category fallback) |
| `t_ref_utc` | timestamp |  |  |  | label | A80: 00:00 UTC of the case's event_date_earliest, copied from the case market; marks the reference point, never filters bars |
| `t_ref_precision` | string |  | day, month, quarter, year, range |  | meta | A80: event_date_precision of the case |
| `t_ref_reliable` | bool |  |  |  | label | A80/A29.2: false for month, quarter, year or range precision |
| `case_series_ticker` | string |  |  |  | meta | Kalshi series of the case market |
| `case_event_ticker` | string |  |  |  | meta | Kalshi event of the case market |
| `case_duration_band` | string |  | <1d, 1-7d, 7-30d, 30-90d, 90-365d, >=365d |  | static | A14 open-to-close band of the case market |
| `comparison_series_ticker` | string |  |  |  | meta | Kalshi series of the comparison market |
| `comparison_event_ticker` | string |  |  |  | meta | Kalshi event of the comparison market |
| `comparison_category` | string |  |  |  | meta | Kalshi category of the comparison market |
| `comparison_open_time_utc` | timestamp |  |  |  | meta | comparison market open time |
| `comparison_close_time_utc` | timestamp |  |  |  | post | comparison market close time |
| `comparison_duration_band` | string |  | <1d, 1-7d, 7-30d, 30-90d, 90-365d, >=365d |  | static | A14 band of the comparison market |
| `close_diff_days` | float64 | days |  |  | post | absolute close-time distance to the case market |
| `selection_rank` | int64 |  |  |  | meta | A75 order of the pick within its case market and set (1 = first) |
| `case_benchmark_group_id` | string |  |  |  | meta | A37 benchmark group of the case |

## funding_edges

A74 (v2.1.0), build/v2_1/d_moneygraph: descriptive only, never a model input or score input (exists only for labelled wallets). One row per verified Polygon USDC / USDC.e / POL transfer between two flagged wallets or from a flagged funder; no unflagged third party is expanded or named.

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `wallet_from` | string |  |  |  | label | sending address (flagged wallet or flagged funder) |
| `wallet_to` | string |  |  |  | label | receiving address |
| `tx_hash` | string (PK) |  |  |  | meta | Polygon transaction hash |
| `block_number` | int64 |  |  |  | meta | Polygon block number |
| `log_index_number` | int64 (PK) |  |  |  | meta | log index of the transfer in its block (source column log_index; renamed for the A24 unit gate) |
| `block_time_utc` | timestamp |  |  |  | label | block time |
| `token` | string |  | USDC, USDC.e, POL |  | meta | transferred token |
| `amount_usdc` | float64 | USDC (POL when token = POL) |  |  | label | amount transferred (source column amount; A24): USDC and USDC.e in USDC; a POL row would carry its amount in POL with token = POL |
| `is_direct_funder` | bool |  |  |  | label | the sender is the receiving wallet's direct funder |
| `claimed_edge_id` | string |  |  |  | meta | claimed edge this transfer checks; NULL if unclaimed |
| `claimed_edge_status` | string |  | confirmed, unclaimed_onchain, not_found, contradicted |  | label | A74: status of the claimed link (unclaimed_onchain = found on chain, not claimed) |

## wallet_funding

A74 (v2.1.0), build/v2_1/d_moneygraph: descriptive only, never a model input or score input (exists only for labelled wallets). One row per (labelled wallet, case): first inbound USDC / USDC.e funding before the wallet's first case-market buy, and the bet as a share of the deposit.

| column | type | unit | allowed values | source | leakage | description |
|---|---|---|---|---|---|---|
| `wallet` | string (PK) |  |  |  | meta | wallet (FK wallets) |
| `case_id` | string (PK) |  |  |  | meta | case (FK cases) |
| `benchmark_group_id` | string |  |  |  | meta | A37 benchmark group of the case |
| `label_strict` | bool |  |  |  | label | A31 label |
| `label_standard` | bool |  |  |  | label | A31 label |
| `label_broad` | bool |  |  |  | label | A31 label |
| `first_case_buy_utc` | timestamp |  |  |  | label | first case-market buy of the wallet |
| `first_case_bet_usdc` | float64 | USDC |  |  | label | USDC of that first case-market buy |
| `first_funding_utc` | timestamp |  |  |  | label | first inbound USDC / USDC.e transfer before the first case buy; NULL if not found or skipped |
| `first_funding_amount_usdc` | float64 | USDC |  |  | label | amount of that transfer |
| `first_funding_token` | string |  | USDC, USDC.e |  | meta | token of that transfer |
| `first_funding_tx_hash` | string |  |  |  | meta | transaction hash of that transfer |
| `first_funding_from_flagged` | bool |  |  |  | label | the sender is a flagged wallet or funder |
| `n_inbound_usdc_before_first_buy` | int64 |  |  |  | label | inbound USDC / USDC.e transfers before the first case buy |
| `total_inbound_usdc_before_first_buy` | float64 | USDC |  |  | label | total inbound USDC / USDC.e before the first case buy |
| `hours_funding_to_first_trade` | float64 | hours |  |  | label | first funding to first case buy |
| `bet_share_of_deposit` | float64 | ratio |  |  | label | A74: first_case_bet_usdc / total_inbound_usdc_before_first_buy; NULL when not found or skipped |
| `coverage_status` | string |  | covered_found, covered_no_prior_inbound_usdc, skipped_block_range_before_first_buy, not_found |  | meta | A74 coverage of the wallet's block range |


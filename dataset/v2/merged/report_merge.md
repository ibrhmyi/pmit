# PMITC v2.0 Merge, Page-Read, Market-Mapping & Coverage Report (`claude/pmitc-v2-merge`)

- **Date (UTC):** `2026-12-02`
- **Merged Sources:** Searcher A (`origin/claude/pmitc-v2-search` @ `41f077a` / `22a839e` follow-up pass 1) + Searcher B (`origin/claude/pmitc-v2-search-b` @ `1f3545c`) + Step 3/Step 2 direct page-read resolutions (`M-CL0001`–`M-CL0026`).
- **Governing Rules:** `dataset/v2/PROTOCOL_v2.md` §§1–12 (including results-motivated merge-correction amendments §12 committed at `021c5b5` before recomputation).
- **Privacy & Ethics Verification:** 0 withheld personal names in any non-URL column across all CSVs and Parquet files (verified against `origin/claude/pmitc-v1:dataset/tests/name_hashes.txt` and `extra_actor_hashes`); 0 trader IDs in Kalshi public market data; 0 CAPTCHA/paywall/Cloudflare bypasses.

## 1. Recomputed Table Counts & Integrity Summary

| Table | Rows | Key Breakdown |
|---|---:|---|
| `actor_cases.csv` | **72** | `56` positive (`32` new/v1-split + `24` existing v1), `16` non-positive; 0 snippet-only positives |
| `claims.csv` | **193** | `190` non-duplicate + `3` marked `duplicate_of` (`A-CL0055`->`M-CL0004`, `A-CL0056`->`M-CL0003`, `B-CL0026`->`CL0016`); by origin: A=`56`, B=`111`, merge_step3=`13`, merge_step2=`13`; 0 snippet claims > E6 |
| `wallets.csv` | **61** | `54` full 40-hex + `7` prefixes; strict 1-to-1 `actor_case_id` FK (`0xeeb17` split into 2 rows); 0 orphan FKs |
| `aggregate_disclosures.csv` | **37** | URL-deduplicated union + reclassified `solidus-multichain` + Inca Digital 39/488 summary (`31` page-verified, `6` snippet) |
| `contradictions.csv` | **20** | 11 A-CX (incl. `A-CX009`–`A-CX012` from `41f077a`) + 5 B-CX + 4 M-CX (`M-CX001`–`M-CX004`); 1 documented aggregate-level row (`M-CX002`) |
| `adjudication.csv` | **52** | `ADJ-001`–`ADJ-046` + `ADJ-017` overturned (`$17,839.00` profit vs `$17,569.98` disgorgement) + `ADJ-047`–`ADJ-049` (Step 1 snippet demotion) + `ADJ-050`–`ADJ-052` (Step 2 post-PDF-read upgrade) |
| `merge_match.csv` | **99** | 45 A rows (incl. `a-gh-eurovision-2027-host-burgas`) + 54 B rows (98 mapped, 1 `AGGREGATE_ONLY`) |
| `needs_page_read.csv` | **58** | `26` resolved (`16` prior merge Step 3 + `10` Step 2), `32` still pending; all `42` Step 2 tests logged in `page_read_log.csv` |
| `market_map_v2.csv` | **422** | `25`/25 target Polymarket positive cases mapped (`415` distinct `condition_id`s) |
| `claim_positions_v2.csv` | **366** | Strictly A35.1 blind mappings (claim text + market question only, never outcomes) across `25` cases |
| `event_times_v2.csv` | **25** | 2-source verified UTC news cuts for all `25` target Polymarket events (A62 conservative rules) |
| `coverage_comparison.csv` | **60** | `53`/`60` (88.3%) overall; `53`/`55` (96.4%) of in-scope specific prediction-market items across `10` outside lists |
| `blind_check_v2/` | **40** | Stratified 40-row blind-check kit on new/v1-split page claims (seed 192, zero-leak verified, scorer with Cohen's kappa + Wilson 95% CI) |
| `kalshi_markets_v2.csv` | **44** | All 14 Kalshi positive cases accounted for (`12` with `40` public markets, `2` unavailable/unspecified logged honestly) |
| `kalshi_market_minutes_v2.parquet` | **48,677** | 1-minute UTC public market OHLCV bars across `35` tickers / `11` Kalshi positive cases (`174,844` public trades; 0 trader IDs) |

## 2. Sweep Overlap & Chapman Capture-Recapture Estimate (**Lower Bound**)

Overlap is computed strictly on **fixed-matrix sweep-phase rows** (`in_sweep_overlap = true`), excluding Searcher A's follow-up pass 1 (`eurovision-2027-host-city-0xe9bc`), Searcher B's post-matrix extras (`ethiopia-election-wash-2026` B-extra, `romania-2024`), prior Step 3 pending-read additions, and the 6 additional cases extracted from the Inca Digital PDF in Step 2 (`found_by = merge_step2_read`).

**Headline lower bound:** We lead with **New + v1-split positive sweep `actor_case`s** (excluding existing v1 cases). Because the 3 Inca Digital Beehiiv B-only sweep cases (`inca-thailand-cambodia-2025-07`, `inca-biden-dropout-2024-07`, `inca-dior-director-2025`) were demoted to `is_positive = false` in Step 1 (while snippet-only) and then verified via full 30-page PDF read (`curl_pdf`) in Step 2 (`E5`, full 40-hex wallets), we report both the post-Step-2 confirmed page-read headline (`31.45`) and the Step 1 pre-PDF-read sensitivity (`25.73`):

| Universe (Fixed-Matrix Sweep Only) | A-only ($a$) | B-only ($b$) | Both ($m$) | $n_A$ | $n_B$ | Observed ($S$) | Chapman $\hat{N}$ (**Lower Bound**) | Seber SE | Chao Log 95% CI | Wald Truncated 95% CI |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| **New + v1-split positive sweep `actor_case`s (Headline, post-Step-2 page-read)** | 10 | 6 | 10 | 20 | 16 | 26 | **31.45** | 3.84 | `[27.57, 44.92]` | `[26.00, 38.98]` |
| *New + v1-split positive sweep (Step 1 pre-Inca-PDF sensitivity)* | 10 | 3 | 10 | 20 | 13 | 23 | **25.73** | 2.46 | `[23.60, 35.40]` | `[23.00, 30.56]` |
| New + v1-split sweep `actor_case`s (positive + non-positive) | 17 | 7 | 14 | 31 | 21 | 38 | **45.93** | 4.82 | `[40.64, 61.82]` | `[38.00, 55.39]` |
| All positive sweep `actor_case`s (incl. existing v1) | 11 | 20 | 17 | 28 | 37 | 48 | **60.22** | 6.28 | `[52.74, 79.54]` | `[48.00, 72.52]` |
| All sweep `actor_case`s (incl. existing v1 + non-positive) | 19 | 22 | 21 | 40 | 43 | 62 | **81.00** | 8.23 | `[70.43, 104.83]` | `[64.87, 97.13]` |

### Why Every Chapman Estimate Above Is a **Lower Bound**
1. **Shared 215-query matrix (`search/queries_v2.csv`):** Both searchers ran the identical query matrix, CFTC anchor releases, and public Kalshi S3 disciplinary notice bucket, creating strong positive capture dependence on US regulatory actions.
2. **Shared open-source seed repository:** Both searchers cloned `searadacunha/POLYMARKET-HOME-OF-THE-INSIDERS`, forcing deterministic overlap on Nobel 2025 secondary clusters and Ballon d'Or.
3. **Searcher A's blocked hosts:** Searcher A's container blocked multiple UK/press/GitHub hosts that Searcher B accessed directly, whereas A ran derived queries on `acdatacollective.org`. Because positive capture dependence and unobserved capture-probability heterogeneity pull the Petersen/Chapman estimator downward, $\hat{N}_{\text{Chapman}} = 31.45$ (Chao log 95% CI `[27.57, 44.92]`, Seber SE `3.84`) is strictly a **lower bound** on the population of publicly documented new/split insider-trading `actor_case`s.

## 3. Positives Breakdown (`N = 56` Total Positives; `32` New + v1-Split Positives)

### 3.1 By Evidence Grade (`case_grade`)

| `case_grade` | All Positives (`N = 56`) | Share of 56 | New + v1-Split Positives (`N = 32`) | Share of 32 |
|---|---:|---:|---:|---:|
| `E1` | 11 | 19.6% | 8 | 25.0% |
| `E2` | 3 | 5.4% | 0 | 0.0% |
| `E3` | 4 | 7.1% | 0 | 0.0% |
| `E4` | 6 | 10.7% | 0 | 0.0% |
| `E5` | 32 | 57.1% | 24 | 75.0% |
| `E6` | 0 | 0.0% | 0 | 0.0% |

### 3.2 By Venue (`venue`)

| `venue` | All Positives (`N = 56`) | Share of 56 | New + v1-Split Positives (`N = 32`) | Share of 32 |
|---|---:|---:|---:|---:|
| `polymarket` | 39 | 69.6% | 18 | 56.2% |
| `kalshi` | 14 | 25.0% | 11 | 34.4% |
| `uk_bookmakers` | 2 | 3.6% | 2 | 6.2% |
| `betfair` | 1 | 1.8% | 1 | 3.1% |

### 3.3 By Venue Tier (`venue_tier`)

| `venue_tier` | All Positives (`N = 56`) | Share of 56 | New + v1-Split Positives (`N = 32`) | Share of 32 |
|---|---:|---:|---:|---:|
| `crypto_prediction_market` | 39 | 69.6% | 18 | 56.2% |
| `regulated_event_contract` | 14 | 25.0% | 11 | 34.4% |
| `betting_exchange` | 3 | 5.4% | 3 | 9.4% |

### 3.4 By Event Type (`event_type`)

| `event_type` | All Positives (`N = 56`) | Share of 56 | New + v1-Split Positives (`N = 32`) | Share of 32 |
|---|---:|---:|---:|---:|
| `political_election` | 14 | 25.0% | 12 | 37.5% |
| `military_geopolitics` | 13 | 23.2% | 8 | 25.0% |
| `political_decision` | 9 | 16.1% | 5 | 15.6% |
| `corporate_disclosure` | 9 | 16.1% | 3 | 9.4% |
| `entertainment` | 6 | 10.7% | 4 | 12.5% |
| `crypto_project` | 2 | 3.6% | 0 | 0.0% |
| `award_leak` | 2 | 3.6% | 0 | 0.0% |
| `sports_adjacent` | 1 | 1.8% | 0 | 0.0% |

### 3.5 By Source Family (`source_family`)

| `source_family` | All Positives (`N = 56`) | Share of 56 | New + v1-Split Positives (`N = 32`) | Share of 32 |
|---|---:|---:|---:|---:|
| `onchain_analyst` | 20 | 35.7% | 10 | 31.2% |
| `investigative_press` | 11 | 19.6% | 5 | 15.6% |
| `watchdog_ngo` | 10 | 17.9% | 9 | 28.1% |
| `exchange_disciplinary` | 8 | 14.3% | 7 | 21.9% |
| `regulator_prosecutor` | 7 | 12.5% | 1 | 3.1% |

- **All `56` positives by `source_family` (exact sum = `56`):** `onchain_analyst` (`20 / 56`, `35.7%`), `investigative_press` (`11 / 56`, `19.6%`), `watchdog_ngo` (`10 / 56`, `17.9%`), `exchange_disciplinary` (`8 / 56`, `14.3%`), `regulator_prosecutor` (`7 / 56`, `12.5%`).
- **New + v1-split `32` positives by `source_family` (exact sum = `32`):** `onchain_analyst` (`10 / 32`, `31.2%`), `watchdog_ngo` (`9 / 32`, `28.1%`), `exchange_disciplinary` (`7 / 32`, `21.9%`), `investigative_press` (`5 / 32`, `15.6%`), `regulator_prosecutor` (`1 / 32`, `3.1%`). Within `watchdog_ngo` (`9 / 32`), `primary_source_org` breaks down exactly as `ACDC` (7) + `ACDC (citing Betting Intelligence)` (1) + `Public Citizen` (1).
- **Largest exact `primary_source_org`:** `Inca Digital` (`8 / 56`, `14.3%`) across all positives; `Inca Digital` (`7 / 32`, `21.9%`) among new + v1-split positives.

## 4. Pending Page-Read Resolution Summary (`page_read_log.csv`)

Of `58` combined queue rows in `needs_page_read.csv`, `16` were resolved during the prior merge Step 3, leaving `42` `pending` URLs tested via plain HTTP GET / PDF download in Step 2 (zero CAPTCHA/Cloudflare/paywall/login bypasses):

- **Cleared in Step 2:** **`10` / `42`** (`NPR-012, 019, 024, 036, 037, 038, 052, 054, 057, 058`).
  - **Inca Digital 30-page Beehiiv PDF (`NPR-036, 037, 038`, `curl_pdf`, 3.34 MB):** Opened cleanly via plain HTTP GET. Verified all 3 previously snippet-only Inca cases (`inca-thailand-cambodia-2025-07`, `inca-biden-dropout-2024-07`, `inca-dior-director-2025`) to `is_positive = true`, `case_grade = E5`, `status = verified` (`M-CL0014`–`M-CL0016`, `ADJ-050`–`ADJ-052`); resolved prefix `0xc0a` on `iran-strike-2025-06-0xc0a` to full 40-hex `0xc0a005750061e6b5c5699c395a09fd238116ac10` (`M-CL0017`); enriched existing v1 cases `openai-browser-2025-10` (+1 full wallet) and `arbitrum-airdrop-2023` (+4 full wallets); and added 5 non-sweep Inca PDF `actor_case`s (`iran-strike-2025-06-bobo6667`, `inca-us-iran-strike-saturday-2025-06`, `inca-lord-miles-fast-2025`, `inca-hbo-satoshi-2024`, `inca-israel-nuclear-2024`, +11 full wallets).
  - **5 Aggregate Disclosures Verified (`NPR-019, 024, 054, 057, 058`):** Kalshi Jun 9 2026 Q1 integrity stats (`M-AGG004`), CryptoBriefing CFTC Polymarket probe (`M-AGG010`), Kalshi Nov 17 2026 Q3 committee report (`M-AGG021`), Fortune/Columbia wash-trading study (`M-AGG031`), and Fortune/Chaos Labs+Inca wash-trading study (`M-AGG033`).
  - **2 Editorial Corrections (`NPR-052, NPR-012`):** `NPR-052` (Fortune/AP Apr 23 2026) proved `B-CL0110` was mis-linked from a snippet to `tariff-decisions-2026` when the article actually reports April 5–8 Iran war/ceasefire volume (`M-CL0020` context, `M-CX003`); `NPR-012` (Yahoo/CoinDesk Jan 2024) was read and excluded as `NOT_INSIDER_CONDUCT` (disclosed bet on own journalism fallout).
- **Remaining `pending`:** **`32` / `58`** total (`23` HTTP 403/Cloudflare, `2` DNS `curl_exit_6` on `casino.org`, `1` HTTP 200 `bm-verify` bot gate on `justice.gov`, `1` Bloomberg Law paywall `NPR-013`, `1` HTTP 404 broken CMS token `NPR-020`, `1` HTTP 202 WAF `NPR-044`, `1` HTTP 406 `NPR-050`, `1` HTTP/2 error + timeout `NPR-032`, `1` already-read review lacking primary source `NPR-011`).

## 5. v2 Wallet Inventory (`N = 61` Rows; Strict 1-to-1 `actor_case_id` FK)

| Category | Rows | Notes |
|---|---:|---|
| Total `wallets.csv` rows | **61** | `54` full valid 40-hex + `7` prefixes (`0xeeb17` split into 2 rows) |
| — Full 40-hex on **non-positive** cases | **10** | Nobel 2025 secondary/cleared clusters (`is_positive = false`) |
| — Full 40-hex on **positive** cases, already in v1 `wallets.csv` | **10** | Including `0xfe6e...` (`Kingyossi`), which appears in v1 `us-iran-ceasefire-2026-04-07` and v2 `inca-us-iran-strike-saturday-2025-06` |
| — Full 40-hex on **positive** cases, **NEW in v2** | **34** | `11` on `new_actor_case`, `5` on `v1_split_actor_case`, `18` enriching `existing_v1_actor_case` |
| — Prefixes on **positive** cases | **7** | Includes `0xc0a` (now also resolved to full `0xc0a00575...`), `0x88e6`, `0xeeb17` (2 rows), `0xAf6`, `0xec1f...d325`, `0x31a5...8ed9` |
| — Prefixes on **non-positive** cases | **0** | — |

## 6. Polymarket Market Mapping, 2-Source Event Times & Kalshi Public Market Data

- **Polymarket (`market_map_v2.csv`, `claim_positions_v2.csv`, `event_times_v2.csv`):** All **`25 / 25`** target positive Polymarket `actor_case`s (`18` new/v1-split + `7` existing v1 cases gaining new full wallets) are mapped (`422` rows, `415` unique `condition_id`s). Because `gamma-api.polymarket.com` did not resolve on the host DNS (`curl exit 6`), new markets were resolved via the public HuggingFace Polymarket metadata mirror (`SII-WANGZJ/Polymarket_data/markets.parquet`, never selecting `outcome_prices`), while shared v1 markets use `v1_gamma_release`. All `366` rows in `claim_positions_v2.csv` follow the A35.1 blind rule (mapped strictly from claim text + market question). All `25` rows in `event_times_v2.csv` carry at least two independent credible sources and <=15-word quotes under A62 conservative rules.
- **Kalshi Public Market Data (`kalshi_markets_v2.csv`, `kalshi_market_minutes_v2.parquet`):** All **`14 / 14`** Kalshi positive `actor_case`s were queried against `api.elections.kalshi.com/trade-api/v2/` with zero API keys and zero trader IDs: **`12` cases** matched `40` public/historical tickers (`174,844` public trades aggregated into **`48,677`** 1-minute UTC OHLCV bars across `35` tickers / `11` cases; `kalshi-teleprompter-2026` returned 5 March-2026 `KXTRUMPMENTION` tickers with 0 public trades). Unavailable historical series (`kalshi-kda-2026-0005` MN-02 primary) and unspecified source tickers (`kalshi-fake-pollster-trades-2026`) are logged explicitly in `kalshi_markets_v2.csv`.

## 7. Outside-List Coverage Comparison (`coverage_comparison.csv`)

Comparing the union of PMITC v1 (`66` cases) + v2 (`72` `actor_case`s; `111` distinct IDs) against reachable public lists yields **`53 / 60` (`88.3%`)** overall and **`53 / 55` (`96.4%`)** among in-scope specific prediction-market items (excluding out-of-scope `TOOL_NO_CASES`, `NOT_INSIDER_CONDUCT`, `SPORTS_BETTING`, and `AGGREGATE_ONLY`):

| Outside List | Total Items | In PMITC (v1+v2) | Excluded | Coverage | Reason Codes If Out |
|---|---:|---:|---:|---:|---|
| `ForesightFlow_FFIC_v1` | 8 | 8 | 0 | 100.0% | — |
| `GitHub_ESCFent` | 1 | 1 | 0 | 100.0% | — |
| `GitHub_Vedant29` | 5 | 5 | 0 | 100.0% | — |
| `GitHub_prophetwatch` | 1 | 0 | 1 | 0.0% | TOOL_NO_CASES |
| `GitHub_searadacunha` | 10 | 9 | 1 | 90.0% | NOT_INSIDER_CONDUCT |
| `GitHub_xpertknight` | 1 | 1 | 0 | 100.0% | — |
| `Inca_Digital_PDF` | 11 | 11 | 0 | 100.0% | — |
| `Kalshi_Regulatory_Notices` | 10 | 10 | 0 | 100.0% | — |
| `LawFirm_Reg_Roundups` | 11 | 7 | 4 | 63.6% | AGGREGATE_ONLY, NOT_INSIDER_CONDUCT, SNIPPET_ONLY, SPORTS_BETTING |
| `Polysights` | 2 | 1 | 1 | 50.0% | BLOCKED_CLIENT_SPA |

## 8. Blind-Check Kit (`blind_check_v2/`) & Verification Checks

- **Stratified 40-row kit (`seed = 192`):** Sampled from `74` eligible non-duplicate page-read new/v1-split claims, shuffled before assigning `V2-C01`..`V2-C40`. Grade distribution: `{'E1': 8, 'E2': 2, 'E4': 6, 'E5': 23, 'E6': 1}`; positivity split: `{'false': 14, 'true': 26}`.
- **Programmatic zero-leak verification:** All 10 checker columns in `form.csv` are strictly blank; `section` is uniformly `v2_claim`; `score_blind_check_v2.py --self-test` passed (`accuracy = 1.0000`, `extraction_error_rate = 0.0000`, `Cohen's kappa = 1.0000` on `evidence_grade`, `stance`, `platform`).
- **Final automated checks:** 0 privacy hash hits across all CSVs; 0 orphan FKs; 0 snippet claims > E6; 0 snippet-only `is_positive = true` rows; 0 wallet count mismatches; 0 trader IDs in Kalshi Parquet.

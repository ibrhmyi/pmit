# PMITC v2.0 Merge & Adjudication Report (`claude/pmitc-v2-merge`)

- **Model / Agent Harness:** Google DeepMind Antigravity (`model_id`: host-managed default; exact underlying model version string not exposed in runtime environment)
- **Thinking / Effort Level:** `1.00` (maximum thinking / effort level)
- **Date (UTC):** `2026-12-01`
- **Merged Branches:** `origin/claude/pmitc-v2-search` (`c60d133`, Searcher A) + `origin/claude/pmitc-v2-search-b` (`1f3545c`, Searcher B)
- **Adjudicator Role:** Former Searcher B; all rows involving a disputed value from B are flagged `self_adjudicated = true` and listed separately in Section 6 for owner review.

## 1. Counts Before and After Merge

| Table / Metric | Searcher A (`*_A.csv`) | Searcher B (`*_B.csv`) | Merged (`merged/*.csv`) | Notes |
|---|---:|---:|---:|---|
| Staging case rows / Merged `actor_cases` | 44 | 54 | **66** | 98 A+B rows mapped in `merge_match.csv` to 63 sweep `actor_case`s (+1 aggregate exclusion) + 3 Step-3 pending-read `actor_case`s = 66 |
| — Positive cases (`is_positive = true`) | 29 | 44 | **50** | Evaluated strictly by R1, R4, and R5 (`27` new or v1-split positives + `23` existing v1 positives) |
| — Non-positive / hard-negative cases | 10 (+5 `v1_link` blank) | 10 | **16** | Includes cleared whales/accounts, Nobel follower clusters, manipulation without MNPI/control, wash trading, and undecided sensor tampering |
| — `new_actor_case` (absent from v1) | 23 (`new_case`) | 30 (`new_case`) | **23** | Net new actor x event x venue units |
| — `v1_split_actor_case` (actor/venue split of v1) | — | — | **17** | 7 Kalshi candidates, 3 June-2025 Iran actors, 4 Nobel non-positive actors, 1 French whale, 1 Kalshi Nvidia venue split, 1 Google FOIA other-traders split |
| — `existing_v1_actor_case` (enriched v1 unit) | 20 (+1 `duplicate`) | 24 | **26** | Parallel CFTC/DOJ/Kalshi files collapsed onto single v1 actor units per R3 |
| Claims (`claims.csv`) | 53 | 111 | **177** | 53 A + 111 B (all unedited) + 13 new Step-3 `read_level = page` claims (`M-CL0001`..`M-CL0013`) |
| Wallets (`wallets.csv`) | 17 | 31 | **40** | Deduplicated across A, B, and Step 3 (`34` full 40-hex, `6` prefixes); nothing checked on chain |
| Aggregate disclosures (`aggregate_disclosures.csv`) | 16 | 21 | **36** | URL-deduplicated union + reclassified `solidus-multichain`; 5 A snippet aggregates resolved to `page` |
| Contradictions (`contradictions.csv`) | 7 | 5 | **14** | 7 A + 5 B + 2 Step-3 date/byline contradictions (`M-CX001`, `M-CX002`) |
| Match rows (`merge_match.csv`) | 44 | 54 | **98** | 97 mapped + 1 excluded (`solidus-multichain` -> `AGGREGATE_ONLY`) |
| Adjudication rows (`adjudication.csv`) | — | — | **46** | `44` `self_adjudicated = true`, `2` `false`, `5` `undecided` |
| Pending page reads (`needs_page_read.csv`) | 24 (+1 screen) | 33 | **42 pending** (58 total) | 16 A pending items opened and resolved in Step 3; 42 remain pending (9 A + 33 B) |

## 2. Sweep Overlap & Chapman Capture-Recapture Estimate (Lower Bound)

Per Step 4, overlap is computed strictly at the `actor_case` level using **fixed-matrix sweep-phase rows only** (`in_sweep_overlap = true`), excluding Merge Step 3 pending-read additions (`eurovision-2027-host-city-0xe9bc`, `polymarket-uma-discord-disputes-2025-07`, `openai-browser-2025-10`) and Searcher B's post-matrix `extra` rows (`B09` on Ethiopia wash trading — found by A in the matrix sweep so `A_only` in matrix overlap — and `B43` on `romania-2024`).

For sample sizes $n_A = a + m$ and $n_B = b + m$ with overlap $m = \text{both}$ and observed union $S = a + b + m$, the Chapman estimator is $\hat{N}_{\text{Chapman}} = \frac{(n_A+1)(n_B+1)}{m+1} - 1$ with Seber variance $\widehat{\text{Var}}(\hat{N}) = \frac{(n_A+1)(n_B+1)ab}{(m+1)^2(m+2)}$. Both the Chao (1987) log-transformed 95% CI (respecting the boundary $\hat{N} \ge S$) and the symmetric Wald 95% CI are reported:

| Universe (Sweep-Phase Only) | A-only ($a$) | B-only ($b$) | Both ($m$) | $n_A$ | $n_B$ | Observed ($S$) | Chapman $\hat{N}$ (Lower Bound) | SE | 95% CI (Log-Transformed) | 95% CI (Wald Truncated) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| All sweep `actor_case`s | 19 | 22 | 21 | 40 | 43 | 62 | **81.00** | 8.23 | `[70.43, 104.83]` | `[64.87, 97.13]` |
| Positive sweep `actor_case`s (`is_positive = true`) | 11 | 20 | 17 | 28 | 37 | 48 | **60.22** | 6.28 | `[52.74, 79.54]` | `[48.00, 72.52]` |
| New + v1-split sweep `actor_case`s (excl. existing v1) | 17 | 7 | 14 | 31 | 21 | 38 | **45.93** | 4.82 | `[40.64, 61.82]` | `[38.00, 55.39]` |
| New + v1-split positive sweep `actor_case`s | 10 | 6 | 10 | 20 | 16 | 26 | **31.45** | 3.84 | `[27.57, 44.92]` | `[26.00, 38.98]` |

### Why the Chapman Estimate Is a Lower Bound (Sources of Dependence)

1. **Shared query matrix and protocol (positive capture dependence):** Both searchers executed the exact same 215-query matrix (`search/queries_v2.csv`) with identical CFTC anchor releases (`9217-26`, `9237-26`, `9276-26`, `9289-26`, Advisory `9185-26`) and the same public Kalshi S3 notice bucket (`KDA-2026-0001`..`0011`), concentrating shared captures ($m$) on official US enforcement actions.
2. **Shared open-source seed repository:** Both searchers independently cloned `searadacunha/POLYMARKET-HOME-OF-THE-INSIDERS`, producing deterministic overlap on the Nobel Peace Prize 2025 secondary clusters and Ballon d'Or on-chain analysis.
3. **Asymmetric network/host access and derived queries:** Searcher A's container blocked `gamblingcommission.gov.uk`, `cryptobriefing.com`, `cnn.com`, `goal.com`, `si.com`, `thelines.com`, `frontofficesports.com`, `krdo.com`, `cryptoast.fr`, `dlnews.com`, and external GitHub API calls, whereas Searcher B reached several of those hosts directly; conversely, Searcher A ran derived query `A07-d1` across `acdatacollective.org` PDFs (yielding 9 A-unique election, war, and wash-trading cases). While asymmetric host blocks reduce $m$ locally, the strong positive dependence across shared official and crypto-press indexes dominates overall capture probability heterogeneity, making $\hat{N}_{\text{Chapman}}$ (`60.22` for all sweep positives; `31.45` for new/split sweep positives; `81.00` for all sweep cases) a **strict lower bound** on the true population of publicly documented cases.

## 3. Positives Breakdown (`N = 50` Total Positives; `27` New + v1-Split Positives)

### 3.1 By Evidence Grade (`case_grade`)

| `case_grade` | All Positives (`N = 50`) | Share of 50 | New + v1-Split Positives (`N = 27`) | Share of 27 |
|---|---:|---:|---:|---:|
| `E1` | 11 | 22.0% | 8 | 29.6% |
| `E2` | 3 | 6.0% | 0 | 0.0% |
| `E3` | 4 | 8.0% | 0 | 0.0% |
| `E4` | 6 | 12.0% | 0 | 0.0% |
| `E5` | 23 | 46.0% | 16 | 59.3% |
| `E6` | 3 | 6.0% | 3 | 11.1% |

### 3.2 By Venue (`venue`)

| `venue` | All Positives (`N = 50`) | Share of 50 | New + v1-Split Positives (`N = 27`) | Share of 27 |
|---|---:|---:|---:|---:|
| `polymarket` | 33 | 66.0% | 13 | 48.1% |
| `kalshi` | 14 | 28.0% | 11 | 40.7% |
| `uk_bookmakers` | 2 | 4.0% | 2 | 7.4% |
| `betfair` | 1 | 2.0% | 1 | 3.7% |

### 3.3 By Venue Tier (`venue_tier`)

| `venue_tier` | All Positives (`N = 50`) | Share of 50 | New + v1-Split Positives (`N = 27`) | Share of 27 |
|---|---:|---:|---:|---:|
| `crypto_prediction_market` | 33 | 66.0% | 13 | 48.1% |
| `regulated_event_contract` | 14 | 28.0% | 11 | 40.7% |
| `betting_exchange` | 3 | 6.0% | 3 | 11.1% |

### 3.4 By Event Type (`event_type`)

| `event_type` | All Positives (`N = 50`) | Share of 50 | New + v1-Split Positives (`N = 27`) | Share of 27 |
|---|---:|---:|---:|---:|
| `political_election` | 14 | 28.0% | 12 | 44.4% |
| `military_geopolitics` | 10 | 20.0% | 5 | 18.5% |
| `political_decision` | 9 | 18.0% | 5 | 18.5% |
| `corporate_disclosure` | 9 | 18.0% | 3 | 11.1% |
| `entertainment` | 4 | 8.0% | 2 | 7.4% |
| `award_leak` | 2 | 4.0% | 0 | 0.0% |
| `sports_adjacent` | 1 | 2.0% | 0 | 0.0% |
| `crypto_project` | 1 | 2.0% | 0 | 0.0% |

### 3.5 By Source Family (`source_family`)

| `source_family` | All Positives (`N = 50`) | Share of 50 | New + v1-Split Positives (`N = 27`) | Share of 27 |
|---|---:|---:|---:|---:|
| `onchain_analyst` | 14 | 28.0% | 5 | 18.5% |
| `investigative_press` | 11 | 22.0% | 5 | 18.5% |
| `watchdog_ngo` | 10 | 20.0% | 9 | 33.3% |
| `exchange_disciplinary` | 8 | 16.0% | 7 | 25.9% |
| `regulator_prosecutor` | 7 | 14.0% | 1 | 3.7% |

- **Largest `source_family` share (all 50 positives):** `onchain_analyst` with **`14 / 50` (`28.0%`)**, followed by `investigative_press` (`11 / 50`, `22.0%`), `watchdog_ngo` (`10 / 50`, `20.0%`), `exchange_disciplinary` (`8 / 50`, `16.0%`), and `regulator_prosecutor` (`7 / 50`, `14.0%`).
- **Largest `source_family` share (27 new + v1-split positives):** `watchdog_ngo` with **`9 / 27` (`33.3%`)** (`ACDC` `8` + `Public Citizen` `1`), followed by `exchange_disciplinary` (`7 / 27`, `25.9%`), `investigative_press` (`6 / 27`, `22.2%`), `onchain_analyst` (`5 / 27`, `18.5%`), and `regulator_prosecutor` (`1 / 27`, `3.7%`).
- **Largest single primary source organization:** `Kalshi Exchange` (`8 / 50` = `16.0%`, tied with `ACDC` at `8 / 50` = `16.0%`; among the 27 new/split positives, `ACDC` leads at `7 / 27` = `25.9%`, well below any single-source dominance).

## 4. Complete Inventory of Positive `actor_case`s and Wallet Status (`N = 50`)

Summary across 50 positives: `full_wallet` (in v2) = **9**, `full_wallet_v1_plus_v2_prefix` = **1**, `full_wallet_v1` = **5** (**15 / 50 = 30.0%** with at least one full 40-hex address across v1+v2), `prefix_only` = **3** (`6.0%`), `no_wallet` = **32** (`64.0%`, including all 14 Kalshi KYC cases and 3 UK/Betfair cases).

| # | `actor_case_id` | `dedupe_v1` | Venue | Grade | Conduct | `wallet_status` | v2 Full | v2 Prefix | v1 Wallets | `found_by` |
|---:|---|---|---|---|---|---|---:|---:|---:|---|
| 1 | `kalshi-kda-2026-0002` | `v1_split_actor_case` | `kalshi` | `E1` | `outcome_control` | `no_wallet` | 0 | 0 | 0 | `both` |
| 2 | `kalshi-kda-2026-0004` | `v1_split_actor_case` | `kalshi` | `E1` | `outcome_control` | `no_wallet` | 0 | 0 | 0 | `both` |
| 3 | `kalshi-kda-2026-0005` | `v1_split_actor_case` | `kalshi` | `E1` | `outcome_control` | `no_wallet` | 0 | 0 | 0 | `both` |
| 4 | `kalshi-kda-2026-0007` | `v1_split_actor_case` | `kalshi` | `E1` | `outcome_control` | `no_wallet` | 0 | 0 | 0 | `both` |
| 5 | `kalshi-kda-2026-0008` | `v1_split_actor_case` | `kalshi` | `E1` | `outcome_control` | `no_wallet` | 0 | 0 | 0 | `both` |
| 6 | `kalshi-kda-2026-0009` | `v1_split_actor_case` | `kalshi` | `E1` | `outcome_control` | `no_wallet` | 0 | 0 | 0 | `both` |
| 7 | `kalshi-ke-2026-0003` | `v1_split_actor_case` | `kalshi` | `E1` | `outcome_control` | `no_wallet` | 0 | 0 | 0 | `both` |
| 8 | `kalshi-mrbeast-2025` | `existing_v1_actor_case` | `kalshi` | `E1` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `both` |
| 9 | `kalshi-sotu-attendance` | `existing_v1_actor_case` | `kalshi` | `E1` | `outcome_control` | `no_wallet` | 0 | 0 | 0 | `both` |
| 10 | `kalshi-teleprompter-2026` | `existing_v1_actor_case` | `kalshi` | `E1` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `both` |
| 11 | `uk-ge2024-election-date-prosecution` | `new_actor_case` | `uk_bookmakers` | `E1` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `both` |
| 12 | `google-yis-2025` | `existing_v1_actor_case` | `polymarket` | `E2` | `insider_mnpi` | `full_wallet_v1_plus_v2_prefix` | 0 | 1 | 1 | `both` |
| 13 | `israel-rising-lion-2025-06` | `existing_v1_actor_case` | `polymarket` | `E2` | `insider_mnpi` | `full_wallet` | 5 | 0 | 1 | `B_only` |
| 14 | `maduro-2026-01` | `existing_v1_actor_case` | `polymarket` | `E2` | `insider_mnpi` | `full_wallet` | 1 | 1 | 12 | `both` |
| 15 | `israel-election-2026-10` | `existing_v1_actor_case` | `polymarket` | `E3` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `B_only` |
| 16 | `nobel-peace-2025` | `existing_v1_actor_case` | `polymarket` | `E3` | `insider_mnpi` | `full_wallet` | 1 | 0 | 16 | `A_only` |
| 17 | `openai-gpt52-2025-12` | `existing_v1_actor_case` | `polymarket` | `E3` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `B_only` |
| 18 | `us-iran-ceasefire-2026-04-07` | `existing_v1_actor_case` | `polymarket` | `E3` | `insider_mnpi` | `full_wallet_v1` | 0 | 0 | 4 | `B_only` |
| 19 | `ballon-dor-2026` | `existing_v1_actor_case` | `polymarket` | `E4` | `insider_mnpi` | `full_wallet` | 2 | 0 | 11 | `both` |
| 20 | `biden-pardons` | `existing_v1_actor_case` | `polymarket` | `E4` | `insider_mnpi` | `full_wallet` | 3 | 0 | 2 | `B_only` |
| 21 | `bubblemaps-military-cluster` | `existing_v1_actor_case` | `polymarket` | `E4` | `insider_mnpi` | `full_wallet` | 9 | 0 | 2 | `B_only` |
| 22 | `kpmg-earnings-2025-26` | `existing_v1_actor_case` | `polymarket` | `E4` | `insider_mnpi` | `full_wallet_v1` | 0 | 0 | 22 | `B_only` |
| 23 | `world-cup-2026-06` | `existing_v1_actor_case` | `polymarket` | `E4` | `insider_mnpi` | `full_wallet_v1` | 0 | 0 | 3 | `B_only` |
| 24 | `zachxbt-axiom-2026-02` | `existing_v1_actor_case` | `polymarket` | `E4` | `insider_mnpi` | `full_wallet` | 1 | 0 | 10 | `B_only` |
| 25 | `betfair-uk-ge2024-surge` | `new_actor_case` | `betfair` | `E5` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `B_only` |
| 26 | `kalshi-fake-pollster-trades-2026` | `new_actor_case` | `kalshi` | `E5` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `A_only` |
| 27 | `kalshi-maine-senate-dropout-2026-07` | `new_actor_case` | `kalshi` | `E5` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `A_only` |
| 28 | `kalshi-wh-press-sec-2026-10` | `new_actor_case` | `kalshi` | `E5` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `both` |
| 29 | `nvidia-ceo-return-kalshi-2026-11` | `v1_split_actor_case` | `kalshi` | `E5` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `B_only` |
| 30 | `beast-games-s2-0xa1f3` | `new_actor_case` | `polymarket` | `E5` | `insider_mnpi` | `full_wallet` | 1 | 0 | 0 | `both` |
| 31 | `cftc-foia-google-yis-other-traders-2026-07` | `v1_split_actor_case` | `polymarket` | `E5` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `B_only` |
| 32 | `eurovision-2027-host-city-0xe9bc` | `new_actor_case` | `polymarket` | `E5` | `insider_mnpi` | `full_wallet` | 1 | 0 | 0 | `merge_step3` |
| 33 | `iran-strike-2024-10` | `existing_v1_actor_case` | `polymarket` | `E5` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `B_only` |
| 34 | `iran-strike-2025-06-0xc0a` | `v1_split_actor_case` | `polymarket` | `E5` | `insider_mnpi` | `prefix_only` | 0 | 2 | 0 | `A_only` |
| 35 | `iran-strike-2025-06-0xoracle` | `v1_split_actor_case` | `polymarket` | `E5` | `insider_mnpi` | `prefix_only` | 0 | 2 | 0 | `A_only` |
| 36 | `iran-strike-2025-06-skoobidoobnj` | `v1_split_actor_case` | `polymarket` | `E5` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `A_only` |
| 37 | `ky04-poll-2026-05-wallet-a` | `new_actor_case` | `polymarket` | `E5` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `A_only` |
| 38 | `ky04-poll-2026-05-wallet-b` | `new_actor_case` | `polymarket` | `E5` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `A_only` |
| 39 | `mstr-btc-sale` | `existing_v1_actor_case` | `polymarket` | `E5` | `insider_mnpi` | `full_wallet_v1` | 0 | 0 | 1 | `B_only` |
| 40 | `nvidia-ceo-return-2026-11` | `existing_v1_actor_case` | `polymarket` | `E5` | `insider_mnpi` | `prefix_only` | 0 | 1 | 0 | `B_only` |
| 41 | `nyt-siena-polls-2026` | `existing_v1_actor_case` | `polymarket` | `E5` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `both` |
| 42 | `openai-browser-2025-10` | `existing_v1_actor_case` | `polymarket` | `E5` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `merge_step3` |
| 43 | `polymarket-journalist-pressure-2026-03` | `new_actor_case` | `polymarket` | `E5` | `resolution_tampering` | `no_wallet` | 0 | 0 | 0 | `A_only` |
| 44 | `portugal-presidential-2026-surge` | `new_actor_case` | `polymarket` | `E5` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `A_only` |
| 45 | `tariff-decisions-2026` | `existing_v1_actor_case` | `polymarket` | `E5` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `B_only` |
| 46 | `taylor-swift-engagement` | `existing_v1_actor_case` | `polymarket` | `E5` | `insider_mnpi` | `full_wallet_v1` | 0 | 0 | 1 | `B_only` |
| 47 | `uk-chancellor-appointment-2026-07` | `new_actor_case` | `uk_bookmakers` | `E5` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `A_only` |
| 48 | `inca-biden-dropout-2024-07` | `new_actor_case` | `polymarket` | `E6` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `B_only` |
| 49 | `inca-dior-director-2025` | `new_actor_case` | `polymarket` | `E6` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `B_only` |
| 50 | `inca-thailand-cambodia-2025-07` | `new_actor_case` | `polymarket` | `E6` | `insider_mnpi` | `no_wallet` | 0 | 0 | 0 | `B_only` |

## 5. Non-Positive and Hard-Negative `actor_case`s (`N = 16`)

| # | `actor_case_id` | `dedupe_v1` | Venue | Grade | `conduct_type` | `wallet_status` | Basis |
|---:|---|---|---|---|---|---|---|
| 1 | `kalshi-kda-2026-0010` | `new_actor_case` | `kalshi` | `E1` | `wash_or_self_trading` | `no_wallet` | Non-positive per R5; $14,472.65 disgorgement + $7,342 fine |
| 2 | `nobel-2025-buyer-d-component` | `v1_split_actor_case` | `polymarket` | `E4` | `unclear` | `full_wallet` | Adjudicated non-positive under R1 (common control beyond A-B-C is hypothesis only) |
| 3 | `nobel-2025-dormant-reactivated` | `v1_split_actor_case` | `polymarket` | `E4` | `unclear` | `full_wallet` | Adjudicated non-positive under R1 (bought 6 hours into visible move via generic bridge solver) |
| 4 | `nobel-2025-group-abc` | `v1_split_actor_case` | `polymarket` | `E4` | `unclear` | `full_wallet` | Adjudicated non-positive under R1 (context/neutral claims only; fresh wallets split from established trader C) |
| 5 | `nobel-2025-no-then-yes-buyer` | `v1_split_actor_case` | `polymarket` | `E4` | `unclear` | `full_wallet` | Cleared hard negative (bought $20,458 No on winner before buying Yes) |
| 6 | `coinbase-earnings-mentions` | `existing_v1_actor_case` | `polymarket` | `E5` | `manipulation` | `no_wallet` | Non-positive under R4: speaker stated reading words was spontaneous and he did not trade |
| 7 | `dublin-byelection-wash-2026-05` | `new_actor_case` | `polymarket` | `E5` | `wash_or_self_trading` | `no_wallet` | Non-positive wash/self-trading (>93% zero-profit paired volume) |
| 8 | `ethiopia-election-wash-2026` | `new_actor_case` | `polymarket` | `E5` | `wash_or_self_trading` | `no_wallet` | Non-positive wash trading; >38,000 paired cycles; Polymarket blocked accounts |
| 9 | `french-whale-2024` | `v1_split_actor_case` | `polymarket` | `E5` | `unclear` | `no_wallet` | Cleared hard negative (handles Fredi9999, Theo4, PrincessCaro, Michie; $28M-$30M conviction bets) |
| 10 | `kalshi-spotify-artificial-streams` | `new_actor_case` | `kalshi` | `E5` | `resolution_tampering` | `no_wallet` | Non-positive under R4 because source does not state stream buyers traded the Kalshi contracts |
| 11 | `paris-cdg-sensor-2026-04-06` | `new_actor_case` | `polymarket` | `E5` | `resolution_tampering` | `no_wallet` | Adjudication positive=undecided under R4 (tamperer-trader identity unproven); kept is_positive=false under R1 |
| 12 | `paris-cdg-sensor-2026-04-15` | `new_actor_case` | `polymarket` | `E5` | `resolution_tampering` | `no_wallet` | Adjudication positive=undecided under R4 (tamperer-trader identity unproven); kept is_positive=false under R1 |
| 13 | `polymarket-nfl-mvp-whale` | `new_actor_case` | `polymarket` | `E5` | `unclear` | `no_wallet` | Upgraded E6 -> E5 in Step 3; non-positive under R1 (stance=context; article leaves hunch vs leak open) |
| 14 | `polymarket-uma-discord-disputes-2025-07` | `new_actor_case` | `polymarket` | `E5` | `oracle_resolution` | `no_wallet` | Resolved in Step 3 from A's pending DL News screen row; non-positive (oracle_resolution) |
| 15 | `romania-2024` | `existing_v1_actor_case` | `polymarket` | `E5` | `wash_or_self_trading` | `no_wallet` | Non-positive (wash_or_self_trading up to 99.6% weekly volume) |
| 16 | `spotify-wrapped-2025` | `existing_v1_actor_case` | `polymarket` | `E5` | `public_data_leak` | `full_wallet_v1` | Non-positive (public_data_leak) |

## 6. Self-Adjudicated Disagreements (`self_adjudicated = true`, `N = 44`)

Because the merge adjudicator also served as Searcher B, every disagreement where a disputed value originated from B is listed separately below with its governing rule (`R1`–`R5` / `P2`) and verbatim `<=15`-word source quote (`5` rows where R1–R5 do not settle two competing figures or tamperer-trader identity are marked `undecided`):

| ID | `actor_case_id` | Field | Searcher A | Searcher B | Decision | Rule | Verbatim Quote (`<=15` words) |
|---|---|---|---|---|---|---|---|
| `ADJ-001` | `nobel-2025-group-abc;nobel-2025-buyer-d-component` | `unit` | 2 actor_cases (group-abc; buyer-d-component) | 1 combined case (7 accounts) | **2 actor_cases (nobel-2025-group-abc; nobel-2025-buyer-d-component)** | `R3` | "Common control beyond A, B and C: hypothesis only." |
| `ADJ-002` | `nobel-2025-group-abc` | `positive` | false (stance=context) | true (stance=neutral) | **false** | `R1` | "Common control of A, B and C: strongly supported ... Private information: not shown" |
| `ADJ-003` | `nobel-2025-group-abc` | `conduct_type` | unclear | insider_mnpi | **unclear** | `R1` | "Private information: not shown" |
| `ADJ-004` | `nobel-2025-buyer-d-component` | `positive` | false (stance=context) | true (stance=neutral) | **false** | `R1` | "Fact for the transfers. Common control beyond A, B and C: hypothesis only." |
| `ADJ-005` | `nobel-2025-buyer-d-component` | `conduct_type` | unclear | insider_mnpi | **unclear** | `R1` | "Small transfers months apart between established traders also fit people who know each other" |
| `ADJ-006` | `nobel-2025-buyer-d-component` | `amount` | 201573 (Buyer D stake) | 291894 (7-account component stake) | **201573** | `R3` | "The seven accounts bought 291,894 USD ... D alone: 201,573 USD, 259,262 shares" |
| `ADJ-007` | `nobel-2025-dormant-reactivated` | `positive` | false (stance=context) | true (stance=neutral) | **false** | `R1` | "A follower of the visible move, six hours after it began" |
| `ADJ-008` | `nobel-2025-dormant-reactivated` | `conduct_type` | unclear | insider_mnpi | **unclear** | `R1` | "its origin is unknown and it links this account to nobody" |
| `ADJ-009` | `nobel-2025-dormant-reactivated` | `amount` | 24308 (stake) | 35657.16 (payout) | **24308** | `R2` | "24,308 USD bought between 04:45 and 05:28 UTC ... 35,657.16 USDC withdrawn" |
| `ADJ-010` | `beast-games-s2-0xa1f3` | `grade` | E5 | E4 | **E5** | `R2` | "participated in only three Beast Games sub-markets ... total profit of $3,237" |
| `ADJ-011` | `beast-games-s2-0xa1f3` | `unit` | 1 named wallet (147/16 screen in aggregate) | 16 exclusive wallets | **1 actor_case (n_actors=1; screen counts in aggregate)** | `R3` | "Among these 16 addresses, the most suspicious one, named" |
| `ADJ-012` | `beast-games-s2-0xa1f3` | `dates` | 2026-02-25 | 2026-01 | **2026-02-25** | `R2` | "The season finale, aired on February 25, revealed the ultimate champion" |
| `ADJ-013` | `inca-thailand-cambodia-2025-07` | `grade` | not case (A-AGG12 E6 screen) | E5 | **E6** | `R2` | "None has been investigated ... an alert is not evidence about the account" |
| `ADJ-014` | `kalshi-sotu-attendance` | `unit` | 2 file rows sharing 1 key | 2 rows (b-cftc-sotu-2026 + kalshi-sotu-attendance) | **1 actor_case (kalshi-sotu-attendance)** | `R3` | "offered a market on whether Respondent would attend the 2026 State of the Union" |
| `ADJ-015` | `kalshi-sotu-attendance` | `conduct_type` | manipulation (positive via v1) | manipulation | **outcome_control** | `R4` | "violated Section 6(c)(1) of the Act ... and Commission Regulation 180.1(a)(1), (3)" |
| `ADJ-016` | `kalshi-sotu-attendance` | `positive` | false on v2 rows (true in v1) | false | **true** | `R1;R4` | "traded in an event contract where he could influence the outcome" |
| `ADJ-017` | `kalshi-sotu-attendance` | `amount` | 17569.98 (CFTC) / 17839.57 (Kalshi) | blank on case row | **undecided** | `R2` | "disgorge profits related to his unlawful trading totaling ... ($17,569.98)" |
| `ADJ-018` | `kalshi-sotu-attendance` | `dates` | 2026-02-02/2026-02-25 vs 2026-02-12/2026-02-25 | 2026-02-25 | **undecided** | `R2` | "between February 12, 2026 and February 25, 2026 ("Relevant Period")" |
| `ADJ-019` | `biden-pardons;bubblemaps-military-cluster` | `unit` | aggregate snippet (A-AGG10) | 2 new_case rows (B13 pardons, B14 Iran) | **claims on existing v1 actor_cases (biden-pardons; bubblemaps-military-cluster)** | `R3` | "documents obtained by WIRED did not specify which trades were under suspicion" |
| `ADJ-020` | `cftc-foia-google-yis-other-traders-2026-07` | `unit` | aggregate snippet (A-AGG10) | 1 new_case row (B15) | **1 v1_split_actor_case (cftc-foia-google-yis-other-traders-2026-07)** | `R3` | "additional individuals who may have engaged in insider trading ... separate from" |
| `ADJ-021` | `cftc-foia-google-yis-other-traders-2026-07` | `grade` | E6 (snippet A-AGG10) | E5 (via secondary press) | **E5** | `R2` | "documents obtained by WIRED through a Freedom of Information Act request" |
| `ADJ-022` | `uk-ge2024-election-date-prosecution` | `unit` | 1 snippet case + A-AGG09 | 2 UKGC case rows (charges + sentencing) | **1 actor_case (uk-ge2024-election-date-prosecution, n_actors=15)** | `R3` | "The Gambling Commission has charged 15 people with offences under the Gambling Act" |
| `ADJ-023` | `uk-ge2024-election-date-prosecution` | `grade` | E6 | E1 | **E1** | `R2` | "Three people have been sentenced for offences of cheating relating to bets" |
| `ADJ-024` | `betfair-uk-ge2024-surge` | `venue` | combined uk_bookmakers;betfair_exchange | separate betfair exchange case (B12) | **separate actor_case on venue=betfair** | `R3` | "a sudden flood of bets on a July election was placed ... on Betfair" |
| `ADJ-025` | `french-whale-2024` | `unit` | claim on v1 election-2024 | new_case (b-french-whale-2024) | **1 v1_split_actor_case (french-whale-2024)** | `R3` | "four separate accounts — Fredi9999, Theo4, PrincessCaro and Michie — belong to the trader" |
| `ADJ-026` | `french-whale-2024` | `conduct_type` | manipulation (cleared claim) | unclear (cleared case) | **unclear** | `R1;R4` | "found no evidence of market manipulation during the investigation" |
| `ADJ-027` | `french-whale-2024` | `amount` | 28000000 | 30000000 | **undecided** | `R2` | "whale responsible for $28 million in pro-Trump trading positions" |
| `ADJ-028` | `paris-cdg-sensor-2026-04-06;paris-cdg-sensor-2026-04-15` | `unit` | 2 actor_cases (04-06 and 04-15) | 1 combined case | **2 actor_cases (paris-cdg-sensor-2026-04-06; paris-cdg-sensor-2026-04-15)** | `R3` | "The April 6 account had been created just two days before" |
| `ADJ-029` | `paris-cdg-sensor-2026-04-06` | `conduct_type` | oracle_resolution | manipulation | **resolution_tampering** | `P2;R4` | "complaint for "interference with the operation of an automated data processing system"" |
| `ADJ-030` | `paris-cdg-sensor-2026-04-15` | `conduct_type` | oracle_resolution | manipulation (combined) | **resolution_tampering** | `P2;R4` | "120, 20x larger, at 0.6% odds — placed minutes before the anomaly" |
| `ADJ-031` | `paris-cdg-sensor-2026-04-06;paris-cdg-sensor-2026-04-15` | `positive` | false | false | **undecided** | `R4` | "suspects to be a betting scam ... The exact cause has yet to be confirmed" |
| `ADJ-032` | `paris-cdg-sensor-2026-04-06` | `amount` | 16000 (Cointelegraph) / 14000 (Decrypt) | 34000 (combined 14000+20000 CNN) | **undecided** | `R2` | "A Polymarket user then won $14,000 for placing a successful bet" |
| `ADJ-033` | `kalshi-kda-2026-0002;kalshi-ke-2026-0003;kalshi-kda-2026-0004;kalshi-kda-2026-0005;kalshi-kda-2026-0007;kalshi-kda-2026-0008;kalshi-kda-2026-0009` | `unit` | 7 new_claim_existing_case rows on v1 | 7 new_case rows | **7 v1_split_actor_case rows** | `R3` | "qualified as a direct decision maker for the contract and had direct influence" |
| `ADJ-034` | `kalshi-ke-2026-0003` | `amount` | 6229.30 | blank | **6229.30** | `R2` | "suspending Member ... for a period of 5 years and imposed a penalty of $6,229.30" |
| `ADJ-035` | `kalshi-kda-2026-0004;kalshi-kda-2026-0005;kalshi-kda-2026-0007;kalshi-kda-2026-0008;kalshi-kda-2026-0009` | `dates` | blank (trade date unstated) | 2026-01 / 2026-05 (estimated) | **blank** | `R2` | "purchased less than $100 worth of contracts related to his own candidacy" |
| `ADJ-036` | `kalshi-kda-2026-0010` | `unit` | excluded (NOT_INSIDER_CONDUCT) | new_case (is_positive=false) | **kept as non-positive actor_case (is_positive=false)** | `R5` | "improperly accessed another user's account and (ii) engaged in prohibited trading activity" |
| `ADJ-037` | `kalshi-mrbeast-2025` | `amount` | 5397.58 (profit/disgorgement) | 20397.58 (total sanction) | **5397.58** | `R2` | "forfeiture of all illicit gains amounting to $5,397.58, plus a $15,000 punitive fine" |
| `ADJ-038` | `kalshi-teleprompter-2026` | `amount` | 107539.02 (profit/disgorgement) | 172539.02 (total sanction) | **107539.02** | `R2` | "disgorgement of $107,539.02 and a $65,000 civil monetary penalty" |
| `ADJ-039` | `kalshi-teleprompter-2026` | `dates` | 2025-12/2026-03 | 2026-03 (2026-02 on release claim) | **2025-12/2026-03** | `R2` | "between December 2025 and March 2026 ("Relevant Period")" |
| `ADJ-040` | `maduro-2026-01` | `amount` | 404000 (CFTC) / 409881 (DOJ) | 409881 (DOJ) / 404000 (CFTC) | **409881** | `R3` | "more than $400,000 in illegal profits" |
| `ADJ-041` | `kalshi-wh-press-sec-2026-10` | `grade` | E6 (snippet) | E5 (page read) | **E5** | `R2` | "Kalshi is scrutinizing a handful of small bets that correctly predicted" |
| `ADJ-042` | `kalshi-wh-press-sec-2026-10` | `amount` | 173 (stake) | 9608 (payout) | **9608** | `R2` | "three trades were all under $100, and one was for a mere $19" |
| `ADJ-043` | `ballon-dor-2026` | `grade` | E6 (snippet) | E4 (on-chain + press) | **E4** | `R2` | "12 comptes suspects ont misé 264 000 dollars pour empocher près de 200 000" |
| `ADJ-044` | `ethiopia-election-wash-2026` | `amount` | blank on case row (284000000 on claim) | 284000000 (volume) | **284000000** | `R2` | "$284M traded on losing candidates exclusively between pairs of accounts" |

*(The remaining `2` rows in `adjudication.csv` — `ADJ-045` on `polymarket-journalist-pressure-2026-03` and `ADJ-046` on `kalshi-spotify-artificial-streams` — are `self_adjudicated = false` reclassifications of A-only rows from `oracle_resolution` to `resolution_tampering` under Searcher A's Proposal 2 and R4.)*

## 7. Remaining Pending Page Reads (`N = 42` of `58` Combined Queue Rows)

In Step 3, 16 pending rows from Searcher A's queue opened cleanly via direct `curl` or `git clone` without bypassing any bot gate, paywall, or login (`uk-ge2024-election-date-prosecution`, `uk-chancellor-appointment-2026-07`, `eurovision-2027-host-city-0xe9bc`, `JohnGarrisonDev/prophetwatch`, `maduro-2026-01` receipts repo, `polymarket-nfl-mvp-whale`, `kalshi-wh-press-sec-2026-10`, `openai-browser-2025-10`, `ballon-dor-2026` Cryptoast, `frontofficesports.com` KDA roundup, `polymarket-uma-discord-disputes-2025-07`, plus 5 aggregate disclosures), along with WIRED's FOIA article (`M-CL0011`..`M-CL0013`). The 42 remaining blocked/unlocated rows are preserved below:

| `npr_id` | Origin | Claim / Agg ID | `actor_case_id` / Key | Host | Reason |
|---|---|---|---|---|---|
| `NPR-006` | `A` | `` | `` | `www.casino.org` | `curl_exit_6_dns_failure` |
| `NPR-011` | `A` | `A-CL0051` | `kalshi-spotify-artificial-streams` | `defirate.com` | `primary_source_not_located_beyond_read_review` |
| `NPR-012` | `A` | `` | `` | `malaysia.news.yahoo.com` | `http_429_rate_limited` |
| `NPR-013` | `A` | `` | `A-AGG16` | `news.bloomberglaw.com` | `paywall_login_required` |
| `NPR-019` | `A` | `` | `A-AGG04` | `news.kalshi.com` | `http_403_cloudflare_challenge` |
| `NPR-020` | `A` | `` | `A-AGG05` | `skbi.smu.edu.sg` | `http_404_broken_cms_token_url` |
| `NPR-022` | `A` | `` | `A-AGG08` | `www.schiff.senate.gov` | `http_403` |
| `NPR-024` | `A` | `` | `A-AGG10` | `cryptobriefing.com` | `http_403_cloudflare_challenge` |
| `NPR-025` | `A_screen` | `` | `maduro-2026-01` | `www.washingtonexaminer.com` | `http_403_cloudflare_challenge` |
| `NPR-026` | `B` | `B-CL0010` | `google-yis-2025` | `docs.justia.com` | `http_403` |
| `NPR-027` | `B` | `B-CL0022` | `maduro-2026-01` | `www.justice.gov` | `bot_or_access_gate:bm-verify` |
| `NPR-028` | `B` | `B-CL0039` | `kalshi-wh-press-sec-2026-10` | `www.investing.com` | `http_403` |
| `NPR-029` | `B` | `B-CL0040` | `kalshi-wh-press-sec-2026-10` | `thedefiant.io` | `http_403` |
| `NPR-030` | `B` | `B-CL0041` | `kalshi-wh-press-sec-2026-10` | `medium.com` | `http_403` |
| `NPR-031` | `B` | `B-CL0051` | `uk-ge2024-election-date-prosecution` | `www.jurist.org` | `http_403` |
| `NPR-032` | `B` | `B-CL0055` | `uk-ge2024-election-date-prosecution` | `www.itv.com` | `curl_exit_92` |
| `NPR-033` | `B` | `B-CL0057` | `betfair-uk-ge2024-surge` | `www.thenational.scot` | `http_403` |
| `NPR-034` | `B` | `B-CL0061` | `bubblemaps-military-cluster` | `www.ccn.com` | `http_403` |
| `NPR-035` | `B` | `B-CL0065` | `beast-games-s2-0xa1f3` | `www.morningbrew.com` | `http_403` |
| `NPR-036` | `B` | `B-CL0067` | `inca-thailand-cambodia-2025-07` | `app.beehiiv.com` | `http_403` |
| `NPR-037` | `B` | `B-CL0068` | `inca-biden-dropout-2024-07` | `app.beehiiv.com` | `http_403` |
| `NPR-038` | `B` | `B-CL0069` | `inca-dior-director-2025` | `app.beehiiv.com` | `http_403` |
| `NPR-039` | `B` | `B-CL0070` | `israel-rising-lion-2025-06` | `www.gov.il` | `http_403` |
| `NPR-040` | `B` | `B-CL0071` | `israel-rising-lion-2025-06` | `www.timesofisrael.com` | `http_403` |
| `NPR-041` | `B` | `B-CL0072` | `israel-rising-lion-2025-06` | `www.kan.org.il` | `http_403` |
| `NPR-042` | `B` | `B-CL0073` | `israel-rising-lion-2025-06` | `www.kan.org.il` | `http_403` |
| `NPR-043` | `B` | `B-CL0086` | `nvidia-ceo-return-2026-11` | `www.benzinga.com` | `http_403` |
| `NPR-044` | `B` | `B-CL0089` | `zachxbt-axiom-2026-02` | `www.binance.com` | `http_202` |
| `NPR-045` | `B` | `B-CL0090` | `zachxbt-axiom-2026-02` | `medium.com` | `http_403` |
| `NPR-046` | `B` | `B-CL0098` | `taylor-swift-engagement` | `beincrypto.com` | `http_403` |
| `NPR-047` | `B` | `B-CL0099` | `taylor-swift-engagement` | `www.benzinga.com` | `http_403` |
| `NPR-048` | `B` | `B-CL0102` | `kpmg-earnings-2025-26` | `www.casino.org` | `curl_exit_6` |
| `NPR-049` | `B` | `B-CL0105` | `us-iran-ceasefire-2026-04-07` | `www.blumenthal.senate.gov` | `http_403` |
| `NPR-050` | `B` | `B-CL0106` | `us-iran-ceasefire-2026-04-07` | `time.com` | `http_406` |
| `NPR-051` | `B` | `B-CL0109` | `mstr-btc-sale` | `www.theblock.co` | `http_403` |
| `NPR-052` | `B` | `B-CL0110` | `tariff-decisions-2026` | `fortune.com` | `http_403` |
| `NPR-053` | `B` | `B-CL0111` | `solidus-multichain` | `www.businesswire.com` | `http_403` |
| `NPR-054` | `B` | `B-AGG005` | `b-agg-kalshi-q3-2026` | `news.kalshi.com` | `http_403` |
| `NPR-055` | `B` | `B-AGG013` | `b-agg-house-oversight-2026-09` | `thedefiant.io` | `http_403` |
| `NPR-056` | `B` | `B-AGG014` | `b-agg-senate-banking-2026-10` | `www.banking.senate.gov` | `http_403` |
| `NPR-057` | `B` | `B-AGG017` | `b-agg-columbia-wash-trading-2025` | `fortune.com` | `http_403` |
| `NPR-058` | `B` | `B-AGG019` | `b-agg-chaos-inca-wash-2024` | `fortune.com` | `http_403` |


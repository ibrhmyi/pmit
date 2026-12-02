# PMITC v2.0 Search Report — Searcher B

**Date:** 2026-11-30  
**Branch:** `claude/pmitc-v2-search-b` (branched from pre-search commit `b314059` before any query ran; zero reads from Searcher A outputs)  
**Freeze Window:** `2020-01-01` to `2026-11-30` (`intake_after_freeze_B.csv`: 0 rows)

---

## 1. Access-Test Results (`search/access_test_B.csv`)

Before running any search query, 17 representative URLs were tested via plain `curl` (`curl_default`, no bot-protection, paywall, login, or DNS workarounds):

| Category / Host | URL Tested | HTTP | Opens (`page`) | Block / Note |
|---|---|---:|---|---|
| `cftc.gov` (`required_step0`) | https://www.cftc.gov/PressRoom/PressReleases/9217-26 | `200` | **yes** | `none` |
| `cftc.gov` (`required_step0`) | https://www.cftc.gov/PressRoom/PressReleases/9276-26 | `200` | **yes** | `none` |
| `justice.gov` (`required_step0`) | https://www.justice.gov/opa/pr/us-soldier-charged-using-classified-information-profit-prediction-market-bets | `200` | **yes** | `none` |
| `justice.gov` (`required_step0`) | https://www.justice.gov/usao-sdny/pr/google-employee-charged-insider-trading | `200` | **no** | `akamai_bm_verify_challenge` |
| `courtlistener.com` (`required_step0`) | https://www.courtlistener.com/docket/69904895/commodity-futures-trading-commission-v-kalshiex-llc/ | `403` | **no** | `cloudfront_403_block` |
| `courtlistener.com` (`required_step0`) | https://www.courtlistener.com/?q=26-cv-3369&type=r | `403` | **no** | `cloudfront_403_block` |
| `news.kalshi.com` (`required_step0`) | https://news.kalshi.com/p/kalshi-trading-violation-enforcement-cases | `403` | **no** | `cloudflare_bot_challenge` |
| `x.com` (`required_step0`) | https://x.com/Polymarket/status/2047437923348357146 | `200` | **no** | `x_login_shell_truncated_og_meta` |
| `theblock.co` (`required_step0`) | https://www.theblock.co/post/391650/fresh-accounts-netted-1-million-on-polymarket-hours-before-us-airstrikes-on-iran-bubblemaps | `403` | **no** | `cloudflare_bot_challenge` |
| `kalshi-public-docs.s3.amazonaws.com` (`ancillary_official`) | https://kalshi-public-docs.s3.amazonaws.com/?list-type=2&prefix=regulatory/ | `200` | **yes** | `none` |
| `sec.gov` (`ancillary_official`) | https://www.sec.gov/enforcement-litigation/litigation-releases | `403` | **no** | `sec_ua_or_rate_block_403` |
| `docs.polymarket.com` (`ancillary_official`) | https://docs.polymarket.com/llms.txt | `000` | **no** | `network_or_dns_error` |
| `polymarket.com` (`ancillary_official`) | https://polymarket.com/ | `000` | **no** | `network_or_dns_error` |
| `gamma-api.polymarket.com` (`ancillary_official`) | https://gamma-api.polymarket.com/events?limit=1 | `000` | **no** | `network_or_dns_error` |
| `nfa.futures.org` (`ancillary_official`) | https://www.nfa.futures.org/basicnet/ | `200` | **yes** | `none` |
| `api.github.com` (`ancillary_data`) | https://api.github.com/repos/Vedant-29/polymarket-insider-detection | `200` | **yes** | `none` |
| `huggingface.co` (`ancillary_data`) | https://huggingface.co/api/datasets?search=polymarket&limit=2 | `200` | **yes** | `none` |

**Summary of environment capabilities:** `8/17` access-test URLs opened cleanly via plain `curl` (`cftc.gov` press releases and enforcement orders/complaints including `9276-26`, `justice.gov/opa/pr/...`, `kalshi-public-docs.s3.amazonaws.com` XML bucket listing and PDFs, `nfa.futures.org`, `api.github.com`, `huggingface.co/api/datasets`), while `9/17` were blocked (`justice.gov/usao-sdny/...` HTML pages triggered Akamai `bm-verify`, `courtlistener.com` returned CloudFront `403`, `news.kalshi.com` and `theblock.co` returned Cloudflare `403`, `x.com` returned a login/JS shell, `sec.gov` returned `403` rate-threshold block, and `polymarket.com` / `gamma-api.polymarket.com` failed DNS resolution). Across all `121` included URLs in the sweep, **`90/121` (`74.4%`) opened in full via `curl_raw`** (including full PDF extraction of CFTC orders/complaints, the SDNY criminal indictment PDF, all 11 Kalshi disciplinary PDFs, Ontario Securities Commission and Cambridge research PDFs, UK Gambling Commission releases, US House Oversight releases, Bitquery Research, CNN, Sports Illustrated, Goal.com, Public Citizen, and cloned GitHub repositories), while **`31/121` (`25.6%`) remained blocked** and were capped at `E6` (`status = pending_page_read`) in `search/needs_page_read_B.csv`.

---

## 2. Query Counts, Two-Phase Flow Table, and Stopping-Rule Evaluation

Per owner instructions (`PROTOCOL_v2_B.md`), Searcher B executed the sweep in two strictly separated phases:
- **Phase 1 (`discovery_phase = matrix`):** All `215` rows in `search/queries_v2.csv`, with `L06` expanded into `11` cited dockets (`L06-1..L06-11`), yielding **`225` logged query executions** in `search/log_B.csv` and `474` unique screened URLs in `search/screen_B.csv` (`2` queries had empty `n_hits` due to host blocks: `D01` Akamai `bm-verify` and `P09` DNS block; `2` queries returned `0` hits: `D03` and `A23`).
- **Phase 2 (`discovery_phase = extra`):** `14` missing queries recorded during Phase 1 in `search/queries_B_extra.csv` (`BX01..BX14`) and executed only after Phase 1 was committed and pushed, logged in `search/log_B_extra.csv` and `search/screen_B_extra.csv`.

| Stage / Metric | Phase 1: Fixed Matrix (`log_B.csv`) | Phase 2: Extra Queries (`log_B_extra.csv`) | Combined Total |
|---|---:|---:|---:|
| Queries executed | 225 | 14 | **239** |
| Queries blocked (empty `n_hits`) / zero-hit queries | 2 blocked / 2 zero-hit | 0 blocked / 0 zero-hit | **2 blocked / 2 zero-hit** |
| Raw search / listing hits (`n_hits`) | 1,753 | 184 | **1,937** |
| Unique case-relevant URLs screened (`n_screened`) | 474 | 42 | **516** |
| Excluded URLs (`n_excluded`) | 373 | 22 | **395** |
| Included URLs (`n_included`) | 101 | 20 | **121** |
| Included URLs opened in full (`read_via = curl_raw`) | 68 claims / 74 unique URLs | 15 claims / 16 unique URLs | **90 / 121 URLs (74.4%)** |
| Extracted case claims (`staging/claims_B.csv`) | 92 | 19 | **111** |
| Aggregate / screen disclosures (`staging/aggregate_disclosures_B.csv`) | 18 | 3 | **21** |
| **New cases (`dedupe = new_case`)** | **29** (14 brand-new + 15 splits) | **1** (1 brand-new) | **30** (15 brand-new + 15 splits) |
| **Existing v1 cases upgraded (`dedupe = new_claim_existing_case`)** | **22** | **2** | **24** |
| Total cases in `staging/cases_B.csv` | 51 | 3 | **54** |

### Stopping-Rule Evaluation (`PROTOCOL_v2.md` §7)
- After the `205` core executions (`order 1..195` including `L06-1..L06-11`), the trailing 10% (`21` queries, `N30..N50`) added a brand-new case at **`N36`** (`b-kalshi-wh-press-sec-2026-10`, Kalshi Oct 2026 White House press-secretary investigation), triggering the `20` reserve queries (`R01..R20`).
- Across all `225` Phase 1 executions, the trailing 10% (`ceil(225 * 0.10) = 23` queries, `N48..R20`) added another new case at **`R16`** (`b-french-whale-2024`, flagged-then-cleared 2024 multi-account cluster). Because the reserve block was exhausted at `R20` with a new case inside the final 10%, **the fixed-matrix stopping rule was not met before reserve exhaustion**.
- Phase 2 (`BX01..BX14`) confirmed remaining discovery value by adding `1` additional non-positive case (`b-ethiopia-election-wash-2026` in `BX06`), `1` wash-flagged Hugging Face dataset (`BX07`), and `16` opened primary/corroborating pages upgrading Phase 1 and v1 cases (`CNN` Paris-CDG weather-sensor complaint in `BX12`, `Bitquery` 9-proxy Iran & 2-proxy Biden pardon ledgers in `BX14`, `Sports Illustrated` / `iGamingBusiness` Ballon d'Or `SCCJ` police probe and Oct 23 ex-ante flag in `BX11`, and `Polymarket US` / `CDNA` disciplinary PDF audits in `BX01` & `BX03`).

---

## 3. New Cases Breakdown (`dedupe = new_case`, `n = 30`)

Of the `30` `new_case` rows in `staging/cases_B.csv`, **`15` are brand-new events/actors absent from v1** (`14` from Phase 1 `matrix`, `1` from Phase 2 `extra`) and **`15` are separate official enforcement files, actor clusters, or venues split from multi-file/multi-actor/multi-venue v1 entries** under `PROTOCOL_v2.md` §2 (all `15` from Phase 1 `matrix`).

### 3.1 By Evidence Grade (`case_grade`)
| Grade | Phase 1 (`matrix`) | Phase 2 (`extra`) | Total `new_case` | Brand-New Events/Actors | v2 Unit-Rule Splits |
|---|---:|---:|---:|---:|---:|
| `E1` | 11 | 0 | **11** | 2 | 9 |
| `E2` | 4 | 0 | **4** | 1 | 3 |
| `E4` | 3 | 0 | **3** | 1 | 2 |
| `E5` | 9 | 1 | **10** | 6 | 4 |
| `E6` | 2 | 0 | **2** | 2 | 0 |

*Note on `E5` (`pending_official_read`):* `5` brand-new cases (`b-kalshi-wh-press-sec-2026-10`, `b-weather-station-manip-2026`, and the three May–July 2026 CFTC FOIA formal investigation orders `b-cftc-foia-*`) have full journalistic/analyst pages read via `curl_raw` (`E5`) while the underlying exchange inquiry, French police complaint, or FOIA subpoena order text is unopenable/unpublished (`grade_if_confirmed = E3`, `status = pending_official_read`). Only `2` new cases (`b-inca-biden-dropout-2024-07` and `b-inca-dior-director-2025`) rely solely on snippets (`E6`, `pending_page_read`) because `app.beehiiv.com` returned HTTP 403.

### 3.2 By Venue and `venue_tier`
| Venue (`venue_tier`) | Phase 1 (`matrix`) | Phase 2 (`extra`) | Total `new_case` |
|---|---:|---:|---:|
| `polymarket` (`crypto_prediction_market`) | 14 | 1 | **15** |
| `kalshi` (`regulated_event_contract`) | 12 | 0 | **12** |
| `uk_bookmakers` (`betting_exchange`) | 2 | 0 | **2** |
| `betfair` (`betting_exchange`) | 1 | 0 | **1** |

### 3.3 By `conduct_type` and `is_positive_conduct`
| `conduct_type` | `is_positive_conduct` | Phase 1 (`matrix`) | Phase 2 (`extra`) | Total `new_case` |
|---|---|---:|---:|---:|
| `insider_mnpi` | `true` | 18 | 0 | **18** |
| `outcome_control` | `true` | 7 | 0 | **7** |
| `manipulation` | `false` | 2 | 0 | **2** |
| `wash_or_self_trading` | `false` | 1 | 1 | **2** |
| `unclear` | `false` | 1 | 0 | **1** |

### 3.4 By `event_type` and `detected_by`
| `event_type` | Count | `detected_by` | Count |
|---|---:|---|---:|
| `election` | 12 | `platform_surveillance` | 12 |
| `corporate` | 4 | `onchain_analyst` | 8 |
| `military` | 4 | `regulator` | 6 |
| `political_decision` | 3 | `journalist` | 2 |
| `award_leak` | 2 | `self_disclosure` | 2 |
| `entertainment` | 1 |  |  |
| `mention_market` | 1 |  |  |
| `multi` | 1 |  |  |
| `political_appointment` | 1 |  |  |
| `weather` | 1 |  |  |

---

## 4. Wallet-Level & Transaction-Level (`E4`) Evidence (`staging/wallets_B.csv`)

- **New cases (`dedupe = new_case`) with verified 40-hex wallet addresses:** **`3` of `30` new cases** (`9` distinct 40-hex addresses across `b-beast-games-s2-2026` [`1`], `b-nobel-peace-2025-second-cluster` [`8`], and `b-nobel-peace-2025-dormant-reactivated` [`1`]; all `10` wallet rows verified via `curl_raw`).
- **Existing v1 cases (`dedupe = new_claim_existing_case`) gaining new wallet rows:** **`5` existing cases** (`bubblemaps-military-cluster` [`9` proxies, `7` new to v1], `israel-rising-lion-2025-06` [`5` Inca proxies, `2` new to v1: `PorcoRosso` and `truthlord`, with exact `condition_id` `0x7f39808829da93cfd189807f13f6d86a0e604835e6f9482d8094fac46b3abaac`], `ballon-dor-2026` [`2` new addresses: 12th trading proxy `0xa8e64a3c08d1e2a4e9f25a2dd33b8ac3458f74a5` and owner key `0x48ec106cf690edd58fcd6df1e8b6abfc16dab12d`], `biden-pardons` [`2` proxies + `1` new shared Kraken deposit address `0x0a65fdd872da9fc9a16a37a9c10be8e8362d8d7e`], `zachxbt-axiom-2026-02` [`1` candidate 40-hex wallet `0xb3768b87f4dcb77a92f2e73f5a54ef2d01ab8817` marked `address_read_via = snippet`], plus `nvidia-ceo-return-2026-11` [`1` prefix `0xec1f...d325` preserved without guessing]).
- **Total rows in `staging/wallets_B.csv`:** **`31` rows** (`30` valid `0x`+40-hex addresses and `1` prefix-only row), of which **`23` valid 40-hex addresses are absent from v1 `wallets.csv`** (`29` verified via `curl_raw`, `1` marked `snippet`). Zero unverified wallet-to-person links were created.

---

## 5. Pending Page Reads (`search/needs_page_read_B.csv`, `n = 33`) & Pending Official Reads

Every included claim or aggregate disclosure whose target URL could not be opened via plain `curl` is capped at `E6` (`read_level = snippet`, `status = pending_page_read`) and recorded in `search/needs_page_read_B.csv` (`33` rows across `31` unique URLs; the Inca Digital `app.beehiiv.com` PDF maps to `3` separate case claims):

| `claim_id` | `case_key` | Source | `grade_if_confirmed` | HTTP | `reason_blocked` | Phase | URL |
|---|---|---|---|---:|---|---|---|
| `B-CL0010` | `b-cftc-google-yis-2025` | US District Court SDNY (via Justia) | `E2` | `403` | `http_403` | `matrix` | https://docs.justia.com/cases/federal/district-courts/new-york/nysdce/1:2026cv04419/664905/23/0.pdf |
| `B-CL0022` | `maduro-2026-01` | US DOJ SDNY | `E2` | `200` | `bot_or_access_gate:bm-verify` | `matrix` | https://www.justice.gov/usao-sdny/pr/us-soldier-charged-using-classified-information-profit-prediction-market-bets |
| `B-CL0039` | `b-kalshi-wh-press-sec-2026-10` | Investing.com (citing WSJ) | `E5` | `403` | `http_403` | `matrix` | https://www.investing.com/news/company-news/kalshi-probes-suspicious-bets-on-trump-press-secretary-pick-wsj-reports-4941817 |
| `B-CL0040` | `b-kalshi-wh-press-sec-2026-10` | The Defiant | `E5` | `403` | `http_403` | `extra` | https://thedefiant.io/news/regulation/kalshi-probes-bets-on-trump-s-press-secretary-pick-wsj-reports |
| `B-CL0041` | `b-kalshi-wh-press-sec-2026-10` | Medium (@compassInvestment) | `E5` | `403` | `http_403` | `matrix` | https://medium.com/@compassInvestment/an-investigation-into-insider-trading-at-kalshi-has-implicated-a-public-relations-representative-495ec1788170 |
| `B-CL0051` | `b-ukgc-ge2024-charges-2025` | JURIST | `E5` | `403` | `http_403` | `matrix` | https://www.jurist.org/news/2025/04/uk-gambling-commission-charges-15-over-election-date-betting-scandal/ |
| `B-CL0055` | `b-ukgc-ge2024-sentencing-2026` | ITV News | `E5` | `0` | `curl_exit_92` | `matrix` | https://www.itv.com/news/wales/2026-06-29/former-mp-pleads-guilty-to-gambling-on-election-date |
| `B-CL0057` | `b-betfair-ge2024-surge` | The National | `E5` | `403` | `http_403` | `matrix` | https://www.thenational.scot/news/24401613.tory-candidate-will-co-operate-probe-amid-election-betting-scanda/ |
| `B-CL0061` | `b-cftc-foia-iran-contracts-2026-05` | CCN | `E5` | `403` | `http_403` | `extra` | https://www.ccn.com/news/crypto/cftc-polymarket-insider-trading-probes-foia/ |
| `B-CL0065` | `b-beast-games-s2-2026` | Morning Brew | `E5` | `403` | `http_403` | `matrix` | https://www.morningbrew.com/stories/predictions-markets-are-spoiling-reality-tv |
| `B-CL0067` | `b-inca-thailand-cambodia-2025-07` | Inca Digital | `E4` | `403` | `http_403` | `matrix` | https://app.beehiiv.com/downloads/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkltRmpPV0kzTUdVMExXWmhOekV0TkdGbE55MWlNalJpTFRnNE56RTJZak0yTVdVeFppST0iLCJleHAiOm51bGwsInB1ciI6ImRvd25sb2FkYWJsZS9kb3dubG9hZCJ9fQ--9c81407a59a35b49c8dd90b1c8b904a8b4a4f9c7a75ae1b8499c6143c33412e8 |
| `B-CL0068` | `b-inca-biden-dropout-2024-07` | Inca Digital | `E4` | `403` | `http_403` | `matrix` | https://app.beehiiv.com/downloads/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkltRmpPV0kzTUdVMExXWmhOekV0TkdGbE55MWlNalJpTFRnNE56RTJZak0yTVdVeFppST0iLCJleHAiOm51bGwsInB1ciI6ImRvd25sb2FkYWJsZS9kb3dubG9hZCJ9fQ--9c81407a59a35b49c8dd90b1c8b904a8b4a4f9c7a75ae1b8499c6143c33412e8 |
| `B-CL0069` | `b-inca-dior-director-2025` | Inca Digital | `E4` | `403` | `http_403` | `matrix` | https://app.beehiiv.com/downloads/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkltRmpPV0kzTUdVMExXWmhOekV0TkdGbE55MWlNalJpTFRnNE56RTJZak0yTVdVeFppST0iLCJleHAiOm51bGwsInB1ciI6ImRvd25sb2FkYWJsZS9kb3dubG9hZCJ9fQ--9c81407a59a35b49c8dd90b1c8b904a8b4a4f9c7a75ae1b8499c6143c33412e8 |
| `B-CL0070` | `israel-rising-lion-2025-06` | Israel Police / Ministry of Justice | `E2` | `403` | `http_403` | `matrix` | https://www.gov.il/he/pages/police_12_2_26_polymarket |
| `B-CL0071` | `israel-rising-lion-2025-06` | Times of Israel | `E5` | `403` | `http_403` | `matrix` | https://www.timesofisrael.com/israeli-air-force-major-charged-with-using-classified-info-to-place-bets-on-polymarket/ |
| `B-CL0072` | `israel-rising-lion-2025-06` | Kan News | `E5` | `403` | `http_403` | `matrix` | https://www.kan.org.il/content/kan-news/defense/1019056/ |
| `B-CL0073` | `israel-rising-lion-2025-06` | Kan News | `E5` | `403` | `http_403` | `matrix` | https://www.kan.org.il/content/kan-news/defense/998337/ |
| `B-CL0086` | `nvidia-ceo-return-2026-11` | Benzinga | `E5` | `403` | `http_403` | `matrix` | https://www.benzinga.com/markets/prediction-markets/26/11/63568662/20000-in-bets-350000-in-profit-suspicious-polymarket-clusters-nailed-jensen-huangs-nvidia-return |
| `B-CL0089` | `zachxbt-axiom-2026-02` | Binance Square | `E4` | `202` | `http_202` | `matrix` | https://www.binance.com/en/square/post/295295058616769 |
| `B-CL0090` | `zachxbt-axiom-2026-02` | Medium (Activated Thinker) | `E5` | `403` | `http_403` | `matrix` | https://medium.com/activated-thinker/polymarkets-insiders-the-wallets-that-never-seem-to-lose-c84700ca6062 |
| `B-CL0098` | `taylor-swift-engagement` | BeInCrypto | `E5` | `403` | `http_403` | `extra` | https://beincrypto.com/taylor-swift-polymarket-engagement-guitarist/ |
| `B-CL0099` | `taylor-swift-engagement` | Benzinga | `E5` | `403` | `http_403` | `extra` | https://www.benzinga.com/crypto/cryptocurrency/25/08/47367927/taylor-swift-and-travis-kelce-are-engaged-and-polymarket-trader-romanticpaul-predicted-it |
| `B-CL0102` | `kpmg-earnings-2025-26` | Casino.org | `E5` | `0` | `curl_exit_6` | `matrix` | https://www.casino.org/news/polymarket-trader-accused-of-using-inside-kpmg-knowledge/ |
| `B-CL0105` | `us-iran-ceasefire-2026-04-07` | US Senate (official press release) | `E3` | `403` | `http_403` | `matrix` | https://www.blumenthal.senate.gov/newsroom/press/release/blumenthal-demands-answers-from-polymarket-following-suspicious-bets-on-ceasefire |
| `B-CL0106` | `us-iran-ceasefire-2026-04-07` | TIME | `E5` | `406` | `http_406` | `matrix` | https://time.com/article/2026/04/10/white-house-oil-prediction-markets-polymarket-bets-insider-trading-war/ |
| `B-CL0109` | `mstr-btc-sale` | The Block | `E5` | `403` | `http_403` | `matrix` | https://www.theblock.co/news/regulation/2026-07-07-two-traders-sue-polymarket-strategy-bitcoin-sale-407368 |
| `B-CL0110` | `tariff-decisions-2026` | Fortune | `E5` | `403` | `http_403` | `matrix` | https://fortune.com/2026/04/23/413-million-bets-with-over-100-million-at-stake-the-latest-polymarket-insider-trading-trump-controversy/ |
| `B-CL0111` | `solidus-multichain` | Solidus Labs (via BusinessWire) | `E5` | `403` | `http_403` | `matrix` | https://www.businesswire.com/news/home/20260429164898/en/Polymarket-Under-the-Polygraph-Solidus-Report-Uncovers-Systemic-Risks-in-Onchain-Prediction-Markets |
| `B-AGG005` | `b-agg-kalshi-q3-2026` | Kalshi News | `E3` | `403` | `http_403` | `matrix` | https://news.kalshi.com/p/kalshi-market-integrity-committee-q3-report-martha-stewart |
| `B-AGG013` | `b-agg-house-oversight-2026-09` | The Defiant | `E5` | `403` | `http_403` | `extra` | https://thedefiant.io/news/regulation/house-oversight-expands-prediction-market-probe-to-hyperliquid |
| `B-AGG014` | `b-agg-senate-banking-2026-10` | US Senate Banking Committee | `E1` | `403` | `http_403` | `matrix` | https://www.banking.senate.gov/imo/media/doc/10282026lettertokalshipolymarket.pdf |
| `B-AGG017` | `b-agg-columbia-wash-trading-2025` | Fortune | `E5` | `403` | `http_403` | `matrix` | https://fortune.com/2025/11/07/polymarket-wash-trading-inflated-prediction-markets-columbia-research/ |
| `B-AGG019` | `b-agg-chaos-inca-wash-2024` | Fortune | `E5` | `403` | `http_403` | `matrix` | https://fortune.com/crypto/2024/10/30/polymarket-trump-election-crypto-wash-trading-researchers/ |

**Cases with `status = pending_official_read` (`7` cases):** Full press/analyst articles were read via `curl_raw` (`case_grade = E5` or `E4`), while the official agency/police/exchange document itself remains unpublished or blocked (`b-kalshi-wh-press-sec-2026-10`, `b-weather-station-manip-2026`, `b-cftc-foia-biden-pardons-2026-05`, `b-cftc-foia-iran-contracts-2026-05`, `b-cftc-foia-google-yis-2026-07`, `ballon-dor-2026`, `israel-election-2026-10`, `us-iran-ceasefire-2026-04-07`).

---

## 6. Excluded-by-Reason Counts (`screen_B.csv` + `screen_B_extra.csv`)

| Exclusion `reason_code` | Phase 1 (`screen_B.csv`) | Phase 2 (`screen_B_extra.csv`) | Combined Excluded |
|---|---:|---:|---:|
| `KNOWN_V1_NO_NEW_INFO` | 143 | 6 | **149** |
| `LAW_FIRM_SECONDARY` | 76 | 0 | **76** |
| `NOT_INSIDER_CONDUCT` | 65 | 4 | **69** |
| `NO_PREDICTION_MARKET` | 41 | 0 | **41** |
| `HYPOTHETICAL` | 33 | 0 | **33** |
| `DUPLICATE_B` | 3 | 8 | **11** |
| `AUTOMATED_ALERT` | 9 | 1 | **10** |
| `PAID_PROMO` | 3 | 1 | **4** |
| `ANONYMOUS` | 0 | 1 | **1** |
| `SPORTS_BETTING` | 0 | 1 | **1** |
| **Total Excluded** | **373** | **22** | **395** |

---

## 7. Exchange Disciplinary File-Number Audit (Kalshi, Polymarket US, CDNA/Nadex)

1. **Kalshi (`staging/kalshi_file_numbers_B.csv`, `K01`):** Direct enumeration of `kalshi-public-docs.s3.amazonaws.com` recovered **all `11` sequential disciplinary notices `KDA-2026-0001` through `KDA-2026-0011`** (`0003` is stored under S3 key `KDA20260003` and prints `FILE NO: KE-2026-0003` inside the PDF). Recovering previously unindexed **`KDA-2026-0010`** (`b-kalshi-kda-2026-0010`, effective `2026-08-28`, unauthorized account access + prohibited own-account trading, `$14,472.65` disgorgement + `$7,342` penalty) confirms **zero file-number gaps in `0001..0011`** as of `2026-11-30`.
2. **Polymarket US (`polymarketexchange.com/files/disciplinary-actions`, `BX01`):** Opened all `3` published Summary Action PDFs (`2026-10-01`, `2026-10-01`, `2026-10-11`). All three are `Rule 3.10(c)` / `Rule 8.14(a)` administrative trading suspensions for *failure to respond to trading inquiries* with no finding of MNPI, outcome control, wash trading, or manipulation -> logged as `NOT_INSIDER_CONDUCT` (worth re-checking in future sweeps if formal disciplinary settlements follow).
3. **Crypto.com Derivatives North America / Nadex (`nadex.com/notices/disciplinary/`, `BX03`):** Opened all `7` 2025 Notices of Disciplinary Action (`INQ_2025_010`, `INQ_2024_014`, `TPI_2024_013`, `TPI_2024_012`, `TPI_2024_011`, `TPI_2024_010`, `INQ_2024_006`). All seven involve non-cooperation with account/KYC inquiries (`Rule 3.3(a)` / `3.4(a)`) or unregistered customer-fund solicitation (`Rule 5.19(k)-(m)`) -> logged as `NOT_INSIDER_CONDUCT`.

---

## 8. v1 Aggregate, Multi-File, Multi-Actor, and Multi-Venue Cases Split by the v2 Unit Rule

Per `PROTOCOL_v2.md` §2 (*one alleged actor/cluster x one information event x one venue; each enforcement file is its own case; aggregate statements and rule-based screens become `aggregate_disclosures`*), the following v1 rows split or reclassify in v2 (v1 files were left untouched):

| v1 `case_id` | Issue Under v2 Unit Rule | Action / Staging Representation in Searcher B |
|---|---|---|
| `kalshi-candidate-own-race` | Lumped 7 separate Kalshi `Rule 5.17(z)` notices across 7 candidates and 6 races | Split into 7 `E1` enforcement-file cases: `b-kalshi-kda-2026-0002`, `b-kalshi-ke-2026-0003`, `b-kalshi-kda-2026-0004`, `b-kalshi-kda-2026-0005`, `b-kalshi-kda-2026-0007`, `b-kalshi-kda-2026-0008`, `b-kalshi-kda-2026-0009` |
| `maduro-2026-01` | Combined SDNY criminal indictment (`26-cr-156`), CFTC civil complaint (`26-cv-3369`), and unlinked on-chain wallets | Split charged-actor files into `b-doj-maduro-2026-01` (`E2` indictment PDF read) and `b-cftc-maduro-2026-01` (`E2` civil complaint PDF read), keeping unlinked on-chain cluster separate |
| `google-yis-2025` | Combined DOJ criminal case and CFTC civil case (`26-cv-4419`) | Added `b-cftc-google-yis-2025` (`E2` CFTC complaint PDF read) plus separate July 2026 CFTC FOIA order `b-cftc-foia-google-yis-2026-07` covering other traders |
| `kalshi-sotu-attendance` | Combined Kalshi `KDA-2026-0006` and CFTC `Docket 26-05` | Split CFTC consent order into `b-cftc-sotu-2026` (`E1` PDF read) and verified `KDA-2026-0006` (`E1` PDF read) on `kalshi-sotu-attendance` |
| `kalshi-teleprompter-2026` | Combined Kalshi `KDA-2026-0011` and CFTC `Docket 26-06` (CFTC order URL absent in v1) | Added `b-cftc-teleprompter-2026` (`E1` CFTC Docket 26-06 PDF + Staff Advisory `26-27` read) and verified `KDA-2026-0011` (`E1` PDF read) |
| `nobel-peace-2025` | Combined C7 funder cluster with newly traced independent buyer components | Added `b-nobel-peace-2025-second-cluster` (`NB-2`/`NB-3`, 8 addresses, `$291,894` Yes) and `b-nobel-peace-2025-dormant-reactivated` (`NB-5`, `0xa0f16053...`) |
| `nvidia-ceo-return-2026-11` | Combined Polymarket and Kalshi trading into one row | Split Kalshi venue to `b-nvidia-ceo-return-kalshi-2026-11` (`$113k -> $828k` Sunday trades; `$42,633 -> $878,680.56` single trader) and upgraded Polymarket row with `citizen.org` + `ljhggk` |
| `bubblemaps-military-cluster`, `iran-military-trader-967k`, `kpmg-earnings-2025-26`, `world-cup-2026-06`, `tweet-count-self-2026-03` | Multi-event clusters (one cluster trading multiple distinct strike/earnings/match/weekly events) | Documented for per-event decomposition at v2 table build; all 9 exact `iran_bitquery_9` Polygon proxies recovered and staged on `bubblemaps-military-cluster` |
| `us-iran-strike-2026-02-28`, `us-iran-ceasefire-2026-04-07`, `openai-gpt52-2025-12`, `survivor-50-2026`, `solidus-multichain`, `israel-strike-2025-06-week` | Multi-actor or two-venue entries | Documented for actor/venue split at v2 build (`openai-gpt52-2025-12` upgraded with confirmed employer firing; `us-iran-ceasefire-2026-04-07` upgraded with Senate inquiry) |
| `kalshi-q1-2026-aggregate`, `kalshi-q2q3-2026-aggregate`, `polymarket-referrals-aggregate`, `midterms-2026`, `campaign-staff-bets`, `nyt-80-accounts`, `openai-markets-aggregate`, `acdc-orcas`, `inca-digital-39`, `mitts-ofir-composite`, `polysights-flags-aggregate` | 11 aggregate statements and rule-based screens stored as cases in v1 | Reclassified to `aggregate_disclosures` (`kalshi-q1-2026-aggregate`, `kalshi-q2q3-2026-aggregate`, and `mitts-ofir-composite` staged with newly read sources in `aggregate_disclosures_B.csv`) |

---

## 9. Rule-Change Proposals (Not Applied)

1. **Add official DCM regulatory portals (`polymarketexchange.com/files/disciplinary-actions` and `nadex.com/notices/disciplinary/`) to `direct_listing` queries in the fixed matrix:** `queries_v2.csv` queried `site:polymarket.com` (`P02`) and `site:crypto.com` (`V02`), missing the actual CFTC DCM regulatory domains (`polymarketexchange.com` for QCX LLC d/b/a Polymarket US and `nadex.com` for CDNA). Adding their JSON/HTML disciplinary endpoints as `direct_listing` rows guarantees zero missed DCM notices.
2. **Use single-token API queries for Hugging Face (`search=polymarket`):** Hugging Face's `/api/datasets?search=` matches dataset-ID substrings and returns `0` on multi-word space-separated queries like `A23` (`polymarket insider`), whereas `BX07` (`search=polymarket&limit=100` filtered locally) immediately surfaced `alphalab-research/polymarket-2024` and `Qaisss/polymarket_wallet_risk_fact`.
3. **Distinguish physical reference-data sabotage (`real_world_manipulation` / `reference_tampering`) from order-book `manipulation`:** The April 2026 Paris-CDG airport weather-sensor tampering (`b-weather-station-manip-2026`, formal Météo-France criminal complaint) involves physical interference with an external measurement instrument rather than order-book price impact or UMA governance voting (`oracle_resolution`). Adding a subtype or `information_type = physical_sabotage` would prevent conflating sensor tampering with spoofing or self-attendance.
4. **Track DCM non-cooperation summary suspensions (`Rule 3.10(c)` / `Rule 3.4(a)`) in a separate `watchlist_notices` table:** Polymarket US (`3` Oct 2026 summary actions) and CDNA/Nadex (`6` 2025 summary actions) suspend traders who refuse to answer compliance inquiries into their trading and underlying-market access. While properly excluded as `NOT_INSIDER_CONDUCT` until a substantive violation is found, tracking open Rule 3.10(c) summary actions provides an early-warning feed when settlements later issue.
5. **Explicit evidence-grade rule for confirmed employer disciplinary terminations:** When a Source Agency or corporate employer publicly confirms firing an employee after an internal investigation into prediction-market trading on company confidential information (`openai-gpt52-2025-12`, `kalshi-mrbeast-2025`), `PROTOCOL_v2.md` currently grades press reporting of the employer's statement at `E5` unless a regulator/exchange document is read. Defining an explicit grade (`E3` when the employer's written statement is read directly, `E5` via press) would standardize corporate internal-enforcement outcomes.

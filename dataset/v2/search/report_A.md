# PMITC v2.0, searcher A: report

Branch `claude/pmitc-v2-search` (from `claude/pmitc-v1` at 6fadc45). Run date 2026-11-30 to 2026-12-01 UTC.
Protocol: `dataset/v2/PROTOCOL_v2.md` and matrix `search/queries_v2.csv`, committed before the first search (b314059).
Everything here is staging: no v1 file was edited, nothing was merged or uploaded.
Every label below is an allegation by the named source. No person is named in any data field.

> **Follow-up pass 1 (2026-12-01):** sections 1 to 12 record the sweep as committed at a1cf045. Section 13 records the follow-up pass, and its counts supersede the earlier ones where they differ: case and claim totals, conduct types, wallet rows and contradictions.

## 1. Summary

- **23 new cases** (`dedupe = new_case`). **12** are positive conduct (insider_mnpi). **9** of those 12 were read at page level (E5); **3** are snippet-only (E6, pending page read).
- **20 case rows add information to 11 v1 cases** (`new_claim_existing_case`). Most are official files: 10 Kalshi disciplinary notices, 4 CFTC files, 1 DOJ file. 1 more row is a duplicate.
- **53 claims**: 17 at E1, 6 at E2, 5 at E4, 20 at E5 and 5 at E6 (snippet). 47 read at page level, 1 read in v1, 5 pending.
- **17 wallet rows**: 12 full 40-hex addresses and 5 prefixes or masked addresses. Only 1 full address and 1 masked address match v1 wallets.
- **16 aggregate disclosures**, **7 contradictions**, **11 Kalshi file numbers** (no gaps in the sequence).
- **Stopping rule:** not met when the core matrix ended, because N36 and N46 produced new cases. The reserve ran, and the rule was first met after **R18**. R19 and R20 had already run in the same batch and found nothing (deviation D7).
- **24 items wait for a page read**, almost all because the network policy refuses the host (section 8).

## 2. Access test (step 0, `search/access_test.csv`)

The test covered 81 targets; page text was read for 16 of them.

| result | rows | hosts |
|---|---|---|
| opened (page text read) | 16 | cftc.gov, justice.gov (pages without query strings), kalshi-public-docs S3 bucket, docs.polymarket.com, gamma-api.polymarket.com, raw.githubusercontent.com, theblock.co (page reader only), cointelegraph.com, decrypt.co, crypto.news, blockchain.news, kucoin.com |
| proxy_refused | 30 | includes courtlistener.com, news.kalshi.com, kalshi.com, polymarket.com, x.com, sec.gov, nfa.futures.org, congress.gov, gov.il, gamblingcommission.gov.uk, npr.org, reuters.com, bloomberg.com, timesofisrael.com, jpost.com, ynetnews.com, calcalistech.com, dune.com, polygonscan.com, web.archive.org |
| dns_not_allowed (page reader) | 26 | mostly the same hosts as above, plus cnn.com, lookonchain.com, news.polymarket.com |
| bot_challenge / http_403 | 5 | theblock.co (curl), cryptoslate.com, beincrypto.com |
| unable_to_fetch | 4 | apnews.com, nytimes.com, reuters.com, web.archive.org |

During the sweep, more hosts turned out to be refused. They include krdo.com, bonus.com, cryptobriefing.com, arynews.tv, frontofficesports.com, thelines.com, casino.org, aol.com, ucstrategies.com, webpronews.com, cryptoast.fr, dlnews.com, news.bloomberglaw.com, opb.org, gizmodo.com (403), malaysia.news.yahoo.com and the Israeli press. No bot protection, paywall or login was worked around. Akamai blocks the DOJ news listing (`/news?page=`) and the SDNY Google release, so D01 is logged as blocked.

**Bias.** Graded rows lean toward CFTC, DOJ, Kalshi notices, ACDC PDFs, one public GitHub repository and the open crypto press. National press, court dockets, X and UK or Israeli official sources could only be screened from search-result text.

## 3. Queries and flow

| block | queries logged | hits | screened | included | excluded | blocked |
|---|---|---|---|---|---|---|
| C (CFTC) | 19 | 1,482 | 32 | 20 | 12 | 0 |
| D (DOJ) | 12 | 183 | 11 | 2 | 7 | 1 |
| S (SEC) | 4 | 46 | 0 | 0 | 0 | 0 |
| L (courts) | 7 | 109 | 1 | 0 | 1 | 0 |
| K (Kalshi) | 11 | 6,353 | 14 | 12 | 2 | 0 |
| P (Polymarket) | 9 | 137 | 1 | 0 | 1 | 0 |
| V (venues) | 20 | 307 | 1 | 0 | 1 | 0 |
| G (Congress) | 6 | 92 | 3 | 2 | 1 | 0 |
| F (foreign) | 18 | 282 | 10 | 4 | 6 | 0 |
| A (analysts) | 26 | 673 | 7 | 4 | 3 | 0 |
| W (wallet tools / repos) | 12 | 184 | 0 | 0 | 0 | 0 |
| N (press) | 50 | 872 | 38 | 9 | 28 | 0 |
| **core total** | **194** | **10,720** | **118** | **53** | **62** | **1** |
| derived (A07-d1, L06-1, N03-d1, N12-d1, N12-d2, N37-d1) | 6 | 105 | 28 | 13 | 15 | 0 |
| reserve R01-R20 | 20 | 340 | 28 | 2 | 25 | 0 |
| **all** | **220** | **11,165** | **174** | **68** | **102** | **1** |

- Core matrix: 195 queries. L06 is a docket template, so its single run is logged as L06-1 (derived, from the CFTC complaints). Every other core query has its own log row.
- In the log, "hits" means listing items for direct listings: C01 read 1,257 CFTC releases, and K01 listed 6,185 bucket keys.
- In the log, "screened", "included" and "excluded" count items: URLs, files and documents. Kalshi files and CFTC anchor documents are screened in `staging/kalshi_file_numbers_A.csv` and the log. `screen_A.csv` holds 150 URL rows: 50 include, 93 exclude and 7 pending.
- A repeated URL counts in hits only.
- No result came out dated after the freeze, so `intake_after_freeze.csv` is empty.

**Stopping rule.** Execution order covers core and reserve queries; a derived query is credited to its parent. After N50, the last 10% (N31 to N50) held new cases from N36, N37 (through N37-d1) and N46, so the reserve ran in order. After R18 the window was the last 22 of 212 queries (N47 to R18), and it held no new case. That is the first point at which the rule was met.

## 4. New cases (23)

| Grade | new cases | of which positive |
|---|---|---|
| E4 (transaction-level, from a public repository) | 4 | 0 |
| E5 (press or analyst, page read) | 15 | 9 |
| E6 (snippet only; `grade_if_confirmed` E5) | 4 | 3 |

| Venue / tier | new cases | positive |
|---|---|---|
| Polymarket (crypto_prediction_market) | 17 | 7 |
| Kalshi (regulated_event_contract) | 4 | 3 |
| UK bookmakers / Betfair Exchange (betting_exchange) | 2 | 2 |

| Event type | new cases | positive |
|---|---|---|
| election | 8 | 6 |
| military_geopolitical | 4 | 3 |
| award | 4 | 0 |
| political_appointment | 2 | 2 |
| science_weather | 2 | 0 |
| entertainment | 1 | 1 |
| sports_adjacent | 1 | 0 |
| music_chart | 1 | 0 |

| Detected by | new cases | positive |
|---|---|---|
| onchain_analyst | 12 | 6 |
| journalist | 9 | 5 |
| platform_surveillance | 1 | 1 |
| tip | 1 | 0 |

| Conduct type | new cases |
|---|---|
| insider_mnpi (positive) | 12 |
| unclear (kept; Nobel repository leads and the NFL MVP whale) | 5 |
| oracle_resolution (kept; Paris sensor x2, journalist pressure, artificial streams) | 4 |
| wash_or_self_trading (kept) | 2 |

| case_key | grade | status | positive | venue | event | detected_by | wallets |
|---|---|---|---|---|---|---|---|
| a-acdc-iran-strike-2025-06-0xoracle | E5 | read | yes | Polymarket | military | onchain_analyst | 1 (prefix) |
| a-acdc-iran-strike-2025-06-0xc0a | E5 | read | yes | Polymarket | military | onchain_analyst | 1 (prefix) |
| a-acdc-iran-strike-2025-06-skoobidoobnj | E5 | read | yes | Polymarket | military | onchain_analyst | 0 |
| a-acdc-ky04-poll-wallet-a | E5 | read | yes | Polymarket | election | onchain_analyst | 0 |
| a-acdc-ky04-poll-wallet-b | E5 | read | yes | Polymarket | election | onchain_analyst | 0 |
| a-acdc-kalshi-maine-senate-dropout-2026-07 | E5 | read | yes | Kalshi | election | onchain_analyst | 0 |
| a-kalshi-fake-pollster-trades-2026 | E5 | read | yes | Kalshi | election | journalist | 0 |
| a-portugal-presidential-2026-surge | E5 | read | yes | Polymarket | election | journalist | 0 |
| a-panews-beast-games-s2-0xa1f3 | E5 | read | yes | Polymarket | entertainment | journalist | 1 (full) |
| a-kalshi-press-secretary-appointment-2026-10 | E6 | pending | yes | Kalshi | political_appointment | journalist | 0 |
| a-uk-2024-election-date-former-mp | E6 | pending | yes | UK bookmakers / Betfair | election | platform_surveillance | 0 |
| a-uk-2026-chancellor-appointment-bets | E6 | pending | yes | UK bookmakers | political_appointment | journalist | 0 |
| a-acdc-dublin-byelection-wash-2026-05 | E5 | read | no (wash) | Polymarket | election | onchain_analyst | 0 |
| a-ethiopia-presidential-wash-2026 | E5 | read | no (wash) | Polymarket | election | journalist | 0 |
| a-paris-cdg-sensor-2026-04-06 | E5 | read | no (oracle) | Polymarket | science_weather | journalist | 0 |
| a-paris-cdg-sensor-2026-04-15 | E5 | read | no (oracle) | Polymarket | science_weather | onchain_analyst | 0 |
| a-polymarket-journalist-pressure-2026-03 | E5 | read | no (oracle) | Polymarket | military | journalist | 0 |
| a-kalshi-spotify-artificial-streams | E5 | read | no (oracle) | Kalshi | music_chart | tip | 0 |
| a-sdc-nobel-2025-group-abc | E4 | read | no (unclear, context) | Polymarket | award | onchain_analyst | 4 |
| a-sdc-nobel-2025-buyer-d-component | E4 | read | no (unclear, context) | Polymarket | award | onchain_analyst | 4 |
| a-sdc-nobel-2025-dormant-reactivated | E4 | read | no (unclear, hard negative) | Polymarket | award | onchain_analyst | 1 |
| a-sdc-nobel-2025-no-then-yes-buyer | E4 | read | no (cleared by source) | Polymarket | award | onchain_analyst | 1 |
| a-polymarket-nfl-mvp-whale | E6 | pending | no (unclear) | Polymarket | sports_adjacent | journalist | 0 |

How these map to the sweep priorities:
- **On-chain cases with wallets:** 3 positive (0xoracle, 0xc0a, Beast Games) plus 4 non-positive Nobel repository leads.
- **Sources other than Bubblemaps or ZachXBT:** ACDC (10 cases, 3 of them relayed from the press), PANews, Betting Insider, a public GitHub repository, the press and a documentary review. Event types new to v1 include political appointments, a weather-sensor oracle, a music-chart oracle, pressure on a resolution source, and pre-taped TV.
- **Flagged, then cleared:** the Nobel "No-then-Yes" buyer, plus a clearing claim on v1 `election-2024`.
- **Last 90 days:** the press-secretary bets (Oct 2026), the ACDC KY-04 and Maine briefings (Oct 2026), the Ethiopia and Portugal items (Nov 2026), and the Nobel repository leads (Nov 2026).

## 5. Rows linked to v1 cases (20 new_claim_existing_case, 1 duplicate)

| A row(s) | v1 case | what is new |
|---|---|---|
| a-kda-2026-0001 | kalshi-mrbeast-2025 | Kalshi notice text (E1): rules, penalty and period |
| a-kda-2026-0002, a-ke-2026-0003, -0004, -0005, -0007, -0008, -0009 | kalshi-candidate-own-race | 7 separate notices (E1), one per candidate and race |
| a-kda-2026-0006 + a-cftc-docket-26-05 | kalshi-sotu-attendance | exchange notice and CFTC order (E1), same key; contradictions A-CX002 and A-CX003 |
| a-kda-2026-0011 + a-cftc-docket-26-06 | kalshi-teleprompter-2026 | exchange notice and CFTC order (E1), same key; contradiction A-CX001 |
| a-doj-sdny-soldier-indictment + a-cftc-sdny-26-cv-3369 | maduro-2026-01 | CFTC complaint (E2): masked wallet consistent with v1, buy timeline, account creation; contradictions A-CX005 to A-CX007 |
| a-cftc-sdny-26-cv-4419 (+ DOJ complaint, duplicate of v1) | google-yis-2025 | CFTC complaint (E2): funding-wallet prefix, handle change after press reports |
| v1-link rows | nobel-peace-2025 | first-trade time of v1 wallet 0xa430... (E4, repository) |
| v1-link rows | election-2024 | platform said the 2024 whale accounts belong to one non-insider trader (clearing claim) |
| v1-link rows | nyt-siena-polls-2026 | ForkLog (read): >$2M funding transfer on Oct 30, a $622k Michigan position, Kalshi trace mention, Polymarket internal review |
| v1-link rows | ballon-dor-2026 | organiser referred the bets to police (snippet, pending) |
| v1-link rows | spotify-wrapped-2025 | account-level profits from analytics screenshots (DeFi Rate, read) |

The FOIA emails (CFTC FOIA 26-00129) show that the "third matter" in the Kalshi files is account access (KDA-2026-0010). It was excluded as NOT_INSIDER_CONDUCT.

## 6. Wallet evidence

| | rows |
|---|---|
| full 40-hex addresses | 12 (10 Nobel repository leads, 1 v1 Nobel wallet, 1 Beast Games) |
| prefix or masked | 5 (0x31a5…8ed9 CFTC complaint, 0xAf6 funding wallet, 0x88e6 / 0xc0a / 0xeeb17 ACDC page images) |
| match v1 | 1 full (0xa430…, nobel-peace-2025) and 1 masked consistent with a single v1 wallet (maduro-2026-01) |
| read via | git_clone 11, curl_pdf 2, curl 1, curl_pdf_page_images 3 |

- Only 3 positive new cases carry any address: 2 of them are prefixes only, and 1 is a full address (Beast Games).
- None was checked on chain in this run; polygonscan and Dune are refused.
- No wallet is linked to a person beyond what its source states.

## 7. Exclusions (screen_A.csv, 93 rows)

| reason | rows |
|---|---|
| KNOWN_V1_NO_NEW_INFO | 53 |
| DUPLICATE_A | 20 |
| NOT_INSIDER_CONDUCT | 10 |
| HYPOTHETICAL | 3 |
| SPORTS_BETTING | 3 |
| LAW_FIRM_SECONDARY | 1 |
| OUT_OF_WINDOW | 1 |
| PAID_PROMO | 1 |
| OPINION_ONLY | 1 |

Also excluded, in `kalshi_file_numbers_A.csv` and the log: the Kalshi account-misuse file KDA-2026-0010 (NOT_INSIDER_CONDUCT). The DOJ/CFTC closure of the 2025 platform probes (N27) is excluded too. Includes by reason: INC_EXISTING_NEW_INFO 14, INC_OFFICIAL 9, INC_AGGREGATE 9, INC_MANIPULATION 7, INC_PATTERN 5, INC_BETTING_EXCHANGE 2, INC_ONCHAIN_TX 2, INC_CLEARED 1, INC_PLATFORM 1.

## 8. Pending page reads (`search/needs_page_read.csv`, 24 rows)

| item | url host | why pending |
|---|---|---|
| A-CL0024 UK 2024 election-date bets | gamblingcommission.gov.uk | refused |
| A-CL0025 UK Chancellor appointment bets | thelines.com | refused |
| A-CL0046 NFL MVP whale | frontofficesports.com | refused |
| A-CL0048 Kalshi press-secretary bets | krdo.com (also bonus.com, cryptobriefing.com) | refused (curl 000; page reader DNS) |
| A-CL0051 Kalshi artificial streams | defirate.com | only a documentary review found; primary report needed |
| A-CL0052 Ballon d'Or police referral | cryptoast.fr | refused |
| openai-browser-2025-10: 13 new wallets, $309,486, 40 h before launch | ucstrategies / webpronews / dev.to / vcpost | all refused; search text did not name the source |
| Pre-taped poker finale leak | casino.org | refused |
| Reporter who bet on his own exposé | malaysia.news.yahoo.com | refused |
| Kalshi bans two traders (about 2026-09-04) | frontofficesports.com | refused; match to KDA files |
| "Outcomes gamed" (resolution disputes) | dlnews.com | refused |
| A-AGG02 to A-AGG06, A-AGG08 to A-AGG10, A-AGG14, A-AGG16 (aggregates) | cbsnews, cryptobriefing, news.kalshi.com, skbi.smu.edu.sg, natlawreview, schiff.senate.gov, gamblingcommission, arynews, news.bloomberglaw | snippet only |
| 3 GitHub repositories (InsiderTradingTracker, prophetwatch, polymarket-vandyke-receipts) | github.com | public, but not cloned in this run (time) |

## 9. Contradictions (`staging/contradictions_A.csv`, 7 rows; claims unedited)

| id | case | field | source 1 | source 2 |
|---|---|---|---|---|
| A-CX001 | teleprompter (CFTC 26-06) | trading period | release 9289-26: 2025-12 to 2026-02 | order and KDA-2026-0011: to 2026-03 |
| A-CX002 | SOTU (CFTC 26-05) | profit | CFTC order 17,569.98 | Kalshi notice 17,839.57 |
| A-CX003 | SOTU (CFTC 26-05) | first trade | CFTC: 2026-02-12 | Kalshi: from 2026-02-02 |
| A-CX005 | soldier (DOJ) | first trade | DOJ release: Dec 27 | CFTC complaint: Dec 30 evening |
| A-CX006 | soldier (DOJ) | profit | DOJ 409,881 (all Venezuela contracts) | CFTC complaint: >404,000 on the January contract plus >5,000 on three others (scope difference) |
| A-CX007 | soldier (DOJ) | last trade | DOJ release text "through the evening of Jan. 26" | CFTC complaint: last buys 2026-01-02 evening |
| A-CX008 | Paris sensor 04-06 | amount (win) | about 14,000 (BFMTV via Decrypt) | over 16,000 (Cointelegraph) |

A-CX004 was withdrawn before commit because it was not a contradiction.

## 10. v1 aggregate and split check (against the PROTOCOL_v2 section 2 table)

- **kalshi-candidate-own-race:** confirmed as 7 notices, now 7 A file rows, one per candidate and race. All of them are E1.
- **kalshi-sotu-attendance, kalshi-teleprompter-2026:** each confirmed as 2 file rows (exchange notice and CFTC order) sharing one `actor_event_venue_key`.
- **maduro-2026-01, google-yis-2025:** each now has a DOJ row and a CFTC row on the same key. A found no other actor-level file.
- **us-iran-strike-2025-06 (v1):** ACDC separates at least 3 actors (0xoracle, 0xc0a, Skoobidoobnj), so the v1 case splits by actor. 0xoracle and 0xc0a share a funding route, but ACDC does not call them one cluster.
- **nobel-peace-2025:** the repository separates the A-B-C group, the D component, a dormant account and a No-then-Yes buyer. All four are kept as non-positive context or hard negatives. The v1 owner-key cluster stays the positive actor.
- **Aggregates:** 16 A aggregate rows, of which 6 are read and 10 snippet-only. A-AGG14 (Kalshi: more than 400 suspicious trades flagged in 2026, some passed to the CFTC) should be compared with v1 `kalshi-q1/q2q3` before use. A-AGG15 and A-AGG16 are wash and manipulation context, not insider counts.

## 11. Deviations from the pre-registered plan

1. **Derived queries outside the fixed matrix:**
   - A07-d1: ACDC site search, found from an A07 hit.
   - N03-d1, N12-d1, N12-d2: follow-ups to locate readable copies.
   - N37-d1: a follow-up of a journalist lead.

   They are logged with `-d` IDs, and each derived new case is credited to its parent query for the stopping rule. L06-1 is the planned docket-template run.
2. **C01 ran as a background download** of all 1,257 CFTC releases from 34 listing pages, matched offline by the fixed terms.
3. **The ACDC classification PDF is image-only.** Its pages were rendered to PNG (pdftoppm) and read as images (`curl_pdf_page_images`).
4. **One public GitHub repository was cloned outside the insider repo** (searadacunha/polymarket-home-of-the-insiders, commit a3f7cbc), because the GitHub API was refused for repositories outside this session's scope. Its files are read-only sources and nothing from it is committed. Three other public repositories were not cloned (section 8).
5. **N38 was re-run** after a context reset, because the first run's hit count was not retained. The re-run's count is logged.
6. **Vocabulary deviations:**
   - read_via `curl_wp_api` is used on A-CL0026 and A-CL0027 (WordPress JSON API by curl), and the claims are left unedited.
   - Wallet `address_read_via` values `curl_raw`, `git_raw` and `pdf_page_image` are mapped by the build to the protocol vocabulary.
   - Screen decision `pending` is used for 7 URLs that wait for a page read.
   - Two `detected_by` values outside the list were corrected by appended case update rows (`journalist`, `tip`).
7. **R19 and R20 ran in the same batch as R13 to R18**, before the rule was re-checked after R18. Both found nothing new.
8. **Case rows are append-only**: updates are new rows, merged by the build with later non-empty values winning. For v1 cases that received A claims, the build writes `row_origin = v1_link` rows, and their titles drop v1's parentheticals, which can carry a person's name.

## 12. Rule-change proposals (none applied)

1. **Actor-level grouping table.** Many files share one `actor_event_venue_key` (SOTU, teleprompter, Maduro, Google). Have the build emit `actor_cases_A.csv`, one row per key with the best grade over its files, so benchmarks never double-count a trader.
2. **Resolution tampering as its own conduct type.** This run found:
   - physical tampering with a resolution sensor (Paris weather);
   - artificial streams in settlement data (Kalshi music markets);
   - threats to and attempted bribery of the journalist whose report resolves a market.

   Proposal: give these a type `resolution_tampering`, separate from UMA-style `oracle_resolution` votes. Treat a case as `outcome_control`, which is positive, when the same actor both tampers and trades. The Paris 04-15 case (a long-shot bet minutes before the spike) is the test case.
3. **New `detected_by` values:** `market_participant` (a trader or whistleblower who spotted it) and `target` (the person pressured reports it), so that `tip` and `journalist` are not overloaded.
4. **Snippet aggregates.** State in the protocol that snippet-only aggregate rows also need a `needs_page_read` row. The build now enforces this.
5. **Screen vocabulary.** Add `pending` to screen decisions, with the rule that it must resolve to include or exclude once the page is read.
6. **read_via list.** Add `curl_wp_api`. Use the same list for wallet `address_read_via`.
7. **Names.** Say explicitly that the no-names rule covers actors and private persons. Names of event subjects (a head of state in a market title, a laureate) should be recorded only as the market title prints them, or else replaced by a descriptor. v1 case titles currently carry some of these names.
8. **Stopping-rule details.** Specify that derived queries count toward their parent in execution order. Specify that "new case" means `dedupe = new_case`, not a new claim on a v1 case. Specify that reserve queries run one at a time, with no batching past a possible stop.
9. **Network (owner decision, not a data rule).** The 24 pending reads would mostly clear with these hosts allowed: courtlistener.com, news.kalshi.com, gamblingcommission.gov.uk, thelines.com, frontofficesports.com, krdo.com, cryptobriefing.com, arynews.tv, cryptoast.fr, dlnews.com, news.bloomberglaw.com, casino.org, timesofisrael.com, polygonscan.com and dune.com. Running the GitHub clones of the three listed repositories would clear the rest.

## 13. Follow-up pass 1 (2026-12-01, `phase = followup1`)

Scope:
- Re-test access for every URL in `needs_page_read.csv`.
- Read what opens, and clone the three listed public repositories as read-only sources.
- Quote-check the SOTU profit figure.
- Apply proposals 1 to 8 as staging-only amendments, plus `charge_basis`.

No new search query was run, and the stopping rule was not reopened. All 30 follow-up actions are logged in `log_A.csv` with `phase = followup1` (FU1-A01, FU1-A02, FU1-G01, FU1-R01 to FU1-R25, FU1-M01, FU1-Q01). The 220 earlier rows are marked `phase = sweep`.

### 13.1 Access re-test (`search/access_test_2.csv`, 50 rows)

| channel | opened | refused |
|---|---|---|
| curl | 1 (defirate.com) | 20 proxy CONNECT 403; 3 github.com web pages answer 403 ("repository access not enabled for this session") |
| page reader | 3 (the three GitHub repository pages) | 19 DNS not allowed |
| git clone | 3 of 3 public repositories | 0 |

The network policy is unchanged. Every news, regulator and Kalshi blog host refused in the sweep is still refused.

### 13.2 Page reads (`needs_page_read.csv`, now 25 rows with `followup1_result`)

| outcome | rows |
|---|---|
| resolved by reading | 3 (the three repositories) |
| page opens, but the item still needs a primary source | 1 (the documentary review of the artificial-streams case) |
| still blocked, stays pending | 21: the 20 original blocked rows, plus 1 Washington Examiner row (a pending screen row from D12 that had no needs row until now) |

- **ESCFent/InsiderTradingTracker** (first commit 2026-08-09T01:12:27Z) → **new positive case** `a-gh-eurovision-2027-host-burgas` (E5, read).
  - The repository alleges that one Polymarket account, which had traded only small amounts, bet thousands on Burgas hosting Eurovision 2027.
  - The account's address (full 40-hex) is in the tracker's code; its handle is a personal name and is withheld.
  - Gamma API market metadata (not trades) shows Burgas resolved Yes, with `closedTime` 2026-08-13T14:36:48Z. The flag therefore predates resolution by about 4.5 days. The commit date is set by the author and is not an independent timestamp.
  - The repository holds no amounts or trade times, so the grade is E5, not E4.
- **x-pertknight/polymarket-vandyke-receipts** → new claim A-CL0055 (**E4**) on the soldier case.
  - The repository reconciles 17 transactions to the charging documents. The full address equals the v1 wallet.
  - 13 buys run from 2025-12-27T05:05:41Z to 2026-01-03T02:58:25Z. The first "Maduro out" buy is at 2025-12-31T00:20:15Z.
  - The redemption comes 4h20m49s after the about 4:21 AM ET announcement. Net is 409,880.95.
  - Two document transfer figures do not reconcile (98.39 and 393.71).
  - I read the data files; the repository's code was not run.
  - This closes two earlier contradictions with new rows: A-CX011 shows the Dec 27 and Dec 30 first-trade dates refer to different contracts, and A-CX012 shows no buy after Jan 2, against the release text "Jan. 26".
  - The case rows' trade times now carry these exact UTC times.
- **JohnGarrisonDev/prophetwatch**: an anomaly-alert tool for Kalshi with heuristics only; it names no case. Excluded as `AUTOMATED_ALERT`, which resolves its pending screen row.

The screen file stays append-only. The effective decision (`staging/screen_effective_A.csv`) moved from 6 pending URLs to 4: the poker-finale leak, the reporter's own-exposé bet, the DL News resolution disputes, and the Washington Examiner item.

### 13.3 Quote check, SOTU (CFTC Docket 26-05)

The CFTC order states these figures (the respondent's name is replaced by [Respondent]):

- Summary: "In the early hours of February 25th, [Respondent] exited his No position, making a profit of $14,390.57."
- Facts: "Later that day, [Respondent] then exited his Yes position, selling all 30,874 contracts and profiting $3,448.43."
- Facts: "In the early hours of the following day, February 25th, [Respondent] exited his No position and made a total profit of $14,390.57."
- Sanction: "Orders Respondent to disgorge profits related to his unlawful trading of the SOTU event contract totaling seventeen thousand, five hundred and sixty-nine dollars and ninety-eight cents ($17,569.98)".
- Kalshi notice KDA-2026-0006: "profiting $17,839.57 in the Target Markets".

What this establishes:
- **$17,569.98 is the ordered disgorgement, not a stated profit.** The order states two trading profits: 3,448.43 on the Yes exit and 14,390.57 on the No exit. Their sum, 17,839.00, is 0.57 from Kalshi's 17,839.57.
- The order does not say how 17,569.98 is built. It is 269.02 below the sum of the two stated profits, and no breakdown is given, so none is inferred.
- **Corrections**, all new rows, with A-CL0006, A-CL0015 and A-CX002 unedited:
  - claim A-CL0054 (E1), the quotes above;
  - A-CX009, the amount in A-CL0015 is the disgorgement, not a profit;
  - A-CX010, the like-for-like comparison 17,839.00 vs 17,839.57, which supersedes the unlike comparison in A-CX002.

### 13.4 Amendments applied (staging only)

`PROTOCOL_v2.md` gains a dated section, "Amendments after searcher A (results-motivated), 2026-12-01" (AM1 to AM10), appended after section 10. Sections 1 to 10 are byte-identical to b314059, and `queries_v2.csv` is untouched. The section says searcher B runs the b314059 protocol, and it contains no case results.

`build_staging_A.py` now:
- writes **`actor_cases_A.csv`**: 41 actor rows from 45 case rows; 4 actors have two files each (SOTU, teleprompter, soldier, Google);
- uses **`resolution_tampering`**, applied to 4 cases: the two Paris sensor days, the journalist-pressure case and the artificial streams. No read source says the bettor was also the tamperer, so none becomes `outcome_control`;
- accepts the **`market_participant`** and **`target`** detection values (the artificial-streams case and the journalist-pressure case);
- uses a **`read_via`** list that includes `curl_wp_api`, and validates wallet `address_read_via` against the same list;
- accepts **screen `pending`**: it computes the effective decision per URL and fails if a pending URL has no needs row;
- requires snippet aggregates to have needs rows;
- requires a `phase` on every log row;
- adds **`charge_basis`** on 15 of 16 official file rows, quoted. The DOJ Google complaint is blank because it was never read in v2. For the DOJ soldier row, the release was read, not the indictment, and the field says so.

### 13.5 Source concentration of positives

New positive cases (`dedupe = new_case`, positive conduct): 13.

| source family | new positives | share |
|---|---|---|
| ACDC (Anti-Corruption Data Collective; 2 of the 8 relayed from the press) | 8 | **62%** (largest) |
| press (snippet only) | 2 | 15% |
| UK Gambling Commission (snippet only) | 1 | 8% |
| PANews | 1 | 8% |
| GitHub repository | 1 | 8% |

Of the 10 new positives read at page level, 8 come from ACDC (80%). The new positive set therefore rests largely on one analyst organisation's briefings.

All positive actor rows (`actor_cases_A.csv`): 24. These are the 13 new actors plus 11 rows that add official files to v1 actors.

| source family | positive actors | share |
|---|---|---|
| Kalshi disciplinary notices | 8 | 33% (tied largest) |
| ACDC | 8 | 33% (tied largest) |
| CFTC + DOJ | 2 | 8% |
| press (snippet) | 2 | 8% |
| CFTC + Kalshi notice | 1 | 4% |
| UK Gambling Commission (snippet) | 1 | 4% |
| PANews | 1 | 4% |
| GitHub repository | 1 | 4% |

Wallet evidence for every positive. This counts A's wallet rows only; v1 already holds 12 addresses for maduro-2026-01 and 1 for google-yis-2025. Kalshi actors have no on-chain address by design.

| positive (actor) | family | grade / status | wallet in A |
|---|---|---|---|
| a-gh-eurovision-2027-host-burgas | GitHub repository | E5 read | **full** |
| a-panews-beast-games-s2-0xa1f3 | PANews | E5 read | **full** |
| soldier (CFTC 26-cv-3369 + DOJ) | CFTC + DOJ | E2 read (+E4 claim) | **full** (matches v1) |
| a-acdc-iran-strike-2025-06-0xoracle | ACDC | E5 read | prefix (0x88e6) |
| a-acdc-iran-strike-2025-06-0xc0a | ACDC | E5 read | prefix (0xc0a) |
| Google engineer (CFTC 26-cv-4419 + DOJ) | CFTC + DOJ | E2 read | prefix (funding wallet 0xAf6); v1 holds 1 full |
| a-acdc-iran-strike-2025-06-skoobidoobnj | ACDC | E5 read | none (handle only) |
| a-acdc-ky04-poll-wallet-a, a-acdc-ky04-poll-wallet-b | ACDC | E5 read | none |
| a-acdc-kalshi-maine-senate-dropout-2026-07 | ACDC | E5 read | none (Kalshi) |
| a-kalshi-fake-pollster-trades-2026 | ACDC | E5 read | none (Kalshi) |
| a-portugal-presidential-2026-surge | ACDC | E5 read | none |
| a-kalshi-press-secretary-appointment-2026-10 | press | E6 pending | none (Kalshi) |
| a-uk-2026-chancellor-appointment-bets | press | E6 pending | none (bookmakers) |
| a-uk-2024-election-date-former-mp | UK Gambling Commission | E6 pending | none (bookmakers) |
| 7 Kalshi own-candidacy notices, the YouTube-channel employee notice, the teleprompter operator (notice + CFTC order) | Kalshi / CFTC | E1 read | none (Kalshi) |

Totals: new positives have 2 full, 2 prefix and 9 none. Positive actors have 3 full, 3 prefix and 18 none. Only 3 positives in A carry a full address, and only 1 of those (the soldier) also has an official file.

### 13.6 Before and after

| item | after sweep (a1cf045) | after follow-up 1 |
|---|---|---|
| case rows / new_case | 44 / 23 | 45 / 24 |
| new positive cases (read) | 12 (9) | 13 (10) |
| actor rows (AM1) | not built | 41 (24 positive) |
| claims | 53 (E1 17, E2 6, E4 5, E5 20, E6 5) | 56 (E1 18, E2 6, E4 6, E5 21, E6 5) |
| wallet rows (full / prefix; v1 matches) | 17 (12 / 5; 1 full + 1 masked) | 19 (14 / 5; 2 full + 1 masked) |
| contradictions | 7 | 11 |
| aggregate disclosures | 16 | 16 |
| needs_page_read rows (resolved) | 24 (0) | 25 (3) |
| screen rows; effective pending URLs | 150; 6 | 153; 4 |
| log rows | 220 | 250 (30 `followup1`) |
| conduct `oracle_resolution` / `resolution_tampering` | 4 / 0 | 0 / 4 |
| `charge_basis` filled | (field absent) | 15 |

Still open:
- 22 needs rows. 21 are blocked by the network policy (hosts as in section 8, plus washingtonexaminer.com), and 1 needs a primary source.
- The DOJ Google complaint and the soldier indictment themselves remain unread.

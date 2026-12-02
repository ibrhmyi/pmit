# PMITC v2.0 search protocol (searcher A)

Version 2.0-A, written and committed 2026-11-30, before the first search query of the v2 sweep. It covers case-finding and extraction only (no benchmarks, no model work, no rebuild of v1 tables). The v1 rules in `dataset/PROTOCOL.md` apply unless this file says otherwise. Changes after the first search are added at the end as dated amendments, with the reason, and never edit the text above them.

The owner set the defaults in section 4; the owner may change them.

## 1. Purpose

Collect documented cases of insider trading on prediction markets, as data to understand how insiders on prediction markets behave (what they trade, when, how much, how they are found) and to detect them in live markets. Detection value decides priorities: wallet-level evidence, exact trade and news times, how the case was detected, and cases that were flagged and then cleared (hard negatives).

## 2. Unit of collection

- **Case:** one alleged actor (one person, or one account cluster that a source says is under common control) x one information event (the fact the trades anticipated) x one venue.
- **Enforcement files.** Each enforcement file (a CFTC order or complaint, a court docket, a Kalshi or other exchange disciplinary notice, a police or court statement) is its own case row. Where two files concern the same actor, event and venue (for example a regulator's order and an exchange notice on the same trader), each is its own row and both carry the same `actor_event_venue_key`, so users can collapse them; benchmark grouping must use that key.
- **Aggregate statements** ("200 investigations", "referred nearly 100 wallets", a screen that flags thousands of wallets) are `aggregate_disclosure` rows in `staging/aggregate_disclosures_A.csv`, never cases.
- **Claims** keep the v1 definition (one statement, by one source, at one time). Many claims can describe one case.

### v1 cases this rule would split or reclassify (from the v1 tables only; v1 is not edited)

| v1 case_id | Why | Would become |
|---|---|---|
| kalshi-candidate-own-race | 7 separate Kalshi notices (2026-02-25 notice (2), KE-2026-0003, KDA-2026-0004, -0005, -0007, -0008, -0009) on different candidates and races | one case per notice (7+) |
| kalshi-teleprompter-2026 | Kalshi notice KDA-2026-0011 and a CFTC settlement on the same actor and event | 2 file rows, one actor_event_venue_key |
| kalshi-sotu-attendance | Kalshi notice KDA-2026-0006 and CFTC release 9276-26 on the same actor and event | 2 file rows, one key |
| maduro-2026-01 | DOJ indictment and CFTC complaint on the charged actor (2 files); analyst-flagged wallets that are not the charged actor's are other actors | 2 file rows for the charged actor + one case per other alleged actor or cluster |
| google-yis-2025 | DOJ and CFTC files on the same actor | 2 file rows, one key |
| gemini3-release-2025 / google-yis-2025 | already split by event in v1 | unchanged |
| bubblemaps-military-cluster | one cluster, three information events (strike, Khamenei, ceasefire) | one case per event |
| iran-military-trader-967k | one trader, many Iran military events since 2024 | one case per event |
| kpmg-earnings-2025-26 | one cluster, many separate earnings releases | one case per earnings event |
| world-cup-2026-06 | one cluster, several match markets | one case per match event |
| tweet-count-self-2026-03 | weekly post-count events | one case per weekly event (manipulation, not positive) |
| us-iran-strike-2026-02-28 | several actors (fresh wallets flagged separately, a 38-proxy cohort) | one case per actor or cluster |
| us-iran-ceasefire-2026-04-07 | at least 50 fresh accounts, not shown to be one cluster | one case per actor or cluster; the count statement becomes aggregate |
| openai-gpt52-2025-12 | four accounts (press) and one employee fired (employer finding) | one case per actor |
| nobel-peace-2025 | one owner-key cluster plus separately reported accounts | one case per actor or cluster |
| nvidia-ceo-return-2026-11 | two venues (Kalshi, Polymarket) | one case per venue |
| survivor-50-2026 | two venues | one case per venue |
| israel-strike-2025-06-week | 13 users | aggregate statement unless actors are separable |
| solidus-multichain | several clusters | one case per cluster |
| kalshi-q1-2026-aggregate, kalshi-q2q3-2026-aggregate, polymarket-referrals-aggregate, midterms-2026, campaign-staff-bets, nyt-80-accounts, openai-markets-aggregate | aggregate statements | aggregate_disclosure rows |
| acdc-orcas, inca-digital-39, mitts-ofir-composite, polysights-flags-aggregate | rule-based screens | aggregate_disclosure rows (screen type) |

## 3. Conduct

- **Positive conduct** (`is_positive_conduct = true`): trading on material non-public information about the outcome (`conduct_type = insider_mnpi`), or trading by someone who can control or influence the outcome (`conduct_type = outcome_control`, for example a candidate trading their own race or a person trading on their own planned action).
- **Manipulation** (`conduct_type = manipulation`): trading to move a market the trader can affect without trading on MNPI, or as the source charges it (for example a regulator order that calls it manipulative). Kept, not a positive.
- Other families are kept but are not positives: `wash_or_self_trading`, `oracle_resolution`, `public_data_leak` (information reachable by the public before the announcement), `unclear`.
- Where a source's charge and its facts differ, `conduct_type` follows the charge of the strongest official document read; the difference goes in `notes`.

## 4. Scope (owner defaults; the owner may change these)

- **Venues and tiers** (`venue_tier`):
  - `crypto_prediction_market`: Polymarket (international), Limitless, Myriad, Drift BET, Azuro, SX Bet, Augur/Omen, others found.
  - `regulated_event_contract`: Kalshi, Polymarket US, Crypto.com, ForecastEx/IBKR, Robinhood, Coinbase, CME, PredictIt, Railbird and other designated contract markets or no-action venues found.
  - `betting_exchange`: betting exchanges and bookmakers on political or novelty markets (a separate tier).
- **Out of scope:** sports-betting insider cases on sportsbooks or bookmakers (athletes, officials or staff betting on sports outcomes): logged as excluded, `SPORTS_BETTING`. A sports-related event contract traded on a venue of the first two tiers is in scope (`event_type = sports_adjacent`).
- **Window:** events and claims from 2020-01-01 to 2026-11-30 (the freeze). Anything first seen with a claim date after the freeze goes to `search/intake_after_freeze.csv` (weekly intake), not into the sweep.

## 5. Evidence grades and reading rules

- **READ** means the page or document text was opened: by `curl` from the build container (HTML, or PDF converted to text) or by the page-reader tool. `read_via` records which. A search-result title or snippet is **screening only**.
- **E1-E3** need the official document read (the regulator's, court's, police's, exchange's or platform's own page, release, order, notice or filing). If only a press page describing it was read, the claim is graded on what was read (E5 for a journalist report), `grade_if_confirmed` holds the official grade, and `status = pending_official_read`.
- **E4** needs transaction-level evidence read: transaction hashes, or wallet + market + amounts + times, in the read page (a press article that reproduces an analyst's addresses, markets, amounts and times counts).
- **E5, E6** as in v1 (pattern claim without transaction-level links; rule-based flag).
- **Snippet only:** `read_level = snippet`, `status = pending_page_read`, `evidence_grade` no higher than E6 (`grade_if_confirmed` holds the provisional grade), and the row is listed in `search/needs_page_read.csv`.
- No bot protection, paywall or login is worked around. A blocked page stays pending.
- Addresses are copied exactly as published and checked for `0x` + 40 hex characters; a prefix stays a prefix. Addresses read through the page-reader tool (a model transcription) are marked `address_read_via = page_reader` and need a raw-text re-check before any use; addresses from raw curl text are `curl_raw`.

## 6. Inclusion and exclusion reason codes

A search result is **screened** (gets a row in `search/screen_A.csv`) when its title or snippet names a specific alleged case, account, wallet, cluster, enforcement file or market with a described trading pattern on a prediction market. Results that name none (explainers, policy, ads, generic risk) are counted in the query log (`n_hits` minus `n_screened`) and not listed.

Include (decision `include`):
- `INC_OFFICIAL`: official enforcement or inquiry document about a specific case.
- `INC_PLATFORM`: platform or exchange statement about a specific case.
- `INC_ONCHAIN_TX`: analyst or press with transaction-level evidence.
- `INC_PATTERN`: analyst or journalist pattern claim about a specific subject.
- `INC_CLEARED`: a flagged case later cleared or disputed (hard negative).
- `INC_MANIPULATION`: manipulation or other non-positive family (kept, not positive).
- `INC_BETTING_EXCHANGE`: case on the betting_exchange tier.
- `INC_AGGREGATE`: aggregate statement (goes to aggregate_disclosures, not cases).
- `INC_EXISTING_NEW_INFO`: a v1 case, with a new claim that adds a stronger grade, wallets, market identifiers or times.

Exclude (decision `exclude`):
- `SPORTS_BETTING`: sportsbook or bookmaker sports insider case.
- `NO_PREDICTION_MARKET`: no prediction-market or event-contract venue involved (for example securities insider trading only).
- `NOT_INSIDER_CONDUCT`: hacks, theft, platform fraud, unregistered-venue or licensing actions, market-design complaints, without a trading-on-information or outcome-control allegation.
- `KNOWN_V1_NO_NEW_INFO`: points to a v1 case and adds nothing under `INC_EXISTING_NEW_INFO`.
- `DUPLICATE_A`: same source content as an earlier screened row of this run (syndicated copy).
- `OUT_OF_WINDOW`: event before 2020-01-01.
- `AFTER_FREEZE`: claim date after 2026-11-30 (goes to intake).
- `ANONYMOUS`: no traceable author or outlet.
- `AUTOMATED_ALERT`: bot alert feed (v1 A2).
- `PAID_PROMO`: copy-trading or promotion.
- `RETRACTED`: the only source is retracted.
- `OPINION_ONLY`: commentary with no factual claim about the subject.
- `LAW_FIRM_SECONDARY`: law-firm roundup; used only to find the cited primary source, never cited as evidence.
- `HYPOTHETICAL`: proposed rule, bill or hypothetical example, no actual case.

## 7. Query matrix and stopping rule

- The fixed matrix is `search/queries_v2.csv` (columns `query_id, block, order, source, channel, query, language, years, notes`), written before any search. Channels: `web_search` (search engine, results are screening only), `direct_listing` (an official index read in full and filtered by fixed terms), `api_search` (GitHub and Hugging Face search APIs), `anchor_read` (a named document and every document it links), `derived` (a template run once per item found, for example each docket number cited in a read release; each run is logged with the parent query id).
- Queries run in `order`. Page reads and extraction are scheduled by priority: (1) on-chain cases with wallets, (2) cases from sources other than Bubblemaps/ZachXBT and event types v1 lacks (corporate, awards, entertainment, legal rulings, crypto projects, sports-adjacent event contracts), (3) official cases without wallets, (4) flagged-then-cleared cases, (5) cases from the last 90 days.
- **Stopping rule:** the core block is done AND the last 10% of executed queries (by execution order, rounded up) produced no new case. If that 10% produced a new case, reserve queries (`block = reserve`) run in order, and the rule is re-checked after each; if the reserve is exhausted first, the report says the rule was not met.
- Every executed query is logged in `search/log_A.csv` (`utc, query_id, source, query, n_hits, n_screened, n_included, n_excluded, notes`), misses included. A query that cannot run (blocked host) is logged with `n_hits` empty and the reason.
- A result URL is screened once; when it reappears in a later query it counts in `n_hits` only, and the note says `repeat`.

## 8. Extraction (staging only, `dataset/v2/staging/`)

- `cases_A.csv`: v1 case columns where they apply (`case_id` = `case_key`, title, category, platform, family, case_grade, grades_present, event_date, precisions, first_claim_date, n_claims, n_sources, n_wallet_addresses, max_amount_claimed_usd, amounts_disagree, investigation_outcome, status_note) plus: `venue, venue_tier, conduct_type, is_positive_conduct, information_type` (`classified_government`, `corporate_confidential`, `outcome_control`, `leak`, `unknown`), `event_type`, `detected_by` (`platform_surveillance`, `regulator`, `onchain_analyst`, `journalist`, `self_disclosure`, `tip`, `unknown`), `detection_method` (one line, from the source), `first_trade_utc, last_trade_utc, news_utc, news_utc_source1, news_utc_source2, first_flag_utc, first_flag_source, amount_usd, amount_type` (profit, stake, penalty, payout, volume), `outcome_of_case, read_level, status, actor_event_venue_key, enforcement_file_id, dedupe` (`new_case`, `new_claim_existing_case`, `duplicate`), `v1_case_id`.
- `claims_A.csv`: v1 claim columns plus `post_url, read_level, read_via, status, grade_if_confirmed, dedupe, v1_claim_id`. Claim ids are `A-CL0001...`; case keys start with `a-`.
- `wallets_A.csv`: `wallet` exactly as published, `address_valid_40hex`, `prefix_only`, `handle` (only if the source gives it), `case_key, claim_id, source_url, address_read_via, market_slug, condition_id, v1_match, notes`.
- `aggregate_disclosures_A.csv`, `contradictions_A.csv` (v1 contradictions columns), `kalshi_file_numbers_A.csv` (every Kalshi file number seen, with gaps listed as possible unpublished cases).
- Dedupe against v1 `release/data/cases.csv` and `claims.csv`: every case and claim row is marked `new_case`, `new_claim_existing_case` or `duplicate` (with the v1 id).
- **Names and identity.** No personal names in any data field (role descriptors only, for example "US Army service member"); names may appear only inside a source URL. No identity work: no wallet is linked to a person, or a person to a wallet, beyond what the source itself states. Every label is an allegation ("flagged by <source>"). Claims are never edited; contradictions become rows in `contradictions_A.csv`. Platform handles are recorded only as published, in `subject` or `handle`; a handle that is a person's real name is replaced by a role descriptor.
- No API tokens are used, requested or stored.

## 9. Independence

A second searcher (B) runs the same matrix blind to searcher A's results. No case result is written into this file or into the query matrix. A's results live only in `search/log_A.csv`, `search/screen_A.csv`, `search/report_A.md` and `staging/*_A.csv`.

## 10. Environment (from the access test, `search/access_test.csv`, before the sweep)

From this build environment: `cftc.gov`, `justice.gov` (pages without query strings), the `kalshi-public-docs` S3 bucket, `docs.polymarket.com`, the Gamma API, GitHub and Hugging Face APIs, and a few crypto outlets open by `curl`; the page-reader tool also opens some news sites (The Block opened). CourtListener, news.kalshi.com, kalshi.com, polymarket.com, X, SEC, NFA, congress.gov, gov.il, UK regulators, most national press and Bloomberg are refused by the environment's network policy. Sources on refused hosts can only be screened from search-result text and stay `pending_page_read`. This biases graded rows toward CFTC, DOJ, Kalshi notices and the open crypto press.


## 11. Merge rules (results-motivated: written after both sweeps)

Dated 2026-12-01, committed before merging any staging rows on `claude/pmitc-v2-merge` after both independent sweeps (`claude/pmitc-v2-search` at `c60d133` and `claude/pmitc-v2-search-b` at `1f3545c`) finished. Lines 1–125 above are unchanged.

### 11.1 Adoption of Searcher A proposals 1–8 (`search/report_A.md` §12)

1. **P1 — Actor-level grouping table (`merged/actor_cases.csv`):** The merged release emits one row per `actor_case_id` (`actor x event x venue`), taking the strongest read grade across its constituent enforcement files and claims so downstream benchmarks never double-count an actor across parallel dockets or notices.
2. **P2 — `resolution_tampering` conduct type:** Physical interference with a resolving sensor or data feed, artificial streaming in settlement data, and threats or bribery directed at a resolving reporter take `conduct_type = resolution_tampering`, separate from governance-vote disputes (`oracle_resolution`). Under R4 below, `resolution_tampering` is positive (`is_positive_conduct = true`) only when the same actor also traded.
3. **P3 — Extended `detected_by` vocabulary:** Add `market_participant` (a trader or whistleblower who spotted the anomaly) and `target` (the pressured resolution source who reported it) alongside `platform_surveillance`, `regulator`, `onchain_analyst`, `journalist`, `self_disclosure`, `tip`, and `unknown`.
4. **P4 — Snippet-only aggregates:** Snippet-only `aggregate_disclosure` rows must also have a corresponding pending row in `needs_page_read.csv` until their page is opened.
5. **P5 — Screen `pending` state:** `pending` is a valid interim screening status for URLs awaiting a page read and resolves to `include` or `exclude` once the page text is opened.
6. **P6 — Unified `read_via` vocabulary:** Add `curl_wp_api` (WordPress REST JSON read by `curl`) and use the unified `read_via` vocabulary (`curl`, `curl_raw`, `curl_pdf`, `curl_pdf_page_images`, `curl_wp_api`, `git_clone`, `page_reader`, `v1_archived`, `snippet`) across both claims and wallets.
7. **P7 — Scope of the no-names rule:** The prohibition on personal names in data fields covers alleged actors, defendants, disciplined traders, and private persons (role descriptors only; names may appear only inside source URLs). Public figures who are the subject of a market (for example a head of state or award nominee) may appear only as printed in the public market title or via a role descriptor.
8. **P8 — Stopping-rule mechanics:** Derived (`-d`) queries count at their parent query's position in execution order; "new case" in the stopping rule means `dedupe = new_case` (not a new claim on an existing v1 case); reserve queries evaluate sequentially without batching past a stopping point.

### 11.2 Legal charge label vs conduct classification

- **`charge_basis`:** Records the regulator's, court's, or exchange's own legal label, quoted verbatim from the official document where available, and kept separate from `conduct_type`.

### 11.3 Adjudication rules (R1–R5)

- **R1 (Positive):** A case is positive (`is_positive = true`) only if at least one claim has `stance` equal to `alleges` or `confirms` (not `neutral` or `context`, and not `disputes`) and `conduct_type` is `insider_mnpi` or `outcome_control` (or `resolution_tampering` when the same actor also traded, per R4 and Proposal 2).
- **R2 (Grades):**
  - `E4` applies only if the source itself shows transaction-level evidence (`tx` hashes, or wallet + market + amount + time).
  - A rule screen or pattern table is `E6`.
  - A press report of an official document is `E5` until the document itself is read; once read, the claim takes `E1`–`E3` according to the document (`E1` final order, conviction, guilty plea, or exchange disciplinary sanction; `E2` indictment or civil enforcement complaint; `E3` official investigation order, police probe statement, or regulatory/congressional inquiry document). Unopened search-snippet rows stay capped at `E6`.
- **R3 (Unit):** One `actor_case` per alleged actor (or linked account cluster) x information event x venue:
  - Enforcement files, disciplinary notices, orders, dockets, and press reports about the same actor, event, and venue are claims under that `actor_case`.
  - Defendants charged together in one proceeding are one `actor_case` with `n_actors` recording the defendant count.
  - A split of a v1 case is a new `actor_case` only if the source separates the actors.
- **R4 (Conduct):**
  - `outcome_control` is positive;
  - `manipulation` without MNPI or outcome control is not positive;
  - `resolution_tampering` is positive only if the same actor also traded.
- **R5 (`KDA-2026-0010`):** `KDA-2026-0010` (account access / self-trading) is not a positive (`is_positive = false`).

## 12. Merge-correction amendments (results-motivated: written after the lead audit)

Dated 2026-12-01 22:10 ART (2026-12-02T01:10Z), committed on `claude/pmitc-v2-merge` (parent `0ac1897`) **before** `merged/build_merged.py` is changed or re-run. These rules were prompted by the lead audit `dataset/logs/review_v2_merge.md`, so they are **results-motivated**, not pre-registered. Sections 1–11 above are unchanged.

### 12.1 (a) Ingest of Searcher A follow-up pass 1 (`origin/claude/pmitc-v2-search` @ `41f077a`)

1. The merge reads Searcher A's staging and search files as of `41f077a` instead of `c60d133`. (After the repository's author rewrite, `41f077a` is mapped to `22a839e` in `docs/pmitc-lead/COMMIT_ID_MAP.csv`; `git diff 41f077a 22a839e` is empty, so the content is identical.) The A-side files under `dataset/v2/staging/` and `dataset/v2/search/` are copied from `41f077a` as files (no merge commit, so no rewritten-away commit enters this branch's history). Searcher B stays on `1f3545c`.
2. Rows added by the pass: claims `A-CL0054`–`A-CL0056`, contradictions `A-CX009`–`A-CX012`, two `wallets_A.csv` rows, one case row (`a-gh-eurovision-2027-host-burgas`), which gets a `merge_match.csv` row mapping it to the existing actor_case `eurovision-2027-host-city-0xe9bc`.
3. **Duplicate claims across merge passes.** When an incoming claim reports the same source document, same subject and same facts as a claim already in `merged/claims.csv`, the incoming row is still written (claims are never dropped or edited) with `duplicate_of` = the earlier merged claim id and a `merge_note`; it is excluded from all per-actor_case aggregation (`n_claims_v2`, grades, stances, `amounts_disagree`) and from claim counts reported as unique claims. Applied to `A-CL0055` (duplicate of `M-CL0004`, x-pertknight receipts repository) and `A-CL0056` (duplicate of `M-CL0003`, ESCFent tracker repository). `A-CL0054` (CFTC order quote check) is not a duplicate and is aggregated normally.
4. **Follow-up cases are not sweep rows.** A case first created in a follow-up pass (here only `a-gh-eurovision-2027-host-burgas`) counts toward `found_by` but never toward `in_sweep_overlap`/`sweep_bucket` or any capture-recapture estimate (same treatment as B's post-matrix extras).
5. **Amount type when an official document states both profit and disgorgement.** `amount_type = profit` uses the trading profit the document states; an ordered disgorgement figure is recorded in `notes`, never as profit. Where two official documents state profits that differ, `amounts_disagree = true` and both figures stay in `contradictions.csv`. Applied to `kalshi-sotu-attendance` (overturns `ADJ-017`: CFTC order profits 3,448.43 + 14,390.57 = 17,839.00 vs Kalshi 17,839.57; 17,569.98 is disgorgement).
6. Searcher A's own amendments AM1–AM10 (written at `41f077a` after section 10 of A's copy) are reproduced verbatim in 12.4 for traceability. They governed A's staging build only; where they differ from section 11 (for example AM2 on `resolution_tampering` positivity vs P2/R4), section 11 governs the merged tables.

### 12.2 (b) Snippet-only rows cannot be positive

A merged actor_case may have `is_positive = true` only if, in addition to R1, at least one of its non-duplicate claims with `read_level` in {`page`, `page_v1`} (or, for `existing_v1_actor_case` rows, a v1 claim) has `stance` in {`alleges`, `confirms`}. A case whose only `alleges`/`confirms` claims are snippets (read_level `snippet`, grade capped at E6) gets `is_positive = false` and `status = pending_page_read`, keeps its row and its `needs_page_read.csv` rows, and is re-graded only when a page is actually opened and a new page-level claim is added. A page-level claim with `stance = neutral` or `context` (for example a rule-screen table) does not satisfy this rule. Applied via `ADJ-047`–`ADJ-049` (`inca-thailand-cambodia-2025-07`, `inca-biden-dropout-2024-07`, `inca-dior-director-2025`).

### 12.3 (c) One actor_case per wallet row

`merged/wallets.csv` holds one row per (`wallet`, `actor_case_id`) pair; `actor_case_id` is a single value that must exist in `merged/actor_cases.csv` (no semicolon lists). A wallet a source links to k actor_cases gets k rows. Reports give both the row count and the count of distinct addresses. Every `actor_case_id` in `claims.csv`, `wallets.csv` and `contradictions.csv` must join to `actor_cases.csv`; the only allowed blanks are documented aggregate-level rows (`B-CL0111` reclassified to `aggregate_disclosures`; `M-CX002` on aggregate `A-AGG14`).

### 12.4 Searcher A amendments AM1–AM10 (verbatim from `41f077a`, staging only)

- **AM1. Actor-level table.** The build writes `staging/actor_cases_A.csv`: one row per `actor_event_venue_key`. Case rows without a key are keyed by their own `case_id`. Each row carries the files it groups, the best grade over them, the union of grades, conduct, positivity, venue, event type, first and last trade times, and wallet counts. Benchmark grouping uses this table, so one trader is never counted once per file.
- **AM2. `resolution_tampering`.** A new `conduct_type` for interference with what a market resolves on. It covers: physical interference with a measuring device; artificial activity in the data used to settle a contract; threats, pressure or offers aimed at the person or body whose report resolves the market. It is kept and is not positive. It is separate from `oracle_resolution`, which stays for votes and disputes inside the resolution mechanism itself. When the read source states that the same actor both interfered and traded, the case is `outcome_control`, with `information_type = outcome_control` (positive). A bet placed near a tampering event, without the source saying it is the same actor, stays `resolution_tampering`.
- **AM3. `detected_by`.** Two values are added: `market_participant`: a trader or other participant who spotted the conduct and raised it, including whistleblowers; `target`: the person or body that was pressured or approached reports it. `tip` stays for tips passed to a platform or authority by anyone else.
- **AM4. Snippet aggregates.** A snippet-only `aggregate_disclosure` row needs a `needs_page_read.csv` row (with `case_key` = `agg_id`), like a snippet claim.
- **AM5. Screen decision `pending`.** `screen_A.csv` may record `decision = pending` (reason `PAGE_READ_QUEUED` or blank) when the page read is queued. A pending URL is resolved by appending a new row for the same URL with a follow-up `query_id` and `include` or `exclude`; rows are never rewritten. The effective decision is the last row for the URL. A URL stays pending only while its page cannot be read.
- **AM6. `read_via` vocabulary.** The `read_via` list gains `curl_wp_api` (a WordPress JSON API read by curl). `address_read_via` uses the same list plus `page_reader`. What section 5 calls `curl_raw` is recorded as `curl` (HTML text) or `curl_pdf` (PDF text).
- **AM7. Names.** The no-names rule covers actors and private persons. The name of an event's subject (a head of state, a nominee, an award winner) may appear only inside a market title exactly as the market prints it; elsewhere a descriptor is used. Titles copied from v1 lose parenthetical names.
- **AM8. Stopping rule details.** A derived query counts toward its parent in execution order. "New case" means a row with `dedupe = new_case`; a new claim on a v1 case does not count. Reserve queries run one at a time, and the rule is re-checked before the next one starts.
- **AM9. `charge_basis`.** `cases_A.csv` gains `charge_basis`: the legal label that the regulator, court, prosecutor or exchange applies, quoted from the read official document. That is the statute, regulation or rule cited, with its heading or the charging sentence. It is separate from `conduct_type`, which stays the searcher's classification under section 3. It is blank when no official document was read, and it is never inferred.
- **AM10. Follow-up passes.** `log_A.csv` gains `phase` (`sweep` for the original run; `followup1`, and so on, for later passes). `needs_page_read.csv` gains `followup1_result` and `followup1_utc`. A follow-up pass reads queued pages and listed sources only. It does not run new search queries and does not reopen the stopping rule.

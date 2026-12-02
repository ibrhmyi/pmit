# PMITC v2.0 = more data for detection: plan (reviewer, 2026-11-30; re-aimed per owner)

> Status on 2026-12-01: steps 1-3 of section 6 are done (run 14 built v1.5.0; searchers A and B ran; the Gemini merge is on `claude/pmitc-v2-merge`). Neither v1.5.0 nor the merge has been audited. See REVIEW_STATUS.md and LEAD_AGENT_PROMPT.md for the current state and the remaining roadmap.

**Owner's purpose:** the dataset exists to understand how insiders behave and then to detect insiders in real markets now. The current data is not enough. Order: fix (run 14) → audit → ship v1.5 → v2.0 = more data.

**Goal of v2.0:** many more **independent, wallet-level, sourced and graded** cases from many different sources and event types, so that behaviour patterns and detectors can be learned and tested across cases, not on two analyst groups. Correctness gates stay; no benchmark work until the sweep is frozen.

## 0. Why (v1.4.0 baseline)
- 66 cases, 124 claims; 143 alleged positions. Grades: E1 4 (all Kalshi), E2 3, E3 10, E4 13, E5 28, E6 8.
- Two groups (Bubblemaps 114 positives, ZachXBT 10) supply 124 of 140 standard positives. Any model learns those two sources. **The binding constraint is the number of independent groups with wallet-level positives, not rows.**
- The official record grew fast in 2026, and PMITC lacked much of it or stored it as aggregates:
  - CFTC: advisory 9185-26 (25 Feb); the soldier case (9217-26, S.D.N.Y. 26-cv-3369); the Google engineer case (27 May); mention markets (9289-26, 28 Aug); SOTU attendance, manipulation (31 Jul).
  - Kalshi disciplinary notices (KE-/KDA- numbers): Feb, 22 Apr (3 candidates), Sep; 200+ investigations opened.
  - Polymarket: integrity rules (23 Mar), public referral statements. Israel charges (Feb 2026).

## 1. What data to prioritise (ranked by value for detection)
1. **Polymarket cases with named wallets** (official records citing wallets, E4 analysts with tx-level evidence, platform referrals): each gives trades, so it adds a wallet-level positive. Highest value.
2. **New source families and event types:** cases found by sources other than Bubblemaps/ZachXBT, and event types not yet covered (corporate, sports-adjacent, awards, entertainment, crypto projects, legal rulings), so folds stop being two groups.
3. **Official cases without wallets** (Kalshi notices, CFTC orders): raise the E1-E3 count and describe behaviour (amounts, timing, who), but add no wallet positives. Kalshi trades (no trader IDs) support market-level tasks only.
4. **Cleared and negative cases:** flagged-then-cleared wallets and markets (hard negatives with evidence). A detector needs to see what false alarms look like.
5. **Ongoing intake:** a weekly logged sweep for new public allegations after the freeze, so the dataset keeps growing toward live use.

## 2. Pre-registration (done: dataset/v2/PROTOCOL_v2.md, committed at 4a0ac80 before any search)
1. **Unit:** a case = one alleged actor (or account cluster) × one information event × one venue; each enforcement file is its own case; aggregate statements become `aggregate_disclosure` rows. (Merge rule R3 later refined this: files about the same actor are claims under one actor_case.)
2. **Scope:** conduct = trading on material non-public information or by someone who can control the outcome. Manipulation kept as `conduct_type = manipulation`, not a positive.
3. **Window:** 2020-01-01 to 2026-11-30 (freeze); after that, a weekly intake file.
4. **Grades:** E1-E3 need an official document read; E4 needs tx-level evidence read (tx hashes or wallet + market + amounts + times); E5/E6 as in v1.
5. **Fixed query matrix** (sources × terms × years), `search/queries_v2.csv` (195 core + 20 reserve).
6. **Two blind searcher sessions** on the same matrix (A: Claude; B: Gemini); overlap gives a capture-recapture estimate of missed cases, reported as a lower bound.
7. **Stopping rule:** matrix done and the last 10% of queries added no new case.

## 3. Sweep list (every query logged: utc, searcher, source, query, n_hits, n_screened, included, excluded + reason code)
- **Official:** CFTC press releases, advisories, staff letters, litigation; DOJ OPA + every USAO (SDNY first); SEC (log zeros); CourtListener/RECAP dockets; Kalshi notices by file number (log numbering gaps); Polymarket integrity pages, US rulebook notices, referral statements; other event-contract venues' notices (Crypto.com/CDNA, ForecastEx, Robinhood, Coinbase); NFA BASIC; Congressional records; foreign regulators (Israel, UK Gambling Commission, others).
- **Wallet-level analysts:** Bubblemaps, Lookonchain, ZachXBT, Polysights, DefiOasis, Inca Digital, ACDC, Bitquery and every other on-chain analyst found; the GitHub lists; trackers that publish wallets with timing evidence.
- **Pointers only:** law-firm roundups (mine for citations, never cite as evidence); press via the fixed matrix.

## 4. Correctness gates for every new row
- Two extractions per claim, disagreements adjudicated and logged (the A/B merge does this; its self-adjudications must be re-decided by the lead).
- Human blind check on a random sample; publish the error rate with a CI.
- Every `t_news` confirmed by two sources (earliest credible public report of what the market resolves on).
- Same naming, identity and allegation rules as v1.

## 5. Owner decisions (taken 2026-11-30 as defaults)
1. Venues: regulated event-contract venues + Polymarket + crypto prediction markets; betting exchanges/bookmakers as a separate labelled tier; sports betting out.
2. Manipulation as a separate conduct type (not positive); `charge_basis` records the regulator's own label.
3. Pull Kalshi trades for Kalshi case markets (market-level only).
4. Freeze 2026-11-30.

## 6. Order of work
1. Run 14 (v1.5.0 correctness patch) → audit → owner items (blind check, licence check, ethics OK, placeholders) → ship v1.5.0 (Kaggle public, HF, Zenodo DOI).
2. PROTOCOL v2.0 + query matrix committed. (done)
3. Searchers A and B (blind) → merge → missed-case estimate. (done, merge not audited)
4. Adjudication audit → pending page reads → blind-check sample.
5. Map to markets and trades; verify times; wallets into the tape; build tables.
6. Then the detection work on the larger base (behaviour profiles, market alarm, wallet score, forward test).

## 7. Definition of done for the "most comprehensive and correct" claim
- Coverage table against every other public list (ForesightFlow FFIC, GitHub repos, Polysights, roundups) with reasons for each exclusion, plus the missed-case estimate.
- Published extraction error rate with a CI.
- Every news time verified by two sources.
- Money-graph check of the cluster-linked wallets (confirmed or downgraded).
- A limitations section: labels are selected allegations (every alleged bet won); no trader IDs on Kalshi; unpublished enforcement is invisible.

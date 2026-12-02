# PMITC v2.0 searcher prompts (reviewer, 2026-11-30)

> Both searchers have run (A: `claude/pmitc-v2-search`, Claude; B: `claude/pmitc-v2-search-b`, Gemini, blind to A, branched from A's protocol commit 4a0ac80). Kept for the record and for re-runs.

Run in an environment where web pages open (a cloud agent that can only read search snippets produces pending rows, not evidence). Searcher A pre-registers and sweeps. Searcher B starts only after A's PROTOCOL_v2 commit is pushed, on its own branch, blind to A's results (needed for the capture-recapture estimate of missed cases).

B variant: same prompt; "SEARCHER A" → "SEARCHER B"; all `_A` file suffixes → `_B`; branch `claude/pmitc-v2-search-b` created from A's protocol commit; skip STEP 1 (use A's PROTOCOL_v2.md and queries_v2.csv as committed); add: "Do not fetch, read or look at claude/pmitc-v2-search after the protocol commit, or at any *_A file." Optional extra phase for B: queries it thinks the matrix misses go to queries_B_extra.csv and run only after the matrix, logged separately.

```
PMITC v2.0, SEARCHER A: find more documented insider-trading cases on prediction markets, aimed at detecting insiders in live markets. Repo ibrhmyi/insider.
You do case-finding and extraction only. No benchmarks, no model work, no rebuild of v1 tables.

ISOLATION (another agent is running on claude/pmitc-v1; do not interfere)
- Create branch claude/pmitc-v2-search from origin/claude/pmitc-v1 HEAD. Write ONLY under dataset/v2/. Never edit dataset/build, dataset/release, dataset/PROTOCOL.md or anything else outside dataset/v2/. Push only your branch.
- Read dataset/PROTOCOL.md (grades E1-E6, naming and identity rules, allegation wording) and dataset/release/data/cases.csv + claims.csv (what we already have). Follow the v1 rules unless this prompt says otherwise.
- Never use, ask for, or store API tokens.

STEP 0: ACCESS TEST (log it, then continue)
Try to open these: a cftc.gov press release page, a justice.gov press release, a courtlistener.com docket, news.kalshi.com, an x.com post, a theblock.co article. Record which open in dataset/v2/search/access_test.csv. A source counts as READ only if its page text was opened. Search-result snippets are SCREENING only. A row from a snippet alone gets status pending_page_read, no grade above E6, and is listed in dataset/v2/search/needs_page_read.csv. Do not work around bot protection, paywalls or logins.

STEP 1: PRE-REGISTER (commit and push BEFORE the first search)
Write dataset/v2/PROTOCOL_v2.md, dated, with:
1. Purpose: data to understand how insiders on prediction markets behave and to detect them in live markets.
2. Unit: a case = one alleged actor (or account cluster) x one information event x one venue. Each enforcement file (CFTC order, docket, Kalshi notice, police/court statement) is its own case. Aggregate statements ("200 investigations") become aggregate_disclosure rows, not cases. List the v1 aggregate cases that this rule would split (do not edit v1).
3. Conduct: trading on material non-public information, or by someone who can control or influence the outcome. Manipulation (e.g. trading to move a market you can affect without MNPI) goes in conduct_type = manipulation: kept, but not a positive.
4. OWNER DEFAULTS: venues = Polymarket (intl + US), regulated event-contract venues (Kalshi, Crypto.com, ForecastEx/IBKR, Robinhood, Coinbase, others found), crypto prediction markets (Limitless, Myriad, Drift BET, Azuro, SX, Augur/Omen, others found). Betting exchanges/bookmakers on political or novelty markets = separate tier venue_tier = betting_exchange. Sports-betting insider cases = out (log as excluded, reason SPORTS_BETTING). Window 2020-01-01 to 2026-11-30 (freeze); anything after the freeze goes to a weekly intake file, not the sweep.
5. Grades: E1-E3 need the official document READ; E4 needs transaction-level evidence READ (tx hashes, or wallet + market + amounts + times); E5/E6 as in v1.
6. Inclusion/exclusion reason codes (write the list).
7. A fixed query matrix in dataset/v2/search/queries_v2.csv (query_id, source, query, language, years), built from the sources and terms below and expanded per source BEFORE running. Stopping rule: the matrix is done AND the last 10% of queries added no new case.
8. Independence: a second searcher (B) will run the same matrix blind to your results. Do not write case results into PROTOCOL_v2.md or the query matrix.

STEP 2: SWEEP (log every query, misses included)
dataset/v2/search/log_A.csv: utc, query_id, source, query, n_hits, n_screened, n_included, n_excluded, notes. Screening decisions go in dataset/v2/search/screen_A.csv: url, query_id, decision, reason_code, case_key.
Order (official first):
- CFTC: press releases, enforcement advisories (incl. 9185-26), staff letters, litigation filings. Known anchors to confirm and extend from: the US Army service member case (9217-26 / S.D.N.Y. 26-cv-3369); the Google engineer case (27 May 2026); the mention-market case (9289-26, 28 Aug 2026); the State of the Union attendance case (31 Jul 2026, manipulation).
- DOJ: justice.gov OPA and every USAO (SDNY first). SEC: litigation releases (log zero hits).
- CourtListener/RECAP: party and full-text search (Polymarket, Kalshi, "event contract", "prediction market"), plus every docket cited in a release. No paid PACER pulls.
- Kalshi: every published disciplinary notice by file number (KE-, KDA-, any other prefix); log gaps in the numbering as possible unpublished cases. news.kalshi.com enforcement posts.
- Polymarket: integrity pages, Polymarket US rulebook disciplinary notices, public referral statements.
- Other event-contract venues: disciplinary notices. NFA BASIC. Congressional letters and hearing records.
- Foreign: Israel (court and police statements), UK (Gambling Commission/CPS; betting_exchange tier), and any other regulator found.
- Wallet-level analysts with transaction evidence: Bubblemaps, Lookonchain, ZachXBT, Polysights, DefiOasis, Inca, plus any other on-chain analyst found; the GitHub lists already used in v1; trackers that publish wallets with timing evidence.
- Law-firm roundups (HSF Kramer, DLA Piper, Skadden, Debevoise, Sidley, Foley, Willkie, MoFo, Lowenstein, DWT, others): use them to FIND citations only; never cite them as the evidence.
- Press: the fixed query matrix (EN; HE/ES/PT where relevant).
Priority within the sweep, highest value for detection first:
(1) Polymarket and other on-chain cases with wallets;
(2) cases from sources other than Bubblemaps/ZachXBT and event types v1 lacks (corporate, awards, entertainment, legal rulings, crypto projects, sports-adjacent event contracts);
(3) official cases without wallets;
(4) flagged-then-cleared cases (false alarms; they become hard negatives);
(5) cases from the last 90 days.

STEP 3: EXTRACT (staging only, under dataset/v2/staging/)
- cases_A.csv and claims_A.csv in the v1 schema, plus these detection columns:
  venue, venue_tier, conduct_type, information_type (classified_government / corporate_confidential / outcome_control / leak / unknown), event_type, detected_by (platform_surveillance / regulator / onchain_analyst / journalist / self_disclosure / tip / unknown), detection_method (one line, from the source), first_trade_utc, last_trade_utc, news_utc (two sources if possible), first_flag_utc (when the allegation was first public), amount_usd, outcome_of_case, read_level (page / snippet), status.
- wallets_A.csv: wallet addresses exactly as published in the source, with source_url and the claim_id. Market identifiers (slug, condition_id) where the source gives them.
- Dedupe against v1 cases.csv/claims.csv: mark each row new_case, new_claim_existing_case, or duplicate (with the v1 id).
- Rules: no personal names in any data field (use role descriptors, e.g. "US Army service member"); names may appear only inside a source URL. No identity work: never link a wallet to a person, or a person to a wallet, beyond what the source itself states. Every label is an allegation ("flagged by <source>"). Claims are never edited; contradictions become rows in contradictions_A.csv.

STEP 4: REPORT
dataset/v2/search/report_A.md:
- The access-test result.
- Query counts, a flow table (hits -> screened -> included -> new cases).
- New cases by grade, venue, event type and detected_by.
- How many new cases have wallet-level evidence.
- The pending_page_read list.
- Excluded-by-reason counts.
- What v1 aggregate cases the unit rule would split.
- Any rule you think needs changing, written as a proposal only (do not apply it).
Push after each step. Do not merge into claude/pmitc-v1. Do not upload anything.
```

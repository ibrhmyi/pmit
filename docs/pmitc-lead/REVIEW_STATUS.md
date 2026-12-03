# PMITC reviewer status (read together with docs/pmitc-lead/HANDOFF_REVIEWER.md, which has the history, the 7 audit checks, the release plan and working style; v2.0 plan in docs/pmitc-lead/V2_COVERAGE_PLAN.md)

## Main goal (owner's words, 2026-11-30)
Build **the most comprehensive, most correct and largest dataset of documented suspected insider trading on prediction markets**. It feeds CP191 (data analysis to infer insider sentiment), and it will be used in academic papers and by thousands of other people. Publish it as PMITC on Kaggle, Hugging Face and Zenodo (DOI, CC-BY-4.0).

**Purpose (owner, 2026-11-30 17:58):** understand how insiders behave, then detect insiders in real markets now. The data is not enough yet. Order: fix (run 14) → audit → ship v1.5.0 → v2.0 = more wallet-level cases from many sources (docs/pmitc-lead/V2_COVERAGE_PLAN.md), then detection work.

What this means for review:
- **Correctness first, then size.** Every row is sourced and graded (E1-E6); labels are allegations ("flagged by ..."); no identity work. Growth must never lower that bar. A large dataset with an unknown error rate is not "the best".
- **Comprehensive means systematic.** Case finding must follow a documented, repeatable search protocol (sources, queries, dates, inclusion rules, logged misses), so coverage can be measured and others can extend it.
- **Usable by thousands means:** a clean, stable schema; documented leakage and shortcuts; a reproducible build; a published error rate (the human blind check); a clear statement of what the labels can and cannot support (allegations selected by how sources find cases; every alleged bet won).
- **Pre-registration stays:** every change is a dated amendment committed before it is computed; changes motivated by results are labelled as such or wait for the next version.
- The benchmarks are honest sanity baselines, not a detector claim (Gates 1 and 2 were null).

## Biggest gaps against the goal (priority order)
1. **Too few independent cases:** 66 cases (E1 4, E2 3), 143 alleged positions, 2 groups carry every headline result. Plan: docs/pmitc-lead/V2_COVERAGE_PLAN.md.
2. **Unverified event times (new, 2026-11-30):** 360 of 364 precise cuts of reliable markets are `pending` (12 distinct times, 16 cases, 556 of 572 alleged precise episodes). At least two look late (leak): pope-conclave-2025 (cut 17:25 UTC; name announced ~17:13, white smoke 16:07) and Israel Rising Lion (cut 2025-06-13 00:00; first Tehran explosions reported ~23:30-00:00 UTC on 12 June). Fix in run 14 (A62).
3. **One venue:** Polymarket only for trades; Kalshi has cases but no trades.
4. **Unknown extraction error rate:** the human blind check is not done; there are 15 pending claims.
5. **Unusable rows:** 355 markets lack sourced first-report times; KPMG and World Cup claims name no market (30 wallets out of the positives).
6. **Unverified cluster links** (87 of 112 standard wallets): the money graph needs an archive Polygon RPC.

## Version history
- **v1.2.1** (run 11, `537c13c`): passed all 7 reviewer checks.
- **v1.2.2** (`1905f9d`): docs only.
- **v1.3.0** (run 12, `c8d4a1a`): A50-A54. Reviewer findings: the "44 of 140" counting error (true 122/117/135; lesson: verify every number); A52 still mixed other-side controls; ladder-share shortcut; non-deterministic controls.
- **v1.4.0** (run 13, `c391520`; benchmarks 7487114, gates a242089): A55-A60. Audited 2026-11-30, see below. Not tagged or uploaded yet.

## Reviewer audit of v1.4.0 (2026-11-30, at `c391520`)
Script: `docs/pmitc-lead/audit_release.py` (recomputes from release parquet). Report verification script checked every table cell.
- **Verdict: the pre-registered work is correct and honestly reported; the data has two correctness defects that predate v1.4 (Gemini day cut; unverified and partly late event times). Keep v1.4.0 as a tagged record; publish publicly only from v1.5.0.**
- **Report numbers verified:** all 60 headline + 48 secondary cells, T3, AP/prevalence, A57 per-fold deltas, seed spread, univariate AUCs, n+ and n− per fold (Maduro 5/1, Nobel 8/2, Bubblemaps 114/162, ZachXBT 10/11 in T2s; open 10 and 24 for Maduro/Nobel), pairs 5 and 16, rebuild deltas (controls 56,399→56,411; episodes 60,163→60,175, +9 other-side, +3 same-side), net-long change (12 suspected cells ≤0.0019; 192 other-position cells ≤0.022), A56 5 residual cells. No errors found.
- **Pass:** A55 rows have 0 other-side controls (eval roles same-side only); summaries use evaluable folds only; known answers exact; 10 fill hashes = v1.3.0; seed tables carry identical alleged episodes; checks 1, 2, 4, 5, 6 of the handoff; card states the two-groups limit and n−. Gates here: 96 pass, the 32 failures are all files not in git (positions, weak_labels, fills).
- **Fail / defects:**
  - Check 3: gemini3-release-2025, 26 reliable markets with day cut 2025-11-01 (month placeholder), 17 days before the precise cut. The A29.2 gate allows it because a precise time exists. The only such market set (checked all 752 reliable markets).
  - Event times (gap 2 above).
  - `cases.platform` mixes `kalshi+polymarket` and `kalshi;polymarket`; the allowed-values gate skips platform/family.
- **Substance:** same-side T2 does not beat gate1/age robustly. Standard T2s LR per fold: Bubblemaps 0.810 (gate1 0.666, age 0.565), ZachXBT 0.955 (0.600, 0.532); Maduro/Nobel are noise (1-2 controls). Without `prior_net_long_win_rate`, LR on Bubblemaps falls to 0.554 (strict 0.256). T2open: gate1 and age beat LR on Bubblemaps (0.788/0.742 vs 0.614). Same-side controls all won too (won_post 1.0 both roles). Seed spread ≤0.06.
- **Decisions (reviewer recommendations):** D1 → A64 in v1.5: evaluable needs ≥5 positives and ≥5 controls, labelled results-motivated, A51 ranges shown alongside. D2 → diagnostic first, then replace the feature with a version that excludes all case markets from the history (leakage rule), labelled results-motivated; old feature kept as A57 column. D3 → leave A52 text, append a dated erratum line under it. D4 → tag v1.4.0 now; Kaggle stays private; public release = v1.5.0 after the blind check.
- Fix prompt for run 14 (v1.5.0) given to the owner on 2026-11-30: tag v1.4.0, A61 Gemini day cut + gate, A62 verify the 12 event times (earliest credible report; too-late cuts corrected), A63 prior-win-rate diagnostic + case-excluded feature, A64 fold rule, platform normalisation + gate, `markets.ever_traded`, A52 erratum, targeted rebuild with before/after hashes, one benchmark run, run14_report.md. P2-P4 deferred to v2.0.

## v2 searcher A audit (2026-12-01, branch claude/pmitc-v2-search @ c60d133)
- **Verdict:** process clean (protocol + 215-query matrix committed at 4a0ac80 before the first search; 220 queries logged incl. zero-hit ones; read-level rule held; no actor names in data fields). Counts verified from staging: 23 new cases (E4 4, E5 15, E6 4), 12 positive (9 page-read E5, 3 snippet E6); 20 rows on 11 v1 cases (7 Kalshi candidate notices E1, CFTC/DOJ files); 53 claims (E1 17, E2 6, E4 5, E5 20, E6 5).
- **Weak yield for detection:** usable positives 9, all E5; 8 of 9 from ACDC (one source family again); only 1 with a full address (Beast Games, $3,237, no dates), 3 with prefixes. Cause: blocked hosts (x.com, courtlistener, news.kalshi, polygonscan, dune, much press).
- **Spot-checks:** ACDC war-bets page matches amounts, frames as suspicious ("possible insider trading") → E5 right. KuCoin/PANews Beast Games matches. CFTC order in the SOTU attendance case: legal basis is manipulation/deception (6(c)(1), 180.1), No-position profit $14,390.57; staging says 17,569.98 → quote check requested.
- **Decisions given:** adopt A's proposals 1-8 + new `charge_basis` field as results-motivated amendments at merge (B keeps protocol @4a0ac80); start B now; owner to allow blocked hosts; later resolve 4 published wallet prefixes in the tape (single-candidate rule) via the run-14 agent; X sweep only via the owner's own logged-in browser (closes A1). Follow-up prompt for A given.

## v2 searcher B audit and A-vs-B comparison (2026-12-01, B @ 1f3545c, branched from 4a0ac80, blind)
- B rules: read-level held (0 snippet rows above E6); no actor names; only dataset/v2 touched.
- B counts: 30 `new_case` rows but 18 carry a v1_case_id (enforcement files / splits of v1 cases); ~12 genuinely new events. 111 claims (E1 18, E2 8, E4 8, E5 47, E6 30). 30 full wallets, 23 not in v1 (B says 24), 10 shared with A (Nobel).
- B strengths: read official primaries A could not (all 11 Kalshi notices, CFTC orders/complaints, SDNY indictment, UKGC charges + sentencing, Polymarket US and CDNA notices); most new wallets (Bitquery 7 on Bubblemaps cluster, Israel 2, Ballon d'Or 2, ...); Inca Digital leads.
- B grading problems: Nobel clusters positive E4 with stance neutral; Beast Games E4 without tx evidence; Thailand-Cambodia positive from a rule-screen table (E6); UK GE2024 split into 3 rows for one event.
- A strengths: stricter grading/units; ACDC analyst cases, journalist pressure, Spotify streams, UK chancellor, fake pollster, Portugal.
- Overlap (coarse events): A ~21, B ~10 comparable, both 7 → union ~24, Chapman ~29 (lower bound: shared matrix + shared GitHub source + A's blocked hosts).
- Next: merge + adjudication prompt given (branch claude/pmitc-v2-merge; rules R1-R5 + charge_basis, results-motivated); then wallet mapping in the tape after run 14; pending reads (A 24, B 33) in B's environment; X sweep via owner's browser.

## Handover to a new lead agent (2026-12-01 21:30 ART)
The owner moved project leadership to a new autonomous agent. Its prompt is saved as docs/pmitc-lead/LEAD_AGENT_PROMPT.md.

## Lead audit of v1.5.0 (2026-12-01 21:45 ART, `claude/pmitc-v1` @ `6b13903`, log: `dataset/logs/review_v15.md` @ `f63ee57`)
- **Verdict:** CONDITIONAL PASS. Data tables and pre-registered fixes (A61–A64) are sound; 1 card-honesty gap + minor docs/vocabulary defects require a quick `v1.5.1` patch before public upload.
- **Verified:** All 7 handoff checks pass (364/364 reliable non-day_fallback markets have `day_cut == floor_day(precise_cut)`, all 26 Gemini 3 day cuts `2025-11-18`); exact 72 market rows moved earlier (pope 29, ZachXBT 40, Israel 3); 10/10 fill parts and 5 unedited core tables SHA-256 identical to v1.4.0 (`c391520`); known answers exact (`436,759.61` shares / `$32,538.34` Maduro; `$10,650.04` AlphaRaccoon); 99/99 local gates pass (32 failures are gitignored large parquets); all 4 `earlier` groups (V04, V05, V06, V13) independently verified from full pages (`omnesmag`, `americamagazine`, `vaticannews`, `ewtnnews`, `interaksyon`, `npr`) + X snowflake decode (`2026-02-26T13:41:04.579Z`).
- **Defects to fix in `v1.5.1`:**
  1. **Card omits A63 missingness:** 116 of 140 (82.9%) `label_standard` alleged precise episodes have `NaN` `prior_net_long_win_rate_excl_case` (84 of 108 with prior history lose all history; 10/10 ZachXBT and 8/8 Nobel are `NaN`; univariate AUC `0.7304` uses the 24 non-null positives only; LR median-imputes the rest). Must be stated plainly in `release/README.md` and `release/benchmarks/README.md`.
  2. Dangling `; part of .` on `release/README.md` line 104 (0 partial unreliable cases).
  3. `claims.platform` still has 1 `kalshi+polymarket` (`CL0061`): normalise via dated vocabulary amendment and gate `claims.platform`.
  4. Minor `run14_report.md` count slips: 47 source rows in `event_time_verification.csv` (report says 46); V01–V17 table counts distinct `condition_id`s (274) while prose counts market rows (358); 2 A48-shared rows remain `t_news_precise_verified = pending` (harmless, day-fallback cut).

## Lead audit of v2 merge (2026-12-01 21:48 ART, `claude/pmitc-v2-merge` @ `c855c0c`, log: `dataset/logs/review_v2_merge.md` @ `0ac1897`)
- **Verdict:** DO NOT BUILD ON `c855c0c` AS-IS — fix 3 substantive defects in a merge correction pass first.
- **Pass:** 0 withheld actor/private-person names across all 8 `merged/*.csv` files; 43 of 46 adjudication rows (`ADJ-001`–`ADJ-046`) confirmed under R1–R5 + P2 + `charge_basis` (Nobel clusters -> non-positive, Beast Games -> E5, UK GE2024 -> 1 case `n_actors=15`, Thailand-Cambodia -> E6).
- **Defects to fix before Step 3 (pending reads) & Step 5 (wallet tape mapping):**
  1. **Stale Searcher A snapshot (`c60d133` instead of `41f077a`):** Missing `A-CL0054`–`A-CL0056` and `A-CX009`–`A-CX012`. SOTU (`kalshi-sotu-attendance`) wrongly sets `amount_usd = 17569.98, amount_type = profit` (CFTC *disgorgement*, not profit; CFTC stated profits are `$3,448.43` Yes + `$14,390.57` No = `$17,839.00` vs Kalshi `$17,839.57`) and leaves `ADJ-017` `undecided`. Overturn `ADJ-017` and merge `41f077a`.
  2. **3 unread snippet-only Inca `E6` rows marked `is_positive = True`:** `inca-thailand-cambodia-2025-07`, `inca-biden-dropout-2024-07`, `inca-dior-director-2025` have zero page-read `alleges`/`confirms` claims (`app.beehiiv.com` HTTP 403 snippets only + `neutral` rule-screen table). Overturn to `is_positive = false` (`pending_page_read`) until read; confirmed positives become **47 total / 24 new+v1-split** (Chapman new+split positive lower bound **25.73** [23.56, 34.48] vs 31.45 with unread snippets).
  3. **FK bug in `merged/wallets.csv`:** `0xeeb17` has semicolon-joined `actor_case_id`, breaking joins and wallet counts; split into 2 rows.
  4. **`report_merge.md` fixes:** Lead Chapman with the new+v1-split positive lower-bound row; fix §3.5 prose (`investigative_press` 5/27 not 6/27).
- **Detection-yield reality check:** Of 34 full wallets in `merged/wallets.csv`, 10 are non-positive Nobel clusters, 9 are already in v1, and **15 are genuinely new full wallets on positive cases** (13 enrich existing v1 cases; only **2** are on brand-new positive cases: `beast-games-s2-0xa1f3` and `eurovision-2027-host-city-0xe9bc`), plus 5 new prefixes.

## Lead audits of v1.5.1, Agent 1 v2 freeze, and Agent 2 scaffold (2026-12-02 10:25 ART)
- **Git tags pushed to `origin`:** `v1.4.0` (`c391520`), `v1.5.0` (`6b13903`), `v1.5.1` (`68f654c`).
- **`v1.5.1` (`claude/pmitc-v1` @ `68f654c`): PASS.** `A65` applied (`CL0061` -> `kalshi;polymarket`, `a65_vocabulary_log.csv` logged, `claims.platform` gated); A63 missingness (`116/140` = `82.9%` `NaN`) disclosed in `release/README.md` and `benchmarks/README.md`; dangling `part of .` fixed; V04/V05/V06/V13 full-page confirmations logged; `10/10` fill parts SHA-256 identical to `v1.4.0` and `v1.5.0`; `131/131` gates pass (`129+2` on `release_safe`); `verify_upload.py` SHA-256 100% pass (only Kaggle username placeholder left for owner).
- **Agent 1 v2 metadata freeze (`claude/pmitc-v2-merge` @ `f741311`): PASS — FROZEN.**
  - `23/23` `FREEZE_MANIFEST_V2_META.json` SHA-256s match on disk; `0` privacy/name hits across all CSVs incl. `blind_check_v2/form.csv`; `0` orphan FKs (`0xeeb17` split); `0` snippet claims > `E6`; `0` snippet-only positives.
  - All 4 prior merge audit defects fixed (`41f077a` ingested, SOTU `ADJ-017` -> `$17,839.00` profit, `A-CX009`/`A-CX010` preserved, Chapman leads with new+v1-split positive lower bound).
  - Step 2 opened `10/42` pending URLs cleanly including the full 30-page Inca Digital PDF (`NPR-036..038`, `curl_pdf`), upgrading the 3 Inca cases to `E5` (`ADJ-050..052`), extracting `+20` full 40-hex wallets + 5 additional Inca cases, and logging Inca's internal `$34,429.94` PDF discrepancy in `M-CX004`.
  - Totals: `72` `actor_cases` (`56` positive: `32` new/split + `24` existing v1), `193` claims, `61` wallets (`54` full + `7` prefixes), `422` mapped Polymarket markets (`366` blind `claim_positions_v2`, `25` 2-source `event_times_v2`), `60` outside-list coverage items (`53/55` = `96.4%` in-scope), `40`-row zero-leak v2 blind-check kit, `44` Kalshi markets + `48,677` 1-min public bars (`0` trader IDs). Chapman new+split positive lower bound = **`31.45`** (Chao 95% CI `[27.57, 44.92]`; pre-Inca-PDF sensitivity `25.73`).
- **Agent 2 v2 scaffold (`claude/pmitc-v2-build` @ `5b45486`): PASS — PHASE B LAUNCHED.** `A66`–`A70` pre-registered; dry runs pass against `f741311` (`23/23` SHA match, Kalshi clean, `20,750` Gamma profiles consolidated, P4 determinism smoke test `0` cells outside `1e-9`). Phase B now running on Claude Cloud (excluding `AGGREGATE_ONLY` `B-CL0111` from `claims.parquet`).

## Lead audit of PMITC v2.0.0 (2026-12-03 09:35 ART, `claude/pmitc-v2-build` @ `35ce3f5`, log: `dataset/logs/review_v20.md`)
- **Verdict:** **PASS — CLEARED FOR TAGGING (`v2.0.0` @ `35ce3f5`) AND OWNER UPLOAD.**
- **Gates & MANIFEST:** `release/` **148/148 passed**, `release_safe/` **146 passed + 2 skipped**, `upload/hf/` **148/148 passed**; `verify_upload.py` **78/78** release, **78/78** HF, **77/77** Kaggle, **78/78** Zenodo zip (`3.93 GB`, SHA-256 `d584828894987c6f...`); local audit **116/116** git-present tests pass (`0` non-missing-file failures), `0` MANIFEST SHA mismatches (`64/64` release, `65/65` release_safe).
- **Verified scale & yield (`v1.5.1 -> v2.0.0`):** `111` cases, `280` claims, `308` wallets, `1,287` Polymarket markets, `42` Kalshi markets / `48,677` 1-min bars (`0` trader IDs), `37` aggregate disclosures, `72,728,608` fills, `16,994,666` positions, `64,963` episodes.
  - `label_strict`: `19 -> 30` wallets (`+11`), `21 -> 48` alleged positions (`+27`), `6 -> 8` groups.
  - `label_standard`: `112 -> 125` wallets (`+13`), `140 -> 166` alleged positions (`+26`), `9 -> 10` groups; A64 evaluable folds **`2 -> 3`** in `T2s_vs_same`/`T2w_vs_same` and **`4 -> 5`** in `T1s`/`T2open_vs_same`.
  - `label_broad`: `119 -> 153` wallets (`+35 / -1`), `142 -> 182` alleged positions (`+40`), `16 -> 26` groups (`+11`).
  - `A67` strict prefix resolution: `1/7` uniquely resolved (`0x88e6`).
  - `A70 P4` deterministic double-run: **PASS** (`8/8` designs, `16,994,666` positions `0` differing cells, `weak_labels` byte-identical).
  - Benchmarks verified exact against `baselines.json` (`T2s_vs_same` LR `0.702–0.917` [3/4], `T2w_vs_same` `0.645–0.918` [3/4], `T1s` `0.299–0.771` [5/5], `T2open_vs_same` `0.581–0.844` [5/5]; P3 `flag = False`).
  - All 7 handoff checks + privacy/name scrub (`0` hits) + known answers exact (`436,759.61` / `$32,538.34`; `$10,650.04`).
- **Minor `v2.0.1` polish (fold into DOI + blind-check docs patch):** fix line 291 of `release/README.md` (list only `maduro-2026-01` under `below_threshold_folds_a64`, drop `israel-rising-lion-2025-06` which has `9` controls) and lines 299/301 (`54` rows / `moneygraph.py`).

## Next actions (Owner shipping -> v2.0.1 docs patch -> Section 7 detection)
1. Owner replaces Kaggle/HF/contact placeholders & uploads `v2.0.0` (Kaggle private -> public, HF, Zenodo CC-BY-4.0 Concept DOI).
2. Owner completes v1.5 (54-row) & v2.0 (40-row) human blind checks + runs `moneygraph.py` locally with `ETHERSCAN_API_KEY`.
3. Lead applies `v2.0.1` docs patch (Zenodo DOI, Wilson 95% CI error rates, `moneygraph.py` counts, line 291/299/301 text fixes) and updates `iyildiz.me/research/insider/` stats.
4. Only after `v2.0.0` is published & frozen: begin Section 7 live detection work.

## Before publishing (owner)
- The human blind check (`logs/blind_check_sample.csv`: 18 claims + 36 claim_positions rows): the bottleneck.
- The 15 pending claims: read them, or confirm they create no label or claim_position.
- Licence check: does the Polymarket-v1 tape allow redistribution under CC-BY-4.0? If not, ship the fills only as a rebuild script.
- An ethics OK from the professor, and a working takedown/right-of-reply contact.
- Placeholders: contact e-mail, HF and Kaggle ids. Never handle his tokens.
- Order: Kaggle private (fine now) → v1.5.0 audited + blind check → Kaggle public, HF, Zenodo DOI → docs patch with the DOI → link from iyildiz.me/research/insider. v2.0 becomes a new version under the same concept DOI.

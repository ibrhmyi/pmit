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
The owner moved project leadership to a new autonomous agent. Its prompt is saved as docs/pmitc-lead/LEAD_AGENT_PROMPT.md. State at handover:
- pmitc-v1 @ 6b13903 = v1.5.0 built, gates pass, NOT audited.
- pmitc-v2-search @ 41f077a (A follow-up done); pmitc-v2-search-b @ 1f3545c.
- pmitc-v2-merge @ c855c0c: Gemini merge with 66 actor_cases, 50 positives, 44 of 46 adjudications self-decided by former searcher B. NOT audited.
- pmitc-release-prep @ d3321ff: owner kits ready.
- The portfolio page patch was delivered (owner applies it).

## Next reviewer job
1. When run 14 is pushed: rerun the audit script; check the 12-time verification table against the sources (spot-check pope and Rising Lion yourself); check that only the declared tables changed (hashes); verify every report number; A63 diagnostic; A64 table.
2. Then v2.0: get the owner's scope decisions (plan section 4), then write the pre-registration prompt (PROTOCOL v2.0 + query matrix) for two blind searcher sessions.

## Before publishing (owner)
- The human blind check (`logs/blind_check_sample.csv`: 18 claims + 36 claim_positions rows): the bottleneck.
- The 15 pending claims: read them, or confirm they create no label or claim_position.
- Licence check: does the Polymarket-v1 tape allow redistribution under CC-BY-4.0? If not, ship the fills only as a rebuild script.
- An ethics OK from the professor, and a working takedown/right-of-reply contact.
- Placeholders: contact e-mail, HF and Kaggle ids. Never handle his tokens.
- Order: Kaggle private (fine now) → v1.5.0 audited + blind check → Kaggle public, HF, Zenodo DOI → docs patch with the DOI → link from iyildiz.me/research/insider. v2.0 becomes a new version under the same concept DOI.

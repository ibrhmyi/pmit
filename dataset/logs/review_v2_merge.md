# Independent Lead Audit: PMITC v2 Merge & Adjudication (`claude/pmitc-v2-merge` @ `c855c0c`)

- **Date:** 2026-12-01 (21:48 ART)
- **Auditor:** PMITC Lead Agent (recomputed directly from `dataset/v2/merged/*.csv`, cross-checked against `origin/claude/pmitc-v2-search` (`c60d133` and `41f077a`), `origin/claude/pmitc-v2-search-b` (`1f3545c`), and v1.5.0 `release/data/*.parquet`)

## Verdict

**DO NOT BUILD ON `c855c0c` AS-IS — requires a targeted merge correction pass before clearing pending reads and mapping wallets.**

What passed:
- Zero withheld personal names in non-URL fields across all 8 `merged/*.csv` files (0 hash hits vs `tests/name_hashes.txt`, 0 actor-name leaks in strict scan; only allowed platform handles and market subjects).
- 43 of 46 adjudication decisions (`ADJ-001`–`ADJ-046`) hold up cleanly under R1–R5 + P2 + `charge_basis` — former Searcher B honestly reversed almost all of its own known grading errors (Nobel clusters -> non-positive, Beast Games -> E5, UK GE2024 -> 1 case `n_actors=15`, Thailand-Cambodia -> E6).

What failed and must be fixed:
1. **Stale Searcher A base (`c60d133` instead of `41f077a`):** The merge missed Searcher A's follow-up pass 1 (`41f077a`), which added `A-CL0054` (SOTU CFTC order quote check), `A-CL0055` (Maduro E4 receipts), `A-CL0056` (Eurovision), and `A-CX009`–`A-CX012`. Consequently, **SOTU (`kalshi-sotu-attendance`) wrongly lists `amount_usd = 17569.98` with `amount_type = profit`** (that is CFTC *disgorgement*; the CFTC order's stated profits are `$3,448.43` Yes + `$14,390.57` No = `$17,839.00`, matching Kalshi's `$17,839.57` within `$0.57`), and leaves `ADJ-017` `undecided`.
2. **Three unread snippet-only `E6` Inca rows marked `is_positive = True`:** `inca-biden-dropout-2024-07`, `inca-dior-director-2025`, and `inca-thailand-cambodia-2025-07` have **zero** read-level-page claims alleging insider trading (only unopened `app.beehiiv.com` HTTP 403 snippets, plus a `neutral` rule-screen table for Thailand-Cambodia). Marking snippet-only E6 screens as confirmed positives violates the non-negotiable rule that snippets are screening, not evidence, and inflates the new+split positive count (`27 -> 24`) and Chapman headline (`31.45 -> 25.73`).
3. **Foreign-key bug in `merged/wallets.csv`:** Prefix wallet `0xeeb17` uses a semicolon-joined `actor_case_id` (`iran-strike-2025-06-0xoracle;iran-strike-2025-06-0xc0a`), breaking 1-to-1 joins to `actor_cases.csv` and causing a wallet-count mismatch (`actor_cases` counts 2 prefixes each vs 1 row each in `wallets.csv`). Split into two `(wallet, actor_case_id)` rows.
4. **`report_merge.md` errors & framing:**
   - Chapman table puts "All sweep `actor_case`s (`81.00`)" first (which mixes in existing v1 cases) instead of leading with the **"New + v1-split positive sweep"** lower-bound row.
   - Section 3.5 prose contradicts its own table (`investigative_press` written as `6 / 27 (22.2%)` instead of `5 / 27 (18.5%)`, summing to 28; ACDC cited as both 8/27 and 7/27 — actual `primary_source_org` is 7 `ACDC` + 1 `ACDC (citing Betting Intelligence)` = 8 ACDC + 1 Public Citizen = 9 `watchdog_ngo`).

---

## 1. Independent Recount of `merged/*.csv`

| Table / Metric | Reported (`report_merge.md`) | Recomputed (`merged/*.csv`) | Match? |
|---|---:|---:|---|
| `actor_cases` total | 66 | **66** | Exact |
| `is_positive = True` / `False` | 50 / 16 | **50 / 16** *(47 / 19 after fixing 3 snippet-only Inca E6 rows)* | Exact on raw CSV |
| `dedupe_v1`: `new` / `v1_split` / `existing_v1` | 23 / 17 / 26 | **23 / 17 / 26** (positives: 15 / 12 / 23) | Exact |
| `claims` total (`A` / `B` / `M`) | 177 (53 / 111 / 13) | **177** (`53` A-CL, `111` B-CL, `13` M-CL; `143` page, `1` page_v1, `33` snippet) | Exact |
| `wallets` total (`full` / `prefix`) | 40 (34 / 6) | **40** (`34` full valid 40-hex, `6` prefixes; **1 FK error**: `0xeeb17` semicolon-joined) | Count exact; 1 FK bug |
| `aggregate_disclosures` | 36 | **36** | Exact |
| `contradictions` | 14 | **14** (1 aggregate-level `M-CX002` with null `actor_case_id`) | Exact |
| `merge_match` | 98 (44 A + 54 B) | **98** (44 A + 54 B) | Exact |
| `adjudication` (`self_adjudicated` / `undecided`) | 46 (44 / 5) | **46** (44 `True`, 2 `False`; 5 `undecided`) | Exact |
| `needs_page_read` (`pending` / `resolved`) | 58 (42 / 16) | **58** (42 `pending`, 16 `resolved`) | Exact |

**Critical detection-yield reality check (wallets on positive cases):**
Of the 34 full wallets in `merged/wallets.csv`:
- **10** are on **non-positive** Nobel clusters (`is_positive = False`).
- **9** are already in v1 `wallets.parquet`.
- **15 are genuinely new full wallets on positive cases** (13 `trader_proxy`, 2 `funding_or_exit`):
  - **13 enrich existing v1 cases:** `bubblemaps-military-cluster` (+7), `ballon-dor-2026` (+2), `israel-rising-lion-2025-06` (+2), `biden-pardons` (+1 funding/exit), `zachxbt-axiom-2026-02` (+1).
  - **Only 2 are on brand-new positive cases:** `beast-games-s2-0xa1f3` (1, E5) and `eurovision-2027-host-city-0xe9bc` (1, E5).
- Plus **5 new unresolved prefixes** on positive cases (`0xAf6`, `0xc0a`, `0x88e6`, `0xeeb17`, `0xec1f...d325`; the 6th prefix is `maduro` matching v1).

---

## 2. Chapman Capture-Recapture Audit

Using `in_sweep_overlap = True` and `sweep_bucket` (`ethiopia-election-wash-2026` is `found_by = both` but `sweep_bucket = A_only` because B found it post-matrix as an extra — verified):

- **All 4 rows in `report_merge.md` §2 are mathematically exact** given the current `is_positive` labels (including Seber SE, Chao log-CI, and truncated Wald CI).
- **Headline framing error:** The headline must be **"New + v1-split positive sweep `actor_case`s"**, explicitly labelled a **lower bound** (shared 215-query matrix, shared `searadacunha` GitHub seed repo, A's blocked hosts). The "All sweep `actor_case`s" row (`81.00`) mixes in 24 existing v1 cases and must not lead.
- **Impact of removing the 3 unread snippet-only `E6` Inca rows from confirmed positives (`B_only`: 6 -> 3):**
  - Raw merged (`c855c0c`, incl. 3 E6 snippets): `a=10, b=6, m=10, nA=20, nB=16, S=26` -> $\hat{N} = \mathbf{31.45}$ (SE `3.84`, log 95% CI `[27.57, 44.92]`).
  - Confirmed page-read positives only (excl. 3 E6 snippets): `a=10, b=3, m=10, nA=20, nB=13, S=23` -> $\hat{N} = \mathbf{25.73}$ (SE `2.37`, log 95% CI `[23.56, 34.48]`).
  - Report the confirmed page-read lower bound (`25.73`) as headline and list the 3 pending Inca snippets separately until `app.beehiiv.com` is read.

---

## 3. Independent Re-Adjudication of ALL 46 Rows (`ADJ-001`–`ADJ-046`) + Uncontested Rows

Every single row in `merged/adjudication.csv` (44 `self_adjudicated = true`, 2 `false`, 5 `undecided`) was re-decided from scratch against R1–R5, P2, and `charge_basis`:

- **43 rows CONFIRMED (AGREE):**
  - `ADJ-001`–`ADJ-009` (Nobel 2025 clusters): all 9 confirmed (`group-abc`, `buyer-d-component`, `dormant-reactivated` split per R3; all `is_positive = false`, `conduct_type = unclear` per R1; stakes `$201,573` and `$24,308`).
  - `ADJ-010`–`ADJ-012` (`beast-games-s2-0xa1f3`): confirmed (`E5` not `E4` per R2, `n_actors = 1` per R3, `2026-02-25` finale date).
  - `ADJ-013` (`inca-thailand-cambodia-2025-07` grade): confirmed **`E6`** per R2 — **but see OVERTURN below on `is_positive`**.
  - `ADJ-014`–`ADJ-016` (`kalshi-sotu-attendance` unit, `conduct_type = outcome_control` with `charge_basis` recording CEA 6(c)(1) & Reg 180.1(a)(1),(3) + Kalshi rules, `is_positive = true`): all 3 confirmed per R1/R3/R4.
  - `ADJ-018` (`kalshi-sotu-attendance` dates): confirmed `undecided` (`A-CX003`: CFTC order says first trade Feb 12 / account Feb 11 vs Kalshi notice Feb 2–25; `event_date` stays `2026-02-24`).
  - `ADJ-019`–`ADJ-021` (WIRED FOIA — Biden pardons, Iran, Google YIS other traders): confirmed (claims on v1 `biden-pardons` and `bubblemaps-military-cluster`; new split `cftc-foia-google-yis-other-traders-2026-07` at `E5` per R2/R3).
  - `ADJ-022`–`ADJ-024` (UK GE2024): confirmed (`uk-ge2024-election-date-prosecution` collapsed to 1 case `n_actors = 15`, `E1`; `betfair-uk-ge2024-surge` separate on `venue = betfair` per R3).
  - `ADJ-025`–`ADJ-027` (`french-whale-2024`): confirmed (`v1_split_actor_case`, `unclear`, `is_positive = false`; `ADJ-027` `$28M` mid-campaign vs `$30M` settlement kept `amounts_disagree = true`, `undecided` resolved as timestamp difference with `$28M` Oct 24 / `$30M` final noted).
  - `ADJ-028`–`ADJ-032` (`paris-cdg-sensor-2026-04-06` and `-04-15`): confirmed (2 actor_cases per R3; `resolution_tampering` per P2; `ADJ-031` lead verdict = **`is_positive = false`** under strict R4 until police/source establishes tamperer-trader identity; `ADJ-032` April 6 amount `$14k` vs `>$16k` kept `undecided` / `A-CX008` until tape check).
  - `ADJ-033`–`ADJ-035` (7 Kalshi candidate-own-race notices): confirmed (7 `v1_split_actor_case` rows; `KE-2026-0003` `$6,229.30`; unstated trade dates left blank).
  - `ADJ-036` (`kalshi-kda-2026-0010`): confirmed non-positive per R5.
  - `ADJ-037`–`ADJ-040` (`kalshi-mrbeast-2025` `$5,397.58`, `kalshi-teleprompter-2026` `$107,539.02` and `2025-12/2026-03`, `maduro-2026-01` `$409,881`): confirmed.
  - `ADJ-041`–`ADJ-044` (`kalshi-wh-press-sec-2026-10` E5 / `$9,608` payout, `ballon-dor-2026` E4, `ethiopia-election-wash-2026` `$284M`): confirmed.
  - `ADJ-045`–`ADJ-046` (A-only reclassifications): confirmed (`polymarket-journalist-pressure-2026-03` = `resolution_tampering`, `is_positive = true` because No-bettors themselves offered winnings share and coerced reporter; `kalshi-spotify-artificial-streams` = `resolution_tampering`, `is_positive = false` because trader-tamperer link unstated).

- **3 OVERTURNS / REQUIRED CORRECTIONS:**
  1. **`ADJ-017` (`kalshi-sotu-attendance` amount) — OVERTURN from `undecided` (and fix wrong `actor_cases.csv` row):** Merge Searcher A `41f077a` (`A-CL0054`, `A-CX009`, `A-CX010`). CFTC order states trading profits of `$3,448.43` (Yes exit) + **`$14,390.57` (No exit)** = **`$17,839.00`** total trading profit, vs Kalshi's **`$17,839.57`** (`$0.57` gap); `$17,569.98` is CFTC ordered *disgorgement*, NOT profit. Update `actor_cases.csv` to `amount_usd = 17839.00` (or `17839.57`), `amount_type = profit`, `amounts_disagree = true` (preserving `$17,569.98` disgorgement in notes and `A-CX009`/`A-CX010`).
  2. **All 3 snippet-only Inca `E6` cases (`inca-thailand-cambodia-2025-07`, `inca-biden-dropout-2024-07`, `inca-dior-director-2025`) — OVERTURN `is_positive` from `True` to `False` (pending page read):** Under Section 2 ("Snippet-only sources are screening, not evidence: such a row is graded E6 at most and stays `pending_page_read`") and R1, none of these three cases has a read-level-page claim with `stance in {alleges, confirms}`. Add adjudication rows (`ADJ-047`, `ADJ-048`, `ADJ-049`) setting `is_positive = false` with `status = pending_page_read` until the Inca Beehiiv report is actually read.
  3. **Merge Searcher A `41f077a` follow-up rows cleanly:** Bring in `A-CL0054`, `A-CL0055` (deduping with `M-CL0004`), `A-CL0056` (deduping with `M-CL0003`), `A-CX009`–`A-CX012`, and fix `wallets.csv` `0xeeb17` foreign key by splitting into 2 rows (one per `actor_case_id`).

---

## 4. Names & Identity Check

- **Hash scan vs `tests/name_hashes.txt` (all 8 `merged/*.csv`, all non-URL columns):** **0 hits.**
- **Strict known-actor / defendant surname scan + capitalised-bigram scan:** **0 personal names of alleged actors, defendants, or private persons.** All proper-noun hits are institutions, publications, locations, market subjects, or published platform handles (`Skoobidoobnj`, `Fredi9999`, `Theo4`, `PrincessCaro`, `Michie`, `Sankotvpsycho`, `brace227`, allowed under Protocol v2 §8 / P7). **PASS.**

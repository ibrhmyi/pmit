# Independent Lead Audit: PMITC v1.5.0 (Run 14, `claude/pmitc-v1` @ `6b13903`)

- **Date:** 2026-12-01 (21:45 ART)
- **Auditor:** PMITC Lead Agent (recomputed directly from `dataset/release/data/*.parquet`, `dataset/release/benchmarks/baselines.json`, `dataset/release/MANIFEST.json`, and `git show c391520:...`; nothing taken on trust from `run14_report.md`)
- **Compared against:** v1.4.0 (`c391520`)

## Verdict

**CONDITIONAL PASS — data tables and pre-registered fixes are sound; 1 card-honesty gap + minor docs/report defects should be fixed in a quick `v1.5.1` docs/vocabulary patch before public upload.**

- All 7 handoff checks pass under v1.5.0 rules (A61, A62, A63, A64).
- Exactly the 72 market rows moved earlier (A62) and the 26 Gemini 3 day cuts moved `2025-11-01 -> 2025-11-18` (A61); all 10 fill parts and 5 unedited core tables (`claims`, `wallets`, `edges`, `claim_positions`, `claim_wallet_links`) are SHA-256 identical to v1.4.0.
- Known answers exact; 99/99 local release-gate tests pass (the 32 failures are exclusively gitignored large parquets: `positions`, `weak_labels`, `fills_part*`).
- **Blocking gap before public release:** under A63, **116 of 140 (82.9%)** `label_standard` alleged precise episodes now have `NaN` for `prior_net_long_win_rate_excl_case` (84 of the 108 with prior history lose *all* history when PMITC case markets are excluded; 10/10 ZachXBT and 8/8 Nobel positives are `NaN`). Neither `release/README.md` nor `release/benchmarks/README.md` discloses this, and `univariate_auc` (`0.7304`) is computed on the 24 non-null positives only. Fix in `v1.5.1` docs patch before publishing.

---

## 1. Seven Handoff Checks (`dataset/release/data/*.parquet`)

| # | Check | Result | Recomputed Evidence |
|---|---|---|---|
| 1 | Positives = alleged positions (A35); no labelled wallet as control | **PASS** | `role == "suspected"` iff `is_alleged_position` (exact match). 0 unmatched `claim_positions` (143 distinct `(case, market, wallet, side)`, 97 day / 143 precise alleged episodes). 0 labelled (`label_broad`) wallets used as controls anywhere. |
| 2 | One `t_news` per `condition_id` per version | **PASS** | 0 conflicts in `markets.t_news_market_utc`, 0 in `t_news_market_day_utc`, 0 implied cut conflicts in `market_minutes` (case set). |
| 3 | No coarse date sets a reliable cut; reliable `day` cut == `floor_day(precise)` unless `day_fallback` (A61) | **PASS** | 364 reliable non-`day_fallback` markets: **0** mismatches between `t_news_market_day_utc` and `floor_day(t_news_market_utc)`. 0 reliable `day_fallback` `case_time` markets with coarse (`month`/`range`/`year`/`quarter`) precision. All 26 `gemini3-release-2025` markets now have `t_news_market_day_utc = 2025-11-18T00:00:00Z` and `t_news_market_utc = 2025-11-18T16:00:00Z`. *(Note: legacy `audit_release.py` still flags `gemini3` only because it tests the case-level `t_news_precision == 'month'` column without checking `t_news_precise_precision == 'minute'`.)* |
| 4 | No `condition_id` or `event_id` in >1 group/split; no twin/placebo is a case market or shared across groups | **PASS** | 0 missing from `splits.csv`, 0 `condition_id` or `event_id` across groups/splits, 0 shared twins/placebos across groups, 0 twins/placebos that are case markets. |
| 5 | No withheld name in any non-URL string column; twins match `question_type` and aren't placebo-type | **PASS** | 0 hits across all 1-3-grams (slug-split) against `tests/name_hashes.txt`. 0 placebo-category twins; 0 `question_type` mismatches across 2,791 twins (525 case markets with a twin). |
| 6 | Known answers exact; no all-null columns except `claims.right_of_reply`; `case_share_of_lifetime_volume` in `[0, 1]` | **PASS** | Maduro `0x31a56e9e...`: **436,759.61** Yes shares for **$32,538.34** (exact). AlphaRaccoon `0xee50a31c...`: **$10,650.04** (exact). Only all-null column is documented `claims.right_of_reply`. `case_share_of_lifetime_volume` in `[1.18e-08, 1.0]`. Ex-ante claims: 9 (8 won, 1 lost: `CL0031`). All 240 alleged episodes across day+precise have `won_post == True`. |
| 7 | Usable strict folds | **PASS (with card note)** | Only 2 evaluable `label_strict` folds (`bubblemaps-military-cluster` n+=8, `zachxbt-axiom-2026-02` n+=9; `maduro` n+=1 is below threshold). Card states plainly that two groups carry every headline result and are the only evaluable strict folds, so results are not evidence of a general detector. |

---

## 2. A61 & A62 Verification (Before/After vs `c391520`)

Direct diff of `c391520:dataset/release/data/markets.parquet` vs `6b13903:dataset/release/data/markets.parquet`:

- **Precise cuts changed:** **exactly 72 market rows**, all moved earlier:
  - `pope-conclave-2025` V04 (28 rows): `2025-05-08T17:25Z -> 17:13Z`
  - `pope-conclave-2025` V05 (1 row): `2025-05-08T17:25Z -> 16:07Z`
  - `israel-rising-lion-2025-06` V06 (2 rows) + `israel-strike-2025-06-week` V06 (1 row): `2025-06-13T00:00Z -> 2025-06-12T23:30Z`
  - `zachxbt-axiom-2026-02` V13 (40 rows): `2026-02-26T14:16Z -> 13:41Z`
- **Day cuts changed:** **exactly 29 market rows**:
  - `gemini3-release-2025` V10 (26 rows, A61): `2025-11-01 -> 2025-11-18`
  - `israel-rising-lion-2025-06` (2 rows) + `israel-strike-2025-06-week` (1 row, A61 following V06): `2025-06-13 -> 2025-06-12`
- **Other `markets` columns changed:** only `t_news_precise_verified` (358 rows) plus the two new columns `t_news_verification_id` (358 non-null) and `ever_traded` (966 True, 141 False). Nothing else in `markets.parquet` changed.
- **Residual `pending` rows in `markets.t_news_precise_verified`:** 2 rows remain `pending` — both are `condition_id = 0x3c6bcb7da14ea...` ("US x Iran ceasefire by March 31?", shared by `bubblemaps-military-cluster` and `us-iran-ceasefire-2026-04-07`), whose cut was assigned via A48 from `us-iran-ceasefire-2026-03` (`day_fallback`, `2026-03-24T00:00Z`), so A62 skipped them. Harmless, but should be noted.
- **Full-page independent re-verification of the four `earlier` groups (V04, V05, V06, V13) — DONE directly by lead:**
  - **V04 (Pope name, `17:13 UTC`):** Confirmed from full pages (`omnesmag.com` HTTP 200: "At 7:13 p.m., 65 minutes after the white smoke ... Dominique Mamberti appeared"; `americamagazine.org` HTTP 200: "At 7.14 p.m. Rome time ... Mamberti came to the central balcony"; `vaticannews.va` HTTP 200: 19:19 Rome stamp).
  - **V05 (White smoke, `16:07 UTC`):** Confirmed from full pages (`ewtnnews.com` HTTP 200: "6:09 p.m. Rome"; `interaksyon.philstar.com`/Reuters HTTP 200: "around 6:08 p.m. (1608 GMT)"; `durangoherald.com` 404). Cut `16:07 UTC` is conservatively 1–2 min before 16:08–16:09 (no leakage).
  - **V06 (Rising Lion, `2025-06-12 23:30 UTC`):** Confirmed from full page (`npr.org` HTTP 200: "Blasts were heard in the capital Tehran around 3am local time" = 23:30 UTC on 12 June; IRST is UTC+3:30).
  - **V13 (ZachXBT Axiom, `2026-02-26 13:41 UTC`):** Confirmed mathematically by X Snowflake ID decode of `2027016064534757659`: `(2027016064534757659 >> 22) + 1288834974657 = 2026-02-26T13:41:04.579Z` (truncated to minute `13:41Z`).
- **Four `later` groups (V07, V11, V15, V16):** Keeping the earlier conservative cuts is confirmed.

---

## 3. A63 Diagnostic, Feature Behaviour & Card Honesty

Recomputed directly from `episodes.parquet` (`precise`, `age_matched`, `t_news_reliable = True`, `role = suspected`, `label_standard`, `n = 140`):

- **Diagnostic verified:** 108/140 had prior net-long history (median 5.0 markets; mean old win rate **0.9103**); 48.2% of prior net-long markets are PMITC case markets (45.3% same group); 0 are the wallet's own alleged positions in another case.
- **After excluding PMITC case markets (`prior_net_long_win_rate_excl_case`):**
  - Only **24 of 140 (17.1%)** alleged positives retain any prior history (mean **0.6353**).
  - **116 of 140 (82.9%)** are `NaN` (32 had no prior history + **84 of 108** lost all history once case markets were removed).
  - By group: `bubblemaps-military-cluster` **92/114 NaN** (22 non-null); `zachxbt-axiom-2026-02` **10/10 NaN**; `nobel-peace-2025` **8/8 NaN**; `maduro-2026-01` **4/5 NaN** (1 non-null = 1.0); `israel-rising-lion-2025-06` **2/2 NaN**; `google-yis-2025` 0/1 NaN (0.489).
  - By contrast, 1,395 of 2,676 (52.1%) `age_matched` same-side controls have non-null `prior_net_long_win_rate_excl_case` (mean 0.5671).
- **Modelling impact:** In `pmitc_bench.py`, `LogisticRegression` uses `SimpleImputer(strategy="median")` (so 92/114 Bubblemaps test positives and 10/10 ZachXBT test positives are median-imputed, and holding out Bubblemaps leaves only **2 non-null training positives**), while `univariate()` computes ROC-AUC on non-null rows only (`0.7304` on just 24 positives!).
- **Card honesty finding (DEFECT):** Neither `release/README.md` nor `release/benchmarks/README.md` states that 116/140 alleged positives (83%) are `NaN` for `prior_net_long_win_rate_excl_case` (or that `univariate_auc` covers only 24 positives). `release/benchmarks/README.md` line 61 still quotes the old `prior_net_long_win_rate` shortcut text without updating for A63.

---

## 4. A64 Evaluable Folds & Benchmark Verification

- Every number in `run14_report.md`'s A64 table and before/after table matches `baselines.json` exactly.
- `T2s_vs_same` and `T2w_vs_same` drop `maduro-2026-01` (n-=1) and `nobel-peace-2025` (n-=2) under A64 (`n+ >= 5` and `n- >= 5`), leaving **2 folds** (`bubblemaps-military-cluster`, `zachxbt-axiom-2026-02`).
- `release/README.md` shows the A51 range next to the A64 range for every headline cell, lists `n+` and `n-` for every fold including A51-only folds, and states in bold that two groups carry every headline result (`124/140` positives) so numbers are not evidence of a general detector. **PASS.**

---

## 5. `run14_report.md` & `MANIFEST.json` Verification

- **Hashes:** All 10 fill parts and 5 unedited core tables (`claims`, `wallets`, `edges`, `claim_positions`, `claim_wallet_links`, CSV+parquet) match v1.4.0 (`c391520`) SHA-256 identically. All 58 on-disk files in `release/` match `MANIFEST.json` with 0 mismatches (12 large gitignored parquets verified during build).
- **Row counts:** All 14 checked tables match `run14_report.md` and `run14_compare.json` exactly (`episodes` 60,115; `controls` 56,355; `market_minutes` 1,851,027; `markets` 1,107; `cases` 66; `claims` 124; `wallets` 260; `contradictions` 17; `edges` 416; `claim_positions` 178; `claim_wallet_links` 58; `placebo_markets` 4,440; `twin_markets` 3,333; `hard_negatives` 11,675; standard design day 7,823 / precise 9,726; suspected day 97 / precise 143; `label_standard` day 94 / precise 140).
- **Minor report/card discrepancies caught:**
  1. `run14_report.md` line 9 says `46 source rows in logs/event_time_verification.csv`; actual count is **47** (matching the sum of the table's `sources` column: 47).
  2. `run14_report.md`'s V01–V17 table `markets` column lists distinct `condition_id`s (sum = 274) while line 9 says `358 market rows` (`(case_id, condition_id)` pairs; shared markets appear twice: V06 3/2, V11 12/6, V14 130/65, V15 2/1, V16 6/3, V17 16/8).
  3. `release/README.md` line 104 has a dangling empty list: `...; part of .` (because 0 cases are partially unreliable; all 11 unreliable cases are whole-case).
  4. `claims.platform` still has 1 row (`CL0061`, `survivor-50-2026`) with `kalshi+polymarket` (exempted from gate because claims are not edited).

---

## 6. Decisions / Fixes for `v1.5.1` (before public release)

1. **Card & benchmark README patch (`v1.5.1`):**
   - Disclose clearly in `release/README.md` and `release/benchmarks/README.md` that 116/140 (82.9%) `label_standard` alleged precise episodes have `NaN` `prior_net_long_win_rate_excl_case` (84 of 108 with prior history lose all history; 10/10 ZachXBT and 8/8 Nobel are `NaN`; univariate AUC `0.7304` uses the 24 non-null positives only; LR median-imputes the rest).
   - Fix the dangling `; part of .` on `release/README.md` line 104.
   - Update `event_time_verification.csv` with the full-page verification confirmations for V04, V05, V06, and X snowflake confirmation for V13 (noted as lead audit check).
2. **`claims.platform` (`CL0061`):** Normalise `kalshi+polymarket -> kalshi;polymarket` via a dated vocabulary amendment (logging the raw value; not a content edit) and include `claims.platform` in the allowed-values gate.
3. **Owner-only:** Push `v1.4.0` tag (`c391520`), later `v1.5.0`/`v1.5.1` tag; freeze Gamma profile look-ups in v2.0.

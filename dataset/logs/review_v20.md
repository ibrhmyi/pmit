# Independent Lead Audit: PMITC v2.0.0 (`claude/pmitc-v2-build` @ `35ce3f5`)

- **Date:** 2026-12-03 (09:35 ART)
- **Auditor:** PMITC Lead Agent (recomputed directly from `dataset/release/data/*.parquet`, `dataset/release/benchmarks/baselines.json`, `dataset/release/MANIFEST.json`, `dataset/release_safe/MANIFEST.json`, `dataset/logs/*`, and `dataset/release/README.md`; nothing taken on trust from `run15_v2_report.md`)
- **Compared against:** v1.5.1 (`68f654c`), frozen v2 metadata (`origin/claude/pmitc-v2-merge` @ `f741311`)

## Verdict

**PASS — PMITC v2.0.0 (`35ce3f5`) is cleared for tagging and upload (Option b2 `release_safe/` recommended).**

- Every data integrity, privacy/name-scrub, determinism (P4), benchmark (A63/A64/P2/P3), Kalshi scope (A68), prefix-resolution (A67), and MANIFEST SHA-256 check passed independently with **0** data errors.
- Full release gates passed on build machine (`release/` **148/148**, `release_safe/` **146 passed + 2 skipped by design**, `upload/hf/` **148/148**; `verify_upload.py` **78/78** release, **78/78** HF, **77/77** Kaggle, **78/78** Zenodo zip `3.93 GB`, SHA-256 `d584828894987c6f...`); locally **116/116** git-present tests pass (32 failures are exclusively gitignored large parquets).
- **One minor non-blocking card wording slip** to clean up in the planned `v2.0.1` DOI + blind-check docs patch (line 291 of `release/README.md` mentions `israel-rising-lion-2025-06` alongside `maduro-2026-01` in the A64 bullet even though Israel has `9` controls `>= 5` and only `maduro-2026-01` is in `below_threshold_folds_a64`; lines 299/301 reference `57` rows in `logs/blind_check_sample.csv` and `money_graph.py`).

---

## 1. Seven Handoff Checks & Privacy Verification

| # | Check | Result | Recomputed Evidence (`35ce3f5`) |
|---|---|---|---|
| 1 | Positives = alleged positions (A35); no labelled wallet as control; no hard-negative positive overlap | **PASS** | `role == "suspected"` iff `is_alleged_position` (exact). `0` unmatched `claim_positions`. `0` `label_broad` wallets used as controls. `0` overlap between `wallets.hard_negative` and `wallets.label_broad`. |
| 2 | One `t_news` per `condition_id` per version | **PASS** | `0` conflicts in `t_news_market_utc` and `0` in `t_news_market_day_utc`. |
| 3 | Reliable `day` cut == `floor_day(precise)` unless `day_fallback`; no coarse reliable cuts | **PASS** | `0` mismatches across all reliable non-`day_fallback` markets; `0` coarse reliable `day_fallback` `case_time` markets. |
| 4 | No `condition_id` or `event_id` across groups/splits; no twin/placebo is a case market or shared | **PASS** | `0` markets missing from `splits.csv`; `0` `condition_id` or `event_id` in `>1` group or split; `0` shared twins/placebos across groups; `0` twins/placebos that are case markets. |
| 5 | No withheld names in any non-URL string column | **PASS** | `0` SHA-256 1–3-gram hits against `tests/name_hashes.txt` across all release Parquet tables. |
| 6 | Known answers exact; `case_share_of_lifetime_volume` in `[0, 1]`; losing alleged positions disclosed | **PASS** | Maduro `0x31a56e9e...`: **436,759.61** Yes shares for **$32,538.34** (exact). AlphaRaccoon `0xee50a31c...`: **$10,650.04** (exact). `case_share_of_lifetime_volume` in `[1.18e-08, 1.0]`. Precise alleged `won_post`: `186 True`, **`7 False`** (honestly disclosed on card line 308: 317 won, 14 lost across day+precise). |
| 7 | Evaluable folds (A64 + A51) & A63 missingness | **PASS** | `label_strict` has 2 evaluable folds; `label_standard` A64 evaluable folds increased to **3/4** (`T2s_vs_same`, `T2w_vs_same`) and **5/5** (`T1s`, `T2open_vs_same`). A63 `prior_net_long_win_rate_excl_case` is `NaN` for **130/166 (78.3%)** `label_standard` alleged precise episodes (disclosed on card). |

---

## 2. Table Counts, MANIFEST & A66–A70 Verification

- **MANIFEST SHA-256:** `release/MANIFEST.json` (`v2.0.0`): `64/64` on-disk files match (`0` mismatches; `14` gitignored parquets verified `78/78` on build machine). `release_safe/MANIFEST.json` (`v2.0.0`): `65/65` on-disk files match (`0` mismatches).
- **All 17 checked table row counts match `run15_v2_report.md` with 0 discrepancies:** `cases` `111`, `claims` `280`, `wallets` `308`, `markets` `1,287`, `claim_positions` `292`, `claim_wallet_links` `144`, `contradictions` `40`, `edges` `416`, `placebo_markets` `5,174`, `twin_markets` `4,120`, `hard_negatives` `12,667`, `episodes` `64,963`, `controls` `60,847`, `market_minutes` `2,210,333`, `aggregate_disclosures` `37`, `kalshi_markets` `42`, `kalshi_market_minutes` `48,677` (plus gitignored `positions` `16,994,666`, `weak_labels` `2,651,672`, `fills` `72,728,608`).
- **B.2 Detection-Learning Yield (`v1.5.1 -> v2.0.0`):**
  - `label_strict`: `19 -> 30` wallets (`+11`), `21 -> 48` reliable precise alleged positions (`+27`), `6 -> 8` independent A37 groups.
  - `label_standard`: `112 -> 125` wallets (`+13`), `140 -> 166` alleged positions (`+26`), `9 -> 10` independent groups; benchmark folds (`>=3` standard wallets) `6 -> 7`.
  - `label_broad`: `119 -> 153` wallets (`+35` / `-1` on `mstr-btc-sale` per A19), `142 -> 182` alleged positions (`+40`), `16 -> 26` independent groups (`+11`).
- **A67 Strict Prefix Resolution (`logs/v2_prefix_resolution.csv`):** `1/7` uniquely resolved (`0x88e6 -> 0x88e6bd838cbcb50ced302bd0257cc3635289a3e0`, exact 1 candidate), `3/7` unresolved (`0xc0a` had 2 candidates — already resolved via full Inca PDF address; `0xeeb17` x2 had 0 candidates), `3/7` not attempted (no exact named market).
- **A68 Kalshi Public Market Data:** `42` markets, `48,677` 1-min bars, clean unit-named columns (`n_contracts`, `n_contracts_traded`, `*_yes_price_usd`), `0` trader IDs, strictly excluded from wallet-level tasks.
- **A69 Frozen Gamma Snapshot:** Consolidated and frozen; zero live-lookup drift.
- **A70 P4 Deterministic Double-Run (`logs/p4_determinism_v2.json`):** **PASS** — `8/8` episode/control designs identical, `positions` (`16,994,666` rows) `0` differing cells, `weak_labels` byte-identical. Earlier failed runs (`_failed_run1..3.json`) preserved transparently alongside dated `PROTOCOL.md` notes.
- **Benchmarks (`baselines.json` vs `run15_v2_report.md`):** Every single reported cell matches `baselines.json` identically:
  - `T1s`: LR `0.299–0.771 (5/5)` standard, `0.296–0.632 (2/5)` strict, `0.333–0.750 (5/5)` broad.
  - `T2s_vs_same`: LR `0.702–0.917 (3/4)` A64 (`0.702–1.000 (4/4)` A51; `below_threshold_folds_a64 = ['loco:maduro-2026-01']`).
  - `T2w_vs_same`: LR `0.645–0.918 (3/4)` A64 (`0.645–1.000 (4/4)` A51; `below_threshold_folds_a64 = ['loco:maduro-2026-01']`).
  - `T2open_vs_same`: LR `0.581–0.844 (5/5)` A64 (`0.629–0.900 (2/3)` strict).
  - P2 restricted secondary tasks: `T2s` `0.600–0.814 (3/4)`, `T2w` `0.717–0.756 (2/4)`, `T2open` `0.550–0.834 (4/5)`.
  - P3 market-type check: `case_vs_twin = 0.987`, `twin_vs_placebo = 0.8378`, `flag = False`.
- **Weekly Post-Freeze Intake (`dataset/tools/intake/`):** `weekly_intake.py`, `README.md`, `intake_after_freeze.csv`, `intake_query_log.csv` present and dry-run tested.

---

## 3. Card Audit & Minor `v2.0.1` Polish List

The v2.0.0 card (`dataset/release/README.md`) honestly covers: Chapman lower bound (`31.45`, CI `[27.57, 44.92]`, dependence caveats), outside-list comparison (`53/60` across 10 lists), source concentration (`onchain_analyst` `35.7%`; Inca Digital & Kalshi Exchange `14.3%` each), venues/tiers & Kalshi market-only scope, `conduct_type` vs `charge_basis`, A63 missingness, human-verification placeholders, and explicit limits (selected allegations, 317/331 alleged bets won, no Kalshi IDs, unpublished enforcement invisible).

Fold these 2 minor text cleanups into the `v2.0.1` docs patch once the Zenodo DOI, human blind-check Wilson CIs, and `moneygraph.py` counts are ready:
1. `release/README.md` line 291: list only `maduro-2026-01` (`1` control) under `below_threshold_folds_a64` (drop `israel-rising-lion-2025-06`, which has `9 >= 5` controls and is included in A64).
2. `release/README.md` lines 299 & 301: clarify `54` items for `blind_check_v15/form.csv` and `dataset/tools/moneygraph/moneygraph.py`.

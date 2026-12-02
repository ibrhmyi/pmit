# Run 15 report, part 1: PMITC v1.5.1 (documentation and vocabulary patch)

Date: 2026-12-02. Branch `claude/pmitc-v1`, from `f63ee57` (v1.5.0 + the lead audit `logs/review_v15.md`). Amendment A65 and the documentation fixes were dated and committed in PROTOCOL.md (`8559a07`) before they were applied; none is results-motivated. Every number below was read from the files named next to it.

## What changed
| item | rule | effect (verified) |
|---|---|---|
| `claims.platform` separator | A65 | 1 row: `CL0061` `kalshi+polymarket` -> `kalshi;polymarket` (`logs/a65_vocabulary_log.csv`); release `claims` values now `polymarket` 100, `kalshi` 22, `multi` 1, `kalshi;polymarket` 1. `data/claims.csv` not edited. |
| allowed-values gate | A65 | `claims.platform` joins the gate (`tests/test_release.py`); allowed tokens `polymarket;kalshi;multi` (unused `both` dropped). |
| A63 missingness on the card and in `benchmarks/README.md` | doc fix (a) | Computed by `build/v1/card.py` from `episodes.parquet` (precise, `age_matched`, reliable, `label_standard`, alleged): 140 episodes, 116 NULL (82.9%); 32 without prior history, 84 of 108 lose all history; 24 non-null; same-side age-matched controls 1,395 of 2,676 non-null (52.1%), 428 of 697 among the controls of these positives (61.4%); all-NULL cases `zachxbt-axiom-2026-02` 10/10, `nobel-peace-2025` 8/8, `bubblemaps-military-cluster` 6/6; per fold `bubblemaps-military-cluster` 92/114, `zachxbt-axiom-2026-02` 10/10, `nobel-peace-2025` 8/8, `maduro-2026-01` 4/5, `israel-rising-lion-2025-06` 2/2, `google-yis-2025` 0/1; univariate AUC 0.7304 on the 24 non-null positives. All match `logs/review_v15.md` section 3. The `benchmarks/README.md` shortcut line on `prior_net_long_win_rate` was updated for A63. |
| dangling list | doc fix (b) | The card now reads "...; no case is removed only in part." (0 partly removed cases). |
| verification log | doc fix (c) | `logs/event_time_verification.csv` gains `audit_note` on the 13 source rows of V04, V05, V06, V13 (lead's full-page reads; Snowflake decode re-checked: 2026-02-26T13:41:04.579Z). The other 18 columns are unchanged (re-running `build/v1/a62_verification_log.py` reproduces them exactly); no verdict or cut changed. |
| version | | 1.5.1 in MANIFEST, CITATION (date 2026-12-02), DATASHEET, card, benchmark README, CHANGELOG, `upload_copies.py` (zip name from the manifest). Notebooks, the timeline figure and `pmitc_bench.py` are unchanged and keep "v1.5.0" in their titles. |

## Rebuild of the gitignored files in a fresh environment
This build environment started without the gitignored large files (`fills_part*`, `positions`, `weak_labels`), so they were rebuilt from the pinned inputs before any gate was run:
- Polymarket-v1 @ `6d1bcd52`: 2,105 day files; 746,110,412 fills and 1,538,514 tokens in the catalog (same as run 11). Tape pass 737 s; the raw tape was deleted after the passes.
- Data API v2 re-pull of the 267 case and 305 twin markets of the 2026-11-29 snapshot: row counts identical in all 572 files (2,231,433 and 469,047 rows; `logs/data_api_snapshot_20261129.csv`). The `.json.gz` SHA-256 differ because gzip stores a write time.
- Fill counts reconcile with `logs/fills_counts_by_case.csv`: 46 of 46 (case, source) rows equal.
- **Fill parts: 10 of 10 byte-identical to v1.5.0 (and v1.4.0)**, including the three Data API parts.
- Small tables rewritten by `build/v1/tables.py` (`PMITC_TABLES_ONLY`, new partial mode): `cases`, `claims`, `wallets`, `markets`, `placebo_markets`, `contradictions`, `edges`, `twin_markets`, `hard_negatives`, `claim_wallet_links`, `claim_positions` came out byte-identical to the committed files (CSV and parquet).
- `positions` (15,323,538 rows) and `weak_labels` (2,651,672 rows): same row counts, **different SHA-256** from v1.5.0. `weak_labels` is written without an ORDER BY (1,325,648 adjacent rows out of wallet order in this build), so its byte layout depends on DuckDB's parallel write order. `positions` is written in primary-key order, so its difference is in values; the known candidates are the timestamp-tie choices of `arg_min(price, ts)` in `positions.py`/`directional.py` (deferred P4 item). The v1.5.0 copies of these two files are not available in this environment, so the differing cells could not be listed. Content check (`build/v1/v151_content_check.py`, `logs/v151_content_check.json`): every positions-derived number in `baselines.json` that needs no tuning is reproduced exactly (`excluded_unreliable`; T1s precise `label_standard` 12,383 rows / 140 positives and `label_strict` 3,450 / 21; every univariate AUC; fold ranges of gate1_rule, account_age_heuristic and logistic_regression). The v1.5.1 MANIFEST lists the rebuilt files. Sorting `weak_labels` and the tie-breaks are part of A70 P4 (v2.0).

## Gates
| package | result |
|---|---|
| `release/` | 131 passed |
| `release_safe/` | 129 passed, 2 skipped (Data API fill parts withheld by design) |
| `upload/hf` | 131 passed |
| `upload_copies.py` | 70 HF files, 71 Kaggle files, 0 mismatches, 0 data files without a Kaggle resource; `upload/zenodo/pmitc-v1.5.1.zip` 3,624,062,184 bytes, SHA-256 `8808f041572685150ed651f46f70dc08452920b425877f55ee7546a7538439f7` (final, after the CHANGELOG line was written) |
| `verify_upload.py` (`origin/claude/pmitc-release-prep`) | all SHA-256 match: release 70/70, HF 70/70, Kaggle 69/69, Zenodo zip 70/70. One reported error: the Kaggle `id` in `dataset-metadata.json` is still the placeholder `<kaggle-username>/...` (owner's account; not set by the build). |

A first `release/` run failed `test_no_bytecode_in_package` because the content check had imported `pmitc_bench.py` and left `benchmarks/__pycache__`; it was removed, the check now sets `sys.dont_write_bytecode`, and the full run passed (131).

## Changed files against v1.5.0 (MANIFEST)
`README.md`, `benchmarks/README.md`, `dataset-metadata.json`, `docs/{CHANGELOG,CITATION.cff,CODEBOOK,DATASHEET,PROTOCOL,README}`, `data/claims.{csv,parquet}` (A65; same row count and size), `data/positions.parquet`, `data/weak_labels.parquet` (rebuild, see above). No file added or removed (70).

## Owner actions
Push tags `v1.4.0` (`c391520`), `v1.5.0` and `v1.5.1` from an environment with ref-write access; replace the Kaggle placeholder id before any Kaggle upload. Nothing was uploaded.

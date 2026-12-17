# A77 phase 1: from-scratch reproduction of v2.0.0

Driver: [`rebuild.sh`](rebuild.sh) (stages `tape pull wl fills labels mm_dir coord episodes positions post tables bench`), run in a detached
worktree of `a7c3729` (the v2.0.0 data/ inputs) with Python 3.13, release written there, never into this checkout's `dataset/release/`.
Decisions: [DECISIONS.md](DECISIONS.md). Stage timings: [phase1/timings_phase1.log](phase1/timings_phase1.log) (positions includes a ~19 h quota suspension).
Comparison against Hugging Face `ibrhmyi/pmit` v2.0.0: [`compare.py`](compare.py) → [phase1/compare_v200.csv](phase1/compare_v200.csv) / [.json](phase1/compare_v200.json);
per-column value diffs on the table key: [`diffcols.py`](diffcols.py) → [phase1/diffcols.json](phase1/diffcols.json) (floats: relative tolerance 1e-9, the A56 reading);
Data API drift: [`api_drift.py`](api_drift.py) → [phase1/api_drift.csv](phase1/api_drift.csv).

## Inputs
- Tape `TimeSeventeen/Polymarket-v1@6d1bcd52`: 2,105 files; catalog 1,538,514 tokens and 746,110,412 fills, both equal to run 11 (REBUILD.md).
- Data API trades re-pulled for exactly the v2.0.0 lists (`logs/data_api_snapshot_*.csv`, [`pull_lists.py`](pull_lists.py)): 267 + 164 case markets, 305 twin markets.
  Decoded rows equal v2.0.0 for all 736 markets (2,231,433 + 1,378,415 case, 469,047 twin); 0 of 736 gzip SHA-256 match (compressed bytes differ; rows do not).
- Gamma activity re-pulled for the 305 labelled-wallet addresses (`build/pull_activity.py`, needs `logs/gamma_raw/` to exist). This is where drift enters (below).

## Result: 41 of 51 release files byte-identical (SHA-256)
Identical: 11 of the 12 fills parts (all but the label-other Data API part), markets, cases, claims, wallets, twin/placebo markets, hard negatives,
splits and every other small table. The 10 that differ, with cause:

| File | Rows v2.0.0 → rebuilt | Key diff | What differs | Cause |
|---|---|---|---|---|
| fills_part012_label_other_data_api_v2 | 50,667 → 51,011 | 40,619 / 40,963 leg_ids only on one side | +344 rows, +154,611.77 USDC | activity drift: labelled wallets' Gamma activity now returns more rows; leg_ids are positional so most change |
| contradictions (csv, parquet) | 40 → 40 | 0 | CX019 observed_value/evidence | same activity drift (one labelled wallet's activity total changed) |
| episodes (csv, parquet) | 64,963 → 64,963 | 0 | 421/61/335 float cells (max abs 4.4e-10); `redemption_delay_hours_post` NULL → value in 120 rows | float summation order; activity drift (4 labelled wallets: 3 bubblemaps-military-cluster, 1 iran-strike) |
| controls (csv, parquet) | 60,847 → 60,847 | 0 | none beyond 1e-9 relative | float summation order |
| market_minutes | 2,210,333 → 2,210,333 | 0 | none beyond 1e-9 relative | float summation order |
| positions | 16,994,666 → 16,994,666 | 0 | floats beyond 1e-9 relative in 16,366 / 26,076 / 7,861 cells (full_sets / directional shares / directional cost); 4 rows flip `is_directional_position` (and their first-buy fields); `triggering_suspect` 30 | float summation order (the 4 flips sit at the 1e-6 share threshold); tie order among equally ranked suspects |
| weak_labels | 2,651,672 → 2,651,672 | 0 | `triggering_suspect` in 13 rows | tie order among equally ranked suspects |

No row of the case or label sets is lost or gained; labels, splits and every key set are identical. The only substantive drift is the
Gamma activity of labelled wallets (REBUILD.md warns about Data API drift); it is reported, not corrected.

Tracked inputs the build rewrites (scratch worktree, `git diff` against `a7c3729`): `data/coordinated_candidates.csv` (24,927 rows; row order
changes and 15 rows differ, the same tie order as `triggering_suspect`), `data/contradictions.csv` (CX019, as above),
`logs/econ_summary.json` and `logs/amount_checks.csv` (the +344 label-other Data API rows).

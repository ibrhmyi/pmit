# Model table (v2.1)

Every wallet's Polymarket fill legs in the claim markets and in their twins and placebos. One row per (case, market, leg). A market shared by several cases appears once per case.

## Which cuts this build reflects

This build reflects the **final v2.1 cuts** from the cut-stage rerun at commit `1da8ae7` on `devin/pmit-v2.1`: the git-tracked `release/data/markets.parquet` (316 unreliable case-market cuts in 9 cases after A71/A72), plus PR #17's quarter-hour cuts. W136 has 27 markets at 2024-08-06T12:45Z, and W026 has 1 market at 2025-12-04T08:00Z, with 36 shared markets held at the A36 midnight cut. PR #18's cases are staging-only under A73 and are not in this table. The optional `later_*` columns are filled for 102 conditions (10.9M rows). They are metadata only and never replace `cut_utc`. Use the `markets.parquet` from this branch, not the v2.0.0 copy on Hugging Face. If the cuts change again, rerun the builder (step 3 below); the fills do not change.

## Get it in a fresh session

The table is 1.3 GB (zstd), so it stays out of git (like `release/data/fills_part*`). To rebuild it:

1. Download `fills_part*.parquet`, plus the other git-ignored release Parquet files, from the Hugging Face dataset `ibrhmyi/pmit` (https://huggingface.co/datasets/ibrhmyi/pmit) into `dataset/release/data/`. The fills do not change in v2.1, because news cuts do not affect fills.
2. Rebuild the v2.1 release tables with the rebuild driver in `dataset/build/v2_1/g_rebuild/` (branch `devin/pmit-v2.1-g`, PR #10). Skip this step to build against the v2.0.0 cuts, as this commit does. This writes the v2.1 `markets.parquet`, `twin_markets.parquet` and `placebo_markets.parquet`.
3. Run `pip install -r requirements.txt`, which includes duckdb, then `python3 dataset/build/v2_1/h_model_table/build_model_table.py` from the repo root (~8 min, 16 GB RAM). It writes `model_fills.parquet`, `model_markets.csv` and `summary.json` here.

Rerun step 3 after any cut change to refresh the cut columns.

## Columns (model_fills.parquet)

| Column | Meaning |
|---|---|
| fill_id, leg_id | fill and leg ids from release `fills` (one fill has a maker leg and a taker leg) |
| condition, token | condition_id and asset_id (lower case) |
| wallet, side | wallet and its side of the leg (BUY/SELL) |
| price, size, usdc | price in USDC per share, shares, USDC notional |
| ts | fill time (UTC) |
| source | `hf_polymarket_v1` (full tape) or `data_api_v2` |
| post_tape_data_api | true for Data API rows after 2026-04-28. Completeness is not verified, so exclude these rows to be safe |
| case_id, market_set, case_condition | the case, `case`/`twin`/`placebo`, and the claim market a comparison market is matched to |
| cut_utc | news cut. Case markets use `t_news_market_utc`; twins and placebos use the position-matched `t_ref_precise_utc`, or `t_ref_day_utc` when that is missing |
| cut_precision | `minute`, `quarter_hour`, `hour`, `window`, `day_start_fallback`, `scheduled` (scheduled start), `deadline` (market deadline rule), `verified_market_time` (A72), `a36_shared_cut` (the market's own precise time is overridden by the A36 cut of a case sharing the condition, e.g. the 36 W026 Google markets held at the CFTC FOIA case's midnight cut) |
| cut_reliable | `t_news_reliable` of the claim market. False for every fallback comparison cut |
| is_pre_cut | ts < cut_utc. **Anything used as a model feature must come only from rows where this is true** |
| label_broad | the wallet is a label_broad wallet of this case |
| later_sourced_time_utc, later_precision, later_flag | optional A71 round-3 column: a sourced news time after the frozen day ("after frozen day, not A71"). For experiments only; never a cut |

Kalshi markets are not included: Kalshi data has no wallet or account ids, only market-level minute bars (`kalshi_market_minutes`).

## This build (v2.0.0 cuts)

78,308,933 rows: 30.1M case, 17.0M twin and 31.2M placebo. 1,467,475 wallets, 152 of them label_broad. 61.8M rows are pre-cut. Counts by set and by cut precision are in `summary.json`; the per-market cuts are in `model_markets.csv`.

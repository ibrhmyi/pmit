# PMITC v2.0 build (`dataset/build/v2/`)

Rules: PROTOCOL.md A66-A70 (pre-registered 2026-12-02, commit `2503d88`), on top of A1-A65. Inputs from `origin/claude/pmitc-v2-merge` are read only (extracted into `out/v2/inputs/<sha>/`, gitignored); nothing under `dataset/v2/` is edited.

| script | rule | writes |
|---|---|---|
| `freeze_inputs.py <commit> [--dry-run]` | A66 | `logs/v2_input_freeze.json` (commit SHA + SHA-256 of every input, checked against `FREEZE_MANIFEST_V2_META.json`; stops on any mismatch) |
| `integrate.py <inputs> [--dry-run]` | A66 | `out/v2/tables/{cases,claims_v2_appended,wallets_v2_full,wallets_v2_prefix,contradictions_v2_appended,aggregate_disclosures,case_map}.csv`, `logs/v2_integration_report.json` |
| `prefix_resolution.py <inputs> '<fills glob>' [--dry-run]` | A67 | `logs/v2_prefix_resolution.csv` (exactly-one rule; candidates of unresolved prefixes never written), `out/v2/tables/wallets_v2_prefix_resolved.csv` |
| `kalshi_ingest.py <inputs> [--dry-run]` | A68 | `out/v2/tables/kalshi_{markets,market_minutes}.parquet` (keys `(actor_case_id, ticker[, minute_utc])`; no trader-id columns), `logs/v2_kalshi_ingest.json` |
| `gamma_snapshot.py [--fetch <list>] [--dry-run]` | A69 | `logs/gamma_profiles_snapshot_v2.csv` + `out/v2/gamma_profiles_snapshot_v2.parquet`; the build then runs with `PMITC_GAMMA_SNAPSHOT=logs/gamma_profiles_snapshot_v2.csv` (`v1/coordinated.py`, `v1/hard_negatives.py` read only the snapshot) |
| `p4_determinism.py <work> <tmp> [--designs ...] [--skip-positions] [--dry-run]` | A70 P4(d) | `logs/p4_determinism_v2.json` (both versions x 4 designs, seed 192, positions; 1e-9 relative) |

A70 code changes in the shared v1 scripts: P4(a) exact decimal share sums behind the net-long test (`v1/episodes.py`, two places); P4(b) guarded OLS `size_price_slope` (NULL when fewer than 2 distinct prices or price variance <= 1e-12); P4(c) `arg_min(price, (ts, leg_id))` in `v1/positions.py` and `v1/directional.py`, `weak_labels` written in wallet order (`build/weak_labels.py`, `v1/tables.py`). P2/P3 in `release/benchmarks/pmitc_bench.py`: `T2*_vs_same_restricted` (secondary), A57 without `ladder_rank`, wallet-level headline T2 (mapping effect), T3 case-vs-placebo and twin-vs-placebo with the market-type flag.

## Phase B order (after the owner's GO with the frozen SHA)
1. `freeze_inputs.py <frozen sha>`
2. `integrate.py out/v2/inputs/<sha>`; merge into `data/` source tables for the v1 pipeline (cases, claims, wallet_labels, markets from `market_map_v2`, claim_positions from `claim_positions_v2`, event times from `event_times_v2`)
3. tape: Data API v2 pulls for new post-tape case markets (dated snapshot + SHA-256 log, A24/A53), `hf_pass_v7.py` / `hf_pass_v9.py` for in-tape markets and new full wallets; delete the raw tape after the passes
4. `prefix_resolution.py` on the new fills
5. `kalshi_ingest.py`
6. `gamma_snapshot.py --fetch <new addresses>` (once), then the full v1 order (`dataset/README.md`) with `PMITC_GAMMA_SNAPSHOT` set
7. `p4_determinism.py`, benchmarks (seeds 192-196), card, release copies, gates

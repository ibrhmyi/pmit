# Item g (A77 rebuild machinery): decisions log

Each open choice is taken the more conservative way and logged with its reason. Rules: `dataset/PROTOCOL.md` A77 (A66-A70 build order, `build/v2/README.md` Phase B steps 2-7).

| date (UTC) | decision | reason |
|---|---|---|
| 2026-12-05 | Phase 1 builds in a separate git worktree of this branch (`~/work/build`, detached at the branch head); every pipeline write (`out/`, `logs/`, `data/`, `release/`) lands in that worktree's `dataset/`, whose `release/` is the scratch release dir. Nothing in this branch's `dataset/release/` or `dataset/data/` is touched in phase 1. | The v1 scripts hard-code `release/data` and edit some `data/*.csv` in place (labels.py, label_sets.py, coordinated.py, hard_negatives.py); a separate checkout keeps the shipped files untouched and lets `git diff` in the worktree show every input drift. |
| 2026-12-05 | The `data/*.csv` source tables are taken as committed (A47: data CSVs are inputs). The selection steps that only rewrite them (`v2/merge_sources.py`, `placebo_markets.py`, `v1/twin_markets.py`, `v1/market_times.py`, `v2/keep_v1_cuts.py`, `v1/ref_times.py`) are not rerun. | They need inputs not in git or on HF (Gamma event caches, the post-tape Gamma snapshot) and would change frozen v2.0.0 inputs; rerunning them is not needed to reproduce the release tables from `data/`. |
| 2026-12-05 | Gamma profiles: `PMITC_GAMMA_SNAPSHOT=logs/gamma_profiles_snapshot_v2.csv` (A69); no profile is looked up during the build. | A69 frozen snapshot; a live look-up would drift. |
| 2026-12-05 | Data API v2 trades are re-pulled for exactly the condition ids of `logs/data_api_snapshot_20261129.csv` (267 case, 305 twin) and `logs/data_api_snapshot_20261202.csv` (164 v2 case markets); activity for every address in `data/wallet_labels.csv` (305). Drift against the snapshots is reported per file, never corrected. | Same pull lists as v2.0.0; the API keeps returning new rows (REBUILD.md). |
| 2026-12-05 | Python 3.13 venv with the pinned `requirements.txt`; the VM's system Python (3.10) is not used. | Pinned build environment. |

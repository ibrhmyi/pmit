# Run 15, part 2: v2.0.0 scaffold readiness (Phase A.2, `claude/pmitc-v2-build`)

Date: 2026-12-02. Branch `claude/pmitc-v2-build` from v1.5.1 (`68f654c`). A66-A70 were committed in PROTOCOL.md (`2503d88`) before any v2 code was written or run. Nothing below is a v2 result; dry runs only.

## Dry runs against `origin/claude/pmitc-v2-merge` @ `f741311` (FREEZE_MANIFEST_V2_META.json present at that commit; Phase B not started)
| script | result (dry-run logs) |
|---|---|
| `freeze_inputs.py --dry-run` | 23 of 23 manifest SHA-256 match, 0 files outside the manifest (`logs/v2_input_freeze_dryrun.json`; the real `v2_input_freeze.json` is written only in Phase B.1) |
| `integrate.py --dry-run` | cases 66 v1 + 26 new + 19 split = 111 (27 v1 rows enriched); claims 124 + 157 appended (36 v2 duplicates of v1 claims) = 281; wallets 54 full (47 new wallet-case pairs; 44 in positive, 10 in non-positive cases) + 7 prefixes; 20 contradictions; 37 aggregate disclosures. Open issue for Phase B: 1 v2 claim has an empty `actor_case_id` (`logs/v2_integration_report_dryrun.json`). |
| `prefix_resolution.py --dry-run` | 7 prefixes: 4 with named markets (Iran 0xc0a, 0xeeb17 x2, 0x88e6; 2-3 markets each), 3 not attempted under A67 because no named market matches exactly (Google `0xAf6` names none; the Maduro masked prefix names a complaint title, and the full address is already in the data from the same source; the Nvidia slug matches no market). Fills not read (`logs/v2_prefix_resolution_dryrun.csv`). |
| `kalshi_ingest.py --dry-run` | ok: 42 markets keyed `(actor_case_id, ticker)` (one market sits in two cases), 48,677 minute bars, keys unique, no trader-identifier column, yes prices in [0.001, 0.999]; 2 listed rows without a public ticker and 5 markets without minute bars are logged, not imputed (`logs/v2_kalshi_ingest_dryrun.json`). |
| `gamma_snapshot.py --dry-run` | 20,750 cached addresses consolidated (19,078 with `created_at`, 1,668 `not_found`); 2 corrupted rows of the run-7 cache dropped and counted; no fetch. |
| `p4_determinism.py --dry-run --designs precise/standard --skip-positions` | PASS: with the P4 fixes, two runs give identical episodes (9,726 rows) and controls (9,199), 0 key differences, 0 cells outside 1e-9 (`logs/p4_determinism_v2_dryrun.json`). |
| `pmitc_bench.py --quick` (P2/P3 patched) | ran through precise `label_standard` and `label_strict` (P2 restricted tasks, A57 without `ladder_rank`, wallet-level headline T2) without error before the 30-min background limit stopped it. The P3(b) T3 functions were then run directly: case vs twin (untuned) reproduces the shipped T3 (484 vs 2,292 markets; LR 0.5001-0.9804); case vs placebo and twin vs placebo run. These numbers are a code check on v1.5.1 data, not v2 results. |

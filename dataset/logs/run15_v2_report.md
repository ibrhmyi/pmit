# Run 15, part 3: PMITC v2.0.0 (Phase B)

Date: 2026-12-02. Branch `claude/pmitc-v2-build`. Rules: A66-A70 (pre-registered before any v2 code ran) and the dated Phase-B notes to A66/A67 and A70 P4 in PROTOCOL.md. Every number below is read from the release files by `build/v2/run15_v2_report.py`.

## B.1 Frozen inputs
`origin/claude/pmitc-v2-merge` @ `f741311e0e40e23dd42065131cff622b4c2c5a51`: 23 of 23 manifest SHA-256 verified (`frozen_verified`; `logs/v2_input_freeze.json`). Merge (`logs/v2_merge_sources.json`): claims 124 + 156; 1 AGGREGATE_ONLY claim excluded (B-CL0111); wallets +47 (address, case) pairs; markets +180 rows (92 new condition ids); claim positions +114 (252 unspecified-side rows not mapped).

## Tables (rows, v1.5.1 -> v2.0.0; MANIFEST, checked against the parquet files)
| table | v1.5.1 | v2.0.0 |
|---|---|---|
| cases | 66 | 111 |
| claims | 124 | 280 |
| wallets | 260 | 308 |
| markets | 1107 | 1287 |
| claim_positions | 178 | 292 |
| claim_wallet_links | 58 | 144 |
| contradictions | 17 | 40 |
| edges | 416 | 416 |
| placebo_markets | 4440 | 5174 |
| twin_markets | 3333 | 4120 |
| hard_negatives | 11675 | 12667 |
| episodes | 60115 | 64963 |
| controls | 56355 | 60847 |
| positions | 15323538 | 16994666 |
| weak_labels | 2651672 | 2651672 |
| market_minutes | 1851027 | 2210333 |
| aggregate_disclosures | - | 37 |
| kalshi_markets | - | 42 |
| kalshi_market_minutes | - | 48677 |
| fills | 66064533 | 72728608 |

## B.2 Headline detection-learning yield (`logs/v2_yield.json`)
Wallet-level positives ((wallet, case) pairs):

| set | v1.5.1 | v2.0.0 | new | lost |
|---|---|---|---|---|
| label_strict | 19 | 30 | +11 | 0 |
| label_standard | 112 | 125 | +13 | 0 |
| label_broad | 119 | 153 | +35 | 1 |

Lost: [['0x976685b6e867a0400085b1273309e84cd0fc627c', 'mstr-btc-sale']] (A19: a v2 E6 oracle-resolution claim makes the case's label family `informed_trading;oracle_resolution`).

Alleged positions (A35; reliable precise episodes, distinct case/market/wallet/side):

| set | v1.5.1 | v2.0.0 | new |
|---|---|---|---|
| label_strict | 21 | 48 | +27 |
| label_standard | 140 | 166 | +26 |
| label_broad | 142 | 182 | +40 |

Independent connected A37 groups holding a positive:

| set | v1.5.1 | v2.0.0 | new groups |
|---|---|---|---|
| label_strict | 6 | 8 | 2 (biden-pardons, nobel-peace-2025) |
| label_standard | 9 | 10 | 1 (ballon-dor-2026) |
| label_broad | 16 | 26 | 11 (arbitrum-airdrop-2023, ballon-dor-2026, eurovision-2027-host-city-0xe9bc, inca-biden-dropout-2024-07, inca-dior-director-2025, inca-hbo-satoshi-2024, inca-israel-nuclear-2024, inca-lord-miles-fast-2025, inca-thailand-cambodia-2025-07, inca-us-iran-strike-saturday-2025-06, openai-browser-2025-10) |

Benchmark folds (A37 groups with >= 3 `label_standard` wallets): 6 -> 7.

A67 prefixes (`logs/v2_prefix_resolution.csv`): 7 rows; not_attempted 3, unresolved 3, resolved 1.

## B.3 Kalshi (A68)
`kalshi_markets` 42 markets, `kalshi_market_minutes` 48,677 bars; keys unique; trader-identifier columns: none; 2 listed rows without a public ticker and 5 markets without bars are logged, not imputed.

## B.4 P4 deterministic double run (`logs/p4_determinism_v2.json`): PASS
| design | episodes identical | controls identical |
|---|---|---|
| precise/standard | True | True |
| precise/age_matched | True | True |
| precise/winrate_matched | True | True |
| precise/open | True | True |
| day/standard | True | True |
| day/age_matched | True | True |
| day/winrate_matched | True | True |
| day/open | True | True |

positions: True (rows 16994666; differing columns {}); weak_labels: True (bytes identical True). Earlier failed runs are kept (`logs/p4_determinism_v2_failed_run1.json`, `_failed_run2.json`, `_failed_run3.json`) with the three dated notes to A70 P4 that fixed them (exact sums in weak_labels and the weighted median, exact f5, exact sums throughout positions; precision 1e-12 by the note after the first gate run).

## Benchmarks (A64 headline, A51 alongside; precise; logistic regression)
| task | label_standard A64 | label_standard A51 | label_strict | label_broad |
|---|---|---|---|---|
| T1s | 0.299-0.771 (5 of 5) | 0.299-0.771 (5 of 5) | 0.296-0.632 (2 of 5) | 0.333-0.750 (5 of 5) |
| T2s_vs_same | 0.702-0.917 (3 of 4) | 0.702-1.000 (4 of 4) | 0.670-0.929 (2 of 3) | 0.694-0.901 (3 of 4) |
| T2w_vs_same | 0.645-0.918 (3 of 4) | 0.645-1.000 (4 of 4) | 0.624-0.922 (2 of 3) | 0.676-0.909 (3 of 4) |
| T2open_vs_same | 0.581-0.844 (5 of 5) | 0.581-0.844 (5 of 5) | 0.629-0.900 (2 of 3) | 0.600-0.868 (5 of 5) |

P2 (secondary):

| task | label_standard A64 |
|---|---|
| T2s_vs_same_restricted | 0.600-0.814 (3 of 4) |
| T2w_vs_same_restricted | 0.717-0.756 (2 of 4) |
| T2open_vs_same_restricted | 0.550-0.834 (4 of 5) |

P3 market-type check: {'rule': 'A70 P3(b): twin-vs-placebo AUC within 0.05 of case-vs-twin -> T3 measures market type', 'case_vs_twin_lr_loco_max': 0.987, 'twin_vs_placebo_lr_loco_max': 0.8378, 'flag': False}

## Gates
{
 "release": "148 passed in 52.31s",
 "release_safe": "146 passed, 2 skipped in 53.75s",
 "upload_hf": "148 passed in 50.48s",
 "verify_upload": {
  "matched_lines": [
   "  source release: 78/78 matched",
   "  hf: 78/78 matched",
   "  kaggle: 77/77 matched",
   "  zenodo zip: 78/78 matched (zip sha256=d584828894987c6f...)"
  ],
  "errors": [
   "  1. [kaggle] PLACEHOLDER ID NOT REPLACED in dataset-metadata.json: id='<kaggle-username>/pmitc-prediction-market-informed-trading'"
  ]
 }
}

Upload copies: {'hf_files': 78, 'kaggle_files': 79, 'zip_bytes': 3932372405, 'mismatches': [], 'kaggle_data_files_without_resource': []}

# Case evidence strength (v2.1)

`case_evidence_strength.csv` has one row per case: the 111 release cases plus the 3 A73 staged cases (`staged = true`). Staged cases are staging-only: they are never in labels or the model table. Rebuild it with `python3 dataset/build/v2_1/i_evidence/build_evidence_strength.py`, run from the repo root.

`evidence_strength` is the strongest level that applies:

| Value | Rule | Cases |
|---|---|---:|
| onchain_confirmed_money_link | at least one claimed wallet or money link confirmed on-chain (`d_moneygraph/claimed_links_checked.csv`, status confirmed) | 4 |
| multiple_independent_sources | 2 or more distinct `source_name`s with an alleging or confirming claim | 40 |
| single_allegation | 1 such source, or a Kalshi disciplinary notice (KDA/KE), whose notice is its only source (`official_exchange_notice = true`) | 61 |
| (empty) | no alleging or confirming claim: controls, cleared cases and context-only cases | 9 |

Conservative choices:
- Verified funding transfers to label_broad wallets that no claim names do not count as a money link. They appear as `n_funding_edges_to_label_broad`.
- Sources are counted by distinct publisher name, without checking whether one publisher copies another.

The 9 unmarked cases are election-2024, french-whale-2024, the 4 nobel-2025 sub-groups, polymarket-nfl-mvp-whale, railgun-venezuela-control and survivor-50-2026. The 3 staged cases are: tennis-hua-hin single_allegation, sweden-pm-coalition single_allegation (its funding path is not independently reproduced), and kalshi-former-lawmaker-pardons multiple_independent_sources.

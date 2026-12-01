# Run 14 report: PMITC v1.5.0 (correctness patch)

Date: 2026-12-01. Branch `claude/pmitc-v1`, from `c391520` (v1.4.0). Amendments A61-A64 and the small fixes were dated and committed in PROTOCOL.md (commit 719eb35 and its notes) before anything was computed with them; A63 and A64 are labelled results-motivated.

## Step 0: tag
`v1.4.0` was created locally on `c391520`. **The push of the tag was refused** (the git proxy rejects tag pushes and the GitHub API returned 403 on ref writes). It needs to be pushed from an environment with ref-write access.

## A62: verification of the 12 pending precise times
17 market groups (V01-V17) over 358 market rows in 16 cases; 46 source rows in `logs/event_time_verification.csv`. Sources were read as search-result text (news hosts were not reachable from the build environment; dated note to A62). Verdicts: 9 confirm, 4 earlier (cut moved), 4 later (cut kept, noted). `confirm` includes a later time inside the cut's stated precision (V03).

| id | cases | market question | markets | cut before | verified time | verdict | cut after | sources |
|---|---|---|---|---|---|---|---|---|
| V01 | arbitrum-airdrop-2023 | airdrop by date | 1 | 2023-03-16T13:00:00Z | 2023-03-16T13:00:00Z | confirm | 2023-03-16T13:00:00Z | 2 |
| V02 | btc-etf-2024 | approval by date | 1 | 2024-01-10T20:50:00Z | 2024-01-10T20:50:00Z | confirm | 2024-01-10T20:50:00Z | 3 |
| V03 | iran-strike-2024-10 | strike by date / today | 3 | 2024-10-01T15:57:00Z | 2024-10-01T16:30:00Z | confirm | 2024-10-01T15:57:00Z | 2 |
| V04 | pope-conclave-2025 | identity of the next pope | 28 | 2025-05-08T17:25:00Z | 2025-05-08T17:13:00Z | earlier | 2025-05-08T17:13:00Z | 5 |
| V05 | pope-conclave-2025 | pope elected by date | 1 | 2025-05-08T17:25:00Z | 2025-05-08T16:07:00Z | earlier | 2025-05-08T16:07:00Z | 3 |
| V06 | israel-rising-lion-2025-06; israel-strike-2025-06-week | Israeli military action by date | 2 | 2025-06-13T00:00:00Z | 2025-06-12T23:30:00Z | earlier | 2025-06-12T23:30:00Z | 3 |
| V07 | israel-rising-lion-2025-06 | Israeli strike on a named later day | 17 | 2025-06-13T00:00:00Z | 2025-06-14T00:00:00Z | later | 2025-06-13T00:00:00Z | 2 |
| V08 | us-iran-strike-2025-06 | US military action by date | 4 | 2025-06-21T23:50:00Z | 2025-06-21T23:50:00Z | confirm | 2025-06-21T23:50:00Z | 2 |
| V09 | nobel-peace-2025 | Nobel Peace Prize laureate | 35 | 2025-10-10T09:00:00Z | 2025-10-10T09:00:00Z | confirm | 2025-10-10T09:00:00Z | 3 |
| V10 | gemini3-release-2025 | release by / on date | 26 | 2025-11-18T16:00:00Z | 2025-11-18T16:00:00Z | confirm | 2025-11-18T16:00:00Z | 3 |
| V11 | maduro-2026-01; railgun-venezuela-control | Maduro out by date | 6 | 2026-01-03T05:30:00Z | 2026-01-03T09:21:00Z | later | 2026-01-03T05:30:00Z | 3 |
| V12 | railgun-venezuela-control | US military action in Venezuela by date | 33 | 2026-01-03T05:30:00Z | 2026-01-03T05:30:00Z | confirm | 2026-01-03T05:30:00Z | 3 |
| V13 | zachxbt-axiom-2026-02 | company accused of insider trading | 40 | 2026-02-26T14:16:00Z | 2026-02-26T13:41:00Z | earlier | 2026-02-26T13:41:00Z | 2 |
| V14 | bubblemaps-military-cluster; us-iran-strike-2026-02-28 | US strike on Iran by date | 65 | 2026-02-28T06:15:00Z | 2026-02-28T06:15:00Z | confirm | 2026-02-28T06:15:00Z | 3 |
| V15 | bubblemaps-military-cluster; khamenei-removal-2026 | Khamenei out by date | 1 | 2026-02-28T06:15:00Z | 2026-02-28T12:00:00Z | later | 2026-02-28T06:15:00Z | 3 |
| V16 | bubblemaps-military-cluster; us-iran-ceasefire-2026-04-07 | ceasefire by an early-March date | 3 | 2026-02-28T06:15:00Z | 2026-04-07T22:00:00Z | later | 2026-02-28T06:15:00Z | 2 |
| V17 | bubblemaps-military-cluster; us-iran-ceasefire-2026-04-07 | ceasefire by date | 8 | 2026-04-07T22:00:00Z | 2026-04-07T22:00:00Z | confirm | 2026-04-07T22:00:00Z | 3 |

Pope: identity markets take the name announcement (V04, 17:13 UTC), the elected-by market takes white smoke (V05, 16:07 UTC). Israel: the earlier report of explosions in Tehran (V06, 2025-06-12 23:30 UTC) moves the action-by-date cut; the daily markets for later named days stay (V07, later). Each disagreement is a contradictions row (CX006-CX017); no claim was edited.

## Every changed cut and its effect
| case | group | markets | precise cut | day cut |
|---|---|---|---|---|
| gemini3-release-2025 | A61 | 26 | unchanged (2025-11-18 16:00) | 2025-11-01 -> 2025-11-18 |
| pope-conclave-2025 | V04 | 28 | 17:25 -> 17:13 | unchanged |
| pope-conclave-2025 | V05 | 1 | 17:25 -> 16:07 | unchanged |
| israel-rising-lion-2025-06 | V06 | 2 | 2025-06-13 00:00 -> 2025-06-12 23:30 | 06-13 -> 06-12 |
| israel-strike-2025-06-week | V06 | 1 | as above | 06-13 -> 06-12 |
| zachxbt-axiom-2026-02 | V13 | 40 | 14:16 -> 13:41 | unchanged |

Effect (standard design, `logs/run14_compare.json`):
- Episodes 60,175 -> 60,115 rows over all designs and seeds. Standard design: day 7,836 -> 7,823, precise 9,738 -> 9,726. Added/removed by unit: israel-rising-lion day +1/-45, precise +1/-1; zachxbt precise +30/-46.
- Suspected episodes: day 98 -> 97 (one Israel episode now falls after the earlier day cut), precise 143 -> 143. `label_standard` positives: day 95 -> 94, precise 140 -> 140. Pope and Gemini have no episodes; their changes reach market minutes, positions, hard negatives, placebos and twins only.
- Folds: no benchmark fold gained or lost a positive (Israel is not a benchmark group). The zachxbt fold keeps n+ = 10 with fewer controls (T2s_vs_same n- 11). Fold metrics moved because of the A63 feature and the changed controls.

## A63 diagnostic (`logs/a63_prior_wr_diagnostic.json`, v1.4.0 data, precise, label_standard)
- 140 alleged episodes, 108 with prior net-long history (median 5.0 markets).
- 48.2% of all prior net-long markets are PMITC case markets (45.3% are case markets of the same group); mean per-episode share 0.843.
- 0 of those markets are the wallet's own alleged positions in another case.
- Mean prior win rate 0.910 with case markets, 0.635 without; 84 episodes have no history left. Recomputation matched the released feature in every episode.

The new T2 input `prior_net_long_win_rate_excl_case` (A63 b) and the A57 columns:

| task | LR, A64 headline (excl_case) | without the history feature | with the old feature | univariate AUC old / excl_case |
|---|---|---|---|---|
| T2s_vs_same | 0.644–0.891 (2) | 0.526–0.900 (2) | 0.811–0.955 (2) | 0.922 / 0.7304 |
| T2w_vs_same | 0.636–0.920 (2) | 0.636–0.920 (2) | 0.741–0.920 (2) | 0.8317 / 0.5453 |
| T2open_vs_same | 0.548–0.900 (4) | 0.520–0.885 (4) | 0.630–0.940 (4) | 0.9171 / 0.739 |

## A64 table (precise, label_standard)
| task | fold | n+ | n- (both-class cases) | A51 evaluable | A64 evaluable |
|---|---|---|---|---|---|
| T1s | bubblemaps-military-cluster | 114 | 11579 | True | True |
| T1s | maduro-2026-01 | 5 | 193 | True | True |
| T1s | nobel-peace-2025 | 8 | 46 | True | True |
| T1s | zachxbt-axiom-2026-02 | 10 | 322 | True | True |
| T2s_vs_same | bubblemaps-military-cluster | 114 | 162 | True | True |
| T2s_vs_same | maduro-2026-01 | 5 | 1 | True | False |
| T2s_vs_same | nobel-peace-2025 | 8 | 2 | True | False |
| T2s_vs_same | zachxbt-axiom-2026-02 | 10 | 11 | True | True |
| T2w_vs_same | bubblemaps-military-cluster | 114 | 100 | True | True |
| T2w_vs_same | maduro-2026-01 | 5 | 1 | True | False |
| T2w_vs_same | nobel-peace-2025 | 8 | 2 | True | False |
| T2w_vs_same | zachxbt-axiom-2026-02 | 10 | 10 | True | True |
| T2open_vs_same | bubblemaps-military-cluster | 114 | 383 | True | True |
| T2open_vs_same | maduro-2026-01 | 5 | 10 | True | True |
| T2open_vs_same | nobel-peace-2025 | 8 | 24 | True | True |
| T2open_vs_same | zachxbt-axiom-2026-02 | 10 | 34 | True | True |

## Before/after: v1.4.0 vs v1.5.0 (precise, label_standard; LOCO range over evaluable folds, (n folds))
| task | model | v1.4.0 (A51) | v1.5.0 A51 | v1.5.0 A64 |
|---|---|---|---|---|
| T1s | logistic_regression | 0.312–0.729 (4) | 0.313–0.729 (4) | 0.313–0.729 (4) |
| T1s | gradient_boosting_tuned | 0.128–0.975 (4) | 0.166–0.938 (4) | 0.166–0.938 (4) |
| T1s | gate1_rule | 0.216–0.844 (4) | 0.216–0.844 (4) | 0.216–0.844 (4) |
| T1s | account_age_heuristic | 0.088–0.696 (4) | 0.088–0.696 (4) | 0.088–0.696 (4) |
| T2s_vs_same | logistic_regression | 0.375–1.000 (4) | 0.312–1.000 (4) | 0.644–0.891 (2) |
| T2s_vs_same | gradient_boosting_tuned | 0.000–1.000 (4) | 0.000–1.000 (4) | 0.647–0.873 (2) |
| T2s_vs_same | gate1_rule | 0.250–1.000 (4) | 0.250–1.000 (4) | 0.666–0.673 (2) |
| T2s_vs_same | account_age_heuristic | 0.438–0.600 (4) | 0.438–0.600 (4) | 0.532–0.565 (2) |
| T2w_vs_same | logistic_regression | 0.375–1.000 (4) | 0.312–0.920 (4) | 0.636–0.920 (2) |
| T2w_vs_same | gradient_boosting_tuned | 0.000–0.930 (4) | 0.000–0.950 (4) | 0.811–0.950 (2) |
| T2w_vs_same | gate1_rule | 0.250–1.000 (4) | 0.250–1.000 (4) | 0.664–0.700 (2) |
| T2w_vs_same | account_age_heuristic | 0.426–1.000 (4) | 0.426–1.000 (4) | 0.426–0.450 (2) |
| T2open_vs_same | logistic_regression | 0.614–0.920 (4) | 0.548–0.900 (4) | 0.548–0.900 (4) |
| T2open_vs_same | gradient_boosting_tuned | 0.752–1.000 (4) | 0.733–0.900 (4) | 0.733–0.900 (4) |
| T2open_vs_same | gate1_rule | 0.788–0.938 (4) | 0.788–0.938 (4) | 0.788–0.938 (4) |
| T2open_vs_same | account_age_heuristic | 0.742–0.953 (4) | 0.742–0.953 (4) | 0.742–0.953 (4) |

T1s does not use the history feature; its gradient-boosting range moved with the tuning on the changed rows. The other baselines are identical.

## Release tables
Fill parts: all 10 byte-identical to v1.4.0 (`logs/run14_sha_compare.json`). Known answers exact (`test_known_answers`). SHA unchanged: claim_positions.csv, claim_positions.parquet, claim_wallet_links.csv, claim_wallet_links.parquet, claims.csv, claims.parquet, edges.csv, edges.parquet, wallets.csv, wallets.parquet. Changed: cases.csv, cases.parquet, contradictions.csv, contradictions.parquet, controls.csv, controls.parquet, episodes.csv, episodes.parquet, hard_negatives.csv, hard_negatives.parquet, market_minutes.parquet, markets.csv, markets.parquet, placebo_markets.csv, placebo_markets.parquet, positions.parquet, twin_markets.csv, twin_markets.parquet, weak_labels.parquet.

| table | rows v1.4.0 | rows v1.5.0 | added | removed | changed | new columns | SHA same | why |
|---|---|---|---|---|---|---|---|---|
| episodes | 60,175 | 60,115 | 32 | 92 | 939 | prior_net_long_win_rate_excl_case | no | A61/A62 cuts (pre-news windows), A63 column; 3 drifts (see below) |
| controls | 56,411 | 56,355 | 32 | 88 | 117 | – | no | controls of changed episodes |
| market_minutes | 1,823,465 | 1,851,027 | 34925 | 7363 | 89311 | – | no | minutes_from_cut and pre/post windows of moved cuts; wallet-age drift |
| markets | 1,107 | 1,107 | 0 | 0 | 358 | t_news_verification_id, ever_traded | no | A61/A62 cuts, A62 flags on all 358 covered rows, new columns |
| cases | 66 | 66 | 0 | 0 | 2 | – | no | platform separator (survivor), coordinated count (zachxbt) |
| claims | 124 | 124 | 0 | 0 | 0 | – | yes |  |
| wallets | 260 | 260 | 0 | 0 | 0 | – | yes |  |
| contradictions | 5 | 17 | 12 | 0 | 0 | – | no | CX006-CX017 (A62) |
| edges | 416 | 416 | 0 | 0 | 0 | – | yes |  |
| claim_positions | 178 | 178 | 0 | 0 | 0 | – | yes |  |
| claim_wallet_links | 58 | 58 | 0 | 0 | 0 | – | yes |  |
| placebo_markets | 4,440 | 4,440 | 0 | 0 | 400 | – | no | t_ref of placebos of moved cuts |
| twin_markets | 3,333 | 3,333 | 0 | 0 | 140 | – | no | t_ref of twins of moved cuts |
| hard_negatives | 11,631 | 11,675 | 46 | 2 | 4 | – | no | moved cuts |

`positions` and `weak_labels` are not in the v1.4.0 snapshot; their hashes differ from the v1.4.0 MANIFEST. `positions` carries the cuts; `weak_labels` takes its gate counts and coordinated flags from `positions`. Row counts: positions 15,323,538, weak_labels 2,651,672 (unchanged).

**Reproduction drifts outside the run-14 units** (not caused by A61-A64):
- `market_minutes`: `n_new_wallets` (57 rows) and `n_wallets_age_unknown` (87 rows) in ten cases, and one `last_price_usdc` tie; account ages come from live Gamma profile look-ups, which changed for a handful of wallets.
- `episodes`: `directional_first_buy_price` in 9 cells (ties in first-buy order), `prior_net_long_win_rate` in 15 control cells (at most 0.0008, the A56 residual), `size_price_slope_usdc` in 7 cells (ill-conditioned regression, values of order 1e18).

## Step 7: deferred to v2.0 (listed only)
P2, P3, P4, as listed in PROTOCOL.md.

## Decisions needed
1. Push the `v1.4.0` tag (refused here).
2. One claim still reads `kalshi+polymarket` in `claims.platform`; claims are not edited, so the gate exempts claims. Normalise in a new claim version, or leave?
3. A62 verdicts rest on search-result text, not on the pages read in full. Accept, or re-verify the four `earlier` groups (V04, V05, V06, V13) from full pages before release?
4. The four `later` groups (V07, V11, V15, V16) keep cuts that are earlier than the verified report. This is conservative; confirm that no move is wanted.
5. Under A64 the headline T2 ranges rest on 2 folds (bubblemaps, zachxbt) for T2s_vs_same and T2w_vs_same.
6. The wallet-age drift: freeze the Gamma profile look-ups (a dated snapshot) in v2.0?

## Gates (2026-12-01)
- `release`: 131 passed. `release_safe`: 129 passed, 2 skipped (Data API fill parts withheld by design). `upload/hf`: 131 passed.
- `upload/kaggle` (flat copy) and `upload/zenodo/pmitc-v1.5.0.zip`: every file matches the MANIFEST SHA-256 (`upload_copies.py`, 0 mismatches). Nothing was uploaded.
- Fixed during the gates: three outlet/platform names from the A62 contradictions rows were added to `tests/name_review.csv` (hand review: not persons); a `__pycache__` left by executing the benchmark notebook was removed; stale `1.4.0` strings in the MANIFEST, CITATION, DATASHEET, figure title, benchmark README and zip name were updated, and `release/docs/PROTOCOL.md` was synced with PROTOCOL.md (A61-A64).

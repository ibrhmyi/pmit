# Prediction-Market Informed-Trading Casebook (PMITC)

An open, source-traced register of every publicly documented case of suspected informed trading on prediction markets, joined to trade-level data for analysis and machine learning.

**Version 2.0.0 (2026-12-02, run 15; v1.5.1 on `claude/pmitc-v1`).** Start with the dataset card [`release/README.md`](release/README.md). Two release packages: [`release/`](release/) (all files) and [`release_safe/`](release_safe/) (without the Data API fill files, with a script that rebuilds them). The full package is in [`release/`](release/): data tables (`release/data/`), benchmarks, notebooks, docs (README, DATASHEET, CODEBOOK, PROTOCOL, CHANGELOG, LICENSE, CITATION) and `MANIFEST.json` with SHA-256 for every file. Start with [`release/docs/README.md`](release/docs/README.md). Collected under [PROTOCOL.md](PROTOCOL.md) v1.0 and amendments A1 to A60. Runs 7 to 11 are described in `logs/run7_report.md` to `logs/run10_report.md` and [`logs/run11_report.md`](logs/run11_report.md).

Files over 50 MB (`release/data/positions.parquet`, `weak_labels.parquet`, `fills_part*.parquet`) are not in git; they are listed with SHA-256 in `release/MANIFEST.json` and rebuilt by the scripts.

### v1.0 build order (after the v0.3 order below)

`run7_markets.py '<withheld pattern>'` → `placebo_markets.py` → `hf_pass_v7.py <hf> <work>` → `pull_market_trades.py` → `weak_labels.py <work>` → `v1/fills.py` → `v1/labels.py confirm` → `v1/coordinated.py` → `v1/labels.py candidates` → `pull_activity.py` (candidates) → `v1/fills.py` → `v1/positions.py` → `v1/episodes.py <work> day|precise` → `v1/minutes.py` → `v1/amount_checks.py` → `v1/tables.py` → `v1/fills_release.py` → `v1/codebook.py` → `v1/notebooks.py` + nbconvert → `release/benchmarks/pmitc_bench.py` → `v1/kaggle_meta.py` → `v1/codebook.py` (manifest) → `python3 -m pytest tests`.

Run 9 adds: `v1/label_sets.py` (after `v1/labels.py confirm`) → `v1/twin_markets.py` → `hf_pass_v9.py <hf> <work>` → (`v1/fills.py`, `v1/coordinated.py`, `v1/episodes.py`, `v1/positions.py`, `v1/minutes.py` as above) → `v1/hard_negatives.py <work>` → `v1/tables.py` → `v1/fills_release.py` → `release/benchmarks/pmitc_bench.py` → `v1/notebooks.py` + nbconvert → `v1/figure.py` → `v1/card.py` → `v1/kaggle_meta.py` → `v1/codebook.py` → `v1/package_safe.py` → `v1/upload_copies.py`; tests on `release`, `release_safe` and `upload/hf` (`PMITC_RELEASE=...`). Compute and disk: `release/docs/REBUILD.md`.

Run 10 adds: `v1/market_times.py` (per-market cuts into `markets.csv`, after `build_markets.py`) → `v1/ref_times.py` (placebo and twin `t_ref`) → `v1/coordinated.py` → `v1/episodes.py <work> day|precise standard|age_matched|open` → `v1/positions.py` → `v1/minutes.py` → `v1/label_sets.py` → `v1/hard_negatives.py` → `v1/amount_checks.py` → then the run-9 release order from `v1/tables.py`.

Run 11 adds: `v1/market_times.py` also writes `t_news_reliable`, `t_news_deadline_rule_utc` and `logs/scheduled_start_check.csv` (A29, A30); `v1/label_sets.py` links only from alleging claims (A31); `v1/episodes.py <work> day|precise standard|age_matched|winrate_matched|open` (A33).

Run 15 (v2.0.0, A66-A70; `build/v2/README.md`): `v2/freeze_inputs.py <sha>` → `v2/integrate.py` → `v2/merge_sources.py` → `PMITC_INCREMENTAL=1 placebo_markets.py` → `PMITC_INCREMENTAL=1 v1/twin_markets.py` → `v1/market_times.py` → `v2/keep_v1_cuts.py` → `v1/ref_times.py` → `v2/keep_v1_cuts.py --refs` → tape passes, Data API pulls (`logs/data_api_snapshot_20261202.csv`) → `v1/fills.py` → `v1/econ.py` → `v1/labels.py confirm` → `v2/prefix_resolution.py` → `v2/add_resolved_prefixes.py` → `v1/labels.py confirm` → `v1/market_makers.py` → `v1/directional.py` → `v2/gamma_snapshot.py` (+ `--fetch` once) → `v1/coordinated.py` (`PMITC_GAMMA_SNAPSHOT`) → episodes (8 + 16 seed runs) → `v1/positions_buckets.py` → `v1/label_sets.py` → `v1/minutes.py` → `v1/hard_negatives.py` → `v1/amount_checks.py` → `v1/splits.py` → `v1/tables.py` → `v1/fills_release.py` → `v2/release_v2_tables.py` (after `v2/kalshi_ingest.py`) → `v2/yield_report.py` → `v2/p4_determinism.py` → `release/benchmarks/pmitc_bench.py` → notebooks, figure, `v1/card.py`, `v1/kaggle_meta.py`, `v1/codebook.py`, `v1/package_safe.py`, `v1/upload_copies.py` → tests on `release`, `release_safe`, `upload/hf`. Weekly post-freeze intake: `tools/intake/`.

Run 11 audit and finish add: `v1/claim_positions.py` (A35, A48) → `v1/market_scope.py` (A41) → `v1/question_type.py` (A38, imported) → `v1/twin_markets.py` (A46: full catalog) → `v1/ref_times.py` → `hf_pass_v9.py <hf> <work>` → `v1/fills.py` → `v1/econ.py <tmp>` (A34) → `v1/labels.py confirm` → `v1/market_makers.py <tmp>` → `v1/directional.py <tmp>` (A34.2) → `v1/coordinated.py <work> <tmp>` → `v1/episodes.py` (8 runs) → `v1/positions_buckets.py <work> <tmp> 6` → `v1/label_sets.py` → `v1/minutes.py <tmp>` → `v1/hard_negatives.py <work>` → `v1/amount_checks.py` → `v1/splits.py` (A37) → `v1/tables.py <tmp>` → `v1/fills_release.py <tmp>` → report scripts `v1/a35_report.py`, `v1/econ_compare.py`, `v1/mm_check.py`, `v1/blind_sample_positions.py` → benchmarks and the run-9 release order.

---

## v0.3 description (kept for the run history)


**Version:** 0.3 (2026-11-26, run 3: trades, markets, controls). Collected under [PROTOCOL.md](PROTOCOL.md) v1.0 and amendments A1 to A8. Every column is described in [CODEBOOK.md](CODEBOOK.md); the datasheet is [DATASHEET.md](DATASHEET.md).

## Contents

| File | Rows | One row is |
|---|---|---|
| `data/claims.csv` | 107 | One claim by one source: subject, paraphrase, evidence grade, amount, dates, URL |
| `data/cases.csv` | 65 | One underlying event, derived from its claims: strongest grade, number of sources, whether amounts disagree |
| `data/wallet_labels.csv` | 260 | One wallet address in one case, with role, label tier, polarity, source, and whether it traded its case market |
| `data/wallet_edges.csv` | 416 | One money link between addresses (funding, Relay handoff, Safe owner, cash-out, transfer) |
| `data/handles_to_resolve.csv` | 19 | A public username, its Gamma lookup result (`resolved_address`, `status`, `notes`) |
| `data/markets.csv` | 982 | One Polymarket market attached to one case (873 markets, 40 cases), with its Gamma-event deadline ladder, outcome and t_news |
| `data/event_times.csv` | 13 | A timestamped public moment for a case (official post, first report, scheduled release), with source; not yet used for t_news |
| `data/contradictions.csv` | 3 | A place where the trades disagree with a recorded claim (the claim itself is never edited) |
| `out/fills/case_market_legs.parquet` | 22,588,620 | One wallet's leg of one fill in a case market (not in git; size in `out/MANIFEST.json`) |
| `out/fills/label_wallet_legs.parquet` | 116,787 | One leg of a fill by a labelled wallet, all time |
| `out/weak_labels.parquet` | 2,651,672 | One Polymarket-v1 wallet with ACDC and Inca rule labels (E6; not in git) |
| `out/acdc_longshots.parquet` | 90,843 | One ACDC longshot bet (reconstruction) |
| `out/controls.parquet` | 7,898 | One matched control for a suspected episode |
| `out/episodes.parquet` | 8,323 | One (wallet, market, token) episode with pre-news features: 425 suspected, the rest controls |
| `out/market_minutes.parquet` | 216,552 | One case market per minute, t_news - 48 h to + 24 h (A9.3) |
| `out/hf_market_catalog.parquet` | 1,538,514 | One Polymarket-v1 market token (not in git) |
| `logs/search_log.csv` | 115 | Every search query run, its source class, and what it produced |
| `logs/repos.csv` | 12 | Every code repository used, with the exact commit |
| `build/*.py` | | Scripts that rebuild every table from the cloned sources and public APIs |

### Build order

`build_seed.py <repos>` → `claims.py` → `build_cases.py` → `pull_activity.py` / `pull_profiles.py` → `hf_catalog.py <hf>` → `build_markets.py <ForesightFlow clone>` → `wallet_checks.py` → `hf_pass.py <hf> <work>` → `pull_market_trades.py` → `assemble_fills.py` → `weak_labels.py` → `money_graph.py` (needs an archive Polygon RPC in `POLYGON_RPC`) → `controls_episodes.py` → `market_minutes.py` → `package.py`.

### Coverage (v0.3)

- **Platforms:** Polymarket (most cases), Kalshi (official enforcement), both (pre-taped TV).
- **Families:** informed trading; manipulation by the outcome maker or odds support; oracle and resolution attacks; public-data leaks; pre-taped show leaks; negative controls; rule-based screens.
- **Topics:** military and geopolitical (Venezuela, the June 2025 and February 2026 Iran strikes, Khamenei, ceasefires), elections (US 2024 VP picks, 2026 midterms, Israel 2026), executive decisions (pardons, tariffs, a Trump–Zelenskyy meeting), awards (Nobel, Ballon d'Or, papal conclave), technology (Google, Gemini, OpenAI), corporate (earnings, MicroStrategy, DraftKings, Spotify), crypto (Arbitrum airdrop, the ZachXBT exposé), culture (Taylor Swift, Super Bowl halftime, Survivor, MrBeast), and speech mention markets.
- **Case grades:** E1 = 4, E2 = 3, E3 = 10, E4 = 13, E5 = 27, E6 = 8 (after run 5; see `logs/run5_report.md`).
- **Investigation outcome (A9.2):** sanctioned 4, charged 3, cleared (official) 1, cleared (analyst) 2, disputed 2, under investigation 10, unresolved 43.
- **Trades:** Polymarket-v1 (746 million fills, to 2026-04-28) and the Data API v2 after that.

## Evidence grades (per claim; a case takes its strongest)

| Grade | Meaning |
|---|---|
| E1 | Adjudicated or final sanction (conviction, settlement order, final platform discipline) |
| E2 | Charged (indictment or complaint) |
| E3 | Official inquiry or referral reported |
| E4 | Analyst with transaction-level evidence (funding paths, transfers, fills) |
| E5 | Pattern claim (timing, account age, win rate) without transaction-level links |
| E6 | Rule-based flag from a published screen |

Wallet label tiers (`L2` to `L4`, `A`, `NC`, `M`) are explained in `build/build_seed.py`.

## Rules for use

1. **A label is an allegation, not a finding.** Only E1 is a final outcome, and E1 is mostly platform discipline on Kalshi.
2. **One case is one event.** A cohort of 38 wallets on one market is one observation.
3. **The collection is biased toward what was noticed.** Almost every case is a fresh wallet making a big, cheap, well-timed bet on a viral market. Do not estimate prevalence from it, and do not train a detector only on it.
4. **Freeze before you test.** These cases were public before you built your method. Report results on cases added after your freeze date separately.
5. **No identity work.** The tables contain no personal names. Official records are referenced by URL. Do not use the data to identify people behind wallets.

## Known gaps

- X was not searched directly (protocol amendment A1). Run 2 swept X through search engines (A5), but the engine returned pages quoting the posts, not the posts: the 8 run-2 claims carry the quoting page as `url`, were taken from search-result text, and need their post URLs and page text checked (see `notes`).
- The 20% blind re-extraction is not done yet (A4); the sample is drawn in `logs/blind_check_sample.csv` for a second extractor.
- The money graph (A6.8, A8) is not built: no archive-capable Polygon RPC was reachable, so funding features are empty and there are no graph-expanded candidates.
- 22 cases have no market attached (`logs/markets_not_found.csv`): aggregates, Kalshi cases, and cases whose claims name no market.
- t_news is day-precision at best. Where trades happened on the event day before the news (e.g. Nobel 2025), they count as post-news; see run 3 "Decisions needed".
- The ACDC reconstruction misses its 5% bar (Orcas +188%) and is not used as a label.
- 13 of 123 suspected wallets have no fill in their case's markets (flagged in `wallet_labels.csv`).
- Several large lists exist but are private: the ~100 Polymarket referrals, the ~34,000 Polysights flags, the NYT's 80+ accounts, ACDC's 556 Orcas, Inca Digital's 39. Rule-based lists can be rebuilt from trades (see `build/PIPELINE.md`).
- AlphaRaccoon conflict settled in run 2: `0xafEe` is the current display name of proxy `0xee50…`, whose d4vd Yes buys ($10,650.04) match the press figure.

## How to cite

Yildiz, I. (2026). *Prediction-Market Informed-Trading Casebook (PMITC)*, version 0.3. Collected under protocol v1.0. https://github.com/ibrhmyi/insider (dataset folder).

## License

Tables written for this dataset: CC-BY-4.0. Third-party sources keep their own licenses: searadacunha's research text is CC BY-NC-ND 4.0, and ForesightFlow is CC-BY-4.0. Only public blockchain facts and short paraphrases are copied, with links. To correct or remove a row, open an issue with the row ID and the reason.

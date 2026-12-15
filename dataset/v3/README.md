# PMIT v3.0.0 — Point-in-Time Insider Direction Dataset

PMIT v3 is a point-in-time training and evaluation dataset for predicting **pre-news informed direction (YES vs NO)** on **Polymarket** and **Kalshi**.

## Scale & Provenance Summary

- **Market-level rows in `events.parquet`:** `1,209` (Polymarket: `1,169`, Kalshi: `40`)
- **Distinct external cases vs statistical groups:** `tier_a` = `11` confirmed cases (`133` market rows); `tier_b` = `36` sourced allegation cases (`602` market rows); `tier_c` = `252` statistical event groups with no external case (`474` market rows). Tiers are never merged.
- **Timestamp provenance (`t_news_utc`):** `695` rows have externally sourced v2 timestamps (`t_news_is_inferred=False`, of which `193` have v2 `minute` precision and the rest are `quarter_hour`, `hour`, `window`, or `day_fallback`); `514` rows have inferred cutoffs (`t_news_is_inferred=True`: `40` Kalshi `inferred_close_minus_1h` + `474` Tier C `inferred_repricing_minute`).
- **Geopolitics market rows:** `432`
- **Fixed chronological group splits (`296` isolated `event_group_id`s):** `train` = `709` (`< 2026-05-01`), `validation` = `209` (`2026-05-01..2026-08-31`), `holdout` (locked) = `291` (`>= 2026-09-01`)
- **Negative controls:** `11,690` matched Polymarket controls (`>= 10` per labelled market row) + `3,886` within-market placebo timestamps + `400` matched Kalshi controls
- **Wallet funding graph (Polygon PoS via Etherscan API v2):** `150` wallets covered (out of full tape's unique wallets), `21,630` USDC/USDC.e transfers with exchange/bridge/contract tags, `292` funding cluster memberships
- **Point-in-time wallet history:** `326,676` `(wallet, condition_id)` pre-news snapshots
- **Metadata history:** `1,176` versioned market metadata rows
- **Kalshi parity:** `40` labelled market rows (`11` cases), `400` matched controls, `48,677` public 1-minute bars (zero trader IDs)

## Timestamp & Source Provenance by Tier

| Tier | Market Rows | Distinct Cases / Groups | External Non-Platform URL | Sourced `t_news_utc` | Inferred `t_news_utc` | `t_news_precision` Breakdown |
|---|---:|---:|---:|---:|---:|---|
| `tier_a` | 133 | 11 cases | 121 | 104 | 29 | day_fallback: 79, inferred_close_minus_1h: 29, hour: 19, quarter_hour: 6 |
| `tier_b` | 602 | 36 cases | 602 | 591 | 11 | day_fallback: 252, minute: 193, quarter_hour: 127, window: 12, inferred_close_minus_1h: 11, hour: 7 |
| `tier_c` | 474 | 252 groups (0 cases) | 0 | 0 | 474 | inferred_repricing_minute: 474 |

## Market Rows by Category

| Category | Market Rows |
|---|---:|
| `geopolitics` | 432 |
| `politics` | 175 |
| `entertainment` | 172 |
| `corporate` | 154 |
| `elections` | 66 |
| `awards` | 64 |
| `tech` | 43 |
| `legal` | 42 |
| `economics` | 38 |
| `sports` | 21 |
| `crypto` | 1 |
| `other` | 1 |

## Validation Benchmark — Sourced Pre-News Cutoffs Only (Locked Holdout Untouched)

Trained on `496` and evaluated on `2` Polymarket market rows with externally sourced `t_news_utc` (`t_news_is_inferred == False`), decision cutoff `6h` before `t_news_utc`:

| Model | ROC AUC | Brier | BSS vs Market | Hit Rate | Pure Gross EV (pre-cost) | Net EV (after 2% spread) |
|---|---:|---:|---:|---:|---:|---:|
| `market_price_baseline` | 1.0 | 0.0499 | +0.0000 | 1.0 | +0.0000 | +0.0000 |
| `logistic_regression_v3` | 1.0 | 0.0168 | +0.6630 | 1.0 | +0.2214 | +0.2014 |
| `hist_gbdt_v3` | 1.0 | 0.0729 | -0.4593 | 1.0 | -0.0307 | -0.0507 |

### Inferred-Cutoff Subset (`tier_c`, `t_news_is_inferred == True`) — Leakage Caveat

> **Warning:** A cutoff inferred from the price move leaks outcome timing into a pre-news direction test; do NOT treat these numbers as clean pre-news detection. (`n=146` validation market rows).

| Model | ROC AUC | Brier | BSS vs Market | Hit Rate | Pure Gross EV (pre-cost) | Net EV (after 2% spread) |
|---|---:|---:|---:|---:|---:|---:|
| `market_price_baseline` | 0.6669 | 0.2459 | +0.0000 | 0.6849 | +0.0000 | +0.0000 |
| `logistic_regression_v3` | 0.6106 | 0.2783 | -0.1317 | 0.6507 | -0.0470 | -0.0670 |
| `hist_gbdt_v3` | 0.5745 | 0.3121 | -0.2692 | 0.589 | -0.0301 | -0.0501 |

## Quick Start (Lazy Parquet Loader)

```python
from dataset.v3.loader import PMITv3Loader

loader = PMITv3Loader()  # allow_holdout=False by default
val_events = loader.load_events(split='validation', categories=['geopolitics'])
cid = val_events['condition_id'].iloc[0]
t_news = int(val_events['t_news_unix'].iloc[0])
pre_fills = loader.load_market_fills(cid, as_of_timestamp=t_news, exclude_wash=True)
```

## Live Recorders & Licensed Historical L2 Note

- `dataset/v3/tools/l2_recorder.py`: captures live L2 snapshots (`best_bid`, `best_ask`, `spread`, top-5 depth) from Polymarket CLOB WebSocket into partitioned Parquet under `dataset/v3/data/l2_snapshots/`.
- `dataset/v3/tools/metadata_poller.py`: appends new Gamma metadata versions whenever market title, description, end date, or resolution rules change.
- Historical L2 licensing: Pendulum Flow V3/V3.1 archives are **CC BY-NC 4.0** and are excluded from this CC-BY-4.0 release; PMXT V2 CC-BY-4.0 mirrors are documented in `SOURCE_SURVEY.md`.

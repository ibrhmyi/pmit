# PMIT v3.0.0 — Point-in-Time Insider Direction Dataset

PMIT v3 is a point-in-time training and evaluation dataset for predicting **pre-news informed direction (YES vs NO)** on **Polymarket** and **Kalshi**.

## Scale Summary

- **Total labelled information events:** `1,209` (Polymarket: `1,169`, Kalshi: `40`)
- **Geopolitics events:** `432` (target: `>= 300`)
- **Label tiers (never merged):** `tier_a` (confirmed charges/bans/sanctions) = `133`, `tier_b` (credible sourced allegations) = `602`, `tier_c` (statistical pre-news positions) = `474`
- **Fixed chronological group splits (`296` isolated `event_group_id`s):** `train` = `709` (`< 2026-05-01`), `validation` = `209` (`2026-05-01..2026-08-31`), `holdout` (locked) = `291` (`>= 2026-09-01`)
- **Negative controls:** `11,690` matched Polymarket controls (`>= 10` per labelled event) + `3,886` within-market placebo timestamps + `400` matched Kalshi controls
- **Wallet funding graph (Polygon PoS via Etherscan API v2):** `150` first-ever onchain transactions, `21,630` USDC/USDC.e transfers with exchange/bridge/contract tags, `292` funding cluster memberships
- **Point-in-time wallet history:** `326,676` `(wallet, condition_id)` pre-news snapshots
- **Metadata history:** `1,656` versioned market metadata rows
- **Kalshi parity:** `40` labelled events, `400` matched controls, `48,677` public 1-minute bars (zero trader IDs)

## Counts by Category

| Category | Events |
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

## Validation Benchmark (Locked Holdout Untouched)

| Model | ROC AUC | Brier | BSS vs Market | Hit Rate | Pure Gross EV (pre-cost) | Net EV (after 2% spread) |
|---|---:|---:|---:|---:|---:|---:|
| `market_price_baseline` | 0.672 | 0.2433 | +0.0000 | 0.6892 | +0.0000 | +0.0000 |
| `logistic_regression_v3` | 0.6446 | 0.2562 | -0.0530 | 0.6892 | -0.0192 | -0.0392 |
| `hist_gbdt_v3` | 0.6358 | 0.2727 | -0.1208 | 0.6486 | -0.0104 | -0.0304 |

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

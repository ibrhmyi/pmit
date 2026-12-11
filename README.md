# PMIT (Prediction Markets Informed Trading) Dataset 

[![Version](https://img.shields.io/badge/version-v2.0.0-0f4c81.svg)](dataset/release/docs/CHANGELOG.md)
[![Hugging Face](https://img.shields.io/badge/Hugging%20Face-ibrhmyi%2Fpmit-ffd21e.svg)](https://huggingface.co/datasets/ibrhmyi/pmit)
[![Kaggle](https://img.shields.io/badge/Kaggle-brahimy%2Fpmit--dataset-20beff.svg)](https://www.kaggle.com/datasets/brahimy/pmit-dataset)
[![DOI](https://img.shields.io/badge/Zenodo-10.5281%2Fzenodo.24785363-blue.svg)](https://doi.org/10.5281/zenodo.24785363)
[![Licence](https://img.shields.io/badge/licence-CC--BY--4.0%20%2F%20MIT-16a34a.svg)](LICENSE)

**PMIT** is a public dataset of suspected informed trading on prediction markets (**Polymarket** and **Kalshi**), paired with trade-level Polymarket fills, Kalshi public 1-minute market bars, matched controls, twin and placebo markets, and leave-one-group-out baselines.

> **Disclaimer:** Every label is a public allegation by a named source, not a finding of guilt. No table contains personal names of alleged actors, defendants, or private individuals.

![PMIT Dataset v2.0.0 cases timeline and grade totals](dataset/release/docs/cases_timeline.png)

---

## How the Dataset Works (Step by Step)

1. **Collect public allegations (`111` cases, `280` claims).**  
   Every case comes from a named public source (courts, regulators, exchange sanctions, official inquiries, on-chain analysts, press reports, or published rule screens), graded from **`E1` (adjudicated)** down to **`E6` (rule screen)**. Claims are append-only; when on-chain trade data disagrees with a claim, the discrepancy is logged in `contradictions` (`40` rows) rather than rewriting the claim.

2. **Map cases to markets and verify pre-news cutoffs (`1,287` Polymarket + `42` Kalshi markets).**  
   Each case is linked to its market contracts and a pre-news cutoff timestamp (`t_news_precise_utc`), cross-checked against independent sources. Markets without a trustworthy cutoff (`356` of `1,287`) are marked `t_news_reliable = False` and excluded from default benchmarks.

3. **Join trade-level history (`72.7M` fills, `17.0M` positions, `65.0k` episodes).**  
   For Polymarket, we pull every fill in case and comparison markets, reconstruct all pre-news buyers, and compute strictly pre-news features. Kalshi publishes no trader IDs, so Kalshi cases ship public 1-minute OHLCV market bars only (`48,677` rows) for market-level analysis.

4. **Build honest negative controls.**  
   To keep detectors from learning trivial shortcuts (like "winners" or "high-volume news markets"), alleged positions are paired with `60,847` matched controls (4 matching designs), `4,120` same-category twin markets, `5,174` placebo markets where outcomes cannot be known early, and `12,667` hard negatives (look-alike losers and placebo winners).

5. **Test with leave-one-group-out baselines.**  
   Models train on `label_standard` (`125` wallets across `12` cases) and are scored on held-out case groups (`label_strict` = `30` wallets). Every table is deterministically reproducible (`0` differing cells across `16,994,666` positions in double-run verification).

   | Task | Metric | Logistic Regression (`label_standard`, A64 folds) | Gradient Boosting (`label_standard`, A64 folds) |
   |---|---|---|---|
   | `T1s` (rank pre-news buyers in size band) | AP | `0.299 – 0.771` (`5/5` folds) | `0.167 – 0.840` (`5/5` folds) |
   | `T2s_vs_same` (vs age-matched same-side controls) | AUC | `0.702 – 0.917` (`3/4` folds) | `0.746 – 0.975` (`3/4` folds) |
   | `T3` (case markets vs twin markets) | AUC | `0.475 – 0.987` (`5/7` folds) | — *(linear baseline only)* |

   *Full per-fold breakdowns, ablations, and `label_strict` scores are in [`dataset/release/README.md`](dataset/release/README.md) and [`dataset/release/benchmarks/README.md`](dataset/release/benchmarks/README.md).*

---

## Quick Start

The full **`3.93 GB`** release (including raw `fills`, `positions`, and `weak_labels` Parquet files) is hosted on **Hugging Face** (`ibrhmyi/pmit`) and **Kaggle** (`brahimy/pmit-dataset`). All core tables, metadata, benchmarks, and notebooks are also committed directly in this repository (`dataset/release/`) and archived on **Zenodo** (`10.5281/zenodo.24785363`).

```python
# Option 1: Load directly from Hugging Face (full 3.93 GB dataset)
from datasets import load_dataset
wallets = load_dataset("ibrhmyi/pmit", "wallets", split="train")
cases = load_dataset("ibrhmyi/pmit", "cases", split="train")
```

```python
# Option 2: Load core tables immediately from a local git clone
import pandas as pd

cases = pd.read_parquet("dataset/release/data/cases.parquet")
episodes = pd.read_parquet(
    "dataset/release/data/episodes.parquet",
    filters=[("t_news_version", "==", "precise"), ("t_news_reliable", "==", True)],
)
kalshi_bars = pd.read_parquet("dataset/release/data/kalshi_market_minutes.parquet")
```

Start with the three walkthrough notebooks in [`dataset/release/notebooks/`](dataset/release/notebooks/):
- [`01_quickstart.ipynb`](dataset/release/notebooks/01_quickstart.ipynb): load tables, inspect label sets, plot timelines
- [`02_case_study.ipynb`](dataset/release/notebooks/02_case_study.ipynb): Maduro market price path, wallet buys, matched controls
- [`03_benchmarks.ipynb`](dataset/release/notebooks/03_benchmarks.ipynb): leave-one-group-out sanity baselines (`T1s`, `T2s_vs_same`, `T3`)

---

## Read Before Using the Labels

- **Allegations, not proof.** Only `E1` (`13` cases) is adjudicated, and most `E1` cases are Kalshi KYC disciplinary actions without public wallet addresses.
- **Selection bias.** `317` of `331` alleged episodes won. Sources notice large, fresh-wallet winners on viral markets; do not estimate real-world insider prevalence from this register.
- **Heavy clustering.** Two connected case groups (`bubblemaps-military-cluster` and `zachxbt-axiom-2026-02`) account for `146` of `166` reliable `label_standard` alleged positions, and `label_strict` has only `2` evaluable test folds. Treat the baselines as sanity checks (earlier pre-registered Gate 1/2 rules were null), not proof of a general live detector.
- **Pending human audit.** All `280` claims were extracted under a written protocol by an LLM; both blind human re-extraction kits (`54` + `40` rows) and Polygon funding-link verification (`moneygraph.py`) are ready in the repo, so the human extraction error rate is currently reported as pending.

---

## Repository Layout

| Path | Contents |
|---|---|
| [`dataset/release/`](dataset/release/) | Full `v2.0.0` dataset card ([`README.md`](dataset/release/README.md)), core tables (`data/`), benchmarks, notebooks, [`CODEBOOK.md`](dataset/release/docs/CODEBOOK.md), [`DATASHEET.md`](dataset/release/docs/DATASHEET.md), [`DATA_PROTECTION.md`](dataset/release/docs/DATA_PROTECTION.md), [`REBUILD.md`](dataset/release/docs/REBUILD.md), and [`MANIFEST.json`](dataset/release/MANIFEST.json) |
| [`dataset/PROTOCOL.md`](dataset/PROTOCOL.md) | Pre-registered protocol v1.0 with dated amendments `A1`–`A70` |
| [`dataset/v2/`](dataset/v2/) | Dual blind v2 search protocol, 215-query matrix, frozen merged tables, outside-list coverage (`53/55` in-scope), and 40-row blind-check kit |
| [`dataset/build/`](dataset/build/) | End-to-end deterministic build scripts (`v1/` + `v2/`), benchmark runner, and figure generator |
| [`dataset/tests/`](dataset/tests/) | Automated integrity, schema, leakage, determinism, and personal-name scrub tests |
| [`dataset/tools/`](dataset/tools/) | Post-freeze weekly intake validator (`intake/`) and Polygon funding-link verifier (`moneygraph/`) |
| [`pilot/`](pilot/) | Archived November 3-market pilot study (v0/v1 ripple and Gate 1/2 null tests) |

---

## Contributing, Licence & Citation

- **Corrections & takedowns:** Open an issue using the templates in [`.github/ISSUE_TEMPLATE/`](.github/ISSUE_TEMPLATE/) or email `dribrahimhk@gmail.com` (see [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`dataset/release/docs/DATA_PROTECTION.md`](dataset/release/docs/DATA_PROTECTION.md)).
- **Licence:** [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) for data and documentation; MIT for code (see [`LICENSE`](LICENSE)).
- **Citation** (see [`CITATION.cff`](CITATION.cff)):

> Yildiz, I. (2026). *PMIT Dataset: Prediction-Market Informed Trading*, version 2.0.0 [dataset]. Zenodo. https://doi.org/10.5281/zenodo.24785363

Please also cite **TimeSeventeen/Polymarket-v1** (CC-BY-4.0) for Polymarket trade fills.

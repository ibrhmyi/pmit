# PMITC Upstream Licence & Terms Findings

> **Disclaimer:** These are factual findings gathered from public documentation on **2026-12-01** to support an owner decision. **This is not legal advice.** Consult university counsel or a qualified lawyer if formal legal clearance is required.

---

## 1. `TimeSeventeen/Polymarket-v1` (Hugging Face trade tape — 96.1% of PMITC fills)

- **Source:** [https://huggingface.co/datasets/TimeSeventeen/Polymarket-v1](https://huggingface.co/datasets/TimeSeventeen/Polymarket-v1)
- **Raw dataset card checked:** [https://huggingface.co/datasets/TimeSeventeen/Polymarket-v1/raw/main/README.md](https://huggingface.co/datasets/TimeSeventeen/Polymarket-v1/raw/main/README.md)
- **HF API metadata checked:** [https://huggingface.co/api/datasets/TimeSeventeen/Polymarket-v1](https://huggingface.co/api/datasets/TimeSeventeen/Polymarket-v1)
- **Pinned commit in PMITC `MANIFEST.json`:** `6d1bcd5279cbbd8e833feaeba9a56a0aee139144` (matches current `main` HEAD on 2026-12-01).
- **Accompanying paper:** Boka Qin & Rui Yang, *Polymarket-v1 Database*, [https://arxiv.org/abs/2606.04217](https://arxiv.org/abs/2606.04217).
- **Licence field (YAML frontmatter & HF tags):** `license: cc-by-4.0` ([Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/)).
- **Key verbatim statements (≤15 words each):**
  - `"Released under CC-BY-4.0."` (dataset card, License section)
  - `"You may share and adapt the material for any purpose, including commercially"` (dataset card, License section)
  - `"provided you give appropriate credit."` (dataset card, License section)
  - `"derived from public on-chain activity and is not affiliated with or endorsed by Polymarket."` (dataset card, Disclaimer)
- **PMITC usage:** `fills_part*_hf_polymarket_v1.parquet` (**63,457,749 rows; 1.72 GB**, 2022-11-21 to 2026-04-28), market catalog, and rule reconstructions.
- **Assessment:** Redistributing filtered/derived subsets of `TimeSeventeen/Polymarket-v1` under **CC-BY-4.0** is explicitly permitted by the upstream licence, provided PMITC gives proper credit (authors Boka Qin & Rui Yang, paper `arXiv:2606.04217`, dataset URL, pinned commit SHA, link to CC-BY-4.0, and indication of changes made).

---

## 2. Polymarket Terms of Use, Data API v2, and Gamma API (3.9% of PMITC fills + metadata)

- **Relevant URLs:**
  - Platform Terms of Use: [https://polymarket.com/tos](https://polymarket.com/tos)
  - Developer documentation (international): [https://docs.polymarket.com/](https://docs.polymarket.com/)
  - US regulated platform docs: [https://docs.polymarket.us/](https://docs.polymarket.us/)
  - Endpoints used by PMITC: `https://data-api.polymarket.com/v2` and `https://gamma-api.polymarket.com`
- **Access status during this check (2026-12-01):** Direct automated HTTP requests to `polymarket.com/tos` and `docs.polymarket.com` failed/timed out from this environment (no anti-bot bypass was attempted). Findings below combine PMITC's prior run-7 check (`dataset/release/docs/LICENSES_UPSTREAM.md`) and public developer documentation summaries.
- **What is known:**
  - Read endpoints on Gamma and Data API v2 are public and unauthenticated, rate-limited per IP via Cloudflare.
  - Polymarket's developer documentation does **not** publish a permissive open-data licence (such as CC-BY-4.0) for bulk redistribution of API responses.
  - Underlying trade fills settle publicly on Polygon PoS (raw blockchain transaction facts are generally uncopyrightable facts), whereas Gamma's curated market text, tags, and API compilation may be covered by Polymarket's platform Terms of Use (`polymarket.com/tos`).
  - **Action needed before redistributing `data_api_v2` fills:** The owner should open [https://polymarket.com/tos](https://polymarket.com/tos) in a normal browser and check the sections on *Intellectual Property*, *Prohibited Conduct / Automated Access*, and *Data / Redistribution*.
- **PMITC usage:** `fills_part*_data_api_v2.parquet` (**2,606,784 rows; 0.18 GB**, post-2026-04-28 case/twin/label-other fills), plus Gamma market metadata and profile `createdAt` timestamps.

---

## 3. Kalshi Terms (Data Terms of Use, API Developer Agreement, Regulatory Notices)

- **Relevant URLs:**
  - Kalshi Legal / Data Terms of Use: [https://kalshi.com/data-terms-of-use](https://kalshi.com/data-terms-of-use) (returned HTTP 429 to automated curl on 2026-12-01; verified via indexed legal summaries)
  - Kalshi public regulatory notices bucket: `https://kalshi-public-docs.s3.amazonaws.com/regulatory/notices/...`
- **What Kalshi's Data Terms of Use & Developer Agreement restrict:**
  - Kalshi asserts proprietary rights over Kalshi market data (prices, volume, order books, settlement figures) and limits access to personal, non-commercial use unless the user obtains prior written consent.
  - Verbatim restriction in Kalshi's Data Terms of Use (≤15 words each):
    - `"non-commercial use does not include the use of Kalshi Data without prior written consent"`
    - `"training a machine learning or artificial intelligence system"`
  - Kalshi's API Developer Agreement restricts API usage to facilitating a member's own trading and prohibits caching, aggregating, or redistributing Kalshi API market data without written authorization.
- **PMITC usage (important distinction):**
  - PMITC v1.4/v1.5 ships **zero** Kalshi trade fills, orderbook data, or Kalshi API market data.
  - PMITC contains **23 claim rows** referencing Kalshi cases (`dataset/release/data/claims.csv`), consisting strictly of **un-copyrightable public facts** (notice/docket numbers, dates, rule numbers, fine amounts) and **short (<30-word) original paraphrases** of public enforcement notices and news reports, with source URLs.
  - **Guardrail for v2 and future releases:** Do **not** pull or redistribute Kalshi API trade/price/orderbook data in PMITC without written permission from Kalshi, especially because PMITC is an ML benchmark dataset.

---

## 4. Does Redistributing Fills Under CC-BY-4.0 Look Allowed?

| Data slice | Size in v1.4 | Upstream licence | Redistributing under CC-BY-4.0? |
|---|---:|---|---|
| `fills_part*_hf_polymarket_v1.parquet` | 63.46M rows (1.72 GB) | **CC-BY-4.0** (`TimeSeventeen/Polymarket-v1`) | **Yes, looks clearly allowed** with full CC-BY-4.0 attribution (authors, arXiv paper, commit SHA, changes noted). |
| `fills_part*_data_api_v2.parquet` | 2.61M rows (0.18 GB) | **Unverified** (`polymarket.com/tos` not yet checked directly; no open-data licence stated) | **Uncertain / unverified.** Underlying trades are on-chain facts, but API redistribution terms are not cleared. |
| Derived aggregates (`positions`, `episodes`, `controls`, `market_minutes`) | ~1.7 GB | Derived from both sources | Lower risk (statistical aggregates/features), but `data_api_v2` provenance should still be noted clearly. |
| Kalshi data in PMITC | 23 claim rows (0 fills) | Public enforcement notices + press URLs | **Facts + <30-word paraphrases only — OK.** Do **not** redistribute Kalshi API market data. |

---

## 5. Options for the Owner (Owner Decides)

### Option (a): Ship all fills as now (`dataset/release/`)
- **What ships:** Both `fills_part*_hf_polymarket_v1.parquet` and `fills_part*_data_api_v2.parquet` under PMITC's CC-BY-4.0 package.
- **Pros:** Simplest for users; zero friction to run every notebook/benchmark offline.
- **Cons:** Ships `data_api_v2` fills (3.9% of rows) before `polymarket.com/tos` is verified, creating avoidable terms-of-use exposure if Polymarket's ToS restricts API redistribution.

### Option (b): Ship fills under their upstream licence with explicit attribution
- **What ships:**
  - `fills_part*_hf_polymarket_v1.parquet` shipped with prominent CC-BY-4.0 upstream attribution to Boka Qin & Rui Yang (`TimeSeventeen/Polymarket-v1`, commit `6d1bcd52...`, `arXiv:2606.04217`) and an explicit statement that third-party data retains its upstream licence.
  - For `fills_part*_data_api_v2.parquet`: **either** (b1) ship them ONLY after the owner manually reads `polymarket.com/tos` and verifies no redistribution bar, **or** (b2 — hybrid with Option c) omit `data_api_v2` fills by shipping **`dataset/release_safe/`** + `scripts/rebuild_data_api_fills.py` + `MANIFEST.json` SHA-256 hashes.
- **Pros:** Completely clean legally on 96.1% of fills (indisputable CC-BY-4.0 upstream licence); eliminates unverified-ToS exposure on the remaining 3.9% if paired with `release_safe/`; `release_safe/` is already built and tested in the repo.
- **Cons:** Users wanting raw post-2026-04-28 fills in (b2) must run one script (`python3 scripts/rebuild_data_api_fills.py`); live API results can drift slightly over time.

### Option (c): Ship only a rebuild script plus SHA-256 hashes (omit all raw fills)
- **What ships:** Curated tables (`cases`, `claims`, `wallets`, `edges`, `markets`, `episodes`, `controls`, `positions`, `market_minutes`, benchmarks) + rebuild scripts (`build/v1/fills.py`, `scripts/rebuild_data_api_fills.py`) + `MANIFEST.json` SHA-256 hashes. Zero raw fill Parquets shipped.
- **Pros:** Smallest package (~1.7 GB smaller) and lowest conceivable upstream redistribution surface.
- **Cons:** Breaks out-of-the-box fill-level reproducibility unless users download and scan ~49 GB from `TimeSeventeen/Polymarket-v1` (heavy compute/bandwidth barrier), even though `TimeSeventeen/Polymarket-v1` is explicitly CC-BY-4.0.

---

## 6. Recommendation

**Recommended: Option (b) with `release_safe/` for `data_api_v2` (hybrid b2)** — unless the owner manually opens [https://polymarket.com/tos](https://polymarket.com/tos), confirms no clause forbids redistributing public on-chain trade records obtained via the Data API, and logs that check date.

Specifically:
1. **Ship `fills_part*_hf_polymarket_v1.parquet` (96.1% of fills)** under **CC-BY-4.0** with full attribution to `TimeSeventeen/Polymarket-v1` (Boka Qin & Rui Yang, `arXiv:2606.04217`, commit `6d1bcd5279cbbd8e833feaeba9a56a0aee139144`).
2. **Withhold `fills_part*_data_api_v2.parquet` (3.9% of fills)** by publishing `release_safe/` together with `scripts/rebuild_data_api_fills.py` and the reference SHA-256 hashes from `MANIFEST.json`, until `polymarket.com/tos` is manually verified.
3. **Never ship Kalshi API market/trade data** without written permission from Kalshi; keep Kalshi coverage limited to public enforcement-notice facts, short paraphrases, and URLs.

> **Owner decision required:** Choose Option **(a)**, **(b1 — full release after manual ToS check)**, **(b2 — recommended: `release_safe/` with HF fills + Data API rebuild script)**, or **(c — rebuild scripts only)** before running any upload in Part 5.

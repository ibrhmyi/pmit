# PMIT Research Paper — Pre-Registration Registry

**Date pre-registered:** 2026-12-05 (committed before running any study analysis script)  
**Repository / Branch:** `ibrhmyi/pmit` / `devin/pmit-paper`  
**Data version:** PMIT v2.0.0 (`dataset/release/data/` local Parquet tables + full `positions.parquet`, `fills_part*.parquet`, `weak_labels.parquet` from Hugging Face `ibrhmyi/pmit`). Data are strictly read-only; no amendments to `dataset/PROTOCOL.md`.

---

## Global Rules & Inference Protocol (applies to all studies)

1. **Unit of inference:** Independent case groups (`cases.benchmark_group_id`), **not** rows, markets, or wallets. Every headline estimate reports `n_groups` (independent `benchmark_group_id` clusters), `n_cases`, and `n_markets` (or `n_positions` / `n_claims`).
2. **Cluster bootstrap:** Non-parametric cluster bootstrap resampling `benchmark_group_id` clusters with replacement, $B = 2{,}000$ replicates, fixed PRNG seed `20261205`. Report point estimate, bootstrap standard error, percentile 95% CI `[p2.5, p97.5]`, and two-sided bootstrap $p$-value against the null (0 for differences/drifts, 1 for ratios).
3. **Mandatory dominance sensitivity split:** Every study reports every primary and secondary result **twice**:
   - **Full sample** (all eligible `benchmark_group_id` groups), and
   - **Excl. dominant clusters** (excluding `benchmark_group_id in {'bubblemaps-military-cluster', 'zachxbt-axiom-2026-02'}`, which removes all 6 cases belonging to those two connected groups).
4. **No leakage / no post-news inputs:** No outcome column (`*_post`, `won_post`, `outcome`, `resolved_utc`) or post-news feature is ever used as a model input or heuristic score. Outcome columns are used strictly for ex-post evaluation (e.g., final resolution price for pre-news price-discovery share, winner status for luck base rate, realized counterparty PnL for who-pays).
5. **Allegations, not guilt; zero personal names:** All labels are public allegations by named sources. No personal names of alleged actors, defendants, or private individuals appear in any table, script output, figure, or paper text (verified programmatically against `dataset/tests/name_hashes.txt`).
6. **No general-detector claims:** No wallet-level detector result is reported as evidence of a general live detector.
7. **Null and failure logging:** Null results, low power (`n_groups < 6`), missing data, and failed checks are logged plainly in each study's `results.json` and reported in the paper.

---

## Study (a): Leakage Event Study (`research/study_a/`)

### Research Question
Do case markets with documented suspected informed trading exhibit abnormal pre-news price drift toward the eventual outcome and abnormal pre-news trading volume relative to matched twin markets and placebo markets, and what share of the total price move occurs *before* the public news cutoff `t_news`?

### Sample & Eligibility (Strict)
- Source tables: `market_minutes.parquet`, `markets.parquet`, `twin_markets.parquet`, `placebo_markets.parquet`, `cases.parquet`, `claim_positions.parquet`.
- Filter: `t_news_version == 'precise'` AND `t_news_reliable == True`.
- Exclude non-positive cases (`cases.is_positive == False`) from the primary positive-allegation sample; also report all reliable cases as a secondary check.
- Outcome alignment: For each resolved binary market with a defined winning outcome (`outcome` in `outcomes`), define the **outcome-aligned price** $p_t^*$ at minute $t$ relative to `t_cut`:
  - `market_minutes.vwap_price_usdc` (and `last_price_usdc`) tracks the `Yes` token (or first listed outcome where no `Yes` exists, per PROTOCOL A44).
  - If the tracked token won (`outcome == first_outcome`, normally `Yes`), $p_t^* = p_t$; if the complement won, $p_t^* = 1 - p_t$. Thus $p^* \to 1$ at resolution and upward drift in $p_t^*$ means price moving toward the eventual outcome.
  - Markets without a resolved binary outcome or without both baseline and pre-cut price observations are excluded from price-drift metrics (counts logged explicitly).

### Event Windows (minutes relative to `t_cut`, negative = pre-news)
- **Baseline window:** $[-48\text{h}, -24\text{h})$ (`minutes_from_cut` in `[-2880, -1440)`).
- **Pre-news window (primary):** $[-24\text{h}, 0)$ (`[-1440, 0)`), with sub-windows $[-6\text{h}, 0)$ (`[-360, 0)`) and $[-1\text{h}, 0)$ (`[-60, 0)`).
- **Post-news window:** $[0, +24\text{h}]$ (`[0, 1440]`).

### Primary Estimands (aggregated first to market, then equal-weighted within `benchmark_group_id`, then across groups)
1. **Pre-news outcome-aligned price drift:** $\Delta p_{\text{pre}} = p^*_{\text{pre\_end}} - p^*_{\text{base}}$, where $p^*_{\text{base}}$ is the last observed `last_price_usdc` in $[-48\text{h}, -24\text{h})$ (or earliest observed price in $[-48\text{h}, -12\text{h})$ if $[-48\text{h}, -24\text{h})$ is empty; primary uses strict $[-48\text{h}, -24\text{h})$ and fallback is logged as sensitivity), and $p^*_{\text{pre\_end}}$ is the last observed `last_price_usdc` in $[-24\text{h}, 0)$.
2. **Abnormal price drift:** Paired difference per case market against its matched **twin** markets ($\Delta p_{\text{pre}}^{\text{case}} - \overline{\Delta p}_{\text{pre}}^{\text{twin}}$) and against its matched **placebo** markets ($\Delta p_{\text{pre}}^{\text{case}} - \overline{\Delta p}_{\text{pre}}^{\text{placebo}}$), then averaged within each `benchmark_group_id` and cluster-bootstrapped across groups.
3. **Share of final price move before `t_news`:** For markets with total remaining move $M = 1 - p^*_{\text{base}} \ge 0.05$ (floor to avoid division by near-zero when the market was already near certainty at $-24\text{h}$):
   $$S_{\text{pre}} = \frac{p^*_{\text{pre\_end}} - p^*_{\text{base}}}{1 - p^*_{\text{base}}},$$
   reported both raw and winsorized to $[-1, 1]$ (to guard against outlier negative drifts), alongside the unfloored median and the share of the $[-24\text{h}, +24\text{h}]$ move occurring before `t_news`.
4. **Abnormal pre-news volume:** Log volume ratio $\log\!\big((V_{[-24\text{h},0)} + 1) / (V_{[-48\text{h},-24\text{h})} + 1)\big)$ and volume multiple $(V_{[-24\text{h},0)} + 1) / (V_{[-48\text{h},-24\text{h})} + 1)$, compared between case markets and matched twin/placebo markets per case group, plus $[-6\text{h}, 0)$ vs $[-48\text{h}, -24\text{h})$ hourly rate ratio.
5. **Hourly event-time path:** Group-averaged outcome-aligned price path and relative volume path from $-48\text{h}$ to $+24\text{h}$ for case vs twin vs placebo markets (for Figure 1).

### Secondary / Robustness Checks
- Restrict to markets mapped in `claim_positions` (directly alleged markets, excluding non-alleged ladder rungs).
- Compare `t_news_version == 'precise'` vs `'day'`.
- Separate by case grade (`E1–E4` vs `E5`).

---

## Study (b): Luck Base Rate & Implied False-Positive Rate (`research/study_b/`)

### Research Question
How often do fresh-wallet longshot winners appear purely by luck in **placebo markets** (crypto-price and weather-reading markets where nobody can know the outcome early), and what is the implied false-positive rate (FPR) and precision (PPV) of common "insider" screening heuristics?

### Sample & Eligibility
- Source tables: `positions.parquet` (from HF `ibrhmyi/pmit`), `hard_negatives.parquet`, `placebo_markets.parquet`, `cases.parquet`, `markets.parquet`, `weak_labels.parquet` (HF).
- Primary filter: `t_news_version == 'precise'`, `t_news_reliable == True`, `is_directional_position == True`.
- Population split: `market_set == 'placebo'` (where true informed-trading prevalence $\pi = 0$ by construction) vs `market_set == 'case'` (and `market_set == 'twin'` as a second comparison population).

### Pre-Registered "Insider" Heuristics (computed strictly from pre-news columns in `positions.parquet`; `won_post` used ONLY for ex-post luck-winner rate & post-hoc selection-bias simulation)
1. **Fresh wallet:** `account_age_days_at_first_buy <= 7` (sensitivity: `<= 1`, `<= 30`).
2. **Longshot entry:** `vwap_price_usdc_pre <= 0.35` (sensitivity: `<= 0.20`, `<= 0.10`).
3. **Large bet:** `buy_usdc_pre >= 2500` (sensitivity: `>= 1000`, `>= 10000`).
4. **Fresh + Longshot + Large ("classic media heuristic"):** `flag_f1 & flag_f3 & flag_f4` (equivalently age $\le 7\text{d}$, VWAP $\le 0.35$, market buy $\ge \$2{,}500$; also exact directional `buy_usdc_pre >= 2500`).
5. **PMIT Gate 1 (`gate1 == True`, i.e., `gate1_score >= 4` of F1–F6).**
6. **Gate 1 + Gate 2a (`gate1 & gate2a`, re-buy at $\ge 1.5\times$ first price).**
7. **Post-hoc "winner-screened" heuristic (how press/X alerts actually notice cases):** Fresh + Longshot + Large + `won_post == True` (and `gate1 & won_post`).

### Primary Estimands
1. **Placebo base rates:** Per-position and per-market rate at which each heuristic fires in `placebo` markets, overall and conditioned on `won_post == True` (fresh-wallet longshot winners), clustered by matched `benchmark_group_id` (and also by `placebo_condition_id` / `placebo_category`: `crypto_price` vs `weather_reading`).
2. **Comparison to `case` and `twin` markets:** Rate at which each heuristic fires on alleged positives (`label_standard & is_alleged_position` and `label_broad & is_alleged_position`) vs non-alleged buyers in case markets vs twin markets vs placebo markets.
3. **Implied False-Positive Rate (FPR) and Bayes Positive Predictive Value (PPV):** For each heuristic $h$, using the empirical recall $\text{TPR}_h$ on alleged positives (with and without dominant clusters) and empirical placebo $\text{FPR}_h$:
   $$\text{PPV}_h(\pi) = \frac{\pi \cdot \text{TPR}_h}{\pi \cdot \text{TPR}_h + (1 - \pi) \cdot \text{FPR}_h}$$
   evaluated across plausible real-world market/position prevalences $\pi \in \{10^{-5}, 10^{-4}, 10^{-3}, 10^{-2}\}$, plus expected number of pure-luck alerts per 1,000 placebo markets and per 100,000 positions.
4. **Hard-negative anatomy:** Breakdown of `hard_negatives.parquet` (`placebo_lookalike_winner`, `lookalike_loser`, `cleared_case_lookalike`) and wallet-level `weak_labels.parquet` (`acdc_class`, `inca_flag`).

---

## Study (c): Allegation Reliability (`research/study_c/`)

### Research Question
How well do public allegations agree with on-chain trade records across evidence grades (`E1`–`E6`) and source families (`regulator_prosecutor`, `exchange_disciplinary`, `onchain_analyst`, `investigative_press`, `watchdog_ngo`, and `source_class` `S1`–`S5`), as measured by trade confirmation, contradictions, amount accuracy, and ex-ante vs ex-post claim timing?

### Sample & Eligibility
- Source tables: `cases.parquet`, `claims.parquet`, `wallets.parquet`, `contradictions.parquet`, `claim_positions.parquet`, `claim_wallet_links.parquet`, `episodes.parquet`, `markets.parquet`.
- All 111 cases / 280 claims / 308 wallet rows / 40 contradiction rows are analyzed, with explicit subsets where on-chain Polymarket trade verification is possible (Polymarket cases with mapped markets/wallets vs Kalshi/non-Polymarket cases where wallet-level trade confirmation is structurally impossible).

### Primary Estimands (with cluster bootstrap over `benchmark_group_id`, full & excl. dominant clusters)
1. **Contradiction rates:** Share of claims and share of cases with $\ge 1$ row in `contradictions.parquet`, broken down by:
   - `evidence_grade` (`E1`–`E6`)
   - `source_family` (from `cases.source_family`, and `claims.source_class` `S1`–`S5` which covers all 280 claims including the 39 v1 cases where `cases.source_family` is NULL)
   - contradiction category (`amount`, `t_news_precise` / timing, `trade_window`, `other`).
2. **Wallet trade-confirmation & pre-news alignment:** Among `wallets.parquet` rows (`polarity == 'suspected'`), share with `trade_confirmed == True`, share with a pre-news directional position under `precise` reliable cuts, and share whose on-chain pre-news position matches `claim_positions` (`is_alleged_position`), stratified by `doc_grade`, `wallet_grade`, and `source_class`.
3. **Amount checks (claimed vs observed):** For claims with numeric `amount_claimed_usd` and matched on-chain observed buy USDC / realized PnL (from `wallets.case_buy_usdc`, `episodes.pre_buy_usdc`, `episodes.pnl_usdc_post`, and the `run7_amount_check` rows in `contradictions.parquet`):
   - Log-ratio $\log(\text{claimed} / \text{observed})$, relative error $|\text{claimed} - \text{observed}| / \text{observed}$, share disagreeing by $>10\%$ and $>50\%$, and direction of bias (overstatement vs understatement), stratified by evidence grade and source class/family.
4. **Inter-source disagreement & timing:** Share of multi-claim cases with `cases.amounts_disagree == True`; breakdown of `claims.stance` (`alleges`, `disputes`, `clears`, `confirms`, `context`, `neutral`); share of `ex_ante` vs `ex_post` claims (`claim_timing`, accounting for `claim_day_contains_resolution`).

---

## Study (d): Who Pays? Counterparties & Post-Event Liquidity (`research/study_d/`)

### Research Question
Who takes the other side of alleged pre-news buys on Polymarket, how much do those counterparties lose on those fills, are losses concentrated in market makers or retail/other traders, and does market volume or participation withdraw after `t_news` relative to matched twin/placebo markets?

### Sample & Eligibility
- Source tables: `fills_part001_case_hf_polymarket_v1.parquet`, `fills_part002_case_hf_polymarket_v1.parquet`, `fills_part003_case_data_api_v2.parquet` (from HF `ibrhmyi/pmit`), `episodes.parquet`, `markets.parquet`, `cases.parquet`, `wallets.parquet`, `claim_positions.parquet`, `market_minutes.parquet`, `positions.parquet` (for `is_market_maker` and lifetime activity of counterparties).
- **Critical data boundary (logged transparently):** Counterparty identity (`maker`, `taker`, `wallet_role`) is available ONLY on Polymarket-v1 Hugging Face fills (`role_fields_available == True`, covering fills through 2026-04-28). Data API v2 fills (`role_fields_available == False`) have NULL `maker`/`taker`/`wallet_role`. We report exact fill and USDC coverage of `role_fields_available == True` vs `False` per case group before computing counterparty losses.
- **Target fills:** Pre-news fills (`ts_unix < t_cut_unix`, `t_news_version == 'precise'`, `t_news_reliable == True`) where one side is an alleged positive wallet (`label_standard & is_alleged_position`, with `label_broad & is_alleged_position` as sensitivity) buying the alleged outcome token (economic BUY or raw BUY — we report raw matched fills where the alleged wallet is buyer on `asset_id` and explicitly account for complement-side/mint-merge matching per PROTOCOL A6.4/A34).

### Primary Estimands (cluster-bootstrapped over `benchmark_group_id`, full & excl. dominant clusters)
1. **Counterparty composition:** For every matched pre-news buy fill of an alleged wallet (`role_fields_available == True`):
   - Share of alleged buy USDC where the alleged wallet is `taker` vs `maker` (so counterparty is `maker` vs `taker`).
   - Number of distinct counterparties per case group, HHI / top-5 concentration of counterparty volume, and share of counterparty USDC borne by:
     - Tagged market makers (`positions.is_market_maker == True`, PROTOCOL A34.1: $\ge 20$ active market-minutes with both tokens traded in $>50\%$),
     - High-activity / repeat traders (e.g., $\ge 10$ markets or top decile volume in `positions`/`weak_labels`),
     - Casual / low-activity traders.
2. **Counterparty realized loss on matched fills:** For each fill of $q$ shares at price $p \in (0, 1)$ where the alleged wallet buys the token and the counterparty sells it (outcome $Y \in \{0, 1\}$):
   - Counterparty fill-level PnL to resolution: $\text{PnL}_{\text{cp}} = q \cdot (p - Y)$ (if $Y = 1$, counterparty loses $q(1 - p)$ per fill; if $Y = 0$, counterparty gains $q \cdot p$).
   - Report total counterparty loss (USD), loss per dollar of alleged buy notional ($\text{loss} / \text{notional}$), loss split by counterparty role (`maker` vs `taker`) and counterparty type (`market_maker` vs `non_mm`), per case group and cluster-bootstrapped across groups.
3. **Post-event volume & participation withdrawal:** Using `market_minutes.parquet` (`t_news_version == 'precise'`, `t_news_reliable == True`) for markets that remain open after `t_news` (excluding markets already resolved before `t_news + 6h`, and also reporting all markets):
   - Compare post-news $[+1\text{h}, +24\text{h}]$ vs pre-news baseline $[-48\text{h}, -24\text{h}]$ in **volume (`usdc`)**, **active wallets (`n_wallets`)**, **fill count (`n_fills_hf + n_legs_api`)**, and **average trade size (`usdc / fills`)** for case markets vs matched twin and placebo markets.
   - Because order-book depth snapshots are not in PMIT, explicitly note that liquidity withdrawal is proxied by **realized volume, active wallet participation, fill frequency, and trade-size / price-impact proxies** (and log absence of L2 order-book depth as a limitation).

---

## Appendix (e): Event-to-Claim Latency (Descriptive Only) (`research/appendix_e/`)

- **Question:** How long after an event occurs does the first public allegation appear, by venue (`polymarket`, `kalshi`, `betfair`, `uk_bookmakers`) and source type (`source_family` and `source_class` `S1`–`S5`)?
- **Method:** Purely descriptive (medians, IQRs, min/max, share same-day or negative/ex-ante) using `cases.event_date_earliest`, `cases.first_claim_date_earliest`, `cases.event_date_precision`, `cases.first_claim_date_precision`, and claim-level `claims.event_date` vs `claims.claim_date` (filtering to day-precision pairs for exact day latency, and reporting precision-coarse cases separately). Also report with and without the two dominant groups.

## Appendix (f): Dual-Venue Cases — Kalshi vs Polymarket (Descriptive Only) (`research/appendix_f/`)

- **Question:** How do Kalshi and Polymarket compare on the 4 dual-venue cases (`coinbase-earnings-mentions`, `nvidia-ceo-return-2026-11`, `survivor-50-2026`, `tariff-decisions-2026`), including linked Kalshi split cases (`nvidia-ceo-return-kalshi-2026-11`)?
- **Method:** Purely descriptive comparison of case metadata, claims, evidence grades, market coverage (`markets.parquet` vs `kalshi_markets.parquet`), trading volume, minute-bar price paths (`market_minutes.parquet` vs `kalshi_market_minutes.parquet` where both exist), and structural observability differences (Polymarket public wallet/fill tape vs Kalshi anonymous public 1-minute bars and KYC enforcement).

---

## Change Log
- `2026-12-05`: Initial pre-registration committed prior to running any study script.

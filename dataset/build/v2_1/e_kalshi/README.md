# PMIT v2.1 — Kalshi twin and placebo minute bars

Workstream 1, item (e), under [A75 and A80](../../../PROTOCOL.md). Rerun with Python 3.13:

```sh
python dataset/build/v2_1/e_kalshi/select_comparisons.py
python dataset/build/v2_1/e_kalshi/fetch_bars.py
```

### Selection

[`kalshi_comparison_markets.parquet`](kalshi_comparison_markets.parquet) and [CSV](kalshi_comparison_markets.csv) contain 115 twins (31 same series, 84 category-and-duration fallback) and 108 placebos (77 crypto price, 31 weather reading; no relaxation), out of 126 slots per set. In band order `<1d`, `1-7d`, `7-30d`, `30-90d`, `90-365d`, `>=365d`, the twin counts are 0/15/27/34/18/21 and the placebo counts are 0/24/27/36/18/3. Twin shortfalls are 9 in `1-7d` and 2 in `30-90d`; the placebo shortfall is 18 in `>=365d`.

The 42 case-market rows represent 12 independent benchmark groups. Twins cover 12 groups and placebos 11; neither excluded group (`bubblemaps-military-cluster`, `zachxbt-axiom-2026-02`) appears. [Selection summary](selection_summary.json) reports counts for every group, both exclusion views, and the shortfalls.

A80 copies the case's midnight UTC reference directly onto its comparisons. There are 42 null twin references and 30 null placebo references; 31 twin and 36 placebo references are reliable. Coarse dates are marked unreliable. A verified `--cuts-csv` override changes the marker, never the bar pull.

All 12 case series and 485 screened placebo series were fully paged on both market endpoints. Fallback coverage is **not exhaustive**: it used 6,358 archived series in the [frozen manifest](fallback_archive_series.json) in addition to the fully paged case series, and [five frozen live close windows](fallback_live_scope.json) (two cursor-complete and three partial). The [decision log](DECISIONS.md) records the bounds.

### Minute bars

[`kalshi_market_minutes.parquet`](kalshi_market_minutes.parquet) preserves the frozen case bars and adds trade-derived minutes from both public endpoints. No reference-time filter or imputation was applied.

| Market set | Market rows | With bars | Unavailable | Minute bars | Groups with bars |
|---|---:|---:|---:|---:|---:|
| Case | 42 | 37 | 5 | 48,677 | 11 |
| Twin | 115 | 114 | 1 | 23,381 | 12 |
| Placebo | 108 | 94 | 14 | 150,288 | 11 |

Counts are unchanged after the named exclusions; see [bar summary](bar_summary.json). All 15 unavailable comparisons returned no trades from either endpoint and are listed in [unavailable history](unavailable_history.csv). Case availability was not re-fetched. The separate hostile review was skipped as directed.

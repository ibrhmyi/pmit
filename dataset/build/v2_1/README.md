# PMIT v2.1.0 build (`dataset/build/v2_1/`)

Rules: `dataset/PROTOCOL.md` A71-A77 (2026-12-05), on top of A1-A70. Decisions: [`DECISIONS.md`](DECISIONS.md).

| folder | item | amendment | outputs |
|---|---|---|---|
| `a_times/` | exact news times for day-fallback cases | A71 | `scope.csv`, `event_time_verification_v21.csv`, `event_time_verification_markets_v21.csv` |
| `b_cuts/` | unreliable cuts | A72 | `scope.csv`, `cut_verification_v21.csv`, `no_cut_reasons.csv` |
| `c_cases/` | new cases after the v2 freeze (staging only) | A73 | `query_log.csv`; rows in `dataset/v2/staging/v2_1/` |
| `d_moneygraph/` | funding edges, time to first trade, bet share of deposit | A74 | `funding_edges.csv`, `wallet_funding.csv`, `coverage.json` |
| `e_kalshi/` | Kalshi twin and placebo 1-minute bars | A75 | `kalshi_comparison_markets.csv`, minute bars |
| `f_handles/` | handle resolution | A76 | `handle_checks_v21.csv` |

Rebuild, determinism, baselines and the before/after fold report: A77, `REPORT.md`.

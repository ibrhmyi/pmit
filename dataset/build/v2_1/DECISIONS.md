# Workstream 1 (PMIT v2.1.0) decisions log

Each open choice is taken the more conservative way and logged here with its reason. Rules: `dataset/PROTOCOL.md` A71-A77 (2026-12-05).

| date (UTC) | item | decision | reason |
|---|---|---|---|
| 2026-12-05 | all | Amendments A71-A77 pre-registered and committed before any source is read or any data fetched; A78-A85 reserved for notes. | Shared rule: amendment first. |
| 2026-12-05 | c | New cases are staged in `dataset/v2/staging/v2_1/` (a new subfolder), not in the existing `dataset/v2/staging/*.csv` files. | Request says "dataset/v2/staging only"; a separate subfolder avoids editing frozen v2 staging files and any overlap with workstream 4's intake PRs. |
| 2026-12-05 | d | Money-graph outputs ship as separate descriptive tables (`funding_edges`, `wallet_funding`), never as model inputs or score features. | They exist only for labelled wallets, so any use as an input would leak the label. |
| 2026-12-05 | a, b | Only times stated by the cited source and one independent source are applied; everything else stays `day_fallback` / unreliable. | Conservative: a wrong late cut leaks post-news trades into pre-news features. |
| 2026-12-05 | all | Each item a-f is done by a child session on its own sub-branch (`devin/pmit-v2.1-<item>`) writing only to its own `build/v2_1/<item>/` folder (c also `v2/staging/v2_1/`); the parent merges them into `devin/pmit-v2.1` and alone edits `PROTOCOL.md`, shared `data/`, release tables and docs. | Avoids parallel edits to shared files. |

# v2.1 critique round 2 (2026-12-06, lead)

Owner verdict on the first outputs: not good enough. Findings, beyond the per-item hostile reviews:

| Item | Finding | Fix in this round |
|---|---|---|
| a times | 8 of 145 question groups verified (6 of 26 groups). Only 87 research rows exist for 145 groups, so many null groups were never researched individually. Sources were read mostly as search text; X posts were not decoded to Snowflake times (the V13 method). | Research every unresearched group; decode X/Telegram post times; use Wayback and full browser reads for paywalled or blocked pages. |
| b cuts | 92 of 316 unreliable rows are `single_source`: one more independent source would make them reliable. | Second-source search on every `single_source` row, after the new a times. |
| c cases | 14 queue pages returned 403 and were never read; stopping rule not met; 0 new independent groups. The workstream goal ("more independent cases") is not met. | Read the 403 pages through a browser or Wayback; finish core queries H18-H24; stage every qualifying case. |
| d money graph | 186 of 284 claimed links `not_found`: 106 have no matching Polygon transfer, 30 claimed tx hashes are not found on chain 137, and 48 non-Polygon links (chains 1, 10, 8453, 42161) were never checked although public RPCs serve them. 5 labelled rows from 2026 have no USDC inbound under the token allowlist. | Check non-Polygon claimed tx hashes on their own chain through public RPCs; audit the 106 and 30 for matching bugs (proxy vs owner address, hash format, amount and time tolerance); explain the 5 null rows. |
| e Kalshi | `t_ref` was null for every comparison; session stopped by quota before bars were pulled. | `t_ref` from the A6.6 day-level case time with precision and reliability flags; pull the bars. |
| f handles | 0 of 5 resolved; this is a correct null. | None. |

Results of the fixes are recorded in each item's README and in REPORT.md.

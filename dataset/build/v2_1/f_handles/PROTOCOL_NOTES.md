# A76 clarification proposed to the workstream lead

2026-12-05, written before the live retry. Proposed for A78–A85; this file does not amend the shared protocol.

- Require the A6.7 confirming BUY for both exact and case-insensitive names. Use existing A35 `claim_positions` from A31-eligible claims naming the handle in the subject; no invented side or market if no match exists. Interpret date-only case `event_date` inclusively in UTC (strictly before next UTC midnight).
- No mapped case markets, claimed sides, or valid windows means no resolution. A qualifying match to a wallet already present for that case confirms the handle without adding or changing the existing wallet row. A prior audit is not evidence for this retry.

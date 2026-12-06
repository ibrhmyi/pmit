# A76 decisions

Decisions recorded on 2026-12-05 before the live retry.

| Decision | Reason |
|---|---|
| Retry each queue row whose status does not start with `resolved`, including rows with a historical wallet match. Search once per row; only Gamma's `name` counts. Reject multiple name matches, including an exact spelling plus a case variant. | A stale queue row still qualifies. Neither a pseudonym nor a competing spelling establishes a unique match under A76. |
| Require a BUY of the mapped claimed outcome for both name tiers. Match whole handle tokens in the subject of allegations/confirmations and use their existing A35 market/side rows. Do not borrow a claim's side from another handle, a case-level guess, or a market's winning outcome. | Corroborate the handle with the already registered claim, rather than inferring what it traded. |
| Interpret a date-only case event date as the full UTC day. Include market creation and exclude the following UTC midnight. If the case has no market, no mapped claimed side, or no valid window, do not request candidate activity. | Missing inputs cannot substantiate A6.7; never use a default date or market. |
| Use only the public Data API v2 activity cursor route. Require complete retrieval to use its counts; a failed or incomplete retrieval is inconclusive, not zero fills. Do not retry a failed request in the live run or substitute historical activity. | Avoid patching around an unavailable source or treating a partial tape as complete. |
| Keep candidate payloads and intermediate addresses only in memory. Use fixed error codes, never remote payloads, exception text, activity URLs, or unmatched profile metadata in reports. | Unresolved addresses and personal names do not belong in logs or output. |
| Match accepted addresses against existing `(wallet, case_id)` keys; propose a queue update for verified matches, but no insert for an existing key. Leave derived grade and label fields to the lead's rebuild. | Resolving a handle is not a new allegation or a finding. |

# A72 decisions

- 2026-12-05 — Key the audit by `(case_id, condition_id)`, as preregistered.
  One condition appears in two cases, so deduplicating by condition would
  silently omit a release row. Count independent groups using the frozen
  cases table's A37 benchmark group rather than assuming cases are independent.
- 2026-12-05 — Reconcile the preregistered scope to the tracked v2.0.0 market and
  case CSVs. The audit needs only case/group and question/cut metadata; do not
  read or use market outcomes, prices, fills, or trades to choose or verify cuts.
- 2026-12-05 — Do not promote a deadline merely because it is precise.
  Require a question-specific public report with independent corroboration
  or a verified A71 result that sets the market's cut under A25/A25.1.

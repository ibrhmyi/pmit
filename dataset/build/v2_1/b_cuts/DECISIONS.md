# A72 decisions

## Round 2

- Use U001 at 22:47 UTC for the men's winner only. Flashscore and SIC Notícias
  independently report the same fact in that minute; the SIC article's
  original publication timestamp is distinct from its later revision.
  Reject the prematurely published multiple-winner drafts and leave W001
  withdrawn. See [ROUND2.md](ROUND2.md) for the source and null checks.
- Retain the other 79 reopened rows. Filing-derived stories do not verify
  the Strategy clock, register grant dates do not verify clemency publication
  times, and nomination or election coverage of a different fact cannot set
  the cut. Do not infer the withheld question.

## Round 1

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
- 2026-12-05 — Use A71 W001, W016 and W080 where their per-market updates
  explicitly select `case_time`; do not substitute the coarser independent
  Ballon d'Or candidate for W001. The relative-ranking question is separate,
  and premature winner posts do not establish the final result.
- 2026-12-05 — Keep earlier unreliable cuts when the first eligible public
  clock is later. In particular, a 12:13 report cannot validate a frozen
  12:00 cutoff simply because the two reports agree at hour precision.
- 2026-12-05 — Do not treat failed clemency-register matches as proof of
  absence. Keep withheld questions unidentified. Distinguish a grant,
  nomination or appointment from an announcement of a different event.
- 2026-12-05 — The SEC's filing clock does not timestamp the sale; other
  reports that cite the filing do not independently establish its release
  clock. A delayed retelling does not establish an earlier public cut.
- 2026-12-05 — Hostile review supersedes the W001 decision above. Use the
  two independent 22:50 UTC winner reports for U001; reject the pre-reveal
  Radio France clock for U002 and use two reports of the actual ranking.
  Count trades only after fixing the new U001 cut, not as evidence for it.
- 2026-12-05 — Use the CNN and Guardian result-entry clocks for U006, not
  the time of the courtroom pronouncement. The quarter-hour stays the same.
- 2026-12-05 — Distinguish the morning committee pardons from the afternoon
  family pardons for the two former U009 rows. Both qualify as timed reports
  but neither supports the frozen noon cut. Use `later_than_cut` for all
  corroborated later candidates, never `no_public_time`.
- 2026-12-05 — Reconcile with A71's final hostile review at `cb54ce8`.
  Withdraw U001's 22:50 cut for all 89 winner markets: Flashscore's 22:47
  winner entry has no independent corroboration to the minute. Eurosport's
  apparent 22:47 match is a different award; its winner entry is later.
  Keep U001 as `single_source`. The U001/W001 trade count compares two
  withdrawn proposals and does not describe any cut being applied.
- 2026-12-05 — Checked every previously verified study against the four
  withdrawn A71 findings. Neither Google Year in Search (W026), Home
  Depot adjusted EPS (W043), nor T-Mobile GAAP EPS (W059) shares a fact,
  source or clock with those studies. Beyond U001, the A72-only OpenAI
  launch, FTX sentence and outgoing pardon cuts are unaffected. The
  37 reused rows are W016 and W080 only, and match the final A71 export.

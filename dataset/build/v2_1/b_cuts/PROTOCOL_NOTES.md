# A72 proposed clarifications

## 2026-12-05 — Market-specific evidence and unresolved searches

Proposed for the lead's A78–A85 range, before source searches or verdicts:

- Apply the A62 no-later-move rule conservatively on the A72 market-specific
  path. If both sources establish a timestamp later than the existing cut and
  outside its precision, preserve the cut and its unreliable flag; report the
  candidate as `later`, not as a usable replacement. This does not constrain a
  separate A71 cut that actually sets the cut under the preregistered rule.
- If a search for the exact predicate yields no credible report that states a
  finer-than-day time, log `no_public_time`, describing search limitations
  (e.g. event pending or a withheld question) without claiming proof that a
  timestamp does not exist. Do not reverse a withheld title; do not borrow a
  timestamp for a different predicate.
- Assign `resolves_on_absence` only where presence/absence is the question’s
  predicate and evidence establishes that the qualifying event did not occur
  in the window. Positive event questions that cannot yet be evaluated, and
  ranked/categorical markets that can be answered by one definitive list,
  do not qualify solely because they have a deadline.

## 2026-12-05 — Reason for an unchanged early cut

Superseded by the hostile-review clarification below.

## 2026-12-05 — Hostile review: later reports and A71 W001

A corroborated candidate that postdates the frozen cut is not
`no_public_time` and does not fit any of the five A72 evidence-failure codes.
Record `later_than_cut` in the per-market decisions and preserve the
`later` verdict and source clocks in the verification log. Do not add it as
a sixth A72 code in the evidence-failure table. Compare the first source clock
before flooring so a later report cannot confirm a cut by rounding.

A71 W001's 22:51 UTC winner cut appears late: Ouest-France/MadeInFoot and
Maxifoot report the winner at 22:50 UTC, and Le Figaro places the reveal in
that minute. Do not reuse W001 for these A72 rows. The workstream lead
should raise W001 with item (a); this folder does not amend A71's output.

## 2026-12-05 — Reconcile with the final A71 hostile review

The earlier U001 note is superseded where it implies 22:50 UTC is the first
public report. Final A71 review `cb54ce8` documents a credible 22:47 UTC
winner report. Later same-minute matches do not corroborate the earliest
report. If only one source supports that first report at its stated
precision, use `single_source` and retain the frozen cut; do not widen the
precision of the candidate to make later reports agree.

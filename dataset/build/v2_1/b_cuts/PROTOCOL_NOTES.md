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

When a candidate is documented as `later`, use `no_public_time` in the
required per-market reason table if no public time fine enough to support the
retained cut was found. Keep the later candidate and its source clocks in the
verification log; the reason does not mean that the later disclosure was
undated. Compare against the first source clock before any flooring to a
coarser interval, so flooring alone cannot confirm an unreliable cut.

# A71 decisions

## 2026-12-05

- Keep the pre-registered `scope.csv` unchanged and group markets by the fact
  their question asks about before reading sources. This prevents evidence
  found later from reshaping the scope.
- Keep the day fallback if the cited source and an independent publisher do
  not support the same fact and time at the recorded precision. Record the
  reason rather than promote a time from one source.
- Keep the existing verification CSV header, which already includes
  `evidence_via`, rather than add a duplicate column. Record whether each
  source was read on the page or in the search-result text.
- Split groups with different existing UTC day cuts, and split pardons and
  explicitly different deadline windows: a result for one cannot stand for
  another. Withheld questions stay unidentified; never reconstruct them.
- Apply A71's day bound to the frozen per-market day cut. Do not promote a
  later UTC day even if sources agree. For an earlier day, record the
  contradiction; retain earlier structural cuts per A25.1.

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

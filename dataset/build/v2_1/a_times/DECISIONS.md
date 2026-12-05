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
- Treat copies of an issuer release or a filing as one source. Accept
  independently written results coverage in the same minute as the filing
  when both report the actual results, not when one only gives a scheduled
  call or a planned release.
- Do not round distinct publication minutes into an hour to manufacture
  agreement. Record the published hour where one source explicitly reports
  that hour for the same announcement and a primary record supports it.
- Distinguish reports of an actual event from predictions, previews,
  premature notices that were withdrawn, and retrospective stories whose
  original publication time preceded the result.
- Treat a conditional statement from one party and public confirmation of
  a mutual agreement as different facts. Do not promote the earlier time
  merely because two sources agree about when the statement was made.

### Second pass

- Use archive captures as bounds on availability, not original publication
  timestamps. For live blogs, read the timestamp of the entry stating the
  result, not that of the landing page. A goal report is not a full-time
  score report. Use original publication metadata when it agrees with a
  visible byline rather than substituting later update metadata.
- A public X post ID gives the post's UTC creation time:
  `(int(post_id) >> 22) + 1288834974657` is Unix milliseconds. A Telegram
  entry's `time[datetime]` likewise dates that entry. Neither timestamps
  a different statement or a prior event. Leave the group null when the
  earliest credible report cannot be matched independently.
- A docket entry, an advance notice, and a syndicated copy do not
  independently identify the first public report. Keep the scheduled-start
  cuts for the two football results even though their later full-time
  reports now have verified minutes.

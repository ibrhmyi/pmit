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

### Hostile review

- W043: Remove the 11:05 UTC cut. The issuer disclosed adjusted EPS of
  $3.74 at 11:00 UTC. The readable same-minute Bloomberg coverage did
  not confirm that figure, and StreetInsider's matching figure came at
  11:02 UTC. Retain day fallback.
- W059: Remove the 12:37 UTC cut. The StreetInsider figure is adjusted
  EPS, not the GAAP EPS the market asks for. The issuer reported GAAP
  EPS of $1.88 at 12:36 UTC, ahead of the SEC exhibit at 12:37 UTC;
  neither minute had independent GAAP confirmation. Retain day fallback.
- W001: Remove the 22:51 UTC cut. ESPN Colombia and Tribuna report the
  winner at 22:50 UTC, but the earlier Flashscore live entry at 22:47 UTC
  lacks independent corroboration. The organizer's winner post ID
  decodes to 22:51:40 UTC. Retain day fallback.
- W026: Remove the 08:01 UTC cut. The Verge linked the live lists a minute
  earlier. Neither the issuer nor another independent source establishes
  the 08:00 UTC minute or an earlier one. Retain day fallback.

## 2026-12-06 — Round 2

- Replace case-level entries with W-level verdicts. A group whose question
  is withheld cannot be researched from nearby markets. Reports of a
  different grant, a future payout, an announced meeting or negotiations
  do not establish the resolving fact.
- A62 already permits a dated primary publisher post. Use the Snowflake
  time for X and the post-specific HTML datetime for Telegram, not channel
  metadata. For W078 the official Telegram entry reports a later launch.
  For the April ceasefire groups the foreign minister's X statement
  follows earlier reporting, and the reviewed IRNA Telegram post relays
  one side's statement on the following UTC day. None supplies an
  independently matched first minute for the resolving fact.
- W067: The initial candidate used EDGAR acceptance (06:58 EST) with
  Reuters at 11:58 UTC. Wayback distinguishes the earlier CNBC preview
  from the results revision, but capture times do not date publication.
  The issuer's wire release follows at 12:01 UTC; Benzinga's flash and
  the syndicated Reuters story are not additional independent sources.
- Keep W043 null: the Bloomberg archive is blocked, and readable
  reporting does not independently establish the earliest adjusted EPS.
  Keep W059 null: independently reported GAAP EPS was found later, not in
  the issuer's release minute.

### PR #14 evidence review

- Check the null notes against their own frozen questions. A grantee on
  another warrant, a clemency request and a deferred prosecution agreement
  do not establish the pardon asked about. Record the roster or relevant
  reporting that was actually checked, rather than inferring a grant.
- An earlier article timestamp or an in-play score can be relevant without
  establishing the precise launch time or the final result. Distinguish
  thresholds established in play from those that depend on full time.
- W067: Revert the initial candidate. EDGAR acceptance does not show
  when the public could see the results, and the public reporting found
  does not corroborate the 11:58 UTC Reuters minute independently.
- W025: Keep day fallback despite the matching 15:47 UTC reports.
  The earlier NBC News article at 15:46 UTC gives the same sentence,
  with matching visible byline and structured publication time. No
  independent source corroborated that earlier minute.
- W089: Apply the event's explicit presidential clemency rule: pardon,
  commutation or reprieve. A judicial resentencing changes a sentence
  but is not presidential clemency. Keep the existing W IDs.

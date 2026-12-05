# PMIT v2.1 exact news times (A71)

## Done

All question groups in the frozen Polymarket day-fallback scope have a
verdict. From the repository root, run:

```sh
python3 dataset/build/v2_1/a_times/build_times.py
```

The script reads frozen v2.0.0 metadata from the pinned Git revision and
rebuilds the following from the checked-in source and research records:

- `question_groups.csv` and `event_time_verification_markets_v21.csv`: the
  pre-search groups and the mapping of case markets to W IDs.
- `event_time_verification_v21.csv`: the A71 evidence log, in the
  `dataset/logs/event_time_verification.csv` format.
- `market_time_updates.csv`: proposed updates only for verified groups.
- `contradictions_candidates.csv`: earlier-day changes for the lead to join
  and assign release contradiction IDs.
- `summary.json`: counts from the same verdicts, market rows and benchmark
  group IDs. Market rows and question groups describe coverage, not sample
  size.

| Result | All scope groups: first → second pass → after review | Without the two named benchmark groups: first → second pass → after review |
| --- | ---: | ---: |
| Independent case groups in scope | 26 | 25 |
| Independent case groups with at least one verified time | 8 → 9 → 6 | 8 → 9 → 6 |
| Cases in scope | 27 | 26 |
| Cases with at least one verified time | 8 → 9 → 6 | 8 → 9 → 6 |
| Cases with only null results | 19 → 18 → 21 | 18 → 17 → 20 |
| Question groups in scope | 145 | 133 |
| Verified question groups | 10 → 12 → 8 | 10 → 12 → 8 |
| Null question groups | 135 → 133 → 137 | 123 → 121 → 125 |
| Case-market rows in scope | 745 | 733 |
| Rows with a verified time | 193 → 199 → 71 | 193 → 199 → 71 |
| Rows with a changed cut | 193 → 193 → 65 | 193 → 193 → 65 |
| Rows with a changed UTC day cut | 126 → 126 → 37 | 126 → 126 → 37 |

The exclusion uses the frozen `benchmark_group_id` for
`bubblemaps-military-cluster` and `zachxbt-axiom-2026-02`. Only one of those
groups intersects this scope.

The second pass verified W138 and W142 (World Cup full-time results).
Their six market rows retain their earlier scheduled starts under A25.1,
so this pass adds no changed cuts or contradiction candidates.

## Hostile review

All four objections resulted in a return to day fallback. The reviewed
URLs and reasons are in `research.csv` and the rebuilt verification log.
Times below are UTC.

| Group | Objection | Resolution |
| --- | --- | --- |
| W043 — Home Depot | The issuer release at 11:00 and StreetInsider at 11:02 predate the 11:05 cut. | The issuer gave adjusted EPS of $3.74 at 11:00, but the readable same-minute Bloomberg coverage did not establish that figure. No independent match at 11:00. |
| W059 — T-Mobile | The independent source gave adjusted EPS of $2.14, not GAAP EPS of $1.88. | The issuer newsroom gave GAAP EPS at 12:36 and the SEC exhibit at 12:37. No independent GAAP confirmation at either minute. |
| W001 — Ballon d'Or | ESPN Colombia reported the winner at 22:50, before the 22:51 cut. | Tribuna also reported at 22:50, but Flashscore's live entry reported the winner at 22:47. No independent match at 22:47; the organizer's winner post ID dates to 22:51:40. |
| W026 — Google Year in Search | The Verge linked the ranked lists at 08:00, before the 08:01 cut. | Google and Search Engine Land both date to 08:01. No independent match at or before 08:00. |

## Null results and limitations

For every `unverified` W ID, the verified time and proposed cut are blank;
the market keeps its day fallback. The log includes the reason, and where
available, the URLs considered. Common reasons were a report outside the
eligible day or question window, no public result to time, a withheld
question, independent reports with different times, and multiple copies of
one source. A null means this pass did not establish an eligible pair; it
is not proof that no better evidence exists. Some evidence can only be read
in attributed search-result text; the log distinguishes it from page reads.
Second-pass leads included Wayback captures, X post IDs, public Telegram,
CourtListener and SEC pages, and wire or live coverage. An archive
capture, a repost, or a live-blog landing time is not an independently
timed first report. This was a targeted follow-up, not a fresh search
for every null question group.

## Not done

The script regenerates the artifacts but does not redo external source
discovery or adjudicate independence from scratch. No changes were applied
to shared tables, claims, labels, live releases or downstream models.
No PACER-only or private Discord material was accessed, and no separate
Google News cache or on-chain transaction supplied a qualifying
timestamp.

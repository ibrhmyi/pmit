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

## Round 2

`research.csv` now contains exactly one row for each of the 145 frozen W
IDs (previously 87 rows total: 80 W IDs and seven case-level entries).
Normal regeneration rejects a missing, duplicate or case-level key.

| Result | All: before → after | Without the two named benchmark groups: before → after |
| --- | ---: | ---: |
| Independent case groups with a verified time | 6/26 → 7/26 | 6/25 → 7/25 |
| Cases with a verified time | 6/27 → 7/27 | 6/26 → 7/26 |
| Question groups with individual research rows | 80/145 → 145/145 | 76/133 → 133/133 |
| Verified question groups | 8 → 9 | 8 → 9 |
| Null question groups | 137 → 136 | 125 → 124 |
| Market rows with a verified time | 71 → 72 | 71 → 72 |
| Market rows with a changed cut | 65 → 66 | 65 → 66 |
| Market rows with a changed UTC day cut | 37 → 37 | 37 → 37 |

W067 (Walmart Q3 adjusted EPS of $0.62) is the only new verification.
The [EDGAR filing](https://www.sec.gov/Archives/edgar/data/104169/000010416925000177/0000104169-25-000177-index.htm)
was accepted at 06:58:46 EST (11:58:46 UTC), and
[Reuters](https://www.reuters.com/business/walmart-boosts-outlook-again-plans-move-nasdaq-2025-11-20/)
reported the result in the same minute (11:58:48 UTC original metadata).
A [CNBC snapshot before the release](https://web.archive.org/web/20251120091010/https://www.cnbc.com/2025/11/20/walmart-wmt-q3-2026-earnings.html)
is a preview; the [later capture](https://web.archive.org/web/20251121073747/https://www.cnbc.com/2025/11/20/walmart-wmt-q3-2026-earnings.html)
has results but retains the preview's timestamp. The Benzinga flash
attributes its report to Reuters, so it does not count separately.

Reproduce the post timestamp checks from the repository root:

```sh
python3 dataset/build/v2_1/a_times/post_times.py dataset/build/v2_1/a_times/reviewed_posts.csv
```

For Telegram use the linked post's own HTML `time[datetime]` value;
a channel listing's metadata may belong to a different post. The decoder
does not authenticate accounts or verify claims. None of these posts
independently corroborated the earliest minute for its W group.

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

Round 2 self-review challenged W067's earliest minute, metric and publisher
independence. The archived CNBC preview does not report the result.
EDGAR and Reuters agree on adjusted EPS, not the $0.77 GAAP EPS. The
Reuters syndication and Benzinga flash do not count as extra sources.
The four prior rejected groups remain null. An independent reviewer
was unavailable.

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
timed first report. Round 2 added individual verdicts but did not obtain
fresh page evidence for every null. Withheld questions were not inferred.
The archived Bloomberg page for W043 returned HTTP 403 and could not
establish the required adjusted EPS.

## Not done

The script regenerates the artifacts but does not redo external source
discovery or adjudicate independence from scratch. No changes were applied
to shared tables, claims, labels, live releases or downstream models.
No PACER-only or private Discord material was accessed, and no separate
Google News cache or on-chain transaction supplied a qualifying
timestamp.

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

| Result | All scope groups | Without the two named benchmark groups |
| --- | ---: | ---: |
| Independent case groups in scope | 26 | 25 |
| Independent case groups with at least one verified time | 8 | 8 |
| Cases in scope | 27 | 26 |
| Cases with at least one verified time | 8 | 8 |
| Cases with only null results | 19 | 18 |
| Question groups in scope | 145 | 133 |
| Verified question groups | 10 | 10 |
| Null question groups | 135 | 123 |
| Case-market rows in scope | 745 | 733 |
| Rows with a verified time and changed cut | 193 | 193 |
| Rows with a changed UTC day cut | 126 | 126 |

The exclusion uses the frozen `benchmark_group_id` for
`bubblemaps-military-cluster` and `zachxbt-axiom-2026-02`. Only one of those
groups intersects this scope.

## Null results and limitations

For every `unverified` W ID, the verified time and proposed cut are blank;
the market keeps its day fallback. The log includes the reason, and where
available, the URLs considered. Common reasons were a report outside the
eligible day or question window, no public result to time, a withheld
question, independent reports with different times, and multiple copies of
one source. A null means this pass did not establish an eligible pair; it
is not proof that no better evidence exists. Some evidence can only be read
in attributed search-result text; the log distinguishes it from page reads.

## Not done

The script regenerates the artifacts but does not redo external source
discovery or adjudicate independence from scratch. No changes were applied
to shared tables, claims, labels, live releases or downstream models. An
independent hostile-review session was not available from this session.

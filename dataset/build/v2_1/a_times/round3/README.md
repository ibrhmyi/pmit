# A71 round 3: news times for the Study (a) fallbacks

Scope: the 494 markets of the paper's Study (a) primary sample (`study_a_494.csv`, from `study_a_sample.py` on `devin/pmit-paper`). 236 of them have a `case_time` day-start fallback; 82 more use a scheduled start and are out of scope.

Rule: A71 unchanged. A time is kept only if the cited source and one independent source both state it at the recorded precision. No price, fill or trade was looked at.

## Result: 53 of 236 fallbacks move

| Status | Study (a) markets | Groups |
| --- | ---: | --- |
| Moved in round 3 (`upgrades.csv`) | 53 | W026 Google Year in Search #1 (28), W136 Walz pick (25) |
| Already moved by A71 rounds 1-2 | 27 | W135 Vance pick (25), W075, W076 |
| Sourced time is after the frozen day (`later_than_day.csv`) | 111 | W017, W081, W082, W083, W085, W114 |
| Still fallback | 45 | W027 (35), W028, W077, ceasefire groups |

Per market: `study_a_fallback_moves.csv`.

A36 caveat: the 28 W026 conditions are also rows of `cftc-foia-google-yis-other-traders-2026-07`, which keeps a 2025-12-04 00:00 cut. Claim positions name the Google case on only 1 of the 28, so A36 keeps the earlier midnight cut on the other 27. Decision (owner, 2026-12-06): leave the duplicate case on its A36 midnight cut, because earlier is the safer side. Only 1 W026 market moves, so the count is 53 of 236. The table's `moved_round3` status marks the sourced W026 time; the A36 cut is applied downstream.

- Decision (owner, 2026-12-06): two independent reports inside one quarter-hour count under A71. The cut goes at the start of that quarter-hour, labeled `quarter_hour`, not minute.
- Both round-3 times are quarter-hour, with the cut at the start of the bin. No second source matched the first minute, so neither passes A71 at minute level. Every known public report falls inside the bin, so the cut is never after a known public moment.
- W026: Search Engine Land (Google's list) and USA Today both name the global #1 at 08:01 UTC. The Verge pointed to the lists at 08:00. Cut: 2025-12-04 08:00 UTC.
- W136: CNN reported first at 12:52:40 UTC. Reuters, citing its own sources, followed at 12:58:35. Cut: 2024-08-06 12:45 UTC.
- W027 stays fallback: no second source gave the global top five within the release quarter-hour.

## Needs a decision: 111 markets after the frozen day

A71 never moves a cut later than the frozen day. For these groups, the real news came after that day: the election call, the Super Bowl halftime shows and the Survivor finale. Their pre-news window currently ends a day or more too early. W017 already has two independent minute sources (06:22 UTC, Nov 6). Moving any of them needs a new dated amendment, so nothing here is applied: the primary cut stays at A71.

Optional column for model experiments: `study_a_fallback_moves.csv` has `later_sourced_time_utc`, `later_precision`, `later_source_urls` and `later_flag` ("after frozen day, not A71") on these 111 rows. Only W017 (17 markets) has a sourced time so far; the other rows carry only the flag. Never use these values for the paper's cuts.

## Apply

`apply_v21.py` reads `../market_time_updates.csv`. To apply round 3, add the W026 and W136 market rows with `t_news_precise_utc = new_time_utc` and `t_news_precise_precision = quarter_hour`. W026 moves no UTC day, and W136 stays on Aug 6.

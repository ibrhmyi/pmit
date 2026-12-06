# A72: Unreliable news cuts

## Scope

The preregistered [scope.csv](scope.csv) matches the frozen v2.0.0
`markets.csv` rows where `t_news_reliable = false`. Run
`python3 dataset/build/v2_1/b_cuts/scope_counts.py` from the repository root to
reproduce [scope_counts.csv](scope_counts.csv). The same totals apply with and
without the two headline A37 groups: 356 case-market rows, 355 distinct
conditions, 12 cases, and 11 independent groups. Of those rows, 285 are
`market_deadline` and 71 are `case_time` fallbacks.

## Done: cut decisions and evidence

[cut_decisions.csv](cut_decisions.csv) has one row per `(case_id, condition_id)`.
Apply only `status=verified` rows, using `cut_utc` and `cut_precision`.
For the two A71 overlaps (W016 and W080), retain the W ID in
`a71_verification_id`; apply each cut only once. Use the U ID in
`verification_id` for other verified rows. Do not apply U001 or reuse
W001: none of the 89 men's winner rows has an independently verified
earliest public minute. All non-verified rows keep their frozen cut.

- [cut_verification_v21.csv](cut_verification_v21.csv): evidence with U IDs
  and the A62 log columns. Context-only sources remain in
  [audit_inputs.json](audit_inputs.json).
- [no_cut_reasons.csv](no_cut_reasons.csv): one A72 reason per row without
  corroborated time. Corroborated reports that postdate the frozen cut
  instead have `later_than_cut` in [cut_decisions.csv](cut_decisions.csv);
  they do not qualify for an upgrade. See [PROTOCOL_NOTES.md](PROTOCOL_NOTES.md).
- [audit_counts.csv](audit_counts.csv): counts by disposition and A72 reason,
  including both headline-group variants.
- [round2_counts.csv](round2_counts.csv): before/after counts and deltas
  from the merged Round 1. [ROUND2.md](ROUND2.md) records the source checks
  and null results for all ten reopened question groups.
- [w001_trade_impact.csv](w001_trade_impact.csv): historical comparison of
  the two withdrawn cuts, not a release impact. On the v2.0.0 case tape,
  **1,753 distinct trades in 10 of the 89 conditions** fell in
  `[22:50:00, 22:51:00)` UTC on October 26, 2026. The count deduplicates
  maker/taker legs by `(source, fill_id)`.

### Counts and null results

| Subset | Disposition | Case-market rows | Conditions | Cases | Independent groups |
| --- | --- | ---: | ---: | ---: | ---: |
| All | Verified | 40 | 40 | 5 | 4 |
| All | Remain unreliable | 316 | 315 | 9 | 8 |
| Without both headline groups | Verified | 40 | 40 | 5 | 4 |
| Without both headline groups | Remain unreliable | 316 | 315 | 9 | 8 |

The exclusions are `bubblemaps-military-cluster` and
`zachxbt-axiom-2026-02`. Round 2 changes reasons, not the verified total.
Of the verified rows, 37 reuse A71 and 3 use A72-specific evidence.
Of the retained rows, 132 are rolling counts, 73 have no qualifying public
time found, 8 resolve on absence, 95 have uncorroborated candidate clocks,
and 8 have only a corroborated time later than the retained cut. No rows
were assigned `sources_disagree`. Cases and independent groups overlap
across dispositions and reasons; do not add category counts.

## Reproduce

From the repository root, using Python 3.13 and the project dependencies:

```sh
git fetch origin devin/pmit-v2.1-a devin/pmit-v2.1-a2
python3.13 -B dataset/build/v2_1/b_cuts/scope_counts.py
python3.13 -B dataset/build/v2_1/b_cuts/build_audit.py
python3.13 -B dataset/build/v2_1/b_cuts/round2.py
python3.13 -B -m pytest -q dataset/build/v2_1/b_cuts/test_build_audit.py
python3.13 -B dataset/build/v2_1/b_cuts/count_w001_trades.py --data-dir /path/to/release/data
```

The builder regenerates the four audit CSVs from the frozen scope, groups and
manually reviewed source records. It validates reused rows against the
actual A71 `market_time_updates.csv` at commit
`cb54ce80d2b99e3c4df6eed856c3b2dd637ec19e`. Pass `--a71-updates PATH`
to validate against a different A71 export. The builder does not fetch live
pages or read outcomes, fills, prices or trades. The separate trade count
uses the v2.0.0 Hugging Face release at revision
`f35f93bd7fd2a1ba20dcfbe21fab965b66daa584`.

Run `round2.py --archive` to inspect SIC's archived HTML and compare its
metadata clock to the later posts embedded in the body. The default run is
offline and reproduces the comparison counts,
W067 scope check, and Snowflake conversions.

## Limitations and not done

Some publishers blocked direct access; the log distinguishes attributed
search-result evidence from direct reads. No hidden questions were
reconstructed. No first-revision Flashscore, SIC, Radio France or AP
evidence resolved the winner-clock conflict; later live reports cannot
substitute for an earlier unresolved candidate. The formal Fed submission
minute lacks independent corroboration, and Strategy's later filing-derived
reports do not independently verify the filing clock. Incomplete
clemency-registry matches are not proof a grant never occurred. No release table or reliability flag was
changed; the workstream lead applies the decisions and rebuilds downstream
tables. The external Vercel
deployment check also fails on the base branch `devin/pmit-v2.1` (as checked
at `a7c3729`); deployment build logs were not available.

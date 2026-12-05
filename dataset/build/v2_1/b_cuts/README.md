# A72: Unreliable news cuts

## Scope

The preregistered [scope.csv](scope.csv) matches the frozen v2.0.0
`markets.csv` rows where `t_news_reliable = false`. Run
`python3 dataset/build/v2_1/b_cuts/scope_counts.py` from the repository root to
reproduce [scope_counts.csv](scope_counts.csv). The same totals apply with and
without the two headline A37 groups: 356 case-market rows, 355 distinct
conditions, 12 cases, and 11 independent groups. Of those rows, 285 are
`market_deadline` and 71 are `case_time` fallbacks.

## Apply the audit

[cut_decisions.csv](cut_decisions.csv) has one row per `(case_id, condition_id)`.
Apply only `status=verified` rows, using `cut_utc` and `cut_precision`.
For the A71 overlaps, retain the W ID in `a71_verification_id`: the three
mapped groups select `case_time` in A71's `market_time_updates.csv` at
commit `4ad6786d1d3c0391b4d00c2c8a8ad0b53dfe1f47`. Apply the same cut only
once. For the remaining verified rows use the U ID in `verification_id`.
All other rows keep the frozen cut and remain unreliable.

- [cut_verification_v21.csv](cut_verification_v21.csv): evidence with U IDs
  and the A62 log columns. Context-only sources remain in
  [audit_inputs.json](audit_inputs.json).
- [no_cut_reasons.csv](no_cut_reasons.csv): one A72 reason per non-upgraded
  row, including candidates logged as `later`. A later candidate is not a
  new cut; see [PROTOCOL_NOTES.md](PROTOCOL_NOTES.md).
- [audit_counts.csv](audit_counts.csv): counts by disposition and A72 reason,
  including both headline-group variants.

With or without the two headline groups: **129 rows in 6 cases and 5
independent groups verified** (126 via A71 and 3 via A72-specific evidence).
**227 rows remain unreliable**, including 6 with corroborated reports after
the retained cut. The scope is 11 independent groups, not 356 independent
observations.

## Reproduce

From the repository root, using Python 3.13:

```sh
python3.13 -B dataset/build/v2_1/b_cuts/scope_counts.py
python3.13 -B dataset/build/v2_1/b_cuts/build_audit.py
python3.13 -B -m pytest -q dataset/build/v2_1/b_cuts/test_build_audit.py
```

The builder regenerates the four audit CSVs from the frozen scope, groups and
manually reviewed source records. It does not fetch live pages or read
outcomes, fills, prices or trades.

## Limitations and not done

Some publishers blocked direct access; the log distinguishes attributed
search-result evidence from direct reads. No hidden questions were
reconstructed. In particular, incomplete clemency-registry matches are not
proof a grant never occurred. No release table or reliability flag was
changed; the workstream lead applies the decisions and rebuilds downstream
tables.

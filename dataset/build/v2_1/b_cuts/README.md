# A72: Unreliable news cuts

## Scope verified, source audit pending

The preregistered [scope.csv](scope.csv) matches the frozen v2.0.0
`markets.csv` rows where `t_news_reliable = false`. Run
`python3 dataset/build/v2_1/b_cuts/scope_counts.py` from the repository root to
reproduce [scope_counts.csv](scope_counts.csv). The same totals apply with and
without the two headline A37 groups: 356 case-market rows, 355 distinct
conditions, 12 cases, and 11 independent groups. Of those rows, 285 are
`market_deadline` and 71 are `case_time` fallbacks.

## Plan

1. Group questions by the specific fact and window they resolve on, before
   reading sources. Reuse verified A71 evidence only when it covers that
   question and actually sets the cut under A25/A25.1.
2. For remaining eligible questions, search for the earliest credible public
   report of the exact fact (use the start of a stated window). Accept only
   evidence supported at the stated precision by the cited source and an
   independent publisher not quoting it. Record market-specific evidence in
   `cut_verification_v21.csv` using the A71 log columns and U identifiers.
3. Keep every unsupported cut unreliable and log one reason per
   `(case_id, condition_id)` in `no_cut_reasons.csv`: `resolves_on_absence`,
   `rolling_count`, `no_public_time`, `sources_disagree`, or `single_source`,
   as defined in A72. Reconcile these rows and the verified rows against the
   scope before handing the outputs to the lead for rebuild.

## Not done

No sources have been searched, no cut has been evaluated for improvement, and
no release files or reliability flags have changed. The scope results are not
a count of verified or disproven cuts.

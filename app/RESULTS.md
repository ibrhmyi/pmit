# Workstream 3 results — 2026-12-06

Labels are public allegations, not findings of guilt. No result below establishes
informed trading or general detector effectiveness. Release data and protocol
are unchanged; all code is scoped to `app/` and its own CI workflow.

## Reproducible outputs

| Deliverable / check | Script or command | Output / evidence |
|---|---|---|
| Historical public explorer: 111 case records, 97 all-record groups / 95 excluding the two dominant clusters; 49 positive-only groups / 47 excluding clusters | `PYTHONPATH=app python -m pmit_app.build` | `app/dist/index.html`, each `app/dist/cases/<case>/index.html`, `app/dist/build-manifest.json`; committed counts in `app/evidence/validation.json` |
| Disclaimer, local links, public wallet provenance, withheld-name hashes and private boundary pass for all 112 pages | `PYTHONPATH=app python -m pmit_app.audit_site` | `app/evidence/validation.json`; malicious wallet/name/link/private-file fixtures in `app/tests/test_pipeline.py` |
| App: 46 tests pass, including temporal poisoning, deduplication, suspension/restart acceptance, eligibility rotation, incomplete-history abstention, delayed/idempotent joins, market weighting, baseline AUC, privacy export and Gamma date parsing | `PYTHONPATH=app python -m pytest -q app/tests` | `app/evidence/validation.json` |
| Existing dataset: 148 tests pass against the complete verified release; pilot: 4 tests pass | `PMITC_RELEASE="$PWD/app/.private/release-test" python -m pytest -q dataset/tests`; `python -m pytest -q pilot/tests` | `app/evidence/validation.json`; full release fetched and SHA-verified by `pmit_app.fetch_release` |
| Static deployment workflow on Python 3.10 and 3.13 | `.github/workflows/pmit-app.yml` | PR checks; current observed statuses recorded in `app/evidence/validation.json`. Pages deployment intentionally skips PRs. |
| Desktop/mobile browser walkthrough: filtering, Back/reset, dates/coverage, responsive charts, inspector, missing data and Kalshi contracts. 47/47 twin vertices agree with release (unchanged `cb408ac` geometry check). | `./app/run.sh`, browser and independent coordinate check | [Chaptered walkthrough at 6ff4d17](https://app.devin.ai/sessions/38a1a0c5f00a4185996af6dbd73282da?testRecording=23730e4b-ee71-4b91-80a7-a5d4f2aa7c11); `app/evidence/validation.json` |
| Historical placebo context with honest case-group weighting | `PYTHONPATH=app python -m pmit_app.placebo --positions app/.private/release-test/data/positions.parquet` | `app/evidence/placebo-rates.json` |
| Retained prospective public-v2 capture; outcomes remain pending | `pmit_app.forward`, then `pmit_app.evidence` (full commands in README) | `app/evidence/live-summary.json`, `live-hourly-counts.json`, `forward-report.json` and `collection-decision.json`. No new outcome requests after the compute-stop instruction. |

The verified full release was fetched to a private gitignored copy. Existing
dataset tests were not weakened or changed. The static explorer does not require
the multi-gigabyte full fill tape or a network request at runtime.

## Retained collection and stop decision

The final process is stopped. It retained **7,500 seconds (2.08 hours)** of
continuous observed polling: 221 polls, 915 distinct trade scores, zero repeats,
zero timestamp-invariant failures and no gaps over five minutes. The baseline
was available for 40 rows; 783 histories exceeded the page budget and 92 had no
prior buy on the token. There were 114 logged ValueErrors from unavailable or
ambiguous market metadata. This is operational evidence, not detector efficacy.

The dispatcher requested early termination at 18:10 UTC to reduce compute.
The earlier delegation to Software Factory Bot is withdrawn: the dispatcher
subsequently clarified that it was shut down and this session owns PR fixes.
The stop messages arrived while this session
was blocked waiting for the collector; the wait did not return until the
configured run had completed. **It would be inaccurate to call the physical
capture early-stopped.** No further collector or outcome-fetch job was started.
The logs are retained privately, with aggregate counts and whole-file anchors
only in the PR. The final resolution report has zero joined outcomes, so hit
rates and AUC remain NULL; no future collection is promised.

### Follow-up review of eight findings

Six correctness defects were fixed: capture acceptance crossing collector runs,
hidden comparison-only charts and buy ticks, exports overwriting prior output
before rejecting legacy evidence, invisible single-point comparisons, ambiguous
market attribution in buy rows, and floating-point exclusion of exact Gate 2a
thresholds. Frozen score logs were not changed; future scores use exact decimal
threshold comparisons. Re-exporting the existing private capture locally still
passes the stricter completed-run check; no collection or outcome calls ran.

The alleged end-to-start segmentation bug was rejected: the stored boundary is
the previous poll's **start**, and the reported suspension example splits into
two segments in a regression test. Full-chain verification per append remains
an explicit integrity/performance tradeoff. A metadata-cache attempt missed
same-size edits sharing a filesystem timestamp and was reverted, not shipped.
49 app tests and the 112-page static privacy/link audit pass. Targeted browser
checks cover the Hunter Biden comparison-only chart (11 twin vertices, two
all-times buy ticks), Snowden's visible one-point twin, and multi-market Maduro
buy rows. This follow-up is not part of the earlier recorded walkthrough.

## Historical placebo rates (not prospective detector performance)

Source: `pmit_app.placebo` → `app/evidence/placebo-rates.json`. Precision is retained
in JSON; this table rounds for readability. Equal weight first to markets within
each matched independent case group, then to those groups.

| Cohort | Independent case groups | Placebo markets | Frozen Gate 1 flag rate | Gate 2a flag rate |
|---|---:|---:|---:|---:|
| All groups | 30 | 3,489 | 3.493% | 2.677% |
| Excluding `bubblemaps-military-cluster` and `zachxbt-axiom-2026-02` | 28 | 2,600 | 3.540% | 2.718% |

The denominator is released precise/reliable pre-cut placebo wallet-token
positions, assumed uninformed by market construction, not proven negatives.
These economic-view retrospective flags are not directly comparable to
prospective raw-view `P(win | flag)`. **No prospective placebo effect is claimed.**
Live markets have no PMIT case-group labels, so an independent-case count and
the requested case-group exclusion sensitivity are inapplicable, not zero.

## Review and failures

### Owner-requested critique and fixes

| Weak output | Fix | Verification |
|---|---|---|
| Case pages lacked orientation; opaque grades and missing coverage made the catalog hard to triage. | First-claim dates, explicit allegation/dispute classifications, readable grade meanings, coverage strip and section links; path-only filter and newest/grade ordering. | Browser catalog, deep-link and missing-data checks. Release labels are unchanged. |
| A mandatory 1000px-wide chart was unreadable on phones; distant buys compressed the useful price path. | Responsive axes, a default news window and explicit off-screen buy count; all-times option preserves every released buy. A keyboard/touch slider inspects exact displayed samples. | Desktop and 390/320px Chrome; native slider events and sample-coordinate checks. |
| Small-screen all-times labels could collide, and empty-path/Kalshi descriptions implied absent evidence. | Measured label collision removal preserves boundary labels and cutoff line. Venue-specific descriptions/legends and empty-path guidance match actual available data. | Follow-up browser checks on final UI revision. |
| Wall-clock span falsely counted the overnight suspension as continuous data. | Require a completed run with both distinct scores and continuous polls spanning two hours in the same segment; expose excluded gaps and reject inherited stop events after a restart. | Suspension/restart fixtures; a fresh real run replaces the interrupted run as acceptance evidence. |
| Repeated ineligible rows exhausted sampling budget; hourly counts mixed raw and unique rows. | Two-minute attempt cooldown, eligibility checks before/after history, within-batch deduplication, and separate hourly raw/distinct counts. | Rotation/deduplication fixtures and real-run aggregate counts. No score feature was redefined. |

The interrupted collection provided 6,240 seconds of observed polling excluding
the suspension gap, with a longest continuous segment of 6,204 seconds. It is
not pooled into the replacement cohort or used to satisfy acceptance. Its 338
raw rows contain 337 distinct trades; the one repeat is preserved and ignored
in evaluation. `app/evidence/interrupted-summary.json` records this failed
acceptance check. Original private logs remain unchanged.

### Earlier independent review

A separate hostile reviewer inspected the branch and ran app checks on Python
3.10 and 3.13. It found missing baseline evaluation/base-rate comparators, a
linkable per-score evidence design, Python 3.10 PostgreSQL timestamp failures,
misleading group labels and pooled-axis buy markers, out-of-window buys, and
missing risk-path tests. These were fixed, with later delta review complete.
The reviewer accepted the three retained limitations below. Browser testing
also found and fixed native Back-state mismatches, indistinguishable Kalshi
contracts and a clipped negative hour label. The final recording is the fixed
run, not one of the superseded failing recordings.
The last empty-path explanatory sentence was corrected after the recording and
syntax-checked, without another browser round. Touch testing used Chrome
emulation, not a physical phone. The generic missing-Polymarket-cutoff branch
could not be reached because all 1,287 generated markets had a released cutoff.

Live probes found Data API v1 returns HTTP 410; the worker uses documented public
v2 keyset pagination instead. A first delayed-join attempt returned eight
missing/ambiguous-market errors because Gamma hides closed markets by default,
even with `condition_ids`. An explicit `closed=true` lookup fixed this; a
subsequent real join returned 146 unknown/ineligible rows and zero errors.
These are collection-stage checks, **not** a final outcome rate. Regression
tests exercise both settled and still-open/unknown lookup paths.

Prospective evidence validation also caught one identical trade repeated within
the same API batch. Batch deduplication is now explicit, and retrospective
analysis keeps only the first frozen score per trade ID. The original live
ledger was not rewritten, its repeat count is disclosed, and repeats cannot
extend the claimed two-hour span. A separate ten-minute fixed-source run logged
32 distinct trades with no repeats or timestamp invariant failures, but 17
missing/ambiguous Gamma lookups and zero available baseline scores (31 truncated
histories, one without a prior token buy). This is an auxiliary operational
check, not a second two-hour cohort or detector result; the two runs are not
pooled. Output: `app/evidence/fixed-source-smoke.json`, generated by
`pmit_app.forward` for 600 seconds followed by `pmit_app.evidence`.

GitHub API rate limiting temporarily blocked earlier CI verification. The
dedicated app build/audit checks on Python 3.10 and 3.13, dataset integrity and
pilot checks pass. The legacy Vercel integration temporarily failed on both
the PR and main; the lead excluded it from this workstream. It recovered for
the last functional revision, where all six checks passed. No Vercel access
or deployment changes were made. Pages deployment skips PRs by design. No
repository settings were changed and nothing was merged.

## Limitations / not done

1. **Exact frozen Gate 1 is unavailable prospectively.** A16.1 needs frozen HF
   eligibility plus end-of-day/lifetime tape inputs. Full outcome-dependent
   screens remain NULL. No protocol amendment or replacement feature is hidden
   in this workstream. The released `-account_age` formula is a labelled
   public-v2 raw-history reconstruction, not a trained guilt probability.
2. **Fresh-token first buys abstain.** With no earlier token buy there is no
   strictly prior first-buy feature to reconstruct. Using trigger-time age
   would define a new feature; truncated histories also abstain explicitly.
3. **Conservative outcome coverage.** Only explicit UMA-resolved markets with
   matching token IDs, exact binary payouts and close time after the recorded
   score are joined. Missing UMA status, including many sports/short-crypto
   markets, remains unknown. Resolution selection bias remains. Independent
   public on-chain finality verification is not implemented.
4. **No directly comparable prospective placebo cohort.** Historical frozen
   economic-view FPRs are context only. The retrospective report adds unflagged
   hit rates, mean trigger-price expectation and continuous-baseline AUC, all
   with dependent-row weighting and NULLs when outcomes/classes are missing.
   Neither a win nor AUC is proof of informed trading.
5. **Sampling and timing trust.** The worker samples the latest 100 rows, not a
   firehose; same-transaction identical legs may collide. All history inputs
   precede the trigger second, but metadata fetch/append has an unavoidable
   race. Hash chains and fsync are not externally trusted timestamps or WORM
   storage. API errors and abstentions are logged, not imputed as negatives.
6. **Privacy over raw-log publication.** Only collection aggregates, coarsened
   hourly counts and whole-log anchors are published. Exact per-score seconds,
   features and hashes could be linked back to public wallets. The private raw
   two-hour ledger is not included in the PR or site.
7. **Static data limits and deployment.** Polymarket VWAP pools outcome tokens;
   alleged buys are timing ticks, not fabricated prices on that pooled axis.
   Kalshi has no released trader attribution or verified news cutoff. Hosted
   Pages verification requires the eventual merge and Pages Actions setting;
   only local desktop/mobile plus CI artifact generation were verified here.

See `DECISIONS.md` for the conservative choices, `README.md` for one-command local
startup and private collection/evaluation, and `app/evidence/` for the outputs.

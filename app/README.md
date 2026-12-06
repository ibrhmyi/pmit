# PMIT case explorer & private forward test

Two deliberately separate pieces: an offline-built public case explorer and a
local-only, read-only prospective logging worker. **Labels are public allegations,
not findings of guilt.** A winning trade does not establish informed trading.

## Run the explorer locally

From the repository root, with Python 3.10+ (Linux/macOS) and internet for the first
dependency install:

```sh
./app/run.sh
```

Open the address printed by the server. `PORT=8001 ./app/run.sh` selects a different
port. `HOST=0.0.0.0` is available for a trusted development environment; the default
is loopback. The command installs the pinned app requirements, builds the site,
and serves **only `app/dist/`**, never the repository or private logs.

Build without serving:

```sh
python -m pip install -r app/requirements.txt
PYTHONPATH=app python -m pmit_app.build
PYTHONPATH=app python -m pmit_app.audit_site
PYTHONPATH=app python -m pytest -q app/tests
```

No JavaScript packages, API keys, external fonts, runtime fetches or backend are
needed. The builder reads the small tracked release CSVs and market-minute
Parquet, not the full fill tape. It generates a real URL for every released case,
including cases with missing markets. The index filters venue, category and
evidence grade, plus search and the requested dominant-cluster exclusion. Every
page has the allegation disclaimer and sources. Unknown paths, controls or cuts
stay visibly missing. A build manifest records input hashes.

### What the charts mean

- Polymarket's released `market_minutes` pools outcome tokens: the line is a
  **pooled-token trade-price VWAP, not a YES probability**. No fabricated YES path
  is inferred. Gold timing ticks sit at the foot of the chart, not on its pooled
  price axis. The adjacent table gives token side and first price. The time
  default view is −48 h..+24 h and explicitly counts off-screen first-buy times;
  “All alleged buy times” includes them all. The released price series may cover
  less of that window. Charts fit mobile widths; a keyboard/touch slider inspects
  exact displayed prices without inferring values between observations.
- Kalshi bars are genuine YES-price VWAP. No wallet identity, alleged-buy marker
  or verified pre-news cutoff is invented for Kalshi: those are not released.
- At most 300 actual minute observations are displayed per series; lines join
  gaps. Exact displayed values are available in an accessible table.
- Comparisons are aligned to each market's own released reference cut. Matching
  relaxation and missing comparison paths are visible. Unreliable cuts are
  marked and excluded from the default historical benchmarks.
- Only wallets explicitly linked as `address_in_claim` with a public source URL
  are displayed. Handles, resolved profiles, inferred candidates and matched
  control wallets are not published. The build audit enforces this per case and
  scans visible text and embedded data against the release's withheld-name hashes.

Independent samples are **case groups**, not rows or wallets. Index counts are
shown with and without `bubblemaps-military-cluster` and
`zachxbt-axiom-2026-02`. All case-record groups (including non-positive and
undecided records) and positive-only groups are labelled separately.

## GitHub Pages

`.github/workflows/pmit-app.yml` tests, builds, audits and uploads the static site
on the app branch and pull requests. After merge, `main` deploys `app/dist/` with
GitHub's official Pages artifact/deployment actions. Enable **Settings → Pages →
Source → GitHub Actions** if not already enabled. PRs never deploy and the private
worker is never run in this public workflow. Subdirectory/project Pages URLs
work because all asset and case links are relative. No merge is performed here.

## Private forward-test worker

The worker has **no server, public alert page, trading keys or notifications**.
It uses public `/v2/trades` and Gamma market metadata. Data API v1 returns HTTP
410; official v2 schema: <https://data-api.polymarket.com/v2/openapi.json>.

```sh
# About 2h05m. Standard library only; no app dependencies required.
PYTHONPATH=app python -m pmit_app.forward \
  --directory app/.private/forward --duration 7500 --interval 30 \
  --batch 8 --max-pages 2

# A separate later job appends definitive resolution joins, then reports.
PYTHONPATH=app python -m pmit_app.resolve \
  --directory app/.private/forward --join \
  --placebo app/evidence/placebo-rates.json \
  --output app/.private/forward/report.json
```

Schedule the first command on a **private machine**, and the second daily after
collection. For example, a private scheduler/cron can run the resolver daily;
there is intentionally no public scheduled workflow exposing logs/artifacts.
For continuous collection choose a longer `--duration`; restart on the same
directory to continue. A process lock prevents two collectors in that directory.
Every append verifies the complete hash chain: integrity is preferred over
unbounded-run throughput. Verification cost grows with ledger size; this worker
is intended for bounded private runs, not a production firehose service.

### Prospective contract

1. Read the latest 100 public trade rows; choose up to `--batch` unseen BUY rows.
   **This is a bounded convenience sample, not a complete trade firehose.** Poll
   reports count skipped candidates and errors; trades older than ten minutes
   are skipped. A repeated exact API leg is deduplicated. Internal sequence IDs
   are not exposed, so identical legs within one transaction can collide.
2. Fetch that wallet's full raw trade history using `start=1` and
   `end=trigger_timestamp-1` on the user-shaped endpoint. Follow keyset cursors up
   to the page budget. Exclude same-second, later, other-wallet and non-allowlisted
   fields again in the scorer. The triggering buy's price, size and side do not
   enter the score. Capped/incomplete histories produce explicit NULLs.
3. Compute the released **`account_age_heuristic` baseline formula** (`-age in
   days at the first prior buy on this token`), reconstructed using complete
   public-v2 history. No prior token buy means abstention; no future median is
   fitted. This is a **domain-shifted reconstruction**, not the released HF-tape
   training sample, a fitted logistic model, or a probability of guilt.
4. Keep exact released **Gate 1 NULL**: A16.1 uses end-of-day volume and lifetime
   frozen HF-tape counts, unavailable prospectively. Do not silently alter those
   features or amend the protocol. Available raw-view Gate 2a and the ACDC hourly
   amount/price precondition are logged separately and explicitly incomplete.
   Full ACDC/Orca/military-Orca/Inca and Gate 2b require outcomes and remain NULL.
   V2 raw trades do not reconstruct the released mint/merge economic view.
5. Verify Gamma says active, not closed, and end time still lies in the future.
   These are eligibility guards, not score features. Append the score, feature
   cutoff, max input timestamp, history completeness, eligibility-check time and
   recording time **before fetching any resolution**. `fsync` each row, lock
   writes, and chain SHA-256 digests. Existing scores are never updated.
6. The later resolver requires `umaResolutionStatus=resolved`, exact binary
   payouts, matching token/position IDs and a close time **after** the logged
   score. Closing/near-one prices alone are not final outcomes. A separate
   append-only resolutions ledger references immutable score hashes. Unresolved
   rows are not negatives. A narrow race between status fetch and actual append
   cannot be eliminated; a score whose market closed before recording is never
   admitted by the resolver.

Logs are owner-only in a gitignored directory. Do not serve the repository root,
upload raw logs or put `.private/` into Pages. A local hash chain detects edits
but does not prevent owner truncation or prove wall-clock time. For a serious
preregistration use separately retained/external-timestamped checkpoints or WORM
storage. No such trust guarantee is claimed by the included real-data run.

### Resolution report & placebo context

The report gives unresolved/eligible/flagged counts, resolved hit rate, an
unflagged comparator and mean trigger-price expectation on the same
wallet-token/market weights. Observed minus price is descriptive, not proof of
signal: market prices need not be calibrated. Trigger prices enter only the
later report, never scoring. It also evaluates the continuous baseline with a
market-weighted AUC (NULL without both resolved winners and losers); no new
screen threshold is fitted. Live markets have no PMIT
case-group assignment, so **no independent-case sample size or detector accuracy
claim is made**. Repeat trades are not treated as independent samples.
Exact repeated trade IDs in legacy ledgers are reported separately and only the
first frozen score is evaluated; the original log is never rewritten. Each new
feed batch is deduplicated before selection as well as against earlier polls.
Recent attempts have a 120-second cooldown so repeated ineligible rows do not
starve the rest of the bounded feed sample. Eligibility is checked before
history acquisition and again just before append; no feature definition changes.

Historical placebo flag rates come from the **unmodified released positions**:

```sh
# Optional: downloads missing full release files into app/.private/release-test,
# checking every file against the tracked release manifest (~3.9 GB).
PYTHONPATH=app python -m pmit_app.fetch_release
PYTHONPATH=app python -m pmit_app.placebo \
  --positions app/.private/release-test/data/positions.parquet
```

The output gives frozen Gate 1 / Gate 2a placebo false-positive rates, equal-weighted
by independent matched case group, with and without the two dominant groups.
**P(win | flag) and P(flag | placebo) have different denominators**; the report
shows context side by side, not a spurious difference or general detector result.
Historical economic-view screens also differ from live raw-view diagnostics.
Without a placebo file the report explicitly shows missing context, not zero.
There is **no comparable prospective placebo cohort** in this worker, and no
claim to have demonstrated the requested live detector-versus-placebo effect.

The conservative resolver accepts **only UMA-status-resolved** markets. Many
sports and short-crypto markets have no such status even after closing; they
remain unknown, not losses. Consequently, any hit rate has resolution-coverage
selection bias and cannot represent all sampled markets. Relaxing this requires
separately verified final on-chain payouts, not trusting a near-one price or a
missing status. New-token first buys (including brand-new wallets) also abstain:
under the strict pre-trade contract no prior buy exists from which to reconstruct
the released first-buy feature. Trigger-time age would be a different feature;
this workstream has no amendment range and does not silently substitute it.

## Reproduce evidence and existing release checks

```sh
PYTHONPATH=app python -m pmit_app.evidence \
  --directory app/.private/forward --output app/evidence

# Existing dataset suite, using a verified private copy of the complete release.
PMITC_RELEASE="$PWD/app/.private/release-test" python -m pytest -q dataset/tests
```

`app/evidence/` contains real collection **aggregates**, coarsened hourly counts,
whole-log hash anchors and machine-readable reports. It is **not** part of the
static build. There are no exported per-score timestamps, scores, history
features, IDs or row hashes: even without addresses those could re-identify
wallets by joining the public feed. This privacy boundary means the PR carries
aggregate evidence of the two-hour run, not the raw private trade-level log.
Run export after collection stops for consistent counts. The raw local log is
required to independently verify its original hash chain; aggregate exports
cannot recreate it.
The two-hour span uses distinct trades only, so a repeated snapshot cannot
artificially extend it. Timestamp invariant checks still cover every raw row.
Hourly output carries both raw ledger rows and distinct trade-score counts.
Acceptance also requires a completed run with at least a two-hour continuous
polling segment (no gap over five minutes). Overnight suspension never counts
as collection; observed polling time excluding such gaps is exported separately.
See `DECISIONS.md` for conservative scope choices and `RESULTS.md` for scripts,
outputs, failures, review and limitations of the completed run.

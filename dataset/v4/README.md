# PMIT v4: live insider-direction evidence

This is a **development evidence snapshot**, not a validated live indicator or
investment strategy. PMIT v3 used settlement as the target; an always-YES rule
would have matched 97 of 98 legacy alleged-side markets and missed the only NO.
v4 separates the public fact's disclosure from later attribution and separates
participation detection from YES/NO direction. A profitable bet, payout, or
unusually timed flow is not insider attribution.

## Freeze and release decision

Freeze: **2026-12-15 UTC**. [Gate 1](data/gate1.json) reports independent,
verified pre-disclosure gold episodes: **0 YES, 0 NO**, minimum **0** versus
36 required per side. The addition of a sourced Nobel YES allegation is
**S2 only**, with no separately verified clock or net position. No gold
performance estimate, side detector, probability claim or economic backtest
is supported. [Task output](data/evaluation.json) refuses scoring without the
required evidence. v3's locked holdout was not opened, and none of these
historical reviews is a prospective test set.

## What this snapshot covers

- **47 v3 roster nominations**, reconstructed from upstream public case and
  market identities and cross-checked against the published aggregate without
  reconstructing holdout membership: 43 have train/validation evidence and
  four have public case-level intake only. The release includes **721** sourced
  development market reviews, **98** with alleged-side proxies, and retains
  missing claims, indirect ladder mappings and contradictions. Most legacy
  entries still require primary-source review; a review row is not a
  re-adjudication or evidence of innocence. One additional press lead was
  included in the case review.
- **Eight FFIC dispositions** covering 32 listed market prefixes from the
  pinned v1 (the older memo cited 24). The targeted CFTC, SEC, DOJ, RECAP,
  Kalshi and press search is logged with limits; it was not a complete census.
  In particular, the CFTC teleprompter order documents both YES and NO buys,
  but not the individual tickers and independent position/clock joins needed
  to count either side. Google reporting explicitly raises NO exposure;
  exact contracts and an open contradiction remain unresolved. The sole
  legacy NO proxy concerns resolution pressure, not evidence of private access.
- **691/691** sourced development Polymarket token maps repaired from paired
  upstream outcome and token arrays. **146/721** sourced development cutoffs
  fell outside recorded market life; none of the legacy cutoffs is promoted
  to an independently verified first-public interval. The 148 from the v3
  audit includes statistical rows not in this snapshot.
- **581** wallet/market links on the proxy tape, of which **12** have
  pre-cutoff taker observations; no evidence that the old tape reconciles
  maker, transfer and opening holdings. The reconstruction primitive accepts
  complete canonical legs but this release does not claim to have them.

## Files and reruns

[Contract](CONTRACT.md) freezes the clocks, sources, contradiction and tier
rules, exposures, coverage and evaluation protocol. [Review inputs](data/review.json)
record the sweep and adjudication notes; [receipts](data/receipts.json) record
hashes and retrieval failures without packaging third-party source documents.
[Ledger](data/ledger.json) contains the evidence tables and
[checks](data/checks.json) explain all release failures, partial and unmeasured
checks. Submission, correction, and removal follow the repository's
[contribution policy](../../CONTRIBUTING.md).

From the repository root (Python 3.10+, PyArrow, pytest for tests):

```sh
python -m dataset.v4.run --verify          # verify the checked-in manifest
python -m dataset.v4.run                  # offline rebuild from frozen receipts and public inputs
python -m dataset.v4.run --require-release  # nonzero while an evidence/release gate fails
python -m pytest -q dataset/tests/test_v4.py
```

Use `--out PATH` to avoid rewriting the checked-in artifacts.
`--refresh-sources --out PATH` fetches fresh response bytes and writes a new
receipt, not a historical archive capture; do not overwrite a frozen release
when evaluating a source update. Decision-time and evaluation primitives are
tested on synthetic fixtures only. No point-in-time registry, live-market or
matched-control denominator, uncapped funding data, or archived/continuous L2
backfill is asserted. Prioritize the missing side-specific independent case
evidence and dual review before funding or bulk replay.

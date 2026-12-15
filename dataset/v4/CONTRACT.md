# PMIT direction contract 4.0-contract.1 (freeze 2026-12-15 UTC)

## Identities, versions and time

IDs are opaque and stable. Namespace market identity by venue: Polymarket
condition ID (lowercase) or Kalshi ticker. A market is not a real-world event.
An episode groups dependent facts/claims, sibling markets, related public shocks
and repeated evidence before counting or splitting; `case_ids` crosswalk old
case IDs and are not independent units. A source identifies one document version
or data snapshot. Claims are atomic attributed statements; distinct claims may
cite the same source. Raw identities are not inferred from funding clusters.

Each row has `known_at` as UTC Unix seconds, including unresolved assertions
and coverage flags. `known_at` is availability, not effective/event time. All
clock objects have `earliest`, `latest`, `precision` (second, minute, hour,
day or interval), `timezone_source`, `source_ids`, `verified` and `known_at`.
Missing is null and is not inferred from an outcome, last quote or price jump.
Store separately:

1. `occurred_at`: when the nonpublic fact arose.
2. `first_public_at`: first independently verified public availability of
   that fact. Use the lower bound. Day precision imposes a further 24-hour
   embargo before the lower bound. Reject unverified or outside-life intervals.
3. `first_observed_at`: first aggregator receipt; never used as first-public.
4. `allegation_published_at` and `archive_captured_at`: availability of the
   later allegation, not of the underlying fact. Archive label evidence
   requires a dated content hash and a declared admissible date bound.

Corrections are new immutable rows with `supersedes`, effective time when
known, and `known_at`. Rebuild as of a declared freeze; never backdate sight of
a correction. Legacy date strings are transcribed as claims, not promoted to
clock objects. Case-level reviews and provenance for this build use the freeze
as their review availability. Source receipt times are separate from dated
publication bounds; receipt bytes are not equivalent to historical availability.

## Ledger payload

| Table | Key and core fields |
|---|---|
| episodes | `id`, `case_ids`, first three clocks, availability |
| case_reviews | `id`, `episode_id`, disposition, cited `source_ids`, exclusion reasons, access/position notes and observed (not verified) sides, availability |
| sources | `id`, URL/path, type, licence/rights, hash scope, SHA-256 (null for unavailable), publication/capture and retrieval times, availability |
| claims | `id`, `case_id`, source link, original citation, stance, allegation clock/legacy date, availability |
| contradictions | `id`, episode and optional assertion/claim, disputed field, source, status `open/resolved/rejected`, and `supersedes`, availability. An open episode-level row blocks every assertion in that episode. |
| assertions | `id`, episode, market, entity, YES/NO side; availability; activity start, public-clock object, source evidence roles with content hashes/independence groups, and position coverage. No wildcard entity or market IDs. |
| legacy_market_reviews | Venue/market and case keys, legacy market-life/cutoff diagnostics, outcome-ordered `token_map`, proxy claim mappings/reasons, eligibility, availability. Not a live-market manifest. |
| position_coverage | Venue/market and wallet coverage receipts, observed counts vs independent counts, complete flags and reasons, availability |
| ffic_crosswalk | FFIC ID, linked case or explicit disposition, source and listed market prefixes, availability |
| verified_markets | Market ID, independent open and trade-stop bounds with provenance and availability; no rows in the initial snapshot |

Populate each assertion only after distinct source review for **side** and
**private access**. G1 uses an adjudicated court, regulator or settlement
finding. G2 requires two independently sourced accounts of access, plus an
independent on-chain wallet link or actor disclosure. Reprints, an indictment
alone, pattern scores and payout do not qualify. S1 requires a named-wallet
side allegation agreeing with reconciled pre-cutoff net exposure. S2 is a
specific unconfirmed allegation. C is an outcome-blind statistical candidate
outside the label tables. Open contradictions block all tiers. Attribution to
Kalshi or a series without public ticker/side/actor evidence stays unqualified.

## Entity holdings and market side

Canonical token movements have stable identity, chain/venue, market, ordered
event time, receipt availability, signed quantity, actor wallet, source and
economic role. Include makers and takers and reconcile CTF splits, merges,
redeems, transfers and fills so the same movement appears exactly once.
Internal transfers and equal complete sets cancel. Retain opening/ending YES
and NO holdings; window change is delta YES minus delta NO. Missing opening
balance, reconciliation gap, unknown token or ambiguity means unknown.

At hourly UTC grid time `t` over a market's independently verified tradable
life, active documented actor exposures determine the side. Unanimous
non-flat side is YES/NO; opposing actors are MIXED; all zero is FLAT; no
supported actors is NONE_KNOWN; unresolved positions are UNKNOWN. Size
weighting is sensitivity only. Settlement and eventual outcomes do not
select a cohort or populate a label.

## Evaluation and future layers

Manifest all eligible live markets independently of outcomes and volume, and
store decisions separately from later labels. Point-in-time features/registry
carry `known_at`, effective/version intervals, provenance and missingness.
Clinching a public-explained move does not establish a negative. Controls must
be live, tradable and observed at identical grid time and outside the episode.
L2 needs receipt clocks, gap and sequence information; archive samples do not
count as continuous live coverage. Funding needs uncapped wallet coverage
starting no later than first trade; linkage remains a hypothesis.

Training and testing use disjoint chronological independent episodes, purged
for overlaps, with gold held out before fitting, and silver reported
separately. Select the earliest eligible grid point and stable market ID for
the primary score. Report YES and NO episode counts even at zero; Gate 1 needs
at least 36 of each and its metric is their minimum. Do not report two-sided
performance until the evidence and prospective evaluation gates pass.
The Task A harness takes chronological binary rows with `price_yes` and its
availability, with optional `score_yes` and availability. Task B takes the
eligible live universe at each grid time, participation and optional predicted
side. Each score field has its own `<field>_known_at`; future values are rejected.

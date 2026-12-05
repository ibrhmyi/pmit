# A73: Post-freeze case discovery

**Sweep window:** 2026-11-30 through 2026-12-05, inclusive. See [A73](../../../PROTOCOL.md) and [the v2 collection protocol](../../../v2/PROTOCOL_v2.md).

**Result:** No qualifying new independent case group was verified; the case, claim and wallet CSVs contain headers only. This is a null result for the sources reached, not evidence that no new cases exist. No release table, label, hard negative or feature changed.

## Done

| Result | Reproducer and output |
|---|---|
| Shipped intake: **2** queries and **1** URL to check. The URL was CFTC release 9334-26 (rulemaking, not an allegation). Kalshi S3 had no newly matched disciplinary document. | [`run_intake.py`](run_intake.py) → [intake query log](intake_query_log.csv), [candidate](intake_candidates.csv); D09 in [source review](source_review.csv) |
| Page queue: all **46** input rows dispositioned, representing **38** distinct direct URLs. **29** rows reached the target content; **1** exposed only the index, **14** returned HTTP 403, **1** returned HTTP 410 and **1** supplied no direct URL. | [`read_queue.py`](read_queue.py) → [page reads](../../../v2/staging/v2_1/page_reads_v21.csv); [`compile_outputs.py`](compile_outputs.py) → [summary](summary.json) |
| Public sweep: **46** query attempts logged including intake, follow-ups and incomplete channels; **18** have no usable hit count. **4** screened leads were excluded, **1** remains pending, **0** included. | [`compile_outputs.py`](compile_outputs.py) → [query log](query_log.csv), [screening](../../../v2/staging/v2_1/screening_v21.csv), [summary](summary.json) |
| New independent case groups: **0** with all groups considered; **0** after excluding `bubblemaps-military-cluster` and `zachxbt-axiom-2026-02`. Staged cases, claims and wallets: **0** each. | [`compile_outputs.py`](compile_outputs.py) → [cases](../../../v2/staging/v2_1/cases_v21.csv), [claims](../../../v2/staging/v2_1/claims_v21.csv), [wallets](../../../v2/staging/v2_1/wallets_v21.csv), [summary](summary.json) |

The most relevant findings were a freeze-day evidentiary filing in an existing prosecution and a fresh analyst write-up about a pre-existing Polymarket proxy. The filing did not allege that its newly discussed counterparties traded on inside information. The write-up supplied only truncated addresses for the other accounts and did not show that the proposed second account filled the case market. An analyst post did publish a complete address, but described successful directional BTC bets without alleging privileged knowledge or outcome control. See D04, D01 and D02 in [source review](source_review.csv). Staged source allegations are never findings of guilt.

## Not done and limitations

- CourtListener public search was denied, and PACER requires an account. Public RECAP filings were reviewed where reachable; that does not represent a complete docket sweep.
- The Polymarket newsroom and Kalshi regulatory/market-integrity pages were blocked or rate-limited. Public Polymarket integrity/transparency sources and the public Kalshi S3 index were checked instead. The settlement notice found in the web index was pre-freeze.
- Public X profile views exposed limited posts, not date-bounded timelines. The analyst web search, public posts and site indexes do not cover unindexed, login-gated or deleted threads.
- Queued pages with access failures, missing content or no URL were not counted as reads. Historical pages were not promoted to post-freeze cases. The reserve was exhausted with a blocked tail query, so the stopping rule was **not verified**.
- No independent reviewer ran: this session did not have a child-session creation tool. The local audit checked queue provenance, staging headers, screening dates and the repository's withheld-name hashes.

Source/query details are in [`query_log.csv`](query_log.csv), [`source_review.csv`](source_review.csv) and [the queue ledger](../../../v2/staging/v2_1/page_reads_v21.csv). [`DECISIONS.md`](DECISIONS.md) records the conservative calls.

## Reproduce

From the repository root, with `requests`, `beautifulsoup4` and `pypdf` available:

```sh
python -B dataset/build/v2_1/c_cases/compile_outputs.py
python -B dataset/build/v2_1/c_cases/read_queue.py --apply-review
```

The recorded observations and manual review decisions are the reproducible snapshot. To run a new live check, use `run_intake.py`, `read_queue.py` (without `--apply-review`), and `sweep_direct.py`; these may change the observation timestamps or availability. Replay the [query matrix](sweep_queries.csv) in a public web search and update the web/index observation CSVs and reviewed decisions before recompiling. Query strings and dates are fixed for this sweep; a later window needs a new matrix. Source URLs with personal names are not copied into the new ledger: a queue row is traceable to the original input by row number and URL SHA-256, and individually withheld web hits are identified by digest.

## Verification

`PMITC_RELEASE=/path/to/full/release python -B -m pytest -q -p no:cacheprovider dataset/tests` reported `148 passed in 40.74s`. The local fixture used the checkout's release and its missing Parquet files from Hugging Face, outside the checkout. This run used the available Python 3.10 rather than the documented Python 3.13.

The external Vercel preview check also failed on the unchanged base commit. No deployment or CI configuration was changed in this staging-only branch.

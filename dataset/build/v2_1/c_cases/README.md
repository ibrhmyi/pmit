# A73: Post-freeze case discovery

**Sweep window:** 2026-11-30 through 2026-12-05, inclusive. See [A73](../../../PROTOCOL.md) and [the v2 collection protocol](../../../v2/PROTOCOL_v2.md).

**Result:** No new independent case group was verified. One Nominis claim adds funding times to an existing case; no cases or wallets were staged. This is a null result for new groups in the sources reached, not evidence that no new cases exist. No release table, label, hard negative or feature changed.

## Done

| Result | Reproducer and output |
|---|---|
| Shipped intake: **2** queries and **1** URL to check, CFTC release 9334-26 (rulemaking, not an allegation). The Kalshi count of 73 is the intake listing/date-filter count, not 73 A73 reads. | [`run_intake.py`](run_intake.py) → [intake query log](intake_query_log.csv), [candidate](intake_candidates.csv); D09 in [source review](source_review.csv) |
| Page queue: **46** rows, **38** distinct direct URLs, **30** resolved reads (including the row 40 alternative), **14** original HTTP 403s, **1** HTTP 410 and **1** grouped lead with no direct URL. | [`read_queue.py`](read_queue.py) → [page reads](../../../v2/staging/v2_1/page_reads_v21.csv); [`compile_outputs.py`](compile_outputs.py) → [summary](summary.json) |
| A73 public sweep and verification: **88** log entries (weekly intake separate), **26** without a usable hit count; **1** inclusion, **4** exclusions, **1** pending page read. Repeats stay in gross hits but get no new-URL or screening credit. | [`compile_outputs.py`](compile_outputs.py) → [query log](query_log.csv), [screening](../../../v2/staging/v2_1/screening_v21.csv), [summary](summary.json) |
| New independent groups: **0** overall, excluding either dominant group separately, or excluding both (`bubblemaps-military-cluster` and `zachxbt-axiom-2026-02`). Staged: **0** cases, **1** claim, **0** wallets. | [`compile_outputs.py`](compile_outputs.py) → [cases](../../../v2/staging/v2_1/cases_v21.csv), [claims](../../../v2/staging/v2_1/claims_v21.csv), [wallets](../../../v2/staging/v2_1/wallets_v21.csv), [summary](summary.json) |

D01 is an `INC_EXISTING_NEW_INFO` claim on the existing A37 group: the June 11 funding times are new, not the proxy already recorded by CL0016. No truncated address was reconstructed or staged. D04 describes counterparties in an existing docket, not new insider allegations; exhibit 76-1 returned HTTP 404 (H03). The December 1 TV4 piece adds a platform non-comment to TV4's November 28 reporting (H05/J11). Row 40 is verified against CFTC 9289-26 and order 26-06 (H01/H02); the August settlement was not staged. Row 22 still has no direct URL; H21 traces it to the nine released run-5 claim IDs CL0098–CL0106. See [source review](source_review.csv) and [queue follow-up review](queue_followup_review.csv). Staged source allegations are not findings of guilt.

## Not done and limitations

- CourtListener public search was denied, and PACER requires an account. Public RECAP filings were reviewed where reachable; that does not represent a complete docket sweep.
- The Polymarket newsroom and December 4 newsletter returned HTTP 403. Kalshi Notice Search returned HTTP 429; the S3 listing and indexed pre-freeze notice are not a complete notice archive.
- X profile views and dated public searches exposed highlights or shells, not complete timelines. Indexed local-language results and public docket documents do not cover unindexed or gated sources.
- Original queue rows 1, 5, 8, 10–12, 19, 23, 26, 30, 34–36 and 42 are still HTTP 403; row 13 is HTTP 410. Related public alternatives and the gaps they leave are listed in [queue follow-up review](queue_followup_review.csv). No complete primary alternative was verified for rows 8, 19 or 23.
- The rule was **not met**: required core channels stayed incomplete. Reserve searches were run as supplementary checks; incomplete core coverage cannot establish saturation.
- The initial matrix was committed after C01 ran. Later matrices were committed before their requests. The initial attempts predate response-digest capture; the follow-up digests describe new attempts, not proof of the original bytes. Rows 25 and 45 returned HTTP 200 with no substantive text and were separately read via the page reader.

Source/query details are in [`query_log.csv`](query_log.csv), [`source_review.csv`](source_review.csv) and [the queue ledger](../../../v2/staging/v2_1/page_reads_v21.csv). [`DECISIONS.md`](DECISIONS.md) records the conservative calls.

## Reproduce

From the repository root, install [pinned dependencies](requirements.txt) and replay the recorded observations:

```sh
python -B dataset/build/v2_1/c_cases/read_queue.py --apply-review
python -B dataset/build/v2_1/c_cases/compile_outputs.py
```

Replay regenerates staging and the summary from the saved observations; it does not re-read live pages. The immutable [initial queue](page_reads_original.csv), [HTTP retry snapshot](review_http.csv), [derived HTTP retry snapshot](review_additional_http.csv) and [page-reader attempts](page_reader_attempts.csv) distinguish HTTP bodies from the separately rendered reader output. For a fresh check, run `fetch_followups.py <unused-stem>` (add `--additional` for the J targets), `read_queue.py --snapshot <unused-stem>`, or `sweep_direct.py <unused-stem>`. Run `run_intake.py` in a disposable checkout to preserve the saved intake snapshot.

The initial and follow-up matrices are [sweep_queries.csv](sweep_queries.csv) and [followup_queries.csv](followup_queries.csv). The follow-up index used Devin `web_search` with up to 10 results per query, retaining [counts and digests](review_search_observed.csv) and [ranked URL digests](review_search_hits.csv); separate reads used Devin `web_get_contents` or direct HTTP. The search index and page-reader rendering are provider-dependent; fresh searches will not necessarily reproduce their results. Use the recorded inputs for deterministic replay.

## Verification

See [dataset test log and fixture provenance](dataset_tests.log).

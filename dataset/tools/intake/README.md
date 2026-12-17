# Weekly post-freeze intake (PMITC v2.0)

The v2.0 collection froze on **2026-11-30** (`origin/claude/pmitc-v2-merge` @ `f741311`). Anything first seen with a claim date after the freeze goes here, not into the release, until a later versioned build takes it in under a dated PROTOCOL amendment.

| file | what it holds |
|---|---|
| `weekly_intake.py` | runs the fixed weekly queries, validates intake and staging CSVs |
| `staging/` | automation-owned pending candidates, optional model proposals, and query logs; never a release input |
| `intake_after_freeze.csv` | one row per item: `first_seen_utc, url, claim_date, venue, summary, query_id, decision, reason_code, screened_utc, notes` |
| `intake_query_log.csv` | one row per query run, in the PROTOCOL_v2 logged-query format: `utc, query_id, source, query, n_hits, n_screened, n_included, n_excluded, notes, phase` (`phase = intake_weekly`) |

**Rules (PROTOCOL_v2.md sections 4-7).** Discovery reads only public, unauthenticated listings. New items enter as `decision = pending_screen`. A human reads the page (a snippet is screening only) and applies the protocol's inclusion or exclusion reason codes before an item can enter a later build. No personal names in data fields (source URLs as published); no identity work; every claim is attributed to its source. A blocked or failed host is logged as a failed query.

**Weekly queries.** `W01` Kalshi public-docs bucket (`regulatory/`, the source of the KDA/KE disciplinary notices): keys modified after the freeze that name a disciplinary file. `W02` CFTC general press-release RSS: items after the freeze matching the PROTOCOL_v2 C01 terms. Add a query only by a dated note in PROTOCOL.md.

```bash
python3 dataset/tools/intake/weekly_intake.py --offline   # validate the files, print the query plan (no network)
python3 dataset/tools/intake/weekly_intake.py --validate  # validate only (no network or writes)
python3 dataset/tools/intake/weekly_intake.py --dry-run   # preview opaque refs, write nothing
python3 dataset/tools/intake/weekly_intake.py --stage dataset/tools/intake/staging
```

Dry-run test (2026-12-02, this build environment): W01 listed 6,244 keys, 59 modified after the freeze, 0 naming a disciplinary file; W02 read 10 RSS items, 0 matching after the freeze; 0 new items; the validator rejects an `include` row without an `INC_*` code and a pre-freeze claim date.

The weekly Action validates on PRs and runs live only on the default branch. If there are new pending rows, it appends them to the existing automation review PR or opens one if needed, provided repository settings allow GitHub Actions to create pull requests. Query logs are available as Actions artifacts even with no new rows. Staging is here, not in the frozen `dataset/v2/staging` tree.

Without an LLM configured, the Action only searches and stages for humans. Optional extraction requires the `LLM_API_KEY` repository secret, the `LLM_API_URL` and `LLM_MODEL` repository variables, and a trusted HTTPS endpoint implementing chat completions. The adapter replaces source tokens outside a fixed conduct vocabulary before the call. This can remove useful context; the provider may abstain. A proposal saves a role-level paraphrase and a source digest, not raw source text or provider output, and remains `pending_review`. Install the workflow's pinned `pypdf` version for text-bearing PDF sources. No key is needed for the validator or tests.

W03, the keyless SEC press-release RSS feed, is not preregistered and is disabled in weekly and write-capable runs. It is available only for an explicit no-write exploration (`--dry-run --exploratory-sec`). The prior [exploratory screen](exploratory_sec_query_log.csv) is not a staging input.

The staged `url` column carries numeric CFTC press-release permalinks or a `kalshi-source:` digest. To locate a Kalshi document, privately match the digest to the SHA-256 of its full URL from the public regulatory listing. The extraction step uses the lookup from the current run only; it does not publish that lookup.

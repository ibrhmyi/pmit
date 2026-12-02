# Weekly post-freeze intake (PMITC v2.0)

The v2.0 collection froze on **2026-11-30** (`origin/claude/pmitc-v2-merge` @ `f741311`). Anything first seen with a claim date after the freeze goes here, not into the release, until a later versioned build takes it in under a dated PROTOCOL amendment.

| file | what it holds |
|---|---|
| `weekly_intake.py` | runs the fixed weekly queries, appends new items, validates both CSVs |
| `intake_after_freeze.csv` | one row per item: `first_seen_utc, url, claim_date, venue, summary, query_id, decision, reason_code, screened_utc, notes` |
| `intake_query_log.csv` | one row per query run, in the PROTOCOL_v2 logged-query format: `utc, query_id, source, query, n_hits, n_screened, n_included, n_excluded, notes, phase` (`phase = intake_weekly`) |

**Rules (PROTOCOL_v2.md sections 4-7).** Zero tokens: only public, unauthenticated listings are read; no API key is used, asked for or stored; nothing is uploaded. New items enter as `decision = pending_screen`. Screening reads the page (a snippet is screening only) and sets `decision = include` with an `INC_*` code (`INC_OFFICIAL`, `INC_PLATFORM`, `INC_ONCHAIN_TX`, `INC_PATTERN`, `INC_CLEARED`, `INC_MANIPULATION`, `INC_BETTING_EXCHANGE`, `INC_AGGREGATE`, `INC_EXISTING_NEW_INFO`) or `decision = exclude` with an exclusion code (`SPORTS_BETTING`, `NO_PREDICTION_MARKET`, `NOT_INSIDER_CONDUCT`, `KNOWN_V1_NO_NEW_INFO`, `DUPLICATE_A`, `OUT_OF_WINDOW`, `AFTER_FREEZE`, `ANONYMOUS`, `AUTOMATED_ALERT`, `PAID_PROMO`, `RETRACTED`, `OPINION_ONLY`, `LAW_FIRM_SECONDARY`, `HYPOTHETICAL`). No personal names in any field; no identity work; every label is an allegation by the named source. A blocked or failed host is logged as a failed query, never skipped silently.

**Weekly queries.** `W01` Kalshi public-docs bucket (`regulatory/`, the source of the KDA/KE disciplinary notices): keys modified after the freeze that name a disciplinary file. `W02` CFTC general press-release RSS: items after the freeze matching the PROTOCOL_v2 C01 terms. Add a query only by a dated note in PROTOCOL.md.

```bash
python3 dataset/tools/intake/weekly_intake.py --offline   # validate the files, print the query plan (no network)
python3 dataset/tools/intake/weekly_intake.py --dry-run   # run the queries, write nothing
python3 dataset/tools/intake/weekly_intake.py             # run and append
```

Dry-run test (2026-12-02, this build environment): W01 listed 6,244 keys, 59 modified after the freeze, 0 naming a disciplinary file; W02 read 10 RSS items, 0 matching after the freeze; 0 new items; the validator rejects an `include` row without an `INC_*` code and a pre-freeze claim date.

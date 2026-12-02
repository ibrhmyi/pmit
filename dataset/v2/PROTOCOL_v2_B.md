# PMITC v2.0 search protocol addendum (searcher B)

Version 2.0-B, written and committed 2026-11-30 before the first search query of Searcher B's sweep.

## 1. Blindness and branch isolation

- Branch `claude/pmitc-v2-search-b` was branched directly from Searcher A's pre-registration commit `b31405909972e1a3465cd3be7fde4dd2b8d761ec` (containing `PROTOCOL_v2.md` and `search/queries_v2.csv`, before any search query ran).
- Searcher B does **not** fetch or read `origin/claude/pmitc-v2-search` after `b314059`, and never reads `search/access_test.csv` or any `*_A.*` file.
- Searcher B writes exclusively under `dataset/v2/` using `*_B.*` filenames (`search/access_test_B.csv`, `search/needs_page_read_B.csv`, `search/intake_after_freeze_B.csv`, `search/log_B.csv`, `search/screen_B.csv`, `search/queries_B_extra.csv`, `search/log_B_extra.csv`, `search/screen_B_extra.csv`, `search/report_B.md`, and `staging/*_B.csv`) so there is zero file overlap with Searcher A.
- All definitions, unit rules, conduct categories, venue tiers, window (`2020-01-01` to `2026-11-30`), reading/grading rules, inclusion/exclusion codes (with `DUPLICATE_B` for within-run syndicated copies), naming/ethics rules, and stopping rule in `dataset/v2/PROTOCOL_v2.md` and `dataset/PROTOCOL.md` govern Searcher B unchanged. Claim IDs take prefix `B-CL0001...` and new case keys take prefix `b-...`.

## 2. Two-phase sweep design (owner instruction)

1. **Phase 1 — Fixed matrix sweep (`queries_v2.csv`):** Searcher B executes the exact pre-registered matrix in `dataset/v2/search/queries_v2.csv` in `order`, logging every query (misses included) in `dataset/v2/search/log_B.csv` and every screened URL in `dataset/v2/search/screen_B.csv`.
2. **Candidate missing queries (`queries_B_extra.csv`):** While running Phase 1, any query Searcher B identifies as missing from `queries_v2.csv` is recorded in `dataset/v2/search/queries_B_extra.csv` (with a one-line `why_missing` rationale) and is **not** executed during Phase 1.
3. **Phase 2 — Extra-queries sweep (`log_B_extra.csv`, `screen_B_extra.csv`):** Only after Phase 1 is finished and logged, Searcher B executes `queries_B_extra.csv` as a separate, labelled phase (`discovery_phase = extra`), logged in `dataset/v2/search/log_B_extra.csv` and `dataset/v2/search/screen_B_extra.csv`.
4. **Separate reporting:** `dataset/v2/search/report_B.md` reports Phase 1 (fixed matrix) results and Phase 2 (extra queries) results separately, as well as combined totals.

## 3. Searcher B environment (from `search/access_test_B.csv`, recorded before the first search)

Tested via plain `curl` (`curl_default`, no bot-protection, paywall, DNS, or login workarounds):
- **Open (`opens = yes`):** `cftc.gov` press releases and enforcement pages (including release `9276-26`), `justice.gov/opa/pr/...` press releases, `kalshi-public-docs.s3.amazonaws.com` regulatory S3 bucket listings and PDFs, `nfa.futures.org`, `api.github.com`, and `huggingface.co` dataset API.
- **Blocked / gated (`opens = no`, not bypassed):**
  - `justice.gov/usao-sdny/...` triggered an Akamai `bm-verify` meta-refresh bot challenge on rapid consecutive fetch; pages returning `bm-verify` are treated as unread (`pending_official_read` / `pending_page_read`).
  - `courtlistener.com` returned HTTP 403 (`cloudfront_403_block`); RECAP API returned HTTP 401/403 requiring authentication (no API tokens are used).
  - `news.kalshi.com` and `theblock.co` returned HTTP 403 (`cloudflare_bot_challenge`, `"Just a moment..."`).
  - `x.com` returned HTTP 200 login/JS shell (`Post Log in Sign up`) with only a truncated `~260`-character `og:description` meta preview; treated as `opens = no` (`pending_page_read` unless quoted in a readable press/analyst page).
  - `sec.gov` returned HTTP 403 (`Request Rate Threshold Exceeded` on default `curl` User-Agent).
  - `polymarket.com`, `docs.polymarket.com`, and `gamma-api.polymarket.com` failed DNS resolution (`Could not resolve host`) on this network and are not bypassed.
- `web_search` queries run through the native web search tool (`search_web`), whose titles/snippets/summaries are treated strictly as **screening only**; any URL whose full text cannot be opened directly via plain HTTP stays `read_level = snippet`, `status = pending_page_read` (grade capped at `E6`, provisional grade in `grade_if_confirmed`), and is listed in `search/needs_page_read_B.csv`.

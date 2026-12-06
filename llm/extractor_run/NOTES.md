# Extractor Run Notes

- **Model / family (as understood)**: Devin (Cognition AI), independent non-Anthropic model family (session brief header: `Gemini 4 Neon`, Google Gemini family).
- **Extractor-reported isolation and counts:** The extractor reports reading only the brief and its input bundles, not opening the keys or other repository content, and not bypassing access restrictions. The original workspace contained the keys, so this is not independently verified. Fetch details, counts and method descriptions below are extractor-reported observations from the original run.

## Blind Kits (`answers_v15.csv` and `answers_v2.csv`)

- **v15 (`llm/second_opinion/answers_v15.csv`)**: 54/54 rows completed.
  - Status breakdown: 41 `read`, 8 `blocked` (HTTP 403 on The Block, Benzinga, The Defiant, BeInCrypto; paywalls on The Daily Beast and Tampa Bay Times), 1 `unavailable` (HTTP 404 on AOL), 4 `ambiguous` (single `claim` rows pointing to multi-case repositories/overviews: `V15-C01`, `V15-C05`, `V15-C16`, `V15-C17`, where no single claim could be isolated).
  - For repeated `claim_position` URLs (`V15-P01..P32`), reused source-only answers or listed explicitly stated alternatives separated by semicolons without inferring item-to-contract ordering.
  - Conservative choices: assigned `E5` where articles cited analytics firms (Bubblemaps, Lookonchain, Dune) without printing wallet addresses or transaction-level details; assigned `E4` only where transaction-level detail/sequences or primary on-chain trade analysis were directly read (`V15-P34` ACDC report, `V15-P36` World Today News printing `0xec1f...d325` timestamped trades). For `V15-P08..P16` (Wikipedia multi-case page), used conservative `E5` across the mixed cited sources and noted the underlying E1–E5 range in `checker_notes`.
  - No personal names of alleged actors or individuals appear in any output field.

- **v2 (`llm/second_opinion/answers_v2.csv`)**: 40/40 rows completed.
  - Status breakdown: 27 `read`, 1 `unavailable` (HTTP 404 on Decrypt `V2-C35`), 12 `ambiguous` (multi-case documents repeated across multiple `v2_claim` rows where individual claims could not be isolated: `NEW_LEADS.md` across 4 rows, Inca Digital PDF across 5 rows, `POLYMARKET-HOME-OF-THE-INSIDERS` README across 3 rows).
  - Strictly enforced v2 official-grade rule: `E1`–`E3` assigned ONLY when the official regulatory/enforcement document itself was directly read (UK Gambling Commission releases, Kalshi disciplinary/settlement notices, CFTC Enforcement Advisory). All press reports of investigations, arrests, or sanctions were capped at `E5` (or `E4` for Public Citizen's timestamped trade breakdown).
  - Conservative choice on `KDA20260003` (`V2-C13`, `V2-C26`): titled "Notice of Disciplinary Action" (unsettled, though penalty issued by Kalshi Compliance Department) — graded conservatively as `E2` (while settled "Notice of Settlement of Disciplinary Action" PDFs were graded `E1`).
  - Conservative choice on `V2-C25` (`ESCFent/InsiderTradingTracker`): omitted the printed handle from `wallet_as_printed` because it appears to be a personal name.
  - Conservative choice on `V2-C28` (ACDC Aug 2026 PDF): body paragraphs were vector-outlined in the PDF so only cover/headings/summary counts were text-extractable; graded conservatively as `E5`.

## Who Could Know Early (`llm/know_early/answers.csv`)

- **Completed**: 9,560/9,560 rows completed in input order, using the exact schema specified in `llm/EXTRACTOR_BRIEF.md` (`input_id,tag,basis`).
- **Tag distribution**:
  - `none`: 6,393 (open-market crypto/financial prices and metrics, weather/natural hazards, competitive sports and live viewer-voted contests, public elections and primaries, battlefield territorial control, live technical flight tests, public-health case counts)
  - `small group`: 2,624 (military operations/diplomatic deals, corporate product launches/earnings/approvals/roster moves, pre-recorded or rehearsed media/shows, executive nominations/appointments, awards/compiled rankings, arrests/charges/court rulings/document releases, government policy/macro releases)
  - `single person`: 393 (unilateral personal social-media posting/actions, individual pardons, personal resignations/drop-outs, individual event attendance, live spoken remarks by a single speaker)
  - `crowd`: 5 (widely known physical fact and staged multi-hundred-participant public stunt)
  - blank (`""`): 145 (137 rows with blank/withheld public text plus 8 truncated or opaque slugs)
- **Conservative choices**:
  - Used the specified answer header and reports using market-creation text without market histories, outcomes, or hindsight. The original bundle was not cutoff-filtered; use the rebuilt table for cutoff-gated results.
  - Abstained (blank tag) on all blank/withheld inputs and opaque/truncated slugs rather than guessing `none`.
  - Distinguished pre-recorded/scripted media and compiled rankings (`small group`) from live public metrics, viewer counts, chart/album sales, and live sports/viewer-voted competitions (`none`).
  - Distinguished planned military strikes/ceasefires/withdrawals (`small group`) from active-combat territorial capture (`none`).
  - No personal names, outcomes, allegations, or claim evidence appear in any `basis` string.

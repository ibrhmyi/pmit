# Workstream 4: LLM intake and second opinion

## Done

- **Model agreement.** [The scorer](score_model_agreement.py) reads the Gemini 4 Neon [byte-verifiable, not independently blind freeze](README.md) before loading either key, and exports [agreement and denominators](second_opinion/agreement.json), [source-read coverage](second_opinion/read_coverage.csv), and the [disagreement and exclusion queue](second_opinion/disagreements.csv). The [extractor notes](extractor_run/NOTES.md) are self-reported. [The bundle builder](build_extractor_inputs.py) publishes opaque source IDs in [v1.5](second_opinion/inputs/v15.csv) and [v2](second_opinion/inputs/v2.csv) rather than source URLs, and omits verbatim market text.
- **Live weekly intake, 2026-12-05.** [The intake script](../dataset/tools/intake/weekly_intake.py) searched two live sources. W01 listed 6,258 Kalshi keys (73 modified after the freeze; none matched the disciplinary filter). W02 read 10 CFTC RSS items and staged one candidate dated December 4. The [query log](../dataset/tools/intake/staging/query_log.csv), [pending row](../dataset/tools/intake/staging/pending.csv), and [empty proposal table](../dataset/tools/intake/staging/claim_proposals.csv) record the result. No model key was configured and no candidate was approved. No independent case count is available for an unscreened candidate, so the two-group sensitivity exclusion does not apply to this run.
- **Live rerun, 2026-12-06.** Kalshi returned the same 6,258 keys; the same CFTC candidate was deduplicated from 10 feed items in the [weekly query log](../dataset/tools/intake/staging/query_log.csv). Separately, an [exploratory, unregistered SEC screen](../dataset/tools/intake/exploratory_sec_query_log.csv) listed 25 releases with no matching candidate. SEC is disabled in scheduled and write-capable runs pending preregistration; no SEC rows are in staging.
- **Scheduled intake.** [The new workflow](../.github/workflows/weekly-intake.yml) separates verification, pinned dependency download, extraction, and publish. Checkout does not persist credentials; only the default-branch publish job has write permissions, and only the extraction step receives the provider secret. [The staging adapter](../dataset/tools/intake/staged_extraction.py) redacts source text with a fixed vocabulary before sending it to the provider. Kalshi URLs are represented by opaque references in automatic staging.
- **Human check.** [The market script](prepare_know_early.py) reapplied seed 192 to cutoff-eligible markets, replacing 9 entries in the [200-row sample](know_early/human_sample.csv), as recorded in [coverage.json](know_early/coverage.json). The replacement uses time eligibility and opaque IDs, not model tags.

### Per-field model agreement

Percentages are means of within-group agreement rates. [Case grouping](reporting.py) merges benchmark groups transitively if they share a venue-qualified market ID. The `n` in each cell counts those connected components with a comparable value for the field. Blocked, unavailable or ambiguous rows, fields blank in both answers, and explicit exclusions are not scored. “Without named groups” excludes the components containing `bubblemaps-military-cluster` and `zachxbt-axiom-2026-02`. Raw numerators, denominators and exclusion counts are in [agreement.json](second_opinion/agreement.json).

| Field | v1.5 all | v1.5 without named groups | v2 all | v2 without named groups |
|---|---:|---:|---:|---:|
| Grade | 69.7% (n=8) | 71.4% (n=7) | 92.5% (n=20) | 92.5% (n=20) |
| Platform | 84.1% (n=8) | 85.7% (n=7) | 70.0% (n=20) | 70.0% (n=20) |
| Event date (compatible precision) | 100.0% (n=8) | 100.0% (n=7) | 86.7% (n=15) | 86.7% (n=15) |
| Market event (text heuristic) | 37.1% (n=8) | 28.6% (n=7) | 65.0% (n=20) | 65.0% (n=20) |
| Exact contract | 0/9 rows (n=1) | — (n=0) | 1/1 row (n=1) | 1/1 row (n=1) |
| Side | 68.8% (n=7) | 66.7% (n=6) | 66.7% (n=3) | 66.7% (n=3) |
| USD stake | — (n=0) | — (n=0) | — (n=0) | — (n=0) |
| Wallet as printed | 26.2% (n=5) | 25.0% (n=4) | — (n=0) | — (n=0) |
| Stance | — | — | 55.0% (n=20) | 55.0% (n=20) |

The v1.5 kit has 54 rows in 15 components, including 41 read rows across 8 components; after exclusions, 8 read rows across 7 of 14 components. The v2 kit has 40 rows in 28 components, including 27 read rows across 20 components, unchanged by exclusions. The [review CSV](second_opinion/disagreements.csv) retains mismatches and exclusions, with a blank human-adjudication column.

#### What the critique found

- **Market event:** The old v2 10.0% (2/27 rows) largely measured reference formatting. Keys combine event descriptions and case narratives; answers are terse, often role-redacted, and sometimes list several markets. The revised comparison normalizes aliases and discounts editorial context, reaching 65.0% (19/27). `V2-C06` and `V2-C17` illustrate appointment wording and an airport alias. `V2-C04` and `V2-C08` are different targets, not normalization misses. This is thematic agreement, not a validated equivalence score.
- **Side:** 16.7% previously penalized eight one-sided reports (seven extractor-only, one key-only). Among the three paired answers, two agree (66.7%). The remaining row has a named outcome against “Yes; Unspecified”; the reference has multiple contracts, so inferring a common outcome is not justified.
- **Wallet:** The former 0.0% reflects two extractor-only and three reference-only rows, not five conflicting wallets. None has both values, so there is no v2 score. No prefix matcher or inferred linkage can fix missing evidence.
- **Date:** v2 still has the same 19 compatible matches. Four dates were extractor-only and one key year conflicted with the year printed in its own market title. Removing these from the denominator raises 65.8% to 86.7%; the remaining two paired discrepancies involve different target events or temporal scope. A year or range that overlaps is compatible, not an exact-date match.
- **Paraphrase:** The 3.3–14.3% headline measured shared vocabulary and penalized role-level rewriting, not factual agreement. Removed from automatic scoring; all nonblank paraphrases now go to the review queue.
- **Exact contract:** The earlier v1.5 10.2% was title similarity, not contract identity. Requiring explicit deadline language on both sides moves six v1.5 rows from disagreements to exclusions: the answer gave an event date, not a conflicting contract deadline. v1.5 now has 0/9 exact-contract matches (n=1), with 32 unidentifiable; all 8 rows after exclusions are unidentifiable. In v2, matching an ordered, date-specific proposition against a single identified market recovers one match (`V2-C27`); the other 26 are still unidentifiable. One matched contract is not a meaningful rate.
- **Stake:** [Agreement JSON](second_opinion/agreement.json) breaks down both sides. Of 41 v1.5 read rows, the extractor supplied 29 mixed fields, 10 apparent non-stakes and 2 blanks; the key supplied 15 apparent non-stakes, 12 unverified amounts and 14 blanks. Of 27 v2 read rows, the extractor supplied 1 apparent stake, 2 mixed fields, 9 apparent non-stakes, 4 unverified amounts and 11 blanks; the key supplied 4 apparent non-stakes, 13 unverified amounts and 10 blanks. No row has one explicitly attributable stake on both sides. Amount exclusions remain 40 v1.5 (7 after exclusion) and 19 v2 (unchanged). This rule is conservative; it is not proof that the documents never mention stakes.

For v2 side, wallet and date, fewer than ten disagreements existed before the critique (9, 5 and 7); the review also checked read rows with paired or blank fields to distinguish coverage from formatting.

### Who could know early: category-level heuristic

[The market script](prepare_know_early.py) published the [category-level heuristic table](know_early/tags.csv) and [coverage report](know_early/coverage.json) from the answers frozen at `b9a152d10673f3540aadbd1c710da156ce8677a3`. The extractor's [notes](extractor_run/NOTES.md) describe classification of pre-news titles or slugs by event category. The `template_basis` column flags nonblank basis text shared by multiple rows in the full table, including repeated abstention reasons.

| Scope | Independent case groups | Market rows | None | Crowd | Small group | Single person | Abstained | Human-check sample |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| All | 57 | 9,560 | 6,180 | 5 | 2,502 | 362 | 511 | 200 markets in 27 groups; 197/200 (98.5%) tagged by template |
| Without named groups | 55 | 7,912 | 5,247 | 5 | 1,869 | 356 | 435 | 156 markets in 25 groups; 153/156 (98.1%) tagged by template |

The [market index builder](build_extractor_inputs.py) uses per-market news cutoff, control reference cutoff, or case event/claim timing for Kalshi where no market-level cutoff exists. Shared IDs use the earliest known applicable cutoff. The table builder suppresses frozen tags and basis text when opening is missing or not strictly before a known cutoff. This removes 366 frozen tags (354 at/after cutoff, 12 unknown cutoff, none unknown creation); after exclusions it removes 292 (280 at/after cutoff, 12 unknown cutoff, none unknown creation). [Coverage](know_early/coverage.json) backs the counts and case-group-weighted shares. The sensitivity sample filters the rebuilt sample without resampling.

### Market-specific Gemini pilot

Gemini 4 Neon completed the [stratified pilot](prepare_retag_pilot.py), separate from the seeded human-check sample. The [frozen answers](know_early/retag_answers.csv) contain exactly the 200 manifest markets. The [pilot scorer](score_retag_pilot.py) verified the header, allowed tags, nonblank bases, withheld-name hashes (zero hits), and that each market opened before its known cutoff. Reviewing capitalized terms found no personal names; these checks do not prove that every name was caught or that the private wording was correct. There are 200 distinct bases even after case and punctuation normalization, but three near-duplicate pairs involving six rows (ordered word-token similarity ≥ 0.80). For example, two bases describe the same selection mechanism and differ mainly by the host city.

| Scope | Markets | Paired matches | Case-group mean agreement | Template → pilot counts (none / crowd / small group / single person / abstained) |
|---|---:|---:|---:|---|
| All | 200 | 190/198 (96.0%) | 96.0% (n=49) | 93 / 0 / 97 / 10 / 0 → 87 / 0 / 98 / 13 / 2 |
| Without named groups | 192 | 182/190 (95.8%) | 95.9% (n=47) | 90 / 0 / 92 / 10 / 0 → 84 / 0 / 93 / 13 / 2 |

In both scopes, eight paired tags differ and the pilot abstains on two markets the template tagged. Abstentions are shown in the distribution, not counted as agreement or disagreement. See the [JSON](know_early/retag_pilot.json) for denominators and the answer digest and the [comparison sheet](know_early/retag_human_review.csv) for all 200 pairs and blank adjudications. To reproduce, fetch `devin/pmit-llm-retag` from origin and run `python llm/score_retag_pilot.py`. A human should assess the privately prepared wording before seeing the paired answers; see the [child brief](know_early/RETAG_BRIEF.md).

## Not done

- Human checks have not been performed, and no release data, claim, label, news time or feature was changed.
- No human has adjudicated the Gemini pilot, and it has not replaced any full-table tag. Keep the full table a category-level heuristic pending human review.
- The scheduled write path has not opened a live GitHub intake PR. The real discovery run was local; the branch run intentionally verifies without opening a staging PR. GitHub must allow Actions to create PRs for the default-branch publishing job. No live provider-key extraction was possible; that path uses a mocked response in [the intake tests](../dataset/tools/intake/test_weekly_intake.py).

## Limitations

- The two weekly discovery feeds are a narrow, rolling official-source sample, not a comprehensive search. A feed match is not a verified allegation; the CFTC candidate still needs human screening. An S3 modification date only indicates a listing update, not verified publication. The exploratory SEC general feed is not a substitute for a litigation docket search.
- Gemini 4 Neon is a different family from the documented Anthropic Claude extraction. Exact original model provenance is not recorded for all later rows. The freeze verifies bytes, not blindness: the original key files were accessible, and non-use is extractor-reported. See [decisions](DECISIONS.md).
- The [blind scorer](score_model_agreement.py) uses heuristic kit comparisons, including amount tolerance, compatible date precision, and text token overlap. Missing/ambiguous pages, multi-market sources, redacted names, and alternate wording can all lower comparability. The agreement rates do not measure extraction accuracy; neither answer set is ground truth.
- The [tag table](know_early/tags.csv) is a category-level heuristic, not an individualized market assessment. [Coverage](know_early/coverage.json) records 34 distinct basis texts and 9,557 rows reusing a basis in the freeze; after the cutoff gate, those counts are 33 and 9,190 (33 and 7,616 in the sensitivity view). This is consistent with bulk template use; it does not establish whether the extractor ran a keyword script. Abstention differs from `none`. Neither set of tags is a release label, feature, or ground truth.
- The retag pilot is per-market model output, not an accuracy or prevalence estimate. Agreement with templates and distinct wording do not establish that the bases are grounded in the market text or correctly explain who could know early. Neither comparison returned a `crowd` tag in the pilot, so this pilot cannot assess that category.

## Verification

- Reproduction commands and the three verified Git blob digests are in [README.md](README.md). [PR #3](https://github.com/ibrhmyi/pmit/pull/3) has the workflow check results; the preexisting Vercel check is external.
- Local checks: `dataset/tests`, `pilot/tests`, [reporting unit tests](test_reporting.py), [intake unit tests](../dataset/tools/intake/test_weekly_intake.py), and offline staging validation. The critique changes no workflow files.

# Workstream 4: LLM intake and second opinion

## Done

- **Model agreement.** [The scorer](score_model_agreement.py) reads the Gemini 4 Neon [byte-verifiable, not independently blind freeze](README.md) before loading either key, and exports [agreement and denominators](second_opinion/agreement.json), [source-read coverage](second_opinion/read_coverage.csv), and the [disagreement and exclusion queue](second_opinion/disagreements.csv). The [extractor notes](extractor_run/NOTES.md) are self-reported. [The bundle builder](build_extractor_inputs.py) publishes opaque source IDs in [v1.5](second_opinion/inputs/v15.csv) and [v2](second_opinion/inputs/v2.csv) rather than source URLs, and omits verbatim market text.
- **Live weekly intake, 2026-12-05.** [The intake script](../dataset/tools/intake/weekly_intake.py) searched two live sources. W01 listed 6,258 Kalshi keys (73 modified after the freeze; none matched the disciplinary filter). W02 read 10 CFTC RSS items and staged one candidate dated December 4. The [query log](../dataset/tools/intake/staging/query_log.csv), [pending row](../dataset/tools/intake/staging/pending.csv), and [empty proposal table](../dataset/tools/intake/staging/claim_proposals.csv) record the result. No model key was configured and no candidate was approved. No independent case count is available for an unscreened candidate, so the two-group sensitivity exclusion does not apply to this run.
- **Live rerun, 2026-12-06.** The new keyless SEC press-release feed listed 25 releases and none mentioned a prediction-market term after the freeze. Kalshi returned the same 6,258 keys; the same CFTC candidate was deduplicated from 10 feed items. [The query log](../dataset/tools/intake/staging/query_log.csv) records zero new candidates and zero model proposals. This is a feed screen, not a finding that there are no new allegations.
- **Scheduled intake.** [The new workflow](../.github/workflows/weekly-intake.yml) separates verification, pinned dependency download, extraction, and publish. Checkout does not persist credentials; only the default-branch publish job has write permissions, and only the extraction step receives the provider secret. [The staging adapter](../dataset/tools/intake/staged_extraction.py) redacts source text with a fixed vocabulary before sending it to the provider. Kalshi and SEC URLs are represented by opaque references in automatic staging.
- **Human check.** [The market script](prepare_know_early.py) reapplied seed 192 to cutoff-eligible markets, replacing 9 entries in the [200-row sample](know_early/human_sample.csv), as recorded in [coverage.json](know_early/coverage.json). The replacement uses time eligibility and opaque IDs, not model tags.

### Per-field model agreement

Percentages are means of within-group agreement rates. [Case grouping](reporting.py) merges benchmark groups transitively if they share a venue-qualified market ID. The `n` in each cell counts those connected components with a comparable value for the field. Blocked, unavailable or ambiguous rows, fields blank in both answers, and explicit exclusions are not scored. “Without named groups” excludes the components containing `bubblemaps-military-cluster` and `zachxbt-axiom-2026-02`. Raw numerators, denominators and exclusion counts are in [agreement.json](second_opinion/agreement.json).

| Field | v1.5 all | v1.5 without named groups | v2 all | v2 without named groups |
|---|---:|---:|---:|---:|
| Grade | 69.7% (n=8) | 71.4% (n=7) | 92.5% (n=20) | 92.5% (n=20) |
| Platform | 84.1% (n=8) | 85.7% (n=7) | 70.0% (n=20) | 70.0% (n=20) |
| Event date (compatible precision) | 100.0% (n=8) | 100.0% (n=7) | 86.7% (n=15) | 86.7% (n=15) |
| Market event (text heuristic) | 37.1% (n=8) | 28.6% (n=7) | 65.0% (n=20) | 65.0% (n=20) |
| Exact contract | 0.0% (n=1) | — (n=0) | 1/1 row (n=1) | 1/1 row (n=1) |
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
- **Exact contract:** The earlier v1.5 10.2% was title similarity, not contract identity. v1.5 still has 0/15 exact-contract matches, with 26 unidentifiable (all 8 unidentifiable after exclusions). In v2, matching an ordered, date-specific proposition against a single identified market recovers one match (`V2-C27`); the other 26 are still unidentifiable. One matched contract is not a meaningful rate.
- **Stake:** [Agreement JSON](second_opinion/agreement.json) breaks down both sides. Of 41 v1.5 read rows, the extractor supplied 29 mixed fields, 10 apparent non-stakes and 2 blanks; the key supplied 15 apparent non-stakes, 12 unverified amounts and 14 blanks. Of 27 v2 read rows, the extractor supplied 1 apparent stake, 2 mixed fields, 9 apparent non-stakes, 4 unverified amounts and 11 blanks; the key supplied 4 apparent non-stakes, 13 unverified amounts and 10 blanks. No row has one explicitly attributable stake on both sides. Amount exclusions remain 40 v1.5 (7 after exclusion) and 19 v2 (unchanged). This rule is conservative; it is not proof that the documents never mention stakes.

For v2 side, wallet and date, fewer than ten disagreements existed before the critique (9, 5 and 7); the review also checked read rows with paired or blank fields to distinguish coverage from formatting.

### Who could know early: category-level heuristic

[The market script](prepare_know_early.py) published the [category-level heuristic table](know_early/tags.csv) and [coverage report](know_early/coverage.json) from the answers frozen at `b9a152d10673f3540aadbd1c710da156ce8677a3`. The extractor's [notes](extractor_run/NOTES.md) describe classification of pre-news titles or slugs by event category. The `template_basis` column flags nonblank basis text shared by multiple rows in the full table, including repeated abstention reasons.

| Scope | Independent case groups | Market rows | None | Crowd | Small group | Single person | Abstained | Human-check sample |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| All | 57 | 9,560 | 6,180 | 5 | 2,502 | 362 | 511 | 200 markets in 27 groups; 197/200 (98.5%) tagged by template |
| Without named groups | 55 | 7,912 | 5,247 | 5 | 1,869 | 356 | 435 | 156 markets in 25 groups; 153/156 (98.1%) tagged by template |

The [market index builder](build_extractor_inputs.py) uses per-market news cutoff, control reference cutoff, or case event/claim timing for Kalshi where no market-level cutoff exists. Shared IDs use the earliest known applicable cutoff. The table builder suppresses frozen tags and basis text when opening is missing or not strictly before a known cutoff. This removes 366 frozen tags (354 at/after cutoff, 12 unknown cutoff, none unknown creation); after exclusions it removes 292 (280 at/after cutoff, 12 unknown cutoff, none unknown creation). [Coverage](know_early/coverage.json) backs the counts and case-group-weighted shares. The sensitivity sample filters the rebuilt sample without resampling.

**Recommendation:** Do not retag the entire table yet. The [retag pilot builder](prepare_retag_pilot.py) reserved 200 text-bearing, cutoff-eligible markets across 49 groups (192 across 47 after exclusions), balanced across groups with rotation by venue and text format. See the [manifest coverage](know_early/retag_pilot_coverage.json) and [child brief](know_early/RETAG_BRIEF.md). The eight committed chunks contain opaque IDs, not text or old tags; a coordinator must privately attach role-redacted market wording before a non-Claude model or blind human checks them. Correctly abstaining and grounding each nonblank tag in a market condition matter more than generating unique wording.

## Not done

- Human checks have not been performed, and no release data, claim, label, news time or feature was changed.
- No non-Claude retag has been run. The category-level table is not an individualized assessment and should not be used as one.
- The scheduled write path has not opened a live GitHub intake PR. The real discovery run was local; the branch run intentionally verifies without opening a staging PR. GitHub must allow Actions to create PRs for the default-branch publishing job. No live provider-key extraction was possible; that path uses a mocked response in [the intake tests](../dataset/tools/intake/test_weekly_intake.py).

## Limitations

- The three discovery feeds are a narrow, rolling official-source sample, not a comprehensive search. A feed match is not a verified allegation; the CFTC candidate still needs human screening. An S3 modification date only indicates a listing update, not verified publication. The SEC general feed is not a substitute for a litigation docket search.
- Gemini 4 Neon is a different family from the documented Anthropic Claude extraction. Exact original model provenance is not recorded for all later rows. The freeze verifies bytes, not blindness: the original key files were accessible, and non-use is extractor-reported. See [decisions](DECISIONS.md).
- The [blind scorer](score_model_agreement.py) uses heuristic kit comparisons, including amount tolerance, compatible date precision, and text token overlap. Missing/ambiguous pages, multi-market sources, redacted names, and alternate wording can all lower comparability. The agreement rates do not measure extraction accuracy; neither answer set is ground truth.
- The [tag table](know_early/tags.csv) is a category-level heuristic, not an individualized market assessment. [Coverage](know_early/coverage.json) records 34 distinct basis texts and 9,557 rows reusing a basis in the freeze; after the cutoff gate, those counts are 33 and 9,190 (33 and 7,616 in the sensitivity view). This is consistent with bulk template use; it does not establish whether the extractor ran a keyword script. Abstention differs from `none`. No model or score uses the tags, and no human has yet validated them.

## Verification

- Reproduction commands and the three verified Git blob digests are in [README.md](README.md). [PR #3](https://github.com/ibrhmyi/pmit/pull/3) has the workflow check results; the preexisting Vercel check is external.
- Local checks: `dataset/tests`, `pilot/tests`, [reporting unit tests](test_reporting.py), [intake unit tests](../dataset/tools/intake/test_weekly_intake.py), and offline staging validation. The critique changes no workflow files.

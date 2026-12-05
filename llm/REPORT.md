# Workstream 4: LLM intake and second opinion

## Done

- **Model agreement.** [The scorer](score_model_agreement.py) reads the Gemini 4 Neon [byte-verifiable, not independently blind freeze](README.md) before loading either key, and exports [agreement and denominators](second_opinion/agreement.json), [source-read coverage](second_opinion/read_coverage.csv), and the [disagreement and exclusion queue](second_opinion/disagreements.csv). The [extractor notes](extractor_run/NOTES.md) are self-reported. [The bundle builder](build_extractor_inputs.py) publishes opaque source IDs in [v1.5](second_opinion/inputs/v15.csv) and [v2](second_opinion/inputs/v2.csv) rather than source URLs, and omits verbatim market text.
- **Live weekly intake, 2026-12-05.** [The intake script](../dataset/tools/intake/weekly_intake.py) searched two live sources. W01 listed 6,258 Kalshi keys (73 modified after the freeze; none matched the disciplinary filter). W02 read 10 CFTC RSS items and staged one candidate dated December 4. The [query log](../dataset/tools/intake/staging/query_log.csv), [pending row](../dataset/tools/intake/staging/pending.csv), and [empty proposal table](../dataset/tools/intake/staging/claim_proposals.csv) record the result. No model key was configured and no candidate was approved. No independent case count is available for an unscreened candidate, so the two-group sensitivity exclusion does not apply to this run.
- **Scheduled intake.** [The new workflow](../.github/workflows/weekly-intake.yml) separates verification, pinned dependency download, extraction, and publish. Checkout does not persist credentials; only the default-branch publish job has write permissions, and only the extraction step receives the provider secret. [The staging adapter](../dataset/tools/intake/staged_extraction.py) redacts source text with a fixed vocabulary before sending it to the provider. Kalshi filenames are replaced with opaque references in automatic staging.
- **Human check.** [The market script](prepare_know_early.py) reapplied seed 192 to cutoff-eligible markets, replacing 9 entries in the [200-row sample](know_early/human_sample.csv), as recorded in [coverage.json](know_early/coverage.json). The replacement uses time eligibility and opaque IDs, not model tags.

### Per-field model agreement

Percentages are means of within-group agreement rates. [Case grouping](reporting.py) merges benchmark groups transitively if they share a venue-qualified market ID. The `n` in each cell counts those connected components with a comparable value for the field. Blocked, unavailable or ambiguous rows, fields blank in both answers, and explicit exclusions are not scored. “Without named groups” excludes the components containing `bubblemaps-military-cluster` and `zachxbt-axiom-2026-02`. Raw numerators, denominators and exclusion counts are in [agreement.json](second_opinion/agreement.json).

| Field | v1.5 all | v1.5 without named groups | v2 all | v2 without named groups |
|---|---:|---:|---:|---:|
| Grade | 69.7% (n=8) | 71.4% (n=7) | 92.5% (n=20) | 92.5% (n=20) |
| Platform | 84.1% (n=8) | 85.7% (n=7) | 70.0% (n=20) | 70.0% (n=20) |
| Event date | 100.0% (n=8) | 100.0% (n=7) | 65.8% (n=19) | 65.8% (n=19) |
| Market event | 37.1% (n=8) | 28.6% (n=7) | 10.0% (n=20) | 10.0% (n=20) |
| Exact contract | 0.0% (n=1) | — (n=0) | — (n=0) | — (n=0) |
| Side | 68.8% (n=7) | 66.7% (n=6) | 16.7% (n=9) | 16.7% (n=9) |
| USD stake | — (n=0) | — (n=0) | — (n=0) | — (n=0) |
| Wallet as printed | 26.2% (n=5) | 25.0% (n=4) | 0.0% (n=5) | 0.0% (n=5) |
| Source paraphrase (token overlap) | 12.5% (n=8) | 14.3% (n=7) | 3.3% (n=20) | 3.3% (n=20) |
| Stance | — | — | 55.0% (n=20) | 55.0% (n=20) |

The v1.5 kit has 54 rows in 15 components, including 41 read rows across 8 components; after exclusions, 8 read rows across 7 of 14 components. The v2 kit has 40 rows in 28 components, including 27 read rows across 20 components, unchanged by exclusions. The [review CSV](second_opinion/disagreements.csv) records 107 v1.5 disagreements and 66 field exclusions (20 and 15 in the sensitivity view), and 94 v2 disagreements and 46 field exclusions in both views. Its human-adjudication column is blank.

The earlier v1.5 10.2% was a title-similarity score after splitting semicolon alternatives; it did not establish contract identity. The new [scorer](score_model_agreement.py) still tests alternatives independently, but separates event-level similarity from an exact normalized title or condition-ID match. A clear conflicting date for the same event scores a contract disagreement; an unidentifiable rung is excluded. v1.5 has 35/41 event matches (3/8 after exclusion) and 0/15 exact-contract matches (26 unidentifiable; all 8 unidentifiable after exclusion). v2 has 2/27 event matches and all 27 exact contracts unidentifiable.

Stake comparison requires a single amount supported explicitly as stake on both sides. Winnings, profits, payouts, penalties and other non-stakes are excluded, as are mixed or unverified amounts. In [agreement.json](second_opinion/agreement.json), 40 v1.5 rows (7 after exclusion) and 19 v2 rows in each view are excluded for amount; no comparable stakes remain. A dash is not zero agreement.

### Who could know early: category-level heuristic

[The market script](prepare_know_early.py) published the [category-level heuristic table](know_early/tags.csv) and [coverage report](know_early/coverage.json) from the answers frozen at `b9a152d10673f3540aadbd1c710da156ce8677a3`. The extractor's [notes](extractor_run/NOTES.md) describe classification of pre-news titles or slugs by event category. The `template_basis` column flags nonblank basis text shared by multiple rows in the full table, including repeated abstention reasons.

| Scope | Independent case groups | Market rows | None | Crowd | Small group | Single person | Abstained | Human-check sample |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| All | 57 | 9,560 | 6,180 | 5 | 2,502 | 362 | 511 | 200 markets in 27 groups; 197/200 (98.5%) tagged by template |
| Without named groups | 55 | 7,912 | 5,247 | 5 | 1,869 | 356 | 435 | 156 markets in 25 groups; 153/156 (98.1%) tagged by template |

The [market index builder](build_extractor_inputs.py) uses per-market news cutoff, control reference cutoff, or case event/claim timing for Kalshi where no market-level cutoff exists. Shared IDs use the earliest known applicable cutoff. The table builder suppresses frozen tags and basis text when opening is missing or not strictly before a known cutoff. This removes 366 frozen tags (354 at/after cutoff, 12 unknown cutoff, none unknown creation); after exclusions it removes 292 (280 at/after cutoff, 12 unknown cutoff, none unknown creation). [Coverage](know_early/coverage.json) backs the counts and case-group-weighted shares. The sensitivity sample filters the rebuilt sample without resampling.

## Not done

- Human checks have not been performed, and no release data, claim, label, news time or feature was changed.
- The scheduled write path has not opened a live GitHub intake PR. The real discovery run was local; the branch run intentionally verifies without opening a staging PR. GitHub must allow Actions to create PRs for the default-branch publishing job. No live provider-key extraction was possible; that path uses a mocked response in [the intake tests](../dataset/tools/intake/test_weekly_intake.py).

## Limitations

- The two discovery feeds are a narrow, official-source sample, not evidence of coverage outside those feeds. A feed match is not a verified allegation; the CFTC candidate still needs human screening. An S3 modification date only indicates a listing update, not verified publication.
- Gemini 4 Neon is a different family from the documented Anthropic Claude extraction. Exact original model provenance is not recorded for all later rows. The freeze verifies bytes, not blindness: the original key files were accessible, and non-use is extractor-reported. See [decisions](DECISIONS.md).
- The [blind scorer](score_model_agreement.py) uses heuristic kit comparisons, including amount tolerance, compatible date precision, and text token overlap. Missing/ambiguous pages, multi-market sources, redacted names, and alternate wording can all lower comparability. The agreement rates do not measure extraction accuracy; neither answer set is ground truth.
- The [tag table](know_early/tags.csv) is a category-level heuristic, not an individualized market assessment. [Coverage](know_early/coverage.json) records 34 distinct basis texts and 9,557 rows reusing a basis in the freeze; after the cutoff gate, those counts are 33 and 9,190 (33 and 7,616 in the sensitivity view). This is consistent with bulk template use; it does not establish whether the extractor ran a keyword script. Abstention differs from `none`. No model or score uses the tags, and no human has yet validated them.

## Verification

- Reproduction commands and the three verified Git blob digests are in [README.md](README.md). [PR #3](https://github.com/ibrhmyi/pmit/pull/3) has the workflow check results; the preexisting Vercel check is external.
- Local checks: `dataset/tests` (148 passed), `pilot/tests` (4 passed), [reporting unit tests](test_reporting.py) (9 passed), [intake unit tests](../dataset/tools/intake/test_weekly_intake.py) (6 passed), and offline staging validation. Workflow YAML parsed and its job permissions, checkout settings and secret placement were checked locally.

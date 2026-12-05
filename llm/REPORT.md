# Workstream 4: LLM intake and second opinion

## Done

- **Model agreement.** [The scorer](score_model_agreement.py) read the two Gemini 4 Neon answer files from frozen commit `4682e72e8edaaca77d8ed8e028c575d42b3c025b` before loading either key. The [extractor notes](extractor_run/NOTES.md) describe the source-only run. [Agreement and denominators](second_opinion/agreement.json), [source-read coverage](second_opinion/read_coverage.csv), and [all 213 field disagreements](second_opinion/disagreements.csv) are separate outputs. This does not change any claim or stand in for human extraction.
- **Live weekly intake, 2026-12-05.** [The intake script](../dataset/tools/intake/weekly_intake.py) searched two live sources. W01 listed 6,258 Kalshi keys (73 modified after the freeze; none matched the disciplinary filter). W02 read 10 CFTC RSS items and staged one candidate dated December 4. The [query log](../dataset/tools/intake/staging/query_log.csv), [pending row](../dataset/tools/intake/staging/pending.csv), and [empty proposal table](../dataset/tools/intake/staging/claim_proposals.csv) record the result. No model key was configured and no candidate was approved. No independent case count is available for an unscreened candidate, so the two-group sensitivity exclusion does not apply to this run.
- **Scheduled intake.** [The workflow](../.github/workflows/weekly-intake.yml) runs the [intake validator](../dataset/tools/intake/weekly_intake.py) and tests on the branch without publishing. Only the default-branch job can open an intake PR. [The staging adapter](../dataset/tools/intake/staged_extraction.py) makes optional model proposals without changing the pending decision or any release file.
- **Pre-reserved human check.** [The market script](prepare_know_early.py) deterministically selected [200 markets](know_early/human_sample.csv) from the [9,560-market input](know_early/inputs/markets.csv) at seed 192, before importing the model answers. No human result is implied.

### Per-field model agreement

Percentages are means of the within-group agreement rates, with each independent case group weighted equally. The `n` in each cell counts groups with a comparable value for that field. Blocked, unavailable or ambiguous rows, and fields blank in both answers, do not count toward agreement. “Without named groups” excludes the groups containing `bubblemaps-military-cluster` and `zachxbt-axiom-2026-02` in both tables. Raw row-level numerators and denominators are in [agreement.json](second_opinion/agreement.json).

| Field | v1.5 all | v1.5 without named groups | v2 all | v2 without named groups |
|---|---:|---:|---:|---:|
| Grade | 69.7% (n=8) | 71.4% (n=7) | 92.9% (n=21) | 92.9% (n=21) |
| Platform | 84.1% (n=8) | 85.7% (n=7) | 71.4% (n=21) | 71.4% (n=21) |
| Event date | 100.0% (n=8) | 100.0% (n=7) | 65.0% (n=20) | 65.0% (n=20) |
| Market | 10.2% (n=8) | 0.0% (n=7) | 54.8% (n=21) | 54.8% (n=21) |
| Side | 68.8% (n=7) | 66.7% (n=6) | 16.7% (n=9) | 16.7% (n=9) |
| USD amount | 50.6% (n=7) | 50.0% (n=6) | 56.2% (n=16) | 56.2% (n=16) |
| Wallet as printed | 26.2% (n=5) | 25.0% (n=4) | 0.0% (n=5) | 0.0% (n=5) |
| Source paraphrase (token overlap) | 12.5% (n=8) | 14.3% (n=7) | 3.2% (n=21) | 3.2% (n=21) |
| Stance | — | — | 52.4% (n=21) | 52.4% (n=21) |

The v1.5 kit has 54 rows in 15 case groups, with 41 read and scorable rows across 8 groups. Without the two named groups, it has 15 rows in 14 groups, including 8 read rows in 7 groups. It has 118 recorded field disagreements, 26 after exclusion. The v2 kit has 40 rows in 29 groups, including 27 read rows in 21 groups and 89 field disagreements. Neither excluded group is in the v2 kit, so its results do not change.

The v1.5 market scorer now compares semicolon-separated alternatives individually, as allowed by the blind-kit instructions. A match means an alternative passes the kit's heuristic, not that the exact contract or deadline was identified. This changed seven rows to matches and one pooled-token match to a disagreement. Restoring direct condition-ID matching did not change any scores on the frozen answers. The prior 8.0% was partly a scoring artifact; broad event descriptions, mismatched contract details, and blank references still account for disagreements.

### Who could know early: category-level heuristic

[The market script](prepare_know_early.py) published the [category-level heuristic table](know_early/tags.csv) and [coverage report](know_early/coverage.json) from the answers frozen at `b9a152d10673f3540aadbd1c710da156ce8677a3`. The extractor's [notes](extractor_run/NOTES.md) describe classification of pre-news titles or slugs by event category. The `template_basis` column flags nonblank basis text shared by multiple rows in the full table, including repeated abstention reasons.

| Scope | Independent case groups | Market rows | None | Crowd | Small group | Single person | Abstained | Human-check sample |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| All | 58 | 9,560 | 6,393 | 5 | 2,624 | 393 | 145 | 200 markets in 29 groups; 197/200 (98.5%) tagged by template |
| Without named groups | 56 | 7,912 | 5,415 | 5 | 1,963 | 386 | 143 | 158 markets in 27 groups; 155/158 (98.1%) tagged by template |

Rows are coverage counts, not independent sample sizes. The case-group-weighted shares are in [coverage.json](know_early/coverage.json). The original 200-row sample is unchanged; the sensitivity view filters it without resampling.

## Not done

- Human checks have not been performed, and no release data, claim, label, news time or feature was changed.
- The scheduled write path has not opened a live GitHub intake PR. The real discovery run was local; the branch run intentionally verifies without opening a staging PR. GitHub must allow Actions to create PRs for the default-branch publishing job. No live provider-key extraction was possible; that path uses a mocked response in [the intake tests](../dataset/tools/intake/test_weekly_intake.py).

## Limitations

- The two discovery feeds are a narrow, official-source sample, not evidence of coverage outside those feeds. A feed match is not a verified allegation; the CFTC candidate still needs human screening. An S3 modification date only indicates a listing update, not verified publication.
- Gemini 4 Neon is a different family from the documented Anthropic Claude extraction. Exact original model provenance is not recorded for all later rows, so family independence from every original v2 answer cannot be independently guaranteed. See [decisions](DECISIONS.md).
- The [blind scorer](score_model_agreement.py) uses heuristic kit comparisons, including amount tolerance, compatible date precision, and text token overlap. Missing/ambiguous pages, multi-market sources, redacted names, and alternate wording can all lower comparability. The agreement rates do not measure extraction accuracy; neither answer set is ground truth.
- The [tag table](know_early/tags.csv) is a category-level heuristic, not an individualized market assessment. Across 9,560 markets there are only 34 distinct basis texts; 9,557 rows reuse a basis, and the most common one covers 4,592 rows. After excluding the two named groups, 7,909 rows still reuse a basis within the subset and the most common one covers 3,634. This is consistent with bulk template use, but does not establish that the extractor ran a literal keyword script. The 145 abstentions (143 after exclusions) are distinct from `none`. No model or score in this workstream uses the tags, and no human judgment has yet validated them.

## Verification

- `python -m pytest -q dataset/tests`: `148 passed in 72.85s (0:01:12)` after importing the answers, against the release and its manifest-matching Hugging Face artifacts.
- The [intake tests](../dataset/tools/intake/test_weekly_intake.py) and [reporting tests](test_reporting.py) ran 5 and 4 tests respectively, both `OK`. On [PR #3](https://github.com/ibrhmyi/pmit/pull/3), `verify`, `pmit-v2-integrity`, and `pilot-checks` passed; the write job was skipped as intended. The external Vercel check also fails on [the base branch](https://github.com/ibrhmyi/pmit/commits/main/) and exposes no GitHub job log.

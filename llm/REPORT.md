# Workstream 4: LLM intake and second opinion

## Done

- **Live weekly intake, 2026-12-05.** [The intake script](../dataset/tools/intake/weekly_intake.py) searched two live sources. W01 listed 6,258 Kalshi keys (73 modified after the freeze; none matched the disciplinary filter). W02 read 10 CFTC RSS items and staged one candidate dated December 4. The [query log](../dataset/tools/intake/staging/query_log.csv), [pending row](../dataset/tools/intake/staging/pending.csv), and [empty proposal table](../dataset/tools/intake/staging/claim_proposals.csv) record the result. No model key was configured and no candidate was approved. No independent case count is available for an unscreened candidate, so the two-group sensitivity exclusion does not apply to this run.
- **Scheduled intake.** [The workflow](../.github/workflows/weekly-intake.yml) runs the [intake validator](../dataset/tools/intake/weekly_intake.py) and tests on the branch without publishing. Only the default-branch job can open an intake PR. [The staging adapter](../dataset/tools/intake/staged_extraction.py) makes optional model proposals without changing the pending decision or any release file.
- **Pre-reserved human check.** [The market script](prepare_know_early.py) deterministically selected [200 markets](know_early/human_sample.csv) from the [9,560-market input](know_early/inputs/markets.csv) at seed 192, before merging the model answers. No human result is implied.

## Not done

- Human checks have not been performed, and no release data, claim, label, news time or feature was changed.
- The scheduled write path has not opened a live GitHub intake PR. The real discovery run was local; the branch run intentionally verifies without opening a staging PR. GitHub must allow Actions to create PRs for the default-branch publishing job. No live provider-key extraction was possible; that path uses a mocked response in [the intake tests](../dataset/tools/intake/test_weekly_intake.py).

## Limitations

- The two discovery feeds are a narrow, official-source sample, not evidence of coverage outside those feeds. A feed match is not a verified allegation; the CFTC candidate still needs human screening. An S3 modification date only indicates a listing update, not verified publication.
- Gemini 4 Neon is a different family from the documented Anthropic Claude extraction. Exact original model provenance is not recorded for all later rows, so family independence from every original v2 answer cannot be independently guaranteed. See [decisions](DECISIONS.md).

## Verification

- `python -m pytest -q dataset/tests`: `148 passed in 71.32s (0:01:11)` against the release and its manifest-matching Hugging Face artifacts.
- The [intake tests](../dataset/tools/intake/test_weekly_intake.py) and [reporting tests](test_reporting.py) ran 5 and 4 tests respectively, both `OK`. On [PR #3](https://github.com/ibrhmyi/pmit/pull/3), `verify`, `pmit-v2-integrity`, and `pilot-checks` passed; the write job was skipped as intended. The external Vercel check also fails on [the base branch](https://github.com/ibrhmyi/pmit/commits/main/) and exposes no GitHub job log.

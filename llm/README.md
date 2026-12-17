# PMIT LLM workstream

This workstream does not change released claims, labels, news times, or features.

1. **Model agreement:** compare a separate model's answers for the [v1.5 kit](../dataset/release_prep/blind_check_v15/) and [v2 kit](../dataset/v2/merged/blind_check_v2/) with their keys. The tracked bundles contain opaque source IDs (24 hex digits of SHA-256 over the form URL); resolve a link privately from the existing form row with the same `item_id`. The answer freeze is **byte-verifiable, not independently blind**: the original workspace contained keys. This is not a human audit.
2. **Weekly intake:** the [post-freeze intake](../dataset/tools/intake/) searches public sources, stages pending candidates, and validates before opening a review PR. With no API secret it leaves extraction to a human. Nothing enters a label set without human approval.
3. **Early knowledge:** the separate [category-level heuristic table](know_early/tags.csv) uses only market-creation information to tag categories as `none`, `crowd`, `small group`, or `single person`, and leaves unassessed markets blank. It is not an individualized market assessment. `template_basis` flags a nonblank basis shared by more than one row in the full table, including repeated abstention reasons. The [200-market sample](know_early/human_sample.csv) is set aside for independent human checking; its share of rows tagged by template is in [coverage.json](know_early/coverage.json) so the sample sheet stays blind. These heuristics are not labels, ground truth, or model inputs.

Verify the original frozen Git blobs from the repository root. Fetch the extractor branch without merging or checking it out.

```bash
git fetch origin devin/pmit-llm-extractor
BLIND_ANSWER_COMMIT=4682e72e8edaaca77d8ed8e028c575d42b3c025b
MARKET_ANSWER_COMMIT=b9a152d10673f3540aadbd1c710da156ce8677a3
verify() {
  test "$(git show "$1:$2" | sha256sum | cut -d ' ' -f 1)" = "$3"
}
verify "$BLIND_ANSWER_COMMIT" llm/second_opinion/answers_v15.csv \
  d4b1c8ab71a905207b3ceacc33a90259173af60af51ae8741036346940a69d2e &&
verify "$BLIND_ANSWER_COMMIT" llm/second_opinion/answers_v2.csv \
  39b28742cf9f0389892b664d77ebd4d6a74fa23f5d9644962732d1f939f0c9db &&
verify "$MARKET_ANSWER_COMMIT" llm/know_early/answers.csv \
  3b525c6118d8273b34fb3e19f7e1daf61a10e37ed61e4c8ae7f54f2df225370e &&
echo 'All frozen answer digests verified'
```

Rebuild the committed outputs from those blobs:

```bash
python llm/build_extractor_inputs.py
python llm/score_model_agreement.py --freeze "$BLIND_ANSWER_COMMIT"
python llm/prepare_know_early.py --sample-only
python llm/prepare_know_early.py --freeze "$MARKET_ANSWER_COMMIT"
```

See [DECISIONS.md](DECISIONS.md) for scope, data handling, and fallback decisions.

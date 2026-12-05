# PMIT LLM workstream

This workstream does not change released claims, labels, news times, or features.

1. **Model agreement:** independently re-extract the [54-row v1.5 kit](../dataset/release_prep/blind_check_v15/) and [40-row v2 kit](../dataset/v2/merged/blind_check_v2/) from their linked sources. The [extractor brief](EXTRACTOR_BRIEF.md) defines the input and answer schema. The scorer reads answers from a frozen Git commit before loading the keys. This is not the human audit.
2. **Weekly intake:** the [post-freeze intake](../dataset/tools/intake/) searches public sources, stages pending candidates, and validates before opening a review PR. With no API secret it leaves extraction to a human. Nothing enters a label set without human approval.
3. **Early knowledge:** the separate market table uses only market-creation information to estimate `none`, `crowd`, `small group`, or `single person`, and leaves unassessed markets blank. The [200-market sample](know_early/human_sample.csv) is set aside for independent human checking. These estimates are not labels, ground truth, or model inputs.

Run from the repository root, after the extractor commits the answers:

```bash
python llm/build_extractor_inputs.py
python llm/score_model_agreement.py --freeze "$BLIND_ANSWER_COMMIT"
python llm/prepare_know_early.py --freeze "$MARKET_ANSWER_COMMIT"
```

See [DECISIONS.md](DECISIONS.md) for scope, data handling, and fallback decisions.

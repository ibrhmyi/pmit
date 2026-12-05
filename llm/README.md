# PMIT LLM workstream

This workstream does not change released claims, labels, news times, or features.

1. **Model agreement:** independently re-extract the [54-row v1.5 kit](../dataset/release_prep/blind_check_v15/) and [40-row v2 kit](../dataset/v2/merged/blind_check_v2/) from their linked sources. Freeze the model answers before comparing with the keys. Publish per-field agreement, denominators, and a disagreement file for human review. This is not the human audit.
2. **Weekly intake:** extend the [post-freeze intake](../dataset/tools/intake/) to read public source pages, stage protocol-compliant candidate claims, and validate before opening a review PR. Run the scheduled workflow once on real sources. Nothing enters a label set without human approval.
3. **Early knowledge:** publish a separate per-market table for `none`, `crowd`, `small group`, or `single person` using only information available before the event, and reserve a reproducible 200-market sample for human checking. These are estimates, not labels, ground truth, or model inputs.

See [DECISIONS.md](DECISIONS.md) for scope, data handling, and fallback decisions.

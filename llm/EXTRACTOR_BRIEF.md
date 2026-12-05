# Extractor brief — Gemini 4 Neon

Read the instructions below and only the two `inputs/` folders. Do not browse PMIT, read the keys or release tables, or compare answers while extracting. Linked external pages are the only source for the blind answers. Do not work around a paywall, login, or block.

## Model agreement

Inputs: `second_opinion/inputs/v15.csv` and `second_opinion/inputs/v2.csv`. Preserve every `item_id`; each kit takes one CSV row per item.

Write `second_opinion/answers_v15.csv` with this header:

```csv
item_id,read_status,what_source_alleges,platform,market,side,amount_usd,event_date,evidence_grade,wallet_as_printed,checker_notes
```

Write `second_opinion/answers_v2.csv` with this header:

```csv
item_id,read_status,what_source_alleges,platform,market,side,amount_usd,event_date,stance,evidence_grade,wallet_as_printed,checker_notes
```

- `read_status`: `read`, `blocked`, `unavailable`, or `ambiguous` (page read, but the row's statement cannot be isolated). Leave unsupported answer fields blank. Do not infer answers from snippets or surrounding coverage. Log the reason for any non-read status in `checker_notes`.
- `what_source_alleges`: source-attributed summary under 30 words. Refer to any person by role only. No identity work.
- `platform`: lowercase venue name (e.g. `polymarket`, `kalshi`, `betfair`, `uk_bookmakers`, `other`). `market`: source-described market or event, without personal names. `side`: source-stated Yes, No, or named outcome. For repeated v1.5 position URLs, reuse the source-only answers or list explicitly stated alternatives separated by semicolons; do not infer an item-to-contract ordering.
- `amount_usd`: dollar amount as stated (stake or profit; note which if ambiguous), preferably a number. `event_date`: underlying event, not publication date; ISO `YYYY`, `YYYY-MM`, or `YYYY-MM-DD`, or a source-stated range `A/B`.
- `stance` (v2 only): `alleges`, `confirms`, `clears`, `disputes`, `context`, or `neutral`.
- `evidence_grade`: `E1` conviction, plea, or final sanction; `E2` charge or disciplinary notice; `E3` official inquiry or reported employer discipline; `E4` analyst with transaction-level links or equivalent detail; `E5` analyst or journalist pattern without transaction-level evidence; `E6` published rule flag. For v1.5, cap explainer/Wikipedia evidence at the primary source it cites. For v2, official E1–E3 claims require the official document read; a press report alone does not earn an official grade.
- `wallet_as_printed`: as-published address or prefix only, without guessing; separate values with semicolons. Do not write real-name handles or infer identities.

Commit the answer files before anyone compares them to the keys. This is a model-opinion exercise, not the human audit.

## Who could know early

Input: `know_early/inputs/markets.csv`. An opaque `input_id` identifies one released market (including comparison markets). The only evidence is public text at market creation and market opening time. A slug provides less context than a title; abstain when the distinction is not supported. Do not search market histories or use subsequent outcomes, prices, allegations, or hindsight.

Write `know_early/answers.csv` with one row per input and this header:

```csv
input_id,tag,basis
```

- `none`: no identifiable advance-knowledge mechanism (e.g., a future measurement or competitive result not fixed by a known decision-maker). This does not mean no one could forecast.
- `crowd`: many people could already know the underlying fact (e.g., widely observable advance information); not just many could speculate.
- `small group`: a bounded group could know through a private decision, meeting, or controlled release.
- `single person`: the contract explicitly depends on a single person's unilateral action or private choice. This does not assert that anyone actually knew.
- Blank tag: the evidence does not support one of the four categories, including withheld or ambiguous input. Do not use `none` for missing evidence.
- `basis`: a short role-level explanation of the knowledge mechanism or reason for abstaining. Do not include personal names, outcomes, allegations, or claim evidence.

These are descriptive estimates, not labels, ground truth, or model inputs. Scoring and the 200-row sample are downstream of extraction.

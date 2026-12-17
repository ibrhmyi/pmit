# Extractor brief — Gemini 4 Neon

For a future run, have a coordinator provide only the brief and the private source-only bundles in a workspace without PMIT keys or release claims. Do not compare answers while extracting. Linked external pages are the only source for the blind answers. Do not work around a paywall, login, or block.

## Model agreement

The tracked inputs contain opaque source IDs. The coordinator resolves the links from the existing form by `item_id` and provides them privately. Preserve every `item_id`; each kit takes one CSV row per item.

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
- `amount_usd`: one explicitly supported stake in dollars, with stake context in the paraphrase or notes. Leave blank for profits, payouts, penalties, realized outcomes, unclear amounts, or multiple unassigned stakes. `event_date`: underlying event, not publication date; ISO `YYYY`, `YYYY-MM`, or `YYYY-MM-DD`, or a source-stated range `A/B`.
- `stance` (v2 only): `alleges`, `confirms`, `clears`, `disputes`, `context`, or `neutral`.
- `evidence_grade`: `E1` conviction, plea, or final sanction; `E2` charge or disciplinary notice; `E3` official inquiry or reported employer discipline; `E4` analyst with transaction-level links or equivalent detail; `E5` analyst or journalist pattern without transaction-level evidence; `E6` published rule flag. For v1.5, cap explainer/Wikipedia evidence at the primary source it cites. For v2, official E1–E3 claims require the official document read; a press report alone does not earn an official grade.
- `wallet_as_printed`: as-published address or prefix only, without guessing; separate values with semicolons. Do not write real-name handles or infer identities.

Publish answer digests before anyone compares the answers to the keys. This is a model-opinion exercise, not the human audit.

## Who could know early

The tracked market index contains opaque IDs, not verbatim text. A coordinator may provide role-redacted market-creation text and opening time privately, only for rows with a known opening strictly before the cutoff. A slug provides less context than a title; abstain when the distinction is not supported. Do not search market histories or use subsequent outcomes, prices, allegations, or hindsight.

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

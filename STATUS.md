# PMIT orchestration status

Branch: `devin/pmit-status`. Updated hourly by the orchestrator. Do not merge to main.

Last updated: 2026-12-05 20:02 UTC (hour 0)

| # | Workstream | Branch | PR | State |
|---|------------|--------|----|-------|
| 1 | Dataset v2.1 | `devin/pmit-v2.1` | [#2](https://github.com/ibrhmyi/pmit/pull/2) | draft |
| 2 | Research paper | `devin/pmit-paper` | [#5](https://github.com/ibrhmyi/pmit/pull/5) | draft |
| 3 | Case explorer and forward-test logger | `devin/pmit-app` | [#4](https://github.com/ibrhmyi/pmit/pull/4) | draft |
| 4 | LLM intake and second opinion | `devin/pmit-llm` | [#3](https://github.com/ibrhmyi/pmit/pull/3) | draft |

## 1. Dataset v2.1
- Branch / folder: `devin/pmit-v2.1`, `dataset/build/v2_1`, amendments A71-A85
- PR: [#2](https://github.com/ibrhmyi/pmit/pull/2) (draft)
- Done: amendments A71-A77 pre-registered; 6 children started on items a-f
- Not done: all items (a-f), table rebuild, determinism/baselines, CHANGELOG/CODEBOOK/MANIFEST
- Blockers: none yet

## 2. Research paper
- Branch / folder: `devin/pmit-paper`, `research/`
- PR: [#5](https://github.com/ibrhmyi/pmit/pull/5) (draft)
- Done: research/registry.md pre-registration written; 4 children started on studies a-d
- Not done: studies a-d, appendix (e, f), LaTeX + PDF
- Blockers: none

## 3. Case explorer and forward-test logger
- Branch / folder: `devin/pmit-app`, `app/`
- PR: [#4](https://github.com/ibrhmyi/pmit/pull/4) (draft)
- Done: two-hour live capture started on public Polymarket v2 (v1 returns 410)
- Not done: case explorer, resolution join, browser walkthrough
- Blockers: none. Caveats: exact Gate 1 stays NULL (porting would need an A16.1 change); account-age baseline labelled a public-v2 reconstruction

## 4. LLM intake and second opinion
- Branch / folder: `devin/pmit-llm`, `llm/` and `dataset/tools/intake`, amendments A86-A95
- PR: [#3](https://github.com/ibrhmyi/pmit/pull/3) (draft)
- Done: re-extraction for pieces 1 and 3 started in a Gemini 4 Neon child (different family from the original Claude extraction) on `devin/pmit-llm-extractor`
- Not done: all three pieces
- Blockers: no LLM API key (using the stated fallback)

## Update log
- 2026-12-05 19:57 UTC: skeleton created.
- 2026-12-05 20:02 UTC: hour 0 update; all four draft PRs open.

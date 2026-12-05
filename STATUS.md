# PMIT orchestration status

Branch: `devin/pmit-status`. Updated hourly by the orchestrator. Do not merge to main.

Last updated: 2026-12-05 21:00 UTC (hour 1)

| # | Workstream | Branch | PR | State |
|---|------------|--------|----|-------|
| 1 | Dataset v2.1 | `devin/pmit-v2.1` | [#2](https://github.com/ibrhmyi/pmit/pull/2) | draft |
| 2 | Research paper | `devin/pmit-paper` | [#5](https://github.com/ibrhmyi/pmit/pull/5) | ready for review |
| 3 | Case explorer and forward-test logger | `devin/pmit-app` | [#4](https://github.com/ibrhmyi/pmit/pull/4) | draft |
| 4 | LLM intake and second opinion | `devin/pmit-llm` | [#3](https://github.com/ibrhmyi/pmit/pull/3) | draft |

## 1. Dataset v2.1
- Branch / folder: `devin/pmit-v2.1`, `dataset/build/v2_1`, amendments A71-A85
- PR: [#2](https://github.com/ibrhmyi/pmit/pull/2) (draft)
- Done: A71-A77 pre-registered. Items a, b, c and f merged into the branch after hostile review. Verified minute-level news times now cover 6 of 26 independent groups. Unreliable cuts went from 356 to 316. The new-case sweep found 0 new case groups and staged 1 claim. 0 of 5 handles resolved.
- Not done: money graph (d), Kalshi 1-minute bars (e), rebuild/determinism/baselines, CHANGELOG/CODEBOOK/MANIFEST, evaluable folds before/after
- Blockers: the sweep is incomplete because sources returned 403/429

## 2. Research paper
- Branch / folder: `devin/pmit-paper`, `research/`
- PR: [#5](https://github.com/ibrhmyi/pmit/pull/5) (ready for review, out of draft)
- Done: registry written before analysis. Studies a-d and appendices e-f use a cluster bootstrap over `benchmark_group_id`, with and without the two dominant clusters. 18-page PDF at `research/paper/pmit_paper.pdf`. A hostile-referee audit raised 12 major and 6 minor objections, all addressed. 0 personal-name hash hits. 7 local tests pass. The PR body is in final done/not done/limitations form, and GitHub CI is green.
- Not done: final numbers not yet rerun on the WS1 v2.1 branch (pending WS1)
- Blockers: none. Vercel fails on main too (listed under limitations).

## 3. Case explorer and forward-test logger
- Branch / folder: `devin/pmit-app`, `app/`
- PR: [#4](https://github.com/ibrhmyi/pmit/pull/4) (draft)
- Done: 111 case pages, Pages CI and the resolution/hit-rate report. Public output passes the wallet-provenance, withheld-name and private-log audits. Hostile-review fixes made: back navigation, aggregate-only public evidence, private raw scores. 148 dataset tests and 32 app tests pass locally. Desktop and mobile browser regression passed, with a recorded walkthrough.
- Not done: the 2-hour live capture is still running. Hosted Pages waits on a merge, which is out of scope for this run.
- Blockers: the Polymarket v1 API returns 410, so it uses public v2. Exact Gate 1 is left NULL because changing it would need an A16.1 change. CI is unverified for now because of the GitHub API rate limit.

## 4. LLM intake and second opinion
- Branch / folder: `devin/pmit-llm`, `llm/` and `dataset/tools/intake`, amendments A86-A95
- PR: [#3](https://github.com/ibrhmyi/pmit/pull/3) (draft)
- Done: Gemini re-extraction of the 54 + 40 blind-kit rows.
  - Evidence-grade agreement: 69.7% for v1.5, 92.9% for v2.
  - Market agreement: 10.2% for v1.5 (after a scorer fix; 0.0% without the excluded groups), 54.8% for v2.
  - 213 disagreements filed for human review.
  - The early-knowledge table ships as a category-level heuristic (98.5% of the 200-row sample is template-tagged).
  - The weekly intake Action is in place. It ran once for real and staged 1 CFTC candidate.
  - Hostile-review fixes pushed for all 4 blockers.
- Not done: PR body, CI check and moving out of draft (pending the rate-limit reset)
- Blockers: GitHub API rate limit. **Human check:** earlier commits contain source URLs with names in them, so the PR must be squash-merged or the branch rewritten.

## Update log
- 2026-12-05 19:57 UTC: skeleton created.
- 2026-12-05 20:02 UTC: hour 0 update; all four draft PRs open.
- 2026-12-05 21:00 UTC: hour 1 update; WS2 PR out of draft.

# PMIT orchestration status

Branch: `devin/pmit-status`. Updated hourly by the orchestrator. Do not merge to main.

Last updated: 2026-12-06 17:25 UTC (WS4 review fixes)

| # | Workstream | Branch | PR | State |
|---|------------|--------|----|-------|
| 1 | Dataset v2.1 | `devin/pmit-v2.1` | [#2](https://github.com/ibrhmyi/pmit/pull/2) | draft |
| 2 | Research paper | `devin/pmit-paper` | [#5](https://github.com/ibrhmyi/pmit/pull/5) | ready for review |
| 3 | Case explorer and forward-test logger | `devin/pmit-app` | [#4](https://github.com/ibrhmyi/pmit/pull/4) | draft |
| 4 | LLM intake and second opinion | `devin/pmit-llm` | [#3](https://github.com/ibrhmyi/pmit/pull/3) | ready for review |

## 1. Dataset v2.1
- Branch / folder: `devin/pmit-v2.1`, `dataset/build/v2_1`, amendments A71-A85
- PR: [#2](https://github.com/ibrhmyi/pmit/pull/2) (draft)
- Done: A71-A77 pre-registered. Items a, b, c and f merged into the branch after hostile review. Verified minute-level news times now cover 6 of 26 independent groups. Unreliable cuts went from 356 to 316. The new-case sweep found 0 new case groups and staged 1 claim. 0 of 5 handles resolved.
- Not done: money graph (d), Kalshi 1-minute bars (e), rebuild/determinism/baselines, CHANGELOG/CODEBOOK/MANIFEST, evaluable folds before/after
- Blockers: the sweep is incomplete because sources returned 403/429

## 2. Research paper
- Branch / folder: `devin/pmit-paper`, `research/`
- PR: [#5](https://github.com/ibrhmyi/pmit/pull/5) (ready for review at `265b0c4`)
- Done: all 6 figures redesigned. Study C ratio label fixed (Claimed/Observed). 18-page PDF rebuilt. Scripts, tests and name scans pass, and GitHub Actions is green.
- Not done: final numbers not yet rerun on v2.1 (waiting on WS1)
- Blockers: none. Limitation: Vercel fails, and it fails on main too.

## 3. Case explorer and forward-test logger
- Branch / folder: `devin/pmit-app`, `app/`
- PR: [#4](https://github.com/ibrhmyi/pmit/pull/4) (draft)
- Done: 111 case pages, Pages CI and the resolution/hit-rate report. Public output passes the wallet-provenance, withheld-name and private-log audits. Hostile-review fixes made: back navigation, aggregate-only public evidence, private raw scores. 148 dataset tests and 32 app tests pass locally. Desktop and mobile browser regression passed, with a recorded walkthrough.
- Not done: the 2-hour live capture is still running. Hosted Pages waits on a merge, which is out of scope for this run.
- Blockers: the Polymarket v1 API returns 410, so it uses public v2. Exact Gate 1 is left NULL because changing it would need an A16.1 change. CI is unverified for now because of the GitHub API rate limit.

## 4. LLM intake and second opinion
- Branch / folder: `devin/pmit-llm`, `llm/` and `dataset/tools/intake`, amendments A86-A95
- PR: [#3](https://github.com/ibrhmyi/pmit/pull/3) (out of draft, final body written)
- Done:
  - Agreement comparison artifacts fixed: market event 65%, date 87%, side 67%, over only 3 groups. Wallet can't be scored.
  - Paraphrase metric dropped.
  - SEC RSS intake added (a live rerun found no new candidates); now off by default because it isn't preregistered.
  - A 200-market one-by-one pilot retag agrees 96.0% with the template tags.
  - Devin Review found 6 bugs, all fixed:
    - Intake no longer loses new candidates while an intake PR is open.
    - Intake no longer requeues candidates a reviewer moved.
    - Rebuilds keep human review entries.
    - Event dates no longer count as contract deadlines, so v1.5 exact-contract agreement is now 0/9 comparable rows.
  - GitHub CI passes.
- Not done: human review of the pilot, so the full early-knowledge table stays a category-level heuristic
- Blockers: none. Vercel still fails, and it fails on main too. **Human check: SQUASH MERGE ONLY**, because earlier commits contain URLs with names in them.

## Update log
- 2026-12-05 19:57 UTC: skeleton created.
- 2026-12-05 20:02 UTC: hour 0 update; all four draft PRs open.
- 2026-12-05 21:00 UTC: hour 1 update; WS2 PR out of draft.
- 2026-12-06 17:10 UTC: post-critique update for WS2 and WS4; WS1 and WS3 still in progress, unchanged.
- 2026-12-06 17:25 UTC: WS4 Devin Review fixes (6 bugs) recorded.

# PMITC lead guides

Everything a lead agent needs to take PMITC (the open dataset of documented suspected insider trading on prediction markets) to its final release. These guides were written by the previous reviewer/planner (Claude) and handed over on 2026-12-01.

Read in this order:

1. **LEAD_AGENT_PROMPT.md**: the lead's brief. Goal, standards, where everything lives, the first audits, the roadmap to v2.0, what only the owner can do, and how to run sub-agents.
2. **REVIEW_STATUS.md**: the running review log: the current state, every audit with its findings, every decision and the reasons. It is the most recent source; it overrides the other guides where they differ. Keep it updated.
3. **HANDOFF_REVIEWER.md**: project history up to run 11, and the 7 audit checks to rerun on every release.
4. **V2_COVERAGE_PLAN.md**: the plan for v2.0 (more wallet-level cases, aimed at detection) and the definition of done for "most comprehensive and correct".
5. **V2_SEARCHER_PROMPT.md**: the prompts used for the two blind case searchers (A and B).
6. **audit_release.py**: an independent audit of a release. It recomputes the checks from the parquet files and trusts nothing in an agent report. Usage: `python3 -I docs/pmitc-lead/audit_release.py <repo>/dataset <previous release commit>`.

Where the work is (branches of this repo):

- `claude/pmitc-v1`: the dataset (folder `dataset/`): protocol, build, release, logs, tests.
- `claude/pmitc-v2-search` and `claude/pmitc-v2-search-b`: the two v2 case sweeps.
- `claude/pmitc-v2-merge`: the merged and adjudicated v2 staging tables.
- `claude/pmitc-release-prep`: blind-check kits, money-graph code, licence findings, ethics/takedown drafts, upload checklists.

Course materials for the owner's CP191 class (seminar guide, proposal, coursework) are deliberately not in this public repo.

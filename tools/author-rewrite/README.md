# Author rewrite: every commit authored by the owner

Owner's request (2026-12-01): no commit in this repository should show Claude as author or co-author.

Done on 2026-12-01: the 8 idle branches were rewritten and force-pushed (claude/pmitc-v2-search, claude/pmitc-v2-search-b, claude/pmitc-dataset, claude/laughing-clarke-xotayh, claude/hopeful-mendel-tado7n, claude/sleepy-carson-rpmyz7, claude/elegant-babbage-qchaxv, claude/peaceful-gauss-q31p61). Each got one commit on top that replaces the old commit IDs cited in its text files; the old -> new map is COMMIT_ID_MAP.csv.

Still to do (the cut-over): the branches an agent was working on at the time (main, claude/pmitc-v1, claude/pmitc-v2-merge, claude/pmitc-release-prep, lead/status-updates). Run this only while no agent is pushing:

    pip install git-filter-repo
    DRY_RUN=1 bash tools/author-rewrite/cutover.sh   # report only
    bash tools/author-rewrite/cutover.sh             # rewrite and force-push

The rewrite is deterministic (the same commit always gets the same new ID, checked twice), keeps all dates (so the pre-registration order stays provable), and only pushes a branch that still has a Claude-authored commit, with a lease (a branch that moved after the script cloned it is not overwritten). After it runs, every agent must re-clone, or save its unpushed work and run `git fetch origin && git reset --hard origin/<branch>`.

What it can't remove: GitHub keeps the commits of the merged pull request #1 under that pull request, and old commit IDs stay reachable by direct URL until GitHub garbage-collects them. Only GitHub Support can purge those.

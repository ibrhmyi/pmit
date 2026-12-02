#!/usr/bin/env bash
# One-step cut-over: rewrite every branch of ibrhmyi/insider that still has commits authored by
# "Claude <noreply@anthropic.com>", fix cited commit IDs in text files with one commit on top, and
# force-push each changed branch with a lease (a branch that moved since the clone is NOT overwritten).
# Run it while no agent is pushing. Requires: git, python3, git-filter-repo (pip install git-filter-repo).
# Usage: bash cutover.sh            (push)
#        DRY_RUN=1 bash cutover.sh  (report only)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO=https://github.com/ibrhmyi/insider
ID="ibrahim yildiz"; EM="109216827+ibrhmyi@users.noreply.github.com"
W="$(mktemp -d)"; echo "workdir $W"
git clone -q --mirror "$REPO" "$W/old"
cp -a "$W/old" "$W/m"
bash "$HERE/rewrite_authors.sh" "$W/m" >/dev/null 2>&1
git -C "$W/m" remote add origin "$REPO" >/dev/null 2>&1 || true
# combined map: earlier rewrite (this folder) + this run
{ tail -n +2 "$HERE/COMMIT_ID_MAP.csv"; awk 'NR>1 && $1!=$2 && $2!~/^0+$/ {print $1","$2}' "$W/m/filter-repo/commit-map"; } | sort -u > "$W/map.body"
( echo "old_commit,new_commit"; cat "$W/map.body" ) > "$W/COMMIT_ID_MAP.csv"
awk -F, 'NR>1{print $1" "$2}' "$W/COMMIT_ID_MAP.csv" | (echo "old new"; cat) > "$W/commit-map.txt"
for ref in $(git -C "$W/m" for-each-ref --format='%(refname)' refs/heads); do
  b="${ref#refs/heads/}"
  old="$(git -C "$W/old" rev-parse "$ref")"; new="$(git -C "$W/m" rev-parse "$ref")"
  [ "$old" = "$new" ] && { echo "unchanged $b"; continue; }
  [ -n "$(git -C "$W/old" log -1 --format=%H --author='noreply@anthropic.com' "$ref")" ] || { echo "no Claude commits, skipped $b"; continue; }
  wt="$W/wt_$(echo "$b" | tr '/' '_')"
  git -C "$W/m" worktree add -q --detach "$wt" "$new"
  python3 -I "$HERE/fix_cited_ids.py" "$wt" "$W/commit-map.txt" | tail -1
  mkdir -p "$wt/docs/pmitc-lead"; cp "$W/COMMIT_ID_MAP.csv" "$wt/docs/pmitc-lead/COMMIT_ID_MAP.csv"
  git -C "$wt" add -A
  if ! git -C "$wt" diff --cached --quiet; then
    GIT_AUTHOR_NAME="$ID" GIT_AUTHOR_EMAIL="$EM" GIT_COMMITTER_NAME="$ID" GIT_COMMITTER_EMAIL="$EM" \
      git -C "$wt" commit -q -m "Update cited commit IDs after the author rewrite (old -> new map in docs/pmitc-lead/COMMIT_ID_MAP.csv)"
  fi
  tip="$(git -C "$wt" rev-parse HEAD)"
  echo "$b ${old:0:7} -> ${tip:0:7}"
  if [ "${DRY_RUN:-0}" != 1 ]; then
    git -C "$W/m" push -q --force-with-lease="$ref:$old" origin "$tip:$ref"
  fi
done
echo "done. Every agent must now re-clone or run: git fetch origin && git reset --hard origin/<branch> (after saving any unpushed work)."

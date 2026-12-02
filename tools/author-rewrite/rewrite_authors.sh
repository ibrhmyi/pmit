#!/usr/bin/env bash
# Deterministic author rewrite for ibrhmyi/insider.
# Every commit authored/committed by "Claude <noreply@anthropic.com>" becomes
# "ibrahim yildiz <109216827+ibrhmyi@users.noreply.github.com>"; Claude co-author and
# session trailer lines are removed from messages. Dates are kept, so the order of
# pre-registered amendments stays provable. Same input -> same new commit IDs.
# Usage: rewrite_authors.sh <path to a fresh `git clone --mirror`>
set -euo pipefail
M="$1"
MAP="$(mktemp)"
printf 'ibrahim yildiz <109216827+ibrhmyi@users.noreply.github.com> Claude <noreply@anthropic.com>\n' > "$MAP"
git -C "$M" filter-repo --force --mailmap "$MAP" --message-callback '
import re
keep = [l for l in message.split(b"\n") if not re.match(rb"^(Co-Authored-By: Claude|Claude-Session: )", l)]
return b"\n".join(keep).rstrip(b"\n") + b"\n"
'
rm -f "$MAP"

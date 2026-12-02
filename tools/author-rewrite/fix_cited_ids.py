"""Replace old commit IDs cited in text files with their rewritten IDs (whole hex tokens of 7-40 chars,
not preceded by 0x, that are the prefix of exactly one old commit). Usage: fix_cited_ids.py <worktree> <commit-map>"""
import os, re, sys, collections
wt, cmap = sys.argv[1], sys.argv[2]
pairs = [l.split() for l in open(cmap).read().splitlines()[1:]]
old = {o: n for o, n in pairs if o != n and set(n) != {"0"}}
olds = sorted(old)
TEXT = (".md", ".csv", ".json", ".py", ".txt", ".yaml", ".yml", ".tsv", ".ipynb", ".sh", ".cff", ".tex", ".html")
tok = re.compile(r"(?<![0-9a-fA-Fx])([0-9a-f]{7,40})(?![0-9a-fA-F])")
def lookup(t):
    import bisect
    i = bisect.bisect_left(olds, t); m = []
    while i < len(olds) and olds[i].startswith(t): m.append(olds[i]); i += 1
    return m[0] if len(m) == 1 else None
changed = collections.Counter()
for root, dirs, files in os.walk(wt):
    if ".git" in root.split(os.sep): continue
    for f in files:
        if not f.endswith(TEXT) or f == "COMMIT_ID_MAP.csv": continue
        p = os.path.join(root, f)
        try: s = open(p, encoding="utf-8").read()
        except (UnicodeDecodeError, OSError): continue
        def rep(m):
            t = m.group(1); o = lookup(t)
            if not o: return t
            changed[p] += 1; return old[o][:len(t)]
        s2 = tok.sub(rep, s)
        if s2 != s: open(p, "w", encoding="utf-8").write(s2)
for p, n in sorted(changed.items()): print(n, os.path.relpath(p, wt))
print("files", len(changed), "replacements", sum(changed.values()))

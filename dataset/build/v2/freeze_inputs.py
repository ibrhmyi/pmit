"""Phase B.1 (A66): fetches the frozen v2 metadata from a commit of claude/pmitc-v2-merge (read only), verifies every input's SHA-256
against dataset/v2/merged/FREEZE_MANIFEST_V2_META.json and records the commit SHA and hashes in logs/v2_input_freeze.json.
The files are extracted with `git archive` into out/v2/inputs/<sha>/ (gitignored); nothing under dataset/v2/ is edited.
Usage: python3 build/v2/freeze_inputs.py <commit-ish> [--dry-run]
  --dry-run: scaffold check only: writes logs/v2_input_freeze_dryrun.json (never v2_input_freeze.json); no freeze manifest required."""
import hashlib, io, json, os, subprocess, sys, tarfile

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
REPO = os.path.abspath(os.path.join(D, ".."))
ref = sys.argv[1]; DRY = "--dry-run" in sys.argv
sha = subprocess.check_output(["git", "-C", REPO, "rev-parse", ref], text=True).strip()
OUT = os.path.join(D, "out", "v2", "inputs", sha); os.makedirs(OUT, exist_ok=True)
tar = subprocess.check_output(["git", "-C", REPO, "archive", sha, "dataset/v2/merged"])
with tarfile.open(fileobj=io.BytesIO(tar)) as t:
    for m in t.getmembers():
        if m.isfile():
            p = os.path.join(OUT, os.path.relpath(m.name, "dataset/v2/merged"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "wb").write(t.extractfile(m).read())
h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
files = sorted(os.path.relpath(os.path.join(r, f), OUT) for r, _, fs in os.walk(OUT) for f in fs)
got = {f: h(os.path.join(OUT, f)) for f in files}
MANF = os.path.join(OUT, "FREEZE_MANIFEST_V2_META.json")
rec = dict(source_branch="origin/claude/pmitc-v2-merge", ref=ref, commit=sha, extracted_to=os.path.relpath(OUT, D),
           files={f: dict(sha256=v, bytes=os.path.getsize(os.path.join(OUT, f))) for f, v in got.items()})
if os.path.exists(MANF):
    man = json.load(open(MANF))
    ent = man.get("files", man.get("inputs", []))
    nm = lambda e: (e.get("path") or e.get("file") or e.get("name")).split("dataset/v2/merged/")[-1]  # manifest key: path / file / name
    want = {nm(e): e["sha256"] for e in ent} if isinstance(ent, list) else {k.split("dataset/v2/merged/")[-1]: (v["sha256"] if isinstance(v, dict) else v) for k, v in ent.items()}
    bad = {f: dict(manifest=w, observed=got.get(f)) for f, w in want.items() if got.get(f) != w}
    rec.update(status="frozen_verified" if not bad else "MISMATCH", manifest_sha256=h(MANF), n_manifest_files=len(want), mismatches=bad,
               not_in_manifest=sorted(set(got) - set(want) - {"FREEZE_MANIFEST_V2_META.json"}))
elif DRY:
    rec.update(status="not_frozen", note="dry run: FREEZE_MANIFEST_V2_META.json not present at this commit; hashes recorded for the scaffold check only")
else:
    sys.exit(f"no FREEZE_MANIFEST_V2_META.json at {sha}; Phase B waits for Agent 1's freeze (use --dry-run for the scaffold)")
log = os.path.join(D, "logs", "v2_input_freeze_dryrun.json" if DRY else "v2_input_freeze.json")  # the real record is written only without --dry-run (Phase B.1)
json.dump(rec, open(log, "w"), indent=1)
print(rec["status"], sha, len(got), "files ->", os.path.relpath(log, D))
if rec["status"] == "MISMATCH":
    sys.exit(1)

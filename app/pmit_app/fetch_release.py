"""Copy read-only release into app/.private and fetch missing public HF files.

Used for the pre-existing dataset test suite, not required by the explorer.
All download bytes are checked against the repository's release manifest.
"""
import concurrent.futures
import hashlib
import json
import shutil
import urllib.request
from pathlib import Path

from .build import REPO, ROOT


def main():
    source = REPO / "dataset/release"
    target = ROOT / ".private/release-test"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, target, dirs_exist_ok=True)
    entries = json.loads((source / "MANIFEST.json").read_text())["files"]

    def fetch(entry):
        relative = Path(entry["path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("unsafe manifest path")
        destination = target / relative
        if destination.exists():
            current = hashlib.sha256()
            with destination.open("rb") as existing:
                while chunk := existing.read(1024 * 1024):
                    current.update(chunk)
            if current.hexdigest() == entry["sha256"]:
                return
        destination.parent.mkdir(parents=True, exist_ok=True)
        url = "https://huggingface.co/datasets/ibrhmyi/pmit/resolve/main/" + relative.as_posix()
        digest = hashlib.sha256()
        temporary = destination.with_name(destination.name + ".download")
        with urllib.request.urlopen(url, timeout=120) as response, temporary.open("wb") as out:
            while chunk := response.read(1024 * 1024):
                digest.update(chunk)
                out.write(chunk)
        if digest.hexdigest() != entry["sha256"]:
            raise ValueError(f"release hash mismatch: {relative}")
        temporary.replace(destination)
        print(f"Verified {relative}", flush=True)

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(fetch, entries))
    print(target)


if __name__ == "__main__":
    main()

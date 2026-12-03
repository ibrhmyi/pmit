#!/usr/bin/env python3
"""Pre-upload SHA-256 verification for PMITC upload copies (HF, Kaggle, Zenodo zip).

Recomputes streaming SHA-256 hashes of every file in:
  - HF upload directory       (upload/hf/ or release/upload/hf/)
  - Kaggle upload directory   (upload/kaggle/ or release/upload/kaggle/)
  - Zenodo zip archive        (upload/zenodo/pmitc-v<VER>.zip + .sha256)

against dataset/release/MANIFEST.json (or --manifest) and FAILS LOUDLY (exit 1)
on any mismatch, missing file, corrupt zip member, or v1.4.x release guard.

Note: Re-run this script AFTER run 14 pushes v1.5.0 and upload_copies.py has
regenerated the upload copies. Do NOT upload v1.4.

Usage:
  python3 dataset/release_prep/verify_upload.py
  python3 dataset/release_prep/verify_upload.py --manifest dataset/release/MANIFEST.json --upload-root dataset/upload
  python3 dataset/release_prep/verify_upload.py --release-only   # check dataset/release/ itself before upload_copies.py
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.abspath(os.path.join(HERE, ".."))
DEFAULT_MANIFEST = os.path.join(DATASET_DIR, "release", "MANIFEST.json")
CHUNK_SIZE = 8 * 1024 * 1024  # 8 MiB streaming chunks


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            buf = f.read(CHUNK_SIZE)
            if not buf:
                break
            h.update(buf)
    return h.hexdigest()


def sha256_zip_member(zf: zipfile.ZipFile, member: str) -> str:
    h = hashlib.sha256()
    with zf.open(member, "r") as f:
        while True:
            buf = f.read(CHUNK_SIZE)
            if not buf:
                break
            h.update(buf)
    return h.hexdigest()


def resolve_upload_root(explicit: str | None) -> str | None:
    if explicit:
        return explicit
    for cand in (
        os.path.join(DATASET_DIR, "release", "upload"),
        os.path.join(DATASET_DIR, "upload"),
    ):
        if os.path.isdir(cand):
            return cand
    return None


def flat_name(rel_path: str) -> str:
    return rel_path.replace("/", "__")


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Verify SHA-256 hashes of PMITC upload copies against MANIFEST.json."
    )
    ap.add_argument("--manifest", default=DEFAULT_MANIFEST, help="Path to MANIFEST.json")
    ap.add_argument(
        "--upload-root",
        default=None,
        help="Upload root containing hf/, kaggle/, zenodo/ (auto-detects release/upload or dataset/upload)",
    )
    ap.add_argument("--hf-dir", default=None, help="Explicit path to HF upload folder")
    ap.add_argument("--kaggle-dir", default=None, help="Explicit path to Kaggle upload folder")
    ap.add_argument("--zenodo-zip", default=None, help="Explicit path to Zenodo .zip archive")
    ap.add_argument(
        "--release-only",
        action="store_true",
        help="Verify the source release/ directory against MANIFEST.json only (skip upload copies)",
    )
    ap.add_argument(
        "--allow-v14",
        action="store_true",
        help="Override the v1.4 upload guard (for dry-run testing ONLY — do NOT upload v1.4!)",
    )
    args = ap.parse_args()

    errors: list[str] = []

    if not os.path.exists(args.manifest):
        print(f"FAIL: MANIFEST.json not found at {args.manifest}", file=sys.stderr)
        return 1

    with open(args.manifest, encoding="utf-8") as f:
        manifest = json.load(f)

    version = str(manifest.get("version", ""))
    package_name = str(manifest.get("package", "release"))
    manifest_sha = sha256_file(args.manifest)
    release_dir = os.path.dirname(os.path.abspath(args.manifest))
    entries = manifest.get("files", [])

    print("=" * 74)
    print(f"PMITC PRE-UPLOAD VERIFICATION — version={version} package={package_name}")
    print(f"Manifest : {args.manifest} ({len(entries)} files)")
    print("=" * 74)

    # Guard against accidentally uploading v1.4 instead of v1.5.0+
    if version.startswith("1.4") and not args.allow_v14:
        errors.append(
            f"BLOCKED VERSION GUARD: MANIFEST.json version is '{version}'. "
            "Do NOT upload v1.4! Wait for run 14 to push v1.5.0, rebuild upload copies, "
            "and re-run verify_upload.py. (Pass --allow-v14 ONLY for local script testing.)"
        )

    # 0. Verify source release/ directory itself
    print("\n[1/4] Checking source release directory against MANIFEST.json...")
    rel_ok = 0
    for item in entries:
        rel = item["path"]
        expected = item["sha256"]
        p = os.path.join(release_dir, rel)
        if not os.path.exists(p):
            errors.append(f"[release] MISSING: {p}")
            continue
        actual = sha256_file(p)
        if actual != expected:
            errors.append(f"[release] SHA256 MISMATCH: {rel} expected={expected} actual={actual}")
        else:
            rel_ok += 1
    print(f"  source release: {rel_ok}/{len(entries)} matched")

    if args.release_only:
        return finalize(errors)

    upload_root = resolve_upload_root(args.upload_root)
    hf_dir = args.hf_dir or (os.path.join(upload_root, "hf") if upload_root else None)
    kaggle_dir = args.kaggle_dir or (os.path.join(upload_root, "kaggle") if upload_root else None)
    zenodo_zip = args.zenodo_zip
    if not zenodo_zip and upload_root:
        expected_zip = os.path.join(upload_root, "zenodo", f"pmitc-v{version}.zip")
        if os.path.exists(expected_zip):
            zenodo_zip = expected_zip
        else:
            zips = sorted(glob.glob(os.path.join(upload_root, "zenodo", "*.zip")))
            zenodo_zip = zips[0] if zips else expected_zip

    if not upload_root and not (hf_dir or kaggle_dir or zenodo_zip):
        errors.append(
            "UPLOAD COPIES MISSING: neither dataset/release/upload/ nor dataset/upload/ exists. "
            "Run `python3 dataset/build/v1/upload_copies.py` after v1.5.0 is built, then re-run verify_upload.py."
        )
        return finalize(errors)

    # 1. Check Hugging Face upload copy
    print(f"\n[2/4] Checking Hugging Face upload copy: {hf_dir}")
    if not hf_dir or not os.path.isdir(hf_dir):
        errors.append(f"[hf] DIRECTORY MISSING: {hf_dir}")
    else:
        hf_ok = 0
        for item in entries:
            rel = item["path"]
            expected = item["sha256"]
            p = os.path.join(hf_dir, rel)
            if not os.path.exists(p):
                errors.append(f"[hf] MISSING: {rel}")
                continue
            actual = sha256_file(p)
            if actual != expected:
                errors.append(f"[hf] SHA256 MISMATCH: {rel} expected={expected} actual={actual}")
            else:
                hf_ok += 1
        hf_man = os.path.join(hf_dir, "MANIFEST.json")
        if not os.path.exists(hf_man):
            errors.append("[hf] MISSING: MANIFEST.json")
        elif sha256_file(hf_man) != manifest_sha:
            errors.append("[hf] SHA256 MISMATCH: MANIFEST.json differs from release/MANIFEST.json")
        print(f"  hf: {hf_ok}/{len(entries)} matched")

    # 2. Check Kaggle upload copy (flat folder-prefixed naming)
    print(f"\n[3/4] Checking Kaggle upload copy: {kaggle_dir}")
    if not kaggle_dir or not os.path.isdir(kaggle_dir):
        errors.append(f"[kaggle] DIRECTORY MISSING: {kaggle_dir}")
    else:
        kag_ok = 0
        expected_kag = 0
        for item in entries:
            rel = item["path"]
            if rel == "dataset-metadata.json":
                continue
            expected_kag += 1
            expected = item["sha256"]
            fn = flat_name(rel)
            p = os.path.join(kaggle_dir, fn)
            if not os.path.exists(p):
                errors.append(f"[kaggle] MISSING: {fn} (from {rel})")
                continue
            actual = sha256_file(p)
            if actual != expected:
                errors.append(f"[kaggle] SHA256 MISMATCH: {fn} expected={expected} actual={actual}")
            else:
                kag_ok += 1

        kag_man = os.path.join(kaggle_dir, "MANIFEST.json")
        if not os.path.exists(kag_man):
            errors.append("[kaggle] MISSING: MANIFEST.json")
        elif sha256_file(kag_man) != manifest_sha:
            errors.append("[kaggle] SHA256 MISMATCH: MANIFEST.json differs from release/MANIFEST.json")

        kag_meta_path = os.path.join(kaggle_dir, "dataset-metadata.json")
        if not os.path.exists(kag_meta_path):
            errors.append("[kaggle] MISSING: dataset-metadata.json")
        else:
            with open(kag_meta_path, encoding="utf-8") as f:
                km = json.load(f)
            kid = str(km.get("id", ""))
            if "<" in kid or ">" in kid:
                errors.append(f"[kaggle] PLACEHOLDER ID NOT REPLACED in dataset-metadata.json: id={kid!r}")
            res_paths = {r.get("path") for r in km.get("resources", [])}
            for item in entries:
                if item["path"].startswith("data/") and flat_name(item["path"]) not in res_paths:
                    errors.append(f"[kaggle] data file missing from dataset-metadata.json resources: {flat_name(item['path'])}")
            for rp in sorted(res_paths):
                if rp and not os.path.exists(os.path.join(kaggle_dir, rp)):
                    errors.append(f"[kaggle] resource listed in dataset-metadata.json missing on disk: {rp}")
        print(f"  kaggle: {kag_ok}/{expected_kag} matched")

    # 3. Check Zenodo zip archive + .sha256 sidecar
    print(f"\n[4/4] Checking Zenodo zip archive: {zenodo_zip}")
    if not zenodo_zip or not os.path.exists(zenodo_zip):
        errors.append(f"[zenodo] ZIP MISSING: {zenodo_zip}")
    else:
        sidecar = zenodo_zip + ".sha256"
        zip_sha = sha256_file(zenodo_zip)
        if os.path.exists(sidecar):
            recorded = open(sidecar, encoding="utf-8").read().strip().split()[0]
            if recorded != zip_sha:
                errors.append(f"[zenodo] ZIP SIDECAR MISMATCH: sidecar={recorded} actual={zip_sha}")
        else:
            errors.append(f"[zenodo] MISSING SIDECAR: {sidecar}")

        prefix = f"pmitc-v{version}/"
        with zipfile.ZipFile(zenodo_zip, "r") as zf:
            bad_crc = zf.testzip()
            if bad_crc is not None:
                errors.append(f"[zenodo] CORRUPT ZIP MEMBER (CRC failed): {bad_crc}")
            names = set(zf.namelist())
            zen_ok = 0
            for item in entries:
                rel = item["path"]
                expected = item["sha256"]
                member = prefix + rel
                if member not in names:
                    errors.append(f"[zenodo] MISSING IN ZIP: {member}")
                    continue
                actual = sha256_zip_member(zf, member)
                if actual != expected:
                    errors.append(f"[zenodo] SHA256 MISMATCH: {member} expected={expected} actual={actual}")
                else:
                    zen_ok += 1
            man_member = prefix + "MANIFEST.json"
            if man_member not in names:
                errors.append(f"[zenodo] MISSING IN ZIP: {man_member}")
            elif sha256_zip_member(zf, man_member) != manifest_sha:
                errors.append(f"[zenodo] SHA256 MISMATCH: {man_member} differs from release/MANIFEST.json")
        print(f"  zenodo zip: {zen_ok}/{len(entries)} matched (zip sha256={zip_sha[:16]}...)")

    return finalize(errors)


def finalize(errors: list[str]) -> int:
    print("\n" + "=" * 74)
    if errors:
        print(f"VERIFICATION FAILED — {len(errors)} ERROR(S) FOUND:", file=sys.stderr)
        for i, err in enumerate(errors, start=1):
            print(f"  {i}. {err}", file=sys.stderr)
        print("=" * 74)
        return 1
    print("VERIFICATION PASSED — ALL SHA-256 HASHES AND CHECKS MATCH MANIFEST.json.")
    print("=" * 74)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

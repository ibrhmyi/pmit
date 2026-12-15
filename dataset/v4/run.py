"""python -m dataset.v4.run [--refresh-sources] [--require-release]"""

import argparse
from collections import Counter
import json
from pathlib import Path

from .checks.release import check_manifest, gate_one, release_checks
from .direction import decision_rows
from .evaluate import primary_points, task_a, task_b
from .ingest import HERE, build_ledger, read_json, sha256, source_receipts
from .positions import legacy_position_coverage


def write_json(path, value, pretty=True):
    path.write_text(json.dumps(value, indent=2 if pretty else None, sort_keys=True) + "\n")


def write_ledger(path, ledger):
    with path.open("w") as f:
        f.write("{\n")
        for index, (key, value) in enumerate(sorted(ledger.items())):
            if index:
                f.write(",\n")
            f.write(f"  {json.dumps(key)}: ")
            if isinstance(value, list) and value:
                f.write("[\n    " + ",\n    ".join(json.dumps(row, sort_keys=True) for row in value) + "\n  ]")
            else:
                f.write(json.dumps(value, sort_keys=True))
        f.write("\n}\n")


def run(out, refresh=False):
    review = read_json("review.json")
    receipts, inventory = source_receipts(review, refresh)
    ledger = build_ledger(review, receipts, inventory)
    ledger["position_coverage"] = legacy_position_coverage(ledger["legacy_market_reviews"])
    points = list(decision_rows(ledger["verified_markets"], ledger["assertions"],
                                ledger["contradictions"], ledger["freeze_at"]))
    gate = gate_one(ledger, points)
    primary = list(primary_points(points).values())
    out.mkdir(parents=True, exist_ok=True)
    original_review = HERE / "data/review.json"
    if (out / "review.json").resolve() != original_review:
        (out / "review.json").write_bytes(original_review.read_bytes())
    write_json(out / "receipts.json", receipts)
    write_json(out / "ffic_crosswalk.json", inventory)
    write_ledger(out / "ledger.json", ledger)
    write_json(out / "gate1.json", gate)
    manifest = {"version": "4.0-contract.1", "files": {
        rel: sha256(out / rel) for rel in ("review.json", "receipts.json", "ffic_crosswalk.json", "ledger.json", "gate1.json")
    }}
    checks = release_checks(ledger, review, gate, check_manifest(out, manifest))
    write_json(out / "checks.json", checks)
    write_json(out / "evaluation.json", {"task_a": task_a([], primary), "task_b": task_b(primary, [], k=1)})
    for rel in ("checks.json", "evaluation.json"):
        manifest["files"][rel] = sha256(out / rel)
    write_json(out / "MANIFEST.json", manifest)
    return gate, checks, ledger


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "data")
    parser.add_argument("--refresh-sources", action="store_true")
    parser.add_argument("--require-release", action="store_true")
    parser.add_argument("--verify", action="store_true", help="verify existing manifest without a rebuild")
    args = parser.parse_args(argv)
    if args.verify:
        errors = check_manifest(args.out, json.loads((args.out / "MANIFEST.json").read_text()))
        print(f"Manifest: {'FAIL ' + ', '.join(errors) if errors else 'PASS'}")
        return 1 if errors else 0
    gate, checks, ledger = run(args.out, args.refresh_sources)
    print(f"Reviewed: {len(ledger['case_reviews'])} PMIT/sweep cases; {len(ledger['ffic_crosswalk'])} FFIC dispositions")
    for tier, counts in gate["counts"].items():
        print(f"{tier}: YES={counts['YES']} NO={counts['NO']}")
    print(f"Gate 1: {gate['status']} (min={gate['metric']}; need {gate['minimum_per_side']} per side)")
    print("Release checks:", dict(sorted(Counter(c["status"] for c in checks.values()).items())))
    return int(args.require_release and (gate["status"] != "PASS" or any(c["status"] != "PASS" for c in checks.values())))


if __name__ == "__main__":
    raise SystemExit(main())

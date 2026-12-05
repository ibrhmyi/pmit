"""Shared provenance and case-group handling for the workstream outputs."""

import csv
import hashlib
import io
import json
import re
import subprocess
from collections import defaultdict

from build_extractor_inputs import DATA, LLM, MARKETS, market_id, read_csv

EXCLUDED = {"bubblemaps-military-cluster", "zachxbt-axiom-2026-02"}
EXTRACTOR = "Google Gemini 4 Neon (separate Devin child session)"
FALLBACK = "Devin (Cognition AI) agent, underlying model not disclosed"


def frozen_csv(commit, path, header, id_col, expected_ids):
    if not re.fullmatch(r"[0-9a-f]{7,40}", commit):
        raise ValueError("supply the Git commit hash that froze the answers")
    root = LLM.parent
    commit = subprocess.check_output(
        ["git", "rev-parse", "--verify", f"{commit}^{{commit}}"], cwd=root, text=True,
    ).strip()
    rel = path.relative_to(root).as_posix()
    blob = subprocess.check_output(["git", "show", f"{commit}:{rel}"], cwd=root)
    reader = csv.DictReader(io.StringIO(blob.decode("utf-8-sig"), newline=""))
    if reader.fieldnames != list(header):
        raise ValueError(f"Unexpected answer header for {path.name}")
    rows = {}
    for row in reader:
        if None in row or None in row.values() or row[id_col] not in expected_ids or row[id_col] in rows:
            raise ValueError(f"Invalid, duplicate or unknown answer row in {path.name}")
        rows[row[id_col]] = row
    return rows, {"commit": commit, "sha256": hashlib.sha256(blob).hexdigest()}


def case_groups(data=DATA):
    cases, actors = {}, defaultdict(set)
    excluded = set()
    for row in read_csv(data / "cases.csv"):
        group = row["benchmark_group_id"]
        if not group:
            raise ValueError("released case is missing its benchmark group")
        cases[row["case_id"]] = group
        if row["actor_case_id"]:
            actors[row["actor_case_id"]].add(group)
        if EXCLUDED.intersection((row["case_id"], row["split_from_case_id"], group)):
            excluded.add(group)
    if not excluded:
        raise ValueError("named sensitivity groups are missing from the release")
    return cases, actors, excluded


def market_groups(cases, data=DATA):
    groups = defaultdict(set)
    for table, venue, id_col, _, _, _ in MARKETS:
        for row in read_csv(data / f"{table}.csv"):
            if row[id_col]:
                groups[market_id(venue, row[id_col])].add(cases[row["case_id"]])
    return groups


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")

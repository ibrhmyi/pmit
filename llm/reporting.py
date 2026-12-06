"""Shared provenance and case-group handling for the workstream outputs."""

import csv
import hashlib
import io
import json
import re
import subprocess
from collections import defaultdict

from build_extractor_inputs import DATA, LLM, MARKETS, market_id, read_csv, write_csv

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
    rows = read_csv(data / "cases.csv")
    cases = {row["case_id"]: row["benchmark_group_id"] for row in rows}
    if not all(cases.values()):
        raise ValueError("released case is missing its benchmark group")
    cases = merge_market_components(cases, market_groups(cases, data))
    actors = defaultdict(set)
    excluded = set()
    for row in rows:
        group = cases[row["case_id"]]
        if row["actor_case_id"]:
            actors[row["actor_case_id"]].add(group)
        if EXCLUDED.intersection((row["case_id"], row["split_from_case_id"], row["benchmark_group_id"])):
            excluded.add(group)
    if not excluded:
        raise ValueError("named sensitivity groups are missing from the release")
    return cases, actors, excluded


def merge_market_components(cases, markets):
    parents = {group: group for group in cases.values()}

    def root(group):
        while group != parents[group]:
            parents[group] = parents[parents[group]]
            group = parents[group]
        return group

    for groups in markets.values():
        roots = sorted({root(group) for group in groups})
        for group in roots[1:]:
            parents[group] = roots[0]
    return {case: root(group) for case, group in cases.items()}


def market_groups(cases, data=DATA):
    groups = defaultdict(set)
    for table, venue, id_col, _, _, _ in MARKETS:
        for row in read_csv(data / f"{table}.csv"):
            if row[id_col]:
                groups[market_id(venue, row[id_col])].add(cases[row["case_id"]])
    return groups


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_review_csv(path, columns, rows, key_columns, human_columns):
    def index(records):
        result = {}
        for row in records:
            key = tuple(row[column] for column in key_columns)
            if key in result:
                raise ValueError(f"Duplicate review row ID in {path.name}: {key}")
            result[key] = row
        return result

    current = index(rows)
    if path.exists():
        for key, row in index(read_csv(path)).items():
            human = {column: row[column] for column in human_columns if row[column]}
            if human and key not in current:
                raise ValueError(f"Rebuild would remove an annotated row from {path.name}: {key}")
            if human:
                current[key] = current[key] | human
    write_csv(path, columns, current.values())

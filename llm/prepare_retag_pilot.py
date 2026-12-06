"""Reserve a balanced retag pilot without copying market text or old tags."""

import hashlib
from collections import Counter, defaultdict, deque

from build_extractor_inputs import read_csv, write_csv
from prepare_know_early import OUT, cutoff_reason
from reporting import case_groups, market_groups, write_json

PILOT_SIZE, CHUNK_SIZE, SEED = 200, 25, 193


def pick(inputs, groups, n=PILOT_SIZE):
    strata = defaultdict(list)
    for row in inputs:
        if row["public_text_type"] and not cutoff_reason(row):
            gid, = groups[row["input_id"]]
            strata[gid, row["venue"], row["public_text_type"]].append(row)
    priority = lambda value: hashlib.sha256(f"{SEED}:{value}".encode()).digest()
    # Balance case components first; within each component rotate observed venue/text formats.
    by_group = defaultdict(deque)
    for stratum in sorted(strata, key=priority):
        by_group[stratum[0]].append(deque(sorted(strata[stratum], key=lambda r: priority(r["input_id"]))))
    pool = deque(sorted(by_group, key=priority))
    selected = []
    while len(selected) < n and pool:
        gid = pool.popleft()
        queue = by_group[gid]
        stratum = queue.popleft()
        selected.append(stratum.popleft())
        if stratum:
            queue.append(stratum)
        if queue:
            pool.append(gid)
    if len(selected) != n:
        raise ValueError("not enough eligible pilot markets")
    return selected


def main():
    out = OUT / "inputs"
    rows = read_csv(out / "markets.csv")
    cases, _, excluded = case_groups()
    groups = market_groups(cases)
    selection = pick(rows, groups)
    fields = ("input_id", "venue", "public_text_type", "market_open_utc")
    for offset in range(0, PILOT_SIZE, CHUNK_SIZE):
        write_csv(out / f"retag_chunk_{offset // CHUNK_SIZE + 1:02d}.csv", fields,
                  [{field: row[field] for field in fields} for row in selection[offset:offset + CHUNK_SIZE]])
    scopes = {"all": selection, "without_named_groups": [
        row for row in selection if not groups[row["input_id"]] & excluded
    ]}
    write_json(OUT / "retag_pilot_coverage.json", {
        "seed": SEED, "chunk_size": CHUNK_SIZE, **{
            scope: {"markets": len(selected),
                    "n_case_groups": len({gid for row in selected for gid in groups[row["input_id"]]}),
                    "by_venue": dict(Counter(r["venue"] for r in selected)),
                    "by_text_type": dict(Counter(r["public_text_type"] for r in selected))}
            for scope, selected in scopes.items()
        },
    })
    print(f"Reserved {PILOT_SIZE} markets in {PILOT_SIZE // CHUNK_SIZE} chunks")


if __name__ == "__main__":
    main()

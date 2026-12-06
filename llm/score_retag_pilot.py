"""Compare the frozen market-specific pilot with the category heuristic."""

from collections import Counter, defaultdict
from difflib import SequenceMatcher
from hashlib import sha256
from itertools import combinations
import re
from statistics import mean

from build_extractor_inputs import DATASET, contains_withheld_name, read_csv
from prepare_know_early import FIELDS, OUT, TAGS, cutoff_reason
from prepare_retag_pilot import CHUNK_SIZE, PILOT_SIZE
from reporting import EXTRACTOR, case_groups, frozen_csv, market_groups, write_json, write_review_csv

FREEZE = "e28d4d06761f9e2e4ff84e2c7b2819daa261c96b"
NEAR_DUPLICATE_THRESHOLD = 0.80
CATEGORIES = (*TAGS, "abstained")
REVIEW_FIELDS = (
    "input_id", "venue", "public_text_type", "template_tag", "template_basis", "pilot_tag", "pilot_basis",
    "comparison", "included_without_named_groups", "human_adjudication",
)


def validate_answers(answers, inputs, hashes):
    if set(answers) != set(inputs):
        raise ValueError("Retag answers must cover exactly the pilot manifest")
    for key, row in answers.items():
        market = inputs[key]
        if cutoff_reason(market) or not market["public_text_type"]:
            raise ValueError(f"Ineligible pilot market: {key}")
        if row["tag"] not in (*TAGS, "") or not row["basis"].strip():
            raise ValueError(f"Invalid tag or missing basis: {key}")
        if contains_withheld_name(row["basis"], hashes):
            raise ValueError(f"Withheld-name hash match: {key}")


def basis_audit(answers):
    bases = {key: row["basis"] for key, row in answers.items()}
    tokens = {key: re.findall(r"[^\W_]+", basis.casefold()) for key, basis in bases.items()}
    pairs = []
    for (left, a), (right, b) in combinations(sorted(tokens.items()), 2):
        similarity = SequenceMatcher(None, a, b, autojunk=False).ratio()
        if similarity >= NEAR_DUPLICATE_THRESHOLD:
            pairs.append({"input_ids": [left, right], "similarity": round(similarity, 4)})
    return {
        "distinct_bases": len(set(bases.values())),
        "distinct_normalized_bases": len({tuple(words) for words in tokens.values()}),
        "near_duplicate_threshold": NEAR_DUPLICATE_THRESHOLD,
        "near_duplicate_method": "SequenceMatcher ratio on casefolded word tokens (punctuation ignored)",
        "near_duplicate_pairs": pairs,
        "near_duplicate_rows": len({key for pair in pairs for key in pair["input_ids"]}),
    }


def compare_rows(answers, template, inputs, groups, excluded):
    rows = []
    for key, market in inputs.items():
        pilot, old = answers[key], template[key]
        group, = groups[key]
        a, b = old["tag"], pilot["tag"]
        if old["cutoff_reason"] or a not in (*TAGS, "") or old["status"] not in {"tagged", "abstained"}:
            raise ValueError(f"No eligible template comparison for market: {key}")
        comparison = (
            ("match" if a == b else "disagree") if a and b else
            "template_only" if a else "pilot_only" if b else "both_abstained"
        )
        rows.append(dict(
            input_id=key, venue=market["venue"], public_text_type=market["public_text_type"],
            template_tag=a, template_basis=old["basis"], pilot_tag=b, pilot_basis=pilot["basis"],
            comparison=comparison, included_without_named_groups=group not in excluded, human_adjudication="",
        ))
    return rows


def summarize(rows, groups):
    paired = defaultdict(list)
    counts = {key: Counter(row[key] or "abstained" for row in rows) for key in ("template_tag", "pilot_tag")}
    for row in rows:
        if row["comparison"] in {"match", "disagree"}:
            group, = groups[row["input_id"]]
            paired[group].append(row["comparison"] == "match")
    n_paired = sum(map(len, paired.values()))
    matches = sum(map(sum, paired.values()))
    return {
        "markets": len(rows),
        "n_case_groups": len({group for row in rows for group in groups[row["input_id"]]}),
        "paired_tag_agreement": {
            "markets": n_paired, "n_case_groups": len(paired), "matching_markets": matches,
            "row_agreement": matches / n_paired if n_paired else None,
            "case_group_mean_agreement": mean(map(mean, paired.values())) if paired else None,
        },
        "comparison_counts": dict(Counter(row["comparison"] for row in rows)),
        "tag_distribution": {
            category: {
                "template_markets": counts["template_tag"][category],
                "pilot_markets": counts["pilot_tag"][category],
                "pilot_minus_template_markets": counts["pilot_tag"][category] - counts["template_tag"][category],
            }
            for category in CATEGORIES
        },
    }


def main():
    chunks = [read_csv(OUT / "inputs" / f"retag_chunk_{index:02d}.csv")
              for index in range(1, PILOT_SIZE // CHUNK_SIZE + 1)]
    ids = [row["input_id"] for chunk in chunks for row in chunk]
    if any(len(chunk) != CHUNK_SIZE for chunk in chunks) or len(set(ids)) != PILOT_SIZE:
        raise ValueError("Invalid retag pilot manifest size or duplicate market")
    markets = {row["input_id"]: row for row in read_csv(OUT / "inputs/markets.csv")}
    inputs = {key: markets[key] for key in ids}
    for row in (row for chunk in chunks for row in chunk):
        if any(inputs[row["input_id"]][key] != value for key, value in row.items()):
            raise ValueError(f"Retag manifest does not match the market index: {row['input_id']}")
    path = OUT / "retag_answers.csv"
    answers, freeze = frozen_csv(FREEZE, path, FIELDS, "input_id", inputs)
    if sha256(path.read_bytes()).hexdigest() != freeze["sha256"]:
        raise ValueError("Local retag answers differ from the freeze")
    hashes = set((DATASET / "tests/name_hashes.txt").read_text().splitlines())
    validate_answers(answers, inputs, hashes)
    template = {row["input_id"]: row for row in read_csv(OUT / "tags.csv")}
    cases, _, excluded = case_groups()
    groups = market_groups(cases)
    rows = compare_rows(answers, template, inputs, groups, excluded)
    write_review_csv(OUT / "retag_human_review.csv", REVIEW_FIELDS, rows, ("input_id",), ("human_adjudication",))
    write_json(OUT / "retag_pilot.json", {
        "extractor": EXTRACTOR, "freeze": freeze,
        "verification": {"cutoff_eligible_markets": len(inputs), "withheld_name_hash_hits": 0,
                         **basis_audit(answers)},
        "all": summarize(rows, groups),
        "without_named_groups": summarize([row for row in rows if row["included_without_named_groups"]], groups),
    })
    print(f"Verified and compared {len(rows)} frozen retag answers")


if __name__ == "__main__":
    main()

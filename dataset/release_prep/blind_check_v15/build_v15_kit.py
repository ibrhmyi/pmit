#!/usr/bin/env python3
"""Build the PMITC v1.5 blind re-extraction kit from logs/blind_check_sample.csv.

Reads:
  dataset/logs/blind_check_sample.csv  (18 claims + 36 claim_positions rows)
  dataset/release/data/claims.csv
  dataset/release/data/claim_positions.csv
  dataset/release/data/markets.csv
  dataset/release/data/claim_wallet_links.csv

Writes:
  dataset/release_prep/blind_check_v15/form.csv   (blind form: item_id, section, source_url + empty fields)
  dataset/release_prep/blind_check_v15/key.csv    (our extracted values, kept separately)

Usage:
  python3 dataset/release_prep/blind_check_v15/build_v15_kit.py
"""

from __future__ import annotations

import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.abspath(os.path.join(HERE, "..", ".."))
SAMPLE_PATH = os.path.join(DATASET_DIR, "logs", "blind_check_sample.csv")
REL_DATA_DIR = os.path.join(DATASET_DIR, "release", "data")

FORM_FIELDS = [
    "item_id",
    "section",
    "source_url",
    "what_source_alleges",
    "platform",
    "market",
    "side",
    "amount_usd",
    "event_date",
    "evidence_grade",
    "wallet_as_printed",
    "checker_notes",
]

KEY_FIELDS = [
    "item_id",
    "section",
    "claim_id",
    "cp_row",
    "case_id",
    "source_url",
    "what_source_alleges",
    "platform",
    "market",
    "side",
    "amount_usd",
    "event_date",
    "claim_date",
    "evidence_grade",
    "wallet_as_printed",
    "linked_wallets",
    "condition_id",
    "mapping_basis",
]


def parse_blind_sample(path: str) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    with open(path, newline="", encoding="utf-8") as f:
        lines = f.read().splitlines()
    sec1_lines: list[str] = []
    sec2_lines: list[str] = []
    in_sec2 = False
    for line in lines:
        if line.startswith("# section 2"):
            in_sec2 = True
            continue
        if not line.strip() or line.startswith("#"):
            continue
        if in_sec2:
            sec2_lines.append(line)
        else:
            sec1_lines.append(line)
    return list(csv.DictReader(sec1_lines)), list(csv.DictReader(sec2_lines))


def extract_wallet_as_printed(claim: dict[str, str]) -> str:
    """Return wallet address or handle printed in the source claim, or empty string."""
    subj_type = (claim.get("subject_type") or "").strip().lower()
    subj = (claim.get("subject") or "").strip()
    if subj_type in ("address", "handle"):
        return subj
    # Check if a 0x address or prefix is printed in subject or claim_text
    addrs = re.findall(r"0x[0-9a-fA-F]{4,40}", subj)
    if addrs:
        return "; ".join(dict.fromkeys(addrs))
    return ""


def main() -> int:
    sec1, sec2 = parse_blind_sample(SAMPLE_PATH)
    if len(sec1) != 18 or len(sec2) != 36:
        print(
            f"WARNING: expected 18 claims and 36 claim_positions rows, got {len(sec1)} and {len(sec2)}",
            file=sys.stderr,
        )

    with open(os.path.join(REL_DATA_DIR, "claims.csv"), newline="", encoding="utf-8") as f:
        claims = {r["claim_id"]: r for r in csv.DictReader(f)}

    with open(os.path.join(REL_DATA_DIR, "claim_positions.csv"), newline="", encoding="utf-8") as f:
        claim_positions = list(csv.DictReader(f))

    markets: dict[tuple[str, str], dict[str, str]] = {}
    markets_by_cid: dict[str, dict[str, str]] = {}
    with open(os.path.join(REL_DATA_DIR, "markets.csv"), newline="", encoding="utf-8") as f:
        for m in csv.DictReader(f):
            markets[(m["case_id"], m["condition_id"])] = m
            markets_by_cid[m["condition_id"]] = m

    links_by_claim: dict[str, list[str]] = {}
    with open(os.path.join(REL_DATA_DIR, "claim_wallet_links.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            lst = links_by_claim.setdefault(r["claim_id"], [])
            if r["wallet"] not in lst:
                lst.append(r["wallet"])

    cp_by_claim: dict[str, list[dict[str, str]]] = {}
    for p in claim_positions:
        cp_by_claim.setdefault(p["claim_id"], []).append(p)

    form_rows: list[dict[str, str]] = []
    key_rows: list[dict[str, str]] = []

    # Section 1: 18 claims
    for idx, row in enumerate(sec1, start=1):
        item_id = f"V15-C{idx:02d}"
        cid = row["claim_id"].strip()
        url = row["url"].strip()
        c = claims[cid]
        cp_rows = cp_by_claim.get(cid, [])
        questions = []
        cids = []
        sides = []
        bases = []
        for p in cp_rows:
            m = markets.get((p["case_id"], p["condition_id"])) or markets_by_cid.get(p["condition_id"]) or {}
            q = (m.get("question") or "").strip()
            if q and q not in questions:
                questions.append(q)
            if p["condition_id"] not in cids:
                cids.append(p["condition_id"])
            if p["side"] and p["side"] not in sides:
                sides.append(p["side"])
            if p["mapping_basis"] and p["mapping_basis"] not in bases:
                bases.append(p["mapping_basis"])

        if len(questions) == 0:
            market_str = ""
        elif len(questions) <= 3:
            market_str = "; ".join(questions)
        else:
            market_str = f"{questions[0]} (+{len(questions) - 1} ladder rungs)"

        form_rows.append(
            {
                "item_id": item_id,
                "section": "claim",
                "source_url": url,
                "what_source_alleges": "",
                "platform": "",
                "market": "",
                "side": "",
                "amount_usd": "",
                "event_date": "",
                "evidence_grade": "",
                "wallet_as_printed": "",
                "checker_notes": "",
            }
        )
        key_rows.append(
            {
                "item_id": item_id,
                "section": "claim",
                "claim_id": cid,
                "cp_row": "",
                "case_id": c["case_id"],
                "source_url": url,
                "what_source_alleges": c["claim_text"],
                "platform": c["platform"],
                "market": market_str,
                "side": "; ".join(sides),
                "amount_usd": c["amount_claimed_usd"],
                "event_date": c["event_date"],
                "claim_date": c["claim_date"],
                "evidence_grade": c["evidence_grade"],
                "wallet_as_printed": extract_wallet_as_printed(c),
                "linked_wallets": "; ".join(links_by_claim.get(cid, [])),
                "condition_id": "; ".join(cids),
                "mapping_basis": "; ".join(bases),
            }
        )

    # Section 2: 36 claim_positions rows
    for idx, row in enumerate(sec2, start=1):
        item_id = f"V15-P{idx:02d}"
        cp_row_num = int(row["cp_row"])
        cid = row["claim_id"].strip()
        url = row["url"].strip()
        p = claim_positions[cp_row_num - 1]
        if p["claim_id"] != cid:
            raise ValueError(f"Row {cp_row_num} claim_id mismatch: {p['claim_id']} vs {cid}")
        c = claims[cid]
        m = markets.get((p["case_id"], p["condition_id"])) or markets_by_cid.get(p["condition_id"]) or {}
        q = (m.get("question") or "").strip()

        form_rows.append(
            {
                "item_id": item_id,
                "section": "claim_position",
                "source_url": url,
                "what_source_alleges": "",
                "platform": "",
                "market": "",
                "side": "",
                "amount_usd": "",
                "event_date": "",
                "evidence_grade": "",
                "wallet_as_printed": "",
                "checker_notes": "",
            }
        )
        key_rows.append(
            {
                "item_id": item_id,
                "section": "claim_position",
                "claim_id": cid,
                "cp_row": str(cp_row_num),
                "case_id": p["case_id"],
                "source_url": url,
                "what_source_alleges": c["claim_text"],
                "platform": c["platform"],
                "market": q,
                "side": p["side"],
                "amount_usd": c["amount_claimed_usd"],
                "event_date": c["event_date"],
                "claim_date": c["claim_date"],
                "evidence_grade": c["evidence_grade"],
                "wallet_as_printed": extract_wallet_as_printed(c),
                "linked_wallets": "; ".join(links_by_claim.get(cid, [])),
                "condition_id": p["condition_id"],
                "mapping_basis": p["mapping_basis"],
            }
        )

    form_path = os.path.join(HERE, "form.csv")
    key_path = os.path.join(HERE, "key.csv")

    with open(form_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FORM_FIELDS)
        w.writeheader()
        w.writerows(form_rows)

    with open(key_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=KEY_FIELDS)
        w.writeheader()
        w.writerows(key_rows)

    # Sanity check: ensure no extracted values leaked into form.csv
    for r in form_rows:
        for k in FORM_FIELDS[3:]:
            assert r[k] == "", f"Non-empty field {k} in form.csv for {r['item_id']}"

    print(f"Wrote {form_path} ({len(form_rows)} rows: {len(sec1)} claims + {len(sec2)} claim_positions)")
    print(f"Wrote {key_path} ({len(key_rows)} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

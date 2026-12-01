#!/usr/bin/env python3
"""Build the PMITC v2 blind re-extraction kit from dataset/v2/merged/claims.csv.

Draws a deterministic random sample of 40 rows (seed 192) from
dataset/v2/merged/claims.csv and writes:
  dataset/release_prep/blind_check_v2/form.csv
  dataset/release_prep/blind_check_v2/key.csv
  dataset/release_prep/blind_check_v2/INSTRUCTIONS.md

The resulting form.csv and key.csv are directly compatible with
dataset/release_prep/blind_check_v15/score_blind_check.py.

Usage:
  python3 dataset/release_prep/blind_check_v2/build_v2_kit.py
  python3 dataset/release_prep/blind_check_v2/build_v2_kit.py --claims path/to/claims.csv --n 40 --seed 192
"""

from __future__ import annotations

import argparse
import csv
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.abspath(os.path.join(HERE, "..", ".."))
DEFAULT_CLAIMS = os.path.join(DATASET_DIR, "v2", "merged", "claims.csv")
DEFAULT_WALLETS = os.path.join(DATASET_DIR, "v2", "merged", "wallets.csv")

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
    "read_level",
    "status",
    "grade_if_confirmed",
]

V2_INSTRUCTIONS = """# PMITC Blind Re-Extraction Instructions (v2)

**Time required:** about 60–90 minutes  
**File to fill in:** `form.csv` (40 randomly sampled v2 claims, seed 192)

---

## Core rule

**Fill every row from the linked source URL ONLY. Do NOT open or look at the PMITC dataset, `key.csv`, `claims.csv`, or the GitHub repository.**

---

## What to do

Open `form.csv` in a spreadsheet or text editor. Do **not** change `item_id`, `section`, or `source_url`. For each row, open `source_url` and fill the empty columns using **only** what that page states:

| Column | What to enter |
|---|---|
| `what_source_alleges` | One-sentence summary (under 30 words) of what the source alleges. |
| `platform` | Venue named (e.g., `polymarket`, `kalshi`, `predictit`, `other`). |
| `market` | Market question, contract, or event described (blank if not stated). |
| `side` | Outcome side bought (`Yes`, `No`, or named outcome; blank if not stated). |
| `amount_usd` | Dollar amount claimed (e.g., `5397.58` or `$663k`; blank if not stated). |
| `event_date` | Date of the underlying event (`YYYY-MM-DD`, `YYYY-MM`, `YYYY`, or `A/B`). |
| `evidence_grade` | One code `E1`–`E6` using the v2 grading rules below. |
| `wallet_as_printed` | Exact `0x...` address (or prefix only if only a prefix is printed) or account handle as printed. Separate multiple values with `; `. Blank if none printed. |
| `checker_notes` | Optional: paywall, dead link, snippet-only, or comments for adjudication. |

### Privacy & ethics rules (strict)
- **No personal names** in any column (write e.g. `"charged trader"` or `"Kalshi member"`, never the person's name).
- **No identity work:** never link a wallet to a person or exchange account.

---

## Evidence grades (PROTOCOL v1 Section 5 + v2 reading rules)

| Grade | Meaning |
|---|---|
| **E1** | **Adjudicated:** conviction, plea, or final regulatory/platform sanction (**requires reading the official document**). |
| **E2** | **Charged or formally sanctioned:** indictment, complaint, platform disciplinary notice (**requires reading the official document**). |
| **E3** | **Official inquiry reported:** referral, investigation, FOIA-confirmed inquiry, or employer disciplinary action (**requires reading the official document** where the source is an official release). |
| **E4** | **Analyst with transaction-level evidence:** on-chain links, funding paths, tx hashes, or wallet + market + amounts + times read on the page. |
| **E5** | **Analyst or journalist pattern claim:** timing, account age, win rate without transaction-level links (also used when only a press report of an E1–E3 action is read). |
| **E6** | **Rule-based flag:** meets a published screening rule (or snippet-only pending page read). |

---

## When finished

Save `form.csv` (UTF-8 CSV) and return it to the dataset owner without opening `key.csv`.
"""


def extract_wallet_as_printed(claim: dict[str, str]) -> str:
    subj_type = (claim.get("subject_type") or "").strip().lower()
    subj = (claim.get("subject") or "").strip()
    if subj_type in ("address", "handle"):
        return subj
    addrs = re.findall(r"0x[0-9a-fA-F]{4,40}", subj)
    if addrs:
        return "; ".join(dict.fromkeys(addrs))
    return ""


def load_case_wallets(wallets_path: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    if not os.path.exists(wallets_path):
        return out
    with open(wallets_path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            cid = (r.get("case_id") or "").strip()
            w = (r.get("wallet") or r.get("address") or "").strip()
            if cid and w:
                lst = out.setdefault(cid, [])
                if w not in lst:
                    lst.append(w)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Build the PMITC v2 blind-check kit (40 sampled claims, seed 192).")
    ap.add_argument("--claims", default=DEFAULT_CLAIMS, help="Path to dataset/v2/merged/claims.csv")
    ap.add_argument("--wallets", default=DEFAULT_WALLETS, help="Optional path to dataset/v2/merged/wallets.csv")
    ap.add_argument("--n", type=int, default=40, help="Sample size (default: 40)")
    ap.add_argument("--seed", type=int, default=192, help="Random seed (default: 192)")
    ap.add_argument("--out-dir", default=HERE, help="Output directory")
    args = ap.parse_args()

    if not os.path.exists(args.claims):
        print(
            f"ERROR: {args.claims} does not exist yet.\n"
            "Wait until dataset/v2/merged/claims.csv is merged and pushed, then re-run:\n"
            f"  python3 {os.path.relpath(__file__, os.getcwd())}",
            file=sys.stderr,
        )
        return 1

    with open(args.claims, newline="", encoding="utf-8") as f:
        claims = list(csv.DictReader(f))

    if not claims:
        print(f"ERROR: {args.claims} has 0 rows.", file=sys.stderr)
        return 1

    k = min(args.n, len(claims))
    rng = random.Random(args.seed)
    indices = sorted(rng.sample(range(len(claims)), k))
    case_wallets = load_case_wallets(args.wallets)

    form_rows: list[dict[str, str]] = []
    key_rows: list[dict[str, str]] = []

    for seq, idx in enumerate(indices, start=1):
        c = claims[idx]
        item_id = f"V2-C{seq:02d}"
        url = (c.get("url") or c.get("post_url") or "").strip()

        form_rows.append(
            {
                "item_id": item_id,
                "section": "v2_claim",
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
                "section": "v2_claim",
                "claim_id": (c.get("claim_id") or "").strip(),
                "cp_row": "",
                "case_id": (c.get("case_id") or "").strip(),
                "source_url": url,
                "what_source_alleges": (c.get("claim_text") or "").strip(),
                "platform": (c.get("platform") or "").strip(),
                "market": (c.get("market") or "").strip(),
                "side": (c.get("side") or "").strip(),
                "amount_usd": (c.get("amount_claimed_usd") or "").strip(),
                "event_date": (c.get("event_date") or "").strip(),
                "claim_date": (c.get("claim_date") or "").strip(),
                "evidence_grade": (c.get("evidence_grade") or "").strip(),
                "wallet_as_printed": extract_wallet_as_printed(c),
                "linked_wallets": "; ".join(case_wallets.get((c.get("case_id") or "").strip(), [])),
                "condition_id": (c.get("condition_id") or "").strip(),
                "mapping_basis": "",
                "read_level": (c.get("read_level") or "").strip(),
                "status": (c.get("status") or "").strip(),
                "grade_if_confirmed": (c.get("grade_if_confirmed") or "").strip(),
            }
        )

    os.makedirs(args.out_dir, exist_ok=True)
    form_path = os.path.join(args.out_dir, "form.csv")
    key_path = os.path.join(args.out_dir, "key.csv")
    instr_path = os.path.join(args.out_dir, "INSTRUCTIONS.md")

    with open(form_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FORM_FIELDS)
        w.writeheader()
        w.writerows(form_rows)

    with open(key_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=KEY_FIELDS)
        w.writeheader()
        w.writerows(key_rows)

    with open(instr_path, "w", encoding="utf-8") as f:
        f.write(V2_INSTRUCTIONS)

    print(
        f"Sampled {k}/{len(claims)} rows (seed={args.seed}) ->\n"
        f"  {form_path}\n  {key_path}\n  {instr_path}\n"
        f"Score completed form with:\n"
        f"  python3 dataset/release_prep/blind_check_v15/score_blind_check.py "
        f"--form {form_path} --key {key_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

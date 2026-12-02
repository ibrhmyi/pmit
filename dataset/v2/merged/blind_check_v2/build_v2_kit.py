#!/usr/bin/env python3
"""Build the stratified 40-row PMITC v2 blind re-extraction kit from dataset/v2/merged/claims.csv.

Draws a deterministic stratified sample of 40 page-read, non-duplicate new/v1-split claims
(seed 192, shuffled before assigning item_id so order never leaks stratum) and writes:
  dataset/v2/merged/blind_check_v2/form.csv        (zero leaked grades/stances/amounts/decisions)
  dataset/v2/merged/blind_check_v2/key.csv
  dataset/v2/merged/blind_check_v2/INSTRUCTIONS.md
"""

from __future__ import annotations

import argparse
import csv
import os
import random
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
MERGED_DIR = os.path.abspath(os.path.join(HERE, ".."))
DEFAULT_CLAIMS = os.path.join(MERGED_DIR, "claims.csv")
DEFAULT_CASES = os.path.join(MERGED_DIR, "actor_cases.csv")
DEFAULT_WALLETS = os.path.join(MERGED_DIR, "wallets.csv")
DEFAULT_CP = os.path.join(MERGED_DIR, "claim_positions_v2.csv")
DEFAULT_MM = os.path.join(MERGED_DIR, "market_map_v2.csv")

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
    "stance",
    "evidence_grade",
    "wallet_as_printed",
    "checker_notes",
]

KEY_FIELDS = [
    "item_id",
    "section",
    "claim_id",
    "actor_case_id",
    "dedupe_v1",
    "is_positive",
    "source_url",
    "what_source_alleges",
    "platform",
    "market",
    "side",
    "amount_usd",
    "event_date",
    "claim_date",
    "stance",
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
**File to fill in:** `form.csv` (40 stratified new/v1-split v2 claims, seed 192, order shuffled)

---

## Core rule

**Fill every row from the linked `source_url` ONLY. Do NOT open or inspect the PMITC dataset, `key.csv`, `claims.csv`, or the GitHub repository.**

---

## What to do

Open `form.csv` in a spreadsheet or text editor. Do **not** modify `item_id`, `section`, or `source_url`. For each row, open `source_url` and fill the empty columns using **only** what that page states:

| Column | What to enter |
|---|---|
| `what_source_alleges` | One-sentence summary (under 30 words) of what the source states or alleges. |
| `platform` | Venue named (e.g., `polymarket`, `kalshi`, `betfair`, `uk_bookmakers`, `other`). |
| `market` | Market question, contract, or event described (blank if not stated). |
| `side` | Outcome side bought (`Yes`, `No`, or named outcome; blank if not stated). |
| `amount_usd` | Dollar amount claimed (e.g., `17839.00` or `$142,042`; blank if not stated). |
| `event_date` | Date of the underlying event (`YYYY-MM-DD`, `YYYY-MM`, `YYYY`, or `A/B`). |
| `stance` | Source stance: `alleges`, `confirms`, `clears`, `disputes`, `context`, or `neutral`. |
| `evidence_grade` | One code `E1`–`E6` using the v2 grading rules below. |
| `wallet_as_printed` | Exact `0x...` address (or prefix only if only a prefix is printed) or account handle as printed. Separate multiple values with `; `. Blank if none printed. |
| `checker_notes` | Optional: paywall, dead link, HTTP 403, or comments for adjudication. |

### Privacy & ethics rules (strict)
- **No personal names** of alleged actors, defendants, disciplined traders, or private persons in any column (write e.g. `"charged trader"` or `"Kalshi member"`, never the person's name). Platform handles and market-subject public figures in market titles are permitted.
- **No identity work:** never link a wallet to a person or exchange account.

---

## Evidence grades (PROTOCOL v1 §5 + v2 R1–R5)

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

Save `form.csv` (UTF-8 CSV) and score against `key.csv` using:

```bash
python3 dataset/v2/merged/blind_check_v2/score_blind_check_v2.py \\
  --form dataset/v2/merged/blind_check_v2/form.csv \\
  --key dataset/v2/merged/blind_check_v2/key.csv
```
"""


def extract_wallet_as_printed(claim: dict[str, str]) -> str:
    subj_type = (claim.get("subject_type") or "").strip().lower()
    subj = (claim.get("subject") or "").strip()
    if subj_type in ("address", "handle"):
        return subj
    addrs = re.findall(r"0x[0-9a-fA-F]{4,40}", subj + " " + (claim.get("claim_text") or ""))
    if addrs:
        return "; ".join(dict.fromkeys(addrs))
    return ""


def load_csv(path: str) -> list[dict[str, str]]:
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main() -> int:
    ap = argparse.ArgumentParser(description="Build stratified 40-row PMITC v2 blind-check kit.")
    ap.add_argument("--claims", default=DEFAULT_CLAIMS)
    ap.add_argument("--cases", default=DEFAULT_CASES)
    ap.add_argument("--wallets", default=DEFAULT_WALLETS)
    ap.add_argument("--claim-positions", default=DEFAULT_CP)
    ap.add_argument("--market-map", default=DEFAULT_MM)
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--seed", type=int, default=192)
    ap.add_argument("--out-dir", default=HERE)
    args = ap.parse_args()

    claims = load_csv(args.claims)
    cases = {r["actor_case_id"]: r for r in load_csv(args.cases)}
    wallets_by_ac: dict[str, list[str]] = defaultdict(list)
    for w in load_csv(args.wallets):
        ac = w.get("actor_case_id", "").strip()
        addr = w.get("wallet", "").strip()
        if ac and addr and addr not in wallets_by_ac[ac]:
            wallets_by_ac[ac].append(addr)

    cp_by_claim: dict[str, list[dict[str, str]]] = defaultdict(list)
    for cp in load_csv(args.claim_positions):
        cp_by_claim[cp["claim_id"]].append(cp)

    mm_by_cid: dict[str, str] = {}
    for mm in load_csv(args.market_map):
        mm_by_cid[mm["condition_id"]] = mm["question"]

    # Eligible pool: non-duplicate page-read claims on new or v1-split actor_cases with a URL
    pool = [
        c for c in claims
        if not (c.get("duplicate_of") or "").strip()
        and c.get("read_level") in ("page", "page_v1")
        and c.get("actor_case_id") in cases
        and cases[c["actor_case_id"]]["dedupe_v1"] in ("new_actor_case", "v1_split_actor_case")
        and (c.get("url") or c.get("post_url") or "").strip()
    ]
    assert len(pool) >= args.n, f"Pool size {len(pool)} < {args.n}"

    # Deterministic stratified allocation by adjudicated_grade (E1, E2, E4, E5, E6)
    rng = random.Random(args.seed)
    by_grade: dict[str, list[dict[str, str]]] = defaultdict(list)
    for c in pool:
        by_grade[c.get("adjudicated_grade") or c.get("evidence_grade") or "E6"].append(c)

    # Guarantee full coverage of rare grades (E2, E4, E6), then proportional allocation for E1 and E5
    selected: list[dict[str, str]] = []
    quota = {}
    remaining_n = args.n
    rare_grades = [g for g in sorted(by_grade) if len(by_grade[g]) <= 6]
    large_grades = [g for g in sorted(by_grade) if len(by_grade[g]) > 6]

    for g in rare_grades:
        quota[g] = len(by_grade[g])
        remaining_n -= quota[g]

    large_total = sum(len(by_grade[g]) for g in large_grades)
    for i, g in enumerate(large_grades):
        if i == len(large_grades) - 1:
            quota[g] = remaining_n
        else:
            q = round(remaining_n * len(by_grade[g]) / large_total)
            quota[g] = min(q, len(by_grade[g]))
            remaining_n -= quota[g]

    for g in sorted(by_grade):
        items = sorted(by_grade[g], key=lambda r: r["claim_id"])
        selected.extend(rng.sample(items, quota[g]))

    assert len(selected) == args.n, len(selected)
    # Shuffle selected rows so item_id order NEVER leaks grade or stratum
    rng.shuffle(selected)

    form_rows: list[dict[str, str]] = []
    key_rows: list[dict[str, str]] = []

    for seq, c in enumerate(selected, start=1):
        item_id = f"V2-C{seq:02d}"
        ac_id = c["actor_case_id"]
        ac_row = cases[ac_id]
        url = (c.get("url") or c.get("post_url") or "").strip()
        cps = cp_by_claim.get(c["claim_id"], [])
        cids = list(dict.fromkeys(x["condition_id"] for x in cps))
        sides = list(dict.fromkeys(x["side"] for x in cps if x.get("side")))
        bases = list(dict.fromkeys(x["mapping_basis"] for x in cps if x.get("mapping_basis")))
        mkts = list(dict.fromkeys(mm_by_cid[cid] for cid in cids if cid in mm_by_cid))
        market_str = "; ".join(mkts[:3]) if mkts else ac_row.get("title", "")

        form_rows.append({
            "item_id": item_id,
            "section": "v2_claim",
            "source_url": url,
            "what_source_alleges": "",
            "platform": "",
            "market": "",
            "side": "",
            "amount_usd": "",
            "event_date": "",
            "stance": "",
            "evidence_grade": "",
            "wallet_as_printed": "",
            "checker_notes": "",
        })
        key_rows.append({
            "item_id": item_id,
            "section": "v2_claim",
            "claim_id": c["claim_id"],
            "actor_case_id": ac_id,
            "dedupe_v1": ac_row["dedupe_v1"],
            "is_positive": ac_row["is_positive"],
            "source_url": url,
            "what_source_alleges": c.get("claim_text", "").strip(),
            "platform": c.get("platform", "").strip(),
            "market": market_str,
            "side": "; ".join(sides),
            "amount_usd": c.get("amount_claimed_usd", "").strip(),
            "event_date": c.get("event_date", "").strip(),
            "claim_date": c.get("claim_date", "").strip(),
            "stance": c.get("stance", "").strip(),
            "evidence_grade": (c.get("adjudicated_grade") or c.get("evidence_grade") or "").strip(),
            "wallet_as_printed": extract_wallet_as_printed(c),
            "linked_wallets": "; ".join(wallets_by_ac.get(ac_id, [])),
            "condition_id": "; ".join(cids[:5]),
            "mapping_basis": "; ".join(bases),
            "read_level": c.get("read_level", "").strip(),
            "status": c.get("status", "").strip(),
            "grade_if_confirmed": c.get("grade_if_confirmed", "").strip(),
        })

    # Programmatic zero-leak verification on form_rows BEFORE writing
    blank_cols = [c for c in FORM_FIELDS if c not in ("item_id", "section", "source_url")]
    for fr in form_rows:
        assert fr["section"] == "v2_claim", fr
        for bc in blank_cols:
            assert fr[bc] == "", f"LEAK in form.csv col {bc}: {fr[bc]}"
        assert fr["source_url"].startswith("http"), f"Invalid URL: {fr['source_url']}"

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

    print(f"Built v2 blind-check kit: {len(form_rows)} rows (from {len(pool)} eligible new/v1-split page claims, seed={args.seed})")
    print("Grade stratification:", dict(sorted(Counter(r["evidence_grade"] for r in key_rows).items())))
    print("Positivity split:", dict(Counter(r["is_positive"] for r in key_rows)))
    print("Platform split:", dict(Counter(r["platform"] for r in key_rows)))
    print("Zero-leak check on form.csv: PASSED (all 10 checker columns strictly blank)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

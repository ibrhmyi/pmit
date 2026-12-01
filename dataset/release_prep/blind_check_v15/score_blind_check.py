#!/usr/bin/env python3
"""Score a completed PMITC blind re-extraction form against key.csv.

Compares form.csv with key.csv field by field, computes per-field agreement and
an overall error rate with a Wilson 95% confidence interval, and prints every
disagreement for human adjudication.

Works for both v1.5 and v2 blind-check kits.

Usage:
  python3 score_blind_check.py --form form.csv --key key.csv
  python3 score_blind_check.py --form filled_form.csv --key key.csv \
      --out-disagreements disagreements.csv --out-json score_summary.json
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
from typing import Any

Z_95 = 1.959963984540054

SCORED_FIELDS = [
    "platform",
    "market",
    "side",
    "amount_usd",
    "event_date",
    "evidence_grade",
    "wallet_as_printed",
]

STOPWORDS = {
    "a", "an", "and", "as", "at", "be", "by", "for", "from", "in", "is",
    "of", "on", "or", "the", "to", "will", "with", "x", "vs", "market",
    "markets", "bet", "bets", "ladder", "rungs", "rung",
}


def wilson_ci(k: int, n: int, z: float = Z_95) -> tuple[float, float]:
    """Return (lower, upper) Wilson score 95% CI for proportion k/n."""
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    centre = (p + z2 / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def norm_str(val: str | None) -> str:
    return re.sub(r"\s+", " ", (val or "").strip()).lower()


def parse_usd(val: str | None) -> float | None:
    """Parse dollar figures like '1200000.0', '$1.2M', '~663k', '$3,100', 'over $2M'."""
    s = (val or "").strip().lower()
    if not s or s in ("na", "n/a", "none", "null", "-", "unknown"):
        return None
    s = s.replace(",", "").replace("$", "").replace("usd", "").replace("usdc", "")
    m = re.search(r"(\d+(?:\.\d+)?)\s*([kmb])?\b", s)
    if not m:
        return None
    num = float(m.group(1))
    mult = {"k": 1e3, "m": 1e6, "b": 1e9}.get(m.group(2) or "", 1.0)
    return num * mult


def norm_grade(val: str | None) -> str:
    s = (val or "").strip().upper()
    m = re.search(r"\b(E[1-6])\b", s)
    return m.group(1) if m else s


def norm_date_parts(val: str | None) -> list[str]:
    """Extract YYYY[-MM[-DD]] prefixes from a date or range 'A/B'."""
    s = (val or "").strip()
    if not s:
        return []
    parts = [p.strip() for p in re.split(r"[/,;]", s) if p.strip()]
    out = []
    for p in parts:
        m = re.search(r"(\d{4}(?:-\d{2}(?:-\d{2})?)?)", p)
        if m:
            out.append(m.group(1))
    return out


def compare_date(form_val: str, key_val: str) -> tuple[bool | None, str]:
    f = (form_val or "").strip()
    k = (key_val or "").strip()
    if not f and not k:
        return (None, "both_empty")
    if not f or not k:
        return (False, "one_empty")
    fp = norm_date_parts(f)
    kp = norm_date_parts(k)
    if not fp or not kp:
        ok = norm_str(f) == norm_str(k)
        return (ok, "exact" if ok else "unparseable_mismatch")
    if fp == kp:
        return (True, "exact")
    # Check prefix compatibility (e.g. 2026-02-28 vs 2026-02 or 2026, or matching range start)
    for a in fp:
        for b in kp:
            if a == b or a.startswith(b) or b.startswith(a):
                return (True, "precision_compatible")
    return (False, "date_mismatch")


def compare_amount(form_val: str, key_val: str, rel_tol: float) -> tuple[bool | None, str]:
    f = (form_val or "").strip()
    k = (key_val or "").strip()
    if not f and not k:
        return (None, "both_empty")
    fv = parse_usd(f)
    kv = parse_usd(k)
    if fv is None and kv is None:
        return (None, "both_empty")
    if fv is None or kv is None:
        return (False, "one_empty")
    if kv == 0:
        return (fv == 0, "exact" if fv == 0 else "amount_mismatch")
    rel_diff = abs(fv - kv) / abs(kv)
    if rel_diff <= rel_tol:
        return (True, f"within_{int(rel_tol * 100)}pct")
    return (False, f"rel_diff_{rel_diff:.2%}")


def token_set(val: str) -> set[str]:
    cleaned = re.sub(r"[^a-z0-9]+", " ", (val or "").lower())
    return {t for t in cleaned.split() if len(t) >= 2 and t not in STOPWORDS}


def compare_market(form_val: str, key_val: str, key_row: dict[str, str]) -> tuple[bool | None, str]:
    f = (form_val or "").strip()
    k = (key_val or "").strip()
    if not f and not k:
        return (None, "both_empty")
    if not f or not k:
        return (False, "one_empty")
    # Direct condition_id match
    cids = [c.strip().lower() for c in (key_row.get("condition_id") or "").split(";") if c.strip()]
    if f.lower() in cids:
        return (True, "condition_id_match")
    if norm_str(f) == norm_str(k):
        return (True, "exact")
    ft = token_set(f)
    kt = token_set(re.sub(r"\(\+\d+\s+ladder\s+rungs\)", "", k, flags=re.I))
    if not ft or not kt:
        return (False, "market_mismatch")
    overlap = len(ft & kt)
    # Jaccard or high recall on core event tokens (e.g. "US strikes Iran" vs "US strikes Iran by March 6, 2026?")
    recall_f = overlap / len(ft)
    recall_k = overlap / len(kt)
    jaccard = overlap / len(ft | kt)
    if jaccard >= 0.45 or (overlap >= 2 and max(recall_f, recall_k) >= 0.6):
        return (True, f"token_match(j={jaccard:.2f},ov={overlap})")
    return (False, f"token_mismatch(j={jaccard:.2f},ov={overlap})")


def split_wallet_tokens(val: str) -> set[str]:
    if not val:
        return set()
    parts = re.split(r"[;,\n]+|\band\b", val)
    out = set()
    for p in parts:
        tok = p.strip().lower()
        if tok and tok not in ("none", "n/a", "na", "-"):
            out.add(tok)
    return out


def compare_wallet(form_val: str, key_val: str, key_row: dict[str, str]) -> tuple[bool | None, str]:
    f_set = split_wallet_tokens(form_val)
    k_set = split_wallet_tokens(key_val)
    linked_set = split_wallet_tokens(key_row.get("linked_wallets", ""))
    if not f_set and not k_set:
        return (None, "both_empty")
    if not f_set or not (k_set or linked_set):
        return (False, "one_empty")
    accepted = k_set | linked_set
    if f_set == k_set or f_set == linked_set or f_set.issubset(accepted):
        return (True, "exact_or_linked_match")
    # Prefix match for 0x addresses (e.g., 0xee50 vs full 0xee50...)
    all_prefix = True
    for ft in f_set:
        if ft in accepted:
            continue
        if ft.startswith("0x") and any(a.startswith(ft) or ft.startswith(a) for a in accepted if a.startswith("0x")):
            continue
        all_prefix = False
        break
    if all_prefix:
        return (True, "prefix_match")
    if f_set & accepted:
        return (False, "partial_overlap")
    return (False, "wallet_mismatch")


def compare_field(
    field: str,
    form_val: str,
    key_val: str,
    key_row: dict[str, str],
    amount_tol: float,
) -> tuple[bool | None, str]:
    if field == "platform":
        f, k = norm_str(form_val), norm_str(key_val)
        if not f and not k:
            return (None, "both_empty")
        if not f or not k:
            return (False, "one_empty")
        return (f == k, "exact" if f == k else "platform_mismatch")

    if field == "side":
        f, k = norm_str(form_val), norm_str(key_val)
        if not f and not k:
            return (None, "both_empty")
        if not f or not k:
            return (False, "one_empty")
        f_opts = {x.strip() for x in re.split(r"[;,/]", f) if x.strip()}
        k_opts = {x.strip() for x in re.split(r"[;,/]", k) if x.strip()}
        if f_opts == k_opts or (f_opts & k_opts):
            return (True, "exact" if f_opts == k_opts else "partial_side_match")
        return (False, "side_mismatch")

    if field == "evidence_grade":
        f, k = norm_grade(form_val), norm_grade(key_val)
        if not f and not k:
            return (None, "both_empty")
        if not f or not k:
            return (False, "one_empty")
        if f == k:
            return (True, "exact")
        if re.fullmatch(r"E[1-6]", f) and re.fullmatch(r"E[1-6]", k):
            diff = abs(int(f[1]) - int(k[1]))
            return (False, f"grade_off_by_{diff}")
        return (False, "grade_mismatch")

    if field == "amount_usd":
        return compare_amount(form_val, key_val, amount_tol)

    if field == "event_date":
        return compare_date(form_val, key_val)

    if field == "market":
        return compare_market(form_val, key_val, key_row)

    if field == "wallet_as_printed":
        return compare_wallet(form_val, key_val, key_row)

    raise ValueError(f"Unknown field: {field}")


def row_is_filled(row: dict[str, str]) -> bool:
    for f in ["what_source_alleges"] + SCORED_FIELDS:
        if (row.get(f) or "").strip():
            return True
    return False


def score(
    form_rows: list[dict[str, str]],
    key_rows: list[dict[str, str]],
    amount_tol: float = 0.10,
) -> dict[str, Any]:
    form_by_id = {r["item_id"]: r for r in form_rows}
    key_by_id = {r["item_id"]: r for r in key_rows}

    missing_in_form = [k for k in key_by_id if k not in form_by_id]
    extra_in_form = [k for k in form_by_id if k not in key_by_id]

    per_field: dict[str, dict[str, int]] = {
        f: {"agree": 0, "disagree": 0, "both_empty": 0} for f in SCORED_FIELDS
    }
    by_section: dict[str, dict[str, int]] = {}
    disagreements: list[dict[str, str]] = []

    n_items_total = len(key_rows)
    n_items_filled = 0
    n_items_unfilled = 0
    unfilled_ids: list[str] = []

    for kr in key_rows:
        iid = kr["item_id"]
        sec = kr.get("section", "claim")
        fr = form_by_id.get(iid)
        if fr is None or not row_is_filled(fr):
            n_items_unfilled += 1
            unfilled_ids.append(iid)
            continue
        n_items_filled += 1
        sec_stats = by_section.setdefault(sec, {"agree": 0, "disagree": 0, "items_filled": 0})
        sec_stats["items_filled"] += 1

        for field in SCORED_FIELDS:
            ok, reason = compare_field(field, fr.get(field, ""), kr.get(field, ""), kr, amount_tol)
            if ok is None:
                per_field[field]["both_empty"] += 1
            elif ok:
                per_field[field]["agree"] += 1
                sec_stats["agree"] += 1
            else:
                per_field[field]["disagree"] += 1
                sec_stats["disagree"] += 1
                disagreements.append(
                    {
                        "item_id": iid,
                        "section": sec,
                        "claim_id": kr.get("claim_id", ""),
                        "cp_row": kr.get("cp_row", ""),
                        "field": field,
                        "form_value": (fr.get(field) or "").strip(),
                        "key_value": (kr.get(field) or "").strip(),
                        "reason": reason,
                        "source_url": kr.get("source_url", ""),
                        "form_summary": (fr.get("what_source_alleges") or "").strip(),
                        "key_summary": (kr.get("what_source_alleges") or "").strip(),
                        "checker_notes": (fr.get("checker_notes") or "").strip(),
                    }
                )

    total_agree = sum(v["agree"] for v in per_field.values())
    total_disagree = sum(v["disagree"] for v in per_field.values())
    total_scored = total_agree + total_disagree

    err_rate = (total_disagree / total_scored) if total_scored else 0.0
    err_lo, err_hi = wilson_ci(total_disagree, total_scored)
    agr_rate = (total_agree / total_scored) if total_scored else 0.0
    agr_lo, agr_hi = wilson_ci(total_agree, total_scored)

    field_summary = {}
    for f, v in per_field.items():
        n = v["agree"] + v["disagree"]
        a_lo, a_hi = wilson_ci(v["agree"], n)
        e_lo, e_hi = wilson_ci(v["disagree"], n)
        field_summary[f] = {
            "n_scored": n,
            "n_agree": v["agree"],
            "n_disagree": v["disagree"],
            "n_both_empty": v["both_empty"],
            "agreement_rate": round(v["agree"] / n, 4) if n else None,
            "agreement_ci95": [round(a_lo, 4), round(a_hi, 4)] if n else None,
            "error_rate": round(v["disagree"] / n, 4) if n else None,
            "error_ci95": [round(e_lo, 4), round(e_hi, 4)] if n else None,
        }

    section_summary = {}
    for sec, v in by_section.items():
        n = v["agree"] + v["disagree"]
        e_lo, e_hi = wilson_ci(v["disagree"], n)
        section_summary[sec] = {
            "items_filled": v["items_filled"],
            "n_scored": n,
            "n_agree": v["agree"],
            "n_disagree": v["disagree"],
            "error_rate": round(v["disagree"] / n, 4) if n else None,
            "error_ci95": [round(e_lo, 4), round(e_hi, 4)] if n else None,
        }

    return {
        "n_items_total": n_items_total,
        "n_items_filled": n_items_filled,
        "n_items_unfilled": n_items_unfilled,
        "unfilled_item_ids": unfilled_ids,
        "missing_in_form": missing_in_form,
        "extra_in_form": extra_in_form,
        "amount_rel_tol": amount_tol,
        "overall": {
            "n_scored": total_scored,
            "n_agree": total_agree,
            "n_disagree": total_disagree,
            "agreement_rate": round(agr_rate, 4) if total_scored else None,
            "agreement_ci95": [round(agr_lo, 4), round(agr_hi, 4)] if total_scored else None,
            "error_rate": round(err_rate, 4) if total_scored else None,
            "error_ci95": [round(err_lo, 4), round(err_hi, 4)] if total_scored else None,
        },
        "by_section": section_summary,
        "by_field": field_summary,
        "disagreements": disagreements,
    }


def print_report(res: dict[str, Any]) -> None:
    print("=" * 78)
    print("PMITC BLIND RE-EXTRACTION SCORE REPORT")
    print("=" * 78)
    print(
        f"Items: {res['n_items_filled']}/{res['n_items_total']} filled "
        f"({res['n_items_unfilled']} unfilled/skipped)"
    )
    if res["missing_in_form"]:
        print(f"WARNING: missing item_ids in form: {res['missing_in_form']}")
    if res["extra_in_form"]:
        print(f"WARNING: unexpected item_ids in form: {res['extra_in_form']}")

    ov = res["overall"]
    if ov["n_scored"] == 0:
        print("\nNo filled rows to score yet.")
        return

    print(
        f"\nOVERALL (across {ov['n_scored']} scored field comparisons):\n"
        f"  Agreement : {ov['n_agree']}/{ov['n_scored']} = {ov['agreement_rate']:.1%} "
        f"(Wilson 95% CI: {ov['agreement_ci95'][0]:.1%} - {ov['agreement_ci95'][1]:.1%})\n"
        f"  Error rate: {ov['n_disagree']}/{ov['n_scored']} = {ov['error_rate']:.1%} "
        f"(Wilson 95% CI: {ov['error_ci95'][0]:.1%} - {ov['error_ci95'][1]:.1%})"
    )

    if res["by_section"]:
        print("\nBY SECTION:")
        for sec, v in res["by_section"].items():
            if v["n_scored"] == 0:
                continue
            print(
                f"  {sec:<16} items={v['items_filled']:>2}  scored={v['n_scored']:>3}  "
                f"errors={v['n_disagree']:>3}  error_rate={v['error_rate']:.1%} "
                f"(95% CI: {v['error_ci95'][0]:.1%}-{v['error_ci95'][1]:.1%})"
            )

    print("\nPER-FIELD AGREEMENT (Wilson 95% CI):")
    print(f"  {'Field':<19} {'Scored':>6} {'Agree':>6} {'Err':>5} {'Agreement':>10} {'95% CI':>17} {'BothEmpty':>10}")
    print("  " + "-" * 76)
    for f, v in res["by_field"].items():
        if v["n_scored"] == 0:
            print(f"  {f:<19} {0:>6} {0:>6} {0:>5} {'N/A':>10} {'N/A':>17} {v['n_both_empty']:>10}")
            continue
        ci = f"[{v['agreement_ci95'][0]:.1%}, {v['agreement_ci95'][1]:.1%}]"
        print(
            f"  {f:<19} {v['n_scored']:>6} {v['n_agree']:>6} {v['n_disagree']:>5} "
            f"{v['agreement_rate']:>10.1%} {ci:>17} {v['n_both_empty']:>10}"
        )

    dis = res["disagreements"]
    print(f"\nDISAGREEMENTS FOR ADJUDICATION ({len(dis)}):")
    if not dis:
        print("  None.")
    else:
        for i, d in enumerate(dis, start=1):
            cp_tag = f" cp_row={d['cp_row']}" if d["cp_row"] else ""
            print(
                f"\n  [{i}] {d['item_id']} ({d['section']} | {d['claim_id']}{cp_tag}) — field: {d['field']} ({d['reason']})\n"
                f"      URL   : {d['source_url']}\n"
                f"      Form  : {d['form_value']!r}\n"
                f"      Key   : {d['key_value']!r}"
            )
            if d["checker_notes"]:
                print(f"      Notes : {d['checker_notes']}")


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Score a completed PMITC blind-check form against key.csv.")
    ap.add_argument("--form", default=os.path.join(here, "form.csv"), help="Path to completed form.csv")
    ap.add_argument("--key", default=os.path.join(here, "key.csv"), help="Path to key.csv")
    ap.add_argument(
        "--amount-tol",
        type=float,
        default=0.10,
        help="Relative tolerance for numeric amount_usd agreement (default: 0.10 = 10%%)",
    )
    ap.add_argument("--out-disagreements", default="", help="Optional CSV path to write disagreements for adjudication")
    ap.add_argument("--out-json", default="", help="Optional JSON path to write full summary")
    args = ap.parse_args()

    with open(args.form, newline="", encoding="utf-8") as f:
        form_rows = list(csv.DictReader(f))
    with open(args.key, newline="", encoding="utf-8") as f:
        key_rows = list(csv.DictReader(f))

    res = score(form_rows, key_rows, amount_tol=args.amount_tol)
    print_report(res)

    if args.out_disagreements:
        dis = res["disagreements"]
        cols = [
            "item_id", "section", "claim_id", "cp_row", "field",
            "form_value", "key_value", "reason", "source_url",
            "form_summary", "key_summary", "checker_notes", "adjudication_decision",
        ]
        with open(args.out_disagreements, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            for d in dis:
                row = dict(d)
                row["adjudication_decision"] = ""
                w.writerow(row)
        print(f"\nWrote disagreements CSV: {args.out_disagreements}")

    if args.out_json:
        with open(args.out_json, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=2)
        print(f"Wrote summary JSON: {args.out_json}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

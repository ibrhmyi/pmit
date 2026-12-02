#!/usr/bin/env python3
"""Score a completed PMITC v2 blind re-extraction form against key.csv.

Outputs:
  - Per-field accuracy and agreement counts
  - Cohen's kappa on categorical fields (evidence_grade, stance, platform)
  - Overall extraction error rate with exact Wilson 95% confidence interval
  - Optional disagreements CSV and JSON summary

Usage:
  python3 score_blind_check_v2.py --form form.csv --key key.csv
  python3 score_blind_check_v2.py --key key.csv --self-test
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from collections import Counter
from typing import Any

Z_95 = 1.959963984540054

SCORED_FIELDS = [
    "platform",
    "market",
    "side",
    "amount_usd",
    "event_date",
    "stance",
    "evidence_grade",
    "wallet_as_printed",
]

KAPPA_FIELDS = ["evidence_grade", "stance", "platform"]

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


def cohens_kappa(pairs: list[tuple[str, str]]) -> float | None:
    """Compute unweighted Cohen's kappa over non-empty (rater1, rater2) categorical pairs."""
    n = len(pairs)
    if n == 0:
        return None
    po = sum(1 for a, b in pairs if a == b) / n
    c1 = Counter(a for a, _ in pairs)
    c2 = Counter(b for _, b in pairs)
    cats = set(c1) | set(c2)
    pe = sum((c1[cat] / n) * (c2[cat] / n) for cat in cats)
    if abs(1.0 - pe) < 1e-12:
        return 1.0 if po == 1.0 else 0.0
    return (po - pe) / (1.0 - pe)


def norm_str(val: str | None) -> str:
    return re.sub(r"\s+", " ", (val or "").strip()).lower()


def parse_usd(val: str | None) -> float | None:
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
    s = (val or "").strip()
    if not s:
        return []
    out = []
    for p in re.split(r"[/,;]", s):
        m = re.search(r"(\d{4}(?:-\d{2}(?:-\d{2})?)?)", p.strip())
        if m:
            out.append(m.group(1))
    return out


def token_set(val: str) -> set[str]:
    cleaned = re.sub(r"[^a-z0-9]+", " ", (val or "").lower())
    return {t for t in cleaned.split() if len(t) >= 2 and t not in STOPWORDS}


def compare_field(field: str, form_val: str, key_val: str, rel_tol: float = 0.05) -> tuple[bool | None, str]:
    f = (form_val or "").strip()
    k = (key_val or "").strip()
    if not f and not k:
        return (None, "both_empty")
    if not f or not k:
        return (False, "one_empty")

    if field == "evidence_grade":
        ok = norm_grade(f) == norm_grade(k)
        return (ok, "exact" if ok else "grade_mismatch")
    if field in ("platform", "stance", "side"):
        ok = norm_str(f) == norm_str(k)
        return (ok, "exact" if ok else f"{field}_mismatch")
    if field == "amount_usd":
        fv, kv = parse_usd(f), parse_usd(k)
        if fv is None and kv is None:
            return (None, "both_empty")
        if fv is None or kv is None:
            return (False, "one_empty")
        if kv == 0:
            return (fv == 0, "exact" if fv == 0 else "amount_mismatch")
        rel = abs(fv - kv) / abs(kv)
        return (rel <= rel_tol, f"within_{int(rel_tol*100)}pct" if rel <= rel_tol else f"rel_diff_{rel:.2%}")
    if field == "event_date":
        fp, kp = norm_date_parts(f), norm_date_parts(k)
        if not fp or not kp:
            ok = norm_str(f) == norm_str(k)
            return (ok, "exact" if ok else "date_mismatch")
        for a in fp:
            for b in kp:
                if a == b or a.startswith(b) or b.startswith(a):
                    return (True, "exact_or_prefix")
        return (False, "date_mismatch")
    if field == "wallet_as_printed":
        f_addrs = {a.lower() for a in re.findall(r"0x[0-9a-fA-F]{4,40}", f)}
        k_addrs = {a.lower() for a in re.findall(r"0x[0-9a-fA-F]{4,40}", k)}
        if f_addrs and k_addrs:
            ok = bool(f_addrs & k_addrs) or any(a.startswith(b) or b.startswith(a) for a in f_addrs for b in k_addrs)
            return (ok, "addr_match" if ok else "addr_mismatch")
        ok = norm_str(f) == norm_str(k)
        return (ok, "exact" if ok else "wallet_mismatch")
    if field == "market":
        ft, kt = token_set(f), token_set(k)
        if not ft or not kt:
            ok = norm_str(f) == norm_str(k)
            return (ok, "exact" if ok else "market_mismatch")
        jac = len(ft & kt) / min(len(ft), len(kt))
        return (jac >= 0.4, f"token_overlap_{jac:.2f}")
    ok = norm_str(f) == norm_str(k)
    return (ok, "exact" if ok else "mismatch")


def load_by_id(path: str) -> dict[str, dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as f:
        return {r["item_id"]: r for r in csv.DictReader(f)}


def score(form_by_id: dict[str, dict[str, str]], key_by_id: dict[str, dict[str, str]], rel_tol: float = 0.05) -> dict[str, Any]:
    per_field: dict[str, dict[str, Any]] = {}
    disagreements: list[dict[str, str]] = []
    total_scored = 0
    total_errors = 0

    for field in SCORED_FIELDS:
        n_scored = 0
        n_agree = 0
        pairs: list[tuple[str, str]] = []
        for item_id, krow in sorted(key_by_id.items()):
            frow = form_by_id.get(item_id, {})
            fv = frow.get(field, "")
            kv = krow.get(field, "")
            ok, reason = compare_field(field, fv, kv, rel_tol=rel_tol)
            if ok is None:
                continue
            n_scored += 1
            total_scored += 1
            if ok:
                n_agree += 1
            else:
                total_errors += 1
                disagreements.append({
                    "item_id": item_id,
                    "claim_id": krow.get("claim_id", ""),
                    "field": field,
                    "form_value": fv,
                    "key_value": kv,
                    "reason": reason,
                })
            if field in KAPPA_FIELDS and fv.strip() and kv.strip():
                a = norm_grade(fv) if field == "evidence_grade" else norm_str(fv)
                b = norm_grade(kv) if field == "evidence_grade" else norm_str(kv)
                pairs.append((a, b))

        n_err = n_scored - n_agree
        acc = (n_agree / n_scored) if n_scored else None
        err_rate = (n_err / n_scored) if n_scored else None
        err_lo, err_hi = wilson_ci(n_err, n_scored)
        entry: dict[str, Any] = {
            "n_scored": n_scored,
            "n_agree": n_agree,
            "n_errors": n_err,
            "accuracy": round(acc, 4) if acc is not None else None,
            "error_rate": round(err_rate, 4) if err_rate is not None else None,
            "error_rate_wilson_95ci": [round(err_lo, 4), round(err_hi, 4)],
        }
        if field in KAPPA_FIELDS:
            k_val = cohens_kappa(pairs)
            entry["cohens_kappa"] = round(k_val, 4) if k_val is not None else None
            entry["kappa_n"] = len(pairs)
        per_field[field] = entry

    overall_acc = (total_scored - total_errors) / total_scored if total_scored else 0.0
    overall_err = total_errors / total_scored if total_scored else 0.0
    ov_lo, ov_hi = wilson_ci(total_errors, total_scored)
    return {
        "n_items": len(key_by_id),
        "total_scored_fields": total_scored,
        "total_errors": total_errors,
        "overall_accuracy": round(overall_acc, 4),
        "extraction_error_rate": round(overall_err, 4),
        "extraction_error_rate_wilson_95ci": [round(ov_lo, 4), round(ov_hi, 4)],
        "per_field": per_field,
        "disagreements": disagreements,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Score PMITC v2 blind-check form against key.csv.")
    ap.add_argument("--form", help="Path to completed form.csv")
    ap.add_argument("--key", required=True, help="Path to key.csv")
    ap.add_argument("--rel-tol", type=float, default=0.05)
    ap.add_argument("--out-disagreements", help="Optional path to write disagreements CSV")
    ap.add_argument("--out-json", help="Optional path to write JSON summary")
    ap.add_argument("--self-test", action="store_true", help="Run self-test scoring key.csv against itself")
    args = ap.parse_args()

    key_by_id = load_by_id(args.key)
    form_by_id = key_by_id if args.self_test else load_by_id(args.form)
    res = score(form_by_id, key_by_id, rel_tol=args.rel_tol)

    print(f"Items: {res['n_items']} | Scored fields: {res['total_scored_fields']} | Errors: {res['total_errors']}")
    print(f"Overall accuracy:      {res['overall_accuracy']:.4f}")
    lo, hi = res["extraction_error_rate_wilson_95ci"]
    print(f"Extraction error rate: {res['extraction_error_rate']:.4f} (Wilson 95% CI: [{lo:.4f}, {hi:.4f}])")
    print("\nPer-field breakdown:")
    for f, d in res["per_field"].items():
        k_str = f" | kappa={d['cohens_kappa']}" if "cohens_kappa" in d else ""
        elo, ehi = d["error_rate_wilson_95ci"]
        print(f"  {f:18s}: n={d['n_scored']:2d} | acc={d['accuracy']} | err={d['error_rate']} [{elo:.4f}, {ehi:.4f}]{k_str}")

    if args.self_test:
        assert res["overall_accuracy"] == 1.0 and res["total_errors"] == 0
        for kf in KAPPA_FIELDS:
            assert res["per_field"][kf]["cohens_kappa"] == 1.0
        print("\nSelf-test PASSED (accuracy=1.0, error_rate=0.0, Cohen's kappa=1.0 on all categorical fields).")

    if args.out_disagreements:
        with open(args.out_disagreements, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["item_id","claim_id","field","form_value","key_value","reason"])
            w.writeheader()
            w.writerows(res["disagreements"])
    if args.out_json:
        with open(args.out_json, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

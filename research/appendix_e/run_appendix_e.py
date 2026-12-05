"""Appendix (e): Descriptive analysis of time from event to first claim by venue and source type."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))
from research import common

OUT_DIR = Path(__file__).resolve().parent


def _parse_earliest_date(s: object) -> tuple[pd.Timestamp | pd.NaT, str]:
    if s is None or (isinstance(s, float) and np.isnan(s)):
        return pd.NaT, "missing"
    txt = str(s).strip()
    if not txt or txt.lower() == "nan":
        return pd.NaT, "missing"
    if "/" in txt:
        txt = txt.split("/", 1)[0].strip()
        prec = "range"
    elif len(txt) == 10 and txt[4] == "-" and txt[7] == "-":
        prec = "day"
    elif len(txt) == 7 and txt[4] == "-":
        txt = f"{txt}-01"
        prec = "month"
    elif len(txt) == 4 and txt.isdigit():
        txt = f"{txt}-01-01"
        prec = "year"
    else:
        prec = "other"
    ts = pd.to_datetime(txt, errors="coerce", utc=True)
    return ts, prec


def _desc_stats(series: pd.Series) -> dict:
    s = pd.to_numeric(series, errors="coerce").dropna()
    if len(s) == 0:
        return {
            "n": 0,
            "median_days": None,
            "iqr_low": None,
            "iqr_high": None,
            "mean_days": None,
            "min_days": None,
            "max_days": None,
            "share_same_day_or_earlier": None,
            "share_within_7d": None,
        }
    return {
        "n": int(len(s)),
        "median_days": float(np.median(s)),
        "iqr_low": float(np.percentile(s, 25)),
        "iqr_high": float(np.percentile(s, 75)),
        "mean_days": float(np.mean(s)),
        "min_days": float(np.min(s)),
        "max_days": float(np.max(s)),
        "share_same_day_or_earlier": float(np.mean(s <= 0)),
        "share_within_7d": float(np.mean(s <= 7)),
    }


def _summarize_by(df: pd.DataFrame, group_key: str, latency_col: str) -> list[dict]:
    rows = []
    for key, sub in df.groupby(group_key, dropna=False):
        label = "unspecified" if pd.isna(key) else str(key)
        st = _desc_stats(sub[latency_col])
        st[group_key] = label
        st["n_groups"] = int(sub["benchmark_group_id"].nunique())
        rows.append(st)
    rows.sort(key=lambda r: (-r["n"], r[group_key]))
    return rows


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cases = common.load_local_table("cases")
    claims = common.load_local_table("claims")

    # Case-level latency: first_claim_date_earliest - event_date_earliest
    cases = cases.copy()
    ev = pd.to_datetime(cases["event_date_earliest"], errors="coerce")
    cl = pd.to_datetime(cases["first_claim_date_earliest"], errors="coerce")
    cases["latency_days"] = (cl - ev).dt.days
    cases["both_day_precision"] = (
        (cases["event_date_precision"] == "day")
        & (cases["first_claim_date_precision"] == "day")
        & cases["latency_days"].notna()
    )
    cases["venue_clean"] = cases["venue"].fillna(cases["platform"]).fillna("unspecified")
    cases["source_family_clean"] = cases["source_family"].fillna("v1_unassigned")

    # Claim-level latency (using source_class S1-S5 which covers all 280 claims)
    claims = claims.merge(
        cases[["case_id", "benchmark_group_id", "venue_clean", "source_family_clean"]],
        on="case_id",
        how="left",
    )
    ev_parsed = claims["event_date"].map(_parse_earliest_date)
    cl_parsed = claims["claim_date"].map(_parse_earliest_date)
    claims["ev_ts"] = [x[0] for x in ev_parsed]
    claims["ev_prec"] = [x[1] for x in ev_parsed]
    claims["cl_ts"] = [x[0] for x in cl_parsed]
    claims["cl_prec"] = [x[1] for x in cl_parsed]
    claims["claim_latency_days"] = (claims["cl_ts"] - claims["ev_ts"]).dt.days
    claims["both_day_precision"] = (
        (claims["ev_prec"] == "day")
        & (claims["cl_prec"] == "day")
        & claims["claim_latency_days"].notna()
    )

    def _run_subset(c_df: pd.DataFrame, cl_df: pd.DataFrame) -> dict:
        c_day = c_df[c_df["both_day_precision"]]
        c_all = c_df[c_df["latency_days"].notna()]
        cl_day = cl_df[cl_df["both_day_precision"]]
        return {
            "case_level_day_precision": {
                "overall": {
                    **_desc_stats(c_day["latency_days"]),
                    "n_groups": int(c_day["benchmark_group_id"].nunique()),
                },
                "by_venue": _summarize_by(c_day, "venue_clean", "latency_days"),
                "by_source_family": _summarize_by(c_day, "source_family_clean", "latency_days"),
                "by_case_grade": _summarize_by(c_day, "case_grade", "latency_days"),
            },
            "case_level_all_with_dates": {
                "overall": {
                    **_desc_stats(c_all["latency_days"]),
                    "n_groups": int(c_all["benchmark_group_id"].nunique()),
                },
                "by_venue": _summarize_by(c_all, "venue_clean", "latency_days"),
                "by_source_family": _summarize_by(c_all, "source_family_clean", "latency_days"),
            },
            "claim_level_day_precision_by_source_class": _summarize_by(
                cl_day, "source_class", "claim_latency_days"
            ),
            "precision_coverage": {
                "total_cases": int(len(c_df)),
                "cases_with_both_dates": int(len(c_all)),
                "cases_both_day_precision": int(len(c_day)),
                "total_claims": int(len(cl_df)),
                "claims_both_day_precision": int(len(cl_day)),
            },
        }

    results = {
        "study": "appendix_e_event_to_claim_latency",
        "descriptive_only": True,
        "full": _run_subset(cases, claims),
        "excl_dominant": _run_subset(
            cases[~cases["benchmark_group_id"].isin(common.DOMINANT_GROUPS)],
            claims[~claims["benchmark_group_id"].isin(common.DOMINANT_GROUPS)],
        ),
    }

    (OUT_DIR / "results.json").write_text(
        json.dumps(results, indent=2), encoding="utf-8"
    )

    # Save tidy CSVs
    pd.DataFrame(results["full"]["case_level_day_precision"]["by_venue"]).to_csv(
        OUT_DIR / "latency_by_venue.csv", index=False
    )
    pd.DataFrame(results["full"]["case_level_day_precision"]["by_source_family"]).to_csv(
        OUT_DIR / "latency_by_source_family.csv", index=False
    )
    pd.DataFrame(results["full"]["claim_level_day_precision_by_source_class"]).to_csv(
        OUT_DIR / "latency_by_source_class.csv", index=False
    )

    # Plot 2-panel descriptive figure
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2))
    c_day = cases[cases["both_day_precision"]].copy()

    # Panel A: By venue (Polymarket vs Kalshi)
    ax = axes[0]
    venues = ["polymarket", "kalshi"]
    v_labels = ["Polymarket", "Kalshi"]
    v_data = [c_day[c_day["venue_clean"] == v]["latency_days"].values for v in venues]
    bp = ax.boxplot(
        v_data,
        tick_labels=[f"{lbl}\n(n={len(d)})" for lbl, d in zip(v_labels, v_data)],
        patch_artist=True,
        showfliers=True,
        widths=0.45,
        medianprops={"color": "#111111", "linewidth": 2},
    )
    colors = ["#1f77b4", "#ff7f0e"]
    for patch, col in zip(bp["boxes"], colors):
        patch.set_facecolor(col)
        patch.set_alpha(0.65)
    ax.axhline(0, color="#666666", linestyle="--", linewidth=0.9)
    ax.set_ylabel("Days from event to first claim")
    ax.set_title("A. Case latency by venue (day-precision)")
    ax.grid(axis="y", alpha=0.25)

    # Panel B: Claim-level latency by source class S1-S5
    ax = axes[1]
    cl_day = claims[claims["both_day_precision"]].copy()
    sc_order = ["S1", "S2", "S3", "S4", "S5"]
    sc_names = {
        "S1": "S1\nOfficial",
        "S2": "S2\nResearch",
        "S3": "S3\nPress",
        "S4": "S4\nOn-chain",
        "S5": "S5\nCode/Data",
    }
    sc_data = [cl_day[cl_day["source_class"] == sc]["claim_latency_days"].values for sc in sc_order]
    bp2 = ax.boxplot(
        sc_data,
        tick_labels=[f"{sc_names[sc]}\n(n={len(d)})" for sc, d in zip(sc_order, sc_data)],
        patch_artist=True,
        showfliers=True,
        widths=0.5,
        medianprops={"color": "#111111", "linewidth": 2},
    )
    pal = ["#2b5c8f", "#6a51a3", "#2ca02c", "#d62728", "#8c564b"]
    for patch, col in zip(bp2["boxes"], pal):
        patch.set_facecolor(col)
        patch.set_alpha(0.65)
    ax.axhline(0, color="#666666", linestyle="--", linewidth=0.9)
    ax.set_ylabel("Days from event to claim")
    ax.set_title("B. Claim latency by source class (day-precision)")
    ax.grid(axis="y", alpha=0.25)

    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig_event_to_claim_latency.pdf", bbox_inches="tight")
    fig.savefig(OUT_DIR / "fig_event_to_claim_latency.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    # Personal name check
    hits = common.check_no_personal_names(
        [
            OUT_DIR / "results.json",
            OUT_DIR / "latency_by_venue.csv",
            OUT_DIR / "latency_by_source_family.csv",
            OUT_DIR / "latency_by_source_class.csv",
        ]
    )
    assert len(hits) == 0, f"Personal name hash hits: {hits}"
    print("Appendix (e) complete. Personal name hits:", len(hits))
    print(
        "Day-precision overall median days (full):",
        results["full"]["case_level_day_precision"]["overall"],
    )
    print(
        "Day-precision overall median days (excl_dominant):",
        results["excl_dominant"]["case_level_day_precision"]["overall"],
    )


if __name__ == "__main__":
    main()

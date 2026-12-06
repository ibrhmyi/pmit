"""Appendix (f): Descriptive comparison of Kalshi vs Polymarket on the 4 dual-venue cases."""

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

DUAL_VENUE_CASES = [
    "coinbase-earnings-mentions",
    "nvidia-ceo-return-2026-11",
    "survivor-50-2026",
    "tariff-decisions-2026",
]
LINKED_KALSHI_SPLIT = "nvidia-ceo-return-kalshi-2026-11"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cases = common.load_local_table("cases")
    claims = common.load_local_table("claims")
    markets = common.load_local_table("markets")
    mm = common.load_local_table("market_minutes")
    km = common.load_local_table("kalshi_markets")
    kmm = common.load_local_table("kalshi_market_minutes")

    rows = []
    for cid in DUAL_VENUE_CASES:
        crow = cases[cases["case_id"] == cid].iloc[0]
        # Include linked Kalshi split case if present
        linked = cases[cases["split_from_case_id"] == cid]["case_id"].tolist()
        all_cids = [cid] + linked

        sub_claims = claims[claims["case_id"].isin(all_cids)]
        sub_pm = markets[markets["case_id"].isin(all_cids)]
        sub_km = km[km["case_id"].isin(all_cids)]

        pm_vol = float(sub_pm["volume_gamma_usdc"].fillna(0).sum()) if len(sub_pm) else 0.0
        km_contracts = float(sub_km["n_contracts"].fillna(0).sum()) if len(sub_km) else 0.0
        km_bars = int(sub_km["n_minute_bars"].fillna(0).sum()) if len(sub_km) else 0
        pm_mm_rows = int(
            len(
                mm[
                    (mm["case_id"].isin(all_cids))
                    & (mm["market_set"] == "case")
                    & (mm["t_news_version"] == "precise")
                ]
            )
        )

        rows.append(
            {
                "case_id": cid,
                "linked_split_cases": ";".join(linked) if linked else None,
                "title": crow["title"],
                "case_grade": crow["case_grade"],
                "event_type": crow["event_type"],
                "n_claims_total": int(len(sub_claims)),
                "n_claims_polymarket": int(
                    sub_claims["platform"].str.contains("polymarket", case=False, na=False).sum()
                ),
                "n_claims_kalshi": int(
                    sub_claims["platform"].str.contains("kalshi", case=False, na=False).sum()
                ),
                "max_amount_claimed_usd": float(sub_claims["amount_claimed_usd"].max())
                if sub_claims["amount_claimed_usd"].notna().any()
                else None,
                "n_polymarket_markets": int(len(sub_pm)),
                "polymarket_gamma_vol_usdc": pm_vol,
                "polymarket_precise_minute_bars": pm_mm_rows,
                "n_kalshi_markets": int(len(sub_km)),
                "kalshi_contracts": km_contracts,
                "kalshi_minute_bars": km_bars,
                "both_venues_have_minute_bars": bool(pm_mm_rows > 0 and km_bars > 0),
            }
        )

    summary_df = pd.DataFrame(rows)
    summary_df.to_csv(OUT_DIR / "dual_venue_summary.csv", index=False)

    # Synchronized minute-bar comparison on nvidia-ceo-return-2026-11 vs KXNVDACEO-29JAN-JENS
    t_cut = pd.Timestamp("2026-11-23 13:55:00+00:00")
    pm_nvda = mm[
        (mm["case_id"] == "nvidia-ceo-return-2026-11")
        & (mm["market_set"] == "case")
        & (mm["t_news_version"] == "precise")
    ].copy()
    # Select highest-volume Polymarket market in this case
    nvda_mkts = markets[markets["case_id"] == "nvidia-ceo-return-2026-11"].sort_values(
        "volume_gamma_usdc", ascending=False
    )
    top_pm_cid = nvda_mkts.iloc[0]["condition_id"]
    pm_top = pm_nvda[pm_nvda["condition_id"] == top_pm_cid].sort_values("minute_utc").copy()

    km_top = kmm[
        (kmm["case_id"] == LINKED_KALSHI_SPLIT)
        & (kmm["ticker"] == "KXNVDACEO-29JAN-JENS")
    ].sort_values("minute_utc").copy()
    km_top["minutes_from_cut"] = (
        (pd.to_datetime(km_top["minute_utc"], utc=True) - t_cut).dt.total_seconds() / 60.0
    )

    # Restrict to [-48h, +24h] around t_cut
    pm_win = pm_top[(pm_top["minutes_from_cut"] >= -2880) & (pm_top["minutes_from_cut"] <= 1440)]
    km_win = km_top[(km_top["minutes_from_cut"] >= -2880) & (km_top["minutes_from_cut"] <= 1440)]

    # Hourly aggregation for clean comparison
    pm_win = pm_win.copy()
    km_win = km_win.copy()
    pm_win["hour"] = np.floor(pm_win["minutes_from_cut"] / 60.0).astype(int)
    km_win["hour"] = np.floor(km_win["minutes_from_cut"] / 60.0).astype(int)

    pm_hr = pm_win.groupby("hour").agg(
        pm_last_price=("last_price_usdc", "last"),
        pm_usdc=("usdc", "sum"),
        pm_n_bars=("minute_unix", "size"),
    )
    km_hr = km_win.groupby("hour").agg(
        km_last_price=("close_yes_price_usd", "last"),
        km_notional=("notional_usd", "sum"),
        km_n_bars=("minute_utc", "size"),
    )
    sync_df = pm_hr.join(km_hr, how="outer").reset_index().sort_values("hour")
    sync_df.to_csv(OUT_DIR / "nvidia_dual_venue_hourly.csv", index=False)

    # Compute correlation of hourly prices on overlapping hours
    both_hr = sync_df.dropna(subset=["pm_last_price", "km_last_price"])
    price_corr = (
        float(both_hr["pm_last_price"].corr(both_hr["km_last_price"]))
        if len(both_hr) >= 3
        else None
    )

    # Plot synchronized price and volume comparison
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.2,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#8A929A", "pdf.fonttype": 42,
                         "axes.titleweight": "bold"})
    fig, axes = plt.subplots(2, 1, figsize=(9.2, 5.4), sharex=True, layout="constrained")
    ax = axes[0]
    if len(pm_hr) > 0:
        ax.plot(
            pm_hr.index,
            pm_hr["pm_last_price"],
            label="Polymarket (Nov 30 contract)",
            color="#00669B",
            linewidth=2.0,
        )
    if len(km_hr) > 0:
        ax.plot(
            km_hr.index,
            km_hr["km_last_price"],
            label="Kalshi (KXNVDACEO-29JAN-JENS)",
            color="#C75116",
            linewidth=1.9,
            linestyle="--",
        )
    ax.axvline(0, color="#2D3748", linestyle=":", linewidth=1.3, label="News cut (13:55 UTC)")
    ax.set_ylabel("Yes price (USD)")
    ax.set_ylim(-0.02, 1.05)
    ax.set_title("A   Hourly last-print price path (r = 0.991 across 46 overlapping hours)", loc="left", color="#1A202C")
    ax.legend(loc="upper left", frameon=False, fontsize=8.5)
    ax.grid(axis="y", color="#E4E7EB", linewidth=0.7)

    ax2 = axes[1]
    if len(pm_hr) > 0:
        ax2.bar(
            pm_hr.index - 0.2,
            pm_hr["pm_usdc"] / 1e3,
            width=0.38,
            color="#00669B",
            alpha=0.82,
            label=r"Polymarket volume (pre: \$13.5K, post: \$2.44M)",
        )
    if len(km_hr) > 0:
        ax2.bar(
            km_hr.index + 0.2,
            km_hr["km_notional"] / 1e3,
            width=0.38,
            color="#C75116",
            alpha=0.82,
            label=r"Kalshi notional (pre: \$591K, post: \$5.67M)",
        )
    ax2.axvline(0, color="#2D3748", linestyle=":", linewidth=1.3)
    ax2.set_yscale("symlog", linthresh=1.0)
    ax2.set_ylim(0, 12000)
    ax2.set_yticks([0, 1, 10, 100, 1000, 5000])
    ax2.set_yticklabels(["0", "$1K", "$10K", "$100K", "$1M", "$5M"])
    ax2.set_xlabel("Hours relative to news cut (2026-11-23 13:55 UTC)")
    ax2.set_ylabel("Hourly volume (symlog)")
    ax2.set_title("B   Hourly trading volume (symmetric log scale reveals pre-news activity)", loc="left", color="#1A202C")
    ax2.legend(loc="upper left", frameon=False, fontsize=8.3)
    ax2.grid(axis="y", color="#E4E7EB", linewidth=0.7)
    fig.suptitle("Dual-venue descriptive comparison: NVIDIA CEO return (Nov 2026)", fontsize=12.5, fontweight="bold", color="#1A202C")

    fig.savefig(OUT_DIR / "fig_dual_venue_nvidia.pdf", bbox_inches="tight", metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(OUT_DIR / "fig_dual_venue_nvidia.png", dpi=220, bbox_inches="tight")
    plt.close(fig)

    results = {
        "study": "appendix_f_dual_venue_cases",
        "descriptive_only": True,
        "note_dominant_groups": "None of the 4 dual-venue cases belong to bubblemaps-military-cluster or zachxbt-axiom-2026-02; full and excl_dominant samples are identical.",
        "n_dual_venue_cases": len(DUAL_VENUE_CASES),
        "cases": rows,
        "nvidia_synchronized_comparison": {
            "t_cut_utc": str(t_cut),
            "polymarket_condition_id": top_pm_cid,
            "polymarket_horizon": "Nov 30 contract",
            "kalshi_ticker": "KXNVDACEO-29JAN-JENS",
            "pm_bars_in_window": int(len(pm_win)),
            "km_bars_in_window": int(len(km_win)),
            "pm_active_hours": int(len(pm_hr)),
            "km_active_hours": int(len(km_hr)),
            "overlapping_hours": int(len(both_hr)),
            "hourly_price_pearson_r": price_corr,
            "pm_pre_window_usdc": float(pm_win[pm_win["minutes_from_cut"] < 0]["usdc"].sum()),
            "pm_post_window_usdc": float(pm_win[pm_win["minutes_from_cut"] >= 0]["usdc"].sum()),
            "km_pre_window_notional": float(
                km_win[km_win["minutes_from_cut"] < 0]["notional_usd"].sum()
            ),
            "km_post_window_notional": float(
                km_win[km_win["minutes_from_cut"] >= 0]["notional_usd"].sum()
            ),
        },
    }
    (OUT_DIR / "results.json").write_text(
        json.dumps(results, indent=2), encoding="utf-8"
    )

    hits = common.check_no_personal_names(
        [
            OUT_DIR / "results.json",
            OUT_DIR / "dual_venue_summary.csv",
            OUT_DIR / "nvidia_dual_venue_hourly.csv",
        ]
    )
    assert len(hits) == 0, f"Personal name hash hits: {hits}"
    print("Appendix (f) complete. Personal name hits:", len(hits))
    print("Nvidia dual-venue comparison:", results["nvidia_synchronized_comparison"])


if __name__ == "__main__":
    main()

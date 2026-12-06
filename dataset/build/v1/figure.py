"""Headline figure for the PMIT Dataset: documented cases over time by evidence grade + grade totals.
Writes release/docs/cases_timeline.png. Usage: python3 dataset/build/v1/figure.py"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
cases_pq = os.path.join(D, "release", "data", "cases.parquet")
wallets_pq = os.path.join(D, "release", "data", "wallets.parquet")

if os.path.exists(cases_pq) and os.path.exists(wallets_pq):
    c_all = pd.read_parquet(cases_pq)
    w = pd.read_parquet(wallets_pq)
    n_broad = w[w["label_broad"] == True].groupby("case_id").size()  # noqa: E712
else:
    c_all = pd.read_csv(os.path.join(D, "data", "cases.csv"), dtype=str, keep_default_na=False)
    w = pd.read_csv(os.path.join(D, "data", "wallet_labels.csv"), dtype=str, keep_default_na=False)
    n_broad = w[w["label_broad"].astype(str).str.lower() == "true"].groupby("case_id").size()

c_all["t"] = pd.to_datetime(c_all["event_date_earliest"], errors="coerce")
c_all["n"] = c_all["case_id"].map(n_broad).fillna(0).astype(int)

c = c_all[c_all["t"].notna() & (c_all["t"] >= "2022-06-01")].copy()
c = c.sort_values(["case_grade", "t", "case_id"]).reset_index(drop=True)

GRADES = ["E1", "E2", "E3", "E4", "E5", "E6"]
LABELS = [
    "E1  Adjudicated / sanction",
    "E2  Charged",
    "E3  Official inquiry",
    "E4  On-chain analysis",
    "E5  Pattern claim",
    "E6  Rule-based screen",
]
COLORS = {
    "E1": "#0F4C81",
    "E2": "#2563EB",
    "E3": "#0D9488",
    "E4": "#D97706",
    "E5": "#EA580C",
    "E6": "#64748B",
}

# Deterministic subtle jitter for dense rows (keeps exact dates intact on x-axis)
y_pos = []
for g in GRADES:
    sub = c[c["case_grade"] == g]
    idx_g = GRADES.index(g)
    offsets = np.zeros(len(sub))
    if len(sub) > 1:
        ts = sub["t"].astype("int64").to_numpy() / 1e9 / 86400.0
        pattern = [0.0, 0.14, -0.14, 0.24, -0.24]
        k = 0
        for i in range(len(ts)):
            if i > 0 and (ts[i] - ts[i - 1]) < 35:
                k = (k + 1) % len(pattern)
                offsets[i] = pattern[k]
            else:
                k = 0
                offsets[i] = 0.0
    for row_i, off in zip(sub.index, offsets):
        y_pos.append((row_i, idx_g + off))
c["y"] = pd.Series(dict(y_pos))

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Helvetica", "Arial"],
    "axes.edgecolor": "#D1D5DB",
    "axes.linewidth": 0.8,
})

fig, (ax, ax_bar) = plt.subplots(
    1, 2,
    figsize=(13.2, 5.4),
    dpi=220,
    gridspec_kw={"width_ratios": [3.35, 1.0], "wspace": 0.08},
    sharey=True,
)
fig.patch.set_facecolor("#FFFFFF")

# --- Left panel: timeline ---
ax.set_facecolor("#FFFFFF")
for idx in range(len(GRADES)):
    if idx % 2 == 1:
        ax.axhspan(idx - 0.48, idx + 0.48, color="#F8FAFC", zorder=0)

for g in GRADES:
    sub = c[c["case_grade"] == g]
    # Plot larger bubbles first or smaller on top so small bubbles aren't hidden
    sub = sub.sort_values("n", ascending=False)
    sizes = 34 + 14.5 * sub["n"]
    ax.scatter(
        sub["t"],
        sub["y"],
        s=sizes,
        color=COLORS[g],
        alpha=0.84,
        edgecolor="#FFFFFF",
        linewidth=0.9,
        zorder=3,
    )

# Clean, non-crossing callouts placed in verified open whitespace
callouts = [
    ("us-iran-strike-2026-02-28", "US–Iran strike (52)\n+ Axiom (11) & military cluster (9)", (pd.Timestamp("2026-12-18"), 3.55), "right"),
    ("kpmg-earnings-2025-26", "KPMG earnings (22)", (pd.Timestamp("2024-09-15"), 3.42), "right"),
    ("nobel-peace-2025", "Nobel Peace Prize (8)", (pd.Timestamp("2024-11-15"), 2.45), "right"),
    ("maduro-2026-01", "Maduro (7)", (pd.Timestamp("2026-05-10"), 1.00), "left"),
    ("israel-rising-lion-2025-06", "Israel–Iran (5)", (pd.Timestamp("2024-11-15"), 1.00), "right"),
]
for cid, text, xy_text, ha in callouts:
    row = c[c["case_id"] == cid]
    if row.empty:
        continue
    r = row.iloc[0]
    ax.annotate(
        text,
        xy=(r["t"], r["y"]),
        xytext=xy_text,
        ha=ha,
        va="center",
        fontsize=8.2,
        color="#1F2937",
        linespacing=1.25,
        bbox=dict(boxstyle="round,pad=0.28", fc="#FFFFFF", ec="#D1D5DB", lw=0.75, alpha=0.96),
        arrowprops=dict(arrowstyle="-", color="#9CA3AF", lw=0.9, shrinkA=2, shrinkB=7),
        zorder=5,
    )

ax.set_yticks(range(len(GRADES)))
ax.set_yticklabels(LABELS, fontsize=9.5, color="#111827")
ax.set_ylim(5.55, -0.55)
ax.set_xlim(pd.Timestamp("2023-01-01"), pd.Timestamp("2026-12-31"))
ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax.tick_params(axis="x", labelsize=8.8, colors="#4B5563", length=4)
ax.tick_params(axis="y", length=0, pad=8)
ax.grid(axis="x", color="#E5E7EB", linestyle="-", linewidth=0.7, zorder=1)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_visible(False)
ax.set_title("Event timeline (99 dated cases, Mar 2023 – Nov 2026; circle size = documented wallets)", fontsize=9.5, color="#374151", loc="left", pad=8)

# --- Right panel: total cases per grade (all 111 cases) ---
ax_bar.set_facecolor("#FFFFFF")
for idx in range(len(GRADES)):
    if idx % 2 == 1:
        ax_bar.axhspan(idx - 0.48, idx + 0.48, color="#F8FAFC", zorder=0)

counts = [int((c_all["case_grade"] == g).sum()) for g in GRADES]
bars = ax_bar.barh(
    range(len(GRADES)),
    counts,
    height=0.52,
    color=[COLORS[g] for g in GRADES],
    alpha=0.88,
    zorder=3,
)
for bar, val in zip(bars, counts):
    ax_bar.text(
        val + 1.4,
        bar.get_y() + bar.get_height() / 2,
        str(val),
        va="center",
        ha="left",
        fontsize=9.2,
        fontweight="bold",
        color="#111827",
    )

ax_bar.set_xlim(0, max(counts) + 14)
ax_bar.tick_params(axis="y", length=0)
ax_bar.tick_params(axis="x", labelsize=8.5, colors="#4B5563")
ax_bar.set_xticks([0, 20, 40, 60])
ax_bar.grid(axis="x", color="#E5E7EB", linestyle="-", linewidth=0.7, zorder=1)
ax_bar.spines["top"].set_visible(False)
ax_bar.spines["right"].set_visible(False)
ax_bar.spines["left"].set_color("#E5E7EB")
ax_bar.set_title(f"All {len(c_all)} cases", fontsize=9.5, color="#374151", loc="left", pad=8)

# Main header + footer
fig.suptitle(
    "PMIT Dataset v2.1.0 — Suspected Informed Trading on Prediction Markets",
    x=0.04,
    y=0.975,
    ha="left",
    fontsize=13.5,
    fontweight="bold",
    color="#0F172A",
)
fig.text(
    0.04,
    0.922,
    "Every label is a public allegation by a named source, not a finding of guilt  ·  Venues: Polymarket (87), Kalshi (19), Other (5)  ·  12 cases undated or pre-2022",
    ha="left",
    fontsize=8.8,
    color="#4B5563",
)

plt.subplots_adjust(left=0.175, right=0.975, top=0.84, bottom=0.10)
out_rel = os.path.join(D, "release", "docs", "cases_timeline.png")
plt.savefig(out_rel, dpi=220, facecolor="#FFFFFF")
out_safe = os.path.join(D, "release_safe", "docs", "cases_timeline.png")
if os.path.isdir(os.path.dirname(out_safe)):
    plt.savefig(out_safe, dpi=220, facecolor="#FFFFFF")
print("ok", len(c_all), "total,", len(c), "plotted ->", out_rel)

"""Reproduce the PMIT v2.0.0 preregistered leakage event study."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.text import Text

OUT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(OUT.parent))
import common

GROUP = "benchmark_group_id"
KEY = ["case_id", "condition_id"]
SETS = ("case", "twin", "placebo")
HOURS = range(-48, 25)
DRIFTS = ("drift_24h", "drift_6h", "drift_1h", "drift_24h_fallback")
SHARES = ("share_final_raw", "share_final_winsorized", "share_final_unfloored_median",
          "share_event_48h")
VOLUMES = ("volume_log_ratio_24h", "volume_multiple_24h", "volume_rate_ratio_6h")
METRICS = (*DRIFTS, *SHARES, *VOLUMES)
MATCHED = (*DRIFTS, *VOLUMES)
SAMPLES = {
    "primary_precise": ("precise", "positive"),
    "primary_precise_no_day_fallback": ("precise", "no_day_fallback"),
    "all_reliable_precise": ("precise", "all"),
    "claim_positions_precise": ("precise", "claim"),
    "positive_day": ("day", "positive"),
    "grades_e1_e4_precise": ("precise", "e1_e4"),
    "grade_e5_precise": ("precise", "e5"),
}


def alignment(outcomes, winner):
    labels = outcomes.split(";") if isinstance(outcomes, str) else []
    if (len(labels) != 2 or len(set(labels)) != 2 or not all(labels)
            or not isinstance(winner, str) or winner not in labels):
        return np.nan
    tracked = "Yes" if "Yes" in labels else labels[0]
    return int(winner != tracked)


def inputs():
    cases = common.load_local_table("cases", ["case_id", GROUP, "case_grade", "is_positive",
                                            "family"])
    cases["positive"] = common.is_eligible_positive_case(cases)
    markets = common.load_local_table("markets", KEY + [
        "outcomes", "outcome", "t_news_reliable",
        "t_news_market_method", "t_news_market_source_case", "t_news_precise_precision",
    ])
    markets = markets.merge(cases[["case_id", GROUP, "case_grade", "positive"]],
                            on="case_id", validate="many_to_one")
    claims = common.load_local_table("claim_positions", KEY).drop_duplicates()
    markets = markets.merge(claims.assign(claim=True), on=KEY, how="left", validate="one_to_one")
    markets["claim"] = markets["claim"].eq(True)
    metadata = [markets.assign(market_set="case")]
    links = {}
    for arm in SETS[1:]:
        condition, outcomes, outcome = (f"{arm}_{col}" for col in ("condition_id", "outcomes",
                                                                  "outcome"))
        matches = common.load_local_table(f"{arm}_markets",
                                         ["case_id", "case_condition_id", condition, outcomes, outcome])
        matches = matches.dropna(subset=[condition, "case_condition_id"])
        links[arm] = matches[["case_id", "case_condition_id", condition]].rename(
            columns={condition: "control_id", "case_condition_id": "condition_id"}).drop_duplicates()
        metadata.append(matches[["case_id", condition, outcomes, outcome]].rename(
            columns={condition: "condition_id", outcomes: "outcomes", outcome: "outcome"}
        ).drop_duplicates().assign(market_set=arm))
    identifiers = ["market_set", *KEY]
    meta = pd.concat(metadata, ignore_index=True)
    meta["flip"] = [alignment(o, w) for o, w in zip(meta.outcomes, meta.outcome)]
    markets = markets.merge(meta.loc[meta.market_set.eq("case"), KEY + ["flip"]],
                            on=KEY, validate="one_to_one")
    minutes = common.load_local_table("market_minutes", [
        *identifiers, "t_news_version", "t_news_reliable", "minute_unix",
        "minutes_from_cut", "last_price_usdc", "usdc",
    ])
    minutes = minutes[minutes.t_news_reliable & minutes.minutes_from_cut.between(-2880, 1440)]
    minutes = minutes.merge(meta[identifiers + ["flip"]], on=identifiers, how="left",
                            validate="many_to_one").sort_values("minute_unix")
    return markets, links, minutes


def measure_market(data):
    minute = data.minutes_from_cut.to_numpy()
    price = data.last_price_usdc.to_numpy(copy=True)
    dollars = data.usdc.to_numpy()
    flip = data.flip.iloc[0]
    if flip == 1:
        price = 1 - price
    elif pd.isna(flip):
        price[:] = np.nan
    price[~np.isfinite(price) | (price < 0) | (price > 1)] = np.nan

    def indices(left, right):
        return np.flatnonzero((minute >= left) & (minute < right) & np.isfinite(price))

    def last(left, right):
        ix = indices(left, right)
        return price[ix[-1]] if len(ix) else np.nan

    def volume(left, right):
        return dollars[(minute >= left) & (minute < right)].sum()

    base = last(-2880, -1440)
    pre = last(-1440, 0)
    post = last(0, 1441)
    drift = pre - base
    fallback_drift = drift
    used_fallback = False
    if np.isnan(base):
        start = indices(-2880, -720)
        end = indices(-1440, 0)
        if len(start) and len(end) and start[0] < end[-1]:
            fallback_drift = price[end[-1]] - price[start[0]]
            used_fallback = True
    move = 1 - base
    unfloored = drift / move if move > 0 else np.nan
    raw = unfloored if move >= 0.05 - 1e-12 else np.nan
    event_move = post - base
    event_share = drift / event_move if abs(event_move) > 1e-12 else np.nan
    v_base = volume(-2880, -1440)
    multiple = (volume(-1440, 0) + 1) / (v_base + 1)
    rate6 = 4 * volume(-360, 0) / v_base if v_base > 0 else np.nan
    metrics = dict(
        drift_24h=drift, drift_24h_fallback=fallback_drift, used_fallback=used_fallback,
        drift_6h=(last(-360, 0) - last(-1440, -360)) if np.isfinite(drift) else np.nan,
        drift_1h=(last(-60, 0) - last(-1440, -60)) if np.isfinite(drift) else np.nan,
        share_final_raw=raw, share_final_winsorized=np.clip(raw, -1, 1),
        share_final_unfloored_median=unfloored, share_event_48h=event_share,
        volume_log_ratio_24h=np.log(multiple), volume_multiple_24h=multiple,
        volume_rate_ratio_6h=rate6, has_base_price=np.isfinite(base),
        has_pre_price=np.isfinite(pre), has_post_price=np.isfinite(post),
        has_pre_tape=bool(np.any(minute < 0)), has_baseline_volume=v_base > 0,
    )
    # The path uses right-labeled hourly bins. No quote is carried across an empty hour.
    hit = (minute // 60 + 1).clip(-47, 24)
    path_price = np.full(len(HOURS), np.nan)
    valid = np.flatnonzero(np.isfinite(price))
    for i in valid:
        path_price[hit[i] + 48] = price[i]
    path_price[0] = last(-2880, -2879)
    hourly_volume = np.bincount(hit + 48, weights=dollars, minlength=len(HOURS))
    path_volume = (hourly_volume / (v_base / 24) if v_base > 0 and pd.notna(flip)
                   else np.full(len(HOURS), np.nan))
    path_volume[0] = np.nan
    return metrics, path_price, path_volume


def measurements(minutes):
    scalar, hourly = [], []
    keys = ["t_news_version", "market_set", *KEY]
    for key, bars in minutes.groupby(keys, sort=True, observed=True):
        metrics, price, ratio = measure_market(bars)
        if pd.isna(bars.flip.iloc[0]):
            metrics = {col: np.nan for col in metrics}
        elif not metrics["has_pre_tape"]:
            metrics.update(dict.fromkeys(VOLUMES, np.nan))
        scalar.append((*key, *metrics.values()))
        hourly.append(pd.DataFrame(dict(zip(keys, key)), index=HOURS).assign(
            hour=list(HOURS), price=price, relative_volume=ratio))
    return (pd.DataFrame(scalar, columns=[*keys, *metrics]),
            pd.concat(hourly, ignore_index=True))


def counts(data, market_column="condition_id"):
    return {"n_groups": int(data[GROUP].nunique()), "n_cases": int(data.case_id.nunique()),
            "n_markets": int(data[market_column].nunique())}


def bootstrap(values, null=0, median=False):
    values = values.dropna()
    if not median:
        stat = common.cluster_bootstrap_mean(values, null_value=null if null is not None else 0)
        stat["estimate"] = stat.pop("mean")
        stat.pop("median")
    else:
        n = len(values)
        stat = common.cluster_bootstrap_mean(values, null_value=null)
        stat["estimate"] = stat.pop("median")
        stat.pop("mean")
        if n > 1:
            rng = np.random.default_rng(common.DEFAULT_SEED)
            draws = rng.integers(0, n, (common.DEFAULT_BOOT_REPS, n))
            reps = np.median(values.to_numpy()[draws], axis=1)
            stat["se"] = float(reps.std(ddof=1))
            stat["ci_low"], stat["ci_high"] = map(float, np.percentile(reps, [2.5, 97.5]))
            stat["p_value"] = float(min(1, 2 * min(np.mean(reps <= null), np.mean(reps >= null))))
    if null is None:
        stat["p_value"] = None
    stat["null"] = null
    stat["low_power"] = stat["n_groups"] < 6
    stat["inference"] = ("no_data" if not stat["n_groups"] else
                         "one_group" if stat["n_groups"] == 1 else
                         "no_null_pre_registered" if null is None else
                         "null_not_rejected" if stat["ci_low"] <= null <= stat["ci_high"]
                         else "interval_excludes_null")
    return stat


def estimate(data, field, null=0, median=False, contributors=None, difference=False):
    eligible = data.dropna(subset=[field])
    grouped = eligible.groupby(GROUP, sort=True)[field]
    values = grouped.median() if median else grouped.mean()
    sample = counts(eligible)
    per_group = eligible.groupby(GROUP, sort=True).agg(
        n_cases=("case_id", "nunique"), n_markets=("condition_id", "nunique"))
    if contributors is not None:
        matched = contributors.merge(eligible[[*KEY, GROUP]], on=KEY, validate="many_to_one")
        sample["n_case_markets"] = sample["n_markets"]
        sample["n_control_markets"] = int(matched.control_id.nunique())
        sample["n_matched_links"] = len(matched)
        market_ids = matched[[GROUP, "control_id"]].rename(columns={"control_id": "condition_id"})
        if difference:
            market_ids = pd.concat([market_ids, eligible[[GROUP, "condition_id"]]])
        sample["n_markets"] = int(market_ids.condition_id.nunique())
        per_group["n_markets"] = market_ids.groupby(GROUP).condition_id.nunique()
    return ({**bootstrap(values, null, median), **sample},
            per_group.assign(value=values, n_groups=1))


def scalar_results(anchors, arm_data, links):
    results, group_data = {}, []
    for field in METRICS:
        null = 1 if field in VOLUMES[1:] else 0
        results[field], table = estimate(anchors, field, null,
                                         median=(field == "share_final_unfloored_median"))
        group_data.append(table.add_prefix(f"{field}__"))
    exclusions = {}
    for arm in SETS[1:]:
        matched = links[arm].merge(anchors[KEY + [GROUP]], on=KEY, validate="many_to_one")
        control = arm_data[arm].rename(columns={"condition_id": "control_id"})
        matched = matched.merge(control, on=["case_id", "control_id"], how="left",
                                validate="many_to_one", indicator=True)
        def link_counts(mask):
            subset = matched.loc[mask]
            return {**counts(subset, "control_id"), "n_matched_links": len(subset)}

        exclusions[arm] = {
            "candidate_links": link_counts(matched.index),
            "no_reliable_in_window_tape": link_counts(matched._merge.eq("left_only")),
            "unresolved_or_nonbinary_with_tape": link_counts(
                matched._merge.eq("both") & matched.has_base_price.isna()),
            "resolved_with_tape_missing_base_price": link_counts(matched.has_base_price.eq(False)),
            "resolved_with_tape_missing_pre_price": link_counts(matched.has_pre_price.eq(False)),
        }
        for field in MATCHED:
            pairs = matched.dropna(subset=[field])
            averages = pairs.groupby(KEY, sort=True)[field].mean().rename("control")
            comparison = anchors[KEY + [GROUP, field]].join(averages, on=KEY)
            comparison["control"] = comparison.control.where(comparison[field].notna())
            comparison["difference"] = comparison[field] - comparison.control
            for column, name, ref in (
                ("control", f"{arm}_{field}", 1 if field in VOLUMES[1:] else 0),
                ("difference", f"case_minus_{arm}_{field}", 0),
            ):
                results[name], table = estimate(comparison, column, ref,
                                                contributors=pairs[KEY + ["control_id"]],
                                                difference=(column == "difference"))
                group_data.append(table.add_prefix(f"{name}__"))
    return results, pd.concat(group_data, axis=1), exclusions


def event_paths(anchors, hourly, links, sample, split):
    anchor_keys = anchors.loc[anchors.has_pre_price.notna(), KEY + [GROUP]]
    rows = []
    for arm in SETS:
        path = hourly[arm]
        if arm == "case":
            path = path.merge(anchor_keys, on=KEY, validate="many_to_one")
        else:
            matches = links[arm].merge(anchor_keys, on=KEY, validate="many_to_one")
            path = matches.merge(path.rename(columns={"condition_id": "control_id"}),
                                 on=["case_id", "control_id"])
        for metric, null in [("price", None), ("relative_volume", 1)]:
            eligible = path.dropna(subset=[metric])
            if arm == "case":
                within = eligible
                id_col = "condition_id"
            else:
                within = eligible.groupby([GROUP, *KEY, "hour"], sort=True)[metric].mean().reset_index()
                id_col = "control_id"
            sizes = eligible.groupby("hour").agg(n_cases=("case_id", "nunique"),
                                                  n_markets=(id_col, "nunique"))
            grouped = within.groupby(["hour", GROUP], sort=True)[metric].mean()
            by_hour = dict(iter(grouped.groupby(level="hour", sort=False)))
            for hour in HOURS:
                values = by_hour.get(hour, pd.Series(dtype=float))
                size = sizes.loc[hour].to_dict() if hour in sizes.index else dict(n_cases=0, n_markets=0)
                rows.append(dict(sample=sample, split=split, arm=arm, metric=metric,
                                 hour=hour, **bootstrap(values, null), **size))
    return rows


def select(markets, scalar, hourly, links):
    version_data = {
        version: {arm: scalar.loc[scalar.t_news_version.eq(version) & scalar.market_set.eq(arm)].
                  drop(columns=["t_news_version", "market_set"]) for arm in SETS}
        for version in ("precise", "day")
    }
    path_data = {
        version: {arm: hourly.loc[hourly.t_news_version.eq(version) & hourly.market_set.eq(arm)].
                  drop(columns=["t_news_version", "market_set"]) for arm in SETS}
        for version in ("precise", "day")
    }
    positive = markets.positive
    source_precision = markets.t_news_market_source_case.map(
        markets.groupby("case_id").t_news_precise_precision.first()
    )
    is_day_fallback = (
        markets.t_news_market_method.eq("case_time")
        & source_precision.eq("day_fallback")
    )
    predicates = dict(positive=positive,
                      no_day_fallback=positive & ~is_day_fallback,
                      all=np.ones(len(markets), dtype=bool),
                      claim=positive & markets.claim,
                      e1_e4=positive & markets.case_grade.isin(["E1", "E2", "E3", "E4"]),
                      e5=positive & markets.case_grade.eq("E5"))
    all_results, all_paths = {}, []
    primary_groups = None
    for name, (version, predicate) in SAMPLES.items():
        data = version_data[version]
        pool = markets.loc[predicates[predicate]].merge(data["case"], on=KEY, how="left",
                                                        validate="one_to_one", indicator=True)
        all_results[name] = {}
        for split, dropped in [("full", frozenset()), ("excl_dominant", common.DOMINANT_GROUPS)]:
            candidates = pool[~pool[GROUP].isin(dropped)]
            reliable = candidates[candidates.t_news_reliable]
            anchors = reliable[reliable.flip.notna()]
            observed = anchors[anchors._merge.eq("both")]
            summary, group_stats, match_exclusions = scalar_results(anchors, data, links)
            excluded = pool[pool[GROUP].isin(dropped) & pool.t_news_reliable & pool.flip.notna()]
            all_results[name][split] = {
                "counts": {"candidate_markets_before_filters": counts(candidates),
                           "excluded_dominant_reliable_resolved": counts(excluded),
                           "unreliable": counts(candidates[~candidates.t_news_reliable]),
                           "unresolved_or_nonbinary": counts(reliable[reliable.flip.isna()]),
                           "reliable_resolved": counts(anchors),
                           "no_reliable_in_window_tape": counts(anchors[anchors._merge.eq("left_only")]),
                           "missing_baseline_price_with_tape": counts(observed[observed.has_base_price.eq(False)]),
                           "missing_pre_price_with_tape": counts(observed[observed.has_pre_price.eq(False)]),
                           "missing_post_price_with_tape": counts(observed[observed.has_post_price.eq(False)]),
                           "fallback_price_used": counts(observed[observed.used_fallback.eq(True)]),
                           "final_share_floor_excluded": counts(observed[
                               observed.drift_24h.notna() & observed.share_final_raw.isna()]),
                           "zero_baseline_volume_with_tape": counts(observed[observed.has_baseline_volume.eq(False)]),
                           "no_pre_tape_with_post_tape": counts(observed[observed.has_pre_tape.eq(False)])},
                "matched_control_exclusions": match_exclusions,
                "metrics": summary,
            }
            all_paths.extend(event_paths(anchors, path_data[version], links, name, split))
            if name == "primary_precise" and split == "full":
                primary_groups = anchors.groupby(GROUP, sort=True).agg(
                    n_cases=("case_id", "nunique"), n_markets=("condition_id", "nunique")
                ).assign(n_groups=1, dominant=lambda x: x.index.isin(common.DOMINANT_GROUPS))
                primary_groups = primary_groups.join(group_stats)
    return all_results, primary_groups, pd.DataFrame(all_paths)


def draw(path):
    colors = {"case": "#00669B", "twin": "#C75116", "placebo": "#007D61"}
    styles = {"case": "-", "twin": "--", "placebo": "-."}
    labels = {"case": "Case markets", "twin": "Matched twins", "placebo": "Matched placebos"}
    plt.rcParams.update({"font.size": 9.5, "font.family": "DejaVu Sans", "pdf.fonttype": 42,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#8A929A", "axes.labelcolor": "#222832",
                         "xtick.color": "#222832", "ytick.color": "#222832"})
    fig, axes = plt.subplots(2, 1, figsize=(8.4, 6.2), sharex=True)
    fig.subplots_adjust(left=.11, right=.97, top=.80, bottom=.13, hspace=.34)
    fig.text(.11, .945, "Pre-news price drift and hourly trading volume", fontsize=14.5, weight="bold", color="#1A202C")
    fig.text(.11, .905, "Reliable precise-version cuts · eligible positive-allegation sample (30 groups, 494 markets)", fontsize=9.2, color="#4A5568")
    initial = path[(path["sample"] == "primary_precise") & (path["split"] == "full")]
    for ax, metric, title, ylabel in (
        (axes[0], "price", "A   Outcome-aligned price path", "Price of eventual winner"),
        (axes[1], "relative_volume", "B   Hourly tracked-token volume", "Multiple of baseline rate"),
    ):
        ax.set_title(title, loc="left", fontsize=11, weight="bold", pad=7, color="#1A202C")
        ax.set_ylabel(ylabel)
        ax.set_xlim(-48, 24)
        ax.set_xticks(range(-48, 25, 12))
        ax.grid(axis="y", color="#E4E7EB", linewidth=.7)
        ax.set_axisbelow(True)
        ax.axvspan(-24, 0, color="#EEF4F8", alpha=.65, zorder=0)
        ax.axvline(0, color="#2D3748", lw=1.1, ls=":", alpha=.85)
        for arm in SETS:
            series = initial[initial.arm.eq(arm) & initial.metric.eq(metric)]
            ax.plot(series.hour, series.estimate, color=colors[arm], linestyle=styles[arm],
                    label=labels[arm], lw=1.9 if arm == "case" else 1.45, alpha=1.0 if arm == "case" else 0.88)
            if metric == "price":
                ax.fill_between(series.hour, series.ci_low, series.ci_high,
                                where=series.n_groups.ge(2), color=colors[arm], alpha=.13,
                                linewidth=0)
        if metric == "price":
            ax.set_ylim(0.25, 1.02)
            ax.text(-12, 0.31, "Pre-news window\n24h case drift: +12.2 pp\n(vs. twin +9.8, placebo +8.8)",
                    ha="center", va="bottom", fontsize=8.3, color="#004C75",
                    bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor="#CBD5E0", alpha=0.92))
            ax.text(0.8, 0.30, "News cut (t = 0)", fontsize=8.2, color="#2D3748", va="bottom")
        else:
            ax.set_yscale("symlog", linthresh=1)
            ax.set_ylim(bottom=0)
            ax.axhline(1, color="#718096", linestyle=":", linewidth=.85)
            ax.text(-47, 1500, "Raw placebo multiples spike due to thin baseline volume",
                    fontsize=8.0, color="#4A5568", va="top")
        ax.tick_params(length=3)
    handles, names = axes[0].get_legend_handles_labels()
    fig.legend(handles, names, loc="upper left", bbox_to_anchor=(.104, .890),
               ncol=3, frameon=False, fontsize=9.2)
    axes[1].set_xlabel("Hours from news cut or matched reference cut")
    fig.text(.11, .042, "Shaded bands: pointwise 95% cluster-bootstrap CIs over benchmark groups. Unobserved hours are not carried forward.",
             fontsize=8.1, color="#525B64")
    fig.canvas.draw()
    figure_text = "\n".join(item.get_text() for item in fig.findobj(Text))
    base = OUT / "fig_leakage_event_study"
    fig.savefig(base.with_suffix(".pdf"), metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(base.with_suffix(".png"), dpi=220)
    plt.close(fig)
    return figure_text


def summarize(results, figure_text_path):
    def cell(record):
        size = f"{record['n_groups']}/{record['n_cases']}/{record['n_markets']}"
        if record["estimate"] is None:
            return f"NA ({size})"
        p = "NA" if record["p_value"] is None else (
            "<.001" if record["p_value"] < .001 else f"{record['p_value']:.3f}")
        return (f"{record['estimate']:.3g} [{record['ci_low']:.3g}, {record['ci_high']:.3g}]; "
                f"p={p}; {size}")

    def row(name, samples, key):
        return f"| {name} | {cell(samples['full']['metrics'][key])} | {cell(samples['excl_dominant']['metrics'][key])} |"

    primary = results["primary_precise"]
    out = [
        "# Study (a): Leakage event study", "",
        "PMIT v2.0.0 · Polymarket only · public allegations, not findings of guilt.", "",
        "Cells show estimate [95% pointwise cluster-bootstrap CI]; two-sided bootstrap "
        "p-value; **groups/cases/distinct markets**. For paired contrasts the market count "
        "includes both legs; for standalone matched-arm means it counts controls. "
        "Price changes are in probability units. Bootstrap p-values are descriptive, "
        "not adjusted for multiple comparisons. NA marks missing estimates or inference.", "",
        "| Primary precise sample | Full | Excluding the two dominant groups |",
        "|---|---:|---:|",
    ]
    labels = {
        "drift_24h": "Price drift, last 24h", "drift_6h": "Price drift, last 6h",
        "drift_1h": "Price drift, last 1h", "drift_24h_fallback": "Price drift, fallback baseline",
        "share_final_raw": "Share of final move, raw",
        "share_final_winsorized": "Share of final move, winsorized",
        "share_final_unfloored_median": "Share of final move, unfloored median",
        "share_event_48h": "Share of observed 48h move",
        "volume_log_ratio_24h": "24h log volume ratio",
        "volume_multiple_24h": "24h volume multiple",
        "volume_rate_ratio_6h": "6h hourly volume rate ratio",
    }
    for key, label in labels.items():
        out.append(row(label, primary, key))
        if key in MATCHED:
            for arm in SETS[1:]:
                out.append(row(f"↳ {arm.capitalize()} mean", primary, f"{arm}_{key}"))
                out.append(row(f"↳ Case minus {arm}", primary, f"case_minus_{arm}_{key}"))
    out.extend(["", "## Sensitivity checks", "",
                "Every estimand and hourly path is available by split for these samples. "
                "The table shows the strict 24h drift and paired 24h drift contrasts.", "",
                "| Sensitivity | Full | Excluding the two dominant groups |", "|---|---:|---:|"])
    for name, label in [
        ("all_reliable_precise", "All reliable cases"),
        ("claim_positions_precise", "Claim-mapped markets"),
        ("positive_day", "Day cuts"),
        ("grades_e1_e4_precise", "E1–E4 cases"),
        ("grade_e5_precise", "E5 cases"),
    ]:
        out.append(row(label, results[name], "drift_24h"))
        for arm in SETS[1:]:
            out.append(row(f"↳ Case minus {arm}", results[name], f"case_minus_{arm}_drift_24h"))
    out.extend(["", "## Coverage, nulls and interpretation", ""])
    for split, name in [("full", "Full"), ("excl_dominant", "Excluding dominant groups")]:
        c = primary[split]["counts"]
        coverage = "; ".join(f"{key.replace('_', ' ')} "
                             f"{v['n_groups']}/{v['n_cases']}/{v['n_markets']}"
                             for key, v in c.items())
        m = primary[split]["metrics"]
        unresolved = [key for key, x in m.items() if x["inference"] in
                      {"no_data", "one_group", "null_not_rejected"}]
        small = [key for key, x in m.items() if x["low_power"]]
        out.extend([f"- **{name}:** {coverage}.",
                    f"  Primary-sample metrics without null exclusion or estimable inference: "
                    f"{', '.join(unresolved) or 'none'}. Metrics with fewer than six groups: "
                    f"{', '.join(small) or 'none'}."])
    out.extend([
        "- `results.json` logs missingness, match exclusions, nulls and low power for each "
        "sample/split. `event_path.csv` reports the same diagnostics and per-hour sample sizes. "
        "A CI containing the null is not evidence of no effect; one-group intervals are degenerate.",
        "- Group means equally weight case-market anchors; available resolved matched markets "
        "are averaged inside each anchor before pairing. A repeated control can support multiple "
        "anchors but counts only once as a distinct market. The unfloored statistic is the median "
        "of group medians; the observed-move share uses the last post-cut print and a nonzero "
        "signed denominator, so the ratio can lie outside [0, 1].",
        "- Strict drift uses the last baseline and last pre-cut prints. Short-window drift requires "
        "a print inside the sub-window and a preceding print within the 24h pre-news window. "
        "Fallback uses the earliest print in [−48h, −12h) only when the strict baseline is empty "
        "and a later pre-cut print exists. Case grades outside E1–E5 remain eligible for the "
        "primary sample but are not assigned to either grade stratum.",
        "- Minute offsets are the released offsets, not reconstructed exact trade timestamps. "
        "Volume is released tracked-token USDC, not order-book liquidity: an empty pre-cut "
        "window is zero recorded volume, not proof of no trading. Scalar volume requires some "
        "pre-cut tape; the 6h rate ratio and hourly relative volume require a positive baseline "
        "rate. Ratios can be very large where baseline volume is small, particularly for raw "
        "multiples. Volume-multiple contrasts subtract the matched mean rather than divide by it.",
        "- Hours are right-labeled; 0 is the last strictly pre-cut hour, +24 includes "
        "the released +24h boundary, and −48 is a price-only endpoint when observed. "
        "No price is carried across an unobserved hour. Hourly composition can change; absence "
        "of an observed price is not a zero price. The figure shows the full primary sample; "
        "all exclusion and sensitivity paths and intervals are in the CSV.",
        "- Sample selection, uneven tape coverage and market matching limit generalization. "
        "Outcome alignment is ex-post; the study does not identify informed traders, show "
        "that any named allegation is true, or validate a live detector.",
    ])
    path = OUT / "SUMMARY.md"
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    paths = [OUT / name for name in ("run_study_a.py", "results.json", "group_summary.csv",
                                    "event_path.csv", "fig_leakage_event_study.pdf",
                                    "fig_leakage_event_study.png", "SUMMARY.md")]
    paths.append(figure_text_path)
    if common.check_no_personal_names(paths):
        raise RuntimeError("Withheld personal-name hash check failed.")
    with path.open("a", encoding="utf-8") as stream:
        stream.write("- `common.check_no_personal_names`: **0 hits** across the script and "
                     "deliverables, including rendered figure text.\n")
    if common.check_no_personal_names([path]):
        raise RuntimeError("Withheld personal-name hash check failed in the final summary.")


def main():
    markets, links, minutes = inputs()
    scalar, hourly = measurements(minutes)
    del minutes
    results, groups, paths = select(markets, scalar, hourly, links)
    output = {
        "study": "a", "data_version": "PMIT v2.0.0", "bootstrap_reps": common.DEFAULT_BOOT_REPS,
        "seed": common.DEFAULT_SEED, "dominant_groups_excluded": sorted(common.DOMINANT_GROUPS),
        "event_path_file": "event_path.csv", "sample_results": results,
        "event_path": json.loads(paths.to_json(orient="records", double_precision=15)),
    }
    (OUT / "results.json").write_text(json.dumps(output, indent=2, allow_nan=False) + "\n",
                                      encoding="utf-8")
    groups.to_csv(OUT / "group_summary.csv", float_format="%.12g")
    paths.to_csv(OUT / "event_path.csv", index=False, float_format="%.12g")
    figure_text_path = OUT / ".figure_text"
    try:
        figure_text_path.write_text(draw(paths), encoding="utf-8")
        summarize(results, figure_text_path)
    finally:
        figure_text_path.unlink(missing_ok=True)
    print(f"Wrote {len(groups)} primary group rows and {len(paths)} hourly estimand rows.")
    print("common.check_no_personal_names: 0 hits")


if __name__ == "__main__":
    main()

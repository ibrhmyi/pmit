"""Reproduce PMIT study (b) from the read-only v2.0.0 release tables."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import duckdb
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.dont_write_bytecode = True
import common

PRIORS = (1e-5, 1e-4, 1e-3, 1e-2)
LABELS = ("alleged_standard", "alleged_broad")
UNITS = ("position", "market")
SAMPLES = ("full", "excl_dominant")
POPULATIONS = (
    "placebo", "placebo_crypto_price", "placebo_weather_reading",
    "twin", "case_non_alleged", *LABELS,
)

FOUR_OF_FIVE = " + ".join(
    f"coalesce(flag_f{i}, false)::integer" for i in (1, 3, 4, 5, 6)
) + " >= 4"
SCORES = {
    **{f"fresh_{d}d": f"account_age_days_at_first_buy <= {d}" for d in (7, 1, 30)},
    **{f"longshot_{p}": f"vwap_price_usdc_pre <= {p / 100}" for p in (35, 20, 10)},
    **{f"large_{a}": f"buy_usdc_pre >= {a}" for a in (2500, 1000, 10000)},
    "classic_flags": "flag_f1 AND flag_f3 AND flag_f4",
    "classic_directional": (
        "account_age_days_at_first_buy <= 7 AND vwap_price_usdc_pre <= 0.35 "
        "AND buy_usdc_pre >= 2500"
    ),
    "gate1_no_f2": FOUR_OF_FIVE,
    "gate1_no_f2_gate2a": f"({FOUR_OF_FIVE}) AND gate2a",
}
FROZEN = {"gate1": "gate1", "gate1_gate2a": "gate1 AND gate2a"}
WINNER_SCREEN = ("classic_flags", "classic_directional", "gate1")
HEURISTICS = {**SCORES, **FROZEN}
ALL_RULES = (*HEURISTICS, *(f"{h}_winner_screen" for h in WINNER_SCREEN))
FIGURE_RULES = {
    "fresh_7d": "Fresh ≤7d",
    "longshot_35": "Price ≤35¢",
    "large_2500": "Buy ≥$2,500",
    "classic_flags": "Classic flags",
    "classic_directional": "Exact classic",
    "gate1_no_f2": "Gate 1, no F2",
    "gate1_no_f2_gate2a": "Gate 1, no F2 + 2a",
}

CAVEATS = [
    "Alleged positives are public allegations, not findings of guilt. Their firing "
    "rates are recall proxies, not validated population sensitivities.",
    "Placebo firing is an empirical false-positive proxy under the registry's zero-"
    "prevalence assumption; transport to other markets or times is not established.",
    "Positions are release rows under their matched case cut. Markets are distinct "
    "condition IDs within a group; each must have at least one eligible position "
    "(at least one eligible winning position for winner-conditioned rates).",
    "A market fires if any qualifying position fires. Alleged-positive market "
    "recall requires an alert on at least one alleged position, not just any buyer.",
    "Null heuristic signals do not fire and remain in denominators; null outcomes "
    "do not enter winner-conditioned denominators. Missing signals are counted.",
    "The released Gate 1 flags are evaluated as frozen retrospective comparators "
    "only: F2 uses end-of-cut-day volume or lifetime market counts (PROTOCOL A16). "
    "No strict pre-news score uses F2. The unregistered no-F2 variants treat F2 as "
    "false and still require four flags, a conservative subset of released Gate 1.",
    "Winner screening is retrospective selection, not a deployable score; its "
    "unconditional rates and PPVs are oracle illustrations only. A winning "
    "position means the purchased token won, not that the wallet realized a profit.",
    "Secondary pooled estimates weight by denominator. The alternative placebo "
    "bootstrap resamples distinct conditions and does not replace matched-group inference.",
    "Hard-negative counts describe the release table as supplied, including both "
    "news cuts and the extra cleared-case wallet rule; they are not placebo FPRs.",
    "Weak labels are an unlinked release-wide wallet population; no unique "
    "benchmark group is defined. Both samples reference the same descriptive counts.",
    "Bootstrap tail probabilities at zero are descriptive only (zero is a boundary "
    "for firing rates). A zero observed FPR is not proof of a zero population FPR.",
    "No wallet-level result is evidence of a general live detector.",
]


def register_tables(db):
    for name in ("cases", "markets", "placebo_markets", "hard_negatives"):
        db.read_parquet(str(common.LOCAL_DATA_DIR / f"{name}.parquet")).create_view(name)
    for name in ("positions", "weak_labels"):
        path = common.ensure_hf_table(f"{name}.parquet")
        db.read_parquet(str(path)).create_view(name)
    cases = db.sql(
        "SELECT case_id, benchmark_group_id, is_positive, case_grade, family FROM cases"
    ).df()
    if cases.case_id.duplicated().any() or cases.benchmark_group_id.isna().any():
        raise ValueError("Cases must map uniquely to non-null benchmark groups.")
    cases["eligible_positive"] = common.is_eligible_positive_case(cases)
    db.register("case_metadata", cases)


def aggregate_positions(db):
    scores = ",\n".join(f"({expr}) AS {h}" for h, expr in HEURISTICS.items())
    counts = ",\n".join(
        f"count_if({h} IS TRUE)::BIGINT AS {h}, "
        f"count_if({h} IS NULL)::BIGINT AS {h}_missing"
        for h in HEURISTICS
    )
    if db.sql("""
        SELECT count(*) FROM (
            SELECT case_id, placebo_condition_id FROM placebo_markets
            GROUP BY ALL HAVING count(DISTINCT placebo_category) > 1
        )
    """).fetchone()[0]:
        raise ValueError("Inconsistent placebo categories within a matched case and market.")
    return db.sql(f"""
        WITH placebo AS (
            SELECT 'placebo' AS market_set, case_id, placebo_condition_id AS condition_id,
                max(placebo_category) AS category
            FROM placebo_markets GROUP BY ALL
        ), market_keys AS (
            SELECT DISTINCT 'case' AS market_set, case_id, condition_id FROM markets
        ), pre_news_scores AS (
            SELECT market_set, case_id, condition_id, is_alleged_position,
                label_standard, label_broad, won_post, {scores}
            FROM positions
            WHERE t_news_version = 'precise' AND t_news_reliable IS TRUE
                AND is_directional_position IS TRUE
        ), populations AS (
            SELECT p.*, c.benchmark_group_id, c.case_grade, pm.category,
                unnest(list_filter([
                    CASE WHEN p.market_set IN ('placebo', 'twin') THEN p.market_set END,
                    CASE WHEN p.market_set = 'case' AND p.is_alleged_position IS FALSE
                        THEN 'case_non_alleged' END,
                    CASE WHEN p.market_set = 'case' AND c.eligible_positive
                        AND p.is_alleged_position AND p.label_standard
                        THEN 'alleged_standard' END,
                    CASE WHEN p.market_set = 'case' AND c.eligible_positive
                        AND p.is_alleged_position AND p.label_broad
                        THEN 'alleged_broad' END,
                    'eligible_' || p.market_set
                ], x -> x IS NOT NULL)) AS population,
                p.market_set = 'case' AND m.case_id IS NULL AS unmatched_case_market
            FROM pre_news_scores p
            LEFT JOIN case_metadata c USING (case_id)
            LEFT JOIN market_keys m USING (market_set, case_id, condition_id)
            LEFT JOIN placebo pm USING (market_set, case_id, condition_id)
        )
        SELECT population, case_id, condition_id, benchmark_group_id, case_grade, category,
            won_post, unmatched_case_market, count(*) AS n, {counts}
        FROM populations GROUP BY ALL
        ORDER BY population, benchmark_group_id, case_id, condition_id, won_post
    """).df()


def counts_by_slice(rows, sample):
    if sample == "excl_dominant":
        return rows[~rows.benchmark_group_id.isin(common.DOMINANT_GROUPS)]
    return rows


def bootstrap_rates(numerators, denominators):
    valid = denominators > 0
    num, den = numerators[valid], denominators[valid]
    n = len(den)
    out = {"n_clusters": n, "estimate": None, "se": None, "ci_low": None,
           "ci_high": None, "p_value": None, "pooled_estimate": None}
    if not n:
        return out
    rates = num / den
    rng = np.random.default_rng(common.DEFAULT_SEED)
    draw = rng.integers(n, size=(common.DEFAULT_BOOT_REPS, n))
    boot = rates[draw].mean(axis=1)
    low, high = np.percentile(boot, [2.5, 97.5])
    out.update(
        estimate=float(rates.mean()),
        se=float(boot.std(ddof=1)) if n > 1 else 0.0,
        ci_low=float(low), ci_high=float(high),
        p_value=float(min(1, 2 * min((boot <= 0).mean(), (boot >= 0).mean()))) if n > 1 else None,
        pooled_estimate=float(num.sum() / den.sum()),
    )
    return out


def estimate_rates(rows, cluster):
    market_keys = [cluster, "condition_id"] if cluster != "condition_id" else [cluster]
    market = rows.groupby(market_keys, dropna=False, sort=True)[["n", *ALL_RULES]].sum()
    out = {unit: {} for unit in UNITS}
    for unit, observed in (("position", market), ("market", market.gt(0).astype(int))):
        group = observed.groupby(level=cluster, sort=True).sum()
        den = group.n.to_numpy()
        for h in ALL_RULES:
            num = group[h].to_numpy()
            out[unit][h] = {
                **bootstrap_rates(num, den),
                "numerator": int(num.sum()),
                "denominator": int(den.sum()),
            }
    return out


def with_winner_screen(rows):
    rows = rows.copy()
    won = rows.won_post.eq(True).fillna(False)
    for h in WINNER_SCREEN:
        rows[f"{h}_winner_screen"] = rows[h].where(won, 0)
    return rows


def cohort(rows, is_placebo):
    won = rows.won_post.eq(True).fillna(False)
    panels = {}
    for scope, source in (("all", rows), ("winners", rows[won])):
        panels[scope] = {
            "n_groups": int(source.benchmark_group_id.nunique()),
            "n_cases": int(source.case_id.nunique()),
            "n_markets": int(source.condition_id.nunique()),
            "n_positions": int(source.n.sum()),
            "matched_group": estimate_rates(source, "benchmark_group_id"),
        }
        if is_placebo:
            panels[scope]["placebo_condition"] = estimate_rates(source, "condition_id")
    return {
        **panels,
        "unknown_outcome_positions": int(rows.loc[rows.won_post.isna(), "n"].sum()),
        "missing_signals": {h: int(rows[f"{h}_missing"].sum()) for h in HEURISTICS},
        "case_counts_by_grade": (
            rows[["case_id", "case_grade"]].drop_duplicates().case_grade.fillna("unknown")
            .value_counts().sort_index().to_dict()
        ),
    }


def bayes_ppv(prior, tpr, fpr):
    if tpr is None or fpr is None:
        return None
    tp = prior * tpr
    alerts = tp + (1 - prior) * fpr
    return tp / alerts if alerts else None


def scale(value, factor):
    return None if value is None else value * factor


def false_alerts(rows, placebo):
    rates = placebo["all"]["matched_group"]
    return {
        h: {
            "alerted_markets_per_1000": scale(rates["market"][h]["estimate"], 1_000),
            "alerts_per_100000_positions": scale(rates["position"][h]["estimate"], 100_000),
            "position_alerts_per_1000_markets": scale(
                rows.groupby(["benchmark_group_id", "condition_id"])[h]
                .sum().groupby(level=0).mean().mean(), 1_000
            ) if len(rows) else None,
            "winner_alerted_markets_per_1000_all_markets": scale(
                rates["market"][f"{h}_winner_screen"]["estimate"], 1_000
            ) if h in WINNER_SCREEN else None,
            "winner_alerts_per_100000_all_positions": scale(
                rates["position"][f"{h}_winner_screen"]["estimate"], 100_000
            ) if h in WINNER_SCREEN else None,
        }
        for h in ALL_RULES
    }


def position_population(rows, population):
    if population.startswith("placebo_"):
        return rows[
            rows.population.eq("placebo") & rows.category.eq(population.removeprefix("placebo_"))
        ]
    return rows[rows.population.eq(population)]


def label_breakdowns(db, sample):
    where = ""
    args = []
    if sample == "excl_dominant":
        where = "WHERE c.benchmark_group_id IS NULL OR c.benchmark_group_id NOT IN (?, ?)"
        args = sorted(common.DOMINANT_GROUPS)
    return db.execute(f"""
        SELECT h.rule, h.market_set, h.t_news_version, count(*) AS n,
            count(DISTINCT c.benchmark_group_id) AS n_groups,
            count(DISTINCT h.case_id) AS n_cases,
            count(DISTINCT h.condition_id) AS n_markets
        FROM hard_negatives h LEFT JOIN case_metadata c USING (case_id)
        {where} GROUP BY ALL ORDER BY ALL
    """, args).fetchdf().to_dict("records")


def compute_results(db, rows):
    if rows.benchmark_group_id.isna().any() or rows.unmatched_case_market.any():
        raise ValueError("Eligible positions are missing a matched case or case market.")
    weak = db.sql("""
        SELECT acdc_class, inca_flag, count(*) AS n FROM weak_labels
        GROUP BY ALL ORDER BY ALL
    """).df().to_dict("records")
    results = {
        "bootstrap": {"replicates": common.DEFAULT_BOOT_REPS, "seed": common.DEFAULT_SEED,
                      "primary": "equal-weighted matched benchmark groups"},
        "eligibility": {
            "t_news_version": "precise", "t_news_reliable": True,
            "is_directional_position": True, "alleged_positive_cases": "Decision D3",
        },
        "excluded_benchmark_groups": sorted(common.DOMINANT_GROUPS),
        "priors": PRIORS,
        "definitions": {
            "strict_pre_news": SCORES, "frozen_comparators": FROZEN,
            "winner_screen_bases": WINNER_SCREEN,
        },
        "weak_labels": {"n_wallets": sum(r["n"] for r in weak), "joint_counts": weak},
        "caveats": CAVEATS,
        "samples": {},
    }
    for sample in SAMPLES:
        sr = counts_by_slice(rows, sample)
        populations = {pop: with_winner_screen(position_population(sr, pop)) for pop in POPULATIONS}
        cohorts = {pop: cohort(data, pop.startswith("placebo")) for pop, data in populations.items()}
        placebo = cohorts["placebo"]
        hard = label_breakdowns(db, sample)
        raw_placebo = populations["placebo"]
        excluded = {}
        for pop in ("case", "placebo", "twin"):
            eligible = sr[sr.population.eq(f"eligible_{pop}")]
            excluded[pop] = {
                "eligible_positions": int(eligible.n.sum()),
                "uncategorized_placebo_positions": int(
                    eligible.loc[eligible.category.isna(), "n"].sum()
                ) if pop == "placebo" else 0,
            }
        results["samples"][sample] = {
            "cohorts": cohorts,
            "false_alerts": false_alerts(raw_placebo, placebo),
            "hard_negatives": hard,
            "weak_labels_reference": "weak_labels",
            "coverage": excluded,
            "low_power": [
                {"population": pop, "scope": scope, "n_groups": stats[scope]["n_groups"]}
                for pop, stats in cohorts.items() for scope in ("all", "winners")
                if stats[scope]["n_groups"] < 6
            ],
        }
    return results


def matched(cohorts, population, unit, heuristic, scope="all"):
    return cohorts[population][scope]["matched_group"][unit][heuristic]


def export_rows(results):
    summary, ppv = [], []
    for sample, data in results["samples"].items():
        cohorts = data["cohorts"]
        for h in ALL_RULES:
            for unit in UNITS:
                fpr = matched(cohorts, "placebo", unit, h)
                wins = matched(cohorts, "placebo", unit, h, "winners")
                record = {
                    "sample": sample, "heuristic": h, "unit": unit,
                    "placebo_fpr": fpr["estimate"], "placebo_fpr_low": fpr["ci_low"],
                    "placebo_fpr_high": fpr["ci_high"], "placebo_n_groups": fpr["n_clusters"],
                    "placebo_numerator": fpr["numerator"], "placebo_denominator": fpr["denominator"],
                    "placebo_luck_winner_count": wins["numerator"],
                    "placebo_winner_conditioned_rate": wins["estimate"],
                    **data["false_alerts"][h],
                }
                for label in LABELS:
                    tpr = matched(cohorts, label, unit, h)
                    short_label = label.removeprefix("alleged_")
                    record.update({
                        f"tpr_{short_label}": tpr["estimate"],
                        f"tpr_{short_label}_low": tpr["ci_low"],
                        f"tpr_{short_label}_high": tpr["ci_high"],
                        f"tpr_{short_label}_n_groups": tpr["n_clusters"],
                        f"tpr_{short_label}_numerator": tpr["numerator"],
                        f"tpr_{short_label}_denominator": tpr["denominator"],
                    })
                    for weighting, key in (("group_equal", "estimate"), ("pooled", "pooled_estimate")):
                        for prior in PRIORS:
                            ppv.append({
                                "sample": sample, "heuristic": h, "unit": unit,
                                "positive_label": short_label, "weighting": weighting,
                                "prior": prior, "placebo_fpr": fpr[key], "alleged_tpr": tpr[key],
                                "ppv": bayes_ppv(prior, tpr[key], fpr[key]),
                            })
                summary.append(record)
    results["ppv_grid"] = ppv
    results["null_ppv_count"] = sum(row["ppv"] is None for row in ppv)
    return summary, ppv


def make_figure(results):
    results_full = results["samples"]["full"]["cohorts"]
    results_excl = results["samples"]["excl_dominant"]["cohorts"]
    plt.rcParams.update({"font.size": 9, "font.family": "DejaVu Sans",
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#8A929A", "pdf.fonttype": 42,
                         "axes.titleweight": "bold"})
    fig, (left, right) = plt.subplots(1, 2, figsize=(11.6, 5.0), layout="constrained",
                                      gridspec_kw={"width_ratios": [1.18, 1.0]})
    populations = {"placebo": ("Placebo", "#00669B", "o"), "twin": ("Twin", "#718096", "s"),
                   "alleged_standard": ("Alleged (standard)", "#C75116", "D")}
    y = np.arange(len(FIGURE_RULES))
    for shift, (pop, (label, color, marker)) in zip((-.22, 0, .22), populations.items()):
        metrics = [matched(results_full, pop, "position", h) for h in FIGURE_RULES]
        values = np.array([max(m["estimate"], 1e-5) for m in metrics])
        lows = np.array([max(m["ci_low"], 1e-5) for m in metrics])
        highs = np.array([max(m["ci_high"], 1e-5) for m in metrics])
        left.errorbar(values, y + shift, xerr=[np.maximum(0, values - lows), np.maximum(0, highs - values)],
                      color=color, fmt=marker, markersize=4.6, capsize=2.2, lw=1.2, label=label)
    for idx, h in enumerate(FIGURE_RULES):
        fpr = matched(results_full, "placebo", "position", h)["estimate"]
        wins = matched(results_full, "placebo", "position", h, "winners")["numerator"]
        left.text(max(fpr, 1e-5) * 1.45, idx - 0.25, f"{fpr:.2%} ({wins:,} wins)",
                  fontsize=7.3, color="#004C75", va="center")
    left.set(title="A   Firing rates on log scale (full sample)", xlabel="Share of positions flagged (log scale)",
             yticks=y, yticklabels=list(FIGURE_RULES.values()), xscale="log")
    left.invert_yaxis()
    left.set_xlim(1e-4, 1.35)
    left.set_xticks([1e-4, 1e-3, 1e-2, 1e-1, 1.0])
    left.set_xticklabels(["0.01%", "0.1%", "1%", "10%", "100%"])
    left.legend(loc="lower left", frameon=False, ncols=3, fontsize=8.0, bbox_to_anchor=(0, -0.01))
    left.grid(axis="x", color="#E4E7EB", linewidth=.7)

    prior_grid = np.geomspace(min(PRIORS), max(PRIORS), 125)
    focus = ("fresh_7d", "classic_flags", "classic_directional", "gate1_no_f2", "gate1_no_f2_gate2a")
    colors = ("#718096", "#00669B", "#C75116", "#007D61", "#7B52A0")
    for h, color in zip(focus, colors):
        for cohorts, style in ((results_full, "-"), (results_excl, "--")):
            fpr = matched(cohorts, "placebo", "position", h)["estimate"]
            tpr = matched(cohorts, "alleged_standard", "position", h)["estimate"]
            curve = [bayes_ppv(p, tpr, fpr) for p in prior_grid]
            right.plot(prior_grid, curve, style, color=color, linewidth=1.75 if style == "-" else 1.25,
                       alpha=0.95 if style == "-" else 0.72,
                       label=FIGURE_RULES[h] if style == "-" else None)
    for px in (1e-4, 1e-3):
        right.axvline(px, color="#CBD5E0", ls=":", lw=1.0, zorder=0)
    right.set(title="B   Illustrative Bayes precision vs. prevalence", xlabel="Assumed insider-trading prevalence per position",
              ylabel="Implied precision (standard alleged TPR)", xscale="log", xticks=PRIORS)
    right.set_ylim(0, 1.0)
    right.xaxis.set_major_formatter(PercentFormatter(1, decimals=None))
    right.set_xticklabels(["0.001%", "0.01%", "0.1%", "1%"])
    right.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    right.grid(color="#E4E7EB", linewidth=.7)
    right.legend(loc="upper left", frameon=False, fontsize=8.0, title="Solid: full   Dashed: excl. dominant", title_fontsize=8.0)
    fig.suptitle("Luck look-alikes and base-rate risk in prediction markets", fontsize=13.5, fontweight="bold", color="#1A202C")
    for fmt in ("pdf", "png"):
        metadata = {"CreationDate": None} if fmt == "pdf" else None
        fig.savefig(HERE / f"fig_luck_base_rate.{fmt}", dpi=300, metadata=metadata)
    plt.close(fig)


def pct(x):
    return f"{x:.3%}" if x is not None else "NA"


def rate_ci(metric):
    return f"{pct(metric['estimate'])} [{pct(metric['ci_low'])}, {pct(metric['ci_high'])}]"


def make_summary(results, name_hits):
    lines = [
        "# Study (b): Luck base rate and implied false-positive rate", "",
        "Placebo firing rates measure how often a screening rule raises an alert in "
        "the matched crypto-price and weather controls, under the registry's assumption "
        "of zero informed-trading prevalence. Recall below is on publicly alleged "
        "positions, not proven insider trades.", "",
        "Rates are means across matched case groups; brackets show 95% cluster-bootstrap "
        "intervals (2,000 draws). Implied precision uses standard allegations and "
        "unconditional placebo firing on the same unit (positions). Market-level estimates, "
        "broad-label PPV, threshold sensitivities and alternative weights are in the outputs.",
    ]
    core = (*FIGURE_RULES, "gate1", "gate1_gate2a")
    for sample, data in results["samples"].items():
        cohorts = data["cohorts"]
        title = "Full sample" if sample == "full" else "Excluding the two dominant groups"
        lines.extend([
            "", f"## {title}", "",
            "| Population | Groups | Cases | Markets | Positions |",
            "|---|---:|---:|---:|---:|",
        ])
        for pop in POPULATIONS:
            c = cohorts[pop]["all"]
            label = pop.replace("_", " ")
            lines.append(
                f"| {label} | {c['n_groups']:,} | {c['n_cases']:,} | "
                f"{c['n_markets']:,} | {c['n_positions']:,} |"
            )
        lines.extend([
            "", "| Rule | Placebo FPR [95% CI] | Placebo winning alerts | Standard TPR | "
            "Broad TPR | PPV at 0.01% | PPV at 0.1% |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ])
        for h in core:
            fpr = matched(cohorts, "placebo", "position", h)
            wins = matched(cohorts, "placebo", "position", h, "winners")
            standard = matched(cohorts, LABELS[0], "position", h)["estimate"]
            broad = matched(cohorts, LABELS[1], "position", h)["estimate"]
            label = FIGURE_RULES.get(h, {"gate1": "Gate 1 (frozen)",
                                       "gate1_gate2a": "Gate 1 + 2a (frozen)"}.get(h))
            ppvs = [pct(bayes_ppv(p, standard, fpr["estimate"])) for p in (1e-4, 1e-3)]
            lines.append(
                f"| {label} | {rate_ci(fpr)} | {wins['numerator']:,} | {pct(standard)} | "
                f"{pct(broad)} | {ppvs[0]} | {ppvs[1]} |"
            )
        lines.extend([
            "", "| Rule | Alerted placebo markets per 1,000 | Alerts per 100,000 placebo positions |",
            "|---|---:|---:|",
        ])
        for h in ("classic_flags", "classic_directional", "gate1", "gate1_no_f2"):
            a = data["false_alerts"][h]
            lines.append(
                f"| `{h}` | {a['alerted_markets_per_1000']:.1f} | "
                f"{a['alerts_per_100000_positions']:.1f} |"
            )
        def classic_rate(pop, scope="all"):
            return pct(matched(cohorts, pop, "position", "classic_flags", scope)["estimate"])

        classic_wins = matched(cohorts, "placebo", "market", "classic_flags", "winners")
        hard = pd.DataFrame(data["hard_negatives"]).groupby("rule").n.sum()
        lines.extend([
            "", f"The classic flag rule fired on {classic_rate('placebo_crypto_price')} of crypto "
            f"positions, {classic_rate('placebo_weather_reading')} of weather positions, "
            f"{classic_rate('twin')} of twin positions, and {classic_rate('case_non_alleged')} "
            f"of non-alleged case positions. Among winning placebo positions it fired at "
            f"{classic_rate('placebo', 'winners')}, with at least one winning alert in "
            f"{classic_wins['numerator']:,} markets.", "",
            "Hard-negative release rows (all cuts and scopes): "
            + "; ".join(f"`{rule}` {n:,}" for rule, n in hard.items()) + ".",
        ])
    weak = results["weak_labels"]
    inca = sum(row["n"] for row in weak["joint_counts"] if row["inca_flag"])
    classes = {}
    for row in weak["joint_counts"]:
        category = row["acdc_class"] or "unclassified"
        classes[category] = classes.get(category, 0) + row["n"]
    lines.extend([
        "", "## Interpretation and checks", "",
        f"Weak labels are an unlinked population of {weak['n_wallets']:,} wallets: "
        + ", ".join(f"{n:,} {label}" for label, n in classes.items())
        + f". The Inca flag is true for {inca:,} wallets. These are weak labels, not allegations.",
        "",
        "The preregistered released Gate 1 includes F2, which is not strictly pre-news "
        "(cut-day and lifetime data). We report the frozen Gate 1 and Gate 1 + 2a "
        "comparisons separately, and plot conservative pre-news-only versions that require "
        "four of the other five flags. `won_post` is used only to evaluate winning "
        "positions and simulate retrospective winner selection, never to calculate a pre-news score.",
        "",
        "Non-alleged case rows are not verified negatives. Missing signals are non-alerts; "
        "missing outcomes are excluded from winner-conditioned denominators. Standard-label "
        "recall after the dominant-group exclusion is low power (four independent groups). "
        "Even with high alleged recall, the fresh-wallet and frozen Gate 1 rules have low "
        "implied precision at both highlighted priors. The rarer classic rule has much higher "
        "implied precision at 0.1%; that figure depends on the assumed prevalence and on placebo "
        "rates and alleged recall transferring to the target setting. "
        f"Undefined PPV grid cells: {results['null_ppv_count']}. "
        "See `results.json` for low-power flags, denominators, nulls and further caveats.",
        "",
        "**No wallet-level result is evidence of a general live detector.**",
        "",
        f"`common.check_no_personal_names` returned {name_hits} hits.", "",
    ])
    return "\n".join(lines)


def check_names(paths):
    hits = common.check_no_personal_names(paths)
    if hits:
        raise ValueError(f"Personal-name screening failed ({len(hits)} matches).")
    return len(hits)


def main():
    with duckdb.connect(config={"threads": 4, "memory_limit": "2GB"}) as db:
        register_tables(db)
        rows = aggregate_positions(db)
        results = compute_results(db, rows)
    summary, ppv = export_rows(results)
    csv_summary = HERE / "heuristics_summary.csv"
    csv_ppv = HERE / "ppv_grid.csv"
    pd.DataFrame(summary).to_csv(csv_summary, index=False)
    pd.DataFrame(ppv).to_csv(csv_ppv, index=False)
    results_file = HERE / "results.json"
    results["personal_name_hits"] = 0
    results_file.write_text(json.dumps(results, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    make_figure(results)
    summary_file = HERE / "SUMMARY.md"
    summary_file.write_text(make_summary(results, 0), encoding="utf-8")
    hits = check_names([*HERE.glob("*.py"), csv_summary, csv_ppv, results_file, summary_file])
    print(f"Study (b): {len(summary)} heuristic rows, {len(ppv)} PPV cells; "
          f"common.check_no_personal_names returned {hits} hits.")


if __name__ == "__main__":
    main()

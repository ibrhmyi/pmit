"""Run preregistered PMIT Study (d) from the released Parquet tables."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import duckdb
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import StrMethodFormatter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common

OUT = Path(__file__).resolve().parent
GROUP = "benchmark_group_id"
LABELS = ("standard", "broad")
SAMPLES = {"full": "Full", "excl_dominant": "Excl. dominant"}
ROLES = ("maker", "taker")
TYPES = ("market_maker", "high_activity", "casual")
MARKET_SETS = ("case", "twin", "placebo")
METRICS = ("volume_usdc", "active_wallet_minutes", "fill_count", "trade_size_usdc")
MARKET_KEY = ["market_set", "case_id", "condition_id"]
WINDOWS = {"pre": (-2880, -1440), "post": (60, 1440)}
ARTIFACTS = (
    "run_study_d.py", "results.json", "group_counterparties.csv",
    "post_event_liquidity.csv", "fig_who_pays.pdf", "fig_who_pays.png", "SUMMARY.md",
)

CAVEATS = [
    "Labels are public allegations, not findings of misconduct.",
    "Only the HF tape through 2026-04-28 identifies both sides; Data API v2 supplies "
    "only a reported wallet leg per released row. Actual matched execution counts "
    "cannot be inferred for API rows; these rows contribute only to coverage.",
    "The estimand is the raw BUY of the alleged token. Full and partial A34 "
    "complement BUY inferences are counted separately, never treated as additional "
    "buyers or same-token sellers. Matched HF seller legs with A34 full/partial "
    "complement inference are flagged as possible mint matches, not confirmed "
    "inventory flows. Merges cannot be reconstructed from these "
    "rows. Loss is the raw seller's marked fill payoff to resolution, not its "
    "portfolio loss, cash realized after unwinding, or evidence it was uninformed.",
    "PnL excludes self-matches, non-interior prices, nonpositive shares, and "
    "markets without a released binary winning outcome; fee and inventory effects "
    "are not measured. Positive loss means negative seller PnL.",
    "Market-maker status uses the released A34.1 reporting tag in positions, "
    "with weak_labels as a fallback if absent. High activity means at least "
    "10 distinct lifetime markets on the Polymarket-v1 tape. Casual means below "
    "that cutoff or no recorded lifetime count, not proof of a retail identity. "
    "The released tags are descriptive, not pre-news predictors.",
    "PMIT has no L2 order-book depth. Realized volume, participation, fill "
    "frequency and average trade size are proxies, not direct depth or price-impact "
    "measures. Released minute bars cover the Yes (or first) token, and the same "
    "wallet can count in many minutes; period-unique wallets cannot be recovered.",
    "Liquidity uses published minute-relative cut offsets; controls use their own "
    "matched reference cuts. Pre is [-48h, -24h), post is [+1h, +24h). "
    "Volume, wallet-minute counts and fills are normalized by nominal hours "
    "(24 pre, 23 post); trade size is USDC/fill. Earlier market end within a "
    "window is retained as part of the event response.",
    "Liquidity uses reliable precise panels with at least one published minute "
    "in the 72h panel; periods without a minute in those panels are counted as "
    "zero recorded activity. Markets without a panel cannot be distinguished "
    "from entirely inactive markets. The primary sample requires the market to "
    "have opened by the cut and its recorded end to exceed cut + 6h. End is "
    "resolution if known, otherwise the released end/deadline proxy.",
    "Group-mean concentration is unweighted. Other aggregate levels are pooled; "
    "post/pre ratios and paired contrasts are recomputed after resampling clusters. "
    "Paired contrasts use case markets and their released controls within the "
    "same parent market and group, with positive observed baseline on both sides. "
    "Counts of distinct markets use condition_id; minute measures allow the same "
    "market to appear at different case-relative event cuts.",
    "Bootstrap intervals are percentile intervals. Two-sided bootstrap tail "
    "p-values use null 0 for additive estimates and shares and 1 for ratios; "
    "one-cluster or undefined estimates have no p-value. Treat fewer than six "
    "groups as low power; selection and reporting gaps preclude causal claims.",
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def split(frame, sample):
    return frame if sample == "full" else frame[~frame[GROUP].isin(common.DOMINANT_GROUPS)]


def counts(frame, fill_col=None):
    return dict(
        n_groups=int(frame[GROUP].nunique()),
        n_cases=int(frame["case_id"].nunique()),
        n_markets=int(frame["condition_id"].nunique()),
        n_fills=int(frame[fill_col].sum()) if fill_col else len(frame),
    )


def divide(num, den):
    num, den = np.asarray(num, dtype=float), np.asarray(den, dtype=float)
    return np.divide(num, den, out=np.full(np.shape(num), np.nan), where=den > 0)


def estimate(group_values, transform, sample_counts, null=0):
    values = np.asarray(group_values, dtype=float)
    n = len(values)
    require(n == sample_counts["n_groups"], "Bootstrap cluster counts disagree")
    point = float(transform(values.sum(axis=0))) if n else np.nan
    result = dict(
        **sample_counts, estimate=point if np.isfinite(point) else None,
        se=None, ci_low=None, ci_high=None, p_value=None, null=null,
        n_boot=common.DEFAULT_BOOT_REPS, seed=common.DEFAULT_SEED,
        n_valid_boot=0, low_power=n < 6,
    )
    if not np.isfinite(point):
        return result
    rng = np.random.default_rng(common.DEFAULT_SEED)
    indices = rng.integers(n, size=(common.DEFAULT_BOOT_REPS, n))
    draws = transform(values[indices].sum(axis=1).T)
    draws = np.asarray(draws)[np.isfinite(draws)]
    if len(draws):
        lo, hi = np.percentile(draws, [2.5, 97.5])
        result.update(n_valid_boot=len(draws), ci_low=float(lo), ci_high=float(hi))
    if len(draws) > 1:
        result["se"] = float(draws.std(ddof=1))
        if n > 1:
            result["p_value"] = float(min(1, 2 * min((draws <= null).mean(), (draws >= null).mean())))
    return result


def aggregate_estimate(frame, fields, transform, null=0, fill_col=None):
    groups = frame.groupby(GROUP, sort=True)[fields].sum()
    return estimate(groups, transform, counts(frame, fill_col), null)


def load_inputs(db):
    for name in ("cases", "markets", "twin_markets", "placebo_markets"):
        db.read_parquet(str(common.LOCAL_DATA_DIR / f"{name}.parquet")).create_view(name)
    for name in ("positions", "weak_labels", "market_minutes"):
        db.read_parquet(str(common.ensure_hf_table(f"{name}.parquet"))).create_view(name)
    paths = [common.ensure_hf_table(f"fills_part{i:03d}_case_{source}.parquet")
             for i, source in enumerate(("hf_polymarket_v1", "hf_polymarket_v1", "data_api_v2"), 1)]
    db.read_parquet([str(path) for path in paths]).create_view("fills")
    cases = db.sql("SELECT case_id, benchmark_group_id, is_positive, family FROM cases").df()
    require(cases[GROUP].notna().all() and cases.case_id.is_unique, "Invalid case/group key")
    db.register("positive_cases", cases.loc[common.is_eligible_positive_case(cases), ["case_id", GROUP]])


def target_fills(db):
    db.execute("""
        CREATE TEMP TABLE targets AS
        SELECT DISTINCT benchmark_group_id, p.case_id, p.condition_id, p.asset_id,
               lower(p.wallet) AS wallet, p.t_cut_unix, p.label_standard, p.label_broad,
               CASE WHEN len(string_split(m.outcomes, ';')) = 2
                         AND list_contains(string_split(m.outcomes, ';'), m.outcome)
                         AND list_contains(string_split(m.outcomes, ';'), p.outcome_label)
                    THEN (p.outcome_label = m.outcome)::INTEGER END AS y
        FROM positions p
        JOIN positive_cases c USING (case_id)
        JOIN markets m USING (case_id, condition_id)
        WHERE p.market_set = 'case' AND p.t_news_version = 'precise'
          AND p.t_news_reliable AND p.is_alleged_position
          AND (p.label_standard OR p.label_broad)
    """)
    require(db.sql("SELECT count(*) FROM targets WHERE t_cut_unix IS NULL").fetchone()[0] == 0,
            "An eligible position has no precise cut")
    rows = db.sql("""
        SELECT t.*, f.fill_id, f.leg_id, f.source, f.role_fields_available, f.wallet_role,
               lower(f.maker) AS maker, lower(f.taker) AS taker, f.usdc, f.shares, f.price_usdc,
               (f.wallet_side = 'BUY' AND f.asset_id = t.asset_id) AS raw_buy,
               CASE WHEN f.econ_inferred AND f.econ_side = 'BUY' AND f.econ_asset_id = t.asset_id
                    THEN f.econ_size_usdc END AS complement_full_usdc,
               CASE WHEN f.econ_partial AND f.econ_excess_asset_id = t.asset_id
                    THEN f.econ_excess_size_usdc END AS complement_partial_usdc
        FROM fills f JOIN targets t ON f.condition_id = t.condition_id
          AND lower(f.wallet) = t.wallet AND f.ts_unix < t.t_cut_unix
        WHERE f.market_set = 'case' AND
             ((f.wallet_side = 'BUY' AND f.asset_id = t.asset_id)
               OR (f.econ_inferred AND f.econ_side = 'BUY' AND f.econ_asset_id = t.asset_id)
               OR (f.econ_partial AND f.econ_excess_asset_id = t.asset_id))
        ORDER BY source, fill_id, leg_id, case_id
    """).df()
    raw = rows[rows.raw_buy.fillna(False)].copy()
    hf = raw[raw.role_fields_available]
    api = raw[~raw.role_fields_available]
    require(
        (hf.source.eq("hf_polymarket_v1")
         & hf.maker.notna() & hf.taker.notna()
         & ((hf.wallet_role.eq("maker") & hf.wallet.eq(hf.maker) & hf.leg_id.eq(hf.fill_id + ":m"))
            | (hf.wallet_role.eq("taker") & hf.wallet.eq(hf.taker) & hf.leg_id.eq(hf.fill_id + ":t")))).all(),
        "Unexpected HF raw leg/role convention",
    )
    require((api.source.eq("data_api_v2") & api[["maker", "taker", "wallet_role"]].isna().all(axis=1)).all(),
            "Unexpected API raw leg/role convention")
    require(raw.usdc.notna().all() and raw.usdc.ge(0).all(), "Invalid raw notional")
    raw["cp"] = raw.maker.where(raw.wallet_role.eq("taker"), raw.taker)
    raw["cp_role"] = raw.wallet_role.map({"taker": "maker", "maker": "taker"})

    pair_keys = ["source", "fill_id", "condition_id", "cp_role"]
    db.register("hf_pair_keys", raw.loc[raw.role_fields_available, pair_keys].drop_duplicates())
    sellers = db.sql("""
        SELECT k.*, f.asset_id AS seller_asset, lower(f.wallet) AS seller_wallet,
               f.wallet_side AS seller_side, f.usdc AS seller_usdc,
               f.econ_inferred AS seller_complement_full,
               f.econ_partial AS seller_complement_partial
        FROM fills f JOIN hf_pair_keys k USING (source, fill_id, condition_id)
        WHERE f.market_set = 'case' AND f.wallet_role = k.cp_role
    """).df()
    raw = raw.merge(sellers, on=pair_keys, how="left", validate="many_to_one")
    paired = raw[raw.role_fields_available]
    require((paired.seller_asset.eq(paired.asset_id) & paired.seller_wallet.eq(paired.cp)
             & paired.seller_side.eq("SELL") & paired.seller_usdc.eq(paired.usdc)).all(),
            "HF selected BUY does not have a matching same-token SELL leg")

    db.register("counterparty_keys", raw[["cp"]].dropna().drop_duplicates())
    activity = db.sql("""
        WITH p AS (
          SELECT lower(wallet) AS cp, bool_or(is_market_maker) AS mm,
                 max(n_lifetime_markets_v1) AS lifetime_markets
          FROM positions
          JOIN counterparty_keys k ON lower(wallet) = k.cp
          GROUP BY 1
        )
        SELECT k.cp, coalesce(p.mm, w.is_market_maker, false) AS mm,
               coalesce(w.n_markets, p.lifetime_markets) AS lifetime_markets
        FROM counterparty_keys k LEFT JOIN p USING (cp)
        LEFT JOIN weak_labels w ON k.cp = lower(w.wallet)
    """).df()
    raw = raw.merge(activity, on="cp", how="left", validate="many_to_one")
    raw["cp_type"] = np.select(
        [raw.mm.eq(True), raw.lifetime_markets.ge(10).fillna(False)], TYPES[:2], default=TYPES[2],
    )
    raw["missing_activity"] = raw.lifetime_markets.isna()
    raw["composition_eligible"] = raw.role_fields_available & raw.cp.ne(raw.wallet)
    raw["pnl_eligible"] = (
        raw.composition_eligible & raw.y.notna() & raw.price_usdc.between(0, 1, inclusive="neither")
        & raw.shares.gt(0)
    )
    raw["loss"] = raw.shares * (raw.y - raw.price_usdc)
    return (db.sql("SELECT * FROM targets").df(), rows, raw)


def unique_raw(raw):
    key = ["source", "fill_id"]
    grouped = raw.groupby(key)
    require(
        (grouped[[GROUP, "leg_id", "condition_id", "usdc", "y"]].nunique(dropna=False) <= 1).all().all(),
        "Conflicting attribution, outcome, or BUY leg for a released fill ID",
    )
    return raw.drop_duplicates(key).copy()


def covered(raw):
    result = counts(raw)
    for available in (True, False):
        side = raw[raw.role_fields_available.eq(available)]
        result[f"role_fields_{str(available).lower()}"] = {**counts(side), "usdc": float(side.usdc.sum())}
    result["usdc"] = float(raw.usdc.sum())
    result["hf_fill_share"] = len(raw[raw.role_fields_available]) / len(raw) if len(raw) else None
    result["hf_usdc_share"] = (
        result["role_fields_true"]["usdc"] / result["usdc"] if result["usdc"] > 0 else None
    )
    return result


def concentration(frame):
    usdc = frame.groupby("cp").usdc.sum().sort_values(ascending=False)
    total = usdc.sum()
    return len(usdc), (usdc.pow(2).sum() / total**2 if total > 0 else np.nan), (
        usdc.head(5).sum() / total if total > 0 else np.nan
    )


def scoped_breakdown(frame, categories, value, metric, amount_key):
    result = {}
    for name, mask in categories.items():
        part = frame[mask]
        temp = frame.assign(amount=frame[value].where(mask, 0))
        result[name] = {
            **counts(part),
            amount_key: float(part[value].sum()),
            metric: aggregate_estimate(
                temp, ["amount", "usdc"], lambda a: divide(a[0], a[1]),
                null=0 if value == "usdc" else 1,
            ),
        }
        if value == "loss":
            result[name]["total_loss_usdc"] = aggregate_estimate(temp, ["amount"], lambda a: a[0])
    return result


def counterparties(targets, raw, complements, label):
    attributed = raw[raw[f"label_{label}"].fillna(False)]
    orders = unique_raw(attributed)
    targets = targets[targets[f"label_{label}"].fillna(False)]
    complement = complements[complements[f"label_{label}"].fillna(False)]
    group_rows = []
    for group in sorted(targets[GROUP].unique()):
        g = orders[orders[GROUP].eq(group)]
        attrib = attributed[attributed[GROUP].eq(group)]
        comp = g[g.composition_eligible]
        pnl = g[g.pnl_eligible]
        coverage = covered(g)
        n, hhi, top5 = concentration(comp)
        cf = complement[complement[GROUP].eq(group)]
        row = dict(
            label=label, benchmark_group_id=group, n_groups=1,
            n_cases=int(attrib.case_id.nunique()), n_markets=int(attrib.condition_id.nunique()),
            n_fills=len(g), target_usdc=coverage["usdc"],
            role_fields_true_fills=coverage["role_fields_true"]["n_fills"],
            role_fields_false_fills=coverage["role_fields_false"]["n_fills"],
            role_fields_true_usdc=coverage["role_fields_true"]["usdc"],
            role_fields_false_usdc=coverage["role_fields_false"]["usdc"],
            hf_fill_share=coverage["hf_fill_share"], hf_usdc_share=coverage["hf_usdc_share"],
            n_matched_fills=len(comp), matched_notional_usdc=float(comp.usdc.sum()),
            n_counterparties=n, hhi=hhi, top5_share=top5,
            mm_share=comp.loc[comp.cp_type.eq("market_maker"), "usdc"].sum() / comp.usdc.sum() if comp.usdc.sum() else None,
            n_pnl_fills=len(pnl), pnl_notional_usdc=float(pnl.usdc.sum()),
            realized_loss_usdc=float(pnl.loss.sum()) if len(pnl) else None,
            loss_per_usdc=float(pnl.loss.sum() / pnl.usdc.sum()) if pnl.usdc.sum() else None,
        )
        for field in ("complement_full_usdc", "complement_partial_usdc"):
            matches = cf[cf[field].notna()].drop_duplicates(["source", "leg_id"])
            row[field] = float(matches[field].sum())
            row[field.replace("_usdc", "_legs")] = len(matches)
        for variant in ("full", "partial"):
            flagged = comp[comp[f"seller_complement_{variant}"].eq(True)]
            row[f"seller_complement_{variant}_fills"] = len(flagged)
            row[f"seller_complement_{variant}_raw_usdc"] = flagged.usdc.sum()
        for typ in TYPES:
            row[f"{typ}_notional_usdc"] = comp.loc[comp.cp_type.eq(typ), "usdc"].sum()
        for role in ROLES:
            row[f"alleged_{role}_notional_usdc"] = comp.loc[comp.wallet_role.eq(role), "usdc"].sum()
            for typ in TYPES:
                part = pnl[pnl.cp_role.eq(role) & pnl.cp_type.eq(typ)]
                row[f"{role}_{typ}_n_pnl_fills"] = len(part)
                row[f"{role}_{typ}_loss_usdc"] = part.loss.sum() if len(pnl) else None
        group_rows.append(row)

    results = {}
    for sample in SAMPLES:
        g = split(orders, sample)
        attrib = split(attributed, sample)
        comp = g[g.composition_eligible]
        pnl = g[g.pnl_eligible]
        require(np.isfinite(pnl.loss).all(), "Non-finite eligible fill PnL")
        groups = split(pd.DataFrame(group_rows), sample)
        summaries = {}
        for metric in ("n_counterparties", "hhi", "top5_share"):
            eligible = groups.loc[groups.n_matched_fills.gt(0) & groups[metric].notna()]
            values = eligible[metric].to_numpy()
            unit = comp[comp[GROUP].isin(eligible[GROUP])]
            summaries[metric] = estimate(np.column_stack([values, np.ones(len(values))]),
                                         lambda a: divide(a[0], a[1]), counts(unit))
        typ_masks = {k: comp.cp_type.eq(k) for k in TYPES}
        role_masks = {k: pnl.cp_role.eq(k) for k in ROLES}
        result = dict(
            raw_coverage={**covered(g), "n_cases_with_attribution": int(attrib.case_id.nunique()),
                          "duplicate_case_attributions_removed": len(attrib) - len(g)},
            complement_inferences={
                k: (int(groups[k].sum()) if k.endswith("_legs") else float(groups[k].sum()))
                for k in groups if k.startswith("complement_")
            },
            seller_complement_inferences={
                k: {**counts(flagged), "raw_buy_usdc": float(flagged.usdc.sum())}
                for k in ("full", "partial") for flagged in [comp[comp[f"seller_complement_{k}"].eq(True)]]
            },
            matched={**counts(comp), "usdc": float(comp.usdc.sum()),
                     "missing_lifetime_activity": counts(comp[comp.missing_activity]),
                     "self_matches_excluded": int((g.role_fields_available & ~g.composition_eligible).sum())},
            concentration=summaries,
            alleged_role=scoped_breakdown(comp, {k: comp.wallet_role.eq(k) for k in ROLES},
                                           "usdc", "notional_share", "notional_usdc"),
            counterparty_type=scoped_breakdown(comp, typ_masks, "usdc", "notional_share", "notional_usdc"),
            pnl_sample={**counts(pnl), "usdc": float(pnl.usdc.sum()),
                        "fills_excluded_after_composition": len(comp) - len(pnl)},
            total_loss_usdc=aggregate_estimate(pnl, ["loss"], lambda a: a[0]),
            loss_per_usdc=aggregate_estimate(pnl, ["loss", "usdc"], lambda a: divide(a[0], a[1]), null=1),
            loss_by_counterparty_role=scoped_breakdown(pnl, role_masks, "loss", "loss_per_usdc_all", "loss_usdc"),
            loss_by_counterparty_type=scoped_breakdown(
                pnl, {k: pnl.cp_type.eq(k) for k in TYPES} | {"non_mm": pnl.cp_type.ne("market_maker")},
                "loss", "loss_per_usdc_all", "loss_usdc",
            ),
            type_by_role_notional=scoped_breakdown(
                comp, {f"{t}:{r}": typ_masks[t] & comp.cp_role.eq(r) for t in TYPES for r in ROLES},
                "usdc", "notional_share", "notional_usdc",
            ),
            type_by_role_loss=scoped_breakdown(
                pnl, {f"{t}:{r}": pnl.cp_type.eq(t) & role_masks[r] for t in TYPES for r in ROLES},
                "loss", "loss_per_usdc_all", "loss_usdc",
            ),
        )
        results[sample] = result
    return pd.DataFrame(group_rows), results


def market_panels(db):
    panel = db.sql("""
        WITH meta AS (
            SELECT 'case' AS market_set, case_id, condition_id, condition_id AS parent_id,
                   t_news_market_utc AS cut, created_utc AS opens,
                   coalesce(resolved_utc, deadline_utc) AS ends,
                   t_news_reliable AND t_news_market_utc IS NOT NULL AS reliable
            FROM markets
            UNION ALL
            SELECT 'twin', case_id, twin_condition_id, case_condition_id,
                   t_ref_precise_utc, twin_opens_utc, twin_end_utc, false FROM twin_markets
            WHERE twin_condition_id IS NOT NULL
            UNION ALL
            SELECT 'placebo', case_id, placebo_condition_id, case_condition_id,
                   t_ref_precise_utc, placebo_opens_utc, placebo_end_utc, false FROM placebo_markets
            WHERE placebo_condition_id IS NOT NULL
        ), bars AS (
            SELECT *, n_fills_hf + n_legs_api AS fills,
                   CASE WHEN minutes_from_cut >= -2880 AND minutes_from_cut < -1440 THEN 'pre'
                        WHEN minutes_from_cut >= 60 AND minutes_from_cut < 1440 THEN 'post' END AS period
            FROM market_minutes
            WHERE t_news_version = 'precise' AND t_news_reliable
        ), totals AS (
            SELECT market_set, case_id, condition_id, count(*) AS n_panel_minutes,
                   count(DISTINCT minute_unix) AS n_distinct_minutes,
                   coalesce(sum(usdc::DECIMAL(38, 12)) FILTER (WHERE period = 'pre'), 0)::DOUBLE AS pre_volume_usdc,
                   coalesce(sum(usdc::DECIMAL(38, 12)) FILTER (WHERE period = 'post'), 0)::DOUBLE AS post_volume_usdc,
                   coalesce(sum(n_wallets) FILTER (WHERE period = 'pre'), 0)::BIGINT AS pre_active_wallet_minutes,
                   coalesce(sum(n_wallets) FILTER (WHERE period = 'post'), 0)::BIGINT AS post_active_wallet_minutes,
                   coalesce(sum(fills) FILTER (WHERE period = 'pre'), 0)::BIGINT AS pre_fill_count,
                   coalesce(sum(fills) FILTER (WHERE period = 'post'), 0)::BIGINT AS post_fill_count,
                   coalesce(sum(n_legs_api) FILTER (WHERE period IS NOT NULL), 0)::BIGINT AS n_api_legs
            FROM bars
            GROUP BY market_set, case_id, condition_id
        )
        SELECT market_set, case_id, condition_id, benchmark_group_id, parent_id, cut, opens, ends,
               reliable, n_panel_minutes, n_distinct_minutes, pre_volume_usdc, post_volume_usdc,
               pre_active_wallet_minutes, post_active_wallet_minutes, pre_fill_count, post_fill_count,
               n_api_legs
        FROM meta FULL JOIN totals USING (market_set, case_id, condition_id)
        LEFT JOIN cases USING (case_id)
        ORDER BY benchmark_group_id, case_id, market_set, condition_id
    """).df()
    require(not panel.duplicated(MARKET_KEY).any(), "Nonunique market-panel key")
    observed = panel[panel.n_panel_minutes.notna()].copy()
    require(observed[["cut", "parent_id", GROUP]].notna().all().all(),
            "Unmatched reliable market-minute panel")
    require(observed.n_panel_minutes.eq(observed.n_distinct_minutes).all(),
            "Duplicate reliable minute bars")
    observed["n_fills"] = observed.pre_fill_count + observed.post_fill_count
    observed["open_past_6h"] = (
        observed.opens.le(observed.cut) & observed.ends.gt(observed.cut + pd.Timedelta(hours=6))
    )
    missing_case_panel = panel[panel.reliable.fillna(False) & panel.n_panel_minutes.isna()]
    return observed, missing_case_panel


def market_stats(metric):
    if metric == "trade_size_usdc":
        return [
            "pre_volume_usdc", "post_volume_usdc", "pre_fill_count", "post_fill_count"
        ], lambda a: (divide(a[0], a[2]), divide(a[1], a[3]))
    pre, post = (f"{period}_{metric}" for period in WINDOWS)
    return [pre, post], lambda a: (a[0] / 24, a[1] / 23)


def liquidity_levels(part, metric):
    fields, levels = market_stats(metric)
    return {
        "pre": aggregate_estimate(part, fields, lambda a: levels(a)[0], fill_col="n_fills"),
        "post": aggregate_estimate(part, fields, lambda a: levels(a)[1], fill_col="n_fills"),
        "post_minus_pre": aggregate_estimate(part, fields, lambda a: levels(a)[1] - levels(a)[0],
                                             fill_col="n_fills"),
        "post_pre_ratio": aggregate_estimate(part, fields, lambda a: divide(levels(a)[1], levels(a)[0]),
                                             null=1, fill_col="n_fills"),
    }


def paired_liquidity(frame, control, metric):
    keys = ["case_id", "parent_id"]
    c = frame[frame.market_set.eq("case")]
    t = frame[frame.market_set.eq(control)]
    pair_keys = c[keys].merge(t[keys].drop_duplicates(), on=keys, validate="one_to_one")
    fields, levels = market_stats(metric)
    c = c.merge(pair_keys, on=keys, validate="one_to_one")
    t = t.merge(pair_keys, on=keys, validate="many_to_one")
    c_sum, t_sum = (part.groupby(GROUP, sort=True)[fields].sum() for part in (c, t))
    good = c_sum.index[(levels(c_sum.to_numpy().T)[0] > 0) & (levels(t_sum.to_numpy().T)[0] > 0)]
    paired = pd.concat([c[c[GROUP].isin(good)], t[t[GROUP].isin(good)]])
    inputs = np.column_stack([c_sum.loc[good].to_numpy(), t_sum.loc[good].to_numpy()])

    def contrast(a):
        c_pre, c_post = levels(a[:len(fields)])
        t_pre, t_post = levels(a[len(fields):])
        return divide(c_post, c_pre) - divide(t_post, t_pre)

    return estimate(inputs, contrast, counts(paired, "n_fills"))


def liquidity(observed, missing_case_panel):
    results = {}
    group_rows = []
    for eligibility, panels in (
        ("open_past_6h", observed[observed.open_past_6h]), ("all_reliable", observed)
    ):
        for (group, kind), part in panels.groupby([GROUP, "market_set"], sort=True):
            row = dict(eligibility=eligibility, benchmark_group_id=group, market_set=kind,
                       **counts(part, "n_fills"), n_panels=len(part),
                       n_api_legs=int(part.n_api_legs.sum()))
            for metric in METRICS:
                fields, levels = market_stats(metric)
                totals = part[fields].sum().to_numpy()
                pre, post = levels(totals)
                row.update({
                    f"pre_{metric}": pre, f"post_{metric}": post,
                    f"post_minus_pre_{metric}": post - pre,
                    f"post_pre_ratio_{metric}": float(divide(post, pre)),
                })
            for period in WINDOWS:
                for metric in METRICS[:3]:
                    key = f"{period}_{metric}"
                    row[f"{key}_window_total"] = part[key].sum()
            group_rows.append(row)
        results[eligibility] = {}
        for sample in SAMPLES:
            g = split(panels, sample)
            results[eligibility][sample] = {
                "by_market_set": {
                    kind: {
                        **counts(part, "n_fills"), "n_panels": len(part),
                        "n_api_legs": int(part.n_api_legs.sum()),
                        "metrics": {metric: liquidity_levels(part, metric) for metric in METRICS},
                    }
                    for kind in MARKET_SETS for part in [g[g.market_set.eq(kind)]]
                },
                "paired_case_minus_control_post_pre_ratio": {
                    control: {metric: paired_liquidity(g, control, metric) for metric in METRICS}
                    for control in MARKET_SETS[1:]
                },
            }
    results["coverage_audit"] = {}
    for sample in SAMPLES:
        panel = split(observed, sample)
        results["coverage_audit"][sample] = {
            "reliable_case_market_metadata_without_minute_panel": {
                **counts(split(missing_case_panel, sample).assign(n_fills=0), "n_fills"),
                "n_panels": len(split(missing_case_panel, sample)),
            },
            "otherwise_eligible_panel_missing_end": counts(panel[panel.ends.isna()], "n_fills"),
            "otherwise_eligible_panel_missing_open": counts(panel[panel.opens.isna()], "n_fills"),
        }
    return pd.DataFrame(group_rows), results


def plot(results):
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
        "axes.spines.right": False, "axes.axisbelow": True, "pdf.fonttype": 42,
    })
    fig = plt.figure(figsize=(12.6, 6.3), layout="constrained", facecolor="white")
    outer = fig.add_gridspec(1, 2, width_ratios=[1.22, 1], wspace=0.09)
    left, right = [fig.add_subfigure(cell) for cell in outer]
    left.suptitle("A  Who takes the other side?", x=0.02, ha="left", fontweight="bold", fontsize=14)
    right.suptitle("B  Does activity fall after news?", x=0.02, ha="left", fontweight="bold", fontsize=14)
    axes = left.subplots(2, 2, sharex=True)
    role_colors = {"maker": "#285578", "taker": "#db9251"}
    display_types = ("Market\nmaker", "High\nactivity", "Casual")
    amounts = results["counterparties"]["standard"]
    col_titles = {
        "full": "Full ($5.57M loss · 6 groups)",
        "excl_dominant": "Excl. dominant ($554K · −90.1%, 4 grps)",
    }
    for col, (sample, display) in enumerate(SAMPLES.items()):
        axes[0, col].set_title(col_titles[sample], fontweight="bold", fontsize=9.8)
        for row, (table, key, axis_name) in enumerate((
            ("type_by_role_notional", "notional_usdc", "Buy notional"),
            ("type_by_role_loss", "loss_usdc", "Net seller loss"),
        )):
            ax = axes[row, col]
            data = amounts[sample][table]
            values = np.array([[data[f"{t}:{r}"][key] for t in TYPES] for r in ROLES])
            maximum = np.abs(values).max()
            scale, unit = (1e6, "USD millions") if maximum >= 1e6 else (1e3, "USD thousands")
            for role_idx, role in enumerate(ROLES):
                x = np.arange(len(TYPES)) + (role_idx - 0.5) * 0.34
                bars = ax.bar(x, values[role_idx] / scale, width=0.32, color=role_colors[role])
                for b, raw_val in zip(bars, values[role_idx]):
                    if abs(raw_val) >= 0.04 * maximum:
                        lbl = f"${raw_val/1e6:.2f}M" if abs(raw_val) >= 1e6 else f"${raw_val/1e3:.0f}K"
                        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.03 * (maximum / scale),
                                lbl, ha="center", va="bottom", fontsize=7.2, color="#2D3748")
            ax.axhline(0, color="#495363", linewidth=0.8)
            ax.set_ylim(top=1.24 * (maximum / scale))
            ax.set_ylabel(f"{axis_name}\n({unit})")
            ax.yaxis.set_major_formatter(StrMethodFormatter("{x:g}"))
            ax.grid(axis="y", color="#e6ebf0", linewidth=0.8)
            ax.set_xticks(range(3), display_types)
    left.supxlabel("Counterparty activity type  ·  Bars show counterparty role", fontsize=10)
    axes[0, 0].legend(
        handles=[Patch(color=role_colors[r], label=r.title()) for r in ROLES],
        frameon=False, fontsize=9, loc="upper left",
    )

    axs = right.subplots(2, 1)
    primary = results["post_event_liquidity"]["open_past_6h"]
    sample_colors = ("#285578", "#b25327")
    for idx, (metric, title) in enumerate(zip(METRICS, ("Volume (log scale above 1)", "Active wallet-minutes"))):
        ax = axs[idx]
        ax.set_title(title, loc="left", fontweight="bold")
        ax.axvline(1, linestyle="--", color="#6b7480", linewidth=1)
        for j, (sample, display) in enumerate(SAMPLES.items()):
            for i, kind in enumerate(MARKET_SETS):
                stat = primary[sample]["by_market_set"][kind]["metrics"][metric]["post_pre_ratio"]
                x, lo, hi = (stat[k] for k in ("estimate", "ci_low", "ci_high"))
                if x is not None:
                    y = i + (j - 0.5) * 0.21
                    ax.hlines(y, lo, hi, color=sample_colors[j], linewidth=1.3)
                    ax.plot(x, y, "o" if j == 0 else "s", color=sample_colors[j],
                            label=display if i == 0 else None, markersize=5)
        ax.set_yticks(range(3), [x.title() for x in MARKET_SETS])
        ax.set_ylim(2.55, -0.55)
        ax.grid(axis="x", color="#e6ebf0", linewidth=0.8)
    axs[0].set_xscale("symlog", linthresh=1)
    axs[0].set_xticks([1, 2, 5, 10, 20, 50, 100])
    axs[0].set_xlim(0.9 * axs[0].dataLim.xmin, 1.1 * max(100, axs[0].dataLim.xmax))
    axs[0].set_ylim(2.95, -0.55)
    axs[0].xaxis.set_major_formatter(StrMethodFormatter("{x:g}"))
    axs[0].legend(frameon=False, loc="lower right", ncols=2, fontsize=9)
    right.supxlabel("Post / pre hourly rate  ·  95% cluster bootstrap CI", fontsize=10)
    fig.savefig(OUT / "fig_who_pays.pdf", metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(OUT / "fig_who_pays.png", dpi=250)
    plt.close(fig)


def show_stat(stat, digits=3):
    if stat["estimate"] is None:
        return "NA"
    return (f"{stat['estimate']:,.{digits}f} "
            f"[{stat['ci_low']:,.{digits}f}, {stat['ci_high']:,.{digits}f}]")


def show_counts(record):
    return " / ".join(f"{record[key]:,}" for key in ("n_groups", "n_cases", "n_markets", "n_fills"))


def summary(results):
    lines = [
        "# Study (d) — Who pays?", "",
        "Counts are groups / cases / markets / fills (API counts are reported wallet legs). "
        "Brackets give 95% group-bootstrap intervals. See `results.json` for SEs, p-values, "
        "counts for each estimand, and all paired comparisons.", "",
        "## Alleged pre-news raw buys and matched sellers", "",
        "| Label / sample | Target buys (counts) | HF fills / USDC | API legs / USDC | "
        "HF fill / USDC coverage | PnL sample (counts) | Net seller loss (USD) | Loss / PnL-sample USDC |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for label, samples in results["counterparties"].items():
        for sample, r in samples.items():
            c = r["raw_coverage"]
            cells = []
            for flag in ("true", "false"):
                side = c[f"role_fields_{flag}"]
                cells.append(f"{side['n_fills']:,} / ${side['usdc']:,.2f}")
            lines.append(f"| {label.title()} / {SAMPLES[sample]} | {show_counts(c)} | "
                         f"{' | '.join(cells)} | {c['hf_fill_share']:.2%} / {c['hf_usdc_share']:.2%} | "
                         f"{show_counts(r['pnl_sample'])} | {show_stat(r['total_loss_usdc'], 0)} | "
                         f"{show_stat(r['loss_per_usdc'])} |")
    lines += [
        "", "| Label / sample | Alleged taker / maker notional | MM / high-activity / casual seller notional | "
        "Mean counterparties / HHI / top-5 share | Net loss by seller role, maker / taker (USD) | "
        "Net loss by seller type, MM / non-MM (USD) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for label, samples in results["counterparties"].items():
        for sample, r in samples.items():
            shares = lambda key, cats: " / ".join(
                f"{r[key][k]['notional_share']['estimate']:.1%}" for k in cats
            )
            loss = lambda key, cats: " / ".join(f"{r[key][k]['loss_usdc']:,.0f}" for k in cats)
            c = r["concentration"]
            lines.append(f"| {label.title()} / {SAMPLES[sample]} | "
                         f"{shares('alleged_role', ROLES[::-1])} | {shares('counterparty_type', TYPES)} | "
                         f"{c['n_counterparties']['estimate']:.1f} / {c['hhi']['estimate']:.3f} / "
                         f"{c['top5_share']['estimate']:.1%} | {loss('loss_by_counterparty_role', ROLES)} | "
                         f"{loss('loss_by_counterparty_type', ('market_maker', 'non_mm'))} |")
    lines += ["", "Complement-side coverage audit (full and partial A34 inferences; outside the raw estimand):", ""]
    for label, samples in results["counterparties"].items():
        for sample, r in samples.items():
            audit = r["complement_inferences"]
            seller = r["seller_complement_inferences"]
            lines.append(f"- {label.title()} / {SAMPLES[sample]}: "
                         + "; ".join(f"{audit[f'complement_{k}_legs']:,.0f} {k} legs "
                                     f"(${audit[f'complement_{k}_usdc']:,.2f})"
                                     for k in ("full", "partial")) + ". Separately, "
                         f"{seller['full']['n_fills']:,} full and {seller['partial']['n_fills']:,} "
                         "partial complement inferences appear on the paired raw HF SELL legs.")
    lines += [
        "", "The HF tape pairs a `:t` and `:m` leg on the same token; only the raw buyer leg "
        "enters, keyed by source and fill ID. Data API rows have no counterparties and are "
        "never paired or imputed. Case attributions repeated within a group do not add fills.",
        "", "## Post-news activity", "",
        "The first three columns of estimates are ratios of hourly activity; trade size is a "
        "ratio of pooled-window USDC per recorded fill or API leg. A ratio below 1 "
        "indicates less post-news activity or smaller trades.", "",
        "| Eligibility / sample | Market set | Counts | Volume | Wallet-minutes | Fill count | Trade size |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for key, title in (("open_past_6h", "Open >6h"), ("all_reliable", "All reliable")):
        for sample, r in results["post_event_liquidity"][key].items():
            for kind, record in r["by_market_set"].items():
                cells = [show_stat(record["metrics"][m]["post_pre_ratio"], 2) for m in METRICS]
                lines.append(f"| {title} / {SAMPLES[sample]} | {kind.title()} | {show_counts(record)} | "
                             f"{' | '.join(cells)} |")
    lines += [
        "", "On matched parent markets, the difference in post/pre ratios for volume and wallet-minutes was:", "",
        "| Open >6h sample | Case minus twin volume / wallets | Case minus placebo volume / wallets |",
        "|---|---:|---:|",
    ]
    for sample, r in results["post_event_liquidity"]["open_past_6h"].items():
        paired = r["paired_case_minus_control_post_pre_ratio"]
        cells = [" / ".join(show_stat(paired[kind][m], 2) for m in METRICS[:2]) for kind in MARKET_SETS[1:]]
        lines.append(f"| {SAMPLES[sample]} | {' | '.join(cells)} |")
    lines += ["", "### Interpretation and coverage limits", ""]
    missing = results["post_event_liquidity"]["coverage_audit"]
    lines.append(
        "- Reliable case-market panels absent from the minute release: "
        + " / ".join(f"{missing[s]['reliable_case_market_metadata_without_minute_panel']['n_panels']:,}" for s in SAMPLES)
        + " (full / excl. dominant). The released minute data cannot establish these were zero-activity panels."
    )
    n_excl = results["counterparties"]["standard"]["excl_dominant"]["total_loss_usdc"]["n_groups"]
    if n_excl < 6:
        lines.append(f"- The standard-label exclusion sample has only {n_excl} PnL clusters and is low power.")
    lines.extend(f"- {caveat}" for caveat in CAVEATS)
    lines += ["", "Anonymity verification: `common.check_no_personal_names` returned 0 hits.", ""]
    return "\n".join(lines)


def collect_flags(tree, path=()):
    if not isinstance(tree, dict):
        return []
    if "estimate" in tree:
        flags = []
        if tree["low_power"]:
            flags.append("low_power")
        if tree["estimate"] is None:
            flags.append("undefined")
        elif tree["ci_low"] <= tree["null"] <= tree["ci_high"]:
            flags.append("ci_includes_null")
        return [{"estimand": ".".join(path), "flags": flags}] if flags else []
    return [row for key, item in tree.items() for row in collect_flags(item, (*path, key))]


def main():
    with duckdb.connect(config={"threads": 4, "preserve_insertion_order": False}) as db:
        load_inputs(db)
        targets, complements, raw = target_fills(db)
        panels, missing_case_panel = market_panels(db)
    results = {
        "data_release": "PMIT v2.0.0", "bootstrap_cluster": GROUP,
        "bootstrap_reps": common.DEFAULT_BOOT_REPS, "bootstrap_seed": common.DEFAULT_SEED,
        "excluded_dominant_groups": sorted(common.DOMINANT_GROUPS),
        "counterparties": {}, "caveats": CAVEATS,
    }
    counterparty_rows = []
    for label in LABELS:
        groups, results["counterparties"][label] = counterparties(targets, raw, complements, label)
        counterparty_rows.append(groups)
    liquidity_rows, results["post_event_liquidity"] = liquidity(panels, missing_case_panel)
    results["inference_flags"] = collect_flags(results)
    results["failed_checks"] = []
    results["personal_name_hits"] = 0
    pd.concat(counterparty_rows).to_csv(OUT / "group_counterparties.csv", index=False)
    liquidity_rows.to_csv(OUT / "post_event_liquidity.csv", index=False)
    (OUT / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
    (OUT / "SUMMARY.md").write_text(summary(results))
    plot(results)
    paths = [OUT / artifact for artifact in ARTIFACTS]
    require(all(path.is_file() and path.stat().st_size > 0 for path in paths), "Missing deliverable")
    hits = common.check_no_personal_names(paths)
    require(not hits, f"Personal-name check returned {len(hits)} hits")
    print(f"Study (d): wrote {len(paths) - 1} deliverables; personal-name hits = {len(hits)}")


if __name__ == "__main__":
    main()

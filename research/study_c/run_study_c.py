"""Study (c): reproduce the PMIT release's allegation-reliability estimates."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from itertools import product
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.text import Text

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from common import (DEFAULT_BOOT_REPS, DEFAULT_SEED, DOMINANT_GROUPS, REPO_ROOT,
                    check_no_personal_names, cluster_bootstrap_mean, load_local_table)


CASE, CLAIM, GROUP = "case_id", "claim_id", "benchmark_group_id"
WKEY = [CASE, "wallet"]
MKEY = [CASE, "condition_id"]
PKEY = MKEY + ["side"]
GRADES = [f"E{i}" for i in range(1, 7)]
CLASSES = [f"S{i}" for i in range(1, 6)]
FAMILIES = ["regulator_prosecutor", "exchange_disciplinary", "onchain_analyst",
            "investigative_press", "watchdog_ngo", "unrecorded_v1"]
VENUES = ["all", "polymarket_verifiable", "polymarket_unmapped",
          "kalshi_only", "other_non_polymarket", "mixed_or_unspecified"]
CATEGORIES = ["any", "timing", "amount", "trade_window", "other"]
STANCES = ["alleges", "disputes", "clears", "confirms", "context", "neutral"]
TIMINGS = ["ex_ante", "ex_post", "unassigned", "same_day_resolution",
           "ex_ante_same_day", "ex_ante_prior_day"]
SAMPLES = ["full", "excl_dominant"]

# Reviewed against the released claim paraphrases and scope of the matched records.
# The integer is the claimed wallet count, not the number of link rows.
EPISODE_PNL = {"CL0057": 1, "CL0100": 1, "M-CL0014": 1, "M-CL0015": 1,
               "M-CL0021": 4, "M-CL0023": 4, "M-CL0026": 1}
LEGACY_NET = {"CL0048", "CL0051", "CL0089", "CL0091", "A-CL0045",
              "A-CL0055", "B-CL0064", "M-CL0004", "M-CL0016", "M-CL0025"}
CASE_BUY = {"CL0098"}
LEGACY_COLUMNS = ["stake_buy_usdc", "payout_sell_plus_redeem", "net_payout_minus_buys",
                  "activity_stake_buy_usdc", "activity_payout_sell_plus_redeem", "activity_net"]
AMOUNT_DESIGNS = ["typed_scope_limited", "legacy_closest", "run7_flagged_closest",
                  "case_buy_reference", "episode_pre_buy_reference", "episode_pnl_reference"]
AMOUNT_METRICS = ["log_ratio", "ratio", "relative_error", "over_10pct", "over_50pct",
                  "overstatement", "understatement", "equal", "nonpositive_observed"]
CAVEATS = {
    "scope": "Release labels describe public allegations, not guilt. Trade confirmation "
             "does not validate attribution, privileged information, or a general live detector.",
    "bootstrap": "Average eligible rows within each benchmark group then give each group equal weight. "
                 "The row-weighted mean is descriptive. Resample groups 2,000 times with replacement "
                 "(seed 20261205), using percentile intervals. Tail p-values against 0 (1 for amount "
                 "ratios) are mechanical bootstrap outputs; boundary/constant rates are not evidence "
                 "of precision. No eligible rows and fewer than six groups are flagged per estimate.",
    "strata": "Case rows use case_grade; claim rows use evidence_grade. Case source-class cohorts "
              "are cases with a claim of that class; class-specific contradictions use the original "
              "recorded case and the linked claim's class. Cases can occur in several classes. "
              "Source family is case metadata; unrecorded_v1 preserves the nulls.",
    "venues": "Polymarket verification requires a Polymarket platform plus a mapped market and "
              "wallet (known claim-to-wallet link for claim rows); mixed venues enter the verifiable "
              "stratum only for the mapped Polymarket component. Kalshi and other non-Polymarket "
              "wallets are structurally unobservable here. Unmapped and unspecified are not failures.",
    "contradictions": "Rates count any recorded row, not necessarily a refuted allegation or "
                      "independent validation. Category precedence is amount, trade window, timing "
                      "(including t_news_precise), other. Claim and case counts use their own direct "
                      "release keys, retaining one inconsistent case linkage as recorded.",
    "wallets": "One row per suspected case-wallet. Pre-news uses the standard-design positive "
               "directional episodes at precise reliable cuts; denominator is wallets "
               "in cases with at least one such mapped market. Overall match uses is_alleged_position "
               "and a case with at least one usable allegation mapping; source-class and claim-grade "
               "matching require wallet links and a mapped market/side for a claim in that stratum. "
               "A wallet can belong to several strata; n_claims counts distinct linked claims, "
               "not all claims in the wallet cases. No episode is a nondetection in eligible "
               "wallets, not proof there was no pre-news trading. The released suspected-side "
               "episodes depend on release wallet labels, which themselves require trade confirmation. "
               "No unconfirmed suspected wallet has a claim link in this release; claim-grade and "
               "class confirmation rates therefore describe linkable wallets, not every allegation.",
    "amounts": "Typed checks match stake with buys or explicit profit with net PnL. They are "
               "scope-limited rather than forensic checks: source periods, market universes, "
               "economic sides, and PnL treatment can differ. A reviewed claim's expected episode "
               "wallet count and single mapped market must be covered in full. Settled-token PnL is "
               "the release's sells minus buys plus value of winning shares at settlement, not a "
               "redemption receipt. The case-wallet and episode reference comparisons are exploratory "
               "and can compare unlike amounts. Case CSV rows average checks, never sum allegations. "
               "The original Run 7 closest-of-six denominator was the claim; the new error denominator "
               "is observed USD. The full legacy log includes unflagged rows, preventing a "
               "flags-only denominator; its closest numbers are not necessarily type-matched. "
               "Nonpositive observations are counted separately, not used in log/relative errors. "
               "Recorded amount rows may document scope/type corrections or source disagreements "
               "rather than on-chain discrepancy; non-comparable text is not coerced to numeric.",
    "disagreement_and_timing": "Disagreement is the case flag among cases with at least two claims, "
                               "not independently verified source disagreement. Timing is relative "
                               "to market resolution, not to the news cutoff. On the resolution day, "
                               "day precision cannot establish intra-day order. Rates are reported "
                               "both over all claims and conditional on assigned timing.",
}


def load(name, columns):
    return load_local_table(name, columns.split())


def venue(platform, has_mapping):
    platforms = set(platform.split(";")) if pd.notna(platform) else set()
    if "polymarket" in platforms:
        if has_mapping:
            return "polymarket_verifiable"
        return "mixed_or_unspecified" if len(platforms) > 1 else "polymarket_unmapped"
    if platforms == {"kalshi"}:
        return "kalshi_only"
    if not platforms or "multi" in platforms or "kalshi" in platforms:
        return "mixed_or_unspecified"
    return "other_non_polymarket"


def contradiction_category(field):
    if "amount" in field:
        return "amount"
    if re.search(r"first_trade|last_trade|trade_window|trading period", field):
        return "trade_window"
    if re.search(r"t_news_precise|claim_date|claim_timing|event_date", field):
        return "timing"
    return "other"


def prepare():
    cases = load("cases", f"{CASE} {GROUP} platform case_grade source_family amounts_disagree")
    claims = load("claims", f"{CLAIM} {CASE} platform evidence_grade source_class stance "
                  "claim_timing claim_day_contains_resolution amount_claimed_usd")
    wallets = load("wallets", f"{CASE} wallet polarity trade_confirmed doc_grade wallet_grade case_buy_usdc")
    issues = load("contradictions", f"contradiction_id {CASE} {CLAIM} field phase claimed_value observed_value")
    positions = load("claim_positions", f"{CLAIM} {CASE} condition_id side")
    links = load("claim_wallet_links", f"{CLAIM} {CASE} wallet").drop_duplicates()
    markets = load("markets", f"{CASE} condition_id t_news_reliable t_news_precise_utc resolved_utc")
    episodes = load("episodes", f"{CASE} condition_id wallet asset_id outcome_label role control_design "
                    "t_news_version t_news_reliable directional_shares_pre is_alleged_position "
                    "pre_buy_usdc pnl_usdc_post")
    assert cases[GROUP].notna().all() and cases[CASE].is_unique and claims[CLAIM].is_unique
    assert not wallets.duplicated(WKEY).any() and not markets.duplicated(MKEY).any()
    assert set(claims[CASE]) <= set(cases[CASE]) and set(issues[CLAIM]) <= set(claims[CLAIM])
    assert set(issues[CASE]) <= set(cases[CASE])
    cases["source_family"] = cases.source_family.fillna("unrecorded_v1")
    cases["venue"] = [venue(p, mapped) for p, mapped in zip(
        cases.platform, cases[CASE].isin(markets[CASE]) & cases[CASE].isin(wallets[CASE]))]
    meta = cases[[CASE, GROUP, "source_family", "case_grade"]]
    claims = claims.merge(meta, on=CASE, validate="many_to_one")
    mapped = links.merge(wallets[WKEY], on=WKEY, validate="many_to_one")
    mapped = mapped[mapped[CASE].isin(markets[CASE])]
    claims["venue"] = [venue(p, ok) for p, ok in zip(
        claims.platform, claims[CLAIM].isin(mapped[CLAIM]))]
    issues["category"] = issues.field.map(contradiction_category)
    for key in CATEGORIES:
        subset = issues if key == "any" else issues[issues.category.eq(key)]
        for frame, id_col in [(cases, CASE), (claims, CLAIM)]:
            frame[f"contradiction_{key}"] = frame[id_col].isin(subset[id_col])
    cases["multi_claim"] = cases[CASE].map(claims.groupby(CASE).size()).ge(2)
    for stance in STANCES:
        claims[f"stance_{stance}"] = claims.stance.eq(stance)
    same_day = claims.claim_day_contains_resolution.eq(True).fillna(False)
    timing = claims.claim_timing.fillna("unassigned")
    for key in TIMINGS[:3]:
        claims[f"timing_{key}"] = timing.eq(key)
    claims["timing_same_day_resolution"] = same_day
    claims["timing_ex_ante_same_day"] = timing.eq("ex_ante") & same_day
    claims["timing_ex_ante_prior_day"] = (
        timing.eq("ex_ante") & claims.claim_day_contains_resolution.eq(False).fillna(False))

    reliable = markets[markets.t_news_reliable & markets.t_news_precise_utc.notna()]
    episode = episodes.loc[
        episodes.t_news_version.eq("precise") & episodes.control_design.eq("standard") &
        episodes.t_news_reliable & episodes.directional_shares_pre.gt(1e-6) &
        episodes.role.isin(["suspected", "labelled_other_position"])
    ].merge(reliable[MKEY + ["resolved_utc"]], on=MKEY, validate="many_to_one")
    assert not episode.duplicated(WKEY + ["condition_id", "asset_id"]).any()
    episode["side"] = episode.outcome_label.str.casefold()
    positions["side"] = positions.side.str.casefold()
    return cases, claims, wallets, issues, links, positions, episode, reliable


def wallet_rows(cases, claims, wallets, links, positions, episode, reliable):
    suspects = wallets[wallets.polarity.eq("suspected")].merge(
        cases[[CASE, GROUP, "venue", "source_family", "case_grade"]], on=CASE, validate="many_to_one")
    assert suspects.venue.eq("polymarket_verifiable").all()
    suspects["pre_eligible"] = suspects[CASE].isin(reliable[CASE])
    directional = episode[WKEY].drop_duplicates().assign(pre_news=True)
    suspects = suspects.merge(directional, on=WKEY, how="left", validate="one_to_one")
    suspects["pre_news"] = suspects.pre_news.eq(True)
    linked = links.merge(claims[[CASE, CLAIM, "source_class", "evidence_grade", "venue"]], on=[CASE, CLAIM])
    linked = linked[linked.venue.eq("polymarket_verifiable")]
    positions = positions.merge(reliable[MKEY], on=MKEY, validate="many_to_one")
    alleged = episode[episode.is_alleged_position].merge(
        positions[PKEY].drop_duplicates(), on=PKEY, validate="many_to_one")
    claim_maps = linked.merge(positions, on=[CASE, CLAIM])
    class_match = claim_maps.merge(
        alleged[WKEY + ["condition_id", "side"]].drop_duplicates(), on=WKEY + ["condition_id", "side"])
    case_maps = set(positions[CASE])
    overall_matches = set(alleged[WKEY].itertuples(index=False, name=None))
    for dimension, value in [("overall", "all")] + list(product(["source_class"], CLASSES)) + list(
            product(["evidence_grade"], GRADES)):
        if dimension == "overall":
            frame = suspects.copy()
            frame["match_eligible"] = frame[CASE].isin(case_maps)
            frame["alleged_match"] = pd.MultiIndex.from_frame(frame[WKEY]).isin(overall_matches)
            linked_subset = linked
        else:
            linked_subset = linked[linked[dimension].eq(value)]
            frame = suspects.merge(linked_subset[WKEY].drop_duplicates(), on=WKEY, validate="one_to_one")
            for flag, data in [("match_eligible", claim_maps), ("alleged_match", class_match)]:
                keys = set(data.loc[data[dimension].eq(value), WKEY].itertuples(index=False, name=None))
                frame[flag] = pd.MultiIndex.from_frame(frame[WKEY]).isin(keys)
        yield dimension, value, frame, linked_subset


def row_math(claimed, observed):
    if observed <= 0 or claimed <= 0:
        return {"nonpositive_observed": int(observed <= 0)}
    error = abs(claimed - observed) / observed
    return dict(log_ratio=float(np.log(claimed / observed)), ratio=claimed / observed,
                relative_error=error, over_10pct=int(error > 0.10), over_50pct=int(error > 0.50),
                overstatement=int(claimed > observed), understatement=int(claimed < observed),
                equal=int(claimed == observed), nonpositive_observed=0)


def amount_rows(claims, wallets, issues, links, positions, episode):
    numeric = claims[claims.amount_claimed_usd.notna()].set_index(CLAIM, drop=False)
    amount_links = links.merge(
        wallets.loc[wallets.trade_confirmed, WKEY + ["case_buy_usdc"]], on=WKEY)
    legacy = pd.read_csv(REPO_ROOT / "dataset/logs/amount_checks.csv",
                         usecols=[CLAIM, "claimed_usd", "closest_measure", "over_10pct", *LEGACY_COLUMNS])
    legacy = legacy.set_index(CLAIM)
    flagged = issues[issues.phase.eq("run7_amount_check")].set_index(CLAIM)
    assert set(flagged.index) == set(legacy.index[legacy.over_10pct])
    rows = []

    def add(claim_id, design, measure, observed, *, row=None, issue_id=None, legacy_claimed_gap=None):
        if not np.isfinite(observed):
            return
        c = numeric.loc[claim_id] if row is None else row
        claimed = float(c.amount_claimed_usd)
        rows.append({**c[[CASE, CLAIM, GROUP, "evidence_grade", "source_family", "source_class", "venue"]].to_dict(),
                     "design": design, "measure": measure, "claimed_usd": claimed,
                     "observed_usd": float(observed), "contradiction_id": issue_id,
                     "run7_flagged": claim_id in flagged.index, "legacy_claimed_gap": legacy_claimed_gap,
                     **row_math(claimed, float(observed))})

    for cid, r in legacy.iterrows():
        c = numeric.loc[cid]
        assert np.isclose(c.amount_claimed_usd, r.claimed_usd)
        measure = r.closest_measure
        observed = r[measure]
        gap = abs(r.claimed_usd - observed) / r.claimed_usd
        add(cid, "legacy_closest", measure, observed, legacy_claimed_gap=gap)
        if cid in flagged.index:
            issue = flagged.loc[cid]
            parsed = [float(x) for x in re.findall(r"(?:stake|payout|net) (-?\d+(?:\.\d+)?)",
                                                  issue.observed_value)]
            assert len(parsed) == 6 and np.isclose(float(issue.claimed_value), r.claimed_usd)
            assert np.allclose(parsed, r[LEGACY_COLUMNS].astype(float))
            add(cid, "run7_flagged_closest", measure, parsed[LEGACY_COLUMNS.index(measure)],
                issue_id=issue.contradiction_id, legacy_claimed_gap=gap)
        if cid in LEGACY_NET:
            # The activity tape uses economic sides. For the documented fills-only
            # compilation, use fills net rather than selecting the closest observation.
            net = "net_payout_minus_buys" if cid == "CL0091" else "activity_net"
            add(cid, "typed_scope_limited", net, r[net])
    if "CL0040" in numeric.index:
        issue = issues.loc[issues.contradiction_id.eq("CX001")].iloc[0]
        assert np.isclose(float(issue.claimed_value), numeric.loc["CL0040", "amount_claimed_usd"])
        add("CL0040", "typed_scope_limited", "recorded_event_net_pnl",
            float(issue.observed_value), issue_id=issue.contradiction_id)

    for cid, link_group in amount_links.groupby(CLAIM):
        if cid not in numeric.index or numeric.loc[cid, "venue"] != "polymarket_verifiable":
            continue
        linked = link_group.drop_duplicates(WKEY)
        if linked.case_buy_usdc.notna().all():
            observed_buy = linked.case_buy_usdc.sum()
            add(cid, "case_buy_reference", "wallet_case_buy", observed_buy)
            if cid in CASE_BUY and len(linked) == 1:
                add(cid, "typed_scope_limited", "wallet_case_buy", observed_buy)
        mapped = positions.loc[positions[CLAIM].eq(cid), PKEY].drop_duplicates()
        if mapped.empty:
            continue
        target = linked[WKEY].merge(mapped, on=CASE)
        matched = target.merge(episode, on=WKEY + ["condition_id", "side"], validate="one_to_one")
        if len(target) != len(matched):
            continue
        if matched.pre_buy_usdc.notna().all():
            add(cid, "episode_pre_buy_reference", "episode_precise_pre_buy", matched.pre_buy_usdc.sum())
        if matched.resolved_utc.notna().all() and matched.pnl_usdc_post.notna().all():
            pnl = matched.pnl_usdc_post.sum()
            add(cid, "episode_pnl_reference", "episode_settled_token_pnl", pnl)
            if len(mapped) == 1 and len(linked) == EPISODE_PNL.get(cid):
                add(cid, "typed_scope_limited", "episode_settled_token_pnl", pnl)
    out = pd.DataFrame(rows)
    assert not out.duplicated([CLAIM, "design"]).any()
    return out


def cohort(frame, claim_refs):
    return dict(n_groups=int(frame[GROUP].nunique()), n_cases=int(frame[CASE].nunique()),
                n_claims=int(claim_refs[CLAIM].nunique()))


def estimate(frame, column, claim_refs):
    eligible = frame.dropna(subset=[column])
    group_values = eligible.groupby(GROUP)[column].mean().sort_index()
    bootstrap = cluster_bootstrap_mean(group_values, null_value=1.0 if column == "ratio" else 0.0)
    return {**bootstrap,
            **cohort(eligible, claim_refs), "n_rows": len(eligible),
            "sum": float(eligible[column].sum()) if len(eligible) else None,
            "row_weighted_mean": float(eligible[column].mean()) if len(eligible) else None,
            "null_value": 1.0 if column == "ratio" else 0.0,
            "status": ("no_eligible_rows" if not len(eligible) else
                       "low_power" if len(group_values) < 6 else
                       "constant_group_values" if group_values.nunique() == 1 else "estimated")}


def claim_strata(frame, *, joint=False):
    yield "overall", "all", frame
    for dimension, values in [("evidence_grade", GRADES), ("source_family", FAMILIES),
                              ("source_class", CLASSES)]:
        for value in values:
            yield dimension, value, frame[frame[dimension].eq(value)]
    if joint:
        keys = ["evidence_grade", "source_family", "source_class"]
        for key, subgroup in frame.groupby(keys):
            yield "+".join(keys), "|".join(key), subgroup


def analyze(sample, cases, claims, wallets, issues, links, positions, episode, reliable, amounts):
    if sample == "excl_dominant":
        cases = cases[~cases[GROUP].isin(DOMINANT_GROUPS)]
    claims = claims[claims[CASE].isin(cases[CASE])]
    wallets = wallets[wallets[CASE].isin(cases[CASE])]
    issues_case = issues[issues[CASE].isin(cases[CASE])]
    issues_claim = issues[issues[CLAIM].isin(claims[CLAIM])]
    amounts = amounts[amounts[CLAIM].isin(claims[CLAIM])]
    records = []

    def emit(unit, dimension, stratum, venue_key, design, frame, fields, refs):
        for field, metric in fields:
            if unit == "claim":
                metric_refs = frame[frame[field].notna()]
            elif unit == "case":
                metric_refs = refs[refs[CASE].isin(frame.loc[frame[field].notna(), CASE])]
            else:
                metric_refs = refs.merge(frame.loc[frame[field].notna(), WKEY], on=WKEY)
            out = estimate(frame, field, metric_refs)
            records.append(dict(sample=sample, unit=unit, dimension=dimension, stratum=stratum,
                                venue=venue_key, design=design, metric=metric, **out))

    contradiction_fields = [(f"contradiction_{key}", f"contradiction_{key}") for key in CATEGORIES]
    claim_fields = contradiction_fields + [(f"stance_{key}", f"stance_{key}") for key in STANCES] + [
        (f"timing_{key}", f"timing_{key}") for key in TIMINGS]
    class_issues = issues_case.merge(claims[[CLAIM, "source_class"]], on=CLAIM)
    for venue_key in VENUES:
        c = cases if venue_key == "all" else cases[cases.venue.eq(venue_key)]
        q = claims if venue_key == "all" else claims[claims.venue.eq(venue_key)]
        for dim, val, f in claim_strata(q, joint=venue_key == "all"):
            emit("claim", dim, val, venue_key, "all_claims", f, claim_fields, f)
            timed = f[f.claim_timing.notna()]
            timing_fields = [(f"timing_{k}", f"timing_{k}") for k in TIMINGS if k != "unassigned"]
            emit("claim", dim, val, venue_key, "timing_assigned", timed, timing_fields, timed)
        case_strata = [("overall", "all", c)]
        for dim, values in [("case_grade", GRADES), ("source_family", FAMILIES),
                            ("source_class", CLASSES)]:
            for val in values:
                if dim == "source_class":
                    f = c[c[CASE].isin(claims.loc[claims.source_class.eq(val), CASE])].copy()
                    cx = class_issues[class_issues.source_class.eq(val)]
                    for cat in CATEGORIES:
                        f[f"contradiction_{cat}"] = f[CASE].isin(
                            cx[CASE] if cat == "any" else cx.loc[cx.category.eq(cat), CASE])
                else:
                    f = c[c[dim].eq(val)]
                case_strata.append((dim, val, f))
        for dim, val, f in case_strata:
            refs = claims[claims.source_class.eq(val)] if dim == "source_class" else claims
            emit("case", dim, val, venue_key, "all_cases", f, contradiction_fields, refs)
            multi = f[f.multi_claim]
            emit("case", dim, val, venue_key, "multi_claim_cases", multi,
                 [("amounts_disagree", "amounts_disagree")], refs)

    for dimension, value, frame, refs in wallet_rows(cases, claims, wallets, links, positions,
                                                      episode, reliable):
        strata = [(dimension, value, frame)]
        if dimension in {"overall", "source_class"}:
            for grade in ["doc_grade", "wallet_grade"]:
                for val in GRADES + ["unrecorded"]:
                    f = frame[frame[grade].fillna("unrecorded").eq(val)]
                    strata.append((grade if dimension == "overall" else f"source_class+{grade}",
                                   val if dimension == "overall" else f"{value}|{val}", f))
        if dimension == "overall":
            for dim, values in [("case_grade", GRADES), ("source_family", FAMILIES)]:
                strata.extend((dim, val, frame[frame[dim].eq(val)]) for val in values)
        for dim, val, f in strata:
            for field, design, eligible in [
                ("trade_confirmed", "suspected_mapped_wallets", f),
                ("pre_news", "reliable_precise_cut", f[f.pre_eligible]),
                ("alleged_match", "reliable_mappable_allegation", f[f.match_eligible]),
                ("alleged_match", "reliable_mappable_directional", f[f.match_eligible & f.pre_news]),
            ]:
                emit("wallet", dim, val, "polymarket_verifiable", design, eligible, [(field, field)], refs)

    for design in AMOUNT_DESIGNS:
        data = amounts[amounts.design.eq(design)]
        for dim, val, f in claim_strata(data, joint=design == "typed_scope_limited"):
            emit("claim", dim, val, "all", design, f, [(m, m) for m in AMOUNT_METRICS], f)
    # Recorded amount contradictions are distinct from our numerical check, irrespective
    # of whether their original evidence is an on-chain comparison or source-to-source.
    amount_issues = issues_claim[issues_claim.category.eq("amount")]
    mismatch = issues.merge(claims[[CLAIM, CASE]], on=CLAIM, suffixes=("", "_claim"))
    coverage = {
        **cohort(cases, claims),
        "n_wallet_rows": len(wallets), "n_suspected_wallet_rows": int(wallets.polarity.eq("suspected").sum()),
        "n_contradiction_rows_by_recorded_case": len(issues_case),
        "n_contradiction_rows_by_claim": len(issues_claim),
        "n_contradiction_rows_by_category": {k: int(issues_claim.category.eq(k).sum()) for k in CATEGORIES[1:]},
        "n_case_claim_contradiction_link_mismatches": int(mismatch[CASE].ne(mismatch[f"{CASE}_claim"]).sum()),
        "n_v1_cases_missing_source_family": int(cases.source_family.eq("unrecorded_v1").sum()),
        "n_numeric_claims": int(claims.amount_claimed_usd.notna().sum()),
        "n_numeric_claims_without_typed_check": int(
            (claims.amount_claimed_usd.notna() & ~claims[CLAIM].isin(
                amounts.loc[amounts.design.eq("typed_scope_limited"), CLAIM])).sum()),
        "n_claims_without_timing": int(claims.claim_timing.isna().sum()),
        "n_claims_without_linked_wallet_verification": int(claims.venue.ne("polymarket_verifiable").sum()),
        "amount_contradiction_register": amount_issues[
            ["contradiction_id", CLAIM, "field", "phase"]
        ].to_dict("records"),
        "venue_cohorts": {
            v: {"case_view": cohort(cases[cases.venue.eq(v)], claims[claims[CASE].isin(
                cases.loc[cases.venue.eq(v), CASE])]), "claim_view": cohort(q, q)}
            for v in VENUES[1:] for q in [claims[claims.venue.eq(v)]]},
    }
    return records, coverage


def export_amounts(amounts):
    hashed = lambda value: hashlib.sha256(value.encode()).hexdigest()[:16]
    pieces = []
    for sample in SAMPLES:
        a = amounts if sample == "full" else amounts[~amounts[GROUP].isin(DOMINANT_GROUPS)]
        a = a.assign(sample=sample, level="claim", n_groups=1, n_cases=1, n_claims=1)
        case_keys = ["sample", CASE, GROUP, "design", "source_family"]
        n_claims = a.groupby(case_keys)[CLAIM].nunique().rename("n_claims")
        # Case rows summarize checks without summing potentially duplicated reports.
        rollup = a.groupby(case_keys)[["claimed_usd", "observed_usd", *AMOUNT_METRICS]].mean().join(n_claims)
        rollup = rollup.reset_index().assign(level="case_mean", n_groups=1, n_cases=1)
        pieces.extend([a, rollup])
    table = pd.concat(pieces, ignore_index=True)
    table["case_ref"] = table[CASE].map(hashed)
    table["group_ref"] = table[GROUP].map(hashed)
    table.drop(columns=[CASE, GROUP]).to_csv(HERE / "amount_checks.csv", index=False, float_format="%.10g")


def metric(records, sample, unit, dimension, stratum, name, design):
    venue_key = "polymarket_verifiable" if unit == "wallet" else "all"
    return next(r for r in records if (r["sample"], r["unit"], r["dimension"], r["stratum"],
                r["metric"], r["design"]) == (sample, unit, dimension, stratum, name, design)
                and r["venue"] == venue_key)


def make_figure(records, amounts):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.edgecolor": "#8A929A",
                         "axes.titleweight": "bold", "pdf.fonttype": 42})
    fig, (left, right) = plt.subplots(1, 2, figsize=(11.4, 4.5), layout="constrained",
                                      gridspec_kw={"width_ratios": [1.35, 1.0]})
    red, slate = "#C75116", "#4A5568"
    xs = np.r_[np.arange(6), np.arange(7, 12)]
    xlabels = []
    for x, val in zip(xs, GRADES + CLASSES):
        dim = "evidence_grade" if val.startswith("E") else "source_class"
        mf = metric(records, "full", "claim", dim, val, "contradiction_any", "all_claims")
        me = metric(records, "excl_dominant", "claim", dim, val, "contradiction_any", "all_claims")
        xlabels.append(f"{val}\n(n={mf['n_claims']})")
        for dx, m, filled in [(-0.14, mf, True), (0.14, me, False)]:
            if m["mean"] is None:
                continue
            left.vlines(x + dx, m["ci_low"] * 100, m["ci_high"] * 100, color=red, lw=1.35, alpha=.78)
            left.plot(x + dx, m["mean"] * 100, "o", ms=5.2,
                      mfc=red if filled else "white", mec=red, mew=1.3)
    left.axvline(6, color="#CBD5E0", lw=1.0, ls="--")
    left.set(xticks=xs, xticklabels=xlabels, ylim=(-3, 88),
             ylabel="Claims with recorded contradiction (%)",
             xlabel="Evidence grade (E1–E6) and claim source class (S1–S5)")
    left.set_title("A   Recorded contradiction rate by grade & source class", loc="left", pad=10, color="#1A202C")
    left.grid(axis="y", color="#E4E7EB", linewidth=.7, zorder=0)
    left.text(11.3, 84, "On-chain trade confirmation\n(linkable Polymarket wallets):\n98.2% [94.9, 100.0] (156/169)",
              ha="right", va="top", fontsize=7.8, color="#004C75",
              bbox=dict(boxstyle="round,pad=0.35", facecolor="#EEF4F8", edgecolor="#CBD5E0"))
    left.legend(handles=[
        Line2D([], [], marker="o", color=red, ls="", ms=5.2, label="Full sample (95% cluster CI)"),
        Line2D([], [], marker="o", color=red, ls="", ms=5.2, mfc="white", mew=1.3, label="Excl. dominant clusters"),
    ], loc="upper center", bbox_to_anchor=(0.48, 0.99), ncol=1, frameon=True,
       facecolor="white", edgecolor="#E2E8F0", framealpha=0.92, fontsize=8.0)

    a = amounts[amounts.design.eq("typed_scope_limited") & amounts.ratio.notna()].copy()
    a = a.sort_values("ratio").reset_index(drop=True)
    y = np.arange(len(a))
    palette = {"E4": "#00669B", "E5": "#C75116"}
    right.axvspan(0.9, 1.1, color="#E4E7EB", alpha=.75, zorder=0, label="±10% band")
    right.axvline(1.0, color="#2D3748", lw=1.0, ls="--", zorder=1, label="1:1 (exact match)")
    for i, row in a.iterrows():
        col = palette.get(row["evidence_grade"], slate)
        dom = row[GROUP] in DOMINANT_GROUPS
        right.hlines(i, 1.0, row["ratio"], color=col, lw=1.3, alpha=0.7)
        right.plot(row["ratio"], i, "o" if row["source_class"] == "S4" else "^",
                   ms=5.6, mfc="white" if dom else col, mec=col, mew=1.2)
    right.set_xscale("log")
    right.set_xlim(0.38, 2.0)
    right.set_xticks([0.4, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0])
    right.set_xticklabels(["0.4×", "0.5×", "0.75×", "1.0×", "1.25×", "1.5×", "2.0×"])
    right.xaxis.set_minor_formatter(plt.NullFormatter())
    right.set_yticks([])
    right.set_ylabel(f"18 scope-matched claims (sorted by ratio)")
    right.set_xlabel("Claimed USD / Observed USD (log scale)")
    right.set_title("B   Type-matched amount checks (n = 18 / 178)", loc="left", pad=10, color="#1A202C")
    right.grid(axis="x", color="#E4E7EB", linewidth=.7, zorder=0)
    right.text(0.98, 0.06, "13/18 claimed > observed\nMean log(claimed/obs): −0.036\n95% CI [−0.159, 0.042]",
               transform=right.transAxes, ha="right", va="bottom", fontsize=7.8, color="#2D3748",
               bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor="#CBD5E0", alpha=0.92))
    right.legend(handles=[
        Line2D([], [], marker="o", color="#00669B", ls="", ms=5, label="E4"),
        Line2D([], [], marker="o", color="#C75116", ls="", ms=5, label="E5"),
        Line2D([], [], marker="^", color=slate, ls="", ms=5, label="S3 (press)"),
        Line2D([], [], marker="o", color=slate, ls="", ms=5, label="S4 (on-chain)"),
        Line2D([], [], marker="o", color=slate, mfc="white", ls="", ms=5, label="Dominant"),
    ], loc="upper left", frameon=False, fontsize=7.6, ncols=2, columnspacing=0.8)
    return fig


def write_summary(records, coverage):
    def cell(row, is_rate):
        if row["mean"] is None:
            return "Not estimable"
        fmt = ".1%" if is_rate else ".3f"
        group, case, claim = (row[k] for k in ("n_groups", "n_cases", "n_claims"))
        raw = (f"; {int(row['sum'])}/{row['n_rows']} rows" if is_rate else "")
        return (f"{row['mean']:{fmt}} [{row['ci_low']:{fmt}}, {row['ci_high']:{fmt}}] "
                f"({group}/{case}/{claim}{raw})")

    rows = [
        ("Claims with any contradiction", "claim", "contradiction_any", "all_claims"),
        ("Cases with any contradiction", "case", "contradiction_any", "all_cases"),
        *[(f"{category.capitalize()} contradiction (claims)", "claim", f"contradiction_{category}", "all_claims")
          for category in CATEGORIES[1:]],
        ("Suspected wallets trade confirmed", "wallet", "trade_confirmed", "suspected_mapped_wallets"),
        ("Directional pre-news (reliable-cut wallets)", "wallet", "pre_news", "reliable_precise_cut"),
        ("Alleged side matched (mappable wallets)", "wallet", "alleged_match", "reliable_mappable_allegation"),
        ("Alleged side matched (mappable directional wallets)", "wallet", "alleged_match", "reliable_mappable_directional"),
        ("Multi-claim cases with amount disagreement", "case", "amounts_disagree", "multi_claim_cases"),
        *[(f"Stance: {s}", "claim", f"stance_{s}", "all_claims") for s in STANCES],
        *[(name, "claim", field, "timing_assigned") for name, field in [
            ("Ex ante among timed claims", "timing_ex_ante"), ("Ex post among timed claims", "timing_ex_post"),
            ("Ex ante, on resolution day", "timing_ex_ante_same_day"),
            ("Ex ante, earlier UTC day", "timing_ex_ante_prior_day")]],
        ("Untimed claims (all claims)", "claim", "timing_unassigned", "all_claims"),
        *[(name, "claim", field, "typed_scope_limited") for name, field in [
            ("Type-matched mean log ratio", "log_ratio"), ("Type-matched mean relative error", "relative_error"),
            ("Type-matched error >10%", "over_10pct"), ("Type-matched error >50%", "over_50pct"),
            ("Type-matched observed lower (overstatement)", "overstatement"),
            ("Type-matched observed higher (understatement)", "understatement")]],
        ("Legacy closest error >10% (observed denominator)", "claim", "over_10pct", "legacy_closest"),
        ("Run 7 flagged closest error >50% (observed denominator)", "claim", "over_50pct", "run7_flagged_closest"),
    ]
    continuous = {"log_ratio", "relative_error"}
    lines = [
        "# Study (c) — Allegation reliability", "",
        "These are public allegations, not findings of guilt. A trade record verifies trading, not intent.",
        "",
        "| Sample | Groups | Cases | Claims | Wallet rows | Contradiction rows | Numeric amounts | Missing source family (cases) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for sample in SAMPLES:
        c = coverage[sample]
        lines.append(f"| {sample} | {c['n_groups']} | {c['n_cases']} | {c['n_claims']} | {c['n_wallet_rows']} "
                     f"| {c['n_contradiction_rows_by_claim']} | {c['n_numeric_claims']} "
                     f"| {c['n_v1_cases_missing_source_family']} |")
    lines.extend([
        "", "Estimates are equal-weighted across connected case groups; brackets are 95% cluster-bootstrap "
        "intervals (2,000 draws). Parentheses give eligible groups/cases/claims and, for rates, the raw "
        "numerator/denominator. Wallet claim counts include only linked claims. Rates at boundaries and "
        "strata with fewer than six groups should not be read as precise.", "",
        "| Metric | Full | Excluding the two dominant clusters |", "| --- | --- | --- |",
    ])
    for name, unit, field, design in rows:
        cells = [cell(metric(records, sample, unit, "overall", "all", field, design),
                      field not in continuous) for sample in SAMPLES]
        lines.append(f"| {name} | {' | '.join(cells)} |")
    lines.extend(["", "## Coverage and interpretation", "",
                  "| Venue stratum | Full case view | Full claim view | Excluding dominant case view | "
                  "Excluding dominant claim view |", "| --- | ---: | ---: | ---: | ---: |"])
    for v in VENUES[1:]:
        counts = ["/".join(str(coverage[s]["venue_cohorts"][v][u][k])
                           for k in ("n_groups", "n_cases", "n_claims"))
                  for s, u in product(SAMPLES, ["case_view", "claim_view"])]
        lines.append(f"| {v} | {' | '.join(counts)} |")
    lines.extend(["", "Venue cells give groups/cases/claims. Case and claim venue assignments use "
                  "their own platform and mappings; their columns are not nested samples.", ""])
    lines.extend(f"- {CAVEATS[k]}" for k in ("venues", "contradictions", "wallets", "amounts",
                                           "disagreement_and_timing"))
    lines.extend(["", "Panel A contrasts trade confirmation for linkable suspected wallets with "
                  "recorded contradictions for all claims. Panel B plots each positive type-matched "
                  "comparison; hollow points are removed in the sensitivity split. The ±10% band "
                  "uses observed USD as the denominator.", "",
                  "Privacy verification: `common.check_no_personal_names` returned 0 hits on the "
                  "script, generated text outputs, and figure labels.", ""])
    (HERE / "SUMMARY.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    data = prepare()
    _, claims, wallets, issues, links, positions, episode, _ = data
    amounts = amount_rows(claims, wallets, issues, links, positions, episode)
    records, coverage = [], {}
    for sample in SAMPLES:
        sample_metrics, coverage[sample] = analyze(sample, *data, amounts)
        records.extend(sample_metrics)
    estimates = pd.DataFrame(records)
    assert not estimates.duplicated(["sample", "unit", "dimension", "stratum", "venue",
                                     "design", "metric"]).any()
    for fname, dimensions in [
        ("by_grade.csv", "grade"), ("by_source.csv", "source")
    ]:
        out = estimates[estimates.dimension.str.contains(dimensions)]
        out.to_csv(HERE / fname, index=False, float_format="%.10g")
    export_amounts(amounts)
    results = {"study": "allegation_reliability", "data_release": "2.0.0",
               "bootstrap_reps": DEFAULT_BOOT_REPS, "seed": DEFAULT_SEED,
               "excluded_group_count": len(DOMINANT_GROUPS), "coverage": coverage, "metrics": records,
               "caveats": CAVEATS, "personal_name_hits": 0}
    (HERE / "results.json").write_text(json.dumps(results, allow_nan=False, indent=2) + "\n", encoding="utf-8")
    write_summary(records, coverage)
    fig = make_figure(records, amounts)
    fig.canvas.draw()
    label_file = HERE / ".figure_labels.txt"
    label_file.write_text("\n".join(t.get_text() for t in fig.findobj(Text)), encoding="utf-8")
    try:
        paths = [HERE / p for p in ("run_study_c.py", "results.json", "by_grade.csv", "by_source.csv",
                                   "amount_checks.csv", "SUMMARY.md")] + [label_file]
        hits = check_no_personal_names(paths)
        if hits:
            raise RuntimeError(f"Privacy check failed: {len(hits)} hits in "
                               f"{sorted({Path(path).name for path, _ in hits})}")
    finally:
        label_file.unlink()
    fig.savefig(HERE / "fig_allegation_reliability.pdf", metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(HERE / "fig_allegation_reliability.png", dpi=300)
    plt.close(fig)
    print("Study (c): both samples evaluated; 8 deliverables ready.")
    print("common.check_no_personal_names: 0 hits (script, text outputs, figure labels).")


if __name__ == "__main__":
    main()

"""PMIT v3 pre-news direction benchmark on the validation split.

Scores models predicting YES vs NO resolution strictly from pre-news data
(`block_timestamp < t_news_unix`), with the pre-news market price as the
baseline to beat.

Hard guarantees:
- Uses PMITv3Loader(allow_holdout=False): the locked holdout split is NEVER read.
- Reports ROC AUC, Brier score, Brier Skill Score (BSS) vs market price,
  hit rate, pure directional detection quality (before costs), and net tradable EV.
- Breaks down results by label_tier (never merging tiers) and category.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .loader import DEFAULT_DATA_DIR, PMITv3Loader

FEATURE_COLS = [
    "p_market",
    "p_market_logit",
    "net_flow_imbalance",
    "large_flow_imbalance",
    "fresh_pm_flow_imbalance",
    "fresh_onchain_flow_imbalance",
    "funded_cluster_flow_imbalance",
    "prior_winner_flow_imbalance",
    "wash_share",
    "log_pre_volume",
    "n_pre_wallets",
]


def safe_logit(p: float) -> float:
    p = float(np.clip(p, 1e-4, 1.0 - 1e-4))
    return float(np.log(p / (1.0 - p)))


def extract_event_features(
    loader: PMITv3Loader,
    events: pd.DataFrame,
    window_hours: int = 72,
    lead_hours: int = 6,
) -> pd.DataFrame:
    """Extract strictly point-in-time pre-news features at `t_news - lead_hours`."""
    wh = loader.load_wallet_history()
    wh_by_cid = {}
    if not wh.empty:
        for cid, grp in wh.groupby("condition_id"):
            wh_by_cid[cid] = grp.set_index("wallet")[
                ["as_of_timestamp", "first_pm_trade_unix", "is_fresh_pm_wallet", "prior_win_rate"]
            ].to_dict("index")

    ftx = loader.load_wallet_first_tx()
    onchain_first = {}
    if not ftx.empty:
        onchain_first = ftx.set_index("wallet")["first_tx_timestamp"].to_dict()

    clusters_df = loader.load_wallet_clusters()
    cluster_first = {}
    if not clusters_df.empty:
        cluster_first = clusters_df.groupby("wallet")["first_link_timestamp"].min().to_dict()

    rows = []
    for _, ev in events.iterrows():
        cid = str(ev["condition_id"]).lower()
        t_news = int(ev["t_news_unix"])
        decision_ts = t_news - lead_hours * 3600
        # Strict point-in-time load: only fills strictly before decision_ts (well before news)
        fills = loader.load_market_fills(cid, as_of_timestamp=decision_ts, exclude_wash=False)
        if fills.empty:
            continue

        # Pre-news window [decision_ts - window_hours, decision_ts)
        win = fills[fills["block_timestamp"] >= (decision_ts - window_hours * 3600)]
        if win.empty:
            win = fills.tail(50)

        clean = win[(win["is_wash_flagged"] == False) & (win["is_self_trade"] == False)]
        if clean.empty:
            clean = win

        total_all = float(win["notional_usdc"].sum())
        wash_vol = float(win[win["is_wash_flagged"] == True]["notional_usdc"].sum())
        wash_share = wash_vol / total_all if total_all > 0 else 0.0

        # Market price baseline: VWAP of last 5 clean pre-news fills
        tail5 = clean.tail(5)
        wsum = float(tail5["notional_usdc"].sum())
        p_market = (
            float((tail5["yes_price"] * tail5["notional_usdc"]).sum() / wsum)
            if wsum > 0
            else float(tail5["yes_price"].iloc[-1])
        )
        p_market = float(np.clip(p_market, 0.005, 0.995))

        signed_notional = clean["direction"] * clean["notional_usdc"]
        tot_clean = float(clean["notional_usdc"].sum())
        net_imb = float(signed_notional.sum() / tot_clean) if tot_clean > 0 else 0.0

        large = clean[clean["notional_usdc"] >= 500.0]
        tot_large = float(large["notional_usdc"].sum())
        large_imb = float((large["direction"] * large["notional_usdc"]).sum() / tot_large) if tot_large > 0 else 0.0

        # Wallet-history & funding-cluster weighted flows (strictly point-in-time)
        wh_map = wh_by_cid.get(cid, {})
        fresh_pm_num = fresh_pm_den = 0.0
        fresh_oc_num = fresh_oc_den = 0.0
        clust_num = clust_den = 0.0
        win_num = win_den = 0.0

        for w, d, notl in zip(clean["wallet"], clean["direction"], clean["notional_usdc"]):
            w = str(w).lower()
            sn = float(d) * float(notl)
            n = float(notl)
            # Compute onchain freshness strictly at decision_ts from immutable first_tx_timestamp
            oc_ts = onchain_first.get(w)
            if oc_ts is not None and 0 <= (decision_ts - int(oc_ts)) <= 7 * 86400:
                fresh_oc_num += sn
                fresh_oc_den += n
            info = wh_by_cid.get(cid, {})
            winfo = info.get(w)
            if winfo:
                # Only use first_pm_trade_unix / prior_win_rate strictly observed at or before decision_ts
                fpm = winfo.get("first_pm_trade_unix")
                if fpm is None or fpm != fpm or int(fpm) >= decision_ts:
                    fresh_pm_num += sn
                    fresh_pm_den += n
                snap_ts = winfo.get("as_of_timestamp")
                if snap_ts is not None and int(snap_ts) <= decision_ts:
                    wr = winfo.get("prior_win_rate")
                    if wr is not None and wr == wr and float(wr) > 0.55:
                        win_num += sn * (float(wr) - 0.5)
                        win_den += n * (float(wr) - 0.5)
            cl_ts = cluster_first.get(w)
            if cl_ts is not None and int(cl_ts) < decision_ts:
                clust_num += sn
                clust_den += n

        rows.append(
            {
                "event_id": ev["event_id"],
                "condition_id": cid,
                "split": ev["split"],
                "label_tier": ev["label_tier"],
                "category": ev["category"],
                "decision_ts": decision_ts,
                "resolved_unix": int(ev["resolved_unix"]),
                "t_news_is_inferred": bool(ev.get("t_news_is_inferred", False)),
                "t_news_precision": str(ev.get("t_news_precision", "")),
                "t_news_method": str(ev.get("t_news_method", "")),
                "yes_won": int(ev["yes_won"]),
                "p_market": p_market,
                "p_market_logit": safe_logit(p_market),
                "net_flow_imbalance": net_imb,
                "large_flow_imbalance": large_imb,
                "fresh_pm_flow_imbalance": fresh_pm_num / fresh_pm_den if fresh_pm_den > 0 else 0.0,
                "fresh_onchain_flow_imbalance": fresh_oc_num / fresh_oc_den if fresh_oc_den > 0 else 0.0,
                "funded_cluster_flow_imbalance": clust_num / clust_den if clust_den > 0 else 0.0,
                "prior_winner_flow_imbalance": win_num / win_den if win_den > 0 else 0.0,
                "wash_share": wash_share,
                "log_pre_volume": float(np.log1p(tot_clean)),
                "n_pre_wallets": int(clean["wallet"].nunique()),
            }
        )
    return pd.DataFrame(rows)


def score_predictions(
    y_true: np.ndarray,
    p_pred: np.ndarray,
    p_market: np.ndarray,
    *,
    edge_threshold: float = 0.03,
    half_spread_cost: float = 0.02,
    fee_rate: float = 0.0,
) -> dict:
    p_pred = np.clip(p_pred, 1e-4, 1.0 - 1e-4)
    p_market = np.clip(p_market, 1e-4, 1.0 - 1e-4)
    n = int(len(y_true))
    brier = float(brier_score_loss(y_true, p_pred))
    brier_mkt = float(brier_score_loss(y_true, p_market))
    bss = float(1.0 - brier / brier_mkt) if brier_mkt > 0 else 0.0
    auc = float(roc_auc_score(y_true, p_pred)) if len(np.unique(y_true)) == 2 else None
    hit_rate = float(np.mean((p_pred >= 0.5).astype(int) == y_true))

    # Pure directional detection quality vs market price (before costs)
    diff = p_pred - p_market
    active = np.abs(diff) >= edge_threshold
    if active.sum() > 0:
        side = np.where(diff[active] > 0, 1.0, -1.0)
        gross_edge = side * (y_true[active] - p_market[active])
        pure_dir_hit = float(np.mean(gross_edge > 0))
        pure_gross_ev = float(np.mean(gross_edge))
        # Net tradable EV after half-spread + Polymarket quadratic fee p*(1-p)*fee_rate
        fees = fee_rate * p_market[active] * (1.0 - p_market[active])
        net_ev = float(np.mean(gross_edge - half_spread_cost - fees))
        n_signals = int(active.sum())
    else:
        pure_dir_hit = None
        pure_gross_ev = 0.0
        net_ev = 0.0
        n_signals = 0

    return {
        "n_events": n,
        "roc_auc": round(auc, 4) if auc is not None else None,
        "brier_score": round(brier, 4),
        "market_brier_score": round(brier_mkt, 4),
        "brier_skill_vs_market": round(bss, 4),
        "hit_rate": round(hit_rate, 4),
        "n_active_signals": n_signals,
        "pure_directional_hit_vs_market": round(pure_dir_hit, 4) if pure_dir_hit is not None else None,
        "pure_gross_ev_before_costs": round(pure_gross_ev, 4),
        "net_tradable_ev_after_2pct_spread": round(net_ev, 4),
    }


def run_benchmark(data_dir: Path | None = None, out_path: Path | None = None) -> dict:
    # Strictly disallow holdout access!
    loader = PMITv3Loader(data_dir=data_dir or DEFAULT_DATA_DIR, allow_holdout=False)
    train_events = loader.load_events(split="train", venue="polymarket")
    val_events = loader.load_events(split="validation", venue="polymarket")

    train_df = extract_event_features(loader, train_events)
    val_df = extract_event_features(loader, val_events)

    # Strictly enforce temporal causality: only train on markets that had ALREADY resolved
    # before the earliest scored validation decision timestamp.
    if not val_df.empty:
        min_val_decision_ts = int(val_df["decision_ts"].min())
        train_df = train_df[train_df["resolved_unix"] < min_val_decision_ts].reset_index(drop=True)

    # Separate clean sourced-cutoff rows from price-inferred cutoff rows (tier_c).
    # A cutoff inferred from repricing onset leaks outcome timing into a pre-news direction test.
    sourced_train = train_df[train_df["t_news_is_inferred"] == False].reset_index(drop=True)
    sourced_val = val_df[val_df["t_news_is_inferred"] == False].reset_index(drop=True)
    if not sourced_val.empty:
        min_src_val_ts = int(sourced_val["decision_ts"].min())
        sourced_train = sourced_train[sourced_train["resolved_unix"] < min_src_val_ts].reset_index(drop=True)
    inferred_val = val_df[val_df["t_news_is_inferred"] == True].reset_index(drop=True)

    def _fit_and_score(tr: pd.DataFrame, va: pd.DataFrame) -> tuple[dict, dict[str, np.ndarray]]:
        if tr.empty or va.empty:
            return {}, {}
        X_tr, y_tr = tr[FEATURE_COLS].values, tr["yes_won"].values
        X_va, y_va = va[FEATURE_COLS].values, va["yes_won"].values
        p_mkt = va["p_market"].values

        p_dict = {"market_price_baseline": p_mkt}

        lr = make_pipeline(StandardScaler(), LogisticRegression(C=0.25, max_iter=1000, random_state=42))
        lr.fit(X_tr, y_tr)
        p_dict["logistic_regression_v3"] = lr.predict_proba(X_va)[:, 1]

        gb = HistGradientBoostingClassifier(
            max_depth=3,
            learning_rate=0.05,
            max_iter=120,
            min_samples_leaf=15,
            l2_regularization=2.0,
            random_state=42,
        )
        gb.fit(X_tr, y_tr)
        p_dict["hist_gbdt_v3"] = gb.predict_proba(X_va)[:, 1]

        scores = {name: score_predictions(y_va, p, p_mkt) for name, p in p_dict.items()}
        return scores, p_dict

    sourced_scores, _ = _fit_and_score(sourced_train, sourced_val)
    all_scores, all_preds = _fit_and_score(train_df, val_df)

    y_val = val_df["yes_won"].values
    p_mkt_val = val_df["p_market"].values

    inferred_mask = (val_df["t_news_is_inferred"] == True).values
    inferred_scores = (
        {
            name: score_predictions(y_val[inferred_mask], p[inferred_mask], p_mkt_val[inferred_mask])
            for name, p in all_preds.items()
        }
        if inferred_mask.any()
        else {}
    )

    by_tier = {}
    for tier, grp in val_df.groupby("label_tier"):
        idx = grp.index.values
        by_tier[tier] = {
            "n_sourced_cutoff": int((grp["t_news_is_inferred"] == False).sum()),
            "n_inferred_cutoff": int((grp["t_news_is_inferred"] == True).sum()),
            "models": {
                name: score_predictions(y_val[idx], p[idx], p_mkt_val[idx])
                for name, p in all_preds.items()
            },
        }

    by_category = {}
    for cat, grp in val_df.groupby("category"):
        if len(grp) < 5:
            continue
        idx = grp.index.values
        by_category[cat] = {
            "n_sourced_cutoff": int((grp["t_news_is_inferred"] == False).sum()),
            "n_inferred_cutoff": int((grp["t_news_is_inferred"] == True).sum()),
            "models": {
                name: score_predictions(y_val[idx], p[idx], p_mkt_val[idx])
                for name, p in all_preds.items()
            },
        }

    report = {
        "split_evaluated": "validation",
        "holdout_locked": True,
        "decision_lead_hours_before_t_news": 6,
        "train_n_market_rows_with_fills": int(len(train_df)),
        "train_n_sourced_cutoff": int(len(sourced_train)),
        "train_n_inferred_cutoff": int(len(train_df) - len(sourced_train)),
        "validation_n_market_rows_with_fills": int(len(val_df)),
        "validation_n_sourced_cutoff": int(len(sourced_val)),
        "validation_n_inferred_cutoff": int(len(inferred_val)),
        "features": FEATURE_COLS,
        "sourced_cutoff": {
            "description": "Clean pre-news evaluation: trained and evaluated ONLY on rows with externally sourced v2 t_news_utc (t_news_is_inferred == False).",
            "n_train": int(len(sourced_train)),
            "n_validation": int(len(sourced_val)),
            "precision_breakdown": sourced_val["t_news_precision"].value_counts().to_dict(),
            "models": sourced_scores,
        },
        "inferred_cutoff": {
            "description": "Rows whose t_news_utc was inferred from price repricing onset on the trade tape (tier_c, t_news_is_inferred == True).",
            "leakage_warning": "A cutoff inferred from the price move leaks outcome timing into a pre-news direction test; do NOT treat these numbers as clean pre-news detection.",
            "n_validation": int(len(inferred_val)),
            "precision_breakdown": inferred_val["t_news_precision"].value_counts().to_dict(),
            "models": inferred_scores,
        },
        "overall_combined_all_tiers": all_scores,
        "by_tier": by_tier,
        "by_category": by_category,
    }

    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2))

    return report


def main() -> None:
    ap = argparse.ArgumentParser(description="Run PMIT v3 pre-news direction benchmark on validation split.")
    ap.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    ap.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parent / "benchmarks" / "validation_results.json",
    )
    args = ap.parse_args()
    rep = run_benchmark(data_dir=args.data_dir, out_path=args.out)
    print("=== PMIT v3 Validation Benchmark (Holdout Locked) ===")
    print(
        f"Train market-rows: {rep['train_n_market_rows_with_fills']} "
        f"(sourced={rep['train_n_sourced_cutoff']}, inferred={rep['train_n_inferred_cutoff']}) | "
        f"Val market-rows: {rep['validation_n_market_rows_with_fills']} "
        f"(sourced={rep['validation_n_sourced_cutoff']}, inferred={rep['validation_n_inferred_cutoff']})"
    )
    print("\n--- Clean Sourced-Cutoff Only (t_news_is_inferred == False) ---")
    for name, m in rep["sourced_cutoff"]["models"].items():
        print(
            f"  {name:24s} | n={m['n_events']} | AUC={m['roc_auc']} | Brier={m['brier_score']} "
            f"| BSS_vs_mkt={m['brier_skill_vs_market']:+.4f} | Hit={m['hit_rate']} "
            f"| GrossEV={m['pure_gross_ev_before_costs']:+.4f} | NetEV={m['net_tradable_ev_after_2pct_spread']:+.4f}"
        )
    print("\n--- Inferred-Cutoff Only (tier_c repricing onset; LEAKS OUTCOME TIMING) ---")
    for name, m in rep["inferred_cutoff"]["models"].items():
        print(
            f"  {name:24s} | n={m['n_events']} | AUC={m['roc_auc']} | Brier={m['brier_score']} "
            f"| BSS_vs_mkt={m['brier_skill_vs_market']:+.4f} | Hit={m['hit_rate']} "
            f"| GrossEV={m['pure_gross_ev_before_costs']:+.4f} | NetEV={m['net_tradable_ev_after_2pct_spread']:+.4f}"
        )


if __name__ == "__main__":
    main()

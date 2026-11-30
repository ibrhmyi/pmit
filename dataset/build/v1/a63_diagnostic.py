"""A63 (a) diagnostic, no rule change: for each alleged precise episode, its prior net-long markets (the history behind
prior_net_long_win_rate), the share that are PMITC case markets (any case; a case of the same A37 group), and how many are the wallet's
own alleged positions (A35) in another case. Reads the released episodes (v1.4.0 definition), the tape pass P layer and the catalog.
Writes logs/a63_prior_wr_diagnostic.json. Usage: python3 build/v1/a63_diagnostic.py <hf_pass_work_dir> [episodes.parquet] [markets.csv]"""
import json, os, sys
import duckdb, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__)); from alleged import alleged_positions  # noqa

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
WORK = sys.argv[1]; EP = sys.argv[2] if len(sys.argv) > 2 else os.path.join(D, "release", "data", "episodes.parquet")
OUT0 = os.path.join(D, "out")
MK = sys.argv[3] if len(sys.argv) > 3 else os.path.join(D, "data", "markets.csv")  # v1.4.0 markets (the cuts the released episodes used)
mk = pd.read_csv(MK, dtype=str, keep_default_na=False); mk["condition_id"] = mk.condition_id.str.lower()
spl = pd.read_csv(os.path.join(D, "release", "benchmarks", "splits.csv")).set_index("case_id").group_id
e = pd.read_parquet(EP)
e = e[(e.role == "suspected") & e.is_alleged_position & (e.t_news_version == "precise") & (e.control_design == "standard")].copy()
cut = {(a, b): v for a, b, v in zip(mk.case_id, mk.condition_id, mk.t_news_market_utc)}
e["t_cut"] = [pd.Timestamp(cut[(a, b.lower())]).timestamp() for a, b in zip(e.case_id, e.condition_id)]
e["first_buy_ts"] = (e.t_cut - e.hours_first_buy_to_tnews * 3600).round().astype("int64")
c = duckdb.connect(); c.sql(f"SET memory_limit='6GB'; SET enable_progress_bar=false; SET temp_directory='{WORK}/tmp_a63'")
c.register("e_df", e[["episode_id", "wallet", "condition_id", "first_buy_ts"]].assign(condition_id=lambda d: d.condition_id.str.lower()))
pm = c.sql(f"""WITH p AS (SELECT wallet, condition_id, asset_id, min(first_ts) fts, sum(buy_shares) bs, sum(sell_shares) ss
                 FROM read_parquet('{WORK}/P/*.parquet') WHERE wallet IN (SELECT DISTINCT wallet FROM e_df) GROUP BY 1, 2, 3),
               r AS (SELECT asset_id, condition_id, min(outcome_label) ol, min(winning_outcome_label) wl, min(resolution_status) st
                     FROM '{OUT0}/hf_market_catalog.parquet' GROUP BY 1, 2)
          SELECT e.episode_id, p.condition_id, p.asset_id, r.ol outcome_label, (r.ol = r.wl)::INT win
          FROM e_df e JOIN p ON p.wallet = e.wallet AND p.fts < e.first_buy_ts AND p.condition_id <> e.condition_id
          LEFT JOIN r ON r.asset_id = p.asset_id AND r.condition_id = p.condition_id
          WHERE r.st = 'resolved' AND r.wl IS NOT NULL AND p.bs - p.ss > 1e-6""").df()
case_of = mk.groupby("condition_id").case_id.agg(lambda s: sorted(set(s))).to_dict()
alg = alleged_positions(D); alg_set = {(w, k, cid, sd.lower()) for w, k, cid, sd in zip(alg.wallet, alg.case_id, alg.condition_id, alg.side)}
rows = []
for r in e.itertuples():
    g = pm[pm.episode_id == r.episode_id]; grp = spl.get(r.case_id)
    in_case = np.array([x in case_of for x in g.condition_id], dtype=bool)
    same_grp = np.array([any(spl.get(k) == grp for k in case_of.get(x, [])) for x in g.condition_id], dtype=bool)
    own = [any((r.wallet, k, cid, str(ol).lower()) in alg_set for k in case_of.get(cid, []) if k != r.case_id) for cid, ol in zip(g.condition_id, g.outcome_label)]
    n = len(g); wr_all = g.win.mean() if n else np.nan; ex = g[~in_case]
    rows.append(dict(episode_id=r.episode_id, case_id=r.case_id, group_id=grp, label_standard=bool(r.label_standard), n_prior_net_long=n,
                     n_case_markets=int(in_case.sum()), n_same_group_case_markets=int(same_grp.sum()), n_own_alleged_other_case=int(sum(own)),
                     share_case=round(float(in_case.mean()), 4) if n else None, share_same_group=round(float(same_grp.mean()), 4) if n else None,
                     win_rate_recomputed=None if np.isnan(wr_all) else round(float(wr_all), 4),
                     win_rate_released=None if pd.isna(r.prior_net_long_win_rate) else round(float(r.prior_net_long_win_rate), 4),
                     win_rate_excl_case=round(float(ex.win.mean()), 4) if len(ex) else None, n_prior_net_long_excl_case=int(len(ex))))
R = pd.DataFrame(rows)
def summ(d):
    h = d[d.n_prior_net_long > 0]
    return dict(n_episodes=int(len(d)), n_with_history=int(len(h)), median_n_prior_net_long=float(h.n_prior_net_long.median()) if len(h) else None,
                total_prior_net_long=int(d.n_prior_net_long.sum()), total_case_markets=int(d.n_case_markets.sum()),
                pooled_share_case=round(float(d.n_case_markets.sum() / max(1, d.n_prior_net_long.sum())), 4),
                pooled_share_same_group=round(float(d.n_same_group_case_markets.sum() / max(1, d.n_prior_net_long.sum())), 4),
                mean_episode_share_case=round(float(h.share_case.mean()), 4) if len(h) else None,
                episodes_with_any_case_market=int((d.n_case_markets > 0).sum()), episodes_with_own_alleged_other_case=int((d.n_own_alleged_other_case > 0).sum()),
                total_own_alleged_other_case=int(d.n_own_alleged_other_case.sum()),
                mean_win_rate_released=round(float(d.win_rate_released.dropna().mean()), 4) if d.win_rate_released.notna().any() else None,
                mean_win_rate_excl_case=round(float(d.win_rate_excl_case.dropna().mean()), 4) if d.win_rate_excl_case.notna().any() else None,
                episodes_losing_all_history_when_case_excluded=int(((d.n_prior_net_long > 0) & (d.n_prior_net_long_excl_case == 0)).sum()))
mism = R[(R.win_rate_recomputed.fillna(-1) - R.win_rate_released.fillna(-1)).abs() > 1e-3]
out = dict(protocol="A63 (a), diagnostic only; precise cut, control_design standard (alleged rows are identical across designs), v1.4.0 episodes",
           note="first_buy_ts is recovered as t_cut - hours_first_buy_to_tnews*3600 (rounded); win_rate_recomputed is checked against the released feature",
           n_recompute_mismatch=int(len(mism)), recompute_mismatch_episodes=mism.episode_id.tolist(),
           overall=summ(R), label_standard=summ(R[R.label_standard]), by_group={g: summ(d) for g, d in R.groupby("group_id")},
           episodes=R.to_dict(orient="records"))
json.dump(out, open(os.path.join(D, "logs", "a63_prior_wr_diagnostic.json"), "w"), indent=1, default=lambda x: None if x != x else x)
print(json.dumps({k: out[k] for k in ["n_recompute_mismatch", "overall", "label_standard"]}, indent=1, default=str))
for g, v in out["by_group"].items(): print(g, v["n_episodes"], v["pooled_share_case"], v["pooled_share_same_group"], v["episodes_with_own_alleged_other_case"], v["mean_win_rate_released"], v["mean_win_rate_excl_case"])

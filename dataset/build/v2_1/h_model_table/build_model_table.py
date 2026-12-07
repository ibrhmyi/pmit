"""Model table (v2.1): every wallet's Polymarket fill legs in the claim markets and their twins/placebos, one row per
(case, market, leg), with the market's news cut. Features must use only rows with is_pre_cut = true.
Rerun after any cut change: python3 dataset/build/v2_1/h_model_table/build_model_table.py
Writes h_model_table/model_fills.parquet (git-ignored, ~2 GB), model_markets.csv and summary.json."""
import json, os
import duckdb, pandas as pd
D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
R = os.path.join(D, "release", "data"); OUT = os.path.dirname(os.path.abspath(__file__))
LATER = os.path.join(D, "build", "v2_1", "a_times", "round3", "study_a_fallback_moves.csv")
m = pd.read_parquet(f"{R}/markets.parquet")
def prec(r):
    if r.t_news_market_method == "scheduled_start": return "scheduled"
    if r.t_news_market_method in ("market_deadline", "verified_market_time"): return {"market_deadline": "deadline"}.get(r.t_news_market_method, "verified_market_time")
    pt = pd.to_datetime(r.t_news_precise_utc, utc=True, errors="coerce") if r.t_news_precise_utc else pd.NaT
    if pd.notna(pt) and pt != pd.to_datetime(r.t_news_market_utc, utc=True): return "a36_shared_cut"  # held by another case's cut
    return "day_start_fallback" if r.t_news_precise_precision in ("day_fallback", "", None) else r.t_news_precise_precision
cm = pd.DataFrame({"case_id": m.case_id, "condition": m.condition_id.str.lower(), "case_condition": m.condition_id.str.lower(),
    "market_set": "case", "cut_utc": pd.to_datetime(m.t_news_market_utc, utc=True), "cut_precision": m.apply(prec, axis=1),
    "cut_reliable": m.t_news_reliable.astype(str).str.lower() == "true"})
c = cm.drop_duplicates(["case_id", "condition"]).set_index(["case_id", "condition"])
def ref(t, k):
    p = pd.to_datetime(t.t_ref_precise_utc, utc=True); day = pd.to_datetime(t.t_ref_day_utc, utc=True)
    keys = list(zip(t.case_id, t.case_condition_id.str.lower()))
    return pd.DataFrame({"case_id": t.case_id.values, "condition": t[f"{k}_condition_id"].str.lower().values,
        "case_condition": t.case_condition_id.str.lower().values, "market_set": k, "cut_utc": p.fillna(day).values,
        "cut_precision": [c.cut_precision.get(kk, "day_start_fallback") if pd.notna(x) else "day_start_fallback" for kk, x in zip(keys, p)],
        "cut_reliable": [bool(c.cut_reliable.get(kk, False)) and pd.notna(x) for kk, x in zip(keys, p)]})
mk = pd.concat([cm, ref(pd.read_parquet(f"{R}/twin_markets.parquet"), "twin"), ref(pd.read_parquet(f"{R}/placebo_markets.parquet"), "placebo")])
mk = mk.drop_duplicates(["case_id", "condition", "market_set"]).reset_index(drop=True)
mk["cut_utc"] = pd.to_datetime(mk.cut_utc, utc=True)
for col in ["later_sourced_time_utc", "later_precision", "later_flag"]: mk[col] = None
if os.path.exists(LATER):  # A71 round 3 optional column: sourced time after the frozen day, never a cut (not A71)
    lt = pd.read_csv(LATER, dtype=str, keep_default_na=False)
    lt = lt[lt.later_flag != ""].assign(case_condition=lambda d: d.condition_id.str.lower())
    lt = lt.set_index(["case_id", "case_condition"])[["later_sourced_time_utc", "later_precision", "later_flag"]]
    j = mk.join(lt, on=["case_id", "case_condition"], rsuffix="_r")
    for col in lt.columns: mk[col] = j[f"{col}_r"].replace("", None).values
mk["later_sourced_time_utc"] = pd.to_datetime(mk.later_sourced_time_utc, utc=True)
mk.sort_values(["case_id", "market_set", "condition"]).to_csv(f"{OUT}/model_markets.csv", index=False)
w = pd.read_csv(f"{R}/wallets.csv", dtype=str, keep_default_na=False)
lb = w[w.label_broad.str.lower() == "true"][["wallet", "case_id"]].assign(wallet=lambda d: d.wallet.str.lower()).drop_duplicates()
con = duckdb.connect(); con.register("mk", mk); con.register("lb", lb)
con.sql(f"""copy (
 with f as (select distinct on (leg_id) fill_id, leg_id, lower(condition_id) condition, asset_id token, lower(wallet) wallet,
   wallet_side side, price_usdc price, shares size, usdc, ts_utc ts, source from '{R}/fills_part*.parquet' where market_set <> 'label_other')
 select f.fill_id, f.leg_id, f.condition, f.token, f.wallet, f.side, f.price, f.size, f.usdc, f.ts, f.source,
   mk.case_id, mk.market_set, mk.case_condition, mk.cut_utc, mk.cut_precision, mk.cut_reliable, f.ts < mk.cut_utc as is_pre_cut, f.source = 'data_api_v2' as post_tape_data_api,
   lb.wallet is not null as label_broad, mk.later_sourced_time_utc, mk.later_precision, mk.later_flag
 from f join mk on f.condition = mk.condition left join lb on lb.wallet = f.wallet and lb.case_id = mk.case_id
 order by mk.case_id, f.condition, f.ts, f.leg_id) to '{OUT}/model_fills.parquet' (format parquet, compression zstd)""")
q = lambda s: con.sql(s.replace("T", f"'{OUT}/model_fills.parquet'")).fetchall()
s = {"rows": q("select count(*) from T")[0][0], "wallets": q("select count(distinct wallet) from T")[0][0],
     "label_broad_wallets": q("select count(distinct wallet) from T where label_broad")[0][0],
     "rows_pre_cut": q("select count(*) from T where is_pre_cut")[0][0],
     "by_market_set": dict(q("select market_set, count(*) from T group by 1 order by 1")),
     "by_cut_precision": dict(q("select cut_precision, count(*) from T group by 1 order by 1")),
     "markets_by_set": mk.market_set.value_counts().to_dict(), "markets_by_cut_precision": mk.cut_precision.value_counts().to_dict()}
json.dump(s, open(f"{OUT}/summary.json", "w"), indent=1, default=str); print(json.dumps(s, default=str))

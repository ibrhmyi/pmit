"""A71/A72 (v2.1.0): applies the verified exact news times (build/v2_1/a_times/market_time_updates.csv) and verified cuts
(build/v2_1/b_cuts/cut_decisions.csv, status = verified) to data/markets.csv after build/v1/market_times.py, and A71 earlier-day
contradictions (a_times/contradictions_candidates.csv) to data/contradictions.csv (ids V21-CX###). Idempotent.
A72 rows that reuse an A71 time (a71_verification_id set) are applied once, from A71, and must agree with it.
A market that sits in several cases follows A36 afterwards (the case its claim_positions row names, else the earliest cut).
Writes build/v2_1/report/cut_changes_v21.csv (one row per changed case-market). Usage: python3 build/v2_1/apply_v21.py"""
import os
import pandas as pd

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
B = os.path.join(D, "build", "v2_1")
rd = lambda p: pd.read_csv(p, dtype=str, keep_default_na=False)
ts = lambda x: pd.Timestamp(x).tz_convert("UTC") if pd.Timestamp(x).tzinfo else pd.Timestamp(x, tz="UTC")
fmt = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")
COLS = ["t_news_precise_utc", "t_news_precise_precision", "t_news_precise_source", "t_news_precise_verified", "t_news_market_utc",
        "t_news_market_day_utc", "t_news_market_method", "t_news_reliable", "t_news_deadline_rule_utc", "t_news_verification_id"]

mk = rd(os.path.join(D, "data", "markets.csv"))
key = list(zip(mk.case_id, mk.condition_id.str.lower()))
idx = {k: i for i, k in enumerate(key)}
assert len(idx) == len(mk), "duplicate (case_id, condition_id) in markets.csv"
LOGC = COLS[4:] + ["t_news_market_source_case"]
before = mk[COLS + ["t_news_market_source_case"]].copy()

a = rd(os.path.join(B, "a_times", "market_time_updates.csv"))
for r in a.itertuples():
    i = idx[(r.case_id, r.condition_id.lower())]
    assert ts(r.t_news_market_day_utc) == ts(r.t_news_market_utc).floor("D"), r.condition_id  # A61
    for c in ["t_news_precise_utc", "t_news_precise_precision", "t_news_precise_source", "t_news_precise_verified", "t_news_market_utc",
              "t_news_market_day_utc", "t_news_market_method", "t_news_verification_id"]:
        mk.iat[i, mk.columns.get_loc(c)] = getattr(r, c)
    if r.t_news_market_method == "case_time" and r.t_news_precise_precision != "day_fallback":
        mk.iat[i, mk.columns.get_loc("t_news_reliable")] = "true"; mk.iat[i, mk.columns.get_loc("t_news_deadline_rule_utc")] = ""
a_keys = {(r.case_id, r.condition_id.lower()): r for r in a.itertuples()}

b = rd(os.path.join(B, "b_cuts", "cut_decisions.csv"))
b = b[b.status == "verified"]
for r in b.itertuples():
    k = (r.case_id, r.condition_id.lower()); i = idx[k]
    if r.a71_verification_id:
        assert k in a_keys and a_keys[k].t_news_verification_id == r.a71_verification_id, (k, "A72 row reuses an A71 time A71 does not apply")
        assert ts(a_keys[k].t_news_market_utc) == ts(r.cut_utc), (k, "A72 and A71 cuts disagree")
        continue
    t = ts(r.cut_utc)
    for c, v in [("t_news_market_utc", fmt(t)), ("t_news_market_day_utc", fmt(t.floor("D"))), ("t_news_market_method", "verified_market_time"),
                 ("t_news_reliable", "true"), ("t_news_deadline_rule_utc", ""), ("t_news_verification_id", r.verification_id)]:
        mk.iat[i, mk.columns.get_loc(c)] = v

# A36: one cut per condition across cases
cp = rd(os.path.join(D, "data", "claim_positions.csv"))
named = cp.groupby(cp.condition_id.str.lower()).case_id.agg(lambda s: sorted(set(s))).to_dict()
mk["_cid"] = mk.condition_id.str.lower()
for cid, g in mk.groupby("_cid"):
    if g.t_news_market_utc.nunique() == 1 and g.t_news_market_day_utc.nunique() == 1:
        continue
    nm = [k for k in named.get(cid, []) if k in set(g.case_id)]
    src = g[g.case_id == nm[0]].iloc[0] if len(nm) == 1 else g.sort_values(["t_news_market_utc", "t_news_market_day_utc"]).iloc[0]
    for i in g.index:
        for c in ["t_news_market_utc", "t_news_market_day_utc", "t_news_market_method", "t_news_reliable", "t_news_deadline_rule_utc"]:
            mk.at[i, c] = src[c]
        mk.at[i, "t_news_market_source_case"] = src.case_id
mk = mk.drop(columns="_cid")
mk.to_csv(os.path.join(D, "data", "markets.csv"), index=False)

ch = [dict(case_id=mk.at[i, "case_id"], condition_id=mk.at[i, "condition_id"], **{f"old_{c}": before.at[i, c] for c in LOGC},
           **{f"new_{c}": mk.at[i, c] for c in LOGC}) for i in mk.index if not before.loc[i].equals(mk.loc[i, before.columns])]
os.makedirs(os.path.join(B, "report"), exist_ok=True)
pd.DataFrame(ch).to_csv(os.path.join(B, "report", "cut_changes_v21.csv"), index=False)

cx = rd(os.path.join(D, "data", "contradictions.csv"))
cc = rd(os.path.join(B, "a_times", "contradictions_candidates.csv")).drop_duplicates(["verification_id", "case_id"])
cx = cx[~cx.contradiction_id.str.startswith("V21-CX")]
cc = cc.sort_values(["verification_id", "case_id"]).reset_index(drop=True)
cc.insert(0, "contradiction_id", [f"V21-CX{n + 1:03d}" for n in range(len(cc))])
cx = pd.concat([cx, cc.drop(columns="verification_id")[cx.columns]], ignore_index=True)
cx.to_csv(os.path.join(D, "data", "contradictions.csv"), index=False)

print("changed case-markets", len(ch), "| unreliable", int((mk.t_news_reliable == "false").sum()), "in", mk[mk.t_news_reliable == "false"].case_id.nunique(),
      "cases | day_fallback", int((mk.t_news_precise_precision == "day_fallback").sum()), "| contradictions added", len(cc))

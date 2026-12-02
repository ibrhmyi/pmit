"""Note to A66 (Phase B): existing v1 (case, market) rows keep their v1 cuts. Run after build/v1/market_times.py: restores every cut
column of the v1 rows from the v1.5.1 markets table, gives a new (case, market) row of a market that v1 already has that market's
v1 cut (A36: one cut per market), and logs what market_times.py would have changed (logs/v2_cuts_kept_v1.csv).
Usage: python3 build/v2/keep_v1_cuts.py"""
import io, os, subprocess
import pandas as pd

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")); REPO = os.path.dirname(D)
CUT = ["t_news_market_utc", "t_news_market_day_utc", "t_news_market_method", "t_news_reliable", "t_news_deadline_rule_utc", "t_news_market_source_case", "t_news_verification_id"]
o = pd.read_csv(io.StringIO(subprocess.check_output(["git", "-C", REPO, "show", "68f654c:dataset/data/markets.csv"], text=True)), dtype=str, keep_default_na=False)
n = pd.read_csv(os.path.join(D, "data", "markets.csv"), dtype=str, keep_default_na=False)
n["k"] = list(zip(n.case_id, n.condition_id.str.lower())); o["k"] = list(zip(o.case_id, o.condition_id.str.lower()))
ov = o.set_index("k"); bycid = o.assign(c=o.condition_id.str.lower()).drop_duplicates("c").set_index("c")
log = []
for i, r in n.iterrows():
    src = ov.loc[[r.k]].iloc[0] if r.k in ov.index else (bycid.loc[r.k[1]] if r.k[1] in bycid.index else None)
    if src is None:
        continue
    for c in CUT:
        if c in n.columns and n.at[i, c] != src[c]:
            log.append(dict(case_id=r.case_id, condition_id=r.condition_id, column=c, market_times_value=n.at[i, c], kept_v1_value=src[c],
                            row="v1_row" if r.k in ov.index else "new_row_of_v1_market"))
            n.at[i, c] = src[c]
n.drop(columns="k").to_csv(os.path.join(D, "data", "markets.csv"), index=False)
L = pd.DataFrame(log, columns=["case_id", "condition_id", "column", "market_times_value", "kept_v1_value", "row"])
L.to_csv(os.path.join(D, "logs", "v2_cuts_kept_v1.csv"), index=False)
print("cells restored", len(L), L.groupby("row").size().to_dict(), "markets", L.condition_id.nunique())
# --- after build/v1/ref_times.py (python3 build/v2/keep_v1_cuts.py --refs): v1 placebo and twin rows keep their v1 values (their case cuts are
# unchanged; ref_times.py can re-round t_ref by one second); rows removed because their market is now a v2 case market stay removed.
import sys
if "--refs" in sys.argv:
    for f, k in [("placebo_markets", ["placebo_id", "case_id", "case_condition_id"]), ("twin_markets", ["twin_id", "case_id", "case_condition_id"])]:
        ov = pd.read_csv(io.StringIO(subprocess.check_output(["git", "-C", REPO, "show", f"68f654c:dataset/data/{f}.csv"], text=True)), dtype=str, keep_default_na=False)
        nv = pd.read_csv(os.path.join(D, "data", f"{f}.csv"), dtype=str, keep_default_na=False)
        key_o = ov[k].astype(str).agg("|".join, axis=1); key_n = nv[k].astype(str).agg("|".join, axis=1)
        src = dict(zip(key_o, ov.to_dict("records"))); nfix = 0
        for i, kk in zip(nv.index, key_n):
            if kk in src and kk.split("|")[0]:
                for c in ov.columns:
                    if nv.at[i, c] != src[kk][c]:
                        nv.at[i, c] = src[kk][c]; nfix += 1
        nv.to_csv(os.path.join(D, "data", f"{f}.csv"), index=False)
        print(f, "v1 cells restored", nfix)

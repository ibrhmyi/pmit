"""Phase B.2 headline: detection-learning yield of v2.0 over v1.5.1, recomputed from the release tables (v1.5.1 tables read from git at
68f654c; v2.0 tables from release/data and release/benchmarks/splits.csv). Writes logs/v2_yield.json.
  wallet-level positives  (wallet, case) pairs with label_strict / label_standard / label_broad; new = positive in v2.0 and not in v1.5.1
  alleged positions (A35)  distinct (case, market, wallet, side) with is_alleged_position, case markets, precise cut, by label set
                           (positions table: every pre-news position; episodes: the reliable alleged episodes the benchmarks use)
  independent groups (A37) connected case groups (shared market or Gamma event) holding at least one positive; new = groups with a
                           positive none of whose cases held a positive in v1.5.1
Usage: python3 build/v2/yield_report.py"""
import io, json, os, subprocess, tempfile
import duckdb, pandas as pd

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")); REPO = os.path.dirname(D); BASE = "68f654c"
NEW = os.path.join(D, "release", "data"); SETS = ["label_strict", "label_standard", "label_broad"]
tmp = tempfile.mkdtemp()


def old(path):
    p = os.path.join(tmp, path.replace("/", "_"))
    open(p, "wb").write(subprocess.check_output(["git", "-C", REPO, "show", f"{BASE}:dataset/{path}"]))
    return p


w1, w2 = pd.read_parquet(old("release/data/wallets.parquet")), pd.read_parquet(os.path.join(NEW, "wallets.parquet"))
e1, e2 = pd.read_parquet(old("release/data/episodes.parquet")), pd.read_parquet(os.path.join(NEW, "episodes.parquet"))
s1, s2 = pd.read_csv(old("release/benchmarks/splits.csv")), pd.read_csv(os.path.join(D, "release", "benchmarks", "splits.csv"))
out = {"base": "v1.5.1 (" + BASE + ")", "wallet_level": {}, "alleged_positions_episodes_precise_reliable": {}, "alleged_positions_positions_precise": {}, "groups": {}}
k = lambda w, s: set(zip(w[w[s]].wallet, w[w[s]].case_id))
for s in SETS:
    a, b = k(w1, s), k(w2, s)
    nb = sorted(b - a)
    out["wallet_level"][s] = dict(v1=len(a), v2=len(b), new=len(nb), lost=len(a - b), new_distinct_wallets=len({x for x, _ in nb} - {x for x, _ in a}),
                                  new_by_case=pd.Series([c for _, c in nb]).value_counts().to_dict() if nb else {}, lost_pairs=sorted(a - b))


def alleged_ep(e, s):
    x = e[(e.t_news_version == "precise") & (e.control_design == "standard") & e.t_news_reliable & (e.role == "suspected") & e.is_alleged_position & e[s]]
    return set(zip(x.case_id, x.condition_id, x.wallet, x.outcome_label))


for s in SETS:
    a, b = alleged_ep(e1, s), alleged_ep(e2, s)
    out["alleged_positions_episodes_precise_reliable"][s] = dict(v1=len(a), v2=len(b), new=len(b - a), lost=len(a - b),
                                                                 new_by_case=pd.Series([c for c, *_ in sorted(b - a)]).value_counts().to_dict() if b - a else {})
q = lambda p: duckdb.sql(f"""SELECT {', '.join(f'count(DISTINCT (case_id, condition_id, wallet, outcome_label)) FILTER (WHERE is_alleged_position AND {s})' for s in SETS)}
                              FROM read_parquet('{p}') WHERE market_set = 'case' AND t_news_version = 'precise'""").fetchall()[0]
p1 = old("release/data/positions.parquet") if False else None  # v1.5.1 positions is gitignored: v1 numbers from the v1.5.1 run log instead
r2 = q(os.path.join(NEW, "positions.parquet"))
out["alleged_positions_positions_precise"] = {s: dict(v2=int(v)) for s, v in zip(SETS, r2)}
for s in SETS:
    pos1 = set(w1[w1[s]].case_id); pos2 = set(w2[w2[s]].case_id)
    g1 = set(s1[s1.case_id.isin(pos1)].group_id)
    G2 = s2[s2.case_id.isin(pos2)].groupby("group_id").case_id.agg(lambda x: sorted(set(x)))
    new_g = [g for g, cs in G2.items() if not (set(cs) & pos1)]
    ev = s2[s2.case_id.isin(set(w2[w2.label_standard].case_id))].groupby("group_id").size()
    out["groups"][s] = dict(v1_groups_with_positive=len(g1), v2_groups_with_positive=len(G2), new_independent_groups=len(new_g), new_groups=new_g,
                            v2_groups=G2.to_dict())
std_w = w2[w2.label_standard].groupby("case_id").wallet.nunique()
grp = s2.set_index("case_id").group_id
out["groups"]["benchmark_folds_A37_ge3_label_standard"] = dict(
    v2=int((std_w.groupby(grp.reindex(std_w.index).values).sum() >= 3).sum()),
    v1=int((w1[w1.label_standard].groupby("case_id").wallet.nunique().pipe(lambda x: x.groupby(s1.set_index("case_id").group_id.reindex(x.index).values).sum()) >= 3).sum()))
json.dump(out, open(os.path.join(D, "logs", "v2_yield.json"), "w"), indent=1, default=str)
print(json.dumps({k_: ({s: {kk: vv for kk, vv in v.items() if kk in ("v1", "v2", "new", "lost", "new_distinct_wallets", "new_independent_groups", "v1_groups_with_positive", "v2_groups_with_positive")}
                        for s, v in x.items() if isinstance(v, dict)} if isinstance(x, dict) else x) for k_, x in out.items()}, indent=1, default=str))

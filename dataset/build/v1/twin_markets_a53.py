"""PROTOCOL A53 (note to A53): twins for the case markets that end after the Polymarket-v1 tape and have no catalog category. Category
from the committed Gamma tag map (data/gamma_tag_map.csv; broadest mapped tag, ties by label), matching as A22/A38/A46 (same category and
question type, volume decile on the A14 catalog edges with Gamma volume, duration band, resolution year, the same relaxation ladder, never
a placebo type or the same subject), seed 192, each twin used once (existing twins excluded), ids continue after the existing ones.
Rewrites only the in-scope rows of data/twin_markets.csv (relaxation = not_matched_no_category) and adds category_source.
Usage: python3 build/v1/twin_markets_a53.py"""
import json, os, re, sys
import duckdb, numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from a53_pool import load, D, ts  # noqa
from question_type import qtype, PLACEBO_TYPES  # noqa

SEED = 192
BANDS = [(0, 1, "<1d"), (1, 7, "1-7d"), (7, 30, "7-30d"), (30, 90, "30-90d"), (90, 365, "90-365d"), (365, 1e9, ">365d")]
BN = [b[2] for b in BANDS]
band = lambda d: None if pd.isna(d) else next((n for lo, hi, n in BANDS if lo <= d < hi), BN[0] if d < 0 else None)
cat = duckdb.sql(f"""SELECT lower(condition_id) c, count(*) n_tok, any_value(winning_outcome_label) o, any_value(resolution_status) st, sum(usdc_volume) v
                     FROM '{D}/out/hf_market_catalog.parquet' GROUP BY 1""").df()
res2 = cat[(cat.st == "resolved") & cat.o.notna() & (cat.n_tok == 2)]
edges = np.quantile(res2.v, np.linspace(0, 1, 11)[1:-1])  # A14 deciles, as twin_markets.py
dec = lambda v: int(np.searchsorted(edges, v, side="right")) + 1
M = pd.read_csv(os.path.join(D, "data", "gamma_tag_map.csv"), keep_default_na=False)
MAP = {r.tag_label: (r.category, int(r.catalog_markets)) for r in M.itertuples()}


def category(tags):
    m = [MAP[t] for t in tags if t in MAP and MAP[t][0] != "unmapped"]
    return min(m, key=lambda x: (-x[1], x[0]))[0] if m else None  # broadest; ties by label


cs, c = load(sys.argv[1] if len(sys.argv) > 1 else "/tmp")
unseen = ({t for ts_ in cs.tags for t in ts_} | {r[0] for r in c.sql("SELECT DISTINCT unnest(CAST(json(tags) AS VARCHAR[])) FROM pool").fetchall()}) - set(MAP)
assert not unseen, f"tags missing from the committed map: {sorted(unseen)[:10]}"
cs["category"] = cs.tags.map(category)
cs["created"] = ts(cs.created_utc)
cs["d"] = cs.volume_gamma_num.map(lambda v: dec(v) if pd.notna(v) and v > 0 else None)
cs["b"] = [band((e - cr).total_seconds() / 86400) or BN[0] if pd.notna(e) and pd.notna(cr) else None for e, cr in zip(cs.end, cs.created)]
cs["y"] = cs.end.dt.year
# narrow the pool in DuckDB to markets that could enter any ladder step of some in-scope case row (category, decile, band, year), then Python
c.register("MAPT", M[M.category != "unmapped"][["tag_label", "category", "catalog_markets"]])
c.register("CC", cs[cs.category.notna() & cs.d.notna()][["category", "d", "b", "y"]].assign(bi=lambda x: x.b.map(BN.index)).drop_duplicates())
c.register("BT", pd.DataFrame(dict(b=BN, bi=range(len(BN)), lo=[x[0] for x in BANDS], hi=[x[1] for x in BANDS])))
c.register("ED", pd.DataFrame(dict(e=edges)))
P = c.sql("""WITH t AS (SELECT p.condition_id, unnest(CAST(json(p.tags) AS VARCHAR[])) tag FROM pool p),
       cat AS (SELECT t.condition_id, first(m.category ORDER BY m.catalog_markets DESC, m.category ASC) category FROM t JOIN MAPT m ON m.tag_label = t.tag GROUP BY 1),
       q AS (SELECT p.*, cat.category, (SELECT count(*) FROM ED WHERE e <= p.volume) + 1 volume_decile,
                    date_diff('second', p.created_ts, p.end_ts) / 86400.0 dur, year(p.end_ts) yr FROM pool p JOIN cat USING (condition_id) WHERE p.volume > 0),
       q2 AS (SELECT q.*, BT.b duration_band, BT.bi FROM q JOIN BT ON q.dur >= BT.lo AND q.dur < BT.hi)
  SELECT DISTINCT q2.* EXCLUDE (bi) FROM q2 JOIN CC ON CC.category = q2.category
   AND ((abs(q2.volume_decile - CC.d) <= 1 AND abs(q2.bi - CC.bi) <= 1 AND abs(q2.yr - CC.y) <= 1) OR (q2.volume_decile = CC.d AND q2.duration_band = CC.b))""").df()
P["end"], P["created_g"], P["year"] = P.end_ts, P.created_ts, P.yr
P["tags"] = P.tags.map(json.loads)
P["category"] = P.tags.map(category)  # same rule in Python (check below)
P["qt"] = P.question.fillna("").map(qtype)
P = P[~P.qt.isin(PLACEBO_TYPES)].copy()
print("narrowed pool", len(P), P.category.value_counts().head(8).to_dict(), flush=True)
P["slug_words"] = P.slug.fillna("").str.lower().str.split("-").map(set)
P["outs"] = P.outcomes.map(json.loads); P["prices"] = P.outcome_prices.map(json.loads)
P["winner"] = [o[[float(x) for x in pr].index(1.0)] for o, pr in zip(P.outs, P.prices)]
P["toks"] = P.clob_token_ids.map(lambda x: ";".join(json.loads(x)) if isinstance(x, str) else "")
MONTHS = set("january february march april may june july august september october november december will".split())
subject = lambda q: {w.lower() for w in re.findall(r"(?<!^)(?<![.?!] )\b[A-Z][A-Za-z.'’]{2,}", q or "")} - MONTHS
T = pd.read_csv(os.path.join(D, "data", "twin_markets.csv"), dtype=str, keep_default_na=False)
if "category_source" not in T.columns:
    T["category_source"] = np.where(T.category_refined != "", "polymarket_v1", "")
used = set(T.twin_condition_id) - {""}
n = max(int(x[2:]) for x in T.twin_id if x)
cs = cs.sort_values(["case_id", "condition_id"]).reset_index(drop=True)
rng = np.random.default_rng(SEED); out = []
for r in cs.itertuples():
    base = dict(case_id=r.case_id, case_condition_id=r.condition_id)
    catg = r.category
    vol = r.volume_gamma_num
    if catg is None:
        out.append(dict(base, relaxation="not_matched_no_mapped_tag_A53", category_source="gamma_tag_map_A53")); continue
    if pd.isna(vol) or vol <= 0 or pd.isna(r.created) or pd.isna(r.end):
        out.append(dict(base, relaxation="not_matched_zero_volume_or_dates", category_refined=catg, category_source="gamma_tag_map_A53")); continue
    d = dec(vol); qt = qtype(r.question); subj = subject(r.question)
    b = band((r.end - r.created).total_seconds() / 86400) or BN[0]; bi = BN.index(b); y = r.end.year
    adj = [BN[j] for j in (bi - 1, bi, bi + 1) if 0 <= j < len(BN)]
    av = P[(P.category == catg) & (P.qt == qt) & ~P.condition_id.isin(used)]
    if subj and len(av):
        av = av[~av.slug_words.map(lambda w: bool(w & subj)).astype(bool).values]
    steps = [("exact", av[(av.volume_decile == d) & (av.duration_band == b) & (av.year == y)]),
             ("year_pm1", av[(av.volume_decile == d) & (av.duration_band == b) & ((av.year - y).abs() <= 1)]),
             ("adjacent_band_year_pm1", av[(av.volume_decile == d) & av.duration_band.isin(adj) & ((av.year - y).abs() <= 1)]),
             ("adjacent_decile_year_pm1", av[((av.volume_decile - d).abs() <= 1) & av.duration_band.isin(adj) & ((av.year - y).abs() <= 1)]),
             ("any_year", av[(av.volume_decile == d) & (av.duration_band == b)])]
    name, q = next(((nm, q) for nm, q in steps if len(q) >= 5), steps[-1])
    q = q.sort_values("condition_id")
    if not len(q):
        out.append(dict(base, relaxation="not_matched_none_available", category_refined=catg, question_type=qt, category_source="gamma_tag_map_A53")); continue
    pick = q.iloc[np.sort(rng.choice(len(q), min(5, len(q)), replace=False))]
    span = (r.end - r.created).total_seconds()
    for p in pick.itertuples():
        used.add(p.condition_id); n += 1
        row = dict(base, twin_id=f"TW{n:05d}", twin_condition_id=p.condition_id, category_refined=catg, question_type=qt, twin_slug=p.slug,
                   twin_token_ids=p.toks, twin_outcomes=";".join(p.outs), twin_outcome=p.winner, twin_opens_utc=p.created_g, twin_end_utc=p.end,
                   twin_volume_usdc=round(p.volume, 2), volume_decile=d, duration_band=b, resolution_year=y, twin_duration_band=p.duration_band,
                   twin_year=p.year, relaxation=name, n_eligible=len(q), category_source="gamma_tag_map_A53")
        for v, col in [("day", "t_news_utc"), ("precise", "t_news_precise_utc")]:  # replaced by the per-market cut in ref_times.py (A25)
            t = ts(pd.Series([getattr(r, col)]))[0]
            f = min(1.0, max(0.0, (t - r.created).total_seconds() / span)) if span > 0 else 1.0
            row[f"case_tnews_fraction_{v}"] = round(f, 6); row[f"t_ref_{v}_utc"] = p.created_g + (p.end - p.created_g) * f
        out.append(row)
N = pd.DataFrame(out)
for col in [x for x in N.columns if x.endswith("_utc")]:
    N[col] = pd.to_datetime(N[col], utc=True).dt.strftime("%Y-%m-%dT%H:%M:%SZ")
key = set(zip(cs.case_id, cs.condition_id))
keep = T[~((T.relaxation == "not_matched_no_category").values & np.array([(a, b) in key for a, b in zip(T.case_id, T.case_condition_id)]))]
T2 = pd.concat([keep, N.astype(str).replace({"nan": "", "None": "", "NaT": ""})], ignore_index=True)[list(T.columns)].fillna("")
T2.to_csv(os.path.join(D, "data", "twin_markets.csv"), index=False)
m = N[N.twin_id.notna()] if "twin_id" in N else N.iloc[0:0]
print("in-scope rows", len(cs), "case markets matched", m.case_condition_id.nunique(), "twins", len(m), N.relaxation.value_counts().to_dict())
print("by case", m.groupby("case_id").case_condition_id.nunique().to_dict(), "categories", m.category_refined.value_counts().to_dict())

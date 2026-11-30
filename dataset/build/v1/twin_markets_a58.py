"""PROTOCOL A58: the 141 case-market rows without twins for want of a category or a volume.
(a) relaxation = not_matched_zero_volume_or_dates (post-tape, A53): case volume from the dated Gamma snapshot (out/v1/gamma_post_markets.parquet,
    origin snapshot); if positive, matched against the A53 post-tape pool as build/v1/twin_markets_a53.py; else they stay unmatched
    (relaxation not_matched_zero_volume_snapshot_A58).
(b) relaxation = not_matched_no_category (pre-tape markets missing from the tape): category from data/gamma_tag_map.csv (broadest mapped tag of the
    cached Gamma event), volume = cached Gamma volumeNum on the A14 deciles, matched against the A22/A38/A46 Polymarket-v1 catalog pool by
    category_refined, with the A22 ladder, A38 question type and subject rules; fills from a Polymarket-v1 pass (layer B9).
Existing twins are excluded from the pool and left unchanged; ids continue. Usage: python3 build/v1/twin_markets_a58.py"""
import json, os, re, sys
import duckdb, numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from question_type import qtype, PLACEBO_TYPES  # noqa

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SEED = 192
BANDS = [(0, 1, "<1d"), (1, 7, "1-7d"), (7, 30, "7-30d"), (30, 90, "30-90d"), (90, 365, "90-365d"), (365, 1e9, ">365d")]
BN = [b[2] for b in BANDS]
band = lambda d: None if pd.isna(d) else next((n for lo, hi, n in BANDS if lo <= d < hi), BN[0] if d < 0 else None)
ts = lambda s: pd.to_datetime(s.replace("", None), utc=True, errors="coerce", format="mixed")
c = duckdb.connect(); c.sql("SET memory_limit='6GB'")
cat = c.sql(f"""SELECT lower(condition_id) condition_id, count(*) n_tok, string_agg(asset_id, ';' ORDER BY outcome_seq) token_ids,
                       string_agg(outcome_label, ';' ORDER BY outcome_seq) outcomes, any_value(winning_outcome_label) outcome, any_value(market_slug) slug,
                       any_value(category_refined) category_refined, any_value(neg_risk_market_id) neg_risk_market_id, min(opens_at) opens_at,
                       max(close_at) close_at, max(resolved_at) resolved_at, sum(usdc_volume) volume, any_value(resolution_status) status
                FROM '{D}/out/hf_market_catalog.parquet' GROUP BY 1""").df()
res2 = cat[(cat.status == "resolved") & cat.outcome.notna() & (cat.n_tok == 2)].copy()
edges = np.quantile(res2.volume, np.linspace(0, 1, 11)[1:-1])
dec = lambda v: int(np.searchsorted(edges, v, side="right")) + 1
M = pd.read_csv(os.path.join(D, "data", "gamma_tag_map.csv"), keep_default_na=False)
MAP = {r.tag_label: (r.category, int(r.catalog_markets)) for r in M.itertuples()}
def category(tags):
    m = [MAP[t] for t in tags if t in MAP and MAP[t][0] != "unmapped"]
    return min(m, key=lambda x: (-x[1], x[0]))[0] if m else None
T = pd.read_csv(os.path.join(D, "data", "twin_markets.csv"), dtype=str, keep_default_na=False)
mk = pd.read_csv(os.path.join(D, "data", "markets.csv"), dtype=str, keep_default_na=False); mk["condition_id"] = mk.condition_id.str.lower()
pl = pd.read_csv(os.path.join(D, "data", "placebo_markets.csv"), dtype=str, keep_default_na=False)
G = c.sql(f"SELECT origin, condition_id, tags, volume FROM '{D}/out/v1/gamma_post_markets.parquet'").df()
snap_vol = G[G.origin == "snapshot"].drop_duplicates("condition_id").set_index("condition_id").volume
cache = G[G.origin == "case_cache"].drop_duplicates("condition_id").set_index("condition_id")
used = set(T.twin_condition_id) - {""}
n = max(int(x[2:]) for x in T.twin_id if x)
out, report = [], {}
# (a) zero-volume post-tape rows
za = T[T.relaxation == "not_matched_zero_volume_or_dates"]
va = za.case_condition_id.map(snap_vol)
report["a_rows"] = int(len(za)); report["a_in_snapshot"] = int(va.notna().sum()); report["a_volume_positive"] = int((va > 0).sum())
assert (va > 0).sum() == 0, "positive snapshot volumes: match them against the A53 pool (not needed in this build)"
idx_a = za.index
# (b) pre-tape rows missing from the tape: catalog pool as build/v1/twin_markets.py (A22, A38, A46)
case_cids = set(mk.condition_id); plc = set(pl.placebo_condition_id) - {""}
case_events = set(cat[cat.condition_id.isin(case_cids)].neg_risk_market_id.dropna()) - {""}
ev_slugs = {s for s in mk.event_slug if s}
for X in (res2,):
    X["end_at"] = X.resolved_at.fillna(X.close_at)
    X["duration_band"] = ((X.end_at - X.opens_at).dt.total_seconds() / 86400).map(band)
    X["year"] = X.end_at.dt.year
res2["volume_decile"] = res2.volume.map(dec)
pool = res2[~res2.condition_id.isin(case_cids) & ~res2.condition_id.isin(plc) & ~res2.neg_risk_market_id.fillna("~").isin(case_events)
            & res2.duration_band.notna() & res2.category_refined.notna() & ~res2.condition_id.isin(used)].copy()
pool = pool[~pool.slug.fillna("").map(lambda s: any(e and s.startswith(e) for e in ev_slugs))]
pool["qt"] = pool.slug.fillna("").str.replace("-", " ").map(qtype)
pool = pool[~pool.qt.isin(PLACEBO_TYPES)]
pool["slug_words"] = pool.slug.fillna("").str.lower().str.split("-").map(set)
MONTHS = set("january february march april may june july august september october november december will".split())
subject = lambda q: {w.lower() for w in re.findall(r"(?<!^)(?<![.?!] )\b[A-Z][A-Za-z.'’]{2,}", q or "")} - MONTHS
nb = T[T.relaxation == "not_matched_no_category"].merge(mk, left_on=["case_id", "case_condition_id"], right_on=["case_id", "condition_id"], how="left")
nb = nb.sort_values(["case_id", "case_condition_id"]).reset_index(drop=True)
rng = np.random.default_rng(SEED)
cnt = {}
for r in nb.itertuples():
    base = dict(case_id=r.case_id, case_condition_id=r.case_condition_id, category_source="gamma_tag_map_A58")
    tags = json.loads(cache.tags.get(r.case_condition_id, "[]") or "[]")
    catg = category(tags); vol = cache.volume.get(r.case_condition_id, np.nan)
    created = ts(pd.Series([r.created_utc]))[0]; end = ts(pd.Series([r.resolved_utc]))[0]
    end = end if pd.notna(end) else ts(pd.Series([r.deadline_utc]))[0]
    if catg is None:
        out.append(dict(base, relaxation="not_matched_no_mapped_tag_A58")); cnt["no_mapped_tag"] = cnt.get("no_mapped_tag", 0) + 1; continue
    if pd.isna(vol) or vol <= 0 or pd.isna(created) or pd.isna(end):
        out.append(dict(base, relaxation="not_matched_zero_volume_or_dates", category_refined=catg)); cnt["zero_volume"] = cnt.get("zero_volume", 0) + 1; continue
    d = dec(vol); qt = qtype(r.question); subj = subject(r.question)
    b = band((end - created).total_seconds() / 86400) or BN[0]; bi = BN.index(b); y = end.year
    adj = [BN[j] for j in (bi - 1, bi, bi + 1) if 0 <= j < len(BN)]
    av = pool[(pool.category_refined == catg) & (pool.qt == qt) & ~pool.condition_id.isin(used)]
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
        out.append(dict(base, relaxation="not_matched_none_available", category_refined=catg, question_type=qt)); cnt["none"] = cnt.get("none", 0) + 1; continue
    pick = q.iloc[np.sort(rng.choice(len(q), min(5, len(q)), replace=False))]
    span = (end - created).total_seconds()
    for p in pick.itertuples():
        used.add(p.condition_id); n += 1
        row = dict(base, twin_id=f"TW{n:05d}", twin_condition_id=p.condition_id, category_refined=catg, question_type=qt, twin_slug=p.slug,
                   twin_token_ids=p.token_ids, twin_outcomes=p.outcomes, twin_outcome=p.outcome, twin_opens_utc=p.opens_at, twin_end_utc=p.end_at,
                   twin_volume_usdc=round(p.volume, 2), volume_decile=d, duration_band=b, resolution_year=y, twin_duration_band=p.duration_band,
                   twin_year=p.year, relaxation=name, n_eligible=len(q))
        for v, col in [("day", "t_news_utc"), ("precise", "t_news_precise_utc")]:  # replaced by the per-market cut in ref_times.py (A25)
            t = ts(pd.Series([getattr(r, col)]))[0]
            f = min(1.0, max(0.0, (t - created).total_seconds() / span)) if span > 0 else 1.0
            row[f"case_tnews_fraction_{v}"] = round(f, 6); row[f"t_ref_{v}_utc"] = p.opens_at + (p.end_at - p.opens_at) * f
        out.append(row); cnt["matched_rows"] = cnt.get("matched_rows", 0) + 1
N = pd.DataFrame(out)
for col in [x for x in N.columns if x.endswith("_utc")]:
    N[col] = pd.to_datetime(N[col], utc=True).dt.strftime("%Y-%m-%dT%H:%M:%SZ")
T.loc[idx_a, "relaxation"] = "not_matched_zero_volume_snapshot_A58"
keep = T[T.relaxation != "not_matched_no_category"]
T2 = pd.concat([keep, N.astype(str).replace({"nan": "", "None": "", "NaT": ""})], ignore_index=True)[list(T.columns)].fillna("")
T2.to_csv(os.path.join(D, "data", "twin_markets.csv"), index=False)
m = N[N.twin_id.notna()] if "twin_id" in N else N.iloc[0:0]
report.update(b_rows=int(len(nb)), b_case_markets_matched=int(m.case_condition_id.nunique()), b_twins=int(len(m)), b_outcomes=cnt,
              b_by_case=m.groupby("case_id").case_condition_id.nunique().to_dict(), b_categories=m.category_refined.value_counts().to_dict())
json.dump(report, open(os.path.join(D, "logs", "a58_report.json"), "w"), indent=1)
print(json.dumps(report, indent=1))

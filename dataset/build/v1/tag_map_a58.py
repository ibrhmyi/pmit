"""PROTOCOL A58 (b): add to data/gamma_tag_map.csv, by the A53 rule (build/v1/tag_map.py), every tag of the 76 case markets that ended inside the
tape period but are missing from it and is not yet in the map. Existing map rows are not changed. Usage: python3 build/v1/tag_map_a58.py"""
import collections, json, os, re
import duckdb, pandas as pd

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ADMIN = re.compile(r"^(hide from new|recurring|neg risk|all|open|uncategorized|parent for derivative|rewards.*|depreciated.*|today.*|daily|weekly|monthly)$", re.I)
c = duckdb.connect()
cnt = dict(c.sql(f"SELECT category_refined, count(DISTINCT condition_id) FROM '{D}/out/hf_market_catalog.parquet' WHERE category_refined IS NOT NULL GROUP BY 1").fetchall())
low = {k.lower(): k for k in cnt}
t = pd.read_csv(os.path.join(D, "data", "twin_markets.csv"), dtype=str, keep_default_na=False)
nc = t[t.relaxation == "not_matched_no_category"][["case_id", "case_condition_id"]]
c.register("N", nc)
tags = c.sql(f"""SELECT N.case_condition_id, g.tags FROM N JOIN (SELECT DISTINCT ON (condition_id) condition_id, tags FROM '{D}/out/v1/gamma_post_markets.parquet'
                 WHERE origin = 'case_cache') g ON g.condition_id = N.case_condition_id""").df()
seen = collections.Counter(x for s in tags.tags for x in set(json.loads(s)))
M = pd.read_csv(os.path.join(D, "data", "gamma_tag_map.csv"), keep_default_na=False)
new = []
for lab in sorted(set(seen) - set(M.tag_label), key=lambda s: (s.lower(), s)):
    if ADMIN.match(lab.strip()):
        cat, why = "unmapped", "administrative tag"
    elif lab.strip().lower() in low:
        cat, why = low[lab.strip().lower()], "label is a Polymarket-v1 category"
    else:
        cat, why = "unmapped", "label is not a Polymarket-v1 category"
    new.append(dict(tag_label=lab, category=cat, catalog_markets=cnt.get(cat, 0) if cat != "unmapped" else 0, reason=why + " (A58 addition)",
                    n_case_markets=seen[lab], n_candidate_markets=0))
pd.concat([M, pd.DataFrame(new)], ignore_index=True).to_csv(os.path.join(D, "data", "gamma_tag_map.csv"), index=False)
print(pd.DataFrame(new).to_string())

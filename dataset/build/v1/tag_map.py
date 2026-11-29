"""PROTOCOL A53 (note to A53): the Gamma tag-to-category map. Every tag label seen on an in-scope case market or a twin candidate
(build/v1/a53_pool.py) gets a category (the Polymarket-v1 `category_refined` value with the same label, case-insensitive) or `unmapped`
(administrative tags, and labels that are not a catalog category). `catalog_markets` = markets of that category in the Polymarket-v1
catalog, the key of the 'broadest mapped tag' rule. Writes data/gamma_tag_map.csv. Usage: python3 build/v1/tag_map.py <tmp_dir>"""
import collections, os, re, sys
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from a53_pool import load, D  # noqa

ADMIN = re.compile(r"^(hide from new|recurring|neg risk|all|open|uncategorized|parent for derivative|rewards.*|depreciated.*|today.*|daily|weekly|monthly)$", re.I)
cs, c = load(sys.argv[1] if len(sys.argv) > 1 else "/tmp")
cnt = dict(c.sql(f"SELECT category_refined, count(DISTINCT condition_id) FROM '{D}/out/hf_market_catalog.parquet' WHERE category_refined IS NOT NULL GROUP BY 1").fetchall())
low = {k.lower(): k for k in cnt}
seen_c = collections.Counter(x for t in cs.tags for x in set(t))
seen_p = dict(c.sql("""SELECT tag, count(*) FROM (SELECT DISTINCT condition_id, unnest(CAST(json(tags) AS VARCHAR[])) tag FROM pool) GROUP BY 1""").fetchall())
n_pool = c.sql("SELECT count(*) FROM pool").fetchall()[0][0]
rows = []
for lab in sorted(set(seen_c) | set(seen_p), key=lambda s: (s.lower(), s)):
    if ADMIN.match(lab.strip()):
        cat, why = "unmapped", "administrative tag"
    elif lab.strip().lower() in low:
        cat, why = low[lab.strip().lower()], "label is a Polymarket-v1 category"
    else:
        cat, why = "unmapped", "label is not a Polymarket-v1 category"
    rows.append(dict(tag_label=lab, category=cat, catalog_markets=cnt.get(cat, 0) if cat != "unmapped" else 0, reason=why,
                     n_case_markets=seen_c.get(lab, 0), n_candidate_markets=seen_p.get(lab, 0)))
M = pd.DataFrame(rows)
M.to_csv(os.path.join(D, "data", "gamma_tag_map.csv"), index=False)
print("tags", len(M), "mapped", int((M.category != "unmapped").sum()), "unmapped", int((M.category == "unmapped").sum()),
      "| case rows", len(cs), "candidates", n_pool, "| case-row tags unmapped", int(((M.n_case_markets > 0) & (M.category == "unmapped")).sum()))

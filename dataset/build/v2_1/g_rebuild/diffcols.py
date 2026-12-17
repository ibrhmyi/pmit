"""per-column mismatch counts between shipped and rebuilt parquet, joined on the schema key (floats: rel tol 1e-9)."""
import sys, os, json, duckdb
sys.path.insert(0, os.path.expanduser("~/repos/pmit/dataset/build/v1")); import schema
SHIP, NEW = sys.argv[1:3]; out = {}
con = duckdb.connect(); con.execute("SET memory_limit='8GB'; SET threads=2; SET preserve_insertion_order=false")
for t in sys.argv[3:]:
    k = [c["name"] for c in schema.TABLES[t]["cols"] if c.get("pk")]
    a, b = f"read_parquet('{SHIP}/data/{t}.parquet')", f"read_parquet('{NEW}/data/{t}.parquet')"
    ty = dict(con.execute(f"SELECT column_name, column_type FROM (DESCRIBE SELECT * FROM {a})").fetchall())
    cs = [c for c in ty if c not in k]
    exprs = []
    for c in cs:
        if ty[c] in ("DOUBLE", "FLOAT") or ty[c].startswith("DECIMAL"):
            exprs.append(f'sum(CASE WHEN (a."{c}" IS NULL) <> (b."{c}" IS NULL) OR abs(a."{c}" - b."{c}") > 1e-9 * greatest(abs(a."{c}"), abs(b."{c}"), 1e-9) THEN 1 ELSE 0 END)')
        else:
            exprs.append(f'sum(CASE WHEN a."{c}" IS DISTINCT FROM b."{c}" THEN 1 ELSE 0 END)')
    on = " AND ".join(f'a."{c}" IS NOT DISTINCT FROM b."{c}"' for c in k)
    r = con.execute(f"SELECT count(*), {', '.join(exprs)} FROM {a} a JOIN {b} b ON {on}").fetchone()
    out[t] = {"joined": r[0], "mismatch": {c: v for c, v in zip(cs, r[1:]) if v}}
    print(t, json.dumps(out[t]), flush=True)
json.dump(out, open(os.path.expanduser("~/work/cmp/diffcols.json"), "w"), indent=1)

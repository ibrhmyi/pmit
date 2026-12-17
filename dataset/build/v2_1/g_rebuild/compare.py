"""A77: compare rebuilt release files with a shipped release (row counts, SHA-256, key and full-row diffs).
For every file in either data dir: rows and SHA-256 on both sides; for parquet, rows only in one side on the table key
(build/v1/schema.py pk columns) and on the full row (EXCEPT ALL over the common columns), and the columns present in one side only.
Fills parts are also compared per source (data_api_v2 rows drift). Writes <out>.csv and <out>.json.
Usage: python3 compare.py <shipped_dir> <rebuilt_dir> <out_prefix>   (dirs hold data/ and MANIFEST.json / benchmarks/)"""
import csv, glob, hashlib, json, os, sys
import duckdb

SHIP, NEW, OUT = sys.argv[1:4]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "v1"))
import schema  # noqa: E402  (build/v1/schema.py: pk columns per table)
KEYS = {t: [c["name"] for c in v["cols"] if c.get("pk")] for t, v in schema.TABLES.items()}
con = duckdb.connect(); con.execute("SET memory_limit='6GB'; SET threads=4; SET preserve_insertion_order=false")
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def rel(p):
    return f"read_parquet('{p}')" if p.endswith(".parquet") else f"read_csv('{p}', all_varchar=true, header=true)"


def cols(p):
    return [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {rel(p)}").fetchall()]


def table(name):
    n = os.path.basename(name).rsplit(".", 1)[0]
    return "fills" if n.startswith("fills_part") else n


rows = []
sub = ["data", "benchmarks"]
names = sorted({os.path.relpath(p, d) for d in (SHIP, NEW) for s in sub for p in glob.glob(os.path.join(d, s, "*")) if os.path.isfile(p)})
for n in names:
    a, b = os.path.join(SHIP, n), os.path.join(NEW, n)
    r = {"file": n, "in_shipped": os.path.exists(a), "in_rebuilt": os.path.exists(b)}
    if r["in_shipped"] and r["in_rebuilt"]:
        r["sha_shipped"], r["sha_rebuilt"] = sha(a), sha(b); r["sha_match"] = r["sha_shipped"] == r["sha_rebuilt"]
    if n.endswith((".parquet", ".csv")) and n.startswith("data/"):
        for side, p in (("shipped", a), ("rebuilt", b)):
            if os.path.exists(p):
                r[f"rows_{side}"] = con.execute(f"SELECT count(*) FROM {rel(p)}").fetchone()[0]
        if r["in_shipped"] and r["in_rebuilt"] and not r.get("sha_match"):
            ca, cb = cols(a), cols(b); com = [c for c in ca if c in cb]
            r["cols_only_shipped"] = ";".join(c for c in ca if c not in cb); r["cols_only_rebuilt"] = ";".join(c for c in cb if c not in ca)
            q = ", ".join(f'"{c}"' for c in com)
            if n.endswith(".csv"):  # compare CSV as text
                r["rows_only_shipped"] = con.execute(f"SELECT count(*) FROM (SELECT {q} FROM {rel(a)} EXCEPT ALL SELECT {q} FROM {rel(b)})").fetchone()[0]
                r["rows_only_rebuilt"] = con.execute(f"SELECT count(*) FROM (SELECT {q} FROM {rel(b)} EXCEPT ALL SELECT {q} FROM {rel(a)})").fetchone()[0]
            else:
                r["rows_only_shipped"] = con.execute(f"SELECT count(*) FROM (SELECT {q} FROM {rel(a)} EXCEPT ALL SELECT {q} FROM {rel(b)})").fetchone()[0]
                r["rows_only_rebuilt"] = con.execute(f"SELECT count(*) FROM (SELECT {q} FROM {rel(b)} EXCEPT ALL SELECT {q} FROM {rel(a)})").fetchone()[0]
            k = [c for c in KEYS.get(table(n), []) if c in com]
            if k:
                kq = ", ".join(f'"{c}"' for c in k); r["key"] = ";".join(k)
                r["keys_only_shipped"] = con.execute(f"SELECT count(*) FROM (SELECT DISTINCT {kq} FROM {rel(a)} EXCEPT SELECT DISTINCT {kq} FROM {rel(b)})").fetchone()[0]
                r["keys_only_rebuilt"] = con.execute(f"SELECT count(*) FROM (SELECT DISTINCT {kq} FROM {rel(b)} EXCEPT SELECT DISTINCT {kq} FROM {rel(a)})").fetchone()[0]
    rows.append(r); print(json.dumps(r), flush=True)

# fills by market_set x source, both sides (A77: Data API drift quantified)
drift = {}
for side, d in (("shipped", SHIP), ("rebuilt", NEW)):
    fs = sorted(glob.glob(os.path.join(d, "data", "fills_part*.parquet")))
    if fs:
        fl = "[" + ",".join(f"'{p}'" for p in fs) + "]"
        sc = cols(fs[0]); ms = "market_set" if "market_set" in sc else "NULL"
        drift[side] = [dict(zip(("market_set", "source", "rows", "usdc"), x)) for x in con.execute(
            f"SELECT {ms}, source, count(*), round(sum(usdc), 2) FROM read_parquet({fl}, union_by_name=true) GROUP BY ALL ORDER BY ALL").fetchall()] if "usdc" in sc else \
            [dict(zip(("market_set", "source", "rows"), x)) for x in con.execute(f"SELECT {ms}, source, count(*) FROM read_parquet({fl}, union_by_name=true) GROUP BY ALL ORDER BY ALL").fetchall()]
ms = {}
for side, d in (("shipped", SHIP), ("rebuilt", NEW)):
    p = os.path.join(d, "MANIFEST.json")
    if os.path.exists(p):
        ms[side] = {f["path"]: f["sha256"] for f in json.load(open(p))["files"]}
fields = sorted({k for r in rows for k in r}, key=lambda k: (k != "file", k))
with open(OUT + ".csv", "w", newline="") as f:
    w = csv.DictWriter(f, fields); w.writeheader(); w.writerows(rows)
json.dump({"files": rows, "fills_by_set_source": drift,
           "n_files": len(rows), "n_sha_match": sum(bool(r.get("sha_match")) for r in rows),
           "n_both": sum(r["in_shipped"] and r["in_rebuilt"] for r in rows)}, open(OUT + ".json", "w"), indent=1, default=str)
print("files", len(rows), "sha_match", sum(bool(r.get("sha_match")) for r in rows))

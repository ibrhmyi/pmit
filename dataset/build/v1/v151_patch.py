"""v1.5.1 patch (A65): applies the claims.platform separator fix to the already-built claims table of release/ and release_safe/
without rebuilding anything else (tables.py applies the same rule on a full rebuild via build/v1/a65.py). Only the platform
column of claims.parquet / claims.csv is rewritten; the Arrow schema and metadata are kept (an unchanged round trip reproduces
the v1.5.0 SHA-256). Usage: python3 build/v1/v151_patch.py"""
import os, sys
import pyarrow as pa, pyarrow.parquet as pq

sys.path.insert(0, os.path.dirname(__file__))
import a65  # noqa

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for pkg in ["release", "release_safe"]:
    p = os.path.join(D, pkg, "data", "claims.parquet")
    t = pq.read_table(p)
    df = t.to_pandas()
    out = a65.apply(df, os.path.join(D, "logs", "a65_vocabulary_log.csv"))
    i = t.schema.get_field_index("platform")
    t2 = t.set_column(i, t.schema.field(i), pa.array(out.platform.tolist(), type=pa.string()))
    pq.write_table(t2, p, compression="zstd")
    t2.to_pandas().to_csv(os.path.join(D, pkg, "data", "claims.csv"), index=False, date_format="%Y-%m-%dT%H:%M:%SZ")
    print(pkg, "changed rows:", int((out.platform.fillna("") != df.platform.fillna("")).sum()))

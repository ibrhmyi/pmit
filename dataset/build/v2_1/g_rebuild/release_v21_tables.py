"""A74/A75 (v2.1.0): writes the new release tables funding_edges and wallet_funding (build/v2_1/d_moneygraph) and
kalshi_comparison_markets (build/v2_1/e_kalshi), and extends kalshi_market_minutes with market_set and the twin / placebo rows of
e_kalshi/kalshi_market_minutes.parquet. Runs after build/v2/release_v2_tables.py: the case rows of e_kalshi must equal the
kalshi_market_minutes it wrote. funding_edges.amount -> amount_usdc and log_index -> log_index_number (A24 unit gate).
Typed by build/v1/schema.py; parquet + CSV (CSV dropped over 50 MB, as release_v2_tables.py). Usage: python3 release_v21_tables.py [release_dir]"""
import json, os, sys
import numpy as np, pandas as pd, pyarrow as pa, pyarrow.parquet as pq

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(D, "build", "v1"))
from schema import TABLES  # noqa: E402
OUT = os.path.join(D, sys.argv[1] if len(sys.argv) > 1 else "release", "data"); V21 = os.path.join(D, "build", "v2_1")
ARROW = {"string": pa.string(), "int64": pa.int64(), "float64": pa.float64(), "bool": pa.bool_(), "timestamp": pa.timestamp("s", tz="UTC"), "date": pa.date32()}
LOG = {}


def write(name, df):  # same casts as build/v2/release_v2_tables.py
    spec = TABLES[name]["cols"]; names = [c["name"] for c in spec]
    assert set(names) <= set(df.columns), (name, set(names) - set(df.columns))
    df = df[names].copy()
    for c in spec:
        s = df[c["name"]]
        if c["dtype"] == "string":
            df[c["name"]] = s.astype(object).map(lambda x: None if x is None or (isinstance(x, float) and np.isnan(x)) or x is pd.NA or x == "" else str(x))
        elif c["dtype"] in ("int64", "float64"):
            v = pd.to_numeric(s.astype(object).replace({"": None}), errors="raise")
            df[c["name"]] = v.round().astype("Int64") if c["dtype"] == "int64" else v.astype("float64")
        elif c["dtype"] == "timestamp":
            df[c["name"]] = pd.to_datetime(s.astype(object).replace({"": None}), utc=True, errors="raise", format="mixed").dt.floor("s")
        elif c["dtype"] == "bool":
            df[c["name"]] = s.map(lambda x: None if x is None or x is pd.NA or (isinstance(x, float) and np.isnan(x)) else (x if isinstance(x, (bool, np.bool_)) else str(x).lower() == "true"))
    pk = [c["name"] for c in spec if c["pk"]]
    assert not df.duplicated(pk).any(), (name, "duplicate keys")
    df = df.sort_values(pk, kind="mergesort").reset_index(drop=True)
    pq.write_table(pa.Table.from_pandas(df, schema=pa.schema([(c["name"], ARROW[c["dtype"]]) for c in spec]), preserve_index=False),
                   os.path.join(OUT, f"{name}.parquet"), compression="zstd")
    csvp = os.path.join(OUT, f"{name}.csv"); df.to_csv(csvp, index=False, date_format="%Y-%m-%dT%H:%M:%SZ")
    if os.path.getsize(csvp) > 50 * 2**20:
        os.remove(csvp)
    LOG[name] = len(df); print(name, len(df))


rd = lambda p: pd.read_csv(p, dtype=str, keep_default_na=False)
fe = rd(os.path.join(V21, "d_moneygraph", "funding_edges.csv"))
assert set(fe.token) <= {"USDC", "USDC.e", "POL"}, set(fe.token)
write("funding_edges", fe.rename(columns={"amount": "amount_usdc", "log_index": "log_index_number"}))
write("wallet_funding", rd(os.path.join(V21, "d_moneygraph", "wallet_funding.csv")))
write("kalshi_comparison_markets", pd.read_parquet(os.path.join(V21, "e_kalshi", "kalshi_comparison_markets.parquet")))

mn = pd.read_parquet(os.path.join(V21, "e_kalshi", "kalshi_market_minutes.parquet"))
old = pd.read_parquet(os.path.join(OUT, "kalshi_market_minutes.parquet"))
k = ["case_id", "ticker", "minute_utc"]
case = mn[mn.market_set == "case"].drop(columns="market_set")[old.columns.tolist()].sort_values(k).reset_index(drop=True)
ref = old.sort_values(k).reset_index(drop=True)
case["minute_utc"] = case.minute_utc.dt.floor("s"); ref["minute_utc"] = ref.minute_utc.dt.floor("s")
pd.testing.assert_frame_equal(case.astype(str), ref.astype(str), check_dtype=False)  # e_kalshi preserves the frozen case bars
LOG["kalshi_market_minutes_case_rows_equal_v2"] = True
write("kalshi_market_minutes", mn)
LOG["kalshi_market_minutes_by_set"] = mn.groupby("market_set").size().to_dict()
json.dump(LOG, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "release_v21_tables.json"), "w"), indent=1); print(LOG)

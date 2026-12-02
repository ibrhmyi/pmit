"""A66/A68: writes the v2.0 tables that do not come from the v1 pipeline: release/data/aggregate_disclosures, kalshi_markets and
kalshi_market_minutes (parquet + CSV under 50 MB), typed by build/v1/schema.py. Inputs: out/v2/tables/aggregate_disclosures.csv
(build/v2/integrate.py), out/v2/tables/kalshi_{markets,market_minutes}.parquet (build/v2/kalshi_ingest.py), data/cases.csv (actor_case_id ->
case_id). A39: a Kalshi title or aggregate text containing a withheld name is set to NULL. Usage: python3 build/v2/release_v2_tables.py [release_dir]"""
import hashlib, json, os, re, sys
import numpy as np, pandas as pd, pyarrow as pa, pyarrow.parquet as pq

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(D, "build", "v1"))
from schema import TABLES  # noqa: E402
OUT = os.path.join(D, sys.argv[1] if len(sys.argv) > 1 else "release", "data"); T2 = os.path.join(D, "out", "v2", "tables")
ARROW = {"string": pa.string(), "int64": pa.int64(), "float64": pa.float64(), "bool": pa.bool_(), "timestamp": pa.timestamp("s", tz="UTC"), "date": pa.date32()}
NAMES = {x.strip() for x in open(os.path.join(D, "tests", "name_hashes.txt")) if x.strip() and not x.startswith("#")}
has_name = lambda v: isinstance(v, str) and any(hashlib.sha256(" ".join(w[i:i + n]).encode()).hexdigest() in NAMES
                                                for w in [re.findall(r"[a-z]+", v.lower())] for n in (1, 2, 3) for i in range(len(w) - n + 1))
LOG = {}


def write(name, df):
    spec = TABLES[name]["cols"]; names = [c["name"] for c in spec]
    assert set(names) <= set(df.columns), (name, set(names) - set(df.columns))
    df = df[names].copy()
    for c in spec:
        s = df[c["name"]]
        if c["dtype"] == "string":
            df[c["name"]] = s.astype(object).map(lambda x: None if x is None or (isinstance(x, float) and np.isnan(x)) or x == "" else str(x))
        elif c["dtype"] in ("int64", "float64"):
            v = pd.to_numeric(s.astype(object).replace({"": None}), errors="raise")
            df[c["name"]] = v.round().astype("Int64") if c["dtype"] == "int64" else v.astype("float64")
        elif c["dtype"] == "timestamp":
            df[c["name"]] = pd.to_datetime(s.astype(object).replace({"": None}), utc=True, errors="raise", format="mixed").dt.floor("s")
    pk = [c["name"] for c in spec if c["pk"]]
    assert not df.duplicated(pk).any(), (name, "duplicate keys")
    df = df.sort_values(pk, kind="mergesort").reset_index(drop=True)
    pq.write_table(pa.Table.from_pandas(df, schema=pa.schema([(c["name"], ARROW[c["dtype"]]) for c in spec]), preserve_index=False),
                   os.path.join(OUT, f"{name}.parquet"), compression="zstd")
    csvp = os.path.join(OUT, f"{name}.csv"); df.to_csv(csvp, index=False, date_format="%Y-%m-%dT%H:%M:%SZ")
    if os.path.getsize(csvp) > 50 * 2**20:
        os.remove(csvp)
    LOG[name] = len(df); print(name, len(df))


cs = pd.read_csv(os.path.join(D, "data", "cases.csv"), dtype=str, keep_default_na=False)
case_of = {a: k for a, k in zip(cs.actor_case_id, cs.case_id) if a}
ag = pd.read_csv(os.path.join(T2, "aggregate_disclosures.csv"), dtype=str, keep_default_na=False).rename(columns={"merged_agg_id": "agg_id", "v1_case_id": "related_case_id"})
for c in ["statement", "discloser_or_source", "notes"]:
    hit = ag[c].map(has_name); LOG[f"aggregate_disclosures.{c}_nulled_A39"] = int(hit.sum()); ag.loc[hit, c] = ""
write("aggregate_disclosures", ag)
km = pd.read_parquet(os.path.join(T2, "kalshi_markets.parquet")).rename(columns={"volume_contracts": "n_contracts"}); km["case_id"] = km.actor_case_id.map(case_of)
assert km.case_id.notna().all(), km[km.case_id.isna()].actor_case_id.unique()
hit = km.title.map(has_name); LOG["kalshi_markets.title_nulled_A39"] = int(hit.sum()); km.loc[hit, "title"] = None
write("kalshi_markets", km)
mn = pd.read_parquet(os.path.join(T2, "kalshi_market_minutes.parquet")).rename(columns={"volume_contracts": "n_contracts_traded", **{f"{k}_yes": f"{k}_yes_price_usd" for k in ["open", "high", "low", "close", "vwap"]}}); mn["case_id"] = mn.actor_case_id.map(case_of)
assert mn.case_id.notna().all()
write("kalshi_market_minutes", mn)
json.dump(LOG, open(os.path.join(D, "logs", "v2_release_v2_tables.json"), "w"), indent=1); print(LOG)

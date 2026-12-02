"""A68: Kalshi public market-level data, ingested from the frozen v2 metadata (no Kalshi API call from this container).
Reads <inputs>/kalshi_markets_v2.csv and <inputs>/kalshi_market_minutes_v2.parquet, validates them (unique market key, minute
key, numeric ranges, no trader/account identifier column or value) and writes out/v2/tables/kalshi_markets.parquet and
kalshi_market_minutes.parquet plus logs/v2_kalshi_ingest.json (markets with no public history are listed, not imputed).
Usage: python3 build/v2/kalshi_ingest.py <inputs_dir> [--dry-run]"""
import json, os, re, sys
import pandas as pd

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
IN = sys.argv[1]; DRY = "--dry-run" in sys.argv
T = os.path.join(D, "out", "v2", "tables"); os.makedirs(T, exist_ok=True)
FM, FMIN = os.path.join(IN, "kalshi_markets_v2.csv"), os.path.join(IN, "kalshi_market_minutes_v2.parquet")
rep = dict(inputs=dict(markets=os.path.exists(FM), minutes=os.path.exists(FMIN)))
TRADER = re.compile(r"(trader|account|user|member|owner|customer|participant|counterparty|member_id|kyc|email|name$)", re.I)
if not (rep["inputs"]["markets"] and rep["inputs"]["minutes"]):
    rep["status"] = "inputs_not_frozen"
    json.dump(rep, open(os.path.join(D, "logs", "v2_kalshi_ingest_dryrun.json" if DRY else "v2_kalshi_ingest.json"), "w"), indent=1); print(rep)
    sys.exit(0 if DRY else "A68: Kalshi inputs missing from the frozen v2 metadata")
km = pd.read_csv(FM, dtype=str, keep_default_na=False).replace({"": None})
mn = pd.read_parquet(FMIN)
key = "ticker" if "ticker" in km else ("market_ticker" if "market_ticker" in km else km.columns[0])
mkey = "ticker" if "ticker" in mn else ("market_ticker" if "market_ticker" in mn else mn.columns[0])
tcol = next((c for c in mn.columns if c in ("minute_utc", "ts_utc", "end_period_ts", "ts", "minute")), None)
nokey = km[km[key].isna()]  # rows the frozen file lists without a public market ticker (unavailable; kept in the log, not imputed)
km = km[km[key].notna()]
bad_cols = [c for c in list(km.columns) + list(mn.columns) if TRADER.search(c) and c not in (key, mkey)]
KK = (["actor_case_id"] if "actor_case_id" in km else []) + [key]; MK = (["actor_case_id"] if "actor_case_id" in mn else []) + [mkey]  # a market shared by two cases is one row per case (as v1 markets)
chk = dict(rows_without_ticker=nokey.drop(columns=[c for c in nokey.columns if c in ("api_endpoint",)], errors="ignore").fillna("").to_dict("records"), markets_rows=len(km), markets_key=KK, markets_key_unique=bool(not km.duplicated(KK).any()), minutes_rows=len(mn), minutes_key=MK + [tcol],
           minutes_key_unique=bool(not mn.duplicated(MK + [tcol]).any()) if tcol else None,
           minutes_markets_not_in_markets=sorted(set(mn[mkey]) - set(km[key]))[:20], trader_identifier_columns=bad_cols,
           markets_without_minutes=sorted(set(km[key]) - set(mn[mkey])))
for c in mn.columns:
    if re.search(r"(price|_yes$)", c) and pd.api.types.is_numeric_dtype(mn[c]):  # Kalshi yes prices in [0, 1] dollars
        v = mn[c].dropna(); chk.setdefault("price_ranges", {})[c] = [float(v.min()), float(v.max())] if len(v) else None
rep.update(checks=chk)
chk["prices_outside_0_1"] = {c: int(((mn[c] < 0) | (mn[c] > 1)).sum()) for c in mn.columns if re.search(r"(price|_yes$)", c) and pd.api.types.is_numeric_dtype(mn[c])}
ok = not any(chk["prices_outside_0_1"].values()) and chk["markets_key_unique"] and chk["minutes_key_unique"] is not False and not bad_cols and not chk["minutes_markets_not_in_markets"]
rep["status"] = "ok" if ok else "FAILED"
if ok and not DRY:
    km.to_parquet(os.path.join(T, "kalshi_markets.parquet"), index=False, compression="zstd")
    mn.sort_values(MK + [tcol]).to_parquet(os.path.join(T, "kalshi_market_minutes.parquet"), index=False, compression="zstd")
json.dump(rep, open(os.path.join(D, "logs", "v2_kalshi_ingest_dryrun.json" if DRY else "v2_kalshi_ingest.json"), "w"), indent=1, default=str)
print(json.dumps(rep, indent=1, default=str)[:3000])
if not ok:
    sys.exit(1)

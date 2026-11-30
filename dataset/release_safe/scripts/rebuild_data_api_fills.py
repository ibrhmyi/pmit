"""Rebuild the fills parts with source = data_api_v2 (withheld from release_safe/) from the public Polymarket Data API v2.

Uses only released files: data/markets.parquet and data/wallets.parquet, plus the Polymarket-v1 fill parts present in data/.
  1. case markets: every row of /v2/trades?condition=<id>&taker_only=false after 2026-04-28 11:00:40 UTC (end of
     Polymarket-v1), or all rows for markets with no Polymarket-v1 fills  -> fills_partNNN_case_data_api_v2.parquet
  1b. A53 twins after the tape end (twin_markets.category_source = gamma_tag_map_A53): every row of /v2/trades?condition=<id>
     -> fills_partNNN_twin_data_api_v2.parquet
  2. labelled wallets: /v2/activity TRADE rows after that time (all time for wallets with no Polymarket-v1 legs), outside
     case and placebo markets                                            -> fills_partNNN_label_other_data_api_v2.parquet
Same schema as the other parts (CODEBOOK, table fills), econ columns included (A60, v1.4.0). The API keeps adding rows, so the rebuilt files will not match
the SHA-256 of the full release; row ids follow build/v1/fills.py. Usage:
    python3 scripts/rebuild_data_api_fills.py [--data ../data]
Requires: pandas, pyarrow, duckdb. Network: data-api.polymarket.com.
"""
import argparse, glob, json, os, time, urllib.parse, urllib.request
import duckdb, pyarrow as pa, pyarrow.parquet as pq

HF_END = 1777374040
API = "https://data-api.polymarket.com/v2/"
# v1.4.0 (A60): the release schema of the fills parts (column names as released), econ columns included
SCHEMA = pa.schema([("market_set", pa.string()), ("leg_id", pa.string()), ("source", pa.string()), ("fill_id", pa.string()), ("tx_hash", pa.string()),
                    ("ts_unix", pa.int64()), ("ts_utc", pa.timestamp("s", tz="UTC")), ("condition_id", pa.string()), ("asset_id", pa.string()),
                    ("outcome_label", pa.string()), ("outcome_seq", pa.int64()), ("price_usdc", pa.float64()), ("usdc", pa.float64()), ("shares", pa.float64()),
                    ("fee_usdc", pa.float64()), ("wallet", pa.string()), ("wallet_role", pa.string()), ("role_fields_available", pa.bool_()),
                    ("wallet_side", pa.string()), ("aggressor_side", pa.string()), ("maker", pa.string()), ("taker", pa.string()), ("market_slug", pa.string()),
                    ("econ_side", pa.string()), ("econ_asset_id", pa.string()), ("econ_outcome_label", pa.string()), ("econ_price_usdc", pa.float64()),
                    ("econ_size_usdc", pa.float64()), ("econ_inferred", pa.bool_()), ("econ_partial", pa.bool_()), ("econ_excess_shares", pa.float64()),
                    ("econ_excess_asset_id", pa.string()), ("econ_excess_outcome_label", pa.string()), ("econ_excess_price_usdc", pa.float64()),
                    ("econ_excess_size_usdc", pa.float64())])
EPS = 1e-6  # A34 share tolerance


def get(path, q):
    for i in range(8):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(API + path + "?" + urllib.parse.urlencode(q), headers={"User-Agent": "pmitc-rebuild"}), timeout=120))
        except Exception:
            time.sleep(min(60, 2 ** i))
    raise RuntimeError(path)


def paged(path, q):
    rows, cur = [], None
    while True:
        d = get(path, dict(q, cursor=cur) if cur else q)
        rows += d["data"]; pg = d.get("pagination", {})
        if not pg.get("has_more"):
            return rows
        cur = pg["next_cursor"]; time.sleep(0.1)


def leg(ms, lid, h, ts, cid, tok, out, oidx, price, usdc, size, wallet, side, slug):
    return dict(market_set=ms, leg_id=lid, source="data_api_v2", fill_id=lid, tx_hash=h or None, ts_unix=int(ts), ts_utc=int(ts), condition_id=cid,
                asset_id=tok or None, outcome_label=out, outcome_seq=oidx, price_usdc=price, usdc=usdc, shares=size, fee_usdc=None, wallet=wallet,
                wallet_role="unknown", role_fields_available=False, wallet_side=side, aggressor_side=None, maker=None, taker=None, market_slug=slug)


def write(rows, path):
    cols = {f.name: [r.get(f.name) for r in rows] for f in SCHEMA}
    pq.write_table(pa.table(cols, schema=SCHEMA), path, compression="zstd")


def add_econ(data, paths):
    """A60: the A34/A34.1 economic view for the rebuilt Data API rows, from all legs of the same (wallet, market) in every fills part
    (Polymarket-v1 parts included), in one sequential pass per (wallet, market) in time order (ts_unix, leg_id), as build/v1/econ.py.
    The complementary token comes from markets.token_ids (case markets) or from the two tokens seen in a market's legs."""
    allp = sorted(glob.glob(os.path.join(data, "fills_part*.parquet")))
    c = duckdb.connect()
    c.sql(f"CREATE TABLE new AS SELECT DISTINCT wallet, condition_id FROM read_parquet({paths!r}) WHERE wallet <> ''")
    L = c.sql(f"""SELECT leg_id, source, wallet, condition_id, asset_id, outcome_label, wallet_side, shares, price_usdc, usdc, ts_unix FROM read_parquet({allp!r})
                  WHERE (wallet, condition_id) IN (SELECT wallet, condition_id FROM new) ORDER BY wallet, condition_id, ts_unix, leg_id""").df()
    toks = L.groupby(["condition_id", "asset_id"]).outcome_label.first().reset_index()
    comp = {}
    for cid, g in toks.groupby("condition_id"):
        if len(g) == 2:
            a_, b_ = g.asset_id.tolist(), g.outcome_label.tolist()
            comp[(cid, a_[0])] = (a_[1], b_[1]); comp[(cid, a_[1])] = (a_[0], b_[0])
    mk = duckdb.sql(f"SELECT condition_id, token_ids, outcomes FROM '{data}/markets.parquet'").df()
    for r in mk.itertuples():
        t = [x.strip() for x in (r.token_ids or "").split(";") if x.strip()]; o = [x.strip() for x in (r.outcomes or "").split(";") if x.strip()]
        if len(t) == 2:
            for i in (0, 1):
                comp.setdefault((r.condition_id, t[i]), (t[1 - i], o[1 - i] if len(o) == 2 else None))
    econ, key, bal = {}, None, {}
    for r in L.itertuples(index=False):
        k = (r.wallet, r.condition_id)
        if k != key:
            key, bal = k, {}
        x = bal.get(r.asset_id, 0.0); cc = comp.get((r.condition_id, r.asset_id))
        e = dict(econ_side=r.wallet_side, econ_asset_id=r.asset_id, econ_outcome_label=r.outcome_label, econ_price_usdc=r.price_usdc,
                 econ_size_usdc=r.usdc, econ_inferred=False, econ_partial=False)
        if r.wallet_side != "SELL":
            bal[r.asset_id] = x + r.shares
        elif cc is not None and x <= EPS:  # A34: no holding -> economic BUY of the complement
            bal[cc[0]] = bal.get(cc[0], 0.0) + r.shares
            e.update(econ_side="BUY", econ_asset_id=cc[0], econ_outcome_label=cc[1], econ_price_usdc=1 - r.price_usdc,
                     econ_size_usdc=r.shares * (1 - r.price_usdc), econ_inferred=True)
        elif cc is not None and x < r.shares - EPS:  # A34.1: held part stays a SELL, the excess is an economic BUY of the complement
            xs = r.shares - x; bal[r.asset_id] = 0.0; bal[cc[0]] = bal.get(cc[0], 0.0) + xs
            e.update(econ_size_usdc=x * r.price_usdc, econ_partial=True, econ_excess_shares=xs, econ_excess_asset_id=cc[0], econ_excess_outcome_label=cc[1],
                     econ_excess_price_usdc=1 - r.price_usdc, econ_excess_size_usdc=xs * (1 - r.price_usdc))
        else:
            bal[r.asset_id] = x - r.shares
        if r.source == "data_api_v2":
            econ[r.leg_id] = e
    for p in paths:
        t = pq.read_table(p).to_pylist()
        for row in t:
            row.update(econ.get(row["leg_id"], {}))
        write(t, p)
    print("econ view added to", len(paths), "parts;", sum(v["econ_inferred"] for v in econ.values()), "inferred legs,",
          sum(v["econ_partial"] for v in econ.values()), "partial")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--data", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")); a = ap.parse_args()
    mk = duckdb.sql(f"SELECT DISTINCT condition_id, in_hf, title_withheld FROM '{a.data}/markets.parquet'").df()
    hf_parts = glob.glob(os.path.join(a.data, "fills_part*_hf_polymarket_v1.parquet"))
    hf_cids = {r[0] for r in duckdb.sql(f"SELECT DISTINCT condition_id FROM read_parquet({hf_parts!r}) WHERE market_set = 'case'").fetchall()}
    withheld = set(mk[mk.title_withheld == True].condition_id)  # noqa: E712
    n = max([int(os.path.basename(p)[10:13]) for p in glob.glob(os.path.join(a.data, "fills_part*.parquet"))] + [0])
    rows = []
    for cid in sorted(mk.condition_id):
        for i, x in enumerate(paged("trades", {"condition": cid, "limit": 1000, "taker_only": "false", "filter_amount": 0})):
            if x["timestamp"] > HF_END or cid not in hf_cids:
                h = x.get("transaction_hash") or ""
                rows.append(leg("case", f"{h}:{i}", h, x["timestamp"], cid, str(x.get("token_id") or ""), x.get("outcome"), x.get("outcome_index"),
                                float(x["price"]), float(x["size"]) * float(x["price"]), float(x["size"]), (x.get("proxy_wallet") or "").lower(),
                                x.get("side"), None if cid in withheld else x.get("slug")))
    n += 1; write(rows, os.path.join(a.data, f"fills_part{n:03d}_case_data_api_v2.parquet")); print("case legs", len(rows))
    tw = duckdb.sql(f"SELECT DISTINCT twin_condition_id, twin_slug FROM '{a.data}/twin_markets.parquet' WHERE category_source = 'gamma_tag_map_A53' AND twin_condition_id IS NOT NULL").df()
    rows = []
    for cid, slug in zip(tw.twin_condition_id, tw.twin_slug):  # A53 (v1.3.0)
        for i, x in enumerate(paged("trades", {"condition": cid, "limit": 1000, "taker_only": "false", "filter_amount": 0})):
            h = x.get("transaction_hash") or ""
            rows.append(leg("twin", f"{h}:{i}", h, x["timestamp"], cid, str(x.get("token_id") or ""), x.get("outcome"), x.get("outcome_index"),
                            float(x["price"]), float(x["size"]) * float(x["price"]), float(x["size"]), (x.get("proxy_wallet") or "").lower(), x.get("side"), slug))
    n += 1; write(rows, os.path.join(a.data, f"fills_part{n:03d}_twin_data_api_v2.parquet")); print("twin legs", len(rows))
    wallets = sorted({r[0] for r in duckdb.sql(f"SELECT DISTINCT wallet FROM '{a.data}/wallets.parquet'").fetchall()})
    hf_w = {r[0] for r in duckdb.sql(f"SELECT DISTINCT wallet FROM read_parquet({hf_parts!r})").fetchall()}
    skip = hf_cids | {r[0] for r in duckdb.sql(f"SELECT DISTINCT placebo_condition_id FROM '{a.data}/placebo_markets.parquet' WHERE placebo_condition_id IS NOT NULL").fetchall()} | set(mk.condition_id)
    skip |= {r[0] for r in duckdb.sql(f"SELECT DISTINCT twin_condition_id FROM '{a.data}/twin_markets.parquet' WHERE twin_condition_id IS NOT NULL").fetchall()}  # as fills.py
    rows = []
    for w in wallets:
        for i, x in enumerate(paged("activity", {"user": w, "limit": 500, "start": 1})):
            if x["type"] == "TRADE" and (x["timestamp"] > HF_END or w not in hf_w) and x["condition_id"].lower() not in skip:
                h = x.get("transaction_hash") or ""
                rows.append(leg("label_other", f"{h}:w{i}:{w}", h, x["timestamp"], x["condition_id"].lower(), str(x.get("token_id") or x.get("asset") or ""),
                                x.get("outcome"), x.get("outcome_index"), float(x["price"]), float(x["usdc_size"]), float(x["size"]), w, x.get("side"), x.get("slug")))
    n += 1; write(rows, os.path.join(a.data, f"fills_part{n:03d}_label_other_data_api_v2.parquet")); print("label_other legs", len(rows))
    add_econ(a.data, sorted(glob.glob(os.path.join(a.data, "fills_part*_data_api_v2.parquet"))))  # A60

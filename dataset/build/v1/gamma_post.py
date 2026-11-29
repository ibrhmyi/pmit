"""PROTOCOL A53 (note to A53): post-tape Gamma universe. Reads the dated snapshot of closed Gamma events with endDate after the
Polymarket-v1 end (out/snapshots/gamma_events_20261129/page_*.json.gz, from /events/keyset) and the cached case-market events
(logs/gamma_raw/events/), and writes out/v1/gamma_post_markets.parquet: one row per market with its event's tags (labels, in order),
question, outcomes, outcome prices, volume, dates and token ids. Used by build/v1/tag_map.py and build/v1/twin_markets_a53.py.
Usage: python3 build/v1/gamma_post.py"""
import glob, gzip, json, os

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SNAP = os.path.join(D, "out", "snapshots", "gamma_events_20261129")
import pyarrow as pa, pyarrow.parquet as pq
OUTP = os.path.join(D, "out", "v1", "gamma_post_markets.parquet")
COLS = ["origin", "event_id", "event_slug", "neg_risk_market_id", "tags", "condition_id", "question", "slug", "outcomes", "outcome_prices",
        "clob_token_ids", "volume", "closed", "created", "start", "end_date", "closed_time", "uma_status"]
SCH = pa.schema([(c, pa.float64() if c == "volume" else pa.bool_() if c == "closed" else pa.string()) for c in COLS])
W = pq.ParquetWriter(OUTP, SCH, compression="zstd"); buf = []; seen = set(); n = 0


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def flush():
    global buf
    if buf:
        W.write_table(pa.table({c: [r[c] for r in buf] for c in COLS}, schema=SCH)); buf = []


def add(e, origin):
    global n
    tags = json.dumps([t.get("label") or "" for t in (e.get("tags") or [])])
    for m in e.get("markets") or []:
        cid = (m.get("conditionId") or "").lower()
        if not cid or (origin, cid) in seen:
            continue
        seen.add((origin, cid)); n += 1
        buf.append(dict(origin=origin, event_id=str(e.get("id")), event_slug=e.get("slug"), neg_risk_market_id=m.get("negRiskMarketID") or e.get("negRiskMarketID"),
                        tags=tags, condition_id=cid, question=m.get("question"), slug=m.get("slug"), outcomes=m.get("outcomes"),
                        outcome_prices=m.get("outcomePrices"), clob_token_ids=m.get("clobTokenIds"),
                        volume=num(m.get("volumeNum") if m.get("volumeNum") is not None else m.get("volume")), closed=bool(m.get("closed")),
                        created=m.get("createdAt") or m.get("startDate"), start=m.get("startDate"), end_date=m.get("endDate"),
                        closed_time=m.get("closedTime"), uma_status=m.get("umaResolutionStatus")))
    if len(buf) >= 100000:
        flush()


for p in sorted(glob.glob(os.path.join(SNAP, "page_*.json.gz"))):
    for e in json.load(gzip.open(p, "rt")).get("events") or []:
        add(e, "snapshot")
for p in glob.glob(os.path.join(D, "logs", "gamma_raw", "events", "*.json")):
    d = json.load(open(p))
    for e in (d if isinstance(d, list) else [d]):
        add(e, "case_cache")
flush(); W.close()
import duckdb
print(duckdb.sql(f"SELECT origin, count(*) markets, count(DISTINCT event_id) events FROM '{OUTP}' GROUP BY 1").fetchall())

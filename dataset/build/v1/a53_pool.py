"""PROTOCOL A53 (note to A53): the in-scope case markets and the twin candidate pool after the Polymarket-v1 end, shared by
build/v1/tag_map.py and build/v1/twin_markets_a53.py. The pool (about 5 M Gamma markets before filtering) stays in DuckDB (table `pool`).
Reads out/v1/gamma_post_markets.parquet (build/v1/gamma_post.py), out/hf_market_catalog.parquet, data/markets.csv,
data/placebo_markets.csv, data/twin_markets.csv. No fill, price path or outcome of a case market is read; a candidate's resolution is used
only to require that it resolved (A22)."""
import json, os
import duckdb, pandas as pd

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HF_END = pd.Timestamp(1777374040, unit="s", tz="UTC")
ts = lambda s: pd.to_datetime(s.replace("", None) if hasattr(s, "replace") else s, utc=True, errors="coerce", format="mixed")
GP = os.path.join(D, "out", "v1", "gamma_post_markets.parquet")


def _loads(x):
    try:
        return json.loads(x) if isinstance(x, str) else (x or [])
    except ValueError:
        return []


def load(tmp="/tmp"):
    """Returns (case rows DataFrame, DuckDB connection holding table `pool`)."""
    c = duckdb.connect(); c.sql(f"SET memory_limit='8GB'; SET temp_directory='{tmp}'; SET preserve_insertion_order=false; SET enable_progress_bar=false")
    mk = pd.read_csv(os.path.join(D, "data", "markets.csv"), dtype=str, keep_default_na=False); mk["condition_id"] = mk.condition_id.str.lower()
    pl = pd.read_csv(os.path.join(D, "data", "placebo_markets.csv"), dtype=str, keep_default_na=False)
    tw = pd.read_csv(os.path.join(D, "data", "twin_markets.csv"), dtype=str, keep_default_na=False)
    # in-scope case rows: unmatched for lack of a category, ending after the tape (note to A53)
    nm = tw[tw.relaxation == "not_matched_no_category"][["case_id", "case_condition_id"]]
    cs = nm.merge(mk, left_on=["case_id", "case_condition_id"], right_on=["case_id", "condition_id"])
    cs["end"] = ts(cs.resolved_utc).fillna(ts(cs.deadline_utc))
    cs = cs[cs.end > HF_END].copy()
    cache = c.sql(f"SELECT condition_id, tags, volume FROM '{GP}' WHERE origin = 'case_cache'").df().drop_duplicates("condition_id").set_index("condition_id")
    cs["tags"] = cs.condition_id.map(cache.tags).map(_loads)
    cs["volume_gamma_num"] = cs.condition_id.map(cache.volume)
    excl = pd.DataFrame(dict(v=sorted(set(mk.condition_id) | (set(pl.placebo_condition_id) - {""}))))
    evs = pd.DataFrame(dict(v=sorted(set(mk.event_id) - {""})))
    nr = c.sql(f"SELECT DISTINCT neg_risk_market_id v FROM '{GP}' WHERE condition_id IN (SELECT v FROM excl) AND neg_risk_market_id IS NOT NULL AND neg_risk_market_id <> ''").df()
    sl = pd.DataFrame(dict(s=sorted({s for s in mk.event_slug if s})))
    for name, df in [("excl", excl), ("evs", evs), ("nr", nr), ("sl", sl)]:
        c.register(name, df)
    c.sql(f"""CREATE TABLE pool AS
      WITH s AS (SELECT DISTINCT ON (condition_id) * FROM '{GP}' WHERE origin = 'snapshot'
                   AND outcome_prices IN ('["0", "1"]', '["1", "0"]') AND json_array_length(outcomes) = 2 ORDER BY condition_id, event_id),
           t AS (SELECT *, coalesce(try_cast(closed_time AS TIMESTAMPTZ), try_cast(end_date AS TIMESTAMPTZ)) end_ts,
                        coalesce(try_cast(created AS TIMESTAMPTZ), try_cast(start AS TIMESTAMPTZ)) created_ts FROM s)
      SELECT * FROM t WHERE end_ts > TIMESTAMPTZ '2026-04-28 11:00:40+00' AND created_ts IS NOT NULL
        AND condition_id NOT IN (SELECT DISTINCT lower(condition_id) FROM '{D}/out/hf_market_catalog.parquet')
        AND condition_id NOT IN (SELECT v FROM excl) AND event_id NOT IN (SELECT v FROM evs)
        AND coalesce(neg_risk_market_id, '~') NOT IN (SELECT v FROM nr)
        AND NOT EXISTS (SELECT 1 FROM sl WHERE starts_with(coalesce(t.slug, ''), sl.s))""")
    return cs, c

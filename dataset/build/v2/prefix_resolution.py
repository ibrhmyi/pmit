"""A67: strict prefix-wallet resolution. A published prefix (hex start, optional published hex end; masks such as '****' or '...'
between them) resolves only if exactly ONE wallet (1) starts (and ends) with the published hex, (2) traded in a market the source
names (market_map_v2 rows of that actor_case; else the condition_ids in the wallets row), (3) on the named side (if any), (4) inside
the stated window (if none: first fill of the market up to its precise cut). 0 or >= 2 candidates -> unresolved. Candidates of an
unresolved prefix are never written. No identity is linked.
Inputs: out/v2/tables/wallets_v2_prefix.csv (build/v2/integrate.py), <inputs>/market_map_v2.csv (if frozen), fills parquet glob.
Output: logs/v2_prefix_resolution.csv, out/v2/tables/wallets_v2_prefix_resolved.csv.
Usage: python3 build/v2/prefix_resolution.py <inputs_dir> '<fills parquet glob>' [--dry-run]"""
import os, re, sys
import duckdb, pandas as pd

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
IN, FG = sys.argv[1], sys.argv[2]; DRY = "--dry-run" in sys.argv
T = os.path.join(D, "out", "v2", "tables")
rd = lambda p: pd.read_csv(p, dtype=str, keep_default_na=False)
px = rd(os.path.join(T, "wallets_v2_prefix.csv"))
MM = os.path.join(IN, "market_map_v2.csv")
mm = rd(MM) if os.path.exists(MM) else pd.DataFrame(columns=["actor_case_id", "condition_id"])
mk = rd(os.path.join(D, "data", "markets.csv")); mk["condition_id"] = mk.condition_id.str.lower()
SLUG = {}  # a market the source names by slug: v1 case markets and the v2 market map
for sl, cid in list(zip(mk.get("slug", []), mk.condition_id)) + list(zip(mm.get("market_slug", []), mm.condition_id)):
    if sl and cid:
        SLUG.setdefault(sl.strip().lower(), set()).add(cid.lower())
cut = mk.drop_duplicates("condition_id").set_index("condition_id").t_news_market_utc.to_dict() if "t_news_market_utc" in mk else {}


def parse(p):
    """'0xAf6' -> ('af6', ''); '0xec1f...d325' -> ('ec1f', 'd325'); '0x31a5****...8ed9' -> ('31a5', '8ed9')."""
    s = p.strip().lower()
    s = s[2:] if s.startswith("0x") else s
    parts = [x for x in re.split(r"[^0-9a-f]+", s) if x]
    if not parts:
        return None, None
    return parts[0], (parts[-1] if len(parts) > 1 else "")


rows, res = [], []
con = None if DRY else duckdb.connect()
TS = "ts_unix"
if con is not None:
    con.sql("SET memory_limit='4GB'; SET threads=2")
    TS = "ts" if "ts" in [d[0] for d in con.sql(f"DESCRIBE SELECT * FROM read_parquet('{FG}')").fetchall()] else "ts_unix"  # build fills (ts) or release fills (ts_unix)
for r in px.itertuples():
    pre, suf = parse(r.wallet)
    cids = sorted({c.lower() for c in mm[mm.actor_case_id == r.actor_case_id].condition_id if c} |
                  {c.strip().lower() for c in r.condition_id.split(";") if c.strip()} | SLUG.get(r.market_slug.strip().lower(), set()))
    side = getattr(r, "side", "") or ""
    win0, win1 = getattr(r, "window_start_utc", "") or "", getattr(r, "window_end_utc", "") or ""
    out = dict(actor_case_id=r.actor_case_id, case_id=r.case_id, published=r.wallet, prefix_hex=pre or "", suffix_hex=suf or "",
               wallet_role=r.wallet_role, markets_searched=";".join(cids), n_markets=len(cids), side=side, window_start_utc=win0,
               window_end_utc=win1 or ";".join(sorted({cut.get(c, "") for c in cids} - {""})), n_candidates=None, resolved_wallet="", status="", reason="")
    if not pre:
        out.update(status="unresolved", reason="no hex prefix parsed")
    elif not cids:
        out.update(status="not_attempted", reason="source names no market (A67: not attempted)")
    elif DRY:
        out.update(status="dry_run", reason="fills not read in dry run")
    else:
        q = f"""SELECT DISTINCT f.wallet FROM read_parquet('{FG}') f WHERE f.condition_id IN ({','.join("'" + c + "'" for c in cids)})
                AND starts_with(f.wallet, '0x{pre}') {f"AND ends_with(f.wallet, '{suf}')" if suf else ""}
                {f"AND lower(f.outcome_label) = '{side.lower()}'" if side else ""}
                {f"AND f.{TS} >= epoch(TIMESTAMPTZ '{win0}')" if win0 else ""}
                {f"AND f.{TS} < epoch(TIMESTAMPTZ '{win1}')" if win1 else ""}"""
        if not win1:  # A67: default window = market's first fill up to its precise cut
            q += f" AND f.{TS} < coalesce((SELECT epoch(min(t)) FROM (VALUES " + ",".join(
                f"('{c}', TIMESTAMPTZ '{cut[c]}')" for c in cids if cut.get(c)) + ") v(c, t) WHERE v.c = f.condition_id), 9e18)" if any(cut.get(c) for c in cids) else ""
        cand = [x[0] for x in con.sql(q).fetchall()]
        out["n_candidates"] = len(cand)
        if len(cand) == 1:
            out.update(status="resolved", resolved_wallet=cand[0], reason="exactly one wallet meets every A67 criterion")
            res.append(dict(wallet=cand[0], actor_case_id=r.actor_case_id, case_id=r.case_id, wallet_role=r.wallet_role,
                            source=f"A67 prefix match of {r.wallet}", url=r.url))
        else:
            out.update(status="unresolved", reason=f"{len(cand)} candidates (A67 needs exactly 1)")
    rows.append(out)
pd.DataFrame(rows).to_csv(os.path.join(D, "logs", "v2_prefix_resolution_dryrun.csv" if DRY else "v2_prefix_resolution.csv"), index=False)
(None if DRY else pd.DataFrame(res, columns=["wallet", "actor_case_id", "case_id", "wallet_role", "source", "url"]).to_csv(os.path.join(T, "wallets_v2_prefix_resolved.csv"), index=False))
print(pd.DataFrame(rows)[["actor_case_id", "published", "n_markets", "n_candidates", "status"]].to_string())

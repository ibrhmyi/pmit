"""Phase F quality gates for the PMITC release packages. Run from dataset/:
    python3 -m pytest -q tests                              (release/, all files)
    PMITC_RELEASE=release_safe python3 -m pytest -q tests   (release_safe/, without data_api_v2 fill files)
Reads <package>/data, <package>/MANIFEST.json and the source CSVs. Each test names the gate it implements.
"""
import glob, hashlib, json, os, re, sys
import duckdb, pandas as pd, pyarrow.parquet as pq, pytest

D = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PKG = os.path.join(D, os.environ.get("PMITC_RELEASE", "release"))
R = os.path.join(PKG, "data")
MAN = json.load(open(os.path.join(PKG, "MANIFEST.json")))
WITHHELD = set(MAN.get("withheld_sources", []))  # release_safe: {"data_api_v2"}
sys.path.insert(0, os.path.join(D, "build", "v1"))
from schema import TABLES  # noqa

ARROW = {"string": "string", "int64": "int64", "float64": "double", "bool": "bool", "timestamp": "timestamp[s, tz=UTC]", "date": "date32[day]"}
ADDR = re.compile(r"^0x[0-9a-f]{40}$")
SINGLE = [t for t in TABLES if t != "fills"]


def load(t, cols=None, filters=None):
    if t == "fills":
        return duckdb.sql(f"SELECT {', '.join(cols) if cols else '*'} FROM read_parquet('{R}/fills_part*.parquet')")
    return pd.read_parquet(os.path.join(R, f"{t}.parquet"), columns=cols, filters=filters)


def distinct(t, cols, where="true"):
    return duckdb.sql(f"SELECT DISTINCT {', '.join(cols)} FROM read_parquet('{R}/{t}.parquet') WHERE {where}").df()


def files_of(t):
    return sorted(glob.glob(os.path.join(R, "fills_part*.parquet"))) if t == "fills" else [os.path.join(R, f"{t}.parquet")]


@pytest.mark.parametrize("t", list(TABLES))
def test_schema_dtypes_and_columns(t):
    """Schema: explicit dtypes, snake_case, one CODEBOOK entry per column."""
    want = [(c["name"], ARROW[c["dtype"]]) for c in TABLES[t]["cols"]]
    for f in files_of(t):
        got = [(x.name, re.sub(r"timestamp\[(s|ms|us|ns), tz=UTC\]", "timestamp[s, tz=UTC]", str(x.type))) for x in pq.read_schema(f)]
        assert got == want, f
    assert all(re.fullmatch(r"[a-z][a-z0-9_@]*", c["name"]) for c in TABLES[t]["cols"])
    cb = open(os.path.join(PKG, "docs", "CODEBOOK.md")).read()
    for c in TABLES[t]["cols"]:
        assert f"| `{c['name']}` |" in cb.split(f"## {t}\n")[1].split("\n## ")[0], (t, c["name"])


@pytest.mark.parametrize("t", SINGLE)
def test_allowed_values_and_no_empty_strings(t):
    """Checked column by column in DuckDB (positions has ~18 M rows; pandas would not fit the memory limit)."""
    src = f"read_parquet('{files_of(t)[0]}')"
    for c in TABLES[t]["cols"]:
        if c["dtype"] != "string":
            continue
        n = c["name"]
        assert duckdb.sql(f"SELECT count(*) FROM {src} WHERE {n} = ''").fetchall()[0][0] == 0, (t, n, "empty string instead of NULL")
        # v1.5.0: cases.platform and cases.family join the gate (';'-joined tokens); v1.5.1 (A65): claims.platform joins too;
        # claims.family keeps its source text (claims are not edited)
        if c["allowed"] and not (t != "cases" and n == "family") and not (t not in ("cases", "claims") and n == "platform"):
            vals = [r[0] for r in duckdb.sql(f"SELECT DISTINCT {n} FROM {src} WHERE {n} IS NOT NULL").fetchall()]
            vals = {tok for v in vals for tok in (v.split(";") if n in ("label_family", "platform", "family") else [v])}
            bad = vals - set(c["allowed"].split(";"))
            assert not bad, (t, n, bad)


@pytest.mark.parametrize("t", list(TABLES))
def test_primary_keys_unique(t):
    pk = [c["name"] for c in TABLES[t]["cols"] if c["pk"]]
    if not pk:
        pytest.skip("no primary key declared")
    if t == "fills":
        n, u = duckdb.sql(f"SELECT count(*), count(DISTINCT leg_id) FROM read_parquet('{R}/fills_part*.parquet')").fetchall()[0]
        assert n == u
    else:
        k = ", ".join(pk)
        assert duckdb.sql(f"SELECT count(*) FROM (SELECT {k} FROM read_parquet('{files_of(t)[0]}') GROUP BY ALL HAVING count(*) > 1)").fetchall()[0][0] == 0


def test_foreign_keys():
    cases = set(load("cases").case_id)
    assert set(load("claims").case_id) <= cases
    assert set(load("wallets").case_id) <= cases
    mk = load("markets"); mkeys = set(zip(mk.case_id, mk.condition_id))
    ep = load("episodes"); assert set(zip(ep.case_id, ep.condition_id)) <= mkeys
    ct = load("controls"); assert set(ct.episode_id) <= set(ep.episode_id.dropna())
    pos = distinct("positions", ["market_set", "case_id", "condition_id"])
    assert set(map(tuple, pos[pos.market_set == "case"][["case_id", "condition_id"]].values)) <= mkeys
    pl = load("placebo_markets"); assert set(pos[pos.market_set == "placebo"].condition_id) <= set(pl.placebo_condition_id.dropna())
    tw = load("twin_markets"); assert set(pos[pos.market_set == "twin"].condition_id) <= set(tw.twin_condition_id.dropna())
    assert set(zip(tw.case_id, tw.case_condition_id)) <= mkeys and set(zip(pl.case_id, pl.case_condition_id)) <= mkeys
    hn = load("hard_negatives"); assert set(hn.case_id) <= cases
    wk = set(zip(load("wallets").wallet, load("wallets").case_id))
    lk = load("claim_wallet_links"); assert set(lk.claim_id) <= set(load("claims").claim_id) and set(zip(lk.wallet, lk.case_id)) <= wk
    assert set(load("cases").case_id) == cases and set(mk.case_id) <= cases
    assert set(load("contradictions").claim_id) <= set(load("claims").claim_id)
    if "kalshi_markets" in TABLES:  # v2.0 (A66, A68)
        km = load("kalshi_markets"); assert set(km.case_id) <= cases
        kmm = load("kalshi_market_minutes")
        if "market_set" in kmm.columns:  # v2.1 (A75): twin / placebo bars belong to a kalshi_comparison_markets row
            kc = load("kalshi_comparison_markets"); assert set(zip(kc.case_id, kc.case_ticker)) <= set(zip(km.case_id, km.ticker))
            o = kmm[kmm.market_set != "case"]; assert set(zip(o.case_id, o.ticker, o.market_set)) <= set(zip(kc.case_id, kc.comparison_ticker, kc.market_set))
            kmm = kmm[kmm.market_set == "case"]
        assert set(zip(kmm.case_id, kmm.ticker)) <= set(zip(km.case_id, km.ticker))
        ag = load("aggregate_disclosures"); assert set(ag.related_case_id.dropna()) <= cases
        cs = load("cases"); assert set(cs.split_from_case_id.dropna()) <= cases


def test_v2_kalshi_market_level_only():
    """A68: no trader or account identifier column in the Kalshi tables; Yes prices in [0, 1]; Kalshi markets never in wallet-level tables."""
    if "kalshi_markets" not in TABLES:
        pytest.skip("v1 schema")
    bad = re.compile(r"(trader|account|user|member|owner|customer|participant|counterparty|kyc|email|wallet)", re.I)
    for t in [x for x in ["kalshi_markets", "kalshi_market_minutes", "kalshi_comparison_markets"] if x in TABLES]:
        assert not [c["name"] for c in TABLES[t]["cols"] if bad.search(c["name"])], t
    m = load("kalshi_market_minutes")
    for c in ["open_yes_price_usd", "high_yes_price_usd", "low_yes_price_usd", "close_yes_price_usd", "vwap_yes_price_usd"]:
        assert m[c].dropna().between(0, 1).all(), c
    tick = set(load("kalshi_markets").ticker)
    assert not tick & set(load("markets").condition_id)
    if "kalshi_comparison_markets" in TABLES:  # A75: a case market is never a twin or placebo; each comparison is used once
        kc = load("kalshi_comparison_markets")
        assert not tick & set(kc.comparison_ticker) and not kc.comparison_ticker.duplicated().any()


def test_v21_funding_tables_descriptive_only():
    """A74: funding_edges / wallet_funding cover labelled wallets only, use lowercase addresses, and feed no benchmark model or score."""
    if "funding_edges" not in TABLES:
        pytest.skip("v2.0 schema")
    fe, wf, w = load("funding_edges"), load("wallet_funding"), load("wallets")
    assert fe.wallet_from.str.fullmatch(ADDR).all() and fe.wallet_to.str.fullmatch(ADDR).all() and wf.wallet.str.fullmatch(ADDR).all()
    assert set(zip(wf.wallet, wf.case_id)) <= set(zip(w.wallet, w.case_id))
    assert (wf.label_strict | wf.label_standard | wf.label_broad).all()
    assert (fe.amount_usdc > 0).all() and set(fe.token) <= {"USDC", "USDC.e", "POL"}
    bench = open(os.path.join(PKG, "benchmarks", "pmitc_bench.py")).read()
    assert not re.search(r"funding_edges|wallet_funding|bet_share_of_deposit|hours_funding_to_first_trade", bench)


def test_v2_labels_only_in_positive_cases():
    """A66: only is_positive cases carry positive labels; non_positive_case wallets are never labels or controls."""
    cs = load("cases")
    if "is_positive" not in cs.columns:
        pytest.skip("v1 schema")
    nonpos = set(cs[cs.is_positive == False].case_id)  # noqa: E712
    w = load("wallets")
    assert not w[w.case_id.isin(nonpos) & (w.label_broad | w.label_standard | w.label_strict)].shape[0]
    npw = set(w[w.polarity == "non_positive_case"].wallet)
    assert not (set(load("controls").wallet) & npw)


def test_every_wallet_in_fills_or_flagged():
    w = load("wallets")
    seen = {r[0] for r in duckdb.sql(f"SELECT DISTINCT wallet FROM read_parquet('{R}/fills_part*.parquet')").fetchall()}
    if WITHHELD:  # wallets whose only fills are in withheld files still appear in positions (derived aggregates)
        seen |= set(distinct("positions", ["wallet"]).wallet) | set(MAN.get("wallets_confirmed_only_by_withheld_sources", []))
    missing = w[~w.wallet.isin(seen)]
    assert (missing.trade_confirmed == False).all(), missing[["wallet", "case_id"]]  # noqa: E712


def test_address_format():
    """40 hex chars, lower case, in address columns; prefixes only in claims.subject / free text."""
    for t, cols in [("wallets", ["wallet"]), ("positions", ["wallet"]), ("episodes", ["wallet"]), ("controls", ["wallet"]), ("weak_labels", ["wallet"]), ("edges", ["src", "dst"])]:
        df = load(t, cols)
        for c in cols:
            s = df[c].dropna(); bad = s[~s.str.match(ADDR)]
            assert bad.empty, (t, c, bad.head().tolist())
    n_bad = duckdb.sql(f"""SELECT count(*) FROM read_parquet('{R}/fills_part*.parquet')
                          WHERE NOT regexp_full_match(wallet, '0x[0-9a-f]{{40}}')""").fetchall()[0][0]
    assert n_bad == 0
    for c in ["condition_id"]:
        s = load("markets")[c]; assert s.str.match(r"^0x[0-9a-f]{64}$").all()


NAMES = {x.strip() for x in open(os.path.join(D, "tests", "name_hashes.txt")) if x.strip() and not x.startswith("#")}


def ngrams(v, k=3):
    w = re.findall(r"[a-z]+", v.lower())
    return {" ".join(w[i:i + n]) for n in range(1, k + 1) for i in range(len(w) - n + 1)}
FREE = {"aggregate_disclosures": ["statement", "discloser_or_source", "notes"], "kalshi_markets": ["title"], "cases": ["title", "status_note", "charge_basis"], "claims": ["subject", "claim_text", "source_name", "notes"], "wallets": ["handle", "notes", "source"],
        "markets": ["question", "reason"], "contradictions": ["evidence", "claimed_value", "observed_value"], "edges": ["source"]}


def test_no_personal_names():
    """Name-list test on every free-text column (URLs excluded: official file names and slugs may carry names)."""
    hits = []
    for t, cols in FREE.items():
        df = load(t)
        for c in cols:
            for v in df[c].dropna():
                for g in ngrams(v):
                    if hashlib.sha256(g.encode()).hexdigest() in NAMES:
                        hits.append((t, c, v[:80]))
    assert not hits, hits


def test_name_surname_pattern_reviewed():
    """Regex 'Name Surname' hits must all be in tests/name_review.csv (reviewed by hand: public figures, outlets, places)."""
    rev = pd.read_csv(os.path.join(D, "tests", "name_review.csv"), dtype=str)
    ok = set(rev.phrase)
    pat = re.compile(r"\b[A-Z][a-z]+(?: [A-Z][a-z]+)+\b")
    new = set()
    for t, cols in FREE.items():
        df = load(t)
        for c in cols:
            for v in df[c].dropna():
                new |= {m for m in pat.findall(v) if m not in ok}
    assert not new, sorted(new)


@pytest.mark.parametrize("v", ["day", "precise"])
def test_no_pre_news_feature_uses_post_news_fill(v):
    """Leakage: positions/episodes/controls pre features only use fills before the cut (both versions)."""
    p = load("positions", ["t_news_version", "first_buy_unix", "last_buy_unix", "t_cut_unix", "first_fill_in_market_unix"])
    p = p[p.t_news_version == v]
    assert (p.first_buy_unix < p.t_cut_unix).all() and (p.last_buy_unix < p.t_cut_unix).all() and (p.first_fill_in_market_unix < p.t_cut_unix).all()
    e = load("episodes"); e = e[e.t_news_version == v]
    assert (e.hours_first_buy_to_tnews.dropna() > 0).all() and (e.hours_last_buy_to_tnews.dropna() > 0).all()
    # recompute buy_usdc_pre for documented positions from fills with ts < cut
    pp = load("positions", ["market_set", "case_id", "condition_id", "asset_id", "wallet", "t_news_version", "t_cut_unix", "buy_usdc_pre", "is_documented"],
              filters=[("t_news_version", "==", v), ("is_documented", "==", True)])
    if WITHHELD:  # only positions whose pre-cut legs are all in shipped files can be recomputed
        src = load("positions", ["market_set", "case_id", "condition_id", "asset_id", "wallet", "t_news_version", "source_pre"], filters=[("is_documented", "==", True)])
        pp = pp.merge(src, on=["market_set", "case_id", "condition_id", "asset_id", "wallet", "t_news_version"])
        pp = pp[pp.source_pre == "hf_polymarket_v1"].drop(columns="source_pre")
    con = duckdb.connect(); con.register("pp", pp)
    d = con.sql(f"""WITH f AS (SELECT condition_id, wallet, ts_unix, econ_asset_id a, econ_size_usdc u FROM read_parquet('{R}/fills_part*_case_*.parquet') WHERE econ_side = 'BUY'
                               UNION ALL  -- A34.1: the inferred BUY part of a partial sell
                               SELECT condition_id, wallet, ts_unix, econ_excess_asset_id, econ_excess_size_usdc FROM read_parquet('{R}/fills_part*_case_*.parquet') WHERE econ_excess_shares > 0)
                    SELECT pp.buy_usdc_pre, sum(f.u) re FROM pp JOIN f
                    ON f.condition_id = pp.condition_id AND f.a = pp.asset_id AND f.wallet = pp.wallet AND f.ts_unix < pp.t_cut_unix
                    GROUP BY pp.case_id, pp.condition_id, pp.asset_id, pp.wallet, pp.buy_usdc_pre""").df()
    assert len(d) == len(pp) and ((d.buy_usdc_pre - d.re).abs() < 1e-6 * (1 + d.re)).all()


def test_manifest_hashes():
    """Rebuild test (final stage): every file's SHA-256 matches MANIFEST.json (rebuild with build/v1/tables.py reproduces them)."""
    for f in MAN["files"]:
        p = os.path.join(PKG, f["path"])
        h = hashlib.sha256(open(p, "rb").read()).hexdigest()
        assert h == f["sha256"], f["path"]


def test_fill_counts_reconcile():
    log = pd.read_csv(os.path.join(D, "logs", "fills_counts_by_case.csv"))
    log = log[~log.source.isin(WITHHELD)]
    mk = load("markets")[["case_id", "condition_id"]]
    con = duckdb.connect(); con.register("mk", mk)
    got = con.sql(f"""SELECT mk.case_id, f.source, count(*) legs FROM mk JOIN read_parquet('{R}/fills_part*_case_*.parquet') f USING (condition_id)
                      GROUP BY 1, 2""").df()
    m = log.merge(got, on=["case_id", "source"], how="outer", suffixes=("_log", "_rel"))
    assert (m.legs_log == m.legs_rel).all(), m[m.legs_log != m.legs_rel]


def test_amount_checks_recorded():
    a = pd.read_csv(os.path.join(D, "logs", "amount_checks.csv"))
    cx = load("contradictions")
    assert set(a[a.over_10pct].claim_id) <= set(cx[cx.phase == "run7_amount_check"].claim_id)


def test_no_bytecode_in_package():
    """R3: no __pycache__ or .pyc in the package or its manifest."""
    assert not [p for p in glob.glob(os.path.join(PKG, "**", "*"), recursive=True) if "__pycache__" in p or p.endswith(".pyc")]
    assert not [f for f in MAN["files"] if "__pycache__" in f["path"] or f["path"].endswith(".pyc")]


def test_rule_output_not_a_wallet_label():
    """A17: no L4_coordinated rows in wallets; the rule output lives in positions / weak_labels."""
    w = load("wallets")
    assert not (w.label_tier == "L4_coordinated").any()
    assert (w.is_documented == ((w.polarity == "suspected") & w.trade_confirmed & (w.label_family == "informed_trading"))).all()  # A19


def test_withheld_sources_absent():
    for s in WITHHELD:
        assert not glob.glob(os.path.join(R, f"fills_part*_{s}.parquet"))
        assert duckdb.sql(f"SELECT count(*) FROM read_parquet('{R}/fills_part*.parquet') WHERE source = '{s}'").fetchall()[0][0] == 0


def test_label_sets_nested():
    """A20: strict <= standard <= broad = is_documented, in wallets, episodes and positions."""
    for t in ["wallets", "episodes", "positions"]:
        d = load(t, ["label_strict", "label_standard", "label_broad"] + (["is_documented"] if t != "episodes" else []))
        assert (~d.label_strict | d.label_standard).all() and (~d.label_standard | d.label_broad).all(), t
        if t != "episodes":
            assert (d.label_broad == d.is_documented).all(), t


def test_hard_negatives_are_never_positives():
    p = load("positions", ["hard_negative", "is_documented", "coordinated_rule_fired"])
    assert not (p.hard_negative & (p.is_documented | p.coordinated_rule_fired)).any()
    w = load("wallets"); assert not (w.hard_negative & w.label_broad).any()


def test_api_rows_have_null_role_fields():
    """A24: one fills schema; fields a source lacks are NULL with role_fields_available = false."""
    bad = duckdb.sql(f"""SELECT count(*) FROM read_parquet('{R}/fills_part*.parquet') WHERE (source = 'data_api_v2') AND
                         (role_fields_available OR wallet_role IS NOT NULL OR aggressor_side IS NOT NULL OR maker IS NOT NULL OR taker IS NOT NULL OR fee_usdc IS NOT NULL)""").fetchall()[0][0]
    assert bad == 0
    assert duckdb.sql(f"SELECT count(*) FROM read_parquet('{R}/fills_part*.parquet') WHERE source = 'hf_polymarket_v1' AND NOT role_fields_available").fetchall()[0][0] == 0


def test_no_duplicates_at_source_boundary():
    """A24: no Data API case row at or before the Polymarket-v1 end for a market in Polymarket-v1; no cross-source twins within 60 s."""
    if WITHHELD:
        pytest.skip("Data API rows withheld in this package")
    q = f"read_parquet('{R}/fills_part*.parquet')"
    early = duckdb.sql(f"""SELECT count(*) FROM {q} a WHERE a.source = 'data_api_v2' AND a.market_set = 'case' AND a.ts_unix <= 1777374040
                           AND a.condition_id IN (SELECT DISTINCT condition_id FROM {q} WHERE source = 'hf_polymarket_v1')""").fetchall()[0][0]
    assert early == 0
    dup = duckdb.sql(f"""WITH a AS (SELECT * FROM {q} WHERE source = 'data_api_v2' AND ts_unix BETWEEN 1777374040 - 3600 AND 1777374040 + 3600),
                              h AS (SELECT * FROM {q} WHERE source = 'hf_polymarket_v1' AND ts_unix BETWEEN 1777374040 - 3600 AND 1777374040 + 3600)
                         SELECT count(*) FROM a JOIN h ON a.condition_id = h.condition_id AND a.wallet = h.wallet AND a.wallet_side = h.wallet_side
                              AND abs(a.usdc - h.usdc) < 0.01 AND abs(a.ts_unix - h.ts_unix) <= 60""").fetchall()[0][0]
    assert dup == 0


UNIT = re.compile(r"(usdc|usd|shares|utc|unix|hours|days|minutes|price|share|rate|ratio|score|rank|decile|seq|number|year|hour_of_day|win_rate|cv_ratio)")


@pytest.mark.parametrize("t", list(TABLES))
def test_numeric_columns_carry_units(t):
    """A24: numeric amount, size, price, time or duration columns name their unit; counts start with n_."""
    bad = [c["name"] for c in TABLES[t]["cols"] if c["dtype"] in ("int64", "float64") and not c["name"].startswith("n_") and not UNIT.search(c["name"])
           and not c["name"].startswith(("f2_", "gate1_", "f5_"))]
    assert not bad, (t, bad)


def test_market_cut_not_after_sourced_case_time():
    """A25/A25.1: per-market cuts never fall after the case's sourced exact time nor after the day-level case date ends."""
    m = load("markets", ["case_id", "condition_id", "t_news_market_source_case", "question", "t_news_precision", "t_news_utc", "t_news_precise_utc", "t_news_precise_precision", "t_news_market_utc", "t_news_market_day_utc", "t_news_market_method"])
    m = m[m.t_news_market_utc.notna()]
    # A25.1 / A36.1: never later than the sourced exact time of the case the market's time comes from (A79: per market, as A71 sets it per question group)
    src = m.set_index(["case_id", "condition_id"])[["t_news_precise_utc", "t_news_precise_precision"]]
    k = pd.MultiIndex.from_arrays([m.t_news_market_source_case, m.condition_id])
    sp = src.t_news_precise_utc.reindex(k).set_axis(m.index); spp = src.t_news_precise_precision.reindex(k).set_axis(m.index)
    sourced = spp != "day_fallback"
    assert (m[sourced].t_news_market_utc <= sp[sourced]).all()
    dl = m[m.t_news_market_method == "market_deadline"]
    assert (dl.t_news_precision != "day").all() and (dl.t_news_market_utc >= dl.t_news_utc).all()  # A25 rule 2: only inside a coarse date
    dq = re.compile(r"\b(?:by|before)\s+(?:january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec|end of|\d{4}|q[1-4])", re.I)
    assert not m[(m.t_news_market_method == "scheduled_start") & m.question.fillna("").str.contains(dq)].shape[0]  # A25.2
    ct = m.t_news_market_method == "case_time"  # A36.1: the case time of the case the market's time comes from
    assert (m[ct].t_news_market_utc <= sp[ct]).all()


def test_positions_use_market_cut():
    """A25: positions' cut is the market's own cut in both versions."""
    m = load("markets", ["case_id", "condition_id", "t_news_market_utc", "t_news_market_day_utc"])
    p = distinct("positions", ["market_set", "case_id", "condition_id", "t_news_version", "t_cut_unix"], "market_set = 'case'").drop_duplicates(["case_id", "condition_id", "t_news_version"]).merge(m, on=["case_id", "condition_id"])
    exp = p.t_news_market_utc.where(p.t_news_version == "precise", p.t_news_market_day_utc)
    assert len(p) and (exp.map(lambda x: int(x.timestamp())).values == p.t_cut_unix.values).all()


def test_strict_requires_prenews_buy():
    """A26: every label_strict wallet bought before a case market's precise cut; strict_no_prenews is disjoint from strict and within standard."""
    w = load("wallets", ["wallet", "label_strict", "label_standard", "strict_no_prenews"])
    assert not (w.label_strict & w.strict_no_prenews).any() and (~w.strict_no_prenews | w.label_standard).all()
    pre = set(distinct("positions", ["wallet"], "market_set = 'case' AND t_news_version = 'precise' AND is_directional_position").wallet)  # A34.2
    assert set(w[w.label_strict].wallet) <= pre


def test_control_designs():
    """A27: three control designs; suspected episodes identical across designs; age-matched controls share the episode's age band."""
    e = load("episodes", ["t_news_version", "control_design", "role", "episode_id"])
    assert set(e.control_design) == {"standard", "age_matched", "winrate_matched", "open"}
    s = e[e.role.isin(["suspected", "labelled_other_position"])].groupby(["t_news_version", "control_design"]).episode_id.apply(frozenset)
    for v in ["day", "precise"]:
        assert s[v]["standard"] == s[v]["age_matched"] == s[v]["winrate_matched"] == s[v]["open"]


def test_label_sets_exclude_non_informed_families():
    """A19/A28: only informed_trading wallets carry a label set."""
    w = load("wallets", ["label_family", "label_broad"])
    assert (w[w.label_broad].label_family == "informed_trading").all()


def test_relaxed_band_only_in_banded_designs():
    """A33: relaxed_band only on control rows of age_matched / winrate_matched."""
    e = load("episodes", ["control_design", "role", "relaxed_band"])
    assert not e[e.role == "suspected"].relaxed_band.any()
    assert not e[e.control_design.isin(["standard", "open"])].relaxed_band.any()
    c = load("controls", ["control_design", "relaxed_band"])
    assert not c[c.control_design.isin(["standard", "open"])].relaxed_band.any()


def test_t_news_reliable():
    """A29.1: per market; false only for a deadline-rule time; episodes carry their market's flag; placebo/twin rows their case market's."""
    m = load("markets", ["case_id", "condition_id", "t_news_reliable", "t_news_market_method", "t_news_deadline_rule_utc", "t_news_market_utc", "t_news_precision", "t_news_precise_precision"])
    coarse = (m.t_news_market_method == "case_time") & m.t_news_precision.isin(["month", "quarter", "year", "range"]) & (m.t_news_precise_precision == "day_fallback")
    assert (m.t_news_reliable == ((m.t_news_market_method != "market_deadline") & ~coarse)).all()  # A29.1, A29.2
    dl = m[m.t_news_market_method == "market_deadline"]
    assert (dl.t_news_deadline_rule_utc == dl.t_news_market_utc).all() and m[m.t_news_market_method != "market_deadline"].t_news_deadline_rule_utc.isna().all()
    rel = dict(zip(zip(m.case_id, m.condition_id), m.t_news_reliable))
    e = load("episodes", ["case_id", "condition_id", "t_news_reliable"]).drop_duplicates()
    assert (e.t_news_reliable.values == [rel.get(k, True) for k in zip(e.case_id, e.condition_id)]).all()
    for t in ["positions", "market_minutes"]:
        d = duckdb.sql(f"SELECT DISTINCT case_id, condition_id, t_news_reliable FROM read_parquet('{R}/{t}.parquet') WHERE market_set = 'case'").df()
        assert (d.t_news_reliable.values == [rel.get(k, True) for k in zip(d.case_id, d.condition_id)]).all(), t
        assert duckdb.sql(f"SELECT count(*) FROM (SELECT market_set, case_id, condition_id FROM read_parquet('{R}/{t}.parquet') GROUP BY ALL HAVING count(DISTINCT t_news_reliable) > 1)").fetchall()[0][0] == 0, t


def test_scheduled_starts_before_close():
    """A30: every scheduled-start cut is in logs/scheduled_start_check.csv with a close after it."""
    ck = pd.read_csv(os.path.join(D, "logs", "scheduled_start_check.csv"))
    m = load("markets", ["case_id", "condition_id", "t_news_market_method"])
    s = m[m.t_news_market_method == "scheduled_start"].merge(ck, on=["case_id", "condition_id"], how="left")
    assert s.decision.eq("scheduled_start").all() and (pd.to_datetime(s.scheduled_start_utc) < pd.to_datetime(s.close_utc)).all()
    bad = ck[ck.disagreement.astype(str) == "True"]
    assert not set(zip(bad.case_id, bad.condition_id)) & set(zip(s.case_id, s.condition_id))


def test_links_only_from_alleging_claims():
    """A31: claim_wallet_links only from claims with stance alleges or confirms."""
    L = load("claim_wallet_links", ["claim_id"]); c = load("claims", ["claim_id", "stance"])
    assert set(L.claim_id) <= set(c[c.stance.isin(["alleges", "confirms"])].claim_id)


def test_few_fold_results_have_no_headline_number():
    """A32: below 6 folds the summary carries fold values and min/max, no mean or SD."""
    B = json.load(open(os.path.join(PKG, "benchmarks", "baselines.json")))
    n = 0
    for v in ["precise", "day"]:
        for s_ in B["label_sets"]:
            tasks = [(t, r) for t, r in B[v][s_].items() if t != "wallet_level"] + list(B[v][s_].get("wallet_level", {}).items())  # A35 secondary block
            for t, r in tasks:
                for m, x in r["summary"].items():
                    if x["n_loco_folds"] < B["min_folds_for_summary"]:
                        assert "loco_mean" not in x and "loco_sd" not in x and "fold_values" in x, (v, s_, t, m); n += 1
    assert n > 0


def test_econ_view_consistent():
    """A34: econ columns equal the raw ones except on inferred legs, which are raw SELLs re-read as BUYs of the other token at 1 - p."""
    q = f"read_parquet('{R}/fills_part*.parquet')"
    bad = duckdb.sql(f"""SELECT count(*) FROM {q} WHERE (NOT econ_inferred AND NOT econ_partial AND (econ_side <> wallet_side OR econ_asset_id <> asset_id OR abs(econ_size_usdc - usdc) > 1e-6))
                          OR (econ_partial AND (wallet_side <> 'SELL' OR econ_side <> 'SELL' OR econ_inferred OR NOT (econ_excess_shares > 0 AND econ_excess_shares < shares)
                              OR econ_excess_asset_id = asset_id OR abs(econ_excess_size_usdc - econ_excess_shares * (1 - price_usdc)) > 1e-6
                              OR abs(econ_size_usdc - (shares - econ_excess_shares) * price_usdc) > 1e-6))
                          OR (econ_inferred AND (wallet_side <> 'SELL' OR econ_side <> 'BUY' OR econ_asset_id = asset_id
                              OR abs(econ_price_usdc - (1 - price_usdc)) > 1e-9 OR abs(econ_size_usdc - shares * (1 - price_usdc)) > 1e-6))""").fetchall()[0][0]
    assert bad == 0
    p = load("positions", ["buy_usdc_pre", "econ_inferred_buy_usdc_pre", "raw_view_prenews_buy"])
    assert (p.econ_inferred_buy_usdc_pre <= p.buy_usdc_pre + 1e-6).all()
    assert p[~p.raw_view_prenews_buy].econ_inferred_buy_usdc_pre.gt(0).all()  # econ-only positions come from inferred legs


def test_directional_positions():
    """A34.2: at most one directional token per (wallet, market, version); it has directional shares; full sets never negative; FIFO cost within bounds."""
    q = f"read_parquet('{R}/positions.parquet')"
    assert duckdb.sql(f"""SELECT count(*) FROM (SELECT market_set, case_id, condition_id, t_news_version, wallet FROM {q} WHERE is_directional_position
                          GROUP BY ALL HAVING count(*) > 1)""").fetchall()[0][0] == 0
    bad = duckdb.sql(f"""SELECT count(*) FROM {q} WHERE (is_directional_position AND NOT directional_shares_pre > 1e-6) OR full_sets_pre_shares < 0
                          OR directional_cost_usdc_pre < -1e-6 OR directional_cost_usdc_pre > directional_shares_pre + 1e-6
                          OR (NOT is_directional_position AND directional_cost_usdc_pre <> 0)""").fetchall()[0][0]
    assert bad == 0


def test_market_maker_flag_consistent():
    """A34.1: is_market_maker is the same reporting flag in positions and weak_labels."""
    w = duckdb.sql(f"SELECT wallet, is_market_maker FROM read_parquet('{R}/weak_labels.parquet') WHERE is_market_maker").df()
    p = duckdb.sql(f"SELECT DISTINCT wallet, is_market_maker FROM read_parquet('{R}/positions.parquet')").df()
    allw = duckdb.sql(f"SELECT wallet FROM read_parquet('{R}/weak_labels.parquet')").df()  # weak_labels covers Polymarket-v1 wallets only
    assert duckdb.sql("SELECT count(*) FROM p WHERE is_market_maker AND wallet IN (SELECT wallet FROM allw) AND wallet NOT IN (SELECT wallet FROM w)").fetchall()[0][0] == 0
    assert p.groupby("wallet").is_market_maker.nunique().max() == 1


def test_directional_entry_columns():
    """A34.3: entry columns only on directional positions, and always before the cut."""
    q = f"read_parquet('{R}/positions.parquet')"
    bad = duckdb.sql(f"""SELECT count(*) FROM {q} WHERE (is_directional_position AND (directional_first_buy_utc IS NULL OR NOT directional_hours_first_buy_to_cut > 0
                              OR epoch(directional_first_buy_utc) >= t_cut_unix OR directional_vwap_price_usdc_pre NOT BETWEEN 0 AND 1))
                          OR (NOT is_directional_position AND (directional_first_buy_utc IS NOT NULL OR directional_vwap_price_usdc_pre IS NOT NULL))""").fetchall()[0][0]
    assert bad == 0
    e = load("episodes", ["role", "directional_first_buy_utc", "directional_hours_first_buy_to_cut"])  # every episode row is a directional position
    assert e.directional_first_buy_utc.notna().all() and (e.directional_hours_first_buy_to_cut > 0).all()



def test_one_cut_per_market():
    """A36: one news time per condition_id and version, in markets and in case positions."""
    m = load("markets", ["condition_id", "t_news_market_utc", "t_news_market_day_utc"])
    assert m.groupby("condition_id").t_news_market_utc.nunique().max() == 1 and m.groupby("condition_id").t_news_market_day_utc.nunique().max() == 1
    assert duckdb.sql(f"""SELECT count(*) FROM (SELECT condition_id, t_news_version FROM read_parquet('{R}/positions.parquet') WHERE market_set = 'case'
                          GROUP BY ALL HAVING count(DISTINCT t_cut_unix) > 1)""").fetchall()[0][0] == 0


def test_splits_by_connected_group():
    """A37: no condition_id or Gamma event in both train and test, nor in two leave-one-group-out folds."""
    sp = pd.read_csv(os.path.join(PKG, "benchmarks", "splits.csv"))
    m = load("markets", ["case_id", "condition_id", "event_id"]).merge(sp, on="case_id")
    for k in ["condition_id", "event_id"]:
        x = m[m[k].notna()]
        assert x.groupby(k).split.nunique().max() == 1, k
        assert x.groupby(k).group_id.nunique().max() == 1, k
    c = load("cases", ["case_id", "benchmark_split", "benchmark_group_id"]).merge(sp, on="case_id")
    assert (c.benchmark_split == c.split).all() and (c.benchmark_group_id == c.group_id).all()


STRING_SKIP = re.compile(r"(url|_id$|^wallet$|^address|^src$|^dst$|^maker$|^taker$|^tx_hash$|^leg_id$|^fill_id$|token_ids|^asset_id|^handle$)")


@pytest.mark.parametrize("t", list(TABLES))
def test_no_withheld_names_in_any_string_column(t):
    """A39: every string column of every table (categories, slugs, questions, notes; URLs, ids and addresses excluded) passes the name list."""
    src = f"read_parquet('{R}/fills_part*.parquet')" if t == "fills" else f"read_parquet('{files_of(t)[0]}')"
    hits = []
    for c in TABLES[t]["cols"]:
        if c["dtype"] != "string" or STRING_SKIP.search(c["name"]):
            continue
        for (v,) in duckdb.sql(f"SELECT DISTINCT {c['name']} FROM {src} WHERE {c['name']} IS NOT NULL AND NOT regexp_matches({c['name']}, '^https?://')").fetchall():  # URLs excluded
            if any(hashlib.sha256(g.encode()).hexdigest() in NAMES for g in ngrams(v)):
                hits.append((c["name"], v[:60]))
    assert not hits, hits[:10]


def test_known_answers():
    """A40: documented figures, econ view, within 1%."""
    if WITHHELD:
        pytest.skip("needs all fill sources")
    q = f"read_parquet('{R}/fills_part*_case_*.parquet')"
    def buys(wallet, cid, cut=None):
        w = f"AND ts_unix < {cut}" if cut else ""
        return duckdb.sql(f"""SELECT sum(sh), sum(u) FROM (SELECT shares - coalesce(econ_excess_shares, 0) sh, econ_size_usdc u FROM {q}
                                WHERE wallet = '{wallet}' AND condition_id = '{cid}' AND econ_side = 'BUY' AND econ_outcome_label = 'Yes' {w}
                              UNION ALL SELECT econ_excess_shares, econ_excess_size_usdc FROM {q}
                                WHERE wallet = '{wallet}' AND condition_id = '{cid}' AND econ_excess_shares > 0 AND econ_excess_outcome_label = 'Yes' {w})""").fetchall()[0]
    sh, u = buys("0x31a56e9e690c621ed21de08cb559e9524cdb8ed9", "0x580adc1327de9bf7c179ef5aaffa3377bb5cb252b7d6390b027172d43fd6f993", 1767418200)
    assert abs(sh / 436759.61 - 1) < 0.01 and abs(u / 32538.34 - 1) < 0.01, (sh, u)
    _, u = buys("0xee50a31c3f5a7c77824b12a941a54388a2827ed6", "0xea17b1284d10617a57f910b2ea63bdef481b1724a4b899d454ff104bea67b657")
    assert abs(u / 10650.04 - 1) < 0.01, u


def test_alleged_positions():
    """A35: alleged positions only on case rows of labelled wallets, on a (market, side) of claim_positions; suspected episode rows are exactly the alleged ones."""
    cp = load("claim_positions")
    bad = duckdb.sql(f"""SELECT count(*) FROM read_parquet('{R}/positions.parquet') p WHERE is_alleged_position AND (market_set <> 'case' OR NOT label_broad
                          OR NOT EXISTS (SELECT 1 FROM cp WHERE cp.case_id = p.case_id AND cp.condition_id = p.condition_id AND lower(cp.side) = lower(p.outcome_label)))""").fetchall()[0][0]
    assert bad == 0
    e = load("episodes", ["role", "is_alleged_position"])
    assert (e[e.role == "suspected"].is_alleged_position).all() and not e[e.role != "suspected"].is_alleged_position.any()


def test_no_all_null_columns():
    """A43: no released column is NULL in every row, except those marked not_built in the CODEBOOK."""
    allowed = {("claims", "right_of_reply")}
    bad = []
    for t in SINGLE:
        for c in TABLES[t]["cols"]:
            if (t, c["name"]) in allowed:
                continue
            if duckdb.sql(f"SELECT count({c['name']}) FROM read_parquet('{files_of(t)[0]}')").fetchall()[0][0] == 0:
                bad.append((t, c["name"]))
    assert not bad, bad


def test_lifetime_share_in_unit_interval():
    """A43: case_share_of_lifetime_volume uses one source for numerator and denominator."""
    e = load("episodes", ["case_share_of_lifetime_volume"]).dropna()
    assert ((e.case_share_of_lifetime_volume >= 0) & (e.case_share_of_lifetime_volume <= 1)).all()


def _bench():
    return json.load(open(os.path.join(PKG, "benchmarks", "baselines.json")))


def _a35_tasks(B):
    for v in ["precise", "day"]:
        for s_ in B["label_sets"]:
            for t, r in B[v][s_].items():
                if t != "wallet_level":
                    yield v, s_, t, r


def test_a51_evaluable_folds():
    """A51/A64: every fold carries n+ and both flags; "summary" ranges use A64-evaluable folds, "summary_a51" A51-evaluable folds."""
    B = _bench(); k = B["min_test_positives"]; kn = B["min_test_negatives_a64"]; n = 0
    for v, s_, t, r in _a35_tasks(B):
        for f, x in r["folds"].items():
            assert x["evaluable_a51"] == (x["n_test_positives"] >= k), (v, s_, t, f)
            assert x["evaluable"] == (x["n_pos_both_classes"] >= k and x["n_neg_both_classes"] >= kn), (v, s_, t, f)  # A64
        for key, flag in [("summary", "evaluable"), ("summary_a51", "evaluable_a51")]:
            for m, sm in r[key].items():
                ev = [x[m]["primary"] for f, x in r["folds"].items() if f.startswith("loco:") and x[flag] and m in x and x[m]["primary"] is not None]
                assert sm["n_loco_folds"] == len(ev), (v, s_, t, m, key)
                if ev:
                    assert abs(sm["loco_min"] - round(min(ev), 4)) < 1e-4 and abs(sm["loco_max"] - round(max(ev), 4)) < 1e-4, (v, s_, t, m, key)
                else:
                    assert sm["loco_min"] is None, (v, s_, t, m, key)
                n += 1
    assert n > 0


def test_a52_headline_t2_same_side():
    """A52: headline T2 tasks keep only alleged episodes with a same-side control; kept + dropped = episodes of the label set."""
    B = _bench()
    assert {"T2s_same_side", "T2w_same_side", "T2open_same_side"} <= set(B["headline_tasks"]) | set(B["secondary_tasks"])  # A55: secondary from v1.4.0
    assert {"T2s", "T2w"} <= set(B["secondary_tasks"])
    for v in ["precise", "day"]:
        for s_ in B["label_sets"]:
            for t in ["T2s_same_side", "T2w_same_side", "T2open_same_side"]:
                r = B[v][s_][t]; a = r["a52"]
                assert r["same_side_only"] and a["kept"] + a["dropped"] == a["episodes_in_label_set"], (v, s_, t)


def test_a54_no_time_split_for_alleged_tasks():
    """A54: no time split for the alleged-position tasks; the wallet-level results keep it."""
    B = _bench()
    for v, s_, t, r in _a35_tasks(B):
        assert "time_split" not in r["folds"] and all(sm["time_split"] is None for sm in r["summary"].values()), (v, s_, t)
    assert any("time_split" in r["folds"] for s_ in B["label_sets"] for r in B["precise"][s_]["wallet_level"].values())


def test_a55_headline_t2_has_no_other_side_controls():
    """A55: headline T2 = alleged positions vs same-side controls only (no other-side control rows), AP reported with its prevalence."""
    B = _bench(); n = 0
    assert {"T2s_vs_same", "T2w_vs_same", "T2open_vs_same"} <= set(B["headline_tasks"])
    for v in ["precise", "day"]:
        for s_ in B["label_sets"]:
            for t in ["T2s_vs_same", "T2w_vs_same", "T2open_vs_same"]:
                r = B[v][s_][t]
                assert r["vs_same_side_only"] and r["n_other_side_control_rows"] == 0, (v, s_, t)
                assert all("ap" in x.get("logistic_regression", {}).get("extra", {}) and "prevalence" in x["logistic_regression"]["extra"]
                           for x in r["folds"].values()), (v, s_, t); n += 1
    assert n == 18


def test_a56_deterministic_controls():
    """A56: the double run of episodes.py gave identical control wallets and rows; seeds 193-196 shipped with the episodes schema and the same alleged rows."""
    d = json.load(open(os.path.join(D, "logs", "a56_determinism.json")))
    assert d["pass_controls"] and d["control_wallet_rows_identical"]
    ep = load("episodes", ["t_news_version", "role", "episode_id"]); ep = ep[(ep.t_news_version == "precise") & (ep.role == "suspected")]
    want = [(c["name"], ARROW[c["dtype"]]) for c in TABLES["episodes"]["cols"]]
    for sd in [193, 194, 195, 196]:
        f = os.path.join(PKG, "benchmarks", "seeds", f"episodes_seed{sd}.parquet")
        sch = pq.read_schema(f)
        assert [(x.name, re.sub(r"timestamp\[(s|ms|us|ns), tz=UTC\]", "timestamp[s, tz=UTC]", str(x.type))) for x in sch] == want, sd  # as test_schema_dtypes_and_columns
        e2 = pd.read_parquet(f, columns=["role", "episode_id"])
        assert set(e2[e2.role == "suspected"].episode_id) == set(ep.episode_id), sd


def test_a58_existing_twins_unchanged():
    """A58: the 2,791 twins of v1.3.0 are unchanged (logs/twins_v1.3.0.csv)."""
    o = pd.read_csv(os.path.join(D, "logs", "twins_v1.3.0.csv"), dtype=str, keep_default_na=False)
    rm = os.path.join(D, "logs", "v2_twins_removed_now_case.csv")  # v2.0 (note to A66): twins whose market became a case market
    n_rm = 0
    if os.path.exists(rm):
        r = pd.read_csv(rm, dtype=str, keep_default_na=False); n_rm = len(o); o = o[~o.twin_id.isin(set(r.twin_id))]; n_rm -= len(o)
    t = load("twin_markets"); t = t[t.twin_id.notna()]
    k = ["twin_id", "case_id", "case_condition_id", "twin_condition_id"]
    assert len(o) + n_rm == 2791 and set(map(tuple, o[k].values)) <= set(map(tuple, t[k].astype(str).values))


def test_a59_t3_only_over_all_case_markets():
    """A59: no per-label-set T3, no T3b; T3 only over all matched case markets."""
    B = _bench()
    for v in ["precise", "day"]:
        for s_ in B["label_sets"]:
            assert "T3" not in B[v][s_] and "T3b" not in B[v][s_], (v, s_)
        assert set(B[v]["all_case_markets"]) <= {"T3", "T3_case_vs_placebo_P3", "T3_twin_vs_placebo_P3", "P3_market_type_flag"} and "T3" in B[v]["all_case_markets"], v  # A70 P3


def test_a61_day_cut_is_day_of_precise_cut():
    """A61: on every reliable market the day cut is the UTC day of the precise cut, unless the precise time is a day fallback."""
    m = load("markets", ["t_news_reliable", "t_news_precise_precision", "t_news_market_utc", "t_news_market_day_utc"])
    r = m[m.t_news_reliable & (m.t_news_precise_precision != "day_fallback")]
    assert len(r) > 0 and (r.t_news_market_day_utc == r.t_news_market_utc.dt.floor("D")).all()


def test_a62_verification_flags():
    """A62: verified only where the log confirms; superseded rows carry the logged earlier time as their cut."""
    lg = pd.read_csv(os.path.join(D, "logs", "event_time_verification.csv"), dtype=str)
    for v21 in ("a_times/event_time_verification_v21.csv", "b_cuts/cut_verification_v21.csv"):  # A71 W ids, A72 U ids
        f = os.path.join(D, "build", "v2_1", v21)
        if os.path.exists(f):
            lg = pd.concat([lg, pd.read_csv(f, dtype=str)[["verification_id"]]])
    m = load("markets", ["t_news_verification_id", "t_news_precise_verified"])
    assert set(m.t_news_precise_verified.dropna()) <= {"true", "superseded_A62", "later_A62", "pending"}
    v = m[m.t_news_verification_id.notna()]
    assert len(v) > 0 and set(v.t_news_verification_id) <= set(lg.verification_id)


def test_a63_prior_wr_excl_case_bounds():
    """A63: the case-excluded prior win rate lies in [0, 1] or is null."""
    e = load("episodes", ["prior_net_long_win_rate_excl_case"]).prior_net_long_win_rate_excl_case.dropna()
    assert ((e >= 0) & (e <= 1)).all()

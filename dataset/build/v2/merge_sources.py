"""A66: merges the frozen v2 metadata (out/v2/inputs/<sha>/) into the v1 source tables in data/ so that the v1 pipeline builds v2.0.
Reads the pristine v1 tables from git (BASE = the v1.5.1 commit), so a re-run starts from v1 again (idempotent). v1 rows are never
edited: v2 rows are appended (claims, wallet_labels, cases, markets, claim_positions, event_times, contradictions) and cases gets the
A66 columns. Claims are not edited (the A65 separator rule applies at release). Writes logs/v2_merge_sources.json.
  claims      v2 claims not duplicating a v1 claim; AGGREGATE_ONLY claims with no actor_case (they live in aggregate_disclosures) are
              excluded and logged (owner decision 2026-12-02); evidence_grade = adjudicated grade; origin / read_level columns added.
  wallets     v2 full addresses (one row per (address, case) not already in v1); polarity suspected only in is_positive cases and for
              trader wallets (funding / exit wallets: context); wallets of non-positive cases: polarity non_positive_case (never labels,
              never controls: every wallet_labels address is excluded from the control pool).
  cases       new / split actor_cases become rows (case_id = actor_case_id); build/build_cases.py recomputes the claim-derived columns;
              A66 columns from actor_cases.
  markets     market_map_v2 (case, market) pairs not in v1; metadata copied from the v1 row of the same market, else from the
              Polymarket-v1 catalog and a Gamma look-up (raw JSON cached in logs/gamma_raw/events/v2_market_<cid>.json); per-case times
              from event_times_v2 for the markets the row names (an EVENT: row covers the case's new markets); existing v1 (case, market)
              rows keep their cuts. title_withheld by the A12.6/A39 name test.
  claim_positions  claim_positions_v2 rows with side Yes/No (A35 needs a side; 'Unspecified' rows are logged, not mapped).
Usage: python3 build/v2/merge_sources.py <inputs_dir>"""
import hashlib, io, json, os, re, subprocess, sys, time, urllib.parse, urllib.request
import duckdb, pandas as pd

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
REPO = os.path.dirname(D)
BASE = "68f654c"  # v1.5.1
IN = sys.argv[1]
SHA = os.path.basename(os.path.normpath(IN))
TAG = f"v2_merge_{SHA[:7]}"
rd = lambda p: pd.read_csv(p, dtype=str, keep_default_na=False)
v1 = lambda f: pd.read_csv(io.StringIO(subprocess.check_output(["git", "-C", REPO, "show", f"{BASE}:dataset/data/{f}"], text=True)), dtype=str, keep_default_na=False)
out = lambda df, f: df.to_csv(os.path.join(D, "data", f), index=False)
LOG = {"base_commit": BASE, "inputs_commit": SHA}

ac = rd(os.path.join(IN, "actor_cases.csv")); cl2 = rd(os.path.join(IN, "claims.csv")); w2 = rd(os.path.join(IN, "wallets.csv"))
mm = rd(os.path.join(IN, "market_map_v2.csv")); cp2 = rd(os.path.join(IN, "claim_positions_v2.csv")); et2 = rd(os.path.join(IN, "event_times_v2.csv"))
cx2 = rd(os.path.join(IN, "contradictions.csv")); match = rd(os.path.join(IN, "merge_match.csv"))
case_of = {a.actor_case_id: (a.v1_case_id if a.dedupe_v1 == "existing_v1_actor_case" else a.actor_case_id) for a in ac.itertuples()}
POS = dict(zip(ac.actor_case_id, ac.is_positive))
POS_CASE = {case_of[a]: p for a, p in POS.items()}
NAMES = {x.strip() for x in open(os.path.join(D, "tests", "name_hashes.txt")) if x.strip() and not x.startswith("#")}
has_name = lambda v: any(hashlib.sha256(" ".join(w[i:i + n]).encode()).hexdigest() in NAMES
                         for w in [re.findall(r"[a-z]+", str(v).lower())] for n in (1, 2, 3) for i in range(len(w) - n + 1))

# ---------------- claims
cl1 = v1("claims.csv"); cl1["origin"] = "v1"; cl1["read_level"] = ""
orph = cl2[cl2.actor_case_id == ""]
agg_src = set(match[match.disposition.str.contains("AGGREGATE", case=False) | match.exclude_reason.str.contains("AGGREGATE", case=False)].source_case_id)
bad = orph[~orph.source_case_id.isin(agg_src)]
if len(bad):
    sys.exit(f"A66 stop: claims with no actor_case that are not AGGREGATE_ONLY: {list(bad.claim_id)}")
LOG["claims_excluded_aggregate_only"] = [dict(claim_id=r.claim_id, source_case_id=r.source_case_id, reason="AGGREGATE_ONLY: no actor_case; statement kept in aggregate_disclosures")
                                         for r in orph.itertuples()]
x = cl2[cl2.actor_case_id != ""]
dup = (x.v1_claim_id != "") | (x.dedupe == "duplicate")
LOG["claims_v2_duplicates_of_v1"] = int(dup.sum())
x = x[~dup]
ok_status = {"read", "verified", "read_in_v1"}
add = pd.DataFrame(dict(
    claim_id=x.claim_id, case_id=x.actor_case_id.map(case_of), platform=x.platform, family=x.family, subject_type=x.subject_type, subject=x.subject,
    claim_text=x.claim_text, evidence_grade=x.adjudicated_grade.where(x.adjudicated_grade != "", x.evidence_grade),
    amount_claimed_usd=x.amount_claimed_usd, n_accounts_claimed=x.n_accounts_claimed, event_date=x.event_date, claim_date=x.claim_date,
    source_class=x.source_class, source_name=x.source_name, url=x.url, accessed_date=x.accessed_date, extractor=x.extractor,
    notes=[("; ".join(s for s in [n, (f"post_url={p}" if p and "post_url=" not in n else ""), f"v2_status={st}", f"v2_source_case={sc}"] if s))
           for n, p, st, sc in zip(x.notes, x.post_url, x.status, x.source_case_id)],
    run="15", verified=x.status.map(lambda s: "true" if s in ok_status else "pending"), stance=x.stance, origin=TAG, read_level=x.read_level))
assert add.case_id.notna().all() and add.case_id.ne("").all()
claims = pd.concat([cl1, add[cl1.columns]], ignore_index=True)
assert claims.claim_id.is_unique
out(claims, "claims.csv")
LOG["claims"] = dict(v1=len(cl1), appended=len(add), total=len(claims))

# ---------------- wallet_labels
W1 = v1("wallet_labels.csv")
have = set(zip(W1.address.str.lower(), W1.case_id))
f = w2[(w2.full_or_prefix == "full") & w2.wallet.str.match(r"^0x[0-9a-fA-F]{40}$")].copy()
f = f.assign(actor_case_id=f.actor_case_id.str.split(";")).explode("actor_case_id")
f["address"] = f.wallet.str.lower(); f["case_id"] = f.actor_case_id.map(case_of)
f = f.drop_duplicates(["address", "case_id"])
f["is_new_pair"] = [(a, k) not in have for a, k in zip(f.address, f.case_id)]
LOG["wallets_v2_full_pairs"] = dict(total=len(f), already_in_v1_same_case=int((~f.is_new_pair).sum()), new_pairs=int(f.is_new_pair.sum()))
f = f[f.is_new_pair]
pos = f.actor_case_id.map(POS) == "true"
f["polarity"] = [("suspected" if r == "trader_proxy" else "context") if p else "non_positive_case" for p, r in zip(pos, f.wallet_role)]
newW = pd.DataFrame({c: "" for c in W1.columns}, index=f.index)
newW["address"] = f.address; newW["handle"] = f.handle; newW["case_id"] = f.case_id
newW["role"] = f.wallet_role.map({"trader_proxy": "trader"}).fillna(f.wallet_role)
newW["label_tier"] = "L3_v2_published_full_address"; newW["polarity"] = f.polarity
newW["source"] = "v2 merge (" + f.source_searcher + ")"; newW["source_url"] = f.url; newW["verification"] = "v2_" + f.read_via
newW["notes"] = [("; ".join(s for s in [n, f"actor_case={a}", f"v1_match={m}"] if s)) for n, a, m in zip(f.notes, f.actor_case_id, f.v1_match)]
W = pd.concat([W1, newW], ignore_index=True)
out(W, "wallet_labels.csv")
LOG["wallets"] = dict(v1=len(W1), appended=len(newW), by_polarity=newW.polarity.value_counts().to_dict())

# ---------------- cases (skeleton; claim-derived columns by build/build_cases.py)
cs1 = v1("cases.csv")
newc = ac[ac.dedupe_v1 != "existing_v1_actor_case"]
sk = pd.DataFrame({c: "" for c in cs1.columns}, index=newc.index)
sk["case_id"] = newc.actor_case_id; sk["title"] = newc.title; sk["category"] = newc.event_type
sk["status_note"] = [f"v2 {d}" + (f" of {p}" if p else "") for d, p in zip(newc.dedupe_v1, newc.v1_case_id)]
out(pd.concat([cs1, sk], ignore_index=True), "cases.csv")
subprocess.run([sys.executable, os.path.join(D, "build", "build_cases.py")], check=True)
cs = rd(os.path.join(D, "data", "cases.csv"))
lost = sorted(set(case_of.values()) - set(cs.case_id))
if lost:  # split actor_cases whose only claims are v1 claims (kept under the v1 parent; claims are never re-cased): fields from actor_cases
    _a = ac.set_index("actor_case_id")
    rows_ = []
    for k in lost:
        a_ = _a.loc[k]; g = a_.case_grade
        bad_ = a_.dedupe_v1 != "v1_split_actor_case"
        if bad_:
            sys.exit(f"A66 stop: non-split actor_case without own claims: {k}")
        rows_.append(dict(case_id=k, title=a_.title, category=a_.event_type, platform=a_.venue, family="", case_grade=g, grades_present=a_.grades_present or g,
                          event_date=a_.event_date, event_date_earliest="", event_date_precision="", first_claim_date=a_.first_claim_date,
                          first_claim_date_earliest="", first_claim_date_precision="", n_claims=0, n_sources=0, n_wallet_addresses=0,
                          max_amount_claimed_usd=a_.amount_usd, amounts_disagree=False,
                          investigation_outcome={"E1": "sanctioned", "E2": "charged", "E3": "under_investigation"}.get(g, "unresolved"),
                          status_note=f"v2 v1_split_actor_case of {a_.v1_case_id}; its claims are v1 claims of {a_.v1_case_id} (not re-cased)"))
    cs = pd.concat([cs, pd.DataFrame(rows_)[cs.columns].astype(str)], ignore_index=True).sort_values("case_id").reset_index(drop=True)
LOG["cases_split_without_own_claims"] = lost
A = ac.set_index("actor_case_id")
NEW = ["actor_case_id", "venue", "venue_tier", "event_type", "conduct_type", "charge_basis", "source_family"]
inv = {}
for a, k in case_of.items():
    inv.setdefault(k, []).append(a)
for c in NEW + ["is_positive", "split_from_case_id", "v2_dedupe"]:
    cs[c] = ""
for i, r in cs.iterrows():
    a = r.case_id if r.case_id in A.index and A.loc[r.case_id, "dedupe_v1"] != "existing_v1_actor_case" else next((x for x in inv.get(r.case_id, []) if A.loc[x, "dedupe_v1"] == "existing_v1_actor_case"), None)
    if a is not None:
        for c in NEW:
            cs.at[i, c] = A.loc[a, c] if c != "actor_case_id" else a
        cs.at[i, "is_positive"] = A.loc[a, "is_positive"]; cs.at[i, "v2_dedupe"] = A.loc[a, "dedupe_v1"]
        cs.at[i, "split_from_case_id"] = A.loc[a, "v1_case_id"] if A.loc[a, "dedupe_v1"] == "v1_split_actor_case" else ""
    elif r.platform in ("polymarket", "kalshi"):
        cs.at[i, "venue"] = r.platform
out(cs, "cases.csv")
LOG["cases"] = dict(v1=len(cs1), total=len(cs), new=int((cs.v2_dedupe == "new_actor_case").sum()), split=int((cs.v2_dedupe == "v1_split_actor_case").sum()),
                    v1_enriched=int((cs.v2_dedupe == "existing_v1_actor_case").sum()), without_actor_case=int((cs.actor_case_id == "").sum()),
                    v1_rows_changed_by_new_claims=sorted(set(cs1.case_id) & set(add.case_id)))

# ---------------- markets
mk1 = v1("markets.csv"); mk1["cidl"] = mk1.condition_id.str.lower()
pairs1 = set(zip(mk1.case_id, mk1.cidl))
m = mm.copy(); m["case_id"] = m.actor_case_id.map(case_of); m["cidl"] = m.condition_id.str.lower()
m = m.drop_duplicates(["case_id", "cidl"])
LOG["market_map"] = dict(rows=len(mm), distinct_pairs=len(m), already_in_v1=int(sum((a, b) in pairs1 for a, b in zip(m.case_id, m.cidl))))
m = m[[(a, b) not in pairs1 for a, b in zip(m.case_id, m.cidl)]]
cat = duckdb.sql(f"""SELECT lower(condition_id) cid, string_agg(asset_id, ';' ORDER BY outcome_seq) token_ids, string_agg(outcome_label, ';' ORDER BY outcome_seq) outcomes,
                            any_value(winning_outcome_label) outcome, any_value(market_slug) slug, any_value(neg_risk) neg_risk, min(opens_at) opens_at,
                            max(close_at) close_at, max(resolved_at) resolved_at, sum(usdc_volume) vol
                     FROM '{D}/out/hf_market_catalog.parquet' GROUP BY 1""").df().set_index("cid")
GDIR = os.path.join(D, "logs", "gamma_raw", "events"); os.makedirs(GDIR, exist_ok=True)


def gamma(cid):
    p = os.path.join(GDIR, f"v2_market_{cid}.json")
    if os.path.exists(p):
        return json.load(open(p))
    for closed in ("", "true"):
        q = {"condition_ids": cid} | ({"closed": closed} if closed else {})
        for i in range(5):
            try:
                d = json.load(urllib.request.urlopen(urllib.request.Request("https://gamma-api.polymarket.com/markets?" + urllib.parse.urlencode(q),
                                                                            headers={"User-Agent": "curl/8.5.0"}), timeout=60)); break
            except Exception:
                time.sleep(2 ** i); d = None
        if d:
            json.dump(d, open(p, "w")); return d
    json.dump([], open(p, "w")); return []


fmt = lambda t: "" if t is None or (isinstance(t, float)) or pd.isna(t) else pd.Timestamp(t).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ") if pd.Timestamp(t).tzinfo else pd.Timestamp(t, tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
fmts = lambda s: "" if not s else fmt(pd.to_datetime(s, utc=True, format="mixed"))
# per-case time fields: an existing case keeps its v1 case-level fields; a new case takes its own (claims) dates and v2 event times
first1 = mk1.groupby("case_id").first()
CS = cs.set_index("case_id")
PREC = {"minute": "minute", "hour": "hour", "quarter_hour": "quarter_hour"}
et_rows = {}
for r in et2.itertuples():
    k = case_of[r.actor_case_id]
    scope = None if r.condition_id.startswith("EVENT:") else {c.strip().lower() for c in r.condition_id.split(";") if c.strip()}
    et_rows.setdefault(k, []).append((scope, r))
rows, gm_missing, disagree = [], [], []
for r in m.itertuples():
    base = {c: "" for c in mk1.columns if c != "cidl"}
    src = mk1[mk1.cidl == r.cidl]
    if len(src):  # the same market is already a v1 case market: copy its market metadata
        s = src.iloc[0]
        for c in ["question", "slug", "event_id", "event_slug", "series_id", "created_utc", "deadline_utc", "resolved_utc", "outcome", "outcomes", "token_ids",
                  "neg_risk", "volume_gamma", "volume_hf_usdc", "in_hf", "ladder_rank", "title_withheld"]:
            base[c] = s[c]
    else:
        g = gamma(r.cidl); g = g[0] if g else {}
        cr = cat.loc[r.cidl] if r.cidl in cat.index else None
        if not g:
            gm_missing.append(r.cidl)
        tok = json.loads(g["clobTokenIds"]) if g.get("clobTokenIds") else []
        outs = json.loads(g["outcomes"]) if g.get("outcomes") else []
        prices = json.loads(g["outcomePrices"]) if g.get("outcomePrices") else []
        won = next((o for o, p_ in zip(outs, prices) if str(p_) in ("1", "1.0")), "") if g.get("closed") or g.get("closedTime") else ""
        ev = (g.get("events") or [{}])[0]
        base.update(question=g.get("question") or r.question, slug=g.get("slug") or r.market_slug, event_id=str(ev.get("id") or r.event_id or ""),
                    event_slug=ev.get("slug") or "", series_id="", created_utc=fmts(g.get("createdAt")) or (fmt(cr.opens_at) if cr is not None else ""),
                    deadline_utc=fmts(g.get("endDate") or r.endDate), resolved_utc=fmts(g.get("closedTime") or r.closedTime) or (fmt(cr.resolved_at) if cr is not None else ""),
                    outcome=(cr.outcome if cr is not None and isinstance(cr.outcome, str) else won), outcomes=";".join(outs) if outs else (cr.outcomes if cr is not None else ""),
                    token_ids=";".join(tok) if tok else (cr.token_ids if cr is not None else ""), neg_risk=str(bool(g.get("negRisk"))) if g else (str(bool(cr.neg_risk)) if cr is not None else ""),
                    volume_gamma=str(g.get("volume") or ""), volume_hf_usdc=str(round(float(cr.vol), 2)) if cr is not None else "", in_hf="True" if cr is not None else "False",
                    ladder_rank="", title_withheld="false")
        if has_name(base["question"]) or has_name(base["slug"]):
            base["title_withheld"] = "true"
    base.update(case_id=r.case_id, condition_id=r.cidl, selected_as=f"v2_market_map:{r.mapping_source}", found_via="v2_market_map",
                reason=f"A66 market_map_v2 ({r.mapping_source})", selection_level="market", ff_tier="", ff_tier2_tnews="")
    if r.case_id in first1.index:  # existing case: its case-level time fields
        for c in ["t_news_utc", "t_news_method", "t_news_precision", "t_news_precise_utc", "t_news_precise_precision", "t_news_precise_source", "t_news_precise_verified"]:
            base[c] = first1.loc[r.case_id, c]
    else:
        c_ = CS.loc[r.case_id]
        d0 = c_.event_date_earliest or c_.event_date
        base.update(t_news_utc=fmts(d0[:10] if len(d0) >= 10 else (d0 + "-01" if len(d0) == 7 else d0 + "-01-01")) if d0 else "", t_news_method="claim_min",
                    t_news_precision=c_.event_date_precision or "day")
        base.update(t_news_precise_utc=base["t_news_utc"], t_news_precise_precision="day_fallback", t_news_precise_source="day_fallback", t_news_precise_verified="")
    hit = next((e for sc, e in et_rows.get(r.case_id, []) if sc is None or r.cidl in sc), None)
    if hit is not None:
        if r.case_id in first1.index and base["t_news_precise_precision"] != "day_fallback" and fmts(hit.verified_time_utc) != base["t_news_precise_utc"]:
            disagree.append(dict(case_id=r.case_id, condition_id=r.cidl, v1_case_precise=base["t_news_precise_utc"], v2_event_time=fmts(hit.verified_time_utc)))
        if not (r.case_id in first1.index and base["t_news_precise_precision"] != "day_fallback"):
            exact = hit.precision in PREC
            base.update(t_news_precise_utc=fmts(hit.verified_time_utc) if exact else base["t_news_utc"], t_news_precise_precision=PREC.get(hit.precision, "day_fallback"),
                        t_news_precise_source=hit.source1_url if exact else "day_fallback",
                        t_news_precise_verified=("true" if hit.read_level in ("page", "v1_verified_2src") else "pending") if exact else "")
    if base["title_withheld"] == "true":
        for c in ["question", "slug", "event_slug"]:
            base[c] = ""
    rows.append(base)
newm = pd.DataFrame(rows)
# ladder_rank for new markets of one event with several end dates (as build_markets.py)
for (k, e), g in newm.groupby(["case_id", "event_id"]):
    ends = sorted({x for x in g.deadline_utc if x})
    if e and len(ends) > 1 and (g.ladder_rank == "").all():
        newm.loc[g.index, "ladder_rank"] = g.deadline_utc.map(lambda x: str(ends.index(x) + 1) if x in ends else "")
mk = pd.concat([mk1.drop(columns="cidl"), newm[[c for c in mk1.columns if c != "cidl"]]], ignore_index=True)
out(mk, "markets.csv")
LOG["markets"] = dict(v1=len(mk1), appended=len(newm), new_condition_ids=int((~newm.condition_id.isin(set(mk1.cidl))).sum()),
                      appended_by_case=newm.case_id.value_counts().to_dict(), gamma_missing=gm_missing,
                      precise_by_precision=newm.t_news_precise_precision.value_counts().to_dict(), title_withheld=int((newm.title_withheld == "true").sum()),
                      v2_event_time_vs_v1_case_time_disagreements=disagree)

# ---------------- event_times (record of the v2 times), claim_positions, contradictions
ev1 = v1("event_times.csv")
ev = pd.DataFrame(dict(case_id=et2.actor_case_id.map(case_of), event_label=et2.resolves_on, t_utc=et2.verified_time_utc, t_precision=et2.precision,
                       basis="v2 event_times_v2 (" + et2.condition_id.str.slice(0, 80) + ")", source_name="v2 merge", url=et2.source1_url,
                       verified=et2.read_level.map(lambda s: "true" if s in ("page", "v1_verified_2src") else "pending"), notes=et2.notes, added_run="15"))
out(pd.concat([ev1, ev[ev1.columns]], ignore_index=True), "event_times.csv")
cp1 = v1("claim_positions.csv")
cmap = {r.claim_id: (r.v1_claim_id or r.claim_id) for r in cl2.itertuples()}
known = set(claims.claim_id)
c2 = cp2.assign(claim_id=cp2.claim_id.map(cmap).fillna(cp2.claim_id), case_id=cp2.actor_case_id.map(case_of), condition_id=cp2.condition_id.str.lower())
unspec = c2[~c2.side.isin(["Yes", "No"])]; c2 = c2[c2.side.isin(["Yes", "No"])]
miss = c2[~c2.claim_id.isin(known)]; c2 = c2[c2.claim_id.isin(known)]
c2 = c2.assign(mapping_note="v2 claim_positions_v2 (" + c2.mapping_basis + ")", mapping_basis="v2_claim_positions")  # note of 2026-12-02 (gates): own basis in mapping_note
cp = pd.concat([cp1, c2[cp1.columns]], ignore_index=True).drop_duplicates(["claim_id", "condition_id", "side"])
out(cp, "claim_positions.csv")
LOG["claim_positions"] = dict(v1=len(cp1), v2_rows=len(cp2), unspecified_side_not_mapped=len(unspec), unknown_claim=len(miss), appended=len(cp) - len(cp1),
                              unspecified_by_case=unspec.case_id.value_counts().to_dict())
cx1 = v1("contradictions.csv")
cx = pd.DataFrame(dict(contradiction_id=cx2.contradiction_id, claim_id=cx2.claim_id.map(cmap).fillna(cx2.claim_id), case_id=cx2.actor_case_id.map(case_of),
                       field=cx2.field, claimed_value=cx2.claimed_value, observed_value=cx2.observed_value, evidence=cx2.evidence, evidence_file=cx2.evidence_file,
                       phase=cx2.phase, found_utc=cx2.found_utc))
cx_agg = cx[~cx.claim_id.isin(known)]  # contradictions of aggregate statements (no claim row): logged, not appended (same rule as AGGREGATE_ONLY claims)
cx = cx[cx.claim_id.isin(known)]
out(pd.concat([cx1, cx[cx1.columns]], ignore_index=True), "contradictions.csv")
LOG["contradictions"] = dict(v1=len(cx1), appended=len(cx), excluded_not_a_claim=cx_agg[["contradiction_id", "claim_id"]].to_dict("records"))
json.dump(LOG, open(os.path.join(D, "logs", "v2_merge_sources.json"), "w"), indent=1, default=str)
print(json.dumps({k: v for k, v in LOG.items() if k not in ("claims_excluded_aggregate_only",)}, indent=1, default=str)[:6000])

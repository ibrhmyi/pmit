"""A66: integrates the frozen v2 metadata (out/v2/inputs/<sha>/, from build/v2/freeze_inputs.py) into the v1 source tables without
breaking v1 primary keys. Writes out/v2/tables/{cases,claims,wallets,contradictions,aggregate_disclosures,case_map}.csv and
logs/v2_integration_report.json. v1 sources (data/*.csv) and v2 inputs are read only.
Rules (PROTOCOL A66):
  - every v1 case keeps its case_id and v1 columns; new columns actor_case_id, venue, venue_tier, event_type, conduct_type,
    charge_basis, source_family, is_positive, split_from_case_id, v2_dedupe;
  - existing_v1_actor_case -> fills the new columns on its v1 row (two actor_cases on one v1 row as existing = stop);
  - new_actor_case / v1_split_actor_case -> new row, case_id = actor_case_id (split rows carry split_from_case_id);
  - v2 claims appended with their v2 claim_id unless they duplicate a v1 claim (v1_claim_id set or dedupe = duplicate);
    claims are not edited apart from the A65 separator rule;
  - v2 full wallets (0x + 40 hex) join wallets under their case; prefixes go to A67 (build/v2/prefix_resolution.py);
  - only is_positive == true cases can carry positive labels; is_positive == false cases form the non-positive register.
Usage: python3 build/v2/integrate.py <inputs_dir> [--dry-run]   (--dry-run: report to logs/v2_integration_report_dryrun.json)"""
import json, os, re, sys
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "v1"))
import a65  # noqa: E402  (A65 separator rule, also for v2 claims)

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
IN = sys.argv[1]
OUT = os.path.join(D, "out", "v2", "tables"); os.makedirs(OUT, exist_ok=True)
rd = lambda p: pd.read_csv(p, dtype=str, keep_default_na=False)
import io, subprocess
v1 = lambda f: pd.read_csv(io.StringIO(subprocess.check_output(["git", "-C", os.path.dirname(D), "show", f"68f654c:dataset/data/{f}"], text=True)), dtype=str, keep_default_na=False)  # v1.5.1 tables
NEW = ["actor_case_id", "venue", "venue_tier", "event_type", "conduct_type", "charge_basis", "source_family"]
issues, rep = [], {}

ac = rd(os.path.join(IN, "actor_cases.csv"))
assert ac.actor_case_id.is_unique, "actor_case_id not unique"
v1c = v1("cases.csv")
v1_ids = set(v1c.case_id)

# --- cases
ex = ac[ac.dedupe_v1 == "existing_v1_actor_case"]
dup = ex[ex.v1_case_id.duplicated(keep=False)]
if len(dup):
    sys.exit(f"A66 stop: two existing_v1_actor_case rows on one v1 case: {sorted(set(dup.v1_case_id))}")
missing_parent = sorted(set(ac[ac.dedupe_v1 != "new_actor_case"].v1_case_id) - v1_ids)
if missing_parent:
    sys.exit(f"A66 stop: v1_case_id not in v1 cases: {missing_parent}")
clash = sorted(set(ac[ac.dedupe_v1 != "existing_v1_actor_case"].actor_case_id) & v1_ids)
if clash:
    sys.exit(f"A66 stop: new/split actor_case_id reuses a v1 case_id: {clash}")
cases = v1c.copy()
for c in NEW + ["is_positive", "split_from_case_id", "v2_dedupe"]:
    cases[c] = ""
exm = ex.set_index("v1_case_id")
for i, r in cases.iterrows():
    if r.case_id in exm.index:
        a = exm.loc[r.case_id]
        for c in NEW:
            cases.at[i, c] = a[c]
        cases.at[i, "is_positive"] = a.is_positive; cases.at[i, "v2_dedupe"] = "existing_v1_actor_case"
    elif ";" not in r.platform and r.platform in ("polymarket", "kalshi"):
        cases.at[i, "venue"] = r.platform  # A66: v1 case without an actor_case keeps NULL except venue
nw = ac[ac.dedupe_v1 != "existing_v1_actor_case"]
rows = []
for _, a in nw.iterrows():
    r = {c: "" for c in cases.columns}
    r.update(case_id=a.actor_case_id, title=a.title, platform=a.venue, case_grade=a.case_grade, is_positive=a.is_positive,
             split_from_case_id=a.v1_case_id if a.dedupe_v1 == "v1_split_actor_case" else "", v2_dedupe=a.dedupe_v1,
             **{c: a[c] for c in NEW})
    for c in ["event_date", "first_claim_date", "status"]:
        if c in cases.columns and c in a:
            r[c] = a[c]
    rows.append(r)
cases = pd.concat([cases, pd.DataFrame(rows)], ignore_index=True)
assert cases.case_id.is_unique
case_of_actor = {a.actor_case_id: (a.v1_case_id if a.dedupe_v1 == "existing_v1_actor_case" else a.actor_case_id) for a in ac.itertuples()}
pd.DataFrame(sorted(case_of_actor.items()), columns=["actor_case_id", "case_id"]).to_csv(os.path.join(OUT, "case_map.csv"), index=False)
rep["cases"] = dict(v1=len(v1c), existing_enriched=len(ex), new=int((nw.dedupe_v1 == "new_actor_case").sum()),
                    split=int((nw.dedupe_v1 == "v1_split_actor_case").sum()), total=len(cases),
                    positive_actor_cases=int((ac.is_positive == "true").sum()), non_positive_actor_cases=int((ac.is_positive == "false").sum()),
                    v1_cases_without_actor_case=int((cases.actor_case_id == "").sum()))

# --- claims
v1cl = v1("claims.csv")
cl2 = rd(os.path.join(IN, "claims.csv"))
assert cl2.claim_id.is_unique and not (set(cl2.claim_id) & set(v1cl.claim_id))
is_dup = (cl2.v1_claim_id != "") | (cl2.dedupe == "duplicate")
bad_v1 = sorted(set(cl2.v1_claim_id) - {""} - set(v1cl.claim_id))
if bad_v1:
    issues.append(dict(table="claims", issue="v1_claim_id not in v1 claims", values=bad_v1))
mm_ = rd(os.path.join(IN, "merge_match.csv"))
agg_src = set(mm_[mm_.disposition.str.contains("AGGREGATE", case=False) | mm_.exclude_reason.str.contains("AGGREGATE", case=False)].source_case_id)
orph = cl2[cl2.actor_case_id == ""]
rep["claims_excluded_aggregate_only"] = [dict(claim_id=r.claim_id, source_case_id=r.source_case_id, aggregate_only=r.source_case_id in agg_src,
                                              reason="AGGREGATE_ONLY: no actor_case; the statement is in aggregate_disclosures (owner decision 2026-12-02)") for r in orph.itertuples()]
if len(orph[~orph.source_case_id.isin(agg_src)]):
    issues.append(dict(table="claims", issue="claims with no actor_case that are not AGGREGATE_ONLY", values=list(orph[~orph.source_case_id.isin(agg_src)].claim_id)))
unk = sorted(set(cl2.actor_case_id) - set(case_of_actor) - {""})
if unk:
    issues.append(dict(table="claims", issue="actor_case_id not in actor_cases", values=unk))
add = cl2[~is_dup & (cl2.actor_case_id != "")].copy()
add["case_id"] = add.actor_case_id.map(case_of_actor)
add = a65.apply(add, os.path.join(D, "out", "v2", "a65_vocabulary_log_v2.csv"))
add.to_csv(os.path.join(OUT, "claims_v2_appended.csv"), index=False)
rep["claims"] = dict(v1=len(v1cl), v2_input=len(cl2), v2_duplicates_of_v1=int(is_dup.sum()), appended=len(add), total=len(v1cl) + len(add),
                     platform_tokens=sorted({t for v in add.platform for t in v.split(";") if t}))

# --- wallets
w2 = rd(os.path.join(IN, "wallets.csv"))
FULL = re.compile(r"^0x[0-9a-fA-F]{40}$")
w2["is_full"] = w2.wallet.str.match(FULL) & (w2.full_or_prefix == "full")
multi = w2[w2.actor_case_id.str.contains(";")]
if len(multi):
    issues.append(dict(table="wallets", issue="semicolon-joined actor_case_id (FK)", values=sorted(set(multi.wallet))))
w2 = w2.assign(actor_case_id=w2.actor_case_id.str.split(";")).explode("actor_case_id")
w2["case_id"] = w2.actor_case_id.map(case_of_actor)
w2["is_positive_case"] = w2.actor_case_id.map(ac.set_index("actor_case_id").is_positive)
full = w2[w2.is_full].assign(wallet=lambda d: d.wallet.str.lower())
v1w = v1("wallet_labels.csv")
already = set(zip(v1w.address.str.lower(), v1w.case_id))
full["in_v1_same_case"] = [(a, k) in already for a, k in zip(full.wallet, full.case_id)]
full.to_csv(os.path.join(OUT, "wallets_v2_full.csv"), index=False)
w2[~w2.is_full].to_csv(os.path.join(OUT, "wallets_v2_prefix.csv"), index=False)
rep["wallets"] = dict(v2_rows=len(rd(os.path.join(IN, "wallets.csv"))), full_rows_after_fk_split=len(full), full_distinct=full.wallet.nunique(),
                      full_new_wallet_case_pairs=int((~full.in_v1_same_case).sum()),
                      full_in_positive_cases=int((full.is_positive_case == "true").sum()), full_in_non_positive_cases=int((full.is_positive_case == "false").sum()),
                      prefix_rows_after_fk_split=int((~w2.is_full).sum()))

# --- contradictions, aggregate disclosures
cx = rd(os.path.join(IN, "contradictions.csv")); cx["case_id"] = cx.actor_case_id.map(case_of_actor)
cx.to_csv(os.path.join(OUT, "contradictions_v2_appended.csv"), index=False)
ag = rd(os.path.join(IN, "aggregate_disclosures.csv"))
assert ag.merged_agg_id.is_unique
ag.to_csv(os.path.join(OUT, "aggregate_disclosures.csv"), index=False)
rep["contradictions"] = dict(v2_appended=len(cx)); rep["aggregate_disclosures"] = dict(rows=len(ag), by_venue=ag.venue.value_counts().to_dict())
cases.to_csv(os.path.join(OUT, "cases.csv"), index=False)

# --- optional frozen inputs (present only after Agent 1's freeze)
for f in ["market_map_v2.csv", "claim_positions_v2.csv", "event_times_v2.csv", "kalshi_markets_v2.csv", "kalshi_market_minutes_v2.parquet"]:
    rep.setdefault("optional_inputs", {})[f] = os.path.exists(os.path.join(IN, f))
rep["issues"] = issues
json.dump(rep, open(os.path.join(D, "logs", "v2_integration_report_dryrun.json" if "--dry-run" in sys.argv else "v2_integration_report.json"), "w"), indent=1)
print(json.dumps(rep, indent=1))

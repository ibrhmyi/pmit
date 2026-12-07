"""Per-case evidence strength (one of three, strongest wins): onchain_confirmed_money_link > multiple_independent_sources >
single_allegation. Cases with no alleging/confirming claim (controls, cleared or context-only cases) get no mark.
Run from the repo root: python3 dataset/build/v2_1/i_evidence/build_evidence_strength.py"""
import os, sys
import pandas as pd
D = "dataset"; OUT = sys.argv[1] if len(sys.argv) > 1 else f"{D}/build/v2_1/i_evidence"
os.makedirs(OUT, exist_ok=True)
k = pd.read_csv(f"{D}/release/data/cases.csv", dtype=str, keep_default_na=False)
c = pd.read_csv(f"{D}/data/claims.csv", dtype=str, keep_default_na=False)
ST = [f"{D}/v2/staging/v2_1", f"{D}/v2/staging/v2_1/strong_cases"]  # A73 staged cases: marked, never labels
sk = pd.concat([pd.read_csv(f"{d}/cases_v21.csv", dtype=str, keep_default_na=False) for d in ST if os.path.exists(f"{d}/cases_v21.csv")])
sc = pd.concat([pd.read_csv(f"{d}/claims_v21.csv", dtype=str, keep_default_na=False) for d in ST if os.path.exists(f"{d}/claims_v21.csv")])
sk = sk[~sk.case_id.isin(k.case_id)]
c = pd.concat([c, sc[sc.case_id.isin(sk.case_id)]])
k = pd.concat([k.assign(staged=False), sk.assign(staged=True, is_positive="", case_grade=sk.case_grade)])
w = pd.read_csv(f"{D}/release/data/wallets.csv", dtype=str, keep_default_na=False)
mg = f"{D}/build/v2_1/d_moneygraph"
ln = pd.read_csv(f"{mg}/claimed_links_checked.csv", dtype=str, keep_default_na=False)
fe = pd.read_csv(f"{mg}/funding_edges.csv", dtype=str, keep_default_na=False)
sup = c[c.stance.isin(["alleges", "confirms"])]
src = sup.groupby("case_id").source_name.agg(lambda s: s.str.strip().str.lower().nunique())
dis = c[c.stance.isin(["disputes", "clears"])].groupby("case_id").size()
conf_links = ln[ln.status == "confirmed"].groupby("case_id").size()
flag = w[w.label_broad.str.lower() == "true"][["wallet", "case_id"]]
flag["wallet"] = flag.wallet.str.lower()
e = fe.assign(wallet=fe.wallet_to.str.lower()).merge(flag, on="wallet").groupby("case_id").size()
tc = w[w.trade_confirmed.str.lower() == "true"].groupby("case_id").size()
o = pd.DataFrame({"case_id": k.case_id.values})
o["n_independent_sources"] = o.case_id.map(src).fillna(0).astype(int)
o["n_confirmed_claimed_links"] = o.case_id.map(conf_links).fillna(0).astype(int)
o["n_funding_edges_to_label_broad"] = o.case_id.map(e).fillna(0).astype(int)
o["n_trade_confirmed_wallets"] = o.case_id.map(tc).fillna(0).astype(int)
o["n_disputing_claims"] = o.case_id.map(dis).fillna(0).astype(int)
o = o.merge(k[["case_id", "staged", "is_positive", "case_grade", "platform", "investigation_outcome"]], on="case_id")
# Kalshi disciplinary notices (KDA/KE) carry no claims rows: the exchange notice is their one source.
o["official_exchange_notice"] = o.case_id.str.match(r"kalshi-(kda|ke)-")
o["has_alleging_claim"] = (o.n_independent_sources > 0) | o.official_exchange_notice
o["evidence_strength"] = ""
o.loc[o.has_alleging_claim, "evidence_strength"] = "single_allegation"
o.loc[o.n_independent_sources >= 2, "evidence_strength"] = "multiple_independent_sources"
o.loc[o.has_alleging_claim & (o.n_confirmed_claimed_links > 0), "evidence_strength"] = "onchain_confirmed_money_link"
o.to_csv(f"{OUT}/case_evidence_strength.csv", index=False)
print(o.evidence_strength.value_counts().to_dict()); print("staged:", o[o.staged].set_index("case_id").evidence_strength.to_dict())

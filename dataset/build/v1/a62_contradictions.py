"""A62: one contradictions row per (verification group, case) with verdict earlier or later; claim_id = the case's claim whose event date
sets the case's day-level date (as A18), else the case's earliest claim. Claims are not edited. Idempotent (replaces phase run14_a62 rows).
Usage: python3 build/v1/a62_contradictions.py"""
import os
import pandas as pd

D = os.path.join(os.path.dirname(__file__), "..", "..")
rd = lambda f: pd.read_csv(os.path.join(D, f), dtype=str, keep_default_na=False)
cx, cl, mk = rd("data/contradictions.csv"), rd("data/claims.csv"), rd("data/markets.csv")
vl, vm = rd("logs/event_time_verification.csv"), rd("logs/event_time_verification_markets.csv")
cx = cx[cx.phase != "run14_a62"]
day = mk.groupby("case_id").t_news_utc.first().str[:10]
n0 = max(int(x[2:]) for x in cx.contradiction_id); rows = []
for vid, g in vl[vl.verdict.isin(["earlier", "later"])].groupby("verification_id", sort=True):
    v = g.iloc[0]; ind = g[g.source_role == "independent"]
    for case in sorted(set(vm[vm.verification_id == vid].case_id)):
        c = cl[cl.case_id == case]
        hit = c[(c.event_date == day.get(case)) | (c.claim_date == day.get(case))]
        cid = (hit if len(hit) else c.sort_values(["claim_date", "claim_id"])).claim_id.iloc[0]
        n0 += 1
        rows.append(dict(contradiction_id=f"CX{n0:03d}", claim_id=cid, case_id=case, field="t_news_precise",
                         claimed_value=f"{v.current_cut_utc} (cut of {v.market_question_type} markets; source {g[g.source_role == 'cited'].url.iloc[0]})",
                         observed_value=f"{v.verified_time_utc} ({v.verdict})",
                         evidence=f"A62 {vid}: {v.note} Independent source(s): " + "; ".join(f"{u} ({s})" for u, s in zip(ind.url, ind.source_time_stated)),
                         evidence_file="logs/event_time_verification.csv", phase="run14_a62", found_utc="2026-11-30T21:00:00Z"))
out = pd.concat([cx, pd.DataFrame(rows)], ignore_index=True)
out.to_csv(os.path.join(D, "data", "contradictions.csv"), index=False)
print(len(rows), "A62 contradiction rows;", pd.DataFrame(rows)[["contradiction_id", "claim_id", "case_id", "observed_value"]].to_string())

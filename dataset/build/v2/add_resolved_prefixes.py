"""A67: appends the prefixes resolved by build/v2/prefix_resolution.py (exactly one candidate) to data/wallet_labels.csv, one row per
(address, case) not already there, with the A66 polarity rule (suspected only for trader wallets of is_positive cases). Idempotent.
Usage: python3 build/v2/add_resolved_prefixes.py"""
import os
import pandas as pd

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
rd = lambda p: pd.read_csv(p, dtype=str, keep_default_na=False)
R = rd(os.path.join(D, "out", "v2", "tables", "wallets_v2_prefix_resolved.csv"))
W = rd(os.path.join(D, "data", "wallet_labels.csv")); cs = rd(os.path.join(D, "data", "cases.csv")).set_index("case_id")
W = W[W.label_tier != "P_v2_prefix_resolved_A67"]  # idempotent
have = set(zip(W.address.str.lower(), W.case_id)); rows = []
for r in R.itertuples():
    if (r.wallet, r.case_id) in have:
        continue
    pos = cs.loc[r.case_id, "is_positive"] == "true"
    row = {c: "" for c in W.columns}
    row.update(address=r.wallet, case_id=r.case_id, role="trader" if r.wallet_role == "trader_proxy" else r.wallet_role, label_tier="P_v2_prefix_resolved_A67",
               polarity=("suspected" if r.wallet_role == "trader_proxy" else "context") if pos else "non_positive_case", source=r.source, source_url=r.url,
               verification="A67_single_candidate", notes=f"actor_case={r.actor_case_id}")
    rows.append(row); have.add((r.wallet, r.case_id))
W = pd.concat([W, pd.DataFrame(rows, columns=W.columns)], ignore_index=True)
W.to_csv(os.path.join(D, "data", "wallet_labels.csv"), index=False)
print("A67 resolved prefixes appended:", len(rows))

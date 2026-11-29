"""Run-12 report, PROTOCOL A50: every changed cell of prior_markets and prior_net_long_win_rate between the v1.2.1 release episodes and the
rebuilt episodes (out/v1/episodes_<version>_<design>.parquet), keyed by (t_news_version, control_design, episode_id, role, control_of,
wallet, condition_id, asset_id), and how many A33 win-rate band assignments change. Writes logs/a50_changes.csv and logs/a50_report.json.
Usage: python3 build/v1/a50_report.py <v1.2.1 episodes.parquet>"""
import json, os, sys
import numpy as np, pandas as pd

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OLD = pd.read_parquet(sys.argv[1])
K = ["t_news_version", "control_design", "case_id", "role", "wallet", "condition_id", "asset_id"]  # wallet-history features do not depend on control_of


def band(x):  # A33 bands, as episodes.py
    if pd.isna(x):
        return "none"
    return "lt_0.25" if x < 0.25 else "0.25_0.5" if x < 0.5 else "0.5_0.75" if x < 0.75 else "ge_0.75"


new = []
for v in ["day", "precise"]:
    for d in ["standard", "age_matched", "winrate_matched", "open"]:
        x = pd.read_parquet(os.path.join(D, "out", "v1", f"episodes_{v}_{d}.parquet"))
        x["t_news_version"], x["control_design"] = v, d
        new.append(x)
NEW = pd.concat(new, ignore_index=True)
NEW = NEW.rename(columns={"prior_markets": "n_prior_markets"}) if "prior_markets" in NEW and "n_prior_markets" not in NEW else NEW
# out/v1 role is 'suspected' for every documented episode; the release splits it into suspected / labelled_other_position (A35)
OLD["role_k"] = OLD.role.replace({"labelled_other_position": "suspected"})
NEW["role_k"] = NEW.role
for X in (OLD, NEW):
    X["control_of"] = X.control_of.fillna("").astype(str)
K = [k if k != "role" else "role_k" for k in K]
# control_of: which episode a shared control is attached to (reported separately; not part of the key)
_ck = ["t_news_version", "control_design", "case_id", "role_k", "wallet", "condition_id", "asset_id", "control_of"]
_co = OLD[OLD.role_k != "suspected"][_ck].merge(NEW[NEW.role_k != "suspected"][_ck], how="outer", indicator=True)
CONTROL_OF = dict(control_rows_v121=int((OLD.role_k != "suspected").sum()), control_rows_v130=int((NEW.role_k != "suspected").sum()),
                  same_attachment=int((_co._merge == "both").sum()), attachment_differs_or_new=int((_co._merge == "right_only").sum()))
OLD = OLD.drop_duplicates(K); NEW = NEW.drop_duplicates(K)
m = OLD[K + ["n_prior_markets", "prior_net_long_win_rate"]].merge(NEW[K + ["n_prior_markets", "prior_net_long_win_rate"]], on=K, how="outer",
                                                                    suffixes=("_v121", "_v130"), indicator=True)
both = m[m._merge == "both"].copy()
dm = both.n_prior_markets_v121.astype("Int64") != both.n_prior_markets_v130.astype("Int64")
a, b = both.prior_net_long_win_rate_v121.astype(float), both.prior_net_long_win_rate_v130.astype(float)
dw = ((a - b).abs() > 1e-12) | (a.isna() != b.isna())
both["band_v121"], both["band_v130"] = a.map(band), b.map(band)
db = both.band_v121 != both.band_v130
ch = both[dm | dw].copy()
ch["changed"] = np.where(dm[dm | dw], "prior_markets", "") + np.where(dw[dm | dw], ";prior_net_long_win_rate", "")
ch.drop(columns="_merge").to_csv(os.path.join(D, "logs", "a50_changes.csv"), index=False)
rep = dict(control_of=CONTROL_OF, rows_compared=int(len(both)), rows_only_v121=int((m._merge == "left_only").sum()), rows_only_v130=int((m._merge == "right_only").sum()),
           prior_markets_changed=int(dm.sum()), prior_net_long_win_rate_changed=int(dw.sum()),
           max_abs_win_rate_change=float((a - b).abs()[dw].max()) if dw.any() else 0.0, band_assignments_changed=int(db.sum()),
           band_changes=both[db].groupby(["band_v121", "band_v130"]).size().rename("n").reset_index().to_dict("records"),
           changed_by_role=ch.groupby("role_k").size().to_dict(), changed_by_design=ch.groupby(["t_news_version", "control_design"]).size().rename("n").reset_index().to_dict("records"))
json.dump(rep, open(os.path.join(D, "logs", "a50_report.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in rep.items() if k not in ("changed_by_design",)}, indent=1))

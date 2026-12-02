"""A65 (v1.5.1): one separator in claims.platform. Splits the raw value on '+' and re-joins with ';' (no token added, removed or
reordered); logs every changed value to logs/a65_vocabulary_log.csv. Used by build/v1/tables.py and build/v1/v151_patch.py."""
import os
import pandas as pd

LOG_COLS = ["claim_id", "case_id", "column", "raw_value", "release_value", "amendment"]


def norm_platform(v):
    return v if v is None or v == "" or not isinstance(v, str) else ";".join(t.strip() for t in v.split("+"))


def apply(cl, log_path):
    """cl: claims frame with claim_id, case_id, platform. Returns the frame with platform normalised; writes the log."""
    new = cl.platform.map(norm_platform)
    ch = cl[new.fillna("") != cl.platform.fillna("")]
    log = pd.DataFrame({"claim_id": ch.claim_id, "case_id": ch.case_id, "column": "platform", "raw_value": ch.platform,
                        "release_value": new[ch.index], "amendment": "A65"})[LOG_COLS].sort_values("claim_id")
    log.to_csv(log_path, index=False)
    out = cl.copy(); out["platform"] = new
    return out

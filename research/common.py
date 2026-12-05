"""Shared utilities for PMIT research paper studies (WORKSTREAM 2)."""

from __future__ import annotations

import hashlib
import os
import re
import urllib.request
from pathlib import Path
from typing import Any, Callable

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
LOCAL_DATA_DIR = REPO_ROOT / "dataset" / "release" / "data"
RESEARCH_DIR = REPO_ROOT / "research"
CACHE_DIR = RESEARCH_DIR / ".cache"
HF_BASE_URL = "https://huggingface.co/datasets/ibrhmyi/pmit/resolve/main/data"

DOMINANT_GROUPS: frozenset[str] = frozenset(
    {"bubblemaps-military-cluster", "zachxbt-axiom-2026-02"}
)

NON_INFORMED_FAMILIES: frozenset[str] = frozenset(
    {
        "negative_control",
        "wash_or_self_trading",
        "manipulation",
        "oracle_manipulation",
        "oracle_resolution",
        "resolution_tampering",
        "resolution_pressure",
        "reference_data_tampering",
    }
)

DEFAULT_BOOT_REPS = 2000
DEFAULT_SEED = 20261205


def load_local_table(name: str, columns: list[str] | None = None) -> pd.DataFrame:
    """Load a Parquet table from dataset/release/data/ (read-only)."""
    path = LOCAL_DATA_DIR / f"{name}.parquet"
    if not path.exists():
        raise FileNotFoundError(f"Local table not found: {path}")
    return pd.read_parquet(path, columns=columns)


def ensure_hf_table(filename: str, cache_dir: Path | None = None) -> Path:
    """Download a Parquet file from Hugging Face ibrhmyi/pmit if not cached."""
    target_dir = cache_dir or CACHE_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    local_path = target_dir / filename
    if local_path.exists() and local_path.stat().st_size > 0:
        return local_path
    # Check if already present in LOCAL_DATA_DIR
    repo_copy = LOCAL_DATA_DIR / filename
    if repo_copy.exists() and repo_copy.stat().st_size > 0:
        return repo_copy
    url = f"{HF_BASE_URL}/{filename}"
    tmp_path = target_dir / f".{filename}.{os.getpid()}.part"
    req = urllib.request.Request(url, headers={"User-Agent": "pmit-research/1.0"})
    try:
        written = 0
        with urllib.request.urlopen(req, timeout=300) as resp, open(tmp_path, "wb") as out:
            expected = resp.headers.get("Content-Length")
            while True:
                chunk = resp.read(8 * 1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                written += len(chunk)
        if expected is not None and written != int(expected):
            raise OSError(f"Truncated download for {filename}: expected {expected} bytes, got {written}")
        import pyarrow.parquet as pq
        pq.ParquetFile(tmp_path)
        tmp_path.replace(local_path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise
    return local_path


def is_eligible_positive_case(cases_df: pd.DataFrame) -> pd.Series:
    """Return boolean mask for positive-allegation cases (Decision D3)."""
    not_explicit_false = cases_df["is_positive"].fillna(True).astype(bool)
    fam = cases_df["family"].fillna("").astype(str)
    # Keep cases whose family is not purely non-informed-trading
    def _has_informed_family(f: str) -> bool:
        parts = [p.strip() for p in f.split(";") if p.strip()]
        if not parts:
            return True
        return any(p not in NON_INFORMED_FAMILIES for p in parts)

    return not_explicit_false & fam.map(_has_informed_family)


def cluster_bootstrap_mean(
    group_values: pd.Series | np.ndarray,
    n_boot: int = DEFAULT_BOOT_REPS,
    seed: int = DEFAULT_SEED,
    null_value: float = 0.0,
) -> dict[str, Any]:
    """Cluster bootstrap over independent group-level summary values.

    `group_values` must contain ONE value per independent `benchmark_group_id`
    (already aggregated within each group). NaNs are dropped before bootstrapping.
    """
    arr = np.asarray(group_values, dtype=float)
    arr = arr[np.isfinite(arr)]
    n = len(arr)
    if n == 0:
        return {
            "n_groups": 0,
            "mean": None,
            "median": None,
            "se": None,
            "ci_low": None,
            "ci_high": None,
            "p_value": None,
            "n_boot": n_boot,
            "seed": seed,
        }
    point = float(np.mean(arr))
    med = float(np.median(arr))
    if n == 1:
        return {
            "n_groups": 1,
            "mean": point,
            "median": med,
            "se": 0.0,
            "ci_low": point,
            "ci_high": point,
            "p_value": None,
            "n_boot": n_boot,
            "seed": seed,
        }
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    boot_means = arr[idx].mean(axis=1)
    se = float(np.std(boot_means, ddof=1))
    ci_low, ci_high = [float(x) for x in np.percentile(boot_means, [2.5, 97.5])]
    # Two-sided bootstrap p-value relative to null_value
    p_le = float(np.mean(boot_means <= null_value))
    p_ge = float(np.mean(boot_means >= null_value))
    p_val = float(min(1.0, 2.0 * min(p_le, p_ge)))
    return {
        "n_groups": int(n),
        "mean": point,
        "median": med,
        "se": se,
        "ci_low": ci_low,
        "ci_high": ci_high,
        "p_value": p_val,
        "n_boot": n_boot,
        "seed": seed,
    }


def cluster_bootstrap_ratio(
    group_num: pd.Series | np.ndarray,
    group_den: pd.Series | np.ndarray,
    n_boot: int = DEFAULT_BOOT_REPS,
    seed: int = DEFAULT_SEED,
) -> dict[str, Any]:
    """Cluster bootstrap of a ratio sum(num)/sum(den) resampling groups."""
    num = np.asarray(group_num, dtype=float)
    den = np.asarray(group_den, dtype=float)
    mask = np.isfinite(num) & np.isfinite(den) & (den > 0)
    num, den = num[mask], den[mask]
    n = len(num)
    if n == 0:
        return {
            "n_groups": 0,
            "ratio": None,
            "se": None,
            "ci_low": None,
            "ci_high": None,
            "n_boot": n_boot,
            "seed": seed,
        }
    point = float(num.sum() / den.sum())
    if n == 1:
        return {
            "n_groups": 1,
            "ratio": point,
            "se": 0.0,
            "ci_low": point,
            "ci_high": point,
            "n_boot": n_boot,
            "seed": seed,
        }
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    boot_den = den[idx].sum(axis=1)
    boot_num = num[idx].sum(axis=1)
    valid = boot_den > 0
    boot_ratios = boot_num[valid] / boot_den[valid]
    se = float(np.std(boot_ratios, ddof=1))
    ci_low, ci_high = [float(x) for x in np.percentile(boot_ratios, [2.5, 97.5])]
    return {
        "n_groups": int(n),
        "ratio": point,
        "se": se,
        "ci_low": ci_low,
        "ci_high": ci_high,
        "n_boot": n_boot,
        "seed": seed,
    }


def with_and_without_dominant(
    df: pd.DataFrame,
    group_col: str,
    fn: Callable[[pd.DataFrame], Any],
) -> dict[str, Any]:
    """Run an analysis function on full sample and excluding dominant clusters."""
    return {
        "full": fn(df),
        "excl_dominant": fn(df[~df[group_col].isin(DOMINANT_GROUPS)]),
    }


def check_no_personal_names(paths: list[Path]) -> list[tuple[str, str]]:
    """Verify no withheld personal-name hashes appear in given text/csv/tex files."""
    hash_file = REPO_ROOT / "dataset" / "tests" / "name_hashes.txt"
    hashes = {
        line.strip()
        for line in hash_file.read_text(encoding="utf-8").splitlines()
        if re.fullmatch(r"[0-9a-f]{64}", line.strip())
    }
    hits: list[tuple[str, str]] = []
    for path in paths:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        # Strip URLs (same rule as CI personal-name check)
        text = re.sub(r"https?://\S+", " ", text)
        words = re.findall(
            r"[a-z0-9']+", text.lower().replace("-", " ").replace("_", " ")
        )
        for n in (1, 2, 3):
            for i in range(len(words) - n + 1):
                gram = " ".join(words[i : i + n])
                if hashlib.sha256(gram.encode()).hexdigest() in hashes:
                    hits.append((str(path), gram))
    return hits

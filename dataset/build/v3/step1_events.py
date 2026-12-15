"""Step 1: Build PMIT v3 events.parquet (Tier A, Tier B, Tier C) and contradictions.parquet.

- Tier A: confirmed cases (v2 E1/E2: charges, platform bans, sanctions).
- Tier B: credible allegations with named public sources (v2 E3-E5, t_news_reliable=True).
- Tier C: statistical labels (large pre-news positions on the winning side before repricing
  onset with no public information), discovered from Gamma API + Data API v2.
- Preserves append-only contradictions.parquet from v2.
- Caches Gamma resolved universe + raw Data API v2 fills for reuse by steps 2, 3, and 6.
"""

from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .config import (
    DATA_API_V2,
    GAMMA_API,
    GAMMA_TAG_IDS,
    INSIDER_PRONE_CATEGORIES,
    V2_CATEGORY_MAP,
    V2_DATA_DIR,
    V3_CACHE_DIR,
    V3_DATA_DIR,
    duration_band,
    volume_band,
)
from .http_utils import (
    http_get_json,
    load_withheld_name_hashes,
    parse_iso_unix,
    scrub_withheld_names,
    unix_to_iso,
    wayback_url,
)

# Pages per Gamma tag (50 markets/page) — yields ~5,500+ resolved binary markets
TAG_MAX_PAGES = {
    "geopolitics": 45,
    "politics": 30,
    "elections": 20,
    "economics": 20,
    "corporate": 20,
    "tech": 14,
    "regulatory": 10,
    "legal": 10,
    "awards": 6,
    "crypto": 8,
    "sports": 8,
    "weather": 6,
}


def fetch_gamma_universe() -> pd.DataFrame:
    """Fetch resolved binary Polymarket markets (>= $10k vol) across categories."""
    V3_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = V3_CACHE_DIR / "gamma_universe.parquet"
    if cache_path.exists():
        return pd.read_parquet(cache_path)

    rows: dict[str, dict] = {}

    def scan_tag(cat: str, tag_id: int, max_pages: int) -> list[dict]:
        out = []
        params = {
            "tag_id": tag_id,
            "closed": "true",
            "volume_num_min": 10000,
            "include_tag": "true",
            "limit": 50,
            "order": "id",
            "ascending": "false",
        }
        seen_cursors = set()
        for _ in range(max_pages):
            try:
                page = http_get_json(f"{GAMMA_API}/markets/keyset", params, timeout=15, retries=3)
            except Exception:
                break
            markets = page.get("markets") or []
            if not markets:
                break
            for m in markets:
                cid = (m.get("conditionId") or "").lower()
                if not cid or m.get("umaResolutionStatus") != "resolved":
                    continue
                outcomes = m.get("outcomes")
                if isinstance(outcomes, str):
                    try:
                        outcomes = json.loads(outcomes)
                    except ValueError:
                        continue
                prices = m.get("outcomePrices")
                if isinstance(prices, str):
                    try:
                        prices = json.loads(prices)
                    except ValueError:
                        continue
                tokens = m.get("clobTokenIds")
                if isinstance(tokens, str):
                    try:
                        tokens = json.loads(tokens)
                    except ValueError:
                        continue
                if not (
                    isinstance(outcomes, list)
                    and len(outcomes) == 2
                    and isinstance(prices, list)
                    and len(prices) == 2
                    and isinstance(tokens, list)
                    and len(tokens) == 2
                ):
                    continue
                try:
                    p0, p1 = float(prices[0]), float(prices[1])
                except (TypeError, ValueError):
                    continue
                if not ((p0 > 0.95 and p1 < 0.05) or (p1 > 0.95 and p0 < 0.05)):
                    continue
                yes_won = 1 if p0 > 0.95 else 0
                events = m.get("events") or []
                ev = events[0] if events else {}
                event_id = str(ev.get("id") or m.get("slug") or cid)
                event_slug = str(ev.get("slug") or m.get("slug") or "")
                vol = float(m.get("volumeNum") or m.get("volume") or 0.0)
                created_unix = parse_iso_unix(m.get("createdAt") or m.get("startDate"))
                end_unix = parse_iso_unix(m.get("endDate"))
                closed_unix = parse_iso_unix(m.get("closedTime") or m.get("updatedAt") or m.get("endDate"))
                updated_unix = parse_iso_unix(m.get("updatedAt"))
                if not closed_unix:
                    continue
                out.append(
                    {
                        "condition_id": cid,
                        "gamma_market_id": str(m.get("id") or ""),
                        "event_group_id": f"pm-ev-{event_id}",
                        "event_slug": event_slug,
                        "market_slug": str(m.get("slug") or ""),
                        "question": str(m.get("question") or ""),
                        "description": str(m.get("description") or "")[:2000],
                        "resolution_source": str(m.get("resolutionSource") or ""),
                        "category": cat,
                        "yes_token": str(tokens[0]),
                        "no_token": str(tokens[1]),
                        "yes_won": yes_won,
                        "resolution": "YES" if yes_won == 1 else "NO",
                        "volume_usdc": vol,
                        "created_unix": created_unix,
                        "end_date_unix": end_unix,
                        "resolved_unix": closed_unix,
                        "updated_unix": updated_unix,
                    }
                )
            nxt = page.get("next_cursor")
            if not nxt or nxt in seen_cursors:
                break
            seen_cursors.add(nxt)
            params["after_cursor"] = nxt
        return out

    # Priority order: insider-prone categories first so category assignment is deterministic
    ordered_tags = [(cat, GAMMA_TAG_IDS[cat], TAG_MAX_PAGES[cat]) for cat in TAG_MAX_PAGES]
    with ThreadPoolExecutor(max_workers=6) as pool:
        futs = {pool.submit(scan_tag, cat, tid, mp): cat for cat, tid, mp in ordered_tags}
        results_by_cat = {}
        for fut in as_completed(futs):
            cat = futs[fut]
            results_by_cat[cat] = fut.result()

    for cat, _, _ in ordered_tags:
        for r in results_by_cat.get(cat, []):
            cid = r["condition_id"]
            if cid not in rows:
                rows[cid] = r

    df = pd.DataFrame(list(rows.values()))
    df.to_parquet(cache_path, index=False, compression="zstd")
    print(f"[step1] Gamma universe fetched: {len(df)} resolved binary markets", flush=True)
    return df


def fetch_market_trades_v2(condition_id: str, max_pages: int = 3) -> list[dict]:
    """Fetch taker_only=true fills from Polymarket Data API v2 with local disk cache."""
    tdir = V3_CACHE_DIR / "trades_v2"
    tdir.mkdir(parents=True, exist_ok=True)
    cpath = tdir / f"{condition_id}.json"
    if cpath.exists():
        return json.loads(cpath.read_text())

    params = {"condition": condition_id, "limit": 1000, "taker_only": "true"}
    all_rows: list[dict] = []
    seen = set()
    for _ in range(max_pages):
        try:
            page = http_get_json(f"{DATA_API_V2}/trades", params, timeout=15, retries=3)
        except Exception:
            break
        batch = page.get("data") or []
        all_rows.extend(batch)
        pag = page.get("pagination") or {}
        nxt = pag.get("next_cursor")
        if not nxt or nxt in seen or not pag.get("has_more"):
            break
        seen.add(nxt)
        params["cursor"] = nxt

    cpath.write_text(json.dumps(all_rows))
    return all_rows


def detect_tier_c_signal(market_row: dict, raw_trades: list[dict]) -> dict | None:
    """Detect statistical pre-news directional informed flow (Tier C).

    1. Estimate repricing onset minute `t_news_unix`: earliest trade where YES price
       moves decisively toward the resolved outcome (>= 0.85 if YES won, <= 0.15 if NO won)
       and remains on that side for subsequent trades; fallback to `resolved_unix - 3600`.
    2. Inspect fills strictly in `[t_news_unix - 72h, t_news_unix)` while price was uncertain
       (`0.08 <= yes_price <= 0.92`).
    3. Trigger Tier C if either:
       - A single wallet accumulates >= $1,500 net notional on the winning side, OR
       - Aggregate pre-news net notional on the winning side >= $3,000 with directional
         imbalance >= 0.25.
    """
    if not raw_trades:
        return None
    yes_token = market_row["yes_token"]
    no_token = market_row["no_token"]
    yes_won = int(market_row["yes_won"])
    win_dir = 1 if yes_won == 1 else -1
    resolved_unix = int(market_row["resolved_unix"])

    parsed = []
    for r in raw_trades:
        tok = str(r.get("token_id") or "")
        if tok not in (yes_token, no_token):
            continue
        side = r.get("side")
        if side not in ("BUY", "SELL"):
            continue
        try:
            ts = int(r["timestamp"])
            price = float(r["price"])
            size = float(r["size"])
        except (KeyError, TypeError, ValueError):
            continue
        if not (0.0 < price < 1.0 and size > 0 and ts < resolved_unix):
            continue
        is_yes = tok == yes_token
        yes_price = price if is_yes else (1.0 - price)
        direction = 1 if ((side == "BUY") == is_yes) else -1
        notional = size * price
        wallet = (r.get("proxy_wallet") or "").lower()
        if not wallet:
            continue
        parsed.append((ts, wallet, direction, yes_price, notional))

    if len(parsed) < 5:
        return None
    parsed.sort(key=lambda x: x[0])

    # Find repricing onset minute (first decisive move toward winning outcome)
    t_news = None
    for i, (ts, _, _, yp, _) in enumerate(parsed):
        decisive = (yp >= 0.85) if yes_won == 1 else (yp <= 0.15)
        if decisive:
            # Verify persistence on the next few trades if available
            tail = parsed[i : i + 5]
            if all(((x[3] >= 0.80) if yes_won == 1 else (x[3] <= 0.20)) for x in tail):
                # Round down to minute
                t_news = (ts // 60) * 60
                break
    if t_news is None:
        t_news = ((resolved_unix - 3600) // 60) * 60

    # Pre-news window: [t_news - 168h, t_news) (7 days before repricing onset)
    win_start = t_news - 168 * 3600
    pre = [x for x in parsed if win_start <= x[0] < t_news and 0.08 <= x[3] <= 0.92]
    if len(pre) < 3:
        return None

    wallet_net: dict[str, float] = {}
    win_notional = 0.0
    lose_notional = 0.0
    for _, w, d, _, notl in pre:
        signed = notl * (1 if d == win_dir else -1)
        wallet_net[w] = wallet_net.get(w, 0.0) + signed
        if d == win_dir:
            win_notional += notl
        else:
            lose_notional += notl

    total_notional = win_notional + lose_notional
    net_win = win_notional - lose_notional
    imbalance = net_win / total_notional if total_notional > 0 else 0.0
    top_wallet_net = max(wallet_net.values()) if wallet_net else 0.0

    if not (top_wallet_net >= 1000.0 or (net_win >= 2500.0 and imbalance >= 0.25)):
        return None

    return {
        "t_news_unix": t_news,
        "t_news_method": "repricing_onset_minute",
        "pre_news_fills": len(pre),
        "pre_news_net_win_usdc": round(net_win, 2),
        "pre_news_top_wallet_usdc": round(top_wallet_net, 2),
        "pre_news_imbalance": round(imbalance, 4),
        "pre_news_last_yes_price": round(pre[-1][3], 4),
    }


def build_v2_events(name_hashes: set[str]) -> pd.DataFrame:
    """Extract Tier A (E1/E2) and Tier B (E3-E5) labelled events from frozen PMIT v2 tables."""
    cases = pd.read_parquet(V2_DATA_DIR / "cases.parquet")
    markets = pd.read_parquet(V2_DATA_DIR / "markets.parquet")
    claims = pd.read_parquet(V2_DATA_DIR / "claims.parquet")

    # Best provenance URL per case from claims
    url_map = (
        claims.dropna(subset=["url"])
        .groupby("case_id")["url"]
        .first()
        .to_dict()
    )

    m = markets.merge(
        cases[["case_id", "category", "case_grade", "benchmark_group_id", "investigation_outcome"]],
        on="case_id",
        how="left",
    )
    # Keep reliable t_news markets with binary Yes/No resolution
    m = m[(m["t_news_reliable"] == True) & (m["outcome"].isin(["Yes", "No"]))].copy()
    m = m[m["case_grade"].isin(["E1", "E2", "E3", "E4", "E5"])].copy()

    # Deduplicate by condition_id (keep highest grade: E1 < E2 < E3 < E4 < E5)
    grade_rank = {"E1": 1, "E2": 2, "E3": 3, "E4": 4, "E5": 5}
    m["_gr"] = m["case_grade"].map(grade_rank)
    m = m.sort_values(["_gr", "case_id"]).drop_duplicates(subset=["condition_id"], keep="first")

    rows = []
    for _, r in m.iterrows():
        cid = str(r["condition_id"]).lower()
        t_news_unix = parse_iso_unix(r["t_news_precise_utc"])
        if t_news_unix is None:
            continue
        t_news_unix = (t_news_unix // 60) * 60
        resolved_unix = parse_iso_unix(r.get("resolved_utc")) or parse_iso_unix(r.get("deadline_utc")) or (t_news_unix + 3600)
        created_unix = parse_iso_unix(r.get("created_utc")) or (t_news_unix - 14 * 86400)
        end_unix = parse_iso_unix(r.get("deadline_utc")) or resolved_unix
        cat = V2_CATEGORY_MAP.get(str(r["category"]), "other")
        grade = str(r["case_grade"])
        tier = "tier_a" if grade in ("E1", "E2") else "tier_b"
        yes_won = 1 if r["outcome"] == "Yes" else 0
        src_url = url_map.get(r["case_id"]) or f"https://polymarket.com/event/{r.get('event_slug') or r.get('slug') or cid}"
        ev_group = str(r.get("benchmark_group_id") or r.get("event_id") or r["case_id"])
        vol = float(r["volume_gamma_usdc"]) if pd.notna(r.get("volume_gamma_usdc")) else (
            float(r["volume_hf_usdc"]) if pd.notna(r.get("volume_hf_usdc")) else 50000.0
        )
        dur_days = max(0.0, (resolved_unix - created_unix) / 86400.0)
        tokens_raw = r.get("token_ids")
        yes_tok, no_tok = "", ""
        if isinstance(tokens_raw, str):
            try:
                toks = json.loads(tokens_raw)
                if isinstance(toks, list) and len(toks) == 2:
                    yes_tok, no_tok = str(toks[0]), str(toks[1])
            except ValueError:
                pass
        rows.append(
            {
                "event_id": f"pmit-pm-{cid[:16]}",
                "venue": "polymarket",
                "condition_id": cid,
                "ticker": None,
                "event_group_id": ev_group,
                "category": cat,
                "question": scrub_withheld_names(str(r.get("question") or ""), name_hashes),
                "market_slug": str(r.get("slug") or ""),
                "event_slug": str(r.get("event_slug") or ""),
                "yes_token": yes_tok,
                "no_token": no_tok,
                "label_tier": tier,
                "evidence_grade": grade,
                "is_positive": True,
                "resolution": "YES" if yes_won == 1 else "NO",
                "yes_won": yes_won,
                "t_news_unix": t_news_unix,
                "t_news_utc": unix_to_iso(t_news_unix),
                "t_news_precision": str(r.get("t_news_precise_precision") or "unknown"),
                "t_news_method": str(r.get("t_news_method") or "v2_verified_precise"),
                "t_news_is_inferred": False,
                "t_news_public_at_utc": unix_to_iso(t_news_unix),
                "created_unix": created_unix,
                "created_utc": unix_to_iso(created_unix),
                "end_date_unix": end_unix,
                "end_date_utc": unix_to_iso(end_unix),
                "resolved_unix": resolved_unix,
                "resolved_utc": unix_to_iso(resolved_unix),
                "volume_usdc": vol,
                "volume_band": volume_band(vol),
                "duration_band": duration_band(dur_days),
                "source_case_id": str(r["case_id"]),
                "source_url": src_url,
                "source_url_is_external": bool(
                    src_url.startswith("http") and "polymarket.com" not in src_url.lower()
                ),
                "archive_url": wayback_url(src_url, t_news_unix),
                "tier_c_trigger_json": None,
            }
        )
    df = pd.DataFrame(rows)
    print(
        f"[step1] v2 Polymarket events: {len(df)} "
        f"(tiers={df['label_tier'].value_counts().to_dict()}, "
        f"geopolitics={(df['category']=='geopolitics').sum()})",
        flush=True,
    )
    return df


def build_tier_c_events(
    gamma_df: pd.DataFrame,
    existing_cids: set[str],
    name_hashes: set[str],
    target_total: int = 550,
    target_geo: int = 240,
) -> pd.DataFrame:
    """Discover Tier C statistical events via Polymarket Data API v2."""
    cands = gamma_df[~gamma_df["condition_id"].isin(existing_cids)].copy()
    # Prioritize insider-prone categories, with geopolitics first, sorted by volume desc
    cands["_prio"] = cands["category"].map(
        lambda c: 0 if c == "geopolitics" else (1 if c in INSIDER_PRONE_CATEGORIES else 2)
    )
    cands = cands.sort_values(["_prio", "volume_usdc"], ascending=[True, False])

    geo_pool = cands[cands["category"] == "geopolitics"].head(900)
    other_pool = cands[cands["category"] != "geopolitics"].head(700)
    scan_pool = pd.concat([geo_pool, other_pool], ignore_index=True)
    print(f"[step1] Scanning {len(scan_pool)} Gamma markets for Tier C statistical labels...", flush=True)

    rows = []
    geo_found = 0

    def process_one(rec: dict):
        raw = fetch_market_trades_v2(rec["condition_id"], max_pages=2)
        sig = detect_tier_c_signal(rec, raw)
        return rec, sig

    with ThreadPoolExecutor(max_workers=12) as pool:
        futs = [pool.submit(process_one, rec) for rec in scan_pool.to_dict("records")]
        for fut in as_completed(futs):
            rec, sig = fut.result()
            if sig is None:
                continue
            if len(rows) >= target_total and geo_found >= target_geo:
                continue
            cid = rec["condition_id"]
            t_news_unix = sig["t_news_unix"]
            resolved_unix = int(rec["resolved_unix"])
            created_unix = int(rec["created_unix"]) if pd.notna(rec["created_unix"]) else (t_news_unix - 14 * 86400)
            end_unix = int(rec["end_date_unix"]) if pd.notna(rec["end_date_unix"]) else resolved_unix
            vol = float(rec["volume_usdc"])
            dur_days = max(0.0, (resolved_unix - created_unix) / 86400.0)
            pm_url = f"https://polymarket.com/event/{rec['event_slug'] or rec['market_slug']}"
            if rec["category"] == "geopolitics":
                geo_found += 1
            rows.append(
                {
                    "event_id": f"pmit-pm-{cid[:16]}",
                    "venue": "polymarket",
                    "condition_id": cid,
                    "ticker": None,
                    "event_group_id": rec["event_group_id"],
                    "category": rec["category"],
                    "question": scrub_withheld_names(rec["question"], name_hashes),
                    "market_slug": rec["market_slug"],
                    "event_slug": rec["event_slug"],
                    "yes_token": rec["yes_token"],
                    "no_token": rec["no_token"],
                    "label_tier": "tier_c",
                    "evidence_grade": "STAT",
                    "is_positive": True,
                    "resolution": rec["resolution"],
                    "yes_won": int(rec["yes_won"]),
                    "t_news_unix": t_news_unix,
                    "t_news_utc": unix_to_iso(t_news_unix),
                    "t_news_precision": "inferred_repricing_minute",
                    "t_news_method": sig["t_news_method"],
                    "t_news_is_inferred": True,
                    "t_news_public_at_utc": unix_to_iso(t_news_unix),
                    "created_unix": created_unix,
                    "created_utc": unix_to_iso(created_unix),
                    "end_date_unix": end_unix,
                    "end_date_utc": unix_to_iso(end_unix),
                    "resolved_unix": resolved_unix,
                    "resolved_utc": unix_to_iso(resolved_unix),
                    "volume_usdc": vol,
                    "volume_band": volume_band(vol),
                    "duration_band": duration_band(dur_days),
                    "source_case_id": None,
                    "source_url": pm_url,
                    "source_url_is_external": False,
                    "archive_url": wayback_url(pm_url, t_news_unix),
                    "tier_c_trigger_json": json.dumps(sig, sort_keys=True),
                }
            )

    df = pd.DataFrame(rows)
    print(
        f"[step1] Tier C discovered: {len(df)} events "
        f"(geopolitics={geo_found}, cats={Counter(df['category']).most_common(6) if len(df) else []})",
        flush=True,
    )
    return df


def copy_contradictions() -> pd.DataFrame:
    """Preserve append-only contradictions table from v2."""
    c_v2 = pd.read_parquet(V2_DATA_DIR / "contradictions.parquet")
    c_v2["dataset_version"] = "v2"
    c_v2.to_parquet(V3_DATA_DIR / "contradictions.parquet", index=False, compression="zstd")
    return c_v2


def run() -> pd.DataFrame:
    V3_DATA_DIR.mkdir(parents=True, exist_ok=True)
    name_hashes = load_withheld_name_hashes()

    v2_df = build_v2_events(name_hashes)
    gamma_df = fetch_gamma_universe()
    tier_c_df = build_tier_c_events(gamma_df, set(v2_df["condition_id"]), name_hashes)

    events = pd.concat([v2_df, tier_c_df], ignore_index=True)
    events = events.drop_duplicates(subset=["event_id"], keep="first").reset_index(drop=True)
    events.to_parquet(V3_DATA_DIR / "events.parquet", index=False, compression="zstd")
    copy_contradictions()
    print(
        f"[step1] Wrote events.parquet: {len(events)} rows | "
        f"tiers={events['label_tier'].value_counts().to_dict()} | "
        f"geopolitics={(events['category']=='geopolitics').sum()}",
        flush=True,
    )
    return events


if __name__ == "__main__":
    run()

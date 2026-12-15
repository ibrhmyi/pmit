"""Build the bounded development evidence ledger; never read locked labels."""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

import pyarrow.parquet as pq

from .direction import BINARY, binary_tokens

HERE = Path(__file__).resolve().parent
DATASET = HERE.parent
V3 = DATASET / "v3/data"
LEGACY = DATASET / "release/data"
GRADES = {"E1", "E2", "E3", "E4", "E5"}


def timestamp(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return int((parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)).timestamp())


def sha256(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else stream_hash(f)


def stream_hash(f):
    digest = hashlib.sha256()
    for chunk in iter(lambda: f.read(1024 * 1024), b""):
        digest.update(chunk)
    return digest.hexdigest()


def parquet(root, name, columns, **kwargs):
    return pq.read_table(root / (name + ".parquet"), columns=columns.split(), **kwargs).to_pylist()


def download(doc):
    receipt = {**doc, "known_at": timestamp(doc["published"]) + 86399, "content_sha256": None,
               "archive_captured_at": None, "hash_scope": "HTTP response bytes"}
    try:
        with urlopen(Request(doc["url"], headers={"User-Agent": "PMIT v4 evidence review"}), timeout=15) as f:
            body = f.read(8_000_001)
            if len(body) > 8_000_000 or not body:
                raise ValueError("invalid response size")
            receipt.update(content_sha256=hashlib.sha256(body).hexdigest(),
                           fetched_at=int(datetime.now(timezone.utc).timestamp()), status="DOWNLOADED")
            return receipt, body
    except (OSError, ValueError) as error:
        receipt.update(status="UNAVAILABLE", retrieval_error=str(error))
        return receipt, None


def source_receipts(review, refresh):
    if not refresh:
        return read_json("receipts.json"), read_json("ffic_crosswalk.json")
    revision = review["ffic_revision"]
    ffic = {"id": "ffic-v1", "published": "2026-12-15", "type": "reference_inventory",
            "url": f"https://raw.githubusercontent.com/ForesightFlow/datasets/{revision}/ffic-inventory/ffic-v1.jsonl",
            "licence": "CC BY 4.0; source inventory case IDs/prefixes only"}
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(download, [ffic, *review["documents"]]))
    if not results[0][1]:
        raise RuntimeError("FFIC refresh failed; existing snapshot left unchanged")
    inventory = []
    for line in results[0][1].splitlines():
        raw = json.loads(line)
        case_id, status, reason = review["ffic_cases"][raw["case_id"]]
        inventory.append({
            "id": raw["case_id"], "linked_case_id": case_id, "status": status,
            "reason": reason, "source_id": ffic["id"], "known_at": timestamp(review["freeze_date"]),
            "market_prefixes": [m["market_id_prefix"] for m in raw["markets"]],
        })
    return [receipt for receipt, _ in results], inventory


def read_json(name):
    return json.loads((HERE / "data" / name).read_text())


def public_inputs():
    rows = parquet(
        V3, "events", "venue condition_id ticker source_case_id category created_unix resolved_unix "
        "t_news_unix t_news_precision t_news_is_inferred",
        filters=[("split", "in", ["train", "validation"])],
    )
    return [r for r in rows if r["source_case_id"]]


def infer_legacy_case_roster(cases, market_rows):
    """Outcome-blind roster cross-check against the v3 README aggregate of 47.

    Reconstruct source-case nominations from upstream public identities, not
    v3 holdout memberships. The extra four only receive case-level reviews.
    """
    ranked = sorted(market_rows, key=lambda r: (cases[r["case_id"]]["case_grade"] or "Z", r["case_id"]))
    linked = {}
    for r in ranked:
        if (cases[r["case_id"]]["case_grade"] in GRADES and r["t_news_reliable"]
                and r["t_news_precise_utc"] and binary_tokens(r["outcomes"], r["token_ids"])):
            linked.setdefault(r["condition_id"], r["case_id"])
    kalshi = {}
    for r in parquet(LEGACY, "kalshi_markets", "case_id ticker"):
        kalshi.setdefault(r["ticker"], r["case_id"])
    return set(linked.values()) | set(kalshi.values())


def clock_status(event):
    if not event["created_unix"] < event["t_news_unix"] <= event["resolved_unix"]:
        return "OUTSIDE_LEGACY_MARKET_LIFE"
    if event["t_news_is_inferred"]:
        return "INFERRED_NOT_FIRST_PUBLIC"
    return "UNVERIFIED_FIRST_PUBLIC_AND_TRADE_STOP"


def build_ledger(review, receipts, ffic):
    freeze = timestamp(review["freeze_date"]) + 86399
    events = public_inputs()
    observed_cases = {r["source_case_id"] for r in events}
    cases = {r["case_id"]: r for r in parquet(LEGACY, "cases", "case_id case_grade venue family investigation_outcome")}
    markets = parquet(LEGACY, "markets", "condition_id case_id token_ids outcomes t_news_reliable t_news_precise_utc")
    nominated = infer_legacy_case_roster(cases, markets)
    if len(nominated) != 47 or not observed_cases <= nominated:
        raise ValueError("legacy roster no longer agrees with frozen v3 input")
    sources = list(receipts)
    for name in ("cases", "claims", "claim_positions", "claim_wallet_links", "contradictions", "markets", "kalshi_markets"):
        path = LEGACY / f"{name}.parquet"
        sources.append({"id": f"pmit-{name}", "url": f"dataset/release/data/{name}.parquet",
                        "known_at": freeze, "content_sha256": sha256(path), "hash_scope": "PMIT table bytes, not cited documents",
                        "licence": "CC BY 4.0", "type": "legacy_release", "archive_captured_at": None})
    docs = defaultdict(list)
    for r in review["documents"]:
        docs[r["case_id"]].append(r)
    episode_for = lambda case_id: review["episode_aliases"].get(case_id, case_id)
    episodes = {}
    for case_id in sorted(nominated | set(docs)):
        episode_id = episode_for(case_id)
        episode = episodes.setdefault(episode_id, {
            "id": episode_id, "known_at": freeze, "case_ids": [], "occurred_at": None,
            "first_public_at": None, "first_observed_at": None,
        })
        episode["case_ids"].append(case_id)
    claims = {}
    for r in parquet(LEGACY, "claims", "claim_id case_id url source_class stance claim_date"):
        if r["case_id"] in nominated:
            claims[r["claim_id"]] = {
                "id": r["claim_id"], "case_id": r["case_id"], "known_at": freeze,
                "source_id": "pmit-claims", "citation_url": r["url"], "source_class": r["source_class"],
                "stance": r["stance"], "allegation_published_at": r["claim_date"],
            }
    for doc in review["documents"]:
        claims[doc["id"]] = {
            "id": doc["id"], "case_id": doc["case_id"], "known_at": freeze, "source_id": doc["id"],
            "citation_url": doc["url"], "source_class": doc["type"], "stance": "reviewed",
            "allegation_published_at": doc["published"],
        }
    contradictions = []
    blocked = set()
    for r in parquet(LEGACY, "contradictions", "contradiction_id claim_id case_id field found_utc"):
        if r["case_id"] in nominated:
            episode_id = episode_for(r["case_id"])
            blocked.add(episode_id)
            contradictions.append({
                "id": r["contradiction_id"], "known_at": int(r["found_utc"].timestamp()),
                "episode_id": episode_id, "claim_id": r["claim_id"], "assertion_id": None,
                "field": r["field"], "status": "open", "supersedes": None, "source_id": "pmit-contradictions",
            })
    positions = defaultdict(list)
    keys = {(r["source_case_id"], r["condition_id"]) for r in events if r["venue"] == "polymarket"}
    for r in parquet(LEGACY, "claim_positions", "case_id condition_id claim_id side mapping_basis"):
        key = r["case_id"], r["condition_id"]
        if key in keys and r["side"].upper() in BINARY:
            positions[key].append({"claim_id": r["claim_id"], "side": r["side"].upper(),
                                   "mapping_basis": r["mapping_basis"], "claim_present": r["claim_id"] in claims})
    mappings = defaultdict(dict)
    for row in markets:
        key = row["case_id"], row["condition_id"]
        tokens = binary_tokens(row["outcomes"], row["token_ids"])
        if key in keys and tokens:
            mappings[key][tuple(sorted(tokens.items()))] = tokens
    market_rows = []
    proxy_counts = Counter()
    for r in events:
        case_id, market_id = r["source_case_id"], r["condition_id"] if r["venue"] == "polymarket" else r["ticker"]
        key = case_id, market_id
        candidates = positions[key]
        token_maps = list(mappings[key].values())
        if candidates:
            proxy_counts[case_id] += 1
        reasons = [clock_status(r)]
        if not candidates:
            reasons.append("NO_LINKED_LEGACY_SIDE")
        else:
            if any(c["mapping_basis"] == "event_ladder_rungs_after_event_date" for c in candidates):
                reasons.append("LADDER_MAPPING_NOT_ACTOR_SIDE_EVIDENCE")
            if any(not c["claim_present"] for c in candidates):
                reasons.append("MISSING_PARENT_CLAIM")
            if episode_for(case_id) in blocked:
                reasons.append("OPEN_LEGACY_CONTRADICTION")
            if case_id == "polymarket-journalist-pressure-2026-03":
                reasons.append("RESOLUTION_PRESSURE_NOT_PRIVATE_ACCESS")
            reasons.append("LEGACY_PROXY_NOT_READJUDICATED_ASSERTION")
        market_rows.append({
            "market_id": market_id, "venue": r["venue"], "case_id": case_id,
            "episode_id": episode_for(case_id), "category": r["category"], "known_at": freeze,
            "legacy_open_at": r["created_unix"], "legacy_upper_bound_at": r["resolved_unix"],
            "legacy_cutoff_at": r["t_news_unix"], "legacy_cutoff_precision": r["t_news_precision"],
            "first_public_at": None, "eligible": False, "liquidity_band": None, "source_id": "pmit-markets",
            "token_map": token_maps[0] if len(token_maps) == 1 else None,
            "candidates": candidates, "exclusion_reasons": reasons,
        })
    source_by_id = {r["id"]: r for r in sources}
    assertions = []
    for r in review["market_assertions"]:
        key = r["case_id"], r["market_id"]
        if key not in keys or r["side"] not in BINARY:
            raise ValueError(f"reviewed assertion has no public binary market mapping: {r['id']}")
        source = source_by_id[r["source_id"]]
        assertions.append({
            **{k: r[k] for k in ("id", "case_id", "market_id", "entity_id", "side")},
            "episode_id": episode_for(r["case_id"]), "known_at": freeze,
            "activity_start_at": None, "first_public_at": None,
            "evidence": [{
                "source_id": source["id"], "roles": r["roles"], "known_at": source["known_at"],
                "content_sha256": source["content_sha256"], "archive_captured_at": source["archive_captured_at"],
            }],
            "position_coverage": "UNRECONCILED",
        })
    reviews = []
    for case_id in sorted(nominated | set(docs)):
        reasons = []
        if case_id in nominated and case_id not in observed_cases:
            reasons.append("UPSTREAM_CASE_ONLY_NO_V3_MARKET_LABEL_ACCESS")
        if not proxy_counts[case_id]:
            reasons.append("NO_REVIEWABLE_LEGACY_SIDE_PROXY")
        if episode_for(case_id) in blocked:
            reasons.append("OPEN_LEGACY_CONTRADICTION")
        reasons.extend(r["disposition"] for r in docs[case_id])
        if not docs[case_id]:
            reasons.append("PRIMARY_SOURCE_REVIEW_PENDING")
        reviews.append({
            "id": case_id, "episode_id": episode_for(case_id), "known_at": freeze,
            "v3_roster_candidate": case_id in nominated, "public_v3_rows": case_id in observed_cases,
            "legacy_side_proxy_markets": proxy_counts[case_id],
            "legacy_conduct_family": cases.get(case_id, {}).get("family"),
            "legacy_investigation_outcome": cases.get(case_id, {}).get("investigation_outcome"),
            "source_ids": (["pmit-cases", "pmit-claims"] if case_id in nominated else []) + [r["id"] for r in docs[case_id]],
            "access_evidence": [r["access"] for r in docs[case_id]], "position_evidence": [r["position"] for r in docs[case_id]],
            "observed_sides": sorted({s for r in docs[case_id] for s in r["sides"]}),
            "status": ("ALLEGATION_REVIEWED" if any(a["case_id"] == case_id for a in assertions) else "QUARANTINED"),
            "exclusion_reasons": sorted(set(reasons)),
        })
    return {
        "freeze_at": freeze, "episodes": list(episodes.values()), "case_reviews": reviews,
        "sources": sources, "claims": list(claims.values()), "legacy_market_reviews": market_rows,
        "contradictions": contradictions, "ffic_crosswalk": ffic, "assertions": assertions, "verified_markets": [],
    }

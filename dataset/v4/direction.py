"""Only adjudicated evidence and position changes may produce a side label."""

from collections import defaultdict
from decimal import Decimal
import json
import re

GOLD = frozenset({"G1", "G2"})
SILVER = frozenset({"S1", "S2"})
BINARY = frozenset({"YES", "NO"})
HOUR = 3600


def binary_tokens(outcomes, tokens):
    def values(value):
        if isinstance(value, str):
            value = json.loads(value) if value.strip().startswith("[") else value.split(";")
        if not isinstance(value, (list, tuple)) or len(value) != 2:
            raise ValueError
        return [str(v).strip() for v in value]

    try:
        sides, ids = values(outcomes), values(tokens)
        sides = [side.upper() for side in sides]
        if set(sides) == BINARY and len(set(ids)) == 2 and all(
            token.isascii() and token.isdecimal() and int(token) > 0
            and token == str(int(token)) for token in ids
        ):
            return dict(zip(sides, ids))
    except (TypeError, ValueError):
        pass
    return None


def adjudicated_tier(assertion, contradictions, freeze_at):
    """Review facts are explicit attestations, not inferred from flow or source class."""
    if assertion["side"] not in BINARY or assertion["known_at"] > freeze_at:
        return None
    active = [c for c in contradictions if c["known_at"] <= freeze_at]
    superseded = {(c["episode_id"], c["supersedes"]) for c in active if c.get("supersedes")}
    if any(
        c["status"] == "open" and (c["episode_id"], c["id"]) not in superseded
        and c["episode_id"] == assertion["episode_id"]
        and (not c.get("assertion_id") or c["assertion_id"] == assertion["id"])
        for c in active
    ):
        return None
    known_sources = {
        src["source_id"]: src for src in assertion["evidence"]
        if re.fullmatch(r"[0-9a-f]{64}", src.get("content_sha256") or "")
        and src["known_at"] <= assertion["known_at"]
        and (src.get("archive_captured_at") is None or (
            src.get("archive_bound") and src["archive_bound"][0] <= src["archive_captured_at"] <= src["archive_bound"][1]
        ))
    }

    def evidence(role):
        return [src for src in known_sources.values() if role in src["roles"]]

    if evidence("private_access") and evidence("position"):
        if any("position" in src["roles"] for src in evidence("binding_finding")):
            return "G1"
        independents = {
            src["independence_group"] for src in evidence("independent_access")
            if src.get("independence_group")
        }
        if len(independents) >= 2 and (evidence("independent_wallet_link") or evidence("actor_disclosure")):
            return "G2"
    if evidence("alleged_side"):
        if (any("alleged_wallet" in src["roles"] for src in evidence("alleged_side"))
                and assertion.get("pre_cutoff_reconstructed_side") == assertion["side"]):
            return "S1"
        return "S2"
    return None


def public_cutoff(clock, market):
    if not clock or not clock.get("verified") or clock.get("precision") not in {
        "second", "minute", "hour", "day", "interval",
    }:
        return None
    earliest, latest = clock["earliest"], clock["latest"]
    if not market["open_at"] < earliest <= latest <= market["stop_at"]:
        return None
    return earliest - (24 * HOUR if clock["precision"] == "day" else 0)


def hourly_grid(open_at, stop_at):
    return range(-(-open_at // HOUR) * HOUR, stop_at, HOUR)


def reconstruct(wallets, coverage, movements, start_at, t):
    """Canonical signed token legs; internal transfers cancel across entity wallets.

    Inputs must already reconcile duplicate exchange and transfer representations.
    Coverage attests initial holdings and complete canonical ingestion through t.
    """
    wallets = set(wallets)
    if not wallets or t < start_at:
        return None
    holdings = {}
    for wallet in sorted(wallets):
        cov = coverage.get(wallet)
        if (not cov or not cov["complete"] or cov["start_at"] != start_at
                or cov["through_at"] < t or cov["known_at"] > t):
            return None
        holdings[wallet] = {side: Decimal(str(cov["opening"][side])) for side in sorted(BINARY)}
        if any(not qty.is_finite() or qty < 0 for qty in holdings[wallet].values()):
            return None
    opening = {side: sum(holding[side] for holding in holdings.values()) for side in sorted(BINARY)}
    seen = set()
    for leg in sorted(movements, key=lambda leg: (leg["at"], leg["order"], leg["id"])):
        wallet = leg["wallet"]
        if wallet not in wallets or not start_at <= leg["at"] <= t:
            continue
        if leg["known_at"] > t or leg["id"] in seen or leg["side"] not in BINARY:
            return None
        seen.add(leg["id"])
        delta = Decimal(str(leg["delta"]))
        if not delta.is_finite():
            return None
        holdings[wallet][leg["side"]] += delta
        if holdings[wallet][leg["side"]] < 0:
            return None
    ending = {side: sum(holding[side] for holding in holdings.values()) for side in sorted(BINARY)}
    delta = ending["YES"] - opening["YES"] - ending["NO"] + opening["NO"]
    return opening, ending, delta


def exposure_side(delta):
    if delta is None:
        return "UNKNOWN"
    return "YES" if delta > 0 else "NO" if delta < 0 else "FLAT"


def market_side(entity_exposure):
    deltas = list(entity_exposure.values())
    if not deltas:
        return "NONE_KNOWN", "NONE_KNOWN"
    if None in deltas:
        return "UNKNOWN", "UNKNOWN"
    directions = {exposure_side(delta) for delta in deltas} - {"FLAT"}
    unanimous = "MIXED" if len(directions) > 1 else next(iter(directions), "FLAT")
    return unanimous, exposure_side(sum(deltas))


def decision_rows(markets, assertions, contradictions, freeze_at, tiers=GOLD):
    by_market = defaultdict(list)
    for assertion in assertions:
        tier = adjudicated_tier(assertion, contradictions, freeze_at)
        if tier in tiers:
            by_market[assertion["market_id"]].append((assertion, tier))
    for market in markets:
        for t in hourly_grid(market["open_at"], market["stop_at"]):
            exposures = defaultdict(dict)
            tier_sets = defaultdict(set)
            contradictions_at_t = set()
            for assertion, tier in by_market[market["market_id"]]:
                cutoff = public_cutoff(assertion.get("first_public_at"), market)
                if cutoff is None or assertion.get("activity_start_at") is None:
                    continue
                within_cutoff = t <= cutoff if assertion["first_public_at"]["precision"] == "day" else t < cutoff
                if not assertion["activity_start_at"] <= t or not within_cutoff:
                    continue
                episode, entity = assertion["episode_id"], assertion["entity_id"]
                delta = assertion.get("exposure_by_time", {}).get(str(t))
                delta = None if delta is None else Decimal(str(delta))
                if delta is not None and not delta.is_finite():
                    delta = None
                if delta is not None and exposure_side(delta) not in (assertion["side"], "FLAT"):
                    delta = None
                if entity in exposures[episode] and exposures[episode][entity] != delta:
                    contradictions_at_t.add((episode, entity))
                exposures[episode][entity] = delta
                tier_sets[episode].add(tier)
            for episode, entity in contradictions_at_t:
                exposures[episode][entity] = None
            combined = {}
            for actors in exposures.values():
                for entity, delta in actors.items():
                    if entity in combined and combined[entity] != delta:
                        combined[entity] = None
                    else:
                        combined[entity] = delta
            side, sensitivity = market_side(combined)
            yield {
                "market_id": market["market_id"], "t": t, "side": side,
                "weighted_side": sensitivity,
                "episodes": {episode: sorted(ts) for episode, ts in tier_sets.items()},
                "episode_sides": {episode: market_side(actors)[0] for episode, actors in exposures.items()},
            }

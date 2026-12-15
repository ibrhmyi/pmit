"""Episode-weighted, chronological evaluation of direction and participation."""

from collections import Counter, defaultdict
import math
import random

from .direction import BINARY


def primary_points(rows):
    groups = defaultdict(list)
    for row in rows:
        for episode_id, side in row["episode_sides"].items():
            if side in BINARY and side == row["side"]:
                groups[episode_id].append({**row, "episode_id": episode_id})
    return {
        episode_id: min(points, key=lambda p: (p["t"], p["market_id"]))
        for episode_id, points in groups.items()
    }


def probability(value):
    if not isinstance(value, (int, float)) or not 0 <= value <= 1:
        raise ValueError("expected a probability in [0, 1]")
    return value


def as_of(row, field):
    value = row.get(field)
    if value is not None and row[field + "_known_at"] > row["t"]:
        raise ValueError(f"{field} was not available at the decision time")
    return value


def logistic(train):
    intercept, slope = 0.0, 0.0
    for _ in range(500):
        gradients = [0.0, 0.0]
        for y, price in train:
            x = 2 * price - 1
            error = 1 / (1 + math.exp(-intercept - slope * x)) - y
            gradients[0] += error
            gradients[1] += x * error
        intercept -= 0.3 * gradients[0] / len(train)
        slope -= 0.3 * (gradients[1] / len(train) + 0.01 * slope)
    return lambda price: 1 / (1 + math.exp(-intercept - slope * (2 * price - 1)))


def metric(scores):
    yes = [score for y, score in scores if y]
    no = [score for y, score in scores if not y]
    yes_recall = sum(s is not None and s > .5 for s in yes) / len(yes)
    no_recall = sum(s is not None and s <= .5 for s in no) / len(no)
    scored = [pair for pair in scores if pair[1] is not None]
    complete = len(scored) == len(scores)
    return {
        "balanced_accuracy": (yes_recall + no_recall) / 2,
        "yes_recall": yes_recall, "no_recall": no_recall,
        "hit_rate": (yes_recall * len(yes) + no_recall * len(no)) / len(scores),
        "auc": sum((a > b) + 0.5 * (a == b) for a in yes for b in no) / (len(yes) * len(no)) if complete else None,
        "brier": sum((y - score) ** 2 for y, score in scored) / len(scored) if complete else None,
        "coverage": len(scored) / len(scores),
    }


def task_a(train, test, bootstrap_draws=1000, seed=0):
    train, test = list(train), list(test)
    if any(r["side"] not in BINARY for r in train + test):
        raise ValueError("Task A only scores time-qualified binary sides")
    sides = {side: sum(r["side"] == side for r in test) for side in sorted(BINARY)}
    if len({r["episode_id"] for r in test}) != len(test) or len({r["episode_id"] for r in train}) != len(train):
        raise ValueError("primary evaluation requires one observation per independent episode")
    if ({r["episode_id"] for r in train} & {r["episode_id"] for r in test}
            or (train and test and max(r["window_end_at"] for r in train) >= min(r["t"] for r in test))):
        raise ValueError("training must precede evaluation, with disjoint episodes and purged windows")
    if not all(sides.values()):
        return {"status": "REFUSED_MISSING_SIDE", "episodes": sides}
    if {r["side"] for r in train} != BINARY:
        return {"status": "REFUSED_NO_TWO_SIDED_DEVELOPMENT_SET", "episodes": sides}
    fit_data = [(r["side"] == "YES", probability(as_of(r, "price_yes"))) for r in train]
    fit = logistic(fit_data)
    majority = float(sum(y for y, _ in fit_data) > len(fit_data) / 2)
    rows = []
    for r in test:
        price, score = probability(as_of(r, "price_yes")), as_of(r, "score_yes")
        rows.append((r["side"] == "YES", {
            "model": None if score is None else probability(score),
            "market_price_side": price, "majority_side": majority, "price_logistic": fit(price),
        }))

    def metrics_for(sample):
        output = {key: metric([(y, scores[key]) for y, scores in sample]) for key in rows[0][1]}
        baseline = output["price_logistic"]["brier"]
        for m in output.values():
            m["brier_skill_vs_price_logistic"] = (
                1 - m["brier"] / baseline if baseline and m["brier"] is not None else None
            )
        return output

    metrics = metrics_for(rows)
    rng = random.Random(seed)
    yes_rows, no_rows = ([r for r in rows if r[0] == side] for side in (True, False))
    estimates = defaultdict(list)
    for _ in range(bootstrap_draws):
        for model, m in metrics_for(rng.choices(yes_rows, k=len(yes_rows)) + rng.choices(no_rows, k=len(no_rows))).items():
            for name, value in m.items():
                if value is not None:
                    estimates[model, name].append(value)
    intervals = defaultdict(dict)
    for (model, name), values in estimates.items():
        values.sort()
        intervals[model][name] = [values[int(q * (len(values) - 1))] for q in (.025, .975)]
    confidence = sorted({abs(r["score_yes"] - .5) for r in test if r.get("score_yes") is not None})
    curve = []
    for cutoff in confidence:
        kept = [r for r in test if r.get("score_yes") is not None and abs(r["score_yes"] - .5) >= cutoff]
        accuracy = sum((r["score_yes"] > .5) == (r["side"] == "YES") for r in kept) / len(kept)
        curve.append({"margin": cutoff, "coverage": len(kept) / len(test), "accuracy": accuracy})
    return {"status": "SCORED", "episodes": sides, "metrics": metrics,
            "bootstrap_95": dict(intervals), "risk_coverage": curve}


def task_b(gold_rows, live_rows, k, public_explained=()):
    if k < 1:
        raise ValueError("k must be fixed to a positive alert budget")
    live = defaultdict(dict)
    for r in live_rows:
        if r["market_id"] in live[r["t"]]:
            raise ValueError("duplicate live market at decision time")
        score = as_of(r, "participation_score")
        if score is not None and not math.isfinite(score):
            raise ValueError("participation score must be finite")
        as_of(r, "predicted_side")
        live[r["t"]][r["market_id"]] = r
    alerts = {
        t: {r["market_id"] for r in sorted(
            (r for r in markets.values() if r["participation_score"] is not None),
            key=lambda r: (-r["participation_score"], r["market_id"])
        )[:k]}
        for t, markets in live.items()
    }
    episodes = defaultdict(list)
    for r in gold_rows:
        episodes[r["episode_id"]].append(r)
    if not episodes:
        return {"status": "REFUSED_NO_GOLD_EPISODES", "episodes": 0}
    hits = Counter()
    for windows in episodes.values():
        flagged = [w for w in windows if w["market_id"] in alerts.get(w["t"], set())]
        hits["flagged"] += bool(flagged)
        hits["flagged_correct_side"] += any(
            w["side"] in BINARY and live[w["t"]][w["market_id"]].get("predicted_side") == w["side"]
            for w in flagged
        )
    alarms = defaultdict(Counter)
    for r in public_explained:
        bucket = "before" if r["t"] < r["shock_at"] else "after"
        alarms[bucket]["observations"] += 1
        alarms[bucket]["alerts"] += r["market_id"] in alerts.get(r["t"], set())
    return {
        "status": "SCORED", "episodes": len(episodes), "top_k": k,
        "gold_episode_recall": hits["flagged"] / len(episodes),
        "gold_episode_joint_recall": hits["flagged_correct_side"] / len(episodes),
        "public_explained_alarm_rates": {
            bucket: {**counts, "rate": counts["alerts"] / counts["observations"]} for bucket, counts in alarms.items()
        },
    }

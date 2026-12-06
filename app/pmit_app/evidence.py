"""Export privacy-minimised real score evidence, never raw wallets/market IDs."""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from .forward import epoch, first_scores
from .ledger import read_log
from .resolve import report


def poll_segments(polls):
    segments = []
    for poll in sorted(polls, key=lambda p: epoch(p["started_at"])):
        start, end = epoch(poll["started_at"]), epoch(poll.get("ended_at", poll["started_at"]))
        if not segments or start - segments[-1][1] > 300:
            segments.append([start, start, end])
        else:
            segments[-1][1:] = [start, end]
    return segments


def export(directory, output):
    directory, output = Path(directory), Path(output)
    scores, events = [read_log(directory / name) for name in ["scores.jsonl", "events.jsonl"]]
    polls = [e for e in events if e["kind"] == "poll"]
    distinct = first_scores(scores)
    times = [epoch(r["recorded_at"]) for r in distinct]
    duration = max(times) - min(times) if times else 0
    ordered_polls = sorted(polls, key=lambda p: epoch(p["started_at"]))
    poll_times = [epoch(p["started_at"]) for p in ordered_polls]
    contiguous = observed = longest = 0
    large_gaps = 0
    for before, after in zip(poll_times, poll_times[1:]):
        gap = after - before
        if gap <= 300:
            observed += gap
            contiguous += gap
            longest = max(longest, contiguous)
        else:
            large_gaps += 1
            contiguous = 0
    # Scores must span the SAME uninterrupted polling segment, not two sparse
    # scores around an unrelated two-hour segment containing only abstentions.
    segments = poll_segments(ordered_polls)
    segment_spans = []
    for start, last_start, end in segments:
        inside = [t for t in times if start <= t <= end]
        segment_spans.append((last_start - start, max(inside) - min(inside) if inside else 0))
    lifecycle = [e for e in events if e["kind"] in ("start", "stop")]
    stopped = bool(lifecycle and lifecycle[-1]["kind"] == "stop" and lifecycle[-1].get("at") and
                   epoch(lifecycle[-1]["at"]) >= max(times + [s[2] for s in segments], default=0))
    # A later stop cannot certify an earlier interrupted run. Restarts discard
    # the unfinished run for acceptance, without discarding its evidence rows.
    completed_segments, run_polls, run_start = [], [], None
    for event in events:
        if event["kind"] == "start":
            run_start, run_polls = epoch(event["at"]), []
        elif event["kind"] == "poll" and run_start is not None:
            run_polls.append(event)
        elif event["kind"] == "stop" and run_start is not None:
            if event.get("at"):
                end = epoch(event["at"])
                completed_segments.extend(poll_segments([
                    p for p in run_polls if run_start <= epoch(p["started_at"])
                    <= epoch(p.get("ended_at", p["started_at"])) <= end]))
            run_start, run_polls = None, []
    qualifies = any(last - start >= 7200 and
                    max(inside) - min(inside) >= 7200
                    for start, last, end in completed_segments
                    if (inside := [t for t in times if start <= t <= end]))
    invalid = [s for s in scores if
        s["features_cutoff_timestamp"] != s["trigger"]["timestamp"] or
        (s["max_input_trade_timestamp"] is not None and s["max_input_trade_timestamp"] >= s["features_cutoff_timestamp"]) or
        epoch(s["eligibility_checked_at"]) > epoch(s["recorded_at"]) or
        (s.get("market_end") and epoch(s["market_end"]) <= epoch(s["recorded_at"]))]
    if invalid:
        raise ValueError("prospective timestamp invariant violated; do not publish evidence")
    def hour(timestamp):
        return datetime.fromtimestamp(timestamp, timezone.utc).strftime("%Y-%m-%dT%H:00:00Z")
    summary = dict(score_rows=len(scores), distinct_trade_scores=len(distinct),
                   duplicate_score_rows=len(scores) - len(distinct),
                   duplicate_policy="Original ledger unchanged; evaluate the first frozen score per trade ID only.",
                   first_score_hour_utc=hour(min(times)) if times else None,
                   last_score_hour_utc=hour(max(times)) if times else None,
                   live_score_span_seconds_lower_bound=int(duration // 60) * 60,
                   meets_two_hour_requirement=stopped and qualifies,
                   observed_poll_seconds_excluding_gaps=int(observed),
                   longest_contiguous_poll_span_seconds=int(longest),
                   longest_contiguous_scored_span_seconds_lower_bound=int(max((s for _, s in segment_spans), default=0) // 60) * 60,
                   gaps_over_five_minutes=large_gaps,
                   coverage_policy="A completed run must span >=2h in both distinct scores and polling, with no poll gap >300s in that continuous segment. Suspension gaps never count.",
                   poll_rows=len(polls), baseline_scored=sum(s["baseline_score"] is not None for s in distinct),
                   history_complete_scores=sum(s["history_complete"] for s in distinct),
                   prospective_timestamp_invariant_violations=0,
                   collection_stopped=stopped,
                   collector_provenance=[{k: e[k] for k in ["version", "configuration", "source_sha256"]}
                                         for e in events if e["kind"] == "start"],
                   abstentions=dict(Counter(s["abstention_reason"] for s in distinct if s["abstention_reason"])),
                   errors=dict(Counter(e.get("error_type") for e in events if "error" in e["kind"])),
                   events_head_sha256=events[-1]["sha256"] if events else None,
                   scores_head_sha256=scores[-1]["sha256"] if scores else None,
                   private_files={name: hashlib.sha256((directory / name).read_bytes()).hexdigest() for name in ["scores.jsonl", "events.jsonl"] if (directory / name).exists()},
                   evidence_policy="Real collection aggregates only. No per-score timestamps, values, feature vectors, IDs or row hashes: those could be linked to public trades. Exact raw logs remain private. Hours are coarsened.",
                   integrity_limit="Local hash chain, not trusted external timestamping or a WORM filesystem.")
    output.mkdir(parents=True, exist_ok=True)
    (output / "live-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    # Never produce a public row-level log: exact seconds + history features can
    # re-identify a wallet even with all address columns removed.
    for unsafe_legacy_name in ["live-scores-redacted.jsonl", "live-polls.jsonl"]:
        if (output / unsafe_legacy_name).exists():
            raise ValueError("unsafe legacy evidence exists; move it to private storage before exporting")
    hourly = defaultdict(Counter)
    for row in scores:
        hourly[hour(epoch(row["recorded_at"]))]["score_rows"] += 1
    for row in distinct:
        hourly[hour(epoch(row["recorded_at"]))]["distinct_trade_scores"] += 1
    for poll in polls:
        bucket = hourly[hour(epoch(poll["started_at"]))]
        bucket["polls"] += 1
        bucket["logged"] += poll["counts"].get("logged", 0)
    (output / "live-hourly-counts.json").write_text(json.dumps(dict(sorted(hourly.items())), indent=2) + "\n")
    placebo_path = output / "placebo-rates.json"
    placebo = json.loads(placebo_path.read_text()) if placebo_path.exists() else None
    (output / "forward-report.json").write_text(json.dumps(report(directory, placebo), indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("app/evidence"))
    args = parser.parse_args()
    export(args.directory, args.output)


if __name__ == "__main__":
    main()

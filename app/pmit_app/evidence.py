"""Export privacy-minimised real score evidence, never raw wallets/market IDs."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from .forward import epoch
from .ledger import canonical, read_log
from .resolve import report


def export(directory, output):
    directory, output = Path(directory), Path(output)
    scores, events = [read_log(directory / name) for name in ["scores.jsonl", "events.jsonl"]]
    polls = [e for e in events if e["kind"] == "poll"]
    times = [epoch(r["recorded_at"]) for r in scores]
    duration = max(times) - min(times) if times else 0
    summary = dict(score_rows=len(scores), first_score_at=scores[0]["recorded_at"] if scores else None,
                   last_score_at=scores[-1]["recorded_at"] if scores else None, live_score_span_seconds=duration,
                   meets_two_hour_requirement=duration >= 7200,
                   poll_rows=len(polls), baseline_scored=sum(s["baseline_score"] is not None for s in scores),
                   abstentions=dict(Counter(s["abstention_reason"] for s in scores if s["abstention_reason"])),
                   errors=dict(Counter(e.get("error_type") for e in events if "error" in e["kind"])),
                   events_head_sha256=events[-1]["sha256"] if events else None,
                   scores_head_sha256=scores[-1]["sha256"] if scores else None,
                   private_files={name: hashlib.sha256((directory / name).read_bytes()).hexdigest() for name in ["scores.jsonl", "events.jsonl"] if (directory / name).exists()},
                   evidence_policy="Timestamps and scores are real. Wallets, market IDs, tokens, tx hashes and trade IDs are omitted; no reversible identity map is exported.",
                   integrity_limit="Local hash chain, not trusted external timestamping or a WORM filesystem.")
    output.mkdir(parents=True, exist_ok=True)
    (output / "live-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    selected = ["recorded_at", "features_cutoff_timestamp", "eligibility_checked_at", "baseline_name", "baseline_domain", "baseline_score", "gate1", "gate1_score", "gate2a_raw", "acdc_longshot_preresolution_raw", "history_complete", "history_rows", "max_input_trade_timestamp", "abstention_reason"]
    with (output / "live-scores-redacted.jsonl").open("w") as out:
        for row in scores:
            out.write(canonical({k: row[k] for k in selected} | {"private_row_sha256": row["sha256"]}) + "\n")
    (output / "live-polls.jsonl").write_text("".join(canonical({k: v for k, v in p.items() if k not in ["sha256", "previous_sha256"]}) + "\n" for p in polls))
    (output / "forward-report.json").write_text(json.dumps(report(directory), indent=2) + "\n")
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

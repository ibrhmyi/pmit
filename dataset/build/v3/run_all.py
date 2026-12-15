"""End-to-end orchestrator for building PMIT v3.0.0."""

from __future__ import annotations

from . import (
    step1_events,
    step1b_news_sourcing,
    step2_controls,
    step3_tape,
    step4_funding,
    step5_wallet_history,
    step6_metadata,
    step7_kalshi,
    step8_l2_sample,
    step9_manifest,
)
from dataset.v3.benchmark import run_benchmark
from .config import V3_BENCH_DIR, V3_DATA_DIR


def main() -> None:
    step1_events.run()
    step7_kalshi.run()
    step1b_news_sourcing.run()
    step2_controls.run()
    step3_tape.run()
    step4_funding.run()
    step5_wallet_history.run()
    step6_metadata.run()
    step8_l2_sample.run()
    run_benchmark(data_dir=V3_DATA_DIR, out_path=V3_BENCH_DIR / "validation_results.json")
    step9_manifest.run()


if __name__ == "__main__":
    main()

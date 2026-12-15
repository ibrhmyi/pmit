"""Step 8: Capture a short live L2 sample snapshot to verify the PMIT v3 L2 schema & WebSocket."""

from __future__ import annotations

import sys

from .config import V3_L2_DIR, V3_ROOT

sys.path.insert(0, str(V3_ROOT / "tools"))
from l2_recorder import record_l2  # noqa: E402


def run(duration_sec: int = 12) -> None:
    n = record_l2(V3_L2_DIR, duration_sec=duration_sec, max_per_category=10)
    print(f"[step8] Captured {n} live L2 order book rows under {V3_L2_DIR}", flush=True)


if __name__ == "__main__":
    run()

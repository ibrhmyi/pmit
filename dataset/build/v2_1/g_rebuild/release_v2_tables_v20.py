"""Runs build/v2/release_v2_tables.py unchanged with the v2.0.0 kalshi_market_minutes spec (no market_set): the v2.1 schema adds
market_set (A75), which release_v21_tables.py fills afterwards, so the v2 writer would otherwise fail its column check."""
import os, runpy, sys

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(D, "build", "v1"))
import schema  # noqa: E402
t = schema.TABLES["kalshi_market_minutes"]; t["cols"] = [c for c in t["cols"] if c["name"] != "market_set"]
p = os.path.join(D, "build", "v2", "release_v2_tables.py"); sys.argv = [p] + sys.argv[1:]
runpy.run_path(p, run_name="__main__")

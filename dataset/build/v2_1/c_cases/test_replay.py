"""Run with python -B -m unittest discover -s dataset/build/v2_1/c_cases."""

import json
import unittest

from compile_outputs import HERE, query_log, by_id, stopping, validate_staging
from read_queue import apply_round2_review
from compile_outputs import read_csv


class ReplayTests(unittest.TestCase):
    def test_round_two_does_not_promote_partial_reads_or_indexes(self):
        rows = read_csv(HERE / "page_reads_original.csv")
        apply_round2_review(rows)
        self.assertEqual({i for i in (1, 5, 8, 10, 11, 12, 13, 19, 23, 26, 30, 34, 35, 36, 42)
                          if rows[i - 1]["read_status"] == "read"},
                         {1, 5, 8, 11, 12, 19, 23, 30, 42})
        self.assertEqual(rows[11]["read_via"], "wayback_chrome")
        self.assertEqual(rows[25]["read_status"], "pending_review")
        self.assertEqual(rows[33]["read_status"], "index_only")

    def test_first_query_credit_and_existing_group(self):
        _, screening, primary, _ = query_log(by_id("source_review.csv"))
        credited = {r["evidence_query_id"]: r["query_id"] for r in screening}
        self.assertEqual(credited["D01"], "C01")
        self.assertEqual(credited["D02"], "C02")
        inputs = json.loads((HERE / "staging_inputs.json").read_text())
        groups, new_queries = validate_staging(inputs, screening)
        self.assertEqual((groups, new_queries), (set(), set()))
        self.assertFalse(stopping(primary, new_queries)["stopping_rule_met"])
        inputs["claims"] = []
        with self.assertRaisesRegex(ValueError, "unmatched included screening row"):
            validate_staging(inputs, screening)

    def test_reserve_depends_on_new_case_and_executed_tail(self):
        core = [{"query_id": f"C{i}", "phase": "a73_core", "utc": f"{i:02}", "n_hits": 1}
                for i in range(1, 11)]
        reserve = [{"query_id": "R1", "phase": "a73_reserve", "utc": "", "n_hits": ""}]
        self.assertTrue(stopping(core + reserve, set())["stopping_rule_met"])
        self.assertFalse(stopping(core + reserve, {"C10"})["stopping_rule_met"])
        reserve[0].update(utc="11", n_hits=0)
        reserve.append({"query_id": "R2", "phase": "a73_reserve", "utc": "12", "n_hits": 0})
        self.assertTrue(stopping(core + reserve, {"C10"})["stopping_rule_met"])
        core[0]["n_hits"] = ""
        self.assertFalse(stopping(core + reserve, {"C10"})["stopping_rule_met"])

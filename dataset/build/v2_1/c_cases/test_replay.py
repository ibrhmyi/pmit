"""Run with python -B -m unittest discover -s dataset/build/v2_1/c_cases."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from compile_outputs import (HERE, by_id, logical_queries, query_log, read_csv,
                             round2_attempt_counts, stopping, validate_staging)
from read_queue import QUEUE, apply_evidence, apply_round2_review


class ReplayTests(unittest.TestCase):
    def test_unreviewed_round_two_attempt_is_counted_but_not_replayed(self):
        def replay():
            rows = read_csv(HERE / "page_reads_original.csv")
            apply_round2_review(rows)
            apply_evidence(rows, list(enumerate(read_csv(QUEUE), 1)), by_id_subset("H01"), {})
            return rows

        expected = replay()
        reviewed_log = query_log(by_id("source_review.csv"))
        baseline = round2_attempt_counts()
        with TemporaryDirectory() as directory:
            capture = Path(directory) / "round2_fresh.csv"
            capture.write_text("query_id,target,method,status,rendered_sha256\nB01,1,chrome,http_503,\n",
                               encoding="utf-8")
            with patch.object(type(HERE), "glob", return_value=[*HERE.glob("round2_*.csv"), capture]):
                self.assertEqual(replay(), expected)
                self.assertEqual(query_log(by_id("source_review.csv")), reviewed_log)
                self.assertEqual(round2_attempt_counts(), baseline | {"chrome": baseline["chrome"] + 1})

    def test_round_two_does_not_promote_partial_reads_or_indexes(self):
        rows = read_csv(HERE / "page_reads_original.csv")
        apply_round2_review(rows)
        self.assertEqual({i for i in (1, 5, 8, 10, 11, 12, 13, 19, 23, 26, 30, 34, 35, 36, 42)
                          if rows[i - 1]["read_status"] == "read"},
                         {1, 5, 8, 11, 12, 19, 23, 30, 42})
        self.assertEqual(rows[11]["read_via"], "wayback_chrome")
        self.assertEqual(rows[25]["read_status"], "pending_review")
        self.assertEqual(rows[33]["read_status"], "index_only")
        self.assertEqual(rows[0]["http_status"], "200")
        self.assertTrue(rows[0]["attempted_utc"].startswith("2026-12-06"))
        apply_evidence(rows, list(enumerate(read_csv(QUEUE), 1)), by_id_subset("H01"), {})
        self.assertEqual(rows[33]["read_status"], "alternative_evidence")
        self.assertEqual(rows[33]["http_status"], "200")
        self.assertIn("http_403", rows[33]["failure"])
        self.assertTrue(rows[33]["redacted_excerpt"])

    def test_first_query_credit_and_existing_group(self):
        _, screening, primary, _ = query_log(by_id("source_review.csv"))
        credited = {r["evidence_query_id"]: r["query_id"] for r in screening}
        self.assertEqual(credited["D01"], "C01")
        self.assertEqual(credited["D02"], "C02")
        inputs = json.loads((HERE / "staging_inputs.json").read_text())
        groups, new_queries = validate_staging(inputs, screening)
        self.assertEqual((groups, new_queries), ({"tennis-hua-hin-qualifying-2026-11-15"}, {"U3"}))
        self.assertFalse(stopping(primary, new_queries)["stopping_rule_met"])
        inputs["claims"] = []
        with self.assertRaisesRegex(ValueError, "unmatched included screening row"):
            validate_staging(inputs, screening)

    def test_reserve_depends_on_new_case_and_executed_tail(self):
        core = [{"query_id": f"C{i}", "phase": "a73_core", "utc": f"2026-12-06T00:{i:02}:00Z", "n_hits": 1}
                for i in range(1, 11)]
        reserve = [{"query_id": "R1", "phase": "a73_reserve", "utc": "", "n_hits": ""}]
        self.assertTrue(stopping(core + reserve, set())["stopping_rule_met"])
        self.assertFalse(stopping(core[::-1] + reserve, {"C10"})["stopping_rule_met"])
        reserve[0].update(utc="2026-12-06T00:11:00Z", n_hits=0)
        reserve.append({"query_id": "R2", "phase": "a73_reserve", "utc": "2026-12-06T00:12:00Z", "n_hits": 0})
        self.assertTrue(stopping(core + reserve, {"C10"})["stopping_rule_met"])
        reserve.append({"query_id": "R3", "phase": "a73_reserve", "utc": "2026-12-06T00:13:00Z", "n_hits": 0})
        stopped = stopping(core + reserve, {"C10"})
        self.assertEqual(stopped["stopping_satisfied_at"], "R2")
        self.assertFalse(stopped["stopping_rule_met"])
        core[0]["n_hits"] = ""
        self.assertFalse(stopping(core + reserve, {"C10"})["stopping_rule_met"])

    def test_successful_retry_completes_one_logical_query(self):
        core = [{"query_id": "C04", "phase": "a73_core", "utc": "2026-12-05T01:00:00Z", "n_hits": ""},
                {"query_id": "U35", "phase": "a73_verification", "utc": "2026-12-06T01:00:00Z", "n_hits": 0}]
        logical, = logical_queries(core)
        self.assertEqual((logical["query_id"], logical["evidence_query_id"], logical["utc"]), ("C04", "U35", core[1]["utc"]))
        self.assertTrue(stopping(core, set())["stopping_rule_met"])


def by_id_subset(q):
    return {q: next(r for r in read_csv(HERE / "review_http.csv") if r["query_id"] == q)}

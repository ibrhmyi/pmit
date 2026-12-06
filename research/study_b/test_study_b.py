import unittest

import numpy as np
import pandas as pd

from research.study_b import run_study_b as study


class StudyBTest(unittest.TestCase):
    def test_primary_weights_groups_equally(self):
        metric = study.bootstrap_rates(np.array([1, 2]), np.array([1, 100]))
        self.assertEqual(metric["n_clusters"], 2)
        self.assertAlmostEqual(metric["estimate"], .51)
        self.assertAlmostEqual(metric["pooled_estimate"], 3 / 101)
        self.assertAlmostEqual(metric["ci_low"], .02)
        self.assertAlmostEqual(metric["ci_high"], 1)
        self.assertEqual(metric["p_value"], 0)

    def test_market_alert_and_winner_screen_use_different_denominators(self):
        rows = pd.DataFrame({
            "benchmark_group_id": ["a", "a", "a", "b"],
            "condition_id": ["x", "x", "y", "z"],
            "n": [2, 3, 1, 2],
            "won_post": [True, False, False, True],
            **{h: [1, 3, 1, 0] for h in study.HEURISTICS},
        })
        screened = study.with_winner_screen(rows)
        unconditional = study.estimate_rates(screened, "benchmark_group_id")
        winners = study.estimate_rates(screened[screened.won_post], "benchmark_group_id")
        rule = "classic_flags_winner_screen"
        self.assertEqual(unconditional["position"]["classic_flags"]["numerator"], 5)
        self.assertEqual(unconditional["position"][rule]["numerator"], 1)
        self.assertEqual(unconditional["position"][rule]["denominator"], 8)
        self.assertEqual(winners["position"][rule]["denominator"], 4)
        self.assertEqual(unconditional["market"]["classic_flags"]["numerator"], 2)
        self.assertEqual(unconditional["market"][rule]["numerator"], 1)
        self.assertEqual(unconditional["market"][rule]["denominator"], 3)
        self.assertEqual(winners["market"][rule]["denominator"], 2)

    def test_exclusion_and_undefined_ppv(self):
        rows = pd.DataFrame({"benchmark_group_id": [*study.common.DOMINANT_GROUPS, "keep"]})
        self.assertEqual(study.counts_by_slice(rows, "excl_dominant").benchmark_group_id.tolist(),
                         ["keep"])
        self.assertIsNone(study.bayes_ppv(.001, 0, 0))
        self.assertIsNone(study.bayes_ppv(.001, None, .05))
        self.assertAlmostEqual(study.bayes_ppv(.001, .5, .05), .0005 / .05045)


if __name__ == "__main__":
    unittest.main()

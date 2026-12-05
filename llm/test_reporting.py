import unittest
from collections import defaultdict

import prepare_know_early as tags
import score_model_agreement as agreement
from build_extractor_inputs import LLM, read_csv
from reporting import case_groups, market_groups


class ReportingTest(unittest.TestCase):
    def test_blind_inputs_contain_only_item_metadata(self):
        for kit, count in {"v15": 54, "v2": 40}.items():
            rows = read_csv(LLM / "second_opinion" / "inputs" / f"{kit}.csv")
            self.assertEqual(len({row["item_id"] for row in rows}), count)
            self.assertTrue(all(set(row) == {"item_id", "section", "source_url"} for row in rows))

    def test_scoring_partial_groups_and_disagreements(self):
        ids = ["1", "2", "3", "4", "5"]
        items = {key: {"section": "claim", "source_url": "https://example.com"} for key in ids}
        rows = {key: dict(row, case_id=key, **dict.fromkeys(agreement.FIELDS["v15"], ""),
                          ) for key, row in items.items()}
        answers = {
            "1": dict.fromkeys(agreement.FIELDS["v15"], "") | {"read_status": "read", "platform": "kalshi"},
            "2": {"read_status": "blocked"},
            "3": dict.fromkeys(agreement.FIELDS["v15"], "") | {"read_status": "read", "platform": "kalshi"},
            "5": dict.fromkeys(agreement.FIELDS["v15"], "") | {"read_status": "read", "platform": "kalshi"},
        }
        for key, platform in {"1": "kalshi", "2": "kalshi", "3": "polymarket", "5": "kalshi"}.items():
            rows[key]["platform"] = platform
        result, disagreements, _ = agreement.score_kit(
            "v15", items, answers, rows, {"1": "A", "2": "A", "3": "B", "4": "C", "5": "A"},
            {}, {"B"}, agreement.kit_scorer("v15"),
        )
        all_stats = result["all"]
        self.assertEqual(all_stats["n_case_groups"], 3)
        self.assertEqual(all_stats["n_case_groups_read"], 2)
        self.assertEqual(all_stats["row_statuses"], {"read": 3, "blocked": 1, "not_attempted": 1})
        self.assertEqual(all_stats["fields"]["platform"], {
            "matching_rows": 2, "comparable_rows": 3, "n_case_groups": 2, "case_group_mean_agreement": 0.5,
        })
        self.assertEqual(result["without_named_groups"]["fields"]["platform"]["case_group_mean_agreement"], 1)
        self.assertEqual([(d["item_id"], d["field"], d["included_without_named_groups"]) for d in disagreements],
                         [("3", "platform", False)])

    def test_market_partial_coverage_and_withheld_text(self):
        inputs = [dict(input_id=key, venue="kalshi", public_text=text) for key, text in
                  [("a", "Opening question"), ("b", ""), ("c", "Second question")]]
        answers = {"a": {"tag": "small group", "basis": "Private decision"},
                   "b": {"tag": "", "basis": "Title withheld"}}
        table = tags.build_table(inputs, answers, "model")
        self.assertEqual([r["status"] for r in table], ["tagged", "abstained", "not_attempted"])
        groups = defaultdict(set, a={"x"}, b={"y"}, c={"x", "y"})
        result = tags.summarize(table, groups, {"b", "c"}, {"y"})
        self.assertEqual(result["n_case_groups"], 1)
        self.assertEqual(result["market_coverage"], {"tagged": 1})
        self.assertEqual(result["case_group_mean_tag_share"]["small group"], 1)
        self.assertEqual(result["n_distinct_basis_texts"], 1)
        self.assertEqual(result["n_markets_with_reused_basis_text"], 0)
        with self.assertRaisesRegex(ValueError, "unsupported tag"):
            tags.build_table(inputs, {"b": {"tag": "none", "basis": "Title withheld"}}, "model")

    def test_v15_market_alternatives_do_not_dilute_or_pool_tokens(self):
        scorer = agreement.kit_scorer("v15")
        reference = {"market": "US strikes Iran by March 6, 2026?"}
        observed = "Death or removal of Iran supreme leader; US strike on Iran"
        self.assertFalse(scorer.compare_market(observed, reference["market"], {})[0])
        self.assertTrue(agreement.compare("v15", scorer, "market", observed, reference)[0])
        self.assertFalse(agreement.compare("v15", scorer, "market",
                                           "Mars landing; candidate wins election", reference)[0])
        reference = {"market": "", "condition_id": "0x" + "f" * 64}
        self.assertEqual(agreement.compare("v15", scorer, "market", reference["condition_id"], reference),
                         (True, "condition_id_match"))

    def test_template_shares_distinguish_tags_from_abstentions(self):
        inputs = [dict(input_id=key, venue="kalshi", public_text="Example" if key != "d" else "")
                  for key in "abcde"]
        answers = {
            "a": {"tag": "none", "basis": "Public measurement"},
            "b": {"tag": "none", "basis": "Public measurement"},
            "c": {"tag": "", "basis": "Insufficient text"},
            "d": {"tag": "", "basis": "Insufficient text"},
            "e": {"tag": "small group", "basis": "Private decision"},
        }
        table = tags.build_table(inputs, answers, "model")
        self.assertEqual([row["template_basis"] for row in table], [True, True, True, True, False])
        groups = {key: {"excluded"} if key == "b" else {"group"} for key in answers}
        stats = tags.summarize(table, groups, {"a", "b", "c", "d", "e"}, {"excluded"})
        self.assertEqual(stats["human_sample_n_tagged_by_template"], 1)
        self.assertEqual(stats["human_sample_share_tagged_by_template"], 0.25)

    def test_frozen_sample_and_market_group_crosswalk(self):
        inputs = read_csv(LLM / "know_early/inputs/markets.csv")
        sample = read_csv(LLM / "know_early/human_sample.csv")
        self.assertEqual(sample, tags.checked_sample(list(reversed(inputs))))
        self.assertEqual(len(sample), 200)
        self.assertTrue(all(set(row) == {"input_id", "venue", "public_text_type", "public_text", "market_open_utc"}
                            for row in inputs))
        cases, _, excluded = case_groups()
        self.assertEqual(len(excluded), 2)
        self.assertEqual(set(market_groups(cases)), {row["input_id"] for row in inputs})


if __name__ == "__main__":
    unittest.main()

import unittest
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import prepare_know_early as tags
import prepare_retag_pilot as retag
import score_model_agreement as agreement
import score_retag_pilot as retag_score
from build_extractor_inputs import LLM, read_csv, source_id
from reporting import case_groups, market_groups, merge_market_components, write_review_csv


def market_input(key, public_text, opened="2025-01-01", cutoff="2025-01-02"):
    return dict(input_id=key, venue="kalshi", public_text_type="title" if public_text else "",
                market_open_utc=opened, news_cutoff_utc=cutoff)


class ReportingTest(unittest.TestCase):
    def test_rebuilding_review_preserves_annotations_by_composite_id(self):
        keys = ("kit", "item_id", "field")
        human = ("human_adjudication",)
        columns = (*keys, "reason", *human)
        row = dict(kit="v15", item_id="a", field="side", reason="old", human_adjudication="Reviewed")
        other = row | {"field": "market_event", "human_adjudication": ""}
        with TemporaryDirectory() as root:
            path = Path(root) / "review.csv"
            write_review_csv(path, columns, [row, other], keys, human)
            refreshed = row | {"reason": "new", "human_adjudication": ""}
            write_review_csv(path, columns, [other, refreshed], keys, human)
            expected = [other, refreshed | {"human_adjudication": "Reviewed"}]
            self.assertEqual(read_csv(path), expected)
            with self.assertRaisesRegex(ValueError, "remove an annotated row"):
                write_review_csv(path, columns, [other], keys, human)
            self.assertEqual(read_csv(path), expected)

    def test_rebuilding_sample_preserves_both_human_fields(self):
        columns = ("input_id", "venue", "human_tag", "human_notes")
        row = dict(input_id="x", venue="kalshi", human_tag="none", human_notes="Checked")
        with TemporaryDirectory() as root:
            path = Path(root) / "sample.csv"
            write_review_csv(path, columns, [row], ("input_id",), columns[-2:])
            write_review_csv(path, columns, [row | {"human_tag": "", "human_notes": ""}],
                             ("input_id",), columns[-2:])
            self.assertEqual(read_csv(path), [row])

    def test_retag_validation_and_near_duplicate_bases(self):
        inputs = {key: market_input(key, True) for key in ("a", "b")}
        answers = {
            "a": dict(tag="small group", basis="Private directors select a finalist."),
            "b": dict(tag="", basis="Private directors select a nominee."),
        }
        retag_score.validate_answers(answers, inputs, set())
        audit = retag_score.basis_audit(answers)
        self.assertEqual(audit["distinct_bases"], 2)
        self.assertEqual(audit["near_duplicate_pairs"], [{"input_ids": ["a", "b"], "similarity": 0.8}])
        with self.assertRaisesRegex(ValueError, "cover exactly"):
            retag_score.validate_answers({"a": answers["a"]}, inputs, set())
        with self.assertRaisesRegex(ValueError, "Withheld-name"):
            retag_score.validate_answers(answers, inputs, {sha256(b"directors").hexdigest()})
        with self.assertRaisesRegex(ValueError, "Invalid tag"):
            retag_score.validate_answers({**answers, "b": dict(tag="other", basis="Unclear")}, inputs, set())
        inputs["b"]["news_cutoff_utc"] = inputs["b"]["market_open_utc"]
        with self.assertRaisesRegex(ValueError, "Ineligible"):
            retag_score.validate_answers(answers, inputs, set())

    def test_retag_paired_agreement_and_sensitivity(self):
        groups = {"a": {"first"}, "b": {"second"}, "c": {"second"}, "d": {"second"}}
        inputs = {key: market_input(key, True) for key in groups}
        answers = {key: dict(tag=tag, basis="Pilot") for key, tag in zip(groups, ("none", "crowd", "none", ""))}
        template = {
            key: dict(tag="none", basis="Category", cutoff_reason="", status="tagged") for key in groups
        }
        review = retag_score.compare_rows(answers, template, inputs, groups, {"first"})
        self.assertTrue(all(row["human_adjudication"] == "" for row in review))
        result = retag_score.summarize(review, groups)
        self.assertEqual(result["paired_tag_agreement"], {
            "markets": 3, "n_case_groups": 2, "matching_markets": 2,
            "row_agreement": 2 / 3, "case_group_mean_agreement": 0.75,
        })
        self.assertEqual(result["comparison_counts"], {"match": 2, "disagree": 1, "template_only": 1})
        self.assertEqual(result["tag_distribution"]["abstained"]["pilot_minus_template_markets"], 1)
        sensitivity = retag_score.summarize(
            [row for row in review if row["included_without_named_groups"]], groups,
        )
        self.assertEqual(sensitivity["n_case_groups"], 1)
        self.assertEqual(sensitivity["paired_tag_agreement"]["case_group_mean_agreement"], 0.5)

    def test_blind_inputs_contain_only_item_metadata(self):
        for kit, count in {"v15": 54, "v2": 40}.items():
            rows = read_csv(LLM / "second_opinion" / "inputs" / f"{kit}.csv")
            self.assertEqual(len({row["item_id"] for row in rows}), count)
            self.assertTrue(all(set(row) == {"item_id", "section", "source_id"} for row in rows))

    def test_scoring_partial_groups_and_disagreements(self):
        ids = ["1", "2", "3", "4", "5"]
        url = "https://example.com"
        items = {key: {"section": "claim", "source_id": source_id(url)} for key in ids}
        rows = {key: dict(row, case_id=key, source_url=url, **dict.fromkeys(agreement.FIELDS["v15"], ""),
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
            "excluded_by_reason": {},
        })
        self.assertEqual(result["without_named_groups"]["fields"]["platform"]["case_group_mean_agreement"], 1)
        self.assertEqual([(d["item_id"], d["field"], d["included_without_named_groups"]) for d in disagreements],
                         [("3", "platform", False)])

    def test_market_partial_coverage_and_withheld_text(self):
        inputs = [market_input(key, text) for key, text in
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
        self.assertTrue(agreement.compare("v15", scorer, "market_event", observed, reference)[0])
        self.assertIsNone(agreement.compare("v15", scorer, "market_exact", observed, reference)[0])
        self.assertFalse(agreement.compare("v15", scorer, "market_event",
                                           "Mars landing; candidate wins election", reference)[0])
        self.assertEqual(agreement.compare("v15", scorer, "market_exact", "US strike on Iran by March 9",
                                           reference), (False, "contract_deadline_mismatch"))
        self.assertEqual(agreement.compare("v15", scorer, "market_exact", "US strike on Iran on February 28",
                                           reference), (None, "unidentifiable_contract"))
        self.assertEqual(agreement.compare("v15", scorer, "market_exact", "US strike on Iran (February 28)",
                                           reference), (None, "unidentifiable_contract"))
        self.assertEqual(agreement.compare("v15", scorer, "market_exact", "US strike on Iran by March 9",
                                           {"market": "US strikes Iran on March 6, 2026?"}),
                         (None, "unidentifiable_contract"))
        reference = {"market": "", "condition_id": "0x" + "f" * 64}
        self.assertEqual(agreement.compare("v15", scorer, "market_exact", reference["condition_id"], reference),
                         (True, "condition_id_match"))

    def test_only_verified_stakes_are_comparable(self):
        for kit in ("v15", "v2"):
            scorer = agreement.kit_scorer(kit)
            ref = {"amount_usd": "100", "what_source_alleges": "The trader staked $100."}
            field = "amount_usd"
            self.assertIs(agreement.compare(kit, scorer, field, "100", ref, ref)[0], True)
            winnings = {"what_source_alleges": "The trader won $100."}
            self.assertEqual(agreement.compare(kit, scorer, field, "100", ref, winnings),
                             (None, "excluded_realized_or_non_stake"))

    def test_v2_coverage_is_not_disagreement(self):
        scorer = agreement.kit_scorer("v2")
        for field, value in (("side", "Yes"), ("wallet_as_printed", "0x0000"), ("event_date", "2025")):
            self.assertEqual(agreement.compare("v2", scorer, field, value, {field: ""}),
                             (None, "only_extractor_reported"))
        self.assertFalse(agreement.compare("v2", scorer, "side", "Yes", {"side": "No"})[0])

    def test_v2_market_aliases_do_not_establish_exact_contract(self):
        scorer = agreement.kit_scorer("v2")
        ref = {"market": "Paris CDG highest-temperature market, April 6, 2026: sensor spike"}
        observed = "Highest temperature in Paris at Charles de Gaulle Airport"
        self.assertTrue(agreement.compare("v2", scorer, "market_event", observed, ref)[0])
        self.assertIsNone(agreement.compare("v2", scorer, "market_exact", observed, ref)[0])
        ref = {"market": "Will country A strike country B on March 10?", "condition_id": "0x" + "f" * 64}
        self.assertTrue(agreement.compare("v2", scorer, "market_exact",
                                          "Date country A strikes country B (March 10)", ref)[0])
        self.assertIsNone(agreement.compare("v2", scorer, "market_exact",
                                            "Date country B strikes country A (March 10)", ref)[0])

    def test_template_shares_distinguish_tags_from_abstentions(self):
        inputs = [market_input(key, "Example" if key != "d" else "")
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
        self.assertTrue(all(set(row) == {"input_id", "venue", "public_text_type", "news_cutoff_utc", "market_open_utc"}
                            for row in inputs))
        cases, _, excluded = case_groups()
        self.assertEqual(len(excluded), 2)
        self.assertEqual(set(market_groups(cases)), {row["input_id"] for row in inputs})
        self.assertTrue(all(len(groups) == 1 for groups in market_groups(cases).values()))

    def test_market_components_are_transitive(self):
        cases = dict(a="A", b="B", c="C", d="D")
        merged = merge_market_components(cases, {"1": {"A", "B"}, "2": {"B", "C"}})
        self.assertEqual(merged, dict(a="A", b="A", c="A", d="D"))

    def test_cutoff_required_for_tags_and_sample(self):
        inputs = [market_input("a", "Example"), market_input("b", "Example", opened=""),
                  market_input("c", "Example", opened="2025-01-02"),
                  market_input("d", "Example", cutoff="")]
        answers = {key: {"tag": "none", "basis": "Public measurement"} for key in "abcd"}
        table = tags.build_table(inputs, answers, "model")
        self.assertEqual([row["cutoff_reason"] for row in table],
                         ["", "unknown_creation", "at_or_after_cutoff", "unknown_cutoff"])
        self.assertEqual([row["tag"] for row in table], ["none", "", "", ""])
        self.assertEqual([row["input_id"] for row in tags.checked_sample(inputs, n=1)], ["a"])

    def test_retag_pilot_balances_components_and_excludes_invalid_inputs(self):
        inputs = [market_input("a", "example"), market_input("b", "example"),
                  market_input("c", "example"), market_input("d", ""), market_input("e", "example", opened="")]
        groups = {"a": {"a"}, "b": {"a"}, "c": {"b"}, "d": {"c"}, "e": {"d"}}
        choice = retag.pick(inputs, groups, 2)
        self.assertEqual(choice, retag.pick(list(reversed(inputs)), groups, 2))
        self.assertIn("c", {r["input_id"] for r in choice})
        self.assertFalse({"d", "e"} & {r["input_id"] for r in choice})


if __name__ == "__main__":
    unittest.main()

import datetime
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import HTTPError

import staged_extraction as extraction
import weekly_intake as intake
from merge_staging import merge


class IntakeTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.items, self.log, self.stage = root / "items.csv", root / "log.csv", root / "stage"
        intake.write(self.items, intake.ITEM_COLS, [])
        intake.write(self.log, intake.QLOG_COLS, [])
        data = patch.multiple(intake, ITEMS=self.items, QLOG=self.log)
        data.start()
        self.addCleanup(data.stop)
        self.candidate = dict(url="https://www.cftc.gov/PressRoom/PressReleases/0000-00",
                              claim_date=(datetime.date.fromisoformat(intake.FREEZE)
                                          + datetime.timedelta(days=1)).isoformat(),
                              venue="", summary="CFTC release matched query")

    def test_validate_and_offline_never_discover_or_write(self):
        with patch.object(intake, "discover", side_effect=AssertionError("network call")):
            for mode in ["--validate", "--offline"]:
                self.assertEqual(intake.main([mode, "--stage", str(self.stage)]), 0)
        self.assertFalse(self.stage.exists())

    def test_dry_run_previews_only_opaque_candidate_references(self):
        raw = "https://kalshi-public-docs.s3.amazonaws.com/regulatory/sensitive-filename.pdf"
        kalshi = dict(self.candidate, url=raw, venue="kalshi", summary="Sensitive source text")
        queries = [("W01", "Kalshi", "test", lambda: (2, 2, [kalshi, self.candidate]))]
        previews = []
        with patch.object(intake, "QUERIES", queries), patch.object(extraction, "propose") as propose:
            for args in ([], ["--stage", str(self.stage)]):
                out = io.StringIO()
                with redirect_stdout(out):
                    self.assertEqual(intake.main(["--dry-run", *args]), 0)
                output = out.getvalue()
                self.assertNotIn("sensitive", output.lower())
                self.assertNotIn("https://", output)
                previews.append([line for line in output.splitlines() if line.startswith("[candidate]")])
            propose.assert_not_called()
        self.assertEqual(previews[0], previews[1])
        self.assertEqual(len(previews[0]), 2)
        self.assertRegex(previews[0][0], r"^\[candidate\] kalshi-source:[0-9a-f]{64}$")
        self.assertRegex(previews[0][1], r"^\[candidate\] source-sha256:[0-9a-f]{64}$")
        self.assertFalse(self.stage.exists())
        self.assertEqual(intake.read(self.items, intake.ITEM_COLS), [])

    def test_live_staging_dedupes_and_leaves_originals_untouched(self):
        queries = [("W02", "CFTC", "test", lambda: (2, 2, [self.candidate, self.candidate]))]
        with patch.object(intake, "QUERIES", queries), patch.dict(os.environ, {}, clear=True):
            intake.main(["--stage", str(self.stage)])
            intake.main(["--stage", str(self.stage)])
        pending = intake.read(self.stage / "pending.csv", intake.ITEM_COLS)
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0]["decision"], "pending_screen")
        self.assertEqual(intake.read(self.stage / "claim_proposals.csv", extraction.CLAIM_COLS), [])
        self.assertEqual(intake.read(self.items, intake.ITEM_COLS), [])
        self.assertEqual(intake.read(self.log, intake.QLOG_COLS), [])

    def test_validation_rejects_bad_reason_and_early_date(self):
        errors = intake.validate([dict(url="test", decision="include", reason_code="", claim_date=intake.FREEZE)])
        self.assertEqual(len(errors), 2)

    def test_merge_preserves_open_review_rows_and_carries_new_candidates(self):
        incoming = self.stage.with_name("incoming")
        self.stage.mkdir()
        incoming.mkdir()
        first = dict.fromkeys(intake.ITEM_COLS, "") | self.candidate | {"decision": "pending_screen"}
        second = first | {"url": "https://www.cftc.gov/PressRoom/PressReleases/9999-26"}
        staged_first = first | {"notes": "Existing review note"}
        previous_log = dict.fromkeys(intake.QLOG_COLS, "") | {"query_id": "W02", "notes": "earlier"}
        new_log = previous_log | {"notes": "later"}
        for directory, rows, logs in ((self.stage, [staged_first], [previous_log]),
                                      (incoming, [first, second], [previous_log, new_log])):
            intake.write(directory / "pending.csv", intake.ITEM_COLS, rows)
            intake.write(directory / "claim_proposals.csv", extraction.CLAIM_COLS, [])
            intake.write(directory / "query_log.csv", intake.QLOG_COLS, logs)
        source = "The regulator charged a trader for trading on non-public information."
        proposal = extraction.claim_proposal(second, {
            "claim_date": second["claim_date"], "venue": "kalshi", "conduct_type": "insider_mnpi",
            "evidence_grade": "E2", "support": source,
        }, source, "a" * 64)
        intake.write(incoming / "claim_proposals.csv", extraction.CLAIM_COLS, [proposal])
        self.assertEqual(merge(self.stage, incoming), 1)
        self.assertEqual(merge(self.stage, incoming), 0)
        self.assertEqual(intake.read(self.stage / "pending.csv", intake.ITEM_COLS), [staged_first, second])
        self.assertEqual(intake.read(self.stage / "claim_proposals.csv", extraction.CLAIM_COLS), [proposal])
        self.assertEqual(intake.read(self.stage / "query_log.csv", intake.QLOG_COLS), [previous_log, new_log])

    def test_merge_does_not_requeue_candidates_in_either_ledger(self):
        incoming = self.stage.with_name("incoming")
        review_ledger = self.stage.with_name("review.csv")
        incoming.mkdir()
        new = dict.fromkeys(intake.ITEM_COLS, "") | self.candidate | {"decision": "pending_screen"}
        reviewed = new | {"url": "https://kalshi-public-docs.s3.amazonaws.com/regulatory/test.pdf"}
        published = new | {"url": "https://www.cftc.gov/PressRoom/PressReleases/9998-26"}
        for ledger, row in ((review_ledger, reviewed), (self.items, published)):
            intake.write(ledger, intake.ITEM_COLS, [
                row | {"decision": "exclude", "reason_code": "NO_PREDICTION_MARKET"},
            ])
        rediscovered = reviewed | {"url": extraction.source_reference(reviewed["url"])}
        intake.write(incoming / "pending.csv", intake.ITEM_COLS, [rediscovered, published, new])
        intake.write(incoming / "claim_proposals.csv", extraction.CLAIM_COLS, [])
        intake.write(incoming / "query_log.csv", intake.QLOG_COLS, [])
        self.assertEqual(merge(self.stage, incoming, self.items, review_ledger), 1)
        self.assertEqual(intake.read(self.stage / "pending.csv", intake.ITEM_COLS), [new])

    def test_kalshi_source_filename_is_not_staged(self):
        raw = "https://kalshi-public-docs.s3.amazonaws.com/regulatory/private-filename.pdf"
        candidate = dict(self.candidate, url=raw, venue="kalshi")
        queries = [("W01", "Kalshi", "test", lambda: (1, 1, [candidate]))]
        with patch.object(intake, "QUERIES", queries), patch.dict(os.environ, {}, clear=True):
            self.assertEqual(intake.main(["--stage", str(self.stage)]), 0)
            self.assertEqual(intake.main(["--stage", str(self.stage)]), 0)
        pending = intake.read(self.stage / "pending.csv", intake.ITEM_COLS)
        self.assertEqual(len(pending), 1)
        self.assertRegex(pending[0]["url"], r"^kalshi-source:[0-9a-f]{64}$")

    def test_sec_feed_only_keeps_prediction_market_candidates(self):
        link = "https://www.sec.gov/newsroom/press-releases/2026-10-test-filename"
        def item(title, url, day):
            return f"<item><title>{title}</title><link>{url}</link><pubDate>{day}</pubDate></item>"
        date = "Tue, 01 Dec 2026 12:00:00 +0000"
        feed = item("Prediction-market event contracts", link, date)
        feed += item("Insider trading shares", link, date)
        feed += item("Kalshi", link, "Tue, 01 Dec 2037 12:00:00 +0000")
        feed += item("Kalshi", "https://example.com/2026-10", date)
        with patch.object(intake, "get", return_value=f"<rss><channel>{feed}</channel></rss>".encode()):
            listed, screened, rows = intake.sec_rss()
        self.assertEqual((listed, screened), (4, 1))
        self.assertEqual(rows[0]["url"], link)
        self.assertRegex(extraction.source_reference(link), r"^sec-source:[0-9a-f]{64}$")

    def test_sec_feed_requires_explicit_no_write_mode(self):
        fetch = Mock(return_value=(0, 0, []))
        with patch.object(intake, "QUERIES", []), patch.object(intake, "SEC_QUERY", ("W03", "SEC", "test", fetch)):
            self.assertEqual(intake.main(["--dry-run"]), 0)
            self.assertEqual(intake.main(["--stage", str(self.stage)]), 0)
            with self.assertRaises(SystemExit) as rejected:
                intake.main(["--stage", str(self.stage), "--exploratory-sec"])
            self.assertEqual(rejected.exception.code, 2)
            fetch.assert_not_called()
            self.assertEqual(intake.main(["--dry-run", "--exploratory-sec", "--stage", str(self.stage)]), 0)
            fetch.assert_called_once_with()
        self.assertEqual(intake.read(self.stage / "query_log.csv", intake.QLOG_COLS), [])
        self.assertEqual(intake.read(self.stage / "pending.csv", intake.ITEM_COLS), [])
        self.assertEqual(intake.read(self.log, intake.QLOG_COLS), [])

    def test_failure_is_logged_without_dumping_source_details(self):
        def fail():
            raise HTTPError("https://example.com", 403, "private response", {}, None)

        with patch.object(intake, "QUERIES", [("W01", "Kalshi", "test", fail)]):
            candidates, log = intake.discover(set())
        self.assertEqual(candidates, [])
        self.assertEqual(log[0]["notes"], "query failed: HTTPError (HTTP 403)")
        self.assertEqual(log[0]["n_hits"], "")

    def test_source_supported_proposal_is_unapproved(self):
        candidate = dict(self.candidate, decision="pending_screen")
        source = "The official notice charged a trader, Person Example, for trading on non-public information."
        support = "charged a trader , [redacted] , for trading on non - public information"
        result = dict(claim_date=candidate["claim_date"], venue="kalshi", conduct_type="insider_mnpi",
                      evidence_grade="E2", support=support)
        with patch.dict(os.environ, dict(LLM_API_KEY="placeholder", LLM_API_URL="https://example.com",
                                         LLM_MODEL="placeholder"), clear=True):
            with (
                patch.object(extraction, "fetch_source", return_value=(source, "a" * 64)),
                patch.object(extraction, "model_json", return_value=result) as provider,
            ):
                proposals = extraction.propose([candidate])
        self.assertNotIn("person", provider.call_args.args[-1].lower())
        self.assertNotIn("example", provider.call_args.args[-1].lower())
        self.assertIn(support, provider.call_args.args[-1])
        self.assertEqual(len(proposals), 1)
        self.assertEqual(proposals[0]["decision"], "pending_review")
        self.assertNotIn(support, proposals[0].values())
        with self.assertRaisesRegex(ValueError, "no matching support"):
            extraction.claim_proposal(candidate, result, "unrelated source", "a" * 64)
        with self.assertRaisesRegex(ValueError, "invalid staged"):
            extraction.validate_claims([dict(proposals[0], decision="include")], [candidate])


if __name__ == "__main__":
    unittest.main()

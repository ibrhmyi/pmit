"""Validate the stronger-evidence supplement with the v2.1 intake schema."""

import csv
from datetime import datetime
from decimal import Decimal
import re
import unittest
from urllib.parse import parse_qs, urlsplit

from compile_outputs import DATASET, STAGING, read_csv, validate_staging

SUPPLEMENT = STAGING / "strong_cases"


class StrongCasesTests(unittest.TestCase):
    def setUp(self):
        self.inputs = {}
        for table in ("cases", "claims", "wallets"):
            path = SUPPLEMENT / f"{table}_v21.csv"
            with path.open(newline="", encoding="utf-8") as staged, (
                STAGING.parent / f"{table}_B.csv"
            ).open(newline="", encoding="utf-8") as existing:
                self.assertEqual(next(csv.reader(staged)), next(csv.reader(existing)))
            self.inputs[table] = read_csv(path)

    def test_intake_relationships_and_market_deduplication(self):
        cases = {r["case_id"] for r in self.inputs["cases"]}
        old_staged = {r["case_id"] for r in read_csv(STAGING / "cases_v21.csv")}
        self.assertFalse(cases & old_staged)
        markets = read_csv(SUPPLEMENT / "markets_v21.csv")
        self.assertEqual({r["case_id"] for r in markets}, cases)
        known_tickers = {
            r["ticker"] for path in (
                DATASET / "release" / "data" / "kalshi_markets.csv",
                DATASET / "v2" / "merged" / "kalshi_markets_v2.csv",
            ) for r in read_csv(path)
        }
        tickers = [r["ticker"] for r in markets if r["platform"] == "kalshi"]
        self.assertTrue(tickers)
        self.assertEqual(len(tickers), len(set(tickers)))
        self.assertFalse(set(tickers) & known_tickers)
        self.inputs.update(
            a37_group_by_new_case={c: c for c in cases},
            a37_group_by_existing_case={},
            markets_by_new_case={
                c: [
                    {"condition_id": r["condition_id"], "event_id": r["event_id"] or r["event_ticker"]}
                    for r in markets if r["case_id"] == c
                ] for c in cases
            },
        )
        screening = [
            dict(url=r["url"], case_key=r["case_id"], claim_date=r["claim_date"],
                 decision="include", reason_code="INC_PATTERN", query_id=r["claim_id"])
            for r in self.inputs["claims"]
        ]
        claim_linked = [r for r in self.inputs["wallets"] if r["claim_id"]]
        self.assertEqual(validate_staging(dict(self.inputs, wallets=claim_linked), screening)[0], cases)
        market_keys = {(m["case_id"], m["condition_id"]) for m in markets if m["condition_id"]}
        for wallet in self.inputs["wallets"]:
            self.assertIn((wallet["case_key"], wallet["condition_id"]), market_keys)
            self.assertRegex(wallet["wallet"], r"^0x[0-9a-f]{40}$")
            self.assertEqual(wallet["address_read_via"], "fill_pattern_inference")
            self.assertFalse(wallet["claim_id"])

    def test_sources_evidence_and_training_guard(self):
        claims = {r["claim_id"]: r for r in self.inputs["claims"]}
        sources = read_csv(SUPPLEMENT / "sources_v21.csv")
        self.assertCountEqual([r["claim_id"] for r in sources], claims.keys())
        for source in sources:
            claim = claims[source["claim_id"]]
            self.assertEqual(claim["url"], source["url"])
            self.assertEqual(claim["claim_date"], source["published_utc"][:10])
            datetime.fromisoformat(source["published_utc"].replace("Z", "+00:00"))
        interview = urlsplit(claims["SC-CL0004"]["url"])
        self.assertEqual(interview.netloc, "keyt.com")
        self.assertNotIn("%", interview.path)

        evidence = read_csv(SUPPLEMENT / "evidence_v21.csv")
        self.assertCountEqual([r["case_id"] for r in evidence],
                              [r["case_id"] for r in self.inputs["cases"]])
        for row in evidence:
            self.assertIn("multiple_independent_sources", row["evidence_basis"].split(";"))
            self.assertEqual(row["training_status"], "not_ready")
            self.assertCountEqual(row["claim_ids"].split(";"),
                                  [k for k, v in claims.items() if v["case_id"] == row["case_id"]])
        for case in self.inputs["cases"]:
            self.assertEqual(case["is_positive_conduct"], "false")
            self.assertFalse(case["news_utc"])
            case_claims = [c for c in claims.values() if c["case_id"] == case["case_id"]]
            self.assertEqual(int(case["n_claims"]), len(case_claims))
            self.assertEqual(int(case["n_sources"]), len({c["source_name"] for c in case_claims}))
            self.assertEqual(int(case["n_wallet_addresses"]), len({
                w["wallet"] for w in self.inputs["wallets"] if w["case_key"] == case["case_id"]
            }))

    def test_wallet_reads_are_bounded(self):
        observed = read_csv(SUPPLEMENT / "wallet_verification_v21.csv")
        self.assertCountEqual(
            [(w["wallet"], w["condition_id"]) for w in observed],
            [(w["wallet"], w["condition_id"]) for w in self.inputs["wallets"]],
        )
        for row in observed:
            wallet = next(w for w in self.inputs["wallets"] if
                          (w["wallet"], w["condition_id"]) == (row["wallet"], row["condition_id"]))
            self.assertEqual(wallet["source_url"], row["trades_url"])
            self.assertLessEqual(row["window_start_utc"], row["first_matching_fill_utc"])
            self.assertLess(row["first_matching_fill_utc"], row["window_end_exclusive_utc"])
            query = parse_qs(urlsplit(row["trades_url"]).query)
            end = datetime.fromisoformat(row["window_end_exclusive_utc"].replace("Z", "+00:00"))
            self.assertEqual(int(query["end"][0]), int(end.timestamp()) - 1)
            self.assertEqual(query["condition"], [row["condition_id"]])
            self.assertEqual(query["user"], [row["wallet"]])

    def test_rejection_counts(self):
        rows = read_csv(SUPPLEMENT / "rejections.csv")
        readme = (SUPPLEMENT / "README.md").read_text(encoding="utf-8")
        self.assertEqual(len({r["candidate"] for r in rows}), len(rows))
        self.assertIn(f"count {len(rows)} individually dispositioned leads", readme)
        for reason in {r["reason"] for r in rows}:
            count = sum(r["reason"] == reason for r in rows)
            self.assertRegex(readme, rf"(?m)^  - `{re.escape(reason)}`: {count}$")

    def test_unverified_news_remains_day_fallback(self):
        markets = read_csv(SUPPLEMENT / "markets_v21.csv")
        mapping = read_csv(SUPPLEMENT / "event_time_verification_markets_v21.csv")
        key = lambda r: (r["case_id"], r["condition_id"], r["ticker"])
        self.assertCountEqual(list(map(key, markets)), list(map(key, mapping)))
        cuts = {r["verification_id"]: r for r in read_csv(SUPPLEMENT / "news_cuts_v21.csv")}
        log = read_csv(SUPPLEMENT / "event_time_verification_v21.csv")
        self.assertEqual(set(cuts), {r["verification_id"] for r in mapping})
        self.assertEqual(set(cuts), {r["verification_id"] for r in log})
        for verification_id, cut in cuts.items():
            self.assertEqual(cut["precision"], "day_fallback")
            self.assertEqual(cut["t_news_precise_verified"], "false")
            self.assertTrue(cut["cut_utc"].endswith("T00:00:00Z"))
            sources = [r for r in log if r["verification_id"] == verification_id]
            self.assertCountEqual([r["source_role"] for r in sources], ["cited", "independent"])
            for row in sources:
                self.assertEqual(row["verdict"], "unverified")
                self.assertEqual(row["current_cut_utc"], cut["cut_utc"])
                self.assertFalse(row["verified_time_utc"] or row["new_cut_utc"])

    def test_polygon_deposit_hops_match(self):
        trace = read_csv(SUPPLEMENT / "funding_trace_v21.csv")
        self.assertEqual(len({(r["transaction_hash"], r["log_index"]) for r in trace}), len(trace))
        wallets = {r["wallet"] for r in self.inputs["wallets"]}
        total = Decimal(0)
        for deposit_id in {r["deposit_id"] for r in trace}:
            inbound, wrap, mint = [r for r in trace if r["deposit_id"] == deposit_id]
            self.assertEqual([r["hop"] for r in (inbound, wrap, mint)],
                             ["inbound_usdc_e", "wrap_collateral", "mint_to_inferred_wallet"])
            self.assertEqual(inbound["to_address"], wrap["from_address"])
            self.assertEqual(inbound["token_contract"], wrap["token_contract"])
            self.assertEqual(wrap["to_address"], mint["token_contract"])
            self.assertEqual(wrap["transaction_hash"], mint["transaction_hash"])
            self.assertLess(inbound["block_time_utc"], mint["block_time_utc"])
            self.assertIn(mint["to_address"], wallets)
            self.assertEqual({r["amount"] for r in (inbound, wrap, mint)}, {mint["amount"]})
            total += Decimal(mint["amount"])
        self.assertEqual(total, Decimal("11612.16"))

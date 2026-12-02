#!/usr/bin/env python3
"""Deterministic builder for PMITC v2.0 merged + adjudicated dataset tables.

Merge-correction pass (PROTOCOL_v2 section 12, 2026-12-01): Searcher A staging as of 41f077a
(A-CL0054..56, A-CX009..012, wallets_A additions), duplicate claims marked (12.1(3)), snippet-only
positives blocked (12.2), one actor_case per wallet row (12.3).

Reads (read-only):
  - dataset/release/data/{cases,claims,wallets}.csv
  - dataset/v2/staging/{cases,claims,wallets,aggregate_disclosures,contradictions}_{A,B}.csv
  - dataset/v2/merged/{merge_match,adjudication,needs_page_read}.csv
  - dataset/tests/name_hashes.txt

Writes ONLY under dataset/v2/merged/:
  - actor_cases.csv
  - claims.csv
  - wallets.csv
  - aggregate_disclosures.csv
  - contradictions.csv
  - overlap_summary.json  (helper summary consumed when verifying report_merge.md; removed or kept cleanly)
"""

from __future__ import annotations

import csv
import hashlib
import math
import pathlib
import re
from collections import Counter, defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[3]
V1_DIR = ROOT / "dataset" / "release" / "data"
STAGING_DIR = ROOT / "dataset" / "v2" / "staging"
MERGED_DIR = ROOT / "dataset" / "v2" / "merged"
NAME_HASHES_PATH = ROOT / "dataset" / "tests" / "name_hashes.txt"

GRADE_RANK = {"E1": 1, "E2": 2, "E3": 3, "E4": 4, "E5": 5, "E6": 6}

# PROTOCOL_v2 12.1 (merge-correction pass, 2026-12-01): Searcher A staging read at 41f077a
# (tree-identical to 22a839e after the author rewrite).
# 12.1(3): incoming claims that repeat an earlier merged claim (same source document, subject, facts)
MERGE_DUPLICATES = {
    "A-CL0055": ("M-CL0004", "PROTOCOL_v2 12.1(3): duplicate of M-CL0004 (same x-pertknight receipts repository, same wallet, same 17 transactions / 409,881 net); excluded from per-case aggregation; source_name repository name redacted under P7 (defendant surname kept only in url)"),
    "A-CL0056": ("M-CL0003", "PROTOCOL_v2 12.1(3): duplicate of M-CL0003 (same ESCFent tracker repository, same wallet and Eurovision 2027 host-city conditions); excluded from per-case aggregation"),
}
# 12.1(4): A cases first created in a follow-up pass: found_by only, never sweep/Chapman
A_FOLLOWUP_CASES = {"a-gh-eurovision-2027-host-burgas"}
# 12.2: adjudication rows applying the snippet-only rule (ADJ-047..049); cleared in Step 2 after
# plain HTTP GET opened the 30-page Inca Digital Beehiiv PDF (M-CL0014..0016, ADJ-050..052).
SNIPPET_ONLY_EXPECTED: set[str] = set()
STEP2_NEW_CASES = {
    "arbitrum-airdrop-2023",
    "iran-strike-2025-06-bobo6667",
    "inca-us-iran-strike-saturday-2025-06",
    "inca-lord-miles-fast-2025",
    "inca-hbo-satoshi-2024",
    "inca-israel-nuclear-2024",
}


def best_grade(grades: list[str]) -> str:
    valid = [g for g in grades if g in GRADE_RANK]
    if not valid:
        return "E6"
    return min(valid, key=lambda g: GRADE_RANK[g])


def normalize_read_via(rv: str) -> str:
    rv = (rv or "").strip()
    mapping = {
        "search_result": "snippet",
        "web_search_snippet": "snippet",
        "v1_extractor": "v1_archived",
        "git_raw": "git_clone",
        "pdf_page_image": "curl_pdf_page_images",
    }
    return mapping.get(rv, rv or "curl_raw")


def chapman_stats(a_only: int, b_only: int, both: int) -> dict:
    n_a = a_only + both
    n_b = b_only + both
    obs = a_only + b_only + both
    n_hat = ((n_a + 1) * (n_b + 1)) / (both + 1) - 1.0
    var_hat = ((n_a + 1) * (n_b + 1) * a_only * b_only) / (((both + 1) ** 2) * (both + 2))
    se_hat = math.sqrt(var_hat)
    f0 = max(n_hat - obs, 0.0)
    if f0 > 0 and var_hat > 0:
        c = math.exp(1.96 * math.sqrt(math.log(1.0 + var_hat / (f0 * f0))))
        ci_low = obs + f0 / c
        ci_high = obs + f0 * c
    else:
        ci_low = float(obs)
        ci_high = float(obs)
    wald_low = max(float(obs), n_hat - 1.96 * se_hat)
    wald_high = n_hat + 1.96 * se_hat
    return {
        "a_only": a_only,
        "b_only": b_only,
        "both": both,
        "n_a": n_a,
        "n_b": n_b,
        "observed_union": obs,
        "chapman_n": round(n_hat, 2),
        "se": round(se_hat, 2),
        "ci95_log_low": round(ci_low, 2),
        "ci95_log_high": round(ci_high, 2),
        "ci95_wald_low": round(wald_low, 2),
        "ci95_wald_high": round(wald_high, 2),
    }


def load_csv(path: pathlib.Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main() -> None:
    v1_cases = {r["case_id"]: r for r in load_csv(V1_DIR / "cases.csv")}
    v1_claims = load_csv(V1_DIR / "claims.csv")
    v1_wallets = load_csv(V1_DIR / "wallets.csv")

    cases_a = {r["case_id"]: r for r in load_csv(STAGING_DIR / "cases_A.csv")}
    cases_b = {r["case_id"]: r for r in load_csv(STAGING_DIR / "cases_B.csv")}
    claims_a = load_csv(STAGING_DIR / "claims_A.csv")
    claims_b = load_csv(STAGING_DIR / "claims_B.csv")
    wallets_a = load_csv(STAGING_DIR / "wallets_A.csv")
    wallets_b = load_csv(STAGING_DIR / "wallets_B.csv")
    agg_a = load_csv(STAGING_DIR / "aggregate_disclosures_A.csv")
    agg_b = load_csv(STAGING_DIR / "aggregate_disclosures_B.csv")
    cx_a = load_csv(STAGING_DIR / "contradictions_A.csv")
    cx_b = load_csv(STAGING_DIR / "contradictions_B.csv")

    merge_match = load_csv(MERGED_DIR / "merge_match.csv")
    match_lookup: dict[tuple[str, str], str] = {}
    for m in merge_match:
        if m["disposition"] == "mapped":
            match_lookup[(m["searcher"], m["source_case_id"])] = m["actor_case_id"]

    # ------------------------------------------------------------------
    # 1. CLAIMS (unedited A-CL* + unedited B-CL* + Step 3 M-CL*)
    # ------------------------------------------------------------------
    claim_cols = [
        "claim_id", "actor_case_id", "source_case_id", "origin_searcher",
        "platform", "family", "subject_type", "subject", "claim_text",
        "evidence_grade", "adjudicated_grade", "stance", "verified",
        "run_number", "amount_claimed_usd", "n_accounts_claimed",
        "event_date", "claim_date", "source_class", "source_name",
        "url", "post_url", "accessed_date", "extractor", "notes",
        "right_of_reply", "claim_timing", "claim_day_contains_resolution",
        "alleged_side_won", "duplicate_of", "read_level", "read_via",
        "status", "grade_if_confirmed", "dedupe", "v1_claim_id",
        "discovery_phase", "merge_note",
    ]

    # R2 claim-level grade overrides (original evidence_grade is kept unedited)
    r2_grade_override = {
        "B-CL0064": ("E5", "R2: PANews prints wallet, 3 sub-markets, and $3,237 profit without trade times or tx hashes"),
        "B-CL0066": ("E6", "R2: PATTERN_RESEARCH.md is an uninvestigated rule-screen table"),
    }

    merged_claims: list[dict[str, str]] = []
    for r in claims_a:
        cid = r["claim_id"]
        scid = r["case_id"]
        ac_id = match_lookup.get(("A", scid), "")
        adj_g, mnote = r2_grade_override.get(cid, (r["evidence_grade"], ""))
        row = {k: r.get(k, "") for k in claim_cols}
        row["actor_case_id"] = ac_id
        row["source_case_id"] = scid
        row["origin_searcher"] = "A"
        row["adjudicated_grade"] = adj_g
        row["discovery_phase"] = "followup1" if r.get("run_number", "").endswith("followup1") else "matrix"
        row["merge_note"] = mnote
        if cid == "A-CL0055":
            # P7 / section 8 no-names rule: the repository name contains a defendant's surname; the
            # name stays only in the url column (redaction of a name, not of any claim content)
            row["source_name"] = "GitHub repository x-pertknight on-chain receipts repository (commit 8babebe)"
        if cid in MERGE_DUPLICATES:
            # PROTOCOL_v2 12.1(3): incoming row kept unedited, marked duplicate, excluded from aggregation
            row["duplicate_of"] = MERGE_DUPLICATES[cid][0]
            row["merge_note"] = MERGE_DUPLICATES[cid][1]
        merged_claims.append(row)

    for r in claims_b:
        cid = r["claim_id"]
        scid = r["case_id"]
        ac_id = match_lookup.get(("B", scid), "")
        adj_g, mnote = r2_grade_override.get(cid, (r["evidence_grade"], ""))
        if scid == "solidus-multichain":
            mnote = "Reclassified from case row to aggregate_disclosures per PROTOCOL_v2 Section 2 and R3"
        row = {k: r.get(k, "") for k in claim_cols}
        row["actor_case_id"] = ac_id
        row["source_case_id"] = scid
        row["origin_searcher"] = "B"
        row["adjudicated_grade"] = adj_g
        row["merge_note"] = mnote
        merged_claims.append(row)

    # New Step 3 page-read claims (M-CL0001..M-CL0013)
    step3_claims = [
        {
            "claim_id": "M-CL0001", "actor_case_id": "uk-ge2024-election-date-prosecution",
            "source_case_id": "a-uk-2024-election-date-former-mp", "origin_searcher": "merge_step3",
            "platform": "uk_bookmakers", "family": "informed_trading", "subject_type": "cluster",
            "subject": "15 defendants charged by UK Gambling Commission",
            "claim_text": "Official UK Gambling Commission release (14 April 2025) charges 15 people under Section 42 of the Gambling Act 2005 with criminal cheating over confidential advance knowledge of the July 2024 election date.",
            "evidence_grade": "E2", "adjudicated_grade": "E2", "stance": "alleges", "verified": "true",
            "run_number": "v2_merge", "amount_claimed_usd": "", "n_accounts_claimed": "15",
            "event_date": "2024-05-22", "claim_date": "2025-04-14", "source_class": "S1",
            "source_name": "UK Gambling Commission",
            "url": "https://www.gamblingcommission.gov.uk/news/article/gambling-commission-charges-15-with-general-election-betting-offences",
            "accessed_date": "2026-12-01", "extractor": "merge_adjudicator",
            "notes": "Resolves A-CL0024 pending page read via direct curl.",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_raw", "status": "read", "grade_if_confirmed": "E2",
            "dedupe": "new_case", "discovery_phase": "step3_pending_read",
            "merge_note": "Resolves NPR-001 / A-CL0024",
        },
        {
            "claim_id": "M-CL0002", "actor_case_id": "uk-chancellor-appointment-2026-07",
            "source_case_id": "a-uk-2026-chancellor-appointment-bets", "origin_searcher": "merge_step3",
            "platform": "uk_bookmakers", "family": "informed_trading", "subject_type": "market",
            "subject": "four pre-announcement wagers on UK Chancellor appointment",
            "claim_text": "Reports four bets at odds between 80/1 and 140/1 were placed at 08:00, 10:00, 12:00, and 13:00 ahead of the 18:00 GMT appointment of the new UK Chancellor and were formally reported to the Gambling Commission.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "alleges", "verified": "true",
            "run_number": "v2_merge", "amount_claimed_usd": "", "n_accounts_claimed": "4",
            "event_date": "2026-07", "claim_date": "2026-07-28", "source_class": "S3",
            "source_name": "TheLines",
            "url": "https://www.thelines.com/uk/legal-betting/suspicious-bets-placed-on-john-healey-to-be-the-new-chancellor-hours-before-public-announcement/",
            "accessed_date": "2026-12-01", "extractor": "merge_adjudicator",
            "notes": "Resolves A-CL0025 pending page read; body mentions August 20 morning vs July 28 dateline (logged in contradictions.csv).",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_raw", "status": "read", "grade_if_confirmed": "E5",
            "dedupe": "new_case", "discovery_phase": "step3_pending_read",
            "merge_note": "Resolves NPR-002 / A-CL0025; upgrades case grade E6 -> E5",
        },
        {
            "claim_id": "M-CL0003", "actor_case_id": "eurovision-2027-host-city-0xe9bc",
            "source_case_id": "m-eurovision-2027-host-city-0xe9bc", "origin_searcher": "merge_step3",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "address",
            "subject": "0xe9bcfe9e39e9e14b01920738009f050f8c229ec0 (tracked Polymarket user; real-name handle omitted)",
            "claim_text": "Public tracker repository alleges Polymarket account 0xe9bcfe9e39e9e14b01920738009f050f8c229ec0, after trading only small sums previously, wagered $6,914 for $27,819 potential return across two Eurovision 2027 host-city conditions.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "alleges", "verified": "true",
            "run_number": "v2_merge", "amount_claimed_usd": "27819", "n_accounts_claimed": "1",
            "event_date": "2026", "claim_date": "2026", "source_class": "S5",
            "source_name": "ESCFent/InsiderTradingTracker",
            "url": "https://github.com/ESCFent/InsiderTradingTracker",
            "accessed_date": "2026-12-01", "extractor": "merge_adjudicator",
            "notes": "Cloned in Step 3; static files list wallet, two condition IDs, $6,914 bet and $27,819 win; individual trade timestamps are fetched dynamically via API so graded E5 under R2.",
            "claim_timing": "ex_ante", "read_level": "page",
            "read_via": "git_clone", "status": "read", "grade_if_confirmed": "E4",
            "dedupe": "new_case", "discovery_phase": "step3_pending_read",
            "merge_note": "Resolves NPR-003 and screen_A A22 pending row",
        },
        {
            "claim_id": "M-CL0004", "actor_case_id": "maduro-2026-01",
            "source_case_id": "maduro-2026-01", "origin_searcher": "merge_step3",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "address",
            "subject": "0x31a56e9e690c621ed21de08cb559e9524cdb8ed9",
            "claim_text": "Reconciles wallet 0x31a56e9e690c621ed21de08cb559e9524cdb8ed9 against CFTC 26-cv-3369 and SDNY 26-cr-156 across 15 Polygon trade transaction hashes (268 OrderFilled events, Dec 27 2025 to Jan 2 2026) and 2 redemption receipts.",
            "evidence_grade": "E4", "adjudicated_grade": "E4", "stance": "alleges", "verified": "true",
            "run_number": "v2_merge", "amount_claimed_usd": "409881", "n_accounts_claimed": "1",
            "event_date": "2026-01-03", "claim_date": "2026-11-07", "source_class": "S4",
            "source_name": "x-pertknight on-chain receipts repository",
            "url": "https://github.com/x-pertknight/polymarket-vandyke-receipts",
            "accessed_date": "2026-12-01", "extractor": "merge_adjudicator",
            "notes": "Cloned in Step 3; first buy tx 0x6c6ceeb5a8b005272ab3693930b6308b2ad4cbfe7aa5e23758b0a3915aca1755 at 2025-12-27 05:05:41Z.",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "git_clone", "status": "read", "grade_if_confirmed": "E4",
            "dedupe": "new_claim_existing_case", "discovery_phase": "step3_pending_read",
            "merge_note": "Resolves NPR-005; adds E4 receipt-level verification to maduro-2026-01",
        },
        {
            "claim_id": "M-CL0005", "actor_case_id": "polymarket-nfl-mvp-whale",
            "source_case_id": "a-polymarket-nfl-mvp-whale", "origin_searcher": "merge_step3",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "account",
            "subject": "unidentified Polymarket NFL MVP whale",
            "claim_text": "Reports one Polymarket trader wagered over $600,000 (about a fifth of $3M market volume) on the eventual 2024-25 NFL MVP, pushing odds from 53% to 94% in one hour on Feb 6, 2025; notes it is unclear whether hunch or inside knowledge.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "context", "verified": "true",
            "run_number": "v2_merge", "amount_claimed_usd": "600000", "n_accounts_claimed": "1",
            "event_date": "2025-02-06", "claim_date": "2025-02-06", "source_class": "S3",
            "source_name": "Front Office Sports",
            "url": "https://frontofficesports.com/josh-allen-nfl-mvp-polymarket-whale",
            "accessed_date": "2026-12-01", "extractor": "merge_adjudicator",
            "notes": "Resolves A-CL0046 pending page read; stance remains context (non-positive under R1).",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_raw", "status": "read", "grade_if_confirmed": "E5",
            "dedupe": "new_case", "discovery_phase": "step3_pending_read",
            "merge_note": "Resolves NPR-007 / A-CL0046; upgrades case grade E6 -> E5",
        },
        {
            "claim_id": "M-CL0006", "actor_case_id": "kalshi-wh-press-sec-2026-10",
            "source_case_id": "a-kalshi-press-secretary-appointment-2026-10", "origin_searcher": "merge_step3",
            "platform": "kalshi", "family": "informed_trading", "subject_type": "market",
            "subject": "three <$100 Kalshi bets on White House press secretary pick",
            "claim_text": "CNN wire report confirms Kalshi is scrutinizing three trades under $100 (including one $19 bet) placed when the eventual White House press secretary appointee traded at a 1% probability.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "alleges", "verified": "true",
            "run_number": "v2_merge", "amount_claimed_usd": "173", "n_accounts_claimed": "3",
            "event_date": "2026-10-09", "claim_date": "2026-10-10", "source_class": "S3",
            "source_name": "KRDO / CNN Newssource",
            "url": "https://krdo.com/news/2026/10/10/kalshi-scrutinizing-longshot-bets-that-correctly-predicted-trumps-next-press-secretary/",
            "accessed_date": "2026-12-01", "extractor": "merge_adjudicator",
            "notes": "Resolves A-CL0048 pending page read.",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_raw", "status": "read", "grade_if_confirmed": "E3",
            "dedupe": "new_case", "discovery_phase": "step3_pending_read",
            "merge_note": "Resolves NPR-008 / A-CL0048",
        },
        {
            "claim_id": "M-CL0007", "actor_case_id": "openai-gpt52-2025-12",
            "source_case_id": "openai-gpt52-2025-12", "origin_searcher": "merge_step3",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "account",
            "subject": "terminated OpenAI employee",
            "claim_text": "Reports OpenAI fired an employee on February 27, 2026 after blockchain records showed a fresh wallet profited $16,872 between December 10 and 13, 2025 betting on a frontier model launch.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "confirms", "verified": "true",
            "run_number": "v2_merge", "amount_claimed_usd": "16872", "n_accounts_claimed": "1",
            "event_date": "2025-12-11", "claim_date": "2026-03-03", "source_class": "S3",
            "source_name": "UC Strategies",
            "url": "https://ucstrategies.com/news/openai-fired-an-employee-for-16k-in-insider-bets-77-others-still-trading/",
            "accessed_date": "2026-12-01", "extractor": "merge_adjudicator",
            "notes": "Opened in Step 3 from NPR-010.",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_raw", "status": "read", "grade_if_confirmed": "E5",
            "dedupe": "new_claim_existing_case", "discovery_phase": "step3_pending_read",
            "merge_note": "Resolves NPR-010 (GPT-5.2 employee profit figure)",
        },
        {
            "claim_id": "M-CL0008", "actor_case_id": "openai-browser-2025-10",
            "source_case_id": "openai-browser-2025-10", "origin_searcher": "merge_step3",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "cluster",
            "subject": "13 brand-new Polymarket wallets on ChatGPT browser launch",
            "claim_text": "Quotes Unusual Whales analysis of 77 suspected insider positions across 60 wallets on OpenAI markets since March 2023, highlighting clustering of 13 brand-new wallets ahead of ChatGPT browser releases.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "alleges", "verified": "true",
            "run_number": "v2_merge", "amount_claimed_usd": "309486", "n_accounts_claimed": "13",
            "event_date": "2025-10-21", "claim_date": "2026-03-03", "source_class": "S3",
            "source_name": "UC Strategies (citing Unusual Whales; $309,486 corroborated in Gizmodo B-CL0092)",
            "url": "https://ucstrategies.com/news/openai-fired-an-employee-for-16k-in-insider-bets-77-others-still-trading/",
            "accessed_date": "2026-12-01", "extractor": "merge_adjudicator",
            "notes": "Resolves NPR-010 on v1 openai-browser-2025-10.",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_raw", "status": "read", "grade_if_confirmed": "E5",
            "dedupe": "new_claim_existing_case", "discovery_phase": "step3_pending_read",
            "merge_note": "Resolves NPR-010",
        },
        {
            "claim_id": "M-CL0009", "actor_case_id": "ballon-dor-2026",
            "source_case_id": "ballon-dor-2026", "origin_searcher": "merge_step3",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "cluster",
            "subject": "12 October-created Polymarket Ballon d'Or accounts",
            "claim_text": "Reports France Football referred 12 suspicious Polymarket accounts ($264,000 wagered, ~$200,000 profit on exact top-5 Ballon d'Or order; two withdrawals 93 seconds apart) to police, and French MiCA-licensed provider Deblock reportedly identified one funder.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "alleges", "verified": "true",
            "run_number": "v2_merge", "amount_claimed_usd": "264000", "n_accounts_claimed": "12",
            "event_date": "2026-10-26", "claim_date": "2026-11-02", "source_class": "S3",
            "source_name": "Cryptoast",
            "url": "https://cryptoast.fr/polymarket-ballon-or-delit-initie-paris-suspects/",
            "accessed_date": "2026-12-01", "extractor": "merge_adjudicator",
            "notes": "Resolves A-CL0052 pending page read.",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_raw", "status": "read", "grade_if_confirmed": "E3",
            "dedupe": "new_claim_existing_case", "discovery_phase": "step3_pending_read",
            "merge_note": "Resolves NPR-014 / A-CL0052",
        },
        {
            "claim_id": "M-CL0010", "actor_case_id": "polymarket-uma-discord-disputes-2025-07",
            "source_case_id": "m-polymarket-uma-discord-disputes-2025-07", "origin_searcher": "merge_step3",
            "platform": "polymarket", "family": "oracle_resolution", "subject_type": "cluster",
            "subject": "Discord-coordinated Polymarket resolution-dispute bettors (aliases aenews, 50-Pence)",
            "claim_text": "Four market participants told DL News that high-volume bettors in an invite-only ~50-member Discord coordinated comments and UMA resolution disputes on ambiguous Polymarket contracts (including a $14M NATO Summit suit market); named pseudonymous traders denied coordination.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "alleges", "verified": "true",
            "run_number": "v2_merge", "amount_claimed_usd": "", "n_accounts_claimed": "50",
            "event_date": "2025-06-24", "claim_date": "2025-07-03", "source_class": "S3",
            "source_name": "DL News",
            "url": "https://dlnews.com/articles/people-culture/bettors-say-some-polymarket-prediction-outcomes-are-gamed/",
            "accessed_date": "2026-12-01", "extractor": "merge_adjudicator",
            "notes": "Resolves NPR-016 and screen_A R15 pending row; conduct_type=oracle_resolution (non-positive); right of reply included.",
            "right_of_reply": "denied_by_subjects", "claim_timing": "ex_post", "read_level": "page",
            "read_via": "curl_raw", "status": "read", "grade_if_confirmed": "E5",
            "dedupe": "new_case", "discovery_phase": "step3_pending_read",
            "merge_note": "Resolves NPR-016 and screen_A R15 pending row",
        },
        {
            "claim_id": "M-CL0011", "actor_case_id": "biden-pardons",
            "source_case_id": "b-cftc-foia-biden-pardons-2026-05", "origin_searcher": "merge_step3",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "cluster",
            "subject": "Polymarket Biden pardon contract traders",
            "claim_text": "WIRED primary FOIA report documents that in early May 2026 the CFTC Chairman approved a formal private investigation order granting subpoena and testimony powers into potential insider trading on Polymarket Biden pardon contracts.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "alleges", "verified": "true",
            "run_number": "v2_merge", "amount_claimed_usd": "300000", "n_accounts_claimed": "",
            "event_date": "2025-01-20", "claim_date": "2026-09-11", "source_class": "S3",
            "source_name": "WIRED",
            "url": "https://www.wired.com/story/polymarket-investigations-iran-biden-google-foia/",
            "accessed_date": "2026-12-01", "extractor": "merge_adjudicator",
            "notes": "WIRED FOIA article opened directly via curl (free-access FOIA article); underlying CFTC order PDF not hosted.",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_raw", "status": "pending_official_read", "grade_if_confirmed": "E3",
            "dedupe": "new_claim_existing_case", "discovery_phase": "step3_pending_read",
            "merge_note": "Primary WIRED FOIA article read in Step 2/3; E5 under R2 until CFTC order itself is read",
        },
        {
            "claim_id": "M-CL0012", "actor_case_id": "bubblemaps-military-cluster",
            "source_case_id": "b-cftc-foia-iran-contracts-2026-05", "origin_searcher": "merge_step3",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "cluster",
            "subject": "Polymarket Iran event-contract traders",
            "claim_text": "WIRED primary FOIA report documents that at the end of May 2026 the CFTC Chairman approved a second formal investigation order into Polymarket 'Iran event contracts,' two weeks after 60 Minutes reported a $2.4M linked cluster.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "alleges", "verified": "true",
            "run_number": "v2_merge", "amount_claimed_usd": "2400000", "n_accounts_claimed": "",
            "event_date": "2026-02-28", "claim_date": "2026-09-11", "source_class": "S3",
            "source_name": "WIRED",
            "url": "https://www.wired.com/story/polymarket-investigations-iran-biden-google-foia/",
            "accessed_date": "2026-12-01", "extractor": "merge_adjudicator",
            "notes": "WIRED FOIA article opened directly via curl; underlying CFTC order PDF not hosted.",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_raw", "status": "pending_official_read", "grade_if_confirmed": "E3",
            "dedupe": "new_claim_existing_case", "discovery_phase": "step3_pending_read",
            "merge_note": "Primary WIRED FOIA article read in Step 2/3; E5 under R2",
        },
        {
            "claim_id": "M-CL0013", "actor_case_id": "cftc-foia-google-yis-other-traders-2026-07",
            "source_case_id": "b-cftc-foia-google-yis-2026-07", "origin_searcher": "merge_step3",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "cluster",
            "subject": "additional Google 2025 Year in Search Polymarket traders",
            "claim_text": "WIRED primary FOIA report quotes CFTC Acting Enforcement Director email confirming a July 2026 formal investigation order into 'additional individuals who may have engaged in insider trading related to Google's 2025 Year in Search Ranking,' separate from the charged engineer and alongside a parallel SDNY probe.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "alleges", "verified": "true",
            "run_number": "v2_merge", "amount_claimed_usd": "", "n_accounts_claimed": "",
            "event_date": "2025-12-04", "claim_date": "2026-09-11", "source_class": "S3",
            "source_name": "WIRED",
            "url": "https://www.wired.com/story/polymarket-investigations-iran-biden-google-foia/",
            "accessed_date": "2026-12-01", "extractor": "merge_adjudicator",
            "notes": "WIRED FOIA article opened directly via curl; underlying CFTC order PDF not hosted.",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_raw", "status": "pending_official_read", "grade_if_confirmed": "E3",
            "dedupe": "new_case", "discovery_phase": "step3_pending_read",
            "merge_note": "Primary WIRED FOIA article read in Step 2/3; separates additional actors per R3",
        },
        # Step 2 pending page-read resolutions (2026-12-01, plain HTTP GET / curl_pdf)
        {
            "claim_id": "M-CL0014", "actor_case_id": "inca-thailand-cambodia-2025-07",
            "source_case_id": "b-inca-thailand-cambodia-2025-07", "origin_searcher": "merge_step2",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "address",
            "subject": "0xb9c3596aab8456e41d16823dfea9496b90a88763 (0x1guy)",
            "claim_text": "Inca Digital report s3.3 classifies Polymarket wallet 0xb9c3596aab8456e41d16823dfea9496b90a88763 (0x1guy) as a High-confidence insider on 'Thailand strikes Cambodia by Friday?' (July 24-25, 2025): created and traded same day (4h gap), single market, 0.4 entry price, $142,042 realized profit with zero losses.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "alleges", "verified": "true",
            "run_number": "v2_step2", "amount_claimed_usd": "142042", "n_accounts_claimed": "1",
            "event_date": "2025-07-24/2025-07-25", "claim_date": "2025-11", "source_class": "S4",
            "source_name": "Inca Digital (Insider Detection on Polymarket PDF)",
            "url": "https://app.beehiiv.com/downloads/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkltRmpPV0kzTUdVMExXWmhOekV0TkdGbE55MWlNalJpTFRnNE56RTJZak0yTVdVeFppST0iLCJleHAiOm51bGwsInB1ciI6ImRvd25sb2FkYWJsZS9kb3dubG9hZCJ9fQ--9c81407a59a35b49c8dd90b1c8b904a8b4a4f9c7a75ae1b8499c6143c33412e8",
            "accessed_date": "2026-12-01", "extractor": "working_agent_1",
            "notes": "Resolves NPR-036 / B-CL0067 via full 30-page PDF read; E5 under R2 (wallet, market, profit, 4h creation gap, no exact tx hashes or timestamps); ADJ-050 upgrades case to is_positive=true",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_pdf", "status": "read", "grade_if_confirmed": "E5",
            "dedupe": "new_case", "discovery_phase": "step2_pending_read",
            "merge_note": "Resolves NPR-036; upgrades inca-thailand-cambodia-2025-07 from snippet E6 to verified E5 positive",
        },
        {
            "claim_id": "M-CL0015", "actor_case_id": "inca-biden-dropout-2024-07",
            "source_case_id": "b-inca-biden-dropout-2024-07", "origin_searcher": "merge_step2",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "address",
            "subject": "0x4e720fa6944318e13691eab2ad02581bde391b0a (Sankotvpsycho)",
            "claim_text": "Inca Digital report s3.5 classifies Polymarket wallet 0x4e720fa6944318e13691eab2ad02581bde391b0a (Sankotvpsycho) as a High-confidence insider on 'Will Biden drop out on July 21?': wallet created a few hours before first/only meaningful position, entered at ~0.11 on resolution day, realized $39,420.05 profit.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "alleges", "verified": "true",
            "run_number": "v2_step2", "amount_claimed_usd": "39420.05", "n_accounts_claimed": "1",
            "event_date": "2024-07-21", "claim_date": "2025-11", "source_class": "S4",
            "source_name": "Inca Digital (Insider Detection on Polymarket PDF)",
            "url": "https://app.beehiiv.com/downloads/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkltRmpPV0kzTUdVMExXWmhOekV0TkdGbE55MWlNalJpTFRnNE56RTJZak0yTVdVeFppST0iLCJleHAiOm51bGwsInB1ciI6ImRvd25sb2FkYWJsZS9kb3dubG9hZCJ9fQ--9c81407a59a35b49c8dd90b1c8b904a8b4a4f9c7a75ae1b8499c6143c33412e8",
            "accessed_date": "2026-12-01", "extractor": "working_agent_1",
            "notes": "Resolves NPR-037 / B-CL0068 via full 30-page PDF read; E5 under R2; ADJ-051 upgrades case to is_positive=true",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_pdf", "status": "read", "grade_if_confirmed": "E5",
            "dedupe": "new_case", "discovery_phase": "step2_pending_read",
            "merge_note": "Resolves NPR-037; upgrades inca-biden-dropout-2024-07 from snippet E6 to verified E5 positive",
        },
        {
            "claim_id": "M-CL0016", "actor_case_id": "inca-dior-director-2025",
            "source_case_id": "b-inca-dior-director-2025", "origin_searcher": "merge_step2",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "address",
            "subject": "0x5bcaf7dd280df0fb5c4db4cfec54defa7e59e7a1 (Stossssssi)",
            "claim_text": "Inca Digital report s3.6 classifies Polymarket wallet 0x5bcaf7dd280df0fb5c4db4cfec54defa7e59e7a1 (Stossssssi) as a High-confidence insider on 'Jonathan Anderson joins Dior creative director before February?': traded only this market, entered 17h after wallet creation at 0.57 (18 days pre-resolution), realized $34,429.94 profit with zero losses.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "alleges", "verified": "true",
            "run_number": "v2_step2", "amount_claimed_usd": "34429.94", "n_accounts_claimed": "1",
            "event_date": "2025-01", "claim_date": "2025-11", "source_class": "S4",
            "source_name": "Inca Digital (Insider Detection on Polymarket PDF)",
            "url": "https://app.beehiiv.com/downloads/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkltRmpPV0kzTUdVMExXWmhOekV0TkdGbE55MWlNalJpTFRnNE56RTJZak0yTVdVeFppST0iLCJleHAiOm51bGwsInB1ciI6ImRvd25sb2FkYWJsZS9kb3dubG9hZCJ9fQ--9c81407a59a35b49c8dd90b1c8b904a8b4a4f9c7a75ae1b8499c6143c33412e8",
            "accessed_date": "2026-12-01", "extractor": "working_agent_1",
            "notes": "Resolves NPR-038 / B-CL0069 via full 30-page PDF read; E5 under R2; ADJ-052 upgrades case to is_positive=true",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_pdf", "status": "read", "grade_if_confirmed": "E5",
            "dedupe": "new_case", "discovery_phase": "step2_pending_read",
            "merge_note": "Resolves NPR-038; upgrades inca-dior-director-2025 from snippet E6 to verified E5 positive",
        },
        {
            "claim_id": "M-CL0017", "actor_case_id": "iran-strike-2025-06-0xc0a",
            "source_case_id": "a-iran-strike-2025-06-0xc0a", "origin_searcher": "merge_step2",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "address",
            "subject": "0xc0a005750061e6b5c5699c395a09fd238116ac10",
            "claim_text": "Inca Digital report s3.4 classifies full Polymarket wallet 0xc0a005750061e6b5c5699c395a09fd238116ac10 as a High-confidence insider on 'US military action against Iran before July?': earned $83,656.63 on that market and ~$229,820 total profit exclusively across US/Israel-Iran military strike markets with zero losses.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "alleges", "verified": "true",
            "run_number": "v2_step2", "amount_claimed_usd": "229820", "n_accounts_claimed": "1",
            "event_date": "2025-06-21", "claim_date": "2025-11", "source_class": "S4",
            "source_name": "Inca Digital (Insider Detection on Polymarket PDF)",
            "url": "https://app.beehiiv.com/downloads/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkltRmpPV0kzTUdVMExXWmhOekV0TkdGbE55MWlNalJpTFRnNE56RTJZak0yTVdVeFppST0iLCJleHAiOm51bGwsInB1ciI6ImRvd25sb2FkYWJsZS9kb3dubG9hZCJ9fQ--9c81407a59a35b49c8dd90b1c8b904a8b4a4f9c7a75ae1b8499c6143c33412e8",
            "accessed_date": "2026-12-01", "extractor": "working_agent_1",
            "notes": "Resolves ACDC prefix 0xc0a to full 40-hex Polygon address 0xc0a005750061e6b5c5699c395a09fd238116ac10; $229,820 total profit matches ACDC $229,810 within $10 rounding",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_pdf", "status": "read", "grade_if_confirmed": "E5",
            "dedupe": "new_claim_existing_case", "discovery_phase": "step2_pending_read",
            "merge_note": "Extracted from opened Inca PDF (NPR-036..038); resolves prefix 0xc0a to full 40-hex wallet",
        },
        {
            "claim_id": "M-CL0018", "actor_case_id": "openai-browser-2025-10",
            "source_case_id": "openai-browser-2025-10", "origin_searcher": "merge_step2",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "address",
            "subject": "0x7868856f93438c59a0b052161098a27768a65fc0 (tigerlionzebra)",
            "claim_text": "Inca Digital report s3.7 classifies Polymarket wallet 0x7868856f93438c59a0b052161098a27768a65fc0 (tigerlionzebra) as a High-confidence insider on 'OpenAI browser by October 31?': created 5h before entering at 0.39 avg price, realized $28,067 profit (92% of lifetime PnL; traded only 3 OpenAI markets).",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "alleges", "verified": "true",
            "run_number": "v2_step2", "amount_claimed_usd": "28067", "n_accounts_claimed": "1",
            "event_date": "2025-10-21", "claim_date": "2025-11", "source_class": "S4",
            "source_name": "Inca Digital (Insider Detection on Polymarket PDF)",
            "url": "https://app.beehiiv.com/downloads/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkltRmpPV0kzTUdVMExXWmhOekV0TkdGbE55MWlNalJpTFRnNE56RTJZak0yTVdVeFppST0iLCJleHAiOm51bGwsInB1ciI6ImRvd25sb2FkYWJsZS9kb3dubG9hZCJ9fQ--9c81407a59a35b49c8dd90b1c8b904a8b4a4f9c7a75ae1b8499c6143c33412e8",
            "accessed_date": "2026-12-01", "extractor": "working_agent_1",
            "notes": "Extracted from opened Inca PDF (NPR-036..038); adds first full 40-hex wallet to existing v1 case openai-browser-2025-10",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_pdf", "status": "read", "grade_if_confirmed": "E5",
            "dedupe": "new_claim_existing_case", "discovery_phase": "step2_pending_read",
            "merge_note": "Adds full 40-hex wallet tigerlionzebra to v1 openai-browser-2025-10",
        },
        {
            "claim_id": "M-CL0019", "actor_case_id": "israel-rising-lion-2025-06",
            "source_case_id": "israel-rising-lion-2025-06", "origin_searcher": "merge_step2",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "cluster",
            "subject": "5 High-confidence wallets on 'Israel military action against Iran by Friday?'",
            "claim_text": "Inca Digital report s3.1 names 5 High-confidence insider wallets on 'Israel military action against Iran by Friday?' (June 11-13, 2025): 9TungSahur ($36,790.56), PorcoRosso ($85,120.83), ricosuave666 ($128,736.79), DonkeyDonkey999 ($34,996.87), and truthlord ($52,329.69), totaling $337,974.74 realized profit.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "alleges", "verified": "true",
            "run_number": "v2_step2", "amount_claimed_usd": "337974.74", "n_accounts_claimed": "5",
            "event_date": "2025-06-13", "claim_date": "2025-11", "source_class": "S4",
            "source_name": "Inca Digital (Insider Detection on Polymarket PDF)",
            "url": "https://app.beehiiv.com/downloads/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkltRmpPV0kzTUdVMExXWmhOekV0TkdGbE55MWlNalJpTFRnNE56RTJZak0yTVdVeFppST0iLCJleHAiOm51bGwsInB1ciI6ImRvd25sb2FkYWJsZS9kb3dubG9hZCJ9fQ--9c81407a59a35b49c8dd90b1c8b904a8b4a4f9c7a75ae1b8499c6143c33412e8",
            "accessed_date": "2026-12-01", "extractor": "working_agent_1",
            "notes": "Primary Inca Digital PDF confirmation of the 5 wallets previously sourced via searadacunha repo",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_pdf", "status": "read", "grade_if_confirmed": "E5",
            "dedupe": "new_claim_existing_case", "discovery_phase": "step2_pending_read",
            "merge_note": "Primary PDF confirmation for israel-rising-lion-2025-06",
        },
        {
            "claim_id": "M-CL0020", "actor_case_id": "us-iran-ceasefire-2026-04-07",
            "source_case_id": "tariff-decisions-2026", "origin_searcher": "merge_step2",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "market",
            "subject": "April 5-8, 2026 Polymarket Iran war and ceasefire markets",
            "claim_text": "Fortune/AP article (April 23, 2026) cites Dune data showing 413 million bets risking over $100 million on Iran war and ceasefire markets from April 5-8, 2026 amid presidential social-media posts and notes bipartisan insider-trading criticism without naming specific alleged insider traders.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "context", "verified": "true",
            "run_number": "v2_step2", "amount_claimed_usd": "100000000", "n_accounts_claimed": "",
            "event_date": "2026-04-07", "claim_date": "2026-04-23", "source_class": "S3",
            "source_name": "Fortune / Associated Press",
            "url": "https://fortune.com/2026/04/23/413-million-bets-with-over-100-million-at-stake-the-latest-polymarket-insider-trading-trump-controversy/",
            "accessed_date": "2026-12-01", "extractor": "working_agent_1",
            "notes": "Resolves NPR-052 / B-CL0110; full read shows article covers April 5-8 Iran war/ceasefire volume, not tariff decisions (contradiction M-CX003 logged)",
            "claim_timing": "ex_post", "read_level": "page",
            "read_via": "curl_raw", "status": "read", "grade_if_confirmed": "E5",
            "dedupe": "new_claim_existing_case", "discovery_phase": "step2_pending_read",
            "merge_note": "Resolves NPR-052; corrects B-CL0110 snippet mis-linkage to tariff-decisions-2026",
        },
        {
            "claim_id": "M-CL0021", "actor_case_id": "arbitrum-airdrop-2023",
            "source_case_id": "arbitrum-airdrop-2023", "origin_searcher": "merge_step2",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "cluster",
            "subject": "4 High-confidence wallets on 'Arbitrum airdrop by March 31st?'",
            "claim_text": "Inca Digital report s3.2 classifies 4 wallets (ralphie ralphe $98,345.65, ggggg321 $76,148.26, 248u821 $71,519.73, Clive $70,319.19; total $316,332.83) as High-confidence insiders on 'Arbitrum airdrop by March 31st?' (March 2023): each traded within ~4h of wallet creation, 100% PnL from this single market, zero losses.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "alleges", "verified": "true",
            "run_number": "v2_step2", "amount_claimed_usd": "316332.83", "n_accounts_claimed": "4",
            "event_date": "2023-03-16", "claim_date": "2025-11", "source_class": "S4",
            "source_name": "Inca Digital (Insider Detection on Polymarket PDF)",
            "url": "https://app.beehiiv.com/downloads/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkltRmpPV0kzTUdVMExXWmhOekV0TkdGbE55MWlNalJpTFRnNE56RTJZak0yTVdVeFppST0iLCJleHAiOm51bGwsInB1ciI6ImRvd25sb2FkYWJsZS9kb3dubG9hZCJ9fQ--9c81407a59a35b49c8dd90b1c8b904a8b4a4f9c7a75ae1b8499c6143c33412e8",
            "accessed_date": "2026-12-01", "extractor": "working_agent_1",
            "notes": "Extracted from opened Inca PDF (NPR-036..038); enriches existing v1 case arbitrum-airdrop-2023 with 4 full 40-hex wallets",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_pdf", "status": "read", "grade_if_confirmed": "E5",
            "dedupe": "new_claim_existing_case", "discovery_phase": "step2_pending_read",
            "merge_note": "Extracted from opened Inca PDF; enriches v1 arbitrum-airdrop-2023 with 4 full wallets (not a matrix-sweep row)",
        },
        {
            "claim_id": "M-CL0022", "actor_case_id": "iran-strike-2025-06-bobo6667",
            "source_case_id": "m-iran-strike-2025-06-bobo6667", "origin_searcher": "merge_step2",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "address",
            "subject": "0xf60c363aa876992518ad3ce96756f6c19ae985c0 (Bobo6667)",
            "claim_text": "Inca Digital report s3.4 classifies Polymarket wallet 0xf60c363aa876992518ad3ce96756f6c19ae985c0 (Bobo6667) as a High-confidence insider on 'US military action against Iran before July?': earned $36,604.36 on that market and $72,952 total exclusively on Iran strike markets, entering ~10 days pre-resolution at 0.44-0.50 with effectively zero losses.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "alleges", "verified": "true",
            "run_number": "v2_step2", "amount_claimed_usd": "72952", "n_accounts_claimed": "1",
            "event_date": "2025-06-21", "claim_date": "2025-11", "source_class": "S4",
            "source_name": "Inca Digital (Insider Detection on Polymarket PDF)",
            "url": "https://app.beehiiv.com/downloads/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkltRmpPV0kzTUdVMExXWmhOekV0TkdGbE55MWlNalJpTFRnNE56RTJZak0yTVdVeFppST0iLCJleHAiOm51bGwsInB1ciI6ImRvd25sb2FkYWJsZS9kb3dubG9hZCJ9fQ--9c81407a59a35b49c8dd90b1c8b904a8b4a4f9c7a75ae1b8499c6143c33412e8",
            "accessed_date": "2026-12-01", "extractor": "working_agent_1",
            "notes": "Extracted from opened Inca PDF (NPR-036..038); split from v1 us-iran-strike-2025-06 alongside 0xc0a",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_pdf", "status": "read", "grade_if_confirmed": "E5",
            "dedupe": "new_case", "discovery_phase": "step2_pending_read",
            "merge_note": "Extracted from opened Inca PDF (not a matrix-sweep row)",
        },
        {
            "claim_id": "M-CL0023", "actor_case_id": "inca-us-iran-strike-saturday-2025-06",
            "source_case_id": "m-inca-us-iran-strike-saturday-2025-06", "origin_searcher": "merge_step2",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "cluster",
            "subject": "4 Medium-confidence wallets on 'US military action against Iran by Saturday?'",
            "claim_text": "Inca Digital report s3.9 classifies 4 wallets (Kingyossi $80,222.68, Lol123555 $40,824.18, Metalfaced $34,691.15, 0x146d2e94... $34,694.13; total $190,432.14) as Medium-confidence insiders on 'US military action against Iran by Saturday?' (June 19-21, 2025), entering at 0.1-0.4 days before resolution.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "alleges", "verified": "true",
            "run_number": "v2_step2", "amount_claimed_usd": "190432.14", "n_accounts_claimed": "4",
            "event_date": "2025-06-21", "claim_date": "2025-11", "source_class": "S4",
            "source_name": "Inca Digital (Insider Detection on Polymarket PDF)",
            "url": "https://app.beehiiv.com/downloads/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkltRmpPV0kzTUdVMExXWmhOekV0TkdGbE55MWlNalJpTFRnNE56RTJZak0yTVdVeFppST0iLCJleHAiOm51bGwsInB1ciI6ImRvd25sb2FkYWJsZS9kb3dubG9hZCJ9fQ--9c81407a59a35b49c8dd90b1c8b904a8b4a4f9c7a75ae1b8499c6143c33412e8",
            "accessed_date": "2026-12-01", "extractor": "working_agent_1",
            "notes": "Extracted from opened Inca PDF (NPR-036..038); Kingyossi (0xfe6e...) also appears in v1 us-iran-ceasefire-2026-04-07",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_pdf", "status": "read", "grade_if_confirmed": "E5",
            "dedupe": "new_case", "discovery_phase": "step2_pending_read",
            "merge_note": "Extracted from opened Inca PDF (not a matrix-sweep row)",
        },
        {
            "claim_id": "M-CL0024", "actor_case_id": "inca-lord-miles-fast-2025",
            "source_case_id": "m-inca-lord-miles-fast-2025", "origin_searcher": "merge_step2",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "cluster",
            "subject": "4 wallets on 'Lord Miles completes 40-day water fast in the desert?'",
            "claim_text": "Inca Digital report s3.8 classifies 4 wallets (MONEYMONEYPLS $60,564.04 High, kroko7 $37,329.02 High, cantswim $36,023.84 High, WagerWOLF99 $42,833.92 Medium; total $176,750.82) as insiders on 'Lord Miles completes 40-day water fast in the desert?' (2025), deriving 99-100% of lifetime PnL from this single market.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "alleges", "verified": "true",
            "run_number": "v2_step2", "amount_claimed_usd": "176750.82", "n_accounts_claimed": "4",
            "event_date": "2025-09", "claim_date": "2025-11", "source_class": "S4",
            "source_name": "Inca Digital (Insider Detection on Polymarket PDF)",
            "url": "https://app.beehiiv.com/downloads/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkltRmpPV0kzTUdVMExXWmhOekV0TkdGbE55MWlNalJpTFRnNE56RTJZak0yTVdVeFppST0iLCJleHAiOm51bGwsInB1ciI6ImRvd25sb2FkYWJsZS9kb3dubG9hZCJ9fQ--9c81407a59a35b49c8dd90b1c8b904a8b4a4f9c7a75ae1b8499c6143c33412e8",
            "accessed_date": "2026-12-01", "extractor": "working_agent_1",
            "notes": "Extracted from opened Inca PDF (NPR-036..038)",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_pdf", "status": "read", "grade_if_confirmed": "E5",
            "dedupe": "new_case", "discovery_phase": "step2_pending_read",
            "merge_note": "Extracted from opened Inca PDF (not a matrix-sweep row)",
        },
        {
            "claim_id": "M-CL0025", "actor_case_id": "inca-hbo-satoshi-2024",
            "source_case_id": "m-inca-hbo-satoshi-2024", "origin_searcher": "merge_step2",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "address",
            "subject": "0x166a5ffcf823ff7c26588c59ae25ba015f3ba007 (weareallsatoshi)",
            "claim_text": "Inca Digital report s3.10 classifies Polymarket wallet 0x166a5ffcf823ff7c26588c59ae25ba015f3ba007 (weareallsatoshi) as a Medium-confidence insider on 'Will the HBO documentary identify someone else as Satoshi?' (Oct 2024): entered 4h after wallet creation at 0.54 on 'other', realized $34,429.94 with zero losses.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "alleges", "verified": "true",
            "run_number": "v2_step2", "amount_claimed_usd": "34429.94", "n_accounts_claimed": "1",
            "event_date": "2024-10-08", "claim_date": "2025-11", "source_class": "S4",
            "source_name": "Inca Digital (Insider Detection on Polymarket PDF)",
            "url": "https://app.beehiiv.com/downloads/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkltRmpPV0kzTUdVMExXWmhOekV0TkdGbE55MWlNalJpTFRnNE56RTJZak0yTVdVeFppST0iLCJleHAiOm51bGwsInB1ciI6ImRvd25sb2FkYWJsZS9kb3dubG9hZCJ9fQ--9c81407a59a35b49c8dd90b1c8b904a8b4a4f9c7a75ae1b8499c6143c33412e8",
            "accessed_date": "2026-12-01", "extractor": "working_agent_1",
            "notes": "Extracted from opened Inca PDF (NPR-036..038); note Inca text acknowledges 'other' also leaves room for a speculative guess; identical $34,429.94 figure to s3.6 Stossssssi noted as possible PDF typo",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_pdf", "status": "read", "grade_if_confirmed": "E5",
            "dedupe": "new_case", "discovery_phase": "step2_pending_read",
            "merge_note": "Extracted from opened Inca PDF (not a matrix-sweep row)",
        },
        {
            "claim_id": "M-CL0026", "actor_case_id": "inca-israel-nuclear-2024",
            "source_case_id": "m-inca-israel-nuclear-2024", "origin_searcher": "merge_step2",
            "platform": "polymarket", "family": "informed_trading", "subject_type": "address",
            "subject": "0x04cb7aaa5aaf1c0592e831bcca9ed592bf9bc26f (SweetNovember)",
            "claim_text": "Inca Digital report s3.11 classifies Polymarket wallet 0x04cb7aaa5aaf1c0592e831bcca9ed592bf9bc26f (SweetNovember) as a Medium-confidence insider on 'Israel strike on Iranian nuclear facility in 2024?': single market, entered 6h after market launch in early Oct 2024 at 0.35, realized $31,438.32 profit with no meaningful losses.",
            "evidence_grade": "E5", "adjudicated_grade": "E5", "stance": "alleges", "verified": "true",
            "run_number": "v2_step2", "amount_claimed_usd": "31438.32", "n_accounts_claimed": "1",
            "event_date": "2024-11", "claim_date": "2025-11", "source_class": "S4",
            "source_name": "Inca Digital (Insider Detection on Polymarket PDF)",
            "url": "https://app.beehiiv.com/downloads/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkltRmpPV0kzTUdVMExXWmhOekV0TkdGbE55MWlNalJpTFRnNE56RTJZak0yTVdVeFppST0iLCJleHAiOm51bGwsInB1ciI6ImRvd25sb2FkYWJsZS9kb3dubG9hZCJ9fQ--9c81407a59a35b49c8dd90b1c8b904a8b4a4f9c7a75ae1b8499c6143c33412e8",
            "accessed_date": "2026-12-01", "extractor": "working_agent_1",
            "notes": "Extracted from opened Inca PDF (NPR-036..038)",
            "claim_timing": "ex_post", "alleged_side_won": "True", "read_level": "page",
            "read_via": "curl_pdf", "status": "read", "grade_if_confirmed": "E5",
            "dedupe": "new_case", "discovery_phase": "step2_pending_read",
            "merge_note": "Extracted from opened Inca PDF (not a matrix-sweep row)",
        },
    ]

    for sc in step3_claims:
        row = {k: sc.get(k, "") for k in claim_cols}
        merged_claims.append(row)

    with (MERGED_DIR / "claims.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=claim_cols)
        w.writeheader()
        w.writerows(merged_claims)

    # ------------------------------------------------------------------
    # 2. WALLETS (deduped, nothing checked on chain)
    # ------------------------------------------------------------------
    v1_wallet_map: dict[str, set[str]] = defaultdict(set)
    for vw in v1_wallets:
        addr = vw["wallet"].strip().lower()
        if addr:
            v1_wallet_map[addr].add(vw["case_id"])

    def check_v1_match(addr: str, is_full: bool) -> str:
        al = addr.lower()
        if is_full:
            if al in v1_wallet_map:
                return "exact:" + ";".join(sorted(v1_wallet_map[al]))
            return "false"
        # prefix or masked
        if "*" in al:
            p_start = al.split("*")[0]
            p_end = al.split("*")[-1]
            hits = [cid for a, cids in v1_wallet_map.items() if a.startswith(p_start) and a.endswith(p_end) for cid in cids]
        elif "..." in al:
            p_start, p_end = al.split("...", 1)
            hits = [cid for a, cids in v1_wallet_map.items() if a.startswith(p_start) and a.endswith(p_end) for cid in cids]
        else:
            hits = [cid for a, cids in v1_wallet_map.items() if a.startswith(al) for cid in cids]
        if hits:
            return f"prefix:{len(set(hits))}"
        return "false"

    STEP3_WALLETS = [
        {
            "wallet": "0xe9bcfe9e39e9e14b01920738009f050f8c229ec0",
            "full_or_prefix": "full",
            "actor_case_id": "eurovision-2027-host-city-0xe9bc",
            "url": "https://github.com/ESCFent/InsiderTradingTracker",
            "read_via": "git_clone",
            "wallet_role": "trader_proxy",
            "handle": "",
            "market_slug": "eurovision-2027-host-city",
            "condition_id": "0xb0f15a2e601a224e803babc18f2cb93442921dc45930ec0ecef32e48d8cac352;0x0cfaa8fabad4d452be63950f47b07339ce192820df5d64569496fb91eb55b502",
            "source_searcher": "merge_step3",
            "notes": "Tracked user address in ESCFent/InsiderTradingTracker script.js (real-name handle omitted per PROTOCOL_v2)",
        },
        {
            "wallet": "0x31a56e9e690c621ed21de08cb559e9524cdb8ed9",
            "full_or_prefix": "full",
            "actor_case_id": "maduro-2026-01",
            "url": "https://github.com/x-pertknight/polymarket-vandyke-receipts",
            "read_via": "git_clone",
            "wallet_role": "trader_proxy",
            "handle": "Burdensome-Mix",
            "market_slug": "maduro-out-by-january-31-2026-318",
            "condition_id": "",
            "source_searcher": "merge_step3",
            "notes": "Reconciled to 15 trade txs and 2 redemptions in x-pertknight on-chain receipts repository",
        },
        # Step 2 full 40-hex wallets extracted directly from opened Inca Digital PDF (NPR-036..038, curl_pdf)
        *[
            {
                "wallet": w_addr,
                "full_or_prefix": "full",
                "actor_case_id": w_ac,
                "url": "https://app.beehiiv.com/downloads/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkltRmpPV0kzTUdVMExXWmhOekV0TkdGbE55MWlNalJpTFRnNE56RTJZak0yTVdVeFppST0iLCJleHAiOm51bGwsInB1ciI6ImRvd25sb2FkYWJsZS9kb3dubG9hZCJ9fQ--9c81407a59a35b49c8dd90b1c8b904a8b4a4f9c7a75ae1b8499c6143c33412e8",
                "read_via": "curl_pdf",
                "wallet_role": "trader_proxy",
                "handle": w_handle,
                "market_slug": w_mkt,
                "condition_id": "",
                "source_searcher": "merge_step2",
                "notes": w_note,
            }
            for w_addr, w_ac, w_handle, w_mkt, w_note in [
                ("0xb9c3596aab8456e41d16823dfea9496b90a88763", "inca-thailand-cambodia-2025-07", "0x1guy", "thailand-strikes-cambodia-by-friday", "Inca Digital PDF s3.3 High confidence; $142,042 realized profit; 4h wallet-to-trade gap"),
                ("0x4e720fa6944318e13691eab2ad02581bde391b0a", "inca-biden-dropout-2024-07", "Sankotvpsycho", "will-biden-drop-out-on-july-21", "Inca Digital PDF s3.5 High confidence; $39,420.05 realized profit; ~0.11 entry on resolution day"),
                ("0x5bcaf7dd280df0fb5c4db4cfec54defa7e59e7a1", "inca-dior-director-2025", "Stossssssi", "jonathan-anderson-joins-dior-creative-director-before-february", "Inca Digital PDF s3.6 High confidence; $34,429.94 realized profit; 17h wallet-to-trade gap"),
                ("0xc0a005750061e6b5c5699c395a09fd238116ac10", "iran-strike-2025-06-0xc0a", "0xc0a005750061e6b5c5699c395a09fd238116ac10", "us-military-action-against-iran-before-july", "Inca Digital PDF s3.4 High confidence; resolves ACDC prefix 0xc0a to full 40-hex; $83,656.63 market / ~$229,820 total profit"),
                ("0xf60c363aa876992518ad3ce96756f6c19ae985c0", "iran-strike-2025-06-bobo6667", "Bobo6667", "us-military-action-against-iran-before-july", "Inca Digital PDF s3.4 High confidence; $36,604.36 market / $72,952 total profit"),
                ("0x7868856f93438c59a0b052161098a27768a65fc0", "openai-browser-2025-10", "tigerlionzebra", "openai-browser-by-october-31", "Inca Digital PDF s3.7 High confidence; $28,067 realized profit; 5h wallet-to-trade gap"),
                ("0x89f756113e5fc5eda3d2d480e960f71bff71caa9", "arbitrum-airdrop-2023", "ralphie ralphe", "arbitrum-airdrop-by-march-31st", "Inca Digital PDF s3.2 High confidence; $98,345.65 realized profit; ~4h wallet-to-trade gap"),
                ("0x21f81c4afc60ef0f09f5434f4277488080481a31", "arbitrum-airdrop-2023", "ggggg321", "arbitrum-airdrop-by-march-31st", "Inca Digital PDF s3.2 High confidence; $76,148.26 realized profit; ~4h wallet-to-trade gap"),
                ("0xb31e1a83202546b296ef6688092eb996e07ad8d9", "arbitrum-airdrop-2023", "248u821", "arbitrum-airdrop-by-march-31st", "Inca Digital PDF s3.2 High confidence; $71,519.73 realized profit; ~4h wallet-to-trade gap"),
                ("0x654ef47ae85b29ad48320e03d78aba3ec873d977", "arbitrum-airdrop-2023", "Clive", "arbitrum-airdrop-by-march-31st", "Inca Digital PDF s3.2 High confidence; $70,319.19 realized profit; ~4h wallet-to-trade gap"),
                ("0x3de18b0d551ed1d455b5724494eff3c73070563f", "inca-lord-miles-fast-2025", "MONEYMONEYPLS", "lord-miles-completes-40-day-water-fast-in-the-desert", "Inca Digital PDF s3.8 High confidence; $60,564.04 realized profit"),
                ("0x5ffc2251a9294f81bc5347680e62fe822b47f487", "inca-lord-miles-fast-2025", "kroko7", "lord-miles-completes-40-day-water-fast-in-the-desert", "Inca Digital PDF s3.8 High confidence; $37,329.02 realized profit"),
                ("0xceb129f8159375f9076c427921a03c5d6786089e", "inca-lord-miles-fast-2025", "cantswim", "lord-miles-completes-40-day-water-fast-in-the-desert", "Inca Digital PDF s3.8 High confidence; $36,023.84 realized profit"),
                ("0x5b942e310d2f96a630cfb9318f15990875a062cf", "inca-lord-miles-fast-2025", "WagerWOLF99", "lord-miles-completes-40-day-water-fast-in-the-desert", "Inca Digital PDF s3.8 Medium confidence; $42,833.92 realized profit"),
                ("0xfe6eee00d36717359578ddb4d6e091d56bc9074e", "inca-us-iran-strike-saturday-2025-06", "Kingyossi", "us-military-action-against-iran-by-saturday", "Inca Digital PDF s3.9 Medium confidence; $80,222.68 realized profit (also in v1 us-iran-ceasefire-2026-04-07)"),
                ("0x53af93e7fb9a9d731821848ba19e7a0cbedf629f", "inca-us-iran-strike-saturday-2025-06", "Lol123555", "us-military-action-against-iran-by-saturday", "Inca Digital PDF s3.9 Medium confidence; $40,824.18 realized profit"),
                ("0xd7ecbb3d87032c4901f42b4836a9f5f6fa58f444", "inca-us-iran-strike-saturday-2025-06", "Metalfaced", "us-military-action-against-iran-by-saturday", "Inca Digital PDF s3.9 Medium confidence; $34,691.15 realized profit"),
                ("0x146d2e945e427d219ab4f1d779d77ff5b3409307", "inca-us-iran-strike-saturday-2025-06", "0x146d2E945e427d219aB4f1d779D77Ff5B3409307-1750251652381", "us-military-action-against-iran-by-saturday", "Inca Digital PDF s3.9 Medium confidence; $34,694.13 realized profit"),
                ("0x166a5ffcf823ff7c26588c59ae25ba015f3ba007", "inca-hbo-satoshi-2024", "weareallsatoshi", "will-the-hbo-documentary-identify-someone-else-as-satoshi", "Inca Digital PDF s3.10 Medium confidence; $34,429.94 realized profit"),
                ("0x04cb7aaa5aaf1c0592e831bcca9ed592bf9bc26f", "inca-israel-nuclear-2024", "SweetNovember", "israel-strike-on-iranian-nuclear-facility-in-2024", "Inca Digital PDF s3.11 Medium confidence; $31,438.32 realized profit"),
            ]
        ],
    ]

    raw_wallet_entries: list[dict[str, str]] = []
    # Step 3 cloned-repo wallets are inserted first so that, when Searcher A's follow-up pass 1
    # (41f077a) re-lists the same (wallet, actor_case_id), the Step 3 row (with both Eurovision
    # condition ids) stays primary and A is merged into source_searcher.
    raw_wallet_entries.extend(STEP3_WALLETS)
    for wa in wallets_a:
        cks = [x.strip() for x in wa["case_key"].split(";") if x.strip()]
        ac_ids = list(dict.fromkeys(match_lookup.get(("A", ck), ck) for ck in cks))
        is_full = wa["address_valid_40hex"].lower() == "true"
        addr = wa["wallet"].strip().lower() if is_full else wa["wallet"].strip()
        role = "funding_or_exit" if any(k in wa["notes"].lower() for k in ["funding wallet", "routing/funding", "hub key"]) else "trader_proxy"
        # PROTOCOL_v2 12.3: one row per (wallet, actor_case_id); a source row linking k cases -> k rows
        for ac_one in ac_ids:
            raw_wallet_entries.append({
                "wallet": addr,
                "full_or_prefix": "full" if is_full else "prefix",
                "actor_case_id": ac_one,
                "url": wa["source_url"].strip(),
                "read_via": normalize_read_via(wa["address_read_via"]),
                "wallet_role": role,
                "handle": wa["handle"].strip(),
                "market_slug": wa["market_slug"].strip(),
                "condition_id": wa["condition_id"].strip(),
                "source_searcher": "A",
                "notes": wa["notes"].strip(),
            })

    for wb in wallets_b:
        ck = wb["case_key"].strip()
        ac_id = match_lookup.get(("B", ck), ck)
        is_full = wb["address_valid_40hex"].lower() == "true"
        addr = wb["wallet"].strip().lower() if is_full else wb["wallet"].strip()
        # Map NB-2 addresses specifically to nobel-2025-group-abc per R3 split
        if addr in {
            "0x5a8e6f7f4ef52b1c1e29969c85d2f523e7c3f55f",
            "0x870f371bf3affc9c6f100288887399e8e66ce372",
            "0x8f7a4b414417911e7e9bd738399874792cdbdb40",
            "0x36626bd83accd8c1e0b9268a9db98a2233fc8c55",
        }:
            ac_id = "nobel-2025-group-abc"
        role = "funding_or_exit" if any(k in wb["notes"].lower() for k in ["deposit address", "owner eoa", "hub eoa"]) else "trader_proxy"
        raw_wallet_entries.append({
            "wallet": addr,
            "full_or_prefix": "full" if is_full else "prefix",
            "actor_case_id": ac_id,
            "url": wb["source_url"].strip(),
            "read_via": normalize_read_via(wb["address_read_via"]),
            "wallet_role": role,
            "handle": wb["handle"].strip(),
            "market_slug": wb["market_slug"].strip(),
            "condition_id": wb["condition_id"].strip(),
            "source_searcher": "B",
            "notes": wb["notes"].strip(),
        })


    # Deduplicate by exact (wallet string, actor_case_id) pair (PROTOCOL_v2 12.3)
    dedup_wallets: dict[tuple[str, str], dict[str, str]] = {}
    read_priority = {"git_clone": 1, "curl_pdf": 2, "curl_raw": 3, "curl": 4, "curl_pdf_page_images": 5, "snippet": 9}
    for w in raw_wallet_entries:
        assert ";" not in w["actor_case_id"], w  # PROTOCOL_v2 12.3
        key = (w["wallet"], w["actor_case_id"])
        if key not in dedup_wallets:
            w_copy = dict(w)
            w_copy["v1_match"] = check_v1_match(w["wallet"], w["full_or_prefix"] == "full")
            dedup_wallets[key] = w_copy
        else:
            cur = dedup_wallets[key]
            # Merge actor_case_id, source_searcher, handle, condition_id, prefer strongest read_via/specific URL
            ss_list = list(dict.fromkeys(cur["source_searcher"].split(";") + [w["source_searcher"]]))
            cur["source_searcher"] = ";".join(ss_list)
            if not cur["handle"] and w["handle"]:
                cur["handle"] = w["handle"]
            if not cur["condition_id"] and w["condition_id"]:
                cur["condition_id"] = w["condition_id"]
            if read_priority.get(w["read_via"], 8) < read_priority.get(cur["read_via"], 8):
                cur["read_via"] = w["read_via"]
                cur["url"] = w["url"]

    wallet_cols = [
        "wallet", "full_or_prefix", "actor_case_id", "v1_match", "url",
        "read_via", "wallet_role", "handle", "market_slug", "condition_id",
        "source_searcher", "notes",
    ]
    wallet_rows = sorted(dedup_wallets.values(), key=lambda x: (x["actor_case_id"], x["full_or_prefix"], x["wallet"]))
    with (MERGED_DIR / "wallets.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=wallet_cols)
        w.writeheader()
        w.writerows(wallet_rows)

    # ------------------------------------------------------------------
    # 3. ACTOR_CASES (66 actor_cases: 63 from A/B sweeps + 3 from Step 3)
    # ------------------------------------------------------------------
    # Index claims and wallets per actor_case_id
    claims_by_ac: dict[str, list[dict[str, str]]] = defaultdict(list)
    for cl in merged_claims:
        if cl["actor_case_id"] and not cl["claim_id"] in MERGE_DUPLICATES:  # 12.1(3)
            claims_by_ac[cl["actor_case_id"]].append(cl)

    wallets_by_ac: dict[str, list[dict[str, str]]] = defaultdict(list)
    for wr in wallet_rows:
        for ac in wr["actor_case_id"].split(";"):
            if ac:
                wallets_by_ac[ac].append(wr)

    v1_wallet_counts = Counter(vw["case_id"] for vw in v1_wallets)

    # Map source sweep presence (strictly matrix sweep rows, excluding B's Phase 2 'extra' and Merge Step 3)
    sweep_a_set: set[str] = set()
    sweep_b_set: set[str] = set()
    any_a_set: set[str] = set()
    any_b_set: set[str] = set()
    for m in merge_match:
        if m["disposition"] != "mapped":
            continue
        ac = m["actor_case_id"]
        if m["searcher"] == "A":
            any_a_set.add(ac)
            if m["source_case_id"] not in A_FOLLOWUP_CASES:  # PROTOCOL_v2 12.1(4)
                sweep_a_set.add(ac)
        elif m["searcher"] == "B":
            any_b_set.add(ac)
            b_row = cases_b[m["source_case_id"]]
            if b_row["discovery_phase"] == "matrix":
                sweep_b_set.add(ac)

    # Explicit metadata catalog for all 66 actor_cases (verified against R1-R5 and adjudication.csv)
    # Fields: (title, n_actors, venue, venue_tier, event_type, info_type, conduct_type, charge_basis,
    #          source_family, primary_org, detected_by, dedupe_v1, v1_case_id, event_date, amount_usd, amount_type, enf_ids, notes)
    SPECS: dict[str, tuple] = {
        "kalshi-mrbeast-2025": (
            "YouTube channel video contracts: Source Agency visual-effects editor", 1,
            "kalshi", "regulated_event_contract", "entertainment", "corporate_product_content",
            "insider_mnpi", "Kalshi Rule 5.17(y) (Trading on Material Non-Public Information); Rule 3.6(a)",
            "exchange_disciplinary", "Kalshi Exchange", "platform_surveillance",
            "existing_v1_actor_case", "kalshi-mrbeast-2025", "2025-08/2025-09", "5397.58", "profit",
            "KDA-2026-0001;CFTC-9185-26;FOIA-26-00129", "Total sanction $20,397.58 ($5,397.58 disgorgement + $15,000 fine); employer fired editor"
        ),
        "kalshi-kda-2026-0002": (
            "2026 California gubernatorial candidate trading own candidacy (KDA-2026-0002)", 1,
            "kalshi", "regulated_event_contract", "political_election", "own_planned_action",
            "outcome_control", "Kalshi Rule 5.17(z) (decision maker or influence on outcome)",
            "exchange_disciplinary", "Kalshi Exchange", "self_disclosure",
            "v1_split_actor_case", "kalshi-candidate-own-race", "2025-05-24", "2246.36", "penalty",
            "KDA-2026-0002;CFTC-9185-26", "Disgorgement $246.36 + $2,000 fine; 5-year suspension"
        ),
        "kalshi-ke-2026-0003": (
            "2026 Virginia Democratic Senate candidate trading own candidacy (KE-2026-0003)", 1,
            "kalshi", "regulated_event_contract", "political_election", "own_planned_action",
            "outcome_control", "Kalshi Rule 5.17(z) (decision maker or influence on outcome)",
            "exchange_disciplinary", "Kalshi Exchange", "platform_surveillance",
            "v1_split_actor_case", "kalshi-candidate-own-race", "2025-11-13/2026-01-27", "6229.30", "penalty",
            "KE-2026-0003", "10 orders Nov 13-14, 2025 and 2 trades Jan 27, 2026; 5-year suspension"
        ),
        "kalshi-kda-2026-0004": (
            "TX-21 Republican primary candidate trading own candidacy (KDA-2026-0004)", 1,
            "kalshi", "regulated_event_contract", "political_election", "own_planned_action",
            "outcome_control", "Kalshi Rule 5.17(z) (decision maker or influence on outcome)",
            "exchange_disciplinary", "Kalshi Exchange", "platform_surveillance",
            "v1_split_actor_case", "kalshi-candidate-own-race", "", "784.20", "penalty",
            "KDA-2026-0004", "Stake <$100; panel approved 2026-04-10; 5-year suspension"
        ),
        "kalshi-kda-2026-0005": (
            "MN-02 Republican primary candidate trading own candidacy (KDA-2026-0005)", 1,
            "kalshi", "regulated_event_contract", "political_election", "own_planned_action",
            "outcome_control", "Kalshi Rule 5.17(z) (decision maker or influence on outcome)",
            "exchange_disciplinary", "Kalshi Exchange", "platform_surveillance",
            "v1_split_actor_case", "kalshi-candidate-own-race", "", "539.85", "penalty",
            "KDA-2026-0005", "Stake <$100; panel approved 2026-04-10; 5-year suspension"
        ),
        "kalshi-kda-2026-0007": (
            "2026 Maine gubernatorial candidate trading own candidacy (KDA-2026-0007)", 1,
            "kalshi", "regulated_event_contract", "political_election", "own_planned_action",
            "outcome_control", "Kalshi Rule 5.17(z) (decision maker or influence on outcome)",
            "exchange_disciplinary", "Kalshi Exchange", "platform_surveillance",
            "v1_split_actor_case", "kalshi-candidate-own-race", "", "5434.30", "penalty",
            "KDA-2026-0007", "Stake <$1,000; effective 2026-08-28; 3-year suspension"
        ),
        "kalshi-kda-2026-0008": (
            "Second 2026 California gubernatorial candidate trading own candidacy (KDA-2026-0008)", 1,
            "kalshi", "regulated_event_contract", "political_election", "own_planned_action",
            "outcome_control", "Kalshi Rule 5.17(z) (decision maker or influence on outcome)",
            "exchange_disciplinary", "Kalshi Exchange", "platform_surveillance",
            "v1_split_actor_case", "kalshi-candidate-own-race", "", "31770", "penalty",
            "KDA-2026-0008", "Stake ~$10,000; effective 2026-08-28; 3-year suspension"
        ),
        "kalshi-kda-2026-0009": (
            "North Carolina Congressional candidate trading own candidacy (KDA-2026-0009)", 1,
            "kalshi", "regulated_event_contract", "political_election", "own_planned_action",
            "outcome_control", "Kalshi Rule 5.17(z) (decision maker or influence on outcome)",
            "exchange_disciplinary", "Kalshi Exchange", "platform_surveillance",
            "v1_split_actor_case", "kalshi-candidate-own-race", "", "2589.96", "penalty",
            "KDA-2026-0009", "Stake <$1,000; effective 2026-08-28; 3-year suspension"
        ),
        "kalshi-kda-2026-0010": (
            "Unauthorized account access and prohibited own-account trading (KDA-2026-0010)", 1,
            "kalshi", "regulated_event_contract", "other", "none",
            "wash_or_self_trading", "Kalshi Rule 5.17c(d) (illegitimate purpose); Rule 5.17g(1) (unauthorized trading)",
            "exchange_disciplinary", "Kalshi Exchange", "platform_surveillance",
            "new_actor_case", "", "2026-05", "21814.65", "penalty",
            "KDA-2026-0010", "Non-positive per R5; $14,472.65 disgorgement + $7,342 fine"
        ),
        "kalshi-sotu-attendance": (
            "2026 State of the Union attendance market: former member of Congress", 1,
            "kalshi", "regulated_event_contract", "political_decision", "own_planned_action",
            "outcome_control", "CEA Section 6(c)(1), 7 U.S.C. § 9(1), and 17 C.F.R. § 180.1(a)(1), (3); Kalshi Rules 3.6(a), 5.17(n), 5.17(y), 5.17(z), 5.17(cc)(a),(c)",
            "regulator_prosecutor", "CFTC;Kalshi Exchange", "platform_surveillance",
            "existing_v1_actor_case", "kalshi-sotu-attendance", "2026-02-24", "17839.00", "profit",
            "CFTC-26-05;CFTC-9276-26;KDA-2026-0006", "Adjudicated positive (outcome_control) under R4; amount per ADJ-017 overturn (PROTOCOL_v2 12.1(5)): CFTC order states trading profits $3,448.43 (Yes exit) + $14,390.57 (No exit) = $17,839.00 vs Kalshi KDA-2026-0006 profit $17,839.57 ($0.57 gap); $17,569.98 is the CFTC-ordered disgorgement, not profit (A-CL0054; A-CX009, A-CX010 supersede the A-CX002 comparison)"
        ),
        "kalshi-teleprompter-2026": (
            "Presidential speech mention markets: White House teleprompter operator", 1,
            "kalshi", "regulated_event_contract", "political_decision", "government_executive",
            "insider_mnpi", "CEA Sections 4c(a)(3), 4c(a)(4)(C), 6(c)(1) and 17 C.F.R. § 180.1(a)(1), (3); Kalshi Rule 5.17(y)",
            "regulator_prosecutor", "CFTC;Kalshi Exchange", "platform_surveillance",
            "existing_v1_actor_case", "kalshi-teleprompter-2026", "2025-12/2026-03", "107539.02", "profit",
            "CFTC-26-06;CFTC-9289-26;KDA-2026-0011", "39/43 profitable contracts across 14 mention markets; $107,539.02 disgorgement + $65,000 CMP"
        ),
        "kalshi-wh-press-sec-2026-10": (
            "White House press secretary appointment longshot bets on Kalshi, October 2026", 3,
            "kalshi", "regulated_event_contract", "political_decision", "government_appointment",
            "insider_mnpi", "",
            "investigative_press", "WSJ;CNN", "platform_surveillance",
            "new_actor_case", "", "2026-10-09", "9608", "payout",
            "", "Three ~1c wagers ($19, $74, $80 = $173 stake for $9,608 payout) placed before appointment news; Kalshi internal probe"
        ),
        "kalshi-maine-senate-dropout-2026-07": (
            "Maine Democratic Senate candidate dropout contract on Kalshi, July 2026", 2,
            "kalshi", "regulated_event_contract", "political_election", "campaign_internal",
            "insider_mnpi", "",
            "watchdog_ngo", "ACDC", "onchain_analyst",
            "new_actor_case", "", "2026-07-06", "63000", "profit",
            "", "Two 20-minute clusters at 2c ($1,659 and $1,683) 12 minutes before event-cancellation news"
        ),
        "kalshi-fake-pollster-trades-2026": (
            "Pollster trading Kalshi markets using unreleased polls from former firm, 2026", 1,
            "kalshi", "regulated_event_contract", "political_election", "private_polling",
            "insider_mnpi", "",
            "watchdog_ngo", "ACDC (citing Betting Intelligence)", "journalist",
            "new_actor_case", "", "2026", "", "",
            "", "Reported in ACDC Gambling on Democracy Briefing 4"
        ),
        "kalshi-spotify-artificial-streams": (
            "Kalshi Spotify chart contracts settled on artificial streaming activity", 1,
            "kalshi", "regulated_event_contract", "entertainment", "settlement_data",
            "resolution_tampering", "",
            "investigative_press", "DeFi Rate (reviewing Netflix documentary)", "market_participant",
            "new_actor_case", "", "2026", "", "",
            "", "Non-positive under R4 because source does not state stream buyers traded the Kalshi contracts"
        ),
        "nvidia-ceo-return-kalshi-2026-11": (
            "Nvidia CEO reinstatement event contracts on Kalshi, November 2026", 1,
            "kalshi", "regulated_event_contract", "corporate_disclosure", "corporate_confidential",
            "insider_mnpi", "",
            "watchdog_ngo", "Public Citizen", "onchain_analyst",
            "v1_split_actor_case", "nvidia-ceo-return-2026-11", "2026-11-23", "828000", "payout",
            "", "21 Sunday Nov 22 trades >=$3,000 ($113k stake -> $828k payout); venue split from v1 nvidia-ceo-return-2026-11"
        ),
        "maduro-2026-01": (
            "Maduro military operation contracts on Polymarket: US Army Special Forces service member", 1,
            "polymarket", "crypto_prediction_market", "military_geopolitics", "classified_military",
            "insider_mnpi", "18 U.S.C. §§ 1348, 1343 (commodities and wire fraud); CEA Section 6(c)(1) and 17 C.F.R. § 180.1(a)(1), (3)",
            "regulator_prosecutor", "US DOJ SDNY;CFTC", "platform_surveillance",
            "existing_v1_actor_case", "maduro-2026-01", "2026-01-03", "409881", "profit",
            "SDNY-26-cr-156;SDNY-26-cv-3369;CFTC-9217-26", "Reconciled to 15 Polygon trade txs in Step 3 (M-CL0004); $409,881 across 13 Venezuela bets ($404k Jan contract)"
        ),
        "google-yis-2025": (
            "Google Year in Search 2025 contracts on Polymarket: Google software engineer", 1,
            "polymarket", "crypto_prediction_market", "corporate_disclosure", "corporate_product_content",
            "insider_mnpi", "18 U.S.C. §§ 1348, 1343, 1956 (commodities fraud, wire fraud, money laundering); CEA Section 6(c)(1) and 17 C.F.R. § 180.1(a)",
            "regulator_prosecutor", "US DOJ SDNY;CFTC", "onchain_analyst",
            "existing_v1_actor_case", "google-yis-2025", "2025-12-04", "1200000", "profit",
            "SDNY-26-cv-4419;CFTC-9237-26", ">=23 Year in Search contracts Oct 15-Dec 4, 2025; funded via Wallet-0xAf6"
        ),
        "cftc-foia-google-yis-other-traders-2026-07": (
            "Google Year in Search 2025 Polymarket contracts: additional traders under July 2026 CFTC FOIA order", 2,
            "polymarket", "crypto_prediction_market", "corporate_disclosure", "corporate_product_content",
            "insider_mnpi", "CFTC Order of Investigation (July 2026, via WIRED FOIA)",
            "investigative_press", "WIRED", "regulator",
            "v1_split_actor_case", "google-yis-2025", "2025-12-04", "", "",
            "CFTC-FOIA-ORDER-2026-07", "WIRED quotes CFTC Acting Enforcement Director email separating additional Google YIS traders from the charged engineer"
        ),
        "uk-ge2024-election-date-prosecution": (
            "UK July 2024 General Election date bets: 15 co-defendants prosecuted by Gambling Commission", 15,
            "uk_bookmakers", "betting_exchange", "political_decision", "government_executive",
            "insider_mnpi", "Section 42 of the Gambling Act 2005 (cheating at gambling)",
            "regulator_prosecutor", "UK Gambling Commission", "platform_surveillance",
            "new_actor_case", "", "2024-05-22", "62000", "payout",
            "UKGC-2025-04-14;SOUTHWARK-CC-2026-10-23", "15 charged together (n_actors=15); 4 guilty pleas and 3 Crown Court sentences imposed 2026-10-23"
        ),
        "betfair-uk-ge2024-surge": (
            "UK July 2024 General Election date pre-announcement surge on Betfair Exchange", 2,
            "betfair", "betting_exchange", "political_decision", "government_executive",
            "insider_mnpi", "",
            "investigative_press", "The Guardian", "journalist",
            "new_actor_case", "", "2024-05-22", "", "",
            "", "GBP 3,285 wagered on May 21, 2024 across dozens of Betfair Exchange bets vs GBP 27 daily baseline"
        ),
        "uk-chancellor-appointment-2026-07": (
            "UK Chancellor appointment pre-announcement bets reported to Gambling Commission, 2026", 4,
            "uk_bookmakers", "betting_exchange", "political_decision", "government_appointment",
            "insider_mnpi", "",
            "investigative_press", "TheLines", "market_participant",
            "new_actor_case", "", "2026-07", "", "",
            "", "Upgraded E6 -> E5 in Step 3; four bets at 80/1-140/1 hours before 18:00 GMT announcement"
        ),
        "iran-strike-2025-06-0xoracle": (
            "US strike on Iran, June 2025: Polymarket account 0xoracle (prefix 0x88e6)", 1,
            "polymarket", "crypto_prediction_market", "military_geopolitics", "classified_military",
            "insider_mnpi", "",
            "watchdog_ngo", "ACDC", "onchain_analyst",
            "v1_split_actor_case", "us-iran-strike-2025-06", "2025-06-21", "20000", "profit",
            "", "Split from v1 us-iran-strike-2025-06; funded $8,767 via 0xeeb17 -> SushiSwap"
        ),
        "iran-strike-2025-06-skoobidoobnj": (
            "US strike on Iran, June 2025: Polymarket account Skoobidoobnj", 1,
            "polymarket", "crypto_prediction_market", "military_geopolitics", "classified_military",
            "insider_mnpi", "",
            "watchdog_ngo", "ACDC", "onchain_analyst",
            "v1_split_actor_case", "us-iran-strike-2025-06", "2025-06-21", "100000", "profit",
            "", "Split from v1 us-iran-strike-2025-06; ~$9,000 bet ~10h before strike for >$100,000 win"
        ),
        "iran-strike-2025-06-0xc0a": (
            "June 2025 Iran military markets: Polymarket account prefix 0xc0a", 1,
            "polymarket", "crypto_prediction_market", "military_geopolitics", "classified_military",
            "insider_mnpi", "",
            "watchdog_ngo", "ACDC", "onchain_analyst",
            "v1_split_actor_case", "us-iran-strike-2025-06", "2025-06-21", "229810", "profit",
            "", "Split from v1 us-iran-strike-2025-06; funded $79,801 via 0xeeb17 -> SushiSwap; +$229,810 net"
        ),
        "ky04-poll-2026-05-wallet-a": (
            "KY-04 Republican primary nominee market: pre-poll buyer Wallet A, May 2026", 1,
            "polymarket", "crypto_prediction_market", "political_election", "private_polling",
            "insider_mnpi", "",
            "watchdog_ngo", "ACDC", "onchain_analyst",
            "new_actor_case", "", "2026-05-13/2026-05-15", "6502", "profit",
            "", "Bought Yes hours before May 13 and May 15 poll releases"
        ),
        "ky04-poll-2026-05-wallet-b": (
            "KY-04 Republican primary nominee market: pre-poll buyer Wallet B, May 2026", 1,
            "polymarket", "crypto_prediction_market", "political_election", "private_polling",
            "insider_mnpi", "",
            "watchdog_ngo", "ACDC", "onchain_analyst",
            "new_actor_case", "", "2026-05-17", "1160", "profit",
            "", "Bought $500 Yes three hours before May 16 9 PM poll"
        ),
        "portugal-presidential-2026-surge": (
            "Portugal January 2026 presidential election final-hours Polymarket surge", 2,
            "polymarket", "crypto_prediction_market", "political_election", "election_count",
            "insider_mnpi", "",
            "watchdog_ngo", "ACDC", "regulator",
            "new_actor_case", "", "2026-01", "", "",
            "", "EUR 4M betting surge in final hours before results; Portugal subsequently banned Polymarket"
        ),
        "dublin-byelection-wash-2026-05": (
            "Dublin May 2026 by-election paired rapid wash trading on Polymarket", 2,
            "polymarket", "crypto_prediction_market", "political_election", "none",
            "wash_or_self_trading", "",
            "watchdog_ngo", "ACDC", "onchain_analyst",
            "new_actor_case", "", "2026-05", "1000000", "volume",
            "", "Non-positive wash/self-trading (>93% zero-profit paired volume)"
        ),
        "ethiopia-election-wash-2026": (
            "Ethiopia 2026 general election paired circular wash trading on Polymarket ($284M)", 2,
            "polymarket", "crypto_prediction_market", "political_election", "none",
            "wash_or_self_trading", "",
            "onchain_analyst", "MSR Decode;ACDC;WIRED", "onchain_analyst",
            "new_actor_case", "", "2026-06-01", "284000000", "volume",
            "", "Non-positive wash trading; >38,000 paired cycles; Polymarket blocked accounts"
        ),
        "paris-cdg-sensor-2026-04-06": (
            "Paris CDG highest-temperature market, April 6, 2026: sensor spike and 2-day-old winning account", 1,
            "polymarket", "crypto_prediction_market", "weather_science", "settlement_data",
            "resolution_tampering", "French criminal complaint: interference with an automated data processing system",
            "investigative_press", "Decrypt;CNN;Cointelegraph", "market_participant",
            "new_actor_case", "", "2026-04-06", "14000", "payout",
            "METEO-FRANCE-CDG-2026-04", "Adjudication positive=undecided under R4 (tamperer-trader identity unproven); kept is_positive=false under R1"
        ),
        "paris-cdg-sensor-2026-04-15": (
            "Paris CDG highest-temperature market, April 15, 2026: $120 NO bet minutes before sensor spike", 1,
            "polymarket", "crypto_prediction_market", "weather_science", "settlement_data",
            "resolution_tampering", "French criminal complaint: interference with an automated data processing system",
            "onchain_analyst", "Bubblemaps (via Decrypt/Cointelegraph)", "onchain_analyst",
            "new_actor_case", "", "2026-04-15", "21000", "payout",
            "METEO-FRANCE-CDG-2026-04", "Adjudication positive=undecided under R4 (tamperer-trader identity unproven); kept is_positive=false under R1"
        ),
        "nobel-2025-group-abc": (
            "Nobel Peace Prize 2025: closed-circuit 3-account follower group (NB-2)", 3,
            "polymarket", "crypto_prediction_market", "award_leak", "none",
            "unclear", "",
            "onchain_analyst", "searadacunha/POLYMARKET-HOME-OF-THE-INSIDERS", "onchain_analyst",
            "v1_split_actor_case", "nobel-peace-2025", "2025-10-10", "55669", "stake",
            "", "Adjudicated non-positive under R1 (context/neutral claims only; fresh wallets split from established trader C)"
        ),
        "nobel-2025-buyer-d-component": (
            "Nobel Peace Prize 2025: Buyer D direct-transfer component (NB-3)", 4,
            "polymarket", "crypto_prediction_market", "award_leak", "none",
            "unclear", "",
            "onchain_analyst", "searadacunha/POLYMARKET-HOME-OF-THE-INSIDERS", "onchain_analyst",
            "v1_split_actor_case", "nobel-peace-2025", "2025-10-10", "201573", "stake",
            "", "Adjudicated non-positive under R1 (common control beyond A-B-C is hypothesis only)"
        ),
        "nobel-2025-dormant-reactivated": (
            "Nobel Peace Prize 2025: reactivated dormant wallet 0xa0f16053... (NB-5)", 1,
            "polymarket", "crypto_prediction_market", "award_leak", "none",
            "unclear", "",
            "onchain_analyst", "searadacunha/POLYMARKET-HOME-OF-THE-INSIDERS", "onchain_analyst",
            "v1_split_actor_case", "nobel-peace-2025", "2025-10-10", "24308", "stake",
            "", "Adjudicated non-positive under R1 (bought 6 hours into visible move via generic bridge solver)"
        ),
        "nobel-2025-no-then-yes-buyer": (
            "Nobel Peace Prize 2025: fourth-largest buyer first bought No then Yes (cleared)", 1,
            "polymarket", "crypto_prediction_market", "award_leak", "none",
            "unclear", "",
            "onchain_analyst", "searadacunha/POLYMARKET-HOME-OF-THE-INSIDERS", "onchain_analyst",
            "v1_split_actor_case", "nobel-peace-2025", "2025-10-10", "20458", "stake",
            "", "Cleared hard negative (bought $20,458 No on winner before buying Yes)"
        ),
        "beast-games-s2-0xa1f3": (
            "Beast Games Season 2 winner market on Polymarket: exclusive wallet 0xa1f3cf8b...", 1,
            "polymarket", "crypto_prediction_market", "entertainment", "pre_taped_outcome",
            "insider_mnpi", "",
            "onchain_analyst", "PANews", "onchain_analyst",
            "new_actor_case", "", "2026-02-25", "3237", "profit",
            "", "Adjudicated E5 under R2 (wallet + 3 sub-markets + $3,237 profit, without trade timestamps)"
        ),
        "polymarket-nfl-mvp-whale": (
            "2024-25 NFL MVP award market on Polymarket: late directional whale", 1,
            "polymarket", "crypto_prediction_market", "sports_adjacent", "award_vote",
            "unclear", "",
            "investigative_press", "Front Office Sports", "journalist",
            "new_actor_case", "", "2025-02-06", "600000", "stake",
            "", "Upgraded E6 -> E5 in Step 3; non-positive under R1 (stance=context; article leaves hunch vs leak open)"
        ),
        "polymarket-journalist-pressure-2026-03": (
            "Iran-strikes-Israel Polymarket market (March 10, 2026): No-bettors threatened and bribed resolving reporter", 2,
            "polymarket", "crypto_prediction_market", "military_geopolitics", "settlement_data",
            "resolution_tampering", "",
            "investigative_press", "Cointelegraph;Times of Israel", "target",
            "new_actor_case", "", "2026-03-10", "", "",
            "", "Adjudicated positive under P2 and R4: Polymarket banned accounts of involved bettors and referred to authorities"
        ),
        "french-whale-2024": (
            "2024 US presidential election on Polymarket: cleared 4-account directional whale", 1,
            "polymarket", "crypto_prediction_market", "political_election", "none",
            "unclear", "",
            "investigative_press", "Cointelegraph;NYT DealBook;arXiv", "platform_surveillance",
            "v1_split_actor_case", "election-2024", "2024-11-05", "28000000", "stake",
            "", "Cleared hard negative (handles Fredi9999, Theo4, PrincessCaro, Michie; $28M-$30M conviction bets)"
        ),
        "inca-thailand-cambodia-2025-07": (
            "Thailand-Cambodia military strike market on Polymarket, July 2025 (handle 0x1guy)", 1,
            "polymarket", "crypto_prediction_market", "military_geopolitics", "military_operation",
            "insider_mnpi", "",
            "onchain_analyst", "Inca Digital;searadacunha", "onchain_analyst",
            "new_actor_case", "", "2025-07-24/2025-07-25", "142042", "profit",
            "", "Verified in Step 2 via full Inca Digital PDF s3.3 (NPR-036, M-CL0014, ADJ-050): full wallet 0xb9c3... (0x1guy), $142,042 realized profit; upgraded E6 -> E5 positive"
        ),
        "inca-biden-dropout-2024-07": (
            "2024 US presidential withdrawal market on Polymarket: handle Sankotvpsycho", 1,
            "polymarket", "crypto_prediction_market", "political_decision", "campaign_internal",
            "insider_mnpi", "",
            "onchain_analyst", "Inca Digital", "onchain_analyst",
            "new_actor_case", "", "2024-07-21", "39420.05", "profit",
            "", "Verified in Step 2 via full Inca Digital PDF s3.5 (NPR-037, M-CL0015, ADJ-051): full wallet 0x4e72... (Sankotvpsycho), $39,420.05 realized profit; upgraded E6 -> E5 positive"
        ),
        "inca-dior-director-2025": (
            "Luxury fashion house creative-director appointment market on Polymarket (handle Stossssssi)", 1,
            "polymarket", "crypto_prediction_market", "corporate_disclosure", "corporate_appointment",
            "insider_mnpi", "",
            "onchain_analyst", "Inca Digital", "onchain_analyst",
            "new_actor_case", "", "2025-01", "34429.94", "profit",
            "", "Verified in Step 2 via full Inca Digital PDF s3.6 (NPR-038, M-CL0016, ADJ-052): full wallet 0x5bca... (Stossssssi), $34,429.94 realized profit; upgraded E6 -> E5 positive"
        ),
        "biden-pardons": (
            "Biden preventive pardon markets on Polymarket (2 proxies + May 2026 CFTC FOIA order)", 1,
            "polymarket", "crypto_prediction_market", "political_decision", "government_executive",
            "insider_mnpi", "CFTC Order of Investigation (early May 2026, via WIRED FOIA)",
            "onchain_analyst", "Bitquery Research;WIRED", "onchain_analyst",
            "existing_v1_actor_case", "biden-pardons", "2025-01-20", "316343", "profit",
            "CFTC-FOIA-ORDER-2026-05A", "Bitquery E4 reconstruction ($316,343 profit across 5 pardon markets) + WIRED FOIA inquiry claim"
        ),
        "bubblemaps-military-cluster": (
            "Nine linked Polymarket accounts on US-Iran military markets (+ late-May 2026 CFTC FOIA order)", 1,
            "polymarket", "crypto_prediction_market", "military_geopolitics", "classified_military",
            "insider_mnpi", "CFTC Order of Investigation (late May 2026, via WIRED FOIA)",
            "onchain_analyst", "Bubblemaps;Bitquery Research;WIRED", "onchain_analyst",
            "existing_v1_actor_case", "bubblemaps-military-cluster", "2026-02-28", "2476951", "profit",
            "CFTC-FOIA-ORDER-2026-05B", "All 9 full Polygon proxy addresses reconstructed by Bitquery ($2,476,951 net across 101 bets)"
        ),
        "ballon-dor-2026": (
            "Ballon d'Or 2026 exact top-five bets on Polymarket (12 accounts; French SCCJ police probe)", 12,
            "polymarket", "crypto_prediction_market", "award_leak", "award_vote",
            "insider_mnpi", "French police Central Racing and Gaming Service (SCCJ) criminal inquiry",
            "investigative_press", "Goal.com;Cryptoast;searadacunha", "journalist",
            "existing_v1_actor_case", "ballon-dor-2026", "2026-10-26", "281000", "stake",
            "FR-SCCJ-BALLON-DOR-2026", "Upgrades v1 cleared_analyst status with active French police probe and 12th proxy 0xa8e64a3c..."
        ),
        "israel-rising-lion-2025-06": (
            "Israel strikes Iran June 2025 on Polymarket (indicted reservist/civilian + 5 Inca wallets)", 2,
            "polymarket", "crypto_prediction_market", "military_geopolitics", "classified_military",
            "insider_mnpi", "Israeli security-offense and bribery indictment (Tel Aviv District Court)",
            "regulator_prosecutor", "Israel Police;Inca Digital;searadacunha", "onchain_analyst",
            "existing_v1_actor_case", "israel-rising-lion-2025-06", "2025-06-13", "337974.74", "profit",
            "IL-POLICE-2026-02-12", "v1 E2 case enriched with 5 full Inca Digital proxy addresses"
        ),
        "nobel-peace-2025": (
            "Nobel Peace Prize 2025 winner market on Polymarket (C7 8-account owner-key cluster)", 1,
            "polymarket", "crypto_prediction_market", "award_leak", "award_vote",
            "insider_mnpi", "",
            "onchain_analyst", "Norwegian Nobel Institute;searadacunha", "onchain_analyst",
            "existing_v1_actor_case", "nobel-peace-2025", "2025-10-10", "43339", "stake",
            "", "v1 E3 case enriched with minute-level NB-1 ignition tx hash on wallet 0xa4305067..."
        ),
        "nyt-siena-polls-2026": (
            "Pre-release bets ahead of NYT/Siena Senate polls on Polymarket, Oct-Nov 2026", 1,
            "polymarket", "crypto_prediction_market", "political_election", "private_polling",
            "insider_mnpi", "",
            "investigative_press", "NYT;Vanderbilt;ForkLog", "onchain_analyst",
            "existing_v1_actor_case", "nyt-siena-polls-2026", "2026-10-31", "257000", "profit",
            "", "Polymarket internal investigation opened; counter-analysis disputes pre-poll timing of $153k slice (B-CX005)"
        ),
        "spotify-wrapped-2025": (
            "Spotify Wrapped 2025 artist-ranking market on Polymarket (publicly reachable staging file)", 2,
            "polymarket", "crypto_prediction_market", "corporate_disclosure", "public_staging_data",
            "public_data_leak", "",
            "investigative_press", "DeFi Rate", "market_participant",
            "existing_v1_actor_case", "spotify-wrapped-2025", "2025-12-03", "21565", "profit",
            "", "Non-positive (public_data_leak)"
        ),
        "nvidia-ceo-return-2026-11": (
            "Nvidia CEO reinstatement markets on Polymarket, November 2026", 16,
            "polymarket", "crypto_prediction_market", "corporate_disclosure", "corporate_governance",
            "insider_mnpi", "",
            "watchdog_ngo", "Public Citizen;Deucalion", "onchain_analyst",
            "existing_v1_actor_case", "nvidia-ceo-return-2026-11", "2026-11-23", "350000", "profit",
            "", "Includes Public Citizen release (prefix 0xec1f...d325) and ljhggk 89-minute pre-post buy (+$66,869)"
        ),
        "zachxbt-axiom-2026-02": (
            "ZachXBT Axiom investigation market on Polymarket, February 2026", 10,
            "polymarket", "crypto_prediction_market", "crypto_project", "investigation_leak",
            "insider_mnpi", "",
            "onchain_analyst", "Lookonchain;ZachXBT", "onchain_analyst",
            "existing_v1_actor_case", "zachxbt-axiom-2026-02", "2026-02-26", "411600", "profit",
            "", "Existing v1 E4 case (10 v1 wallets) + snippet wallet 0xb376..."
        ),
        "openai-gpt52-2025-12": (
            "OpenAI December 2025 model-launch market on Polymarket (terminated employee)", 1,
            "polymarket", "crypto_prediction_market", "corporate_disclosure", "corporate_product_content",
            "insider_mnpi", "",
            "investigative_press", "WIRED;TechCrunch;Gizmodo", "platform_surveillance",
            "existing_v1_actor_case", "openai-gpt52-2025-12", "2025-12-11", "16872", "profit",
            "", "OpenAI confirmed termination of employee over Polymarket bets ($16,872 profit reported in M-CL0007)"
        ),
        "taylor-swift-engagement": (
            "Taylor Swift engagement market on Polymarket, August 2025 (handle romanticpaul)", 1,
            "polymarket", "crypto_prediction_market", "entertainment", "personal_announcement",
            "insider_mnpi", "",
            "investigative_press", "Harvard Law Forum;BeInCrypto", "onchain_analyst",
            "existing_v1_actor_case", "taylor-swift-engagement", "2025-08-26", "3000", "profit",
            "", "Existing v1 E5 case with 1 v1 wallet"
        ),
        "romania-2024": (
            "Romanian 2024 annulled presidential election market on Polymarket (post-annulment wash trading)", 2,
            "polymarket", "crypto_prediction_market", "political_election", "none",
            "wash_or_self_trading", "",
            "investigative_press", "UA.News;Ars Technica", "onchain_analyst",
            "existing_v1_actor_case", "romania-2024", "2024-12-06", "315000000", "volume",
            "", "Non-positive (wash_or_self_trading up to 99.6% weekly volume)"
        ),
        "kpmg-earnings-2025-26": (
            "KPMG-audited company earnings-beat markets on Polymarket (22 linked proxies)", 1,
            "polymarket", "crypto_prediction_market", "corporate_disclosure", "corporate_earnings",
            "insider_mnpi", "",
            "onchain_analyst", "Bitquery;searadacunha", "onchain_analyst",
            "existing_v1_actor_case", "kpmg-earnings-2025-26", "2026-09", "21519", "profit",
            "", "19/21 winning KPMG-client earnings markets (+$21,519 on $53,442 stake) + reported federal probe"
        ),
        "coinbase-earnings-mentions": (
            "Coinbase Q3 2025 earnings-call mention markets read aloud by speaker", 1,
            "polymarket", "crypto_prediction_market", "corporate_disclosure", "none",
            "manipulation", "",
            "investigative_press", "Business Insider", "journalist",
            "existing_v1_actor_case", "coinbase-earnings-mentions", "2025-10-30", "84000", "volume",
            "", "Non-positive under R4: speaker stated reading words was spontaneous and he did not trade"
        ),
        "israel-election-2026-10": (
            "Israel October 27, 2026 general election markets on Polymarket (internal probe)", 2,
            "polymarket", "crypto_prediction_market", "political_election", "exit_poll_or_count",
            "insider_mnpi", "",
            "investigative_press", "WSJ;Anadolu Agency", "platform_surveillance",
            "existing_v1_actor_case", "israel-election-2026-10", "2026-10-27", "", "",
            "", "Existing v1 E3 case + WSJ/Anadolu report on Polymarket internal probe"
        ),
        "us-iran-ceasefire-2026-04-07": (
            "US-Iran April 7, 2026 ceasefire markets on Polymarket (fresh accounts; Senate inquiry)", 4,
            "polymarket", "crypto_prediction_market", "military_geopolitics", "diplomatic_military",
            "insider_mnpi", "",
            "regulator_prosecutor", "US Senate;v1 sources", "onchain_analyst",
            "existing_v1_actor_case", "us-iran-ceasefire-2026-04-07", "2026-04-07", "563000", "profit",
            "", "Existing v1 E3 case (4 v1 wallets) + Senate press release snippet"
        ),
        "iran-strike-2024-10": (
            "Iran October 1, 2024 strike on Israel market on Polymarket", 1,
            "polymarket", "crypto_prediction_market", "military_geopolitics", "military_operation",
            "insider_mnpi", "",
            "onchain_analyst", "ForesightFlow;v1 sources", "onchain_analyst",
            "existing_v1_actor_case", "iran-strike-2024-10", "2024-10-01", "", "",
            "", "Existing v1 E5 case + FFIC inventory citation"
        ),
        "world-cup-2026-06": (
            "FIFA World Cup 2026 match markets on Polymarket (3-account linked cluster)", 1,
            "polymarket", "crypto_prediction_market", "sports_adjacent", "sports_inside_info",
            "insider_mnpi", "",
            "onchain_analyst", "v1 onchain;TEK Sapo", "onchain_analyst",
            "existing_v1_actor_case", "world-cup-2026-06", "2026-06", "", "",
            "", "Existing v1 E4 case (3 v1 wallets) + Portuguese press report"
        ),
        "mstr-btc-sale": (
            "Strategy (MicroStrategy) Bitcoin sale markets on Polymarket", 1,
            "polymarket", "crypto_prediction_market", "corporate_disclosure", "corporate_treasury",
            "insider_mnpi", "",
            "onchain_analyst", "Polysights (v1);The Block", "onchain_analyst",
            "existing_v1_actor_case", "mstr-btc-sale", "2026-06", "", "",
            "", "Existing v1 E5 informed_trading case (1 v1 wallet) + July 2026 resolution-lawsuit snippet"
        ),
        "tariff-decisions-2026": (
            "US tariff-decision markets on Polymarket, April 2026", 2,
            "polymarket", "crypto_prediction_market", "political_decision", "government_executive",
            "insider_mnpi", "",
            "investigative_press", "Fortune;v1 sources", "journalist",
            "existing_v1_actor_case", "tariff-decisions-2026", "2026-04", "413000000", "volume",
            "", "Existing v1 E5 case + Fortune snippet"
        ),
        # Step 3 newly resolved cases (excluded from Step 4 sweep overlap!)
        "eurovision-2027-host-city-0xe9bc": (
            "Eurovision 2027 host-city markets on Polymarket: wallet 0xe9bcfe9e...", 1,
            "polymarket", "crypto_prediction_market", "entertainment", "event_selection",
            "insider_mnpi", "",
            "onchain_analyst", "ESCFent/InsiderTradingTracker", "market_participant",
            "new_actor_case", "", "2026", "27819", "payout",
            "", "Resolved in Step 3 from A's pending GitHub repo queue; $6,914 bet for $27,819 payout; also read by Searcher A follow-up pass 1 (A-CL0056, duplicate of M-CL0003; not a matrix-sweep row)"
        ),
        "polymarket-uma-discord-disputes-2025-07": (
            "Coordinated Discord UMA resolution disputes on ambiguous Polymarket contracts, July 2025", 2,
            "polymarket", "crypto_prediction_market", "other", "none",
            "oracle_resolution", "",
            "investigative_press", "DL News", "market_participant",
            "new_actor_case", "", "2025-06-24", "", "",
            "", "Resolved in Step 3 from A's pending DL News screen row; non-positive (oracle_resolution)"
        ),
        "openai-browser-2025-10": (
            "OpenAI October 2025 web-browser launch market on Polymarket (13 fresh wallets)", 13,
            "polymarket", "crypto_prediction_market", "corporate_disclosure", "corporate_product_content",
            "insider_mnpi", "",
            "onchain_analyst", "Unusual Whales;UC Strategies", "onchain_analyst",
            "existing_v1_actor_case", "openai-browser-2025-10", "2025-10-21", "309486", "stake",
            "", "Existing v1 E5 case enriched in Step 3 via UC Strategies read (NPR-010) and in Step 2 via Inca Digital PDF s3.7 (full wallet tigerlionzebra 0x7868...)"
        ),
        # Step 2 newly resolved cases from opened Inca Digital PDF (excluded from sweep overlap)
        "arbitrum-airdrop-2023": (
            "Arbitrum token launch and airdrop timing market on Polymarket, March 2023 (4 Inca wallets)", 4,
            "polymarket", "crypto_prediction_market", "crypto_project", "corporate_product_content",
            "insider_mnpi", "",
            "onchain_analyst", "Inca Digital", "onchain_analyst",
            "existing_v1_actor_case", "arbitrum-airdrop-2023", "2023-03-16", "316332.83", "profit",
            "", "Existing v1 E5 case enriched in Step 2 via opened Inca Digital PDF s3.2 with 4 full 40-hex High-confidence wallets"
        ),
        "iran-strike-2025-06-bobo6667": (
            "US military action against Iran before July 2025: Polymarket account Bobo6667", 1,
            "polymarket", "crypto_prediction_market", "military_geopolitics", "classified_military",
            "insider_mnpi", "",
            "onchain_analyst", "Inca Digital", "onchain_analyst",
            "v1_split_actor_case", "us-iran-strike-2025-06", "2025-06-21", "72952", "profit",
            "", "Extracted in Step 2 from opened Inca Digital PDF s3.4; $36,604.36 on US-Iran before July / $72,952 total profit (not in matrix sweep)"
        ),
        "inca-us-iran-strike-saturday-2025-06": (
            "US military action against Iran by Saturday (June 2025): 4 Inca Medium-confidence wallets", 4,
            "polymarket", "crypto_prediction_market", "military_geopolitics", "classified_military",
            "insider_mnpi", "",
            "onchain_analyst", "Inca Digital", "onchain_analyst",
            "v1_split_actor_case", "us-iran-strike-2025-06", "2025-06-21", "190432.14", "profit",
            "", "Extracted in Step 2 from opened Inca Digital PDF s3.9; 4 full wallets incl. Kingyossi (also in v1 us-iran-ceasefire-2026-04-07; not in matrix sweep)"
        ),
        "inca-lord-miles-fast-2025": (
            "Lord Miles 40-day desert water fast market on Polymarket, 2025 (4 Inca wallets)", 4,
            "polymarket", "crypto_prediction_market", "entertainment", "pre_taped_outcome",
            "insider_mnpi", "",
            "onchain_analyst", "Inca Digital", "onchain_analyst",
            "new_actor_case", "", "2025-09", "176750.82", "profit",
            "", "Extracted in Step 2 from opened Inca Digital PDF s3.8; 3 High + 1 Medium confidence wallets (not in matrix sweep)"
        ),
        "inca-hbo-satoshi-2024": (
            "HBO Satoshi documentary identification market on Polymarket, Oct 2024 (handle weareallsatoshi)", 1,
            "polymarket", "crypto_prediction_market", "entertainment", "pre_taped_outcome",
            "insider_mnpi", "",
            "onchain_analyst", "Inca Digital", "onchain_analyst",
            "new_actor_case", "", "2024-10-08", "34429.94", "profit",
            "", "Extracted in Step 2 from opened Inca Digital PDF s3.10; Medium confidence (not in matrix sweep)"
        ),
        "inca-israel-nuclear-2024": (
            "Israel strike on Iranian nuclear facility in 2024 market on Polymarket (handle SweetNovember)", 1,
            "polymarket", "crypto_prediction_market", "military_geopolitics", "classified_military",
            "insider_mnpi", "",
            "onchain_analyst", "Inca Digital", "onchain_analyst",
            "new_actor_case", "", "2024-11", "31438.32", "profit",
            "", "Extracted in Step 2 from opened Inca Digital PDF s3.11; Medium confidence (not in matrix sweep)"
        ),
    }

    # Verify all 64 mapped actor_case_ids from merge_match.csv + 2 Step-3 + 6 Step-2 == 72
    mapped_ids = {m["actor_case_id"] for m in merge_match if m["disposition"] == "mapped"}
    assert len(mapped_ids) == 64, len(mapped_ids)  # 63 sweep/extra + eurovision via A follow-up 1 (12.1(2))
    assert mapped_ids.issubset(SPECS.keys()), mapped_ids - SPECS.keys()
    assert len(SPECS) == 72, len(SPECS)

    actor_cols = [
        "actor_case_id", "title", "n_actors", "venue", "venue_tier",
        "event_type", "information_type", "conduct_type", "charge_basis",
        "is_positive", "case_grade", "grades_present", "v2_best_grade",
        "source_family", "primary_source_org", "detected_by",
        "wallet_status", "n_wallets_full_v2", "n_wallets_prefix_v2", "n_wallets_v1",
        "dedupe_v1", "v1_case_id", "found_by", "in_sweep_overlap", "sweep_bucket",
        "event_date", "first_claim_date", "amount_usd", "amount_type",
        "amounts_disagree", "read_level", "status", "enforcement_file_ids",
        "n_claims_v2", "notes",
    ]

    info_type_map = {
        "classified_military": "classified_government",
        "government_executive": "classified_government",
        "government_appointment": "classified_government",
        "diplomatic_military": "classified_government",
        "military_operation": "classified_government",
        "corporate_product_content": "corporate_confidential",
        "corporate_governance": "corporate_confidential",
        "corporate_appointment": "corporate_confidential",
        "corporate_earnings": "corporate_confidential",
        "corporate_treasury": "corporate_confidential",
        "own_planned_action": "outcome_control",
        "campaign_internal": "leak",
        "private_polling": "leak",
        "election_count": "leak",
        "pre_taped_outcome": "leak",
        "award_vote": "leak",
        "investigation_leak": "leak",
        "personal_announcement": "leak",
        "exit_poll_or_count": "leak",
        "sports_inside_info": "leak",
        "event_selection": "leak",
        "settlement_data": "unknown",
        "public_staging_data": "unknown",
        "none": "unknown",
    }

    vocab_venue_tier = {"crypto_prediction_market", "regulated_event_contract", "betting_exchange"}
    vocab_conduct = {
        "insider_mnpi", "outcome_control", "manipulation", "resolution_tampering",
        "wash_or_self_trading", "oracle_resolution", "public_data_leak", "unclear",
    }
    vocab_info = {"classified_government", "corporate_confidential", "outcome_control", "leak", "unknown"}
    vocab_detected = {
        "platform_surveillance", "regulator", "onchain_analyst", "journalist",
        "self_disclosure", "tip", "unknown", "market_participant", "target",
    }

    actor_rows: list[dict[str, str]] = []
    snippet_only_flips: set[str] = set()
    for ac_id, spec in sorted(SPECS.items()):
        (
            title, n_actors, venue, venue_tier, event_type, info_type,
            conduct_type, charge_basis, source_family, primary_org, detected_by,
            dedupe_v1, v1_cid, ev_date, amt_usd, amt_type, enf_ids, notes
        ) = spec
        info_type = info_type_map.get(info_type, info_type)
        assert venue_tier in vocab_venue_tier, (ac_id, venue_tier)
        assert conduct_type in vocab_conduct, (ac_id, conduct_type)
        assert info_type in vocab_info, (ac_id, info_type)
        assert detected_by in vocab_detected, (ac_id, detected_by)

        cls = claims_by_ac.get(ac_id, [])
        v2_grades = [c["adjudicated_grade"] for c in cls if c["adjudicated_grade"]]
        v2_best = best_grade(v2_grades)

        all_grades = set(v2_grades)
        if dedupe_v1 == "existing_v1_actor_case" and v1_cid in v1_cases:
            for g in v1_cases[v1_cid]["grades_present"].split(";"):
                if g.strip():
                    all_grades.add(g.strip())
            all_grades.add(v1_cases[v1_cid]["case_grade"].strip())

        c_grade = best_grade(list(all_grades))
        grades_present = ";".join(sorted(all_grades, key=lambda g: GRADE_RANK.get(g, 9)))

        # Strictly compute is_positive by R1, R4, R5!
        # Check stances across v2 claims + v1 claims (if existing_v1_actor_case)
        stances = {c["stance"].strip() for c in cls if c["stance"].strip()}
        if dedupe_v1 == "existing_v1_actor_case" and v1_cid:
            for vc in v1_claims:
                if vc["case_id"] == v1_cid and vc["stance"].strip():
                    stances.add(vc["stance"].strip())

        has_pos_stance = bool(stances & {"alleges", "confirms"})
        # PROTOCOL_v2 12.2: a positive stance must come from a page-read claim (v2 page/page_v1, or a v1 claim)
        page_pos_stances = {c["stance"].strip() for c in cls if c["read_level"] in {"page", "page_v1"}}
        if dedupe_v1 == "existing_v1_actor_case" and v1_cid:
            page_pos_stances |= {vc["stance"].strip() for vc in v1_claims if vc["case_id"] == v1_cid}
        has_page_pos_stance = bool(page_pos_stances & {"alleges", "confirms"})
        snippet_only_positive = has_pos_stance and not has_page_pos_stance
        if ac_id == "kalshi-kda-2026-0010":
            is_pos = False  # R5
        elif conduct_type in {"insider_mnpi", "outcome_control"}:
            is_pos = has_pos_stance and not snippet_only_positive  # R1 + R4 + 12.2
        elif conduct_type == "resolution_tampering":
            # R4: positive only if same actor also traded (true for journalist-pressure, undecided/false for Paris & Spotify)
            is_pos = has_pos_stance and (ac_id == "polymarket-journalist-pressure-2026-03")
        else:
            is_pos = False  # manipulation without MNPI/outcome_control, wash_or_self_trading, oracle_resolution, public_data_leak, unclear

        # Wallet status
        w_list = wallets_by_ac.get(ac_id, [])
        n_full_v2 = sum(1 for w in w_list if w["full_or_prefix"] == "full")
        n_pref_v2 = sum(1 for w in w_list if w["full_or_prefix"] == "prefix")
        n_v1_w = v1_wallet_counts.get(v1_cid, 0) if dedupe_v1 == "existing_v1_actor_case" else 0
        if n_full_v2 > 0:
            w_status = "full_wallet"
        elif n_v1_w > 0 and n_pref_v2 > 0:
            w_status = "full_wallet_v1_plus_v2_prefix"
        elif n_v1_w > 0:
            w_status = "full_wallet_v1"
        elif n_pref_v2 > 0:
            w_status = "prefix_only"
        else:
            w_status = "no_wallet"

        # Discovery & Sweep overlap bucket (Step 4: sweep-phase rows only, not Step 3 or B extra)
        in_a_sw = ac_id in sweep_a_set
        in_b_sw = ac_id in sweep_b_set
        if in_a_sw and in_b_sw:
            sw_bucket = "both"
            in_sw = "true"
        elif in_a_sw:
            sw_bucket = "A_only"
            in_sw = "true"
        elif in_b_sw:
            sw_bucket = "B_only"
            in_sw = "true"
        else:
            sw_bucket = "not_in_matrix_sweep"
            in_sw = "false"

        in_a_any = ac_id in any_a_set
        in_b_any = ac_id in any_b_set
        if in_a_any and in_b_any:
            found_by = "both"
        elif in_a_any:
            found_by = "A_only"
        elif in_b_any:
            found_by = "B_only"
        elif ac_id in STEP2_NEW_CASES:
            found_by = "merge_step2_read"
        else:
            found_by = "merge_step3"

        claim_dates = sorted(c["claim_date"] for c in cls if c["claim_date"])
        first_cdate = claim_dates[0] if claim_dates else ""
        has_page = any(c["read_level"] in {"page", "page_v1"} for c in cls)
        read_lvl = "page" if has_page else "snippet"
        status_str = "verified" if has_page else "pending_page_read"
        if snippet_only_positive and conduct_type in {"insider_mnpi", "outcome_control"}:
            status_str = "pending_page_read"  # PROTOCOL_v2 12.2 (ADJ-047..049)
            snippet_only_flips.add(ac_id)

        amts = {c["amount_claimed_usd"].strip() for c in cls if c["amount_claimed_usd"].strip()}
        amts_disagree = "true" if len(amts) > 1 else "false"

        actor_rows.append({
            "actor_case_id": ac_id,
            "title": title,
            "n_actors": str(n_actors),
            "venue": venue,
            "venue_tier": venue_tier,
            "event_type": event_type,
            "information_type": info_type,
            "conduct_type": conduct_type,
            "charge_basis": charge_basis,
            "is_positive": "true" if is_pos else "false",
            "case_grade": c_grade,
            "grades_present": grades_present,
            "v2_best_grade": v2_best,
            "source_family": source_family,
            "primary_source_org": primary_org,
            "detected_by": detected_by,
            "wallet_status": w_status,
            "n_wallets_full_v2": str(n_full_v2),
            "n_wallets_prefix_v2": str(n_pref_v2),
            "n_wallets_v1": str(n_v1_w),
            "dedupe_v1": dedupe_v1,
            "v1_case_id": v1_cid,
            "found_by": found_by,
            "in_sweep_overlap": in_sw,
            "sweep_bucket": sw_bucket,
            "event_date": ev_date,
            "first_claim_date": first_cdate,
            "amount_usd": amt_usd,
            "amount_type": amt_type,
            "amounts_disagree": amts_disagree,
            "read_level": read_lvl,
            "status": status_str,
            "enforcement_file_ids": enf_ids,
            "n_claims_v2": str(len(cls)),
            "notes": notes,
        })

    assert snippet_only_flips == SNIPPET_ONLY_EXPECTED, snippet_only_flips ^ SNIPPET_ONLY_EXPECTED
    sotu = next(r for r in actor_rows if r["actor_case_id"] == "kalshi-sotu-attendance")
    sotu["amounts_disagree"] = "true"  # 12.1(5): CFTC 17,839.00 vs Kalshi 17,839.57
    assert sotu["conduct_type"] == "outcome_control" and sotu["is_positive"] == "true"

    with (MERGED_DIR / "actor_cases.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=actor_cols)
        w.writeheader()
        w.writerows(actor_rows)

    # ------------------------------------------------------------------
    # 4. AGGREGATE DISCLOSURES (deduped A + B + reclassified solidus)
    # ------------------------------------------------------------------
    agg_cols = [
        "merged_agg_id", "source_agg_ids", "venue", "discloser_or_source",
        "disclosure_type", "statement", "metric_or_n", "period", "claim_date",
        "url", "read_level", "read_via", "status", "v1_case_id", "notes",
    ]
    step3_opened_agg_urls = {
        "https://www.cbsnews.com/news/kalshi-mrbeast-employee-fined-suspended-insider-trading": ("page", "curl_raw", "verified", "Opened via curl in Step 3 (confirms 200 investigations in past year)"),
        "https://cryptobriefing.com/kalshi-insider-trading-cftc-referrals/": ("page", "curl_raw", "verified", "Opened in B sweep (confirms 32 CFTC referrals and >200 H1 2026 probes)"),
        "https://natlawreview.com/article/gambling-insider-trading-and-legal-fight-over-prediction-markets": ("page", "curl_raw", "verified", "Opened via curl in Step 3"),
        "https://www.gamblingcommission.gov.uk/news/article/gambling-commission-charges-15-with-general-election-betting-offences": ("page", "curl_raw", "verified", "Opened via curl in B sweep and Step 3"),
        "https://arynews.tv/kalshi-faces-increased-scrutiny-over-trades": ("page", "curl_raw", "verified", "Opened via curl in Step 3 (Reuters May 16, 2026: >400 suspicious trades flagged since start of 2026)"),
        # Step 2 newly opened aggregate URLs (2026-12-01)
        "https://news.kalshi.com/p/kalshi-market-integrity-updates-risk-scoring-employment-verification-whistleblower": ("page", "curl_raw", "verified", "Opened via curl in Step 2 (NPR-019: Jun 9 2026 Kalshi Q1 stats: 150+ probes, 100+ blocked, 20+ referrals, 5 disciplinary actions)"),
        "https://cryptobriefing.com/cftc-probes-polymarket-controls-advertising/": ("page", "curl_raw", "verified", "Opened via curl in Step 2 (NPR-024: Oct 27 2026 CFTC probe into Polymarket controls/advertising + >=3 insider probes since May 2026)"),
        "https://news.kalshi.com/p/kalshi-market-integrity-committee-q3-report-martha-stewart": ("page", "curl_raw", "verified", "Opened via curl in Step 2 (NPR-054: Nov 17 2026 Q3 Market Integrity Committee report; >50 Q2-Q3 referrals to law enforcement)"),
        "https://fortune.com/2025/11/07/polymarket-wash-trading-inflated-prediction-markets-columbia-research/": ("page", "curl_raw", "verified", "Opened via curl in Step 2 (NPR-057: Nov 7 2025 Columbia Business School Polymarket wash-trading study)"),
        "https://fortune.com/crypto/2024/10/30/polymarket-trump-election-crypto-wash-trading-researchers/": ("page", "curl_raw", "verified", "Opened via curl in Step 2 (NPR-058: Oct 30 2024 Chaos Labs ~1/3 volume & Inca Digital wash-trading analyses)"),
    }

    agg_by_url: dict[str, dict[str, str]] = {}
    agg_list: list[dict[str, str]] = []

    for ra in agg_a:
        u = ra["url"].strip().split("?")[0]
        rl, rv, st = ra["read_level"], normalize_read_via(ra["read_via"]), ra["status"]
        note = ra["notes"]
        if u in step3_opened_agg_urls:
            rl, rv, st, extra_n = step3_opened_agg_urls[u]
            note = f"{note}; {extra_n}".strip("; ")
        entry = {
            "source_agg_ids": ra["agg_id"],
            "venue": ra["venue"],
            "discloser_or_source": ra["discloser"],
            "disclosure_type": "aggregate_disclosure",
            "statement": ra["statement"],
            "metric_or_n": ra["n_stated"],
            "period": ra["period"],
            "claim_date": "2026-05-16" if "arynews.tv" in u else ra["claim_date"],
            "url": ra["url"].strip(),
            "read_level": rl,
            "read_via": rv,
            "status": st,
            "v1_case_id": ra["v1_case_id"],
            "notes": note,
        }
        agg_by_url[u] = entry
        agg_list.append(entry)

    for rb in agg_b:
        u = rb["url"].strip().split("?")[0]
        if u in agg_by_url:
            cur = agg_by_url[u]
            cur["source_agg_ids"] = f"{cur['source_agg_ids']};{rb['disclosure_id']}"
            cur["disclosure_type"] = rb["disclosure_type"]
            if rb["read_level"] == "page":
                cur["read_level"] = "page"
                cur["read_via"] = normalize_read_via(rb["read_via"])
                cur["status"] = "verified"
            if not cur["v1_case_id"] and rb["v1_case_id"]:
                cur["v1_case_id"] = rb["v1_case_id"]
        else:
            rl, rv, st = rb["read_level"], normalize_read_via(rb["read_via"]), rb["status"]
            note = f"discovery_phase={rb['discovery_phase']}"
            if u in step3_opened_agg_urls:
                rl, rv, st, extra_n = step3_opened_agg_urls[u]
                note = f"{note}; {extra_n}".strip("; ")
            entry = {
                "source_agg_ids": rb["disclosure_id"],
                "venue": rb["venue"],
                "discloser_or_source": rb["source_name"],
                "disclosure_type": rb["disclosure_type"],
                "statement": rb["summary"],
                "metric_or_n": rb["value_reported"],
                "period": rb["period_covered"],
                "claim_date": rb["claim_date"],
                "url": rb["url"].strip(),
                "read_level": rl,
                "read_via": rv,
                "status": st,
                "v1_case_id": rb["v1_case_id"],
                "notes": note,
            }
            agg_by_url[u] = entry
            agg_list.append(entry)

    # Reclassified solidus-multichain aggregate row
    agg_list.append({
        "source_agg_ids": "B-CL0111",
        "venue": "polymarket",
        "discloser_or_source": "Solidus Labs (via BusinessWire)",
        "disclosure_type": "screen_study",
        "statement": "Press release announcing Solidus Labs 'Polymarket Under the Polygraph' multichain insider-risk report.",
        "metric_or_n": "",
        "period": "2026-04",
        "claim_date": "2026-04-29",
        "url": "https://www.businesswire.com/news/home/20260429164898/en/Polymarket-Under-the-Polygraph-Solidus-Report-Uncovers-Systemic-Risks-in-Onchain-Prediction-Markets",
        "read_level": "snippet",
        "read_via": "snippet",
        "status": "pending_page_read",
        "v1_case_id": "solidus-multichain",
        "notes": "Reclassified from B54 solidus-multichain per PROTOCOL_v2 Section 2 and R3",
    })
    # Step 2 Inca Digital PDF aggregate screen summary (39 insiders / 488 filtered traders)
    agg_list.append({
        "source_agg_ids": "NPR-036..038",
        "venue": "polymarket",
        "discloser_or_source": "Inca Digital",
        "disclosure_type": "screen_study",
        "statement": "Inca Digital 'Insider Detection on Polymarket' screened 488 traders (<=10 markets, >=$30,000 realized profit as of Nov 1, 2025) and classified 39 as insider traders across 12 top DCI markets.",
        "metric_or_n": "39 insiders / 488 screened",
        "period": "to 2025-11-01",
        "claim_date": "2025-11",
        "url": "https://app.beehiiv.com/downloads/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkltRmpPV0kzTUdVMExXWmhOekV0TkdGbE55MWlNalJpTFRnNE56RTJZak0yTVdVeFppST0iLCJleHAiOm51bGwsInB1ciI6ImRvd25sb2FkYWJsZS9kb3dubG9hZCJ9fQ--9c81407a59a35b49c8dd90b1c8b904a8b4a4f9c7a75ae1b8499c6143c33412e8",
        "read_level": "page",
        "read_via": "curl_pdf",
        "status": "verified",
        "v1_case_id": "inca-digital-39",
        "notes": "Opened via curl_pdf in Step 2; 24 full 40-hex wallets profiled in detail across s3.1-3.11 (p.7 table sums 39+448=487 vs 488 on p.2/p.5, logged in M-CX004)",
    })

    for i, arow in enumerate(agg_list, 1):
        arow["merged_agg_id"] = f"M-AGG{i:03d}"

    with (MERGED_DIR / "aggregate_disclosures.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=agg_cols)
        w.writeheader()
        w.writerows(agg_list)

    # ------------------------------------------------------------------
    # 5. CONTRADICTIONS (A-CX* + B-CX* + Step 3 M-CX*)
    # ------------------------------------------------------------------
    cx_cols = [
        "contradiction_id", "claim_id", "actor_case_id", "source_case_id",
        "field", "claimed_value", "observed_value", "evidence",
        "evidence_file", "phase", "found_utc",
    ]
    cx_rows: list[dict[str, str]] = []
    for r in cx_a:
        scid = r["case_id"]
        cx_rows.append({
            "contradiction_id": r["contradiction_id"],
            "claim_id": r["claim_id"],
            "actor_case_id": match_lookup.get(("A", scid), scid),
            "source_case_id": scid,
            "field": r["field"],
            "claimed_value": r["claimed_value"],
            "observed_value": r["observed_value"],
            "evidence": r["evidence"],
            "evidence_file": r["evidence_file"],
            "phase": r["phase"],
            "found_utc": r["found_utc"],
        })
    for r in cx_b:
        scid = r["case_id"]
        cx_rows.append({
            "contradiction_id": r["contradiction_id"],
            "claim_id": r["claim_id"],
            "actor_case_id": match_lookup.get(("B", scid), scid),
            "source_case_id": scid,
            "field": r["field"],
            "claimed_value": r["claimed_value"],
            "observed_value": r["observed_value"],
            "evidence": r["evidence"],
            "evidence_file": r["evidence_file"],
            "phase": r["phase"],
            "found_utc": r["found_utc"],
        })
    cx_rows.extend([
        {
            "contradiction_id": "M-CX001",
            "claim_id": "M-CL0002",
            "actor_case_id": "uk-chancellor-appointment-2026-07",
            "source_case_id": "a-uk-2026-chancellor-appointment-bets",
            "field": "event_date vs article dateline",
            "claimed_value": "Published at July 28, 2026 (article byline)",
            "observed_value": "morning of August 20 (article body text)",
            "evidence": "Direct curl read of TheLines article shows July 28, 2026 publication header alongside body sentence referencing bets on the morning of August 20.",
            "evidence_file": "https://www.thelines.com/uk/legal-betting/suspicious-bets-placed-on-john-healey-to-be-the-new-chancellor-hours-before-public-announcement/",
            "phase": "v2_merge",
            "found_utc": "2026-12-01T12:45:00Z",
        },
        {
            "contradiction_id": "M-CX002",
            "claim_id": "A-AGG14",
            "actor_case_id": "",
            "source_case_id": "A-AGG14",
            "field": "claim_date / period",
            "claimed_value": "2026-10 (search-snippet date in A-AGG14)",
            "observed_value": "2026-05-16 (Reuters dateline on opened ARY News page)",
            "evidence": "Direct curl read of ARY News syndicated Reuters article shows publication date May 16, 2026 covering Jan-May 2026 (>400 flagged trades).",
            "evidence_file": "https://arynews.tv/kalshi-faces-increased-scrutiny-over-trades",
            "phase": "v2_merge",
            "found_utc": "2026-12-01T12:45:00Z",
        },
        {
            "contradiction_id": "M-CX003",
            "claim_id": "B-CL0110",
            "actor_case_id": "tariff-decisions-2026",
            "source_case_id": "tariff-decisions-2026",
            "field": "subject / case linkage",
            "claimed_value": "Linked in B-CL0110 snippet to tariff-decisions-2026",
            "observed_value": "Full Fortune/AP Apr 23 2026 article covers 413M bets / >$100M staked on April 5-8 Iran war and ceasefire markets (no tariff market or specific insider allegation)",
            "evidence": "Step 2 direct curl read of NPR-052 Fortune/AP article (M-CL0020 logged as context on us-iran-ceasefire-2026-04-07).",
            "evidence_file": "https://fortune.com/2026/04/23/413-million-bets-with-over-100-million-at-stake-the-latest-polymarket-insider-trading-trump-controversy/",
            "phase": "v2_step2",
            "found_utc": "2026-12-02T01:30:00Z",
        },
        {
            "contradiction_id": "M-CX004",
            "claim_id": "M-CL0015",
            "actor_case_id": "inca-biden-dropout-2024-07",
            "source_case_id": "b-inca-biden-dropout-2024-07",
            "field": "internal PDF text discrepancies",
            "claimed_value": "Inca PDF p.17 Market rules states 'July 18, 2024'; p.2/p.5 state 488 traders; p.26 s3.10 states $34,429.94 profit",
            "observed_value": "Title/body say 'July 21, 2024' (actual Biden withdrawal date); p.7 table sums 39+448=487; $34,429.94 is identical to s3.6 Stossssssi profit on p.18",
            "evidence": "Direct pypdf text extraction of 30-page Inca Digital Beehiiv PDF (NPR-036..038).",
            "evidence_file": "https://app.beehiiv.com/downloads/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkltRmpPV0kzTUdVMExXWmhOekV0TkdGbE55MWlNalJpTFRnNE56RTJZak0yTVdVeFppST0iLCJleHAiOm51bGwsInB1ciI6ImRvd25sb2FkYWJsZS9kb3dubG9hZCJ9fQ--9c81407a59a35b49c8dd90b1c8b904a8b4a4f9c7a75ae1b8499c6143c33412e8",
            "phase": "v2_step2",
            "found_utc": "2026-12-02T01:30:00Z",
        },
    ])

    with (MERGED_DIR / "contradictions.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cx_cols)
        w.writeheader()
        w.writerows(cx_rows)

    # ------------------------------------------------------------------
    # 6. OVERLAP & PRIVACY / INTEGRITY VERIFICATION
    # ------------------------------------------------------------------
    def count_overlap(rows_sub: list[dict[str, str]]) -> dict:
        c = Counter(r["sweep_bucket"] for r in rows_sub if r["in_sweep_overlap"] == "true")
        return chapman_stats(c["A_only"], c["B_only"], c["both"])

    sw_all = count_overlap(actor_rows)
    sw_pos = count_overlap([r for r in actor_rows if r["is_positive"] == "true"])
    sw_new_all = count_overlap([r for r in actor_rows if r["dedupe_v1"] != "existing_v1_actor_case"])
    sw_new_pos = count_overlap([r for r in actor_rows if r["dedupe_v1"] != "existing_v1_actor_case" and r["is_positive"] == "true"])

    print("=== OVERLAP (SWEEP-PHASE ROWS ONLY) ===")
    print("All sweep actor_cases:       ", sw_all)
    print("Positive sweep actor_cases:  ", sw_pos)
    print("New+split sweep actor_cases: ", sw_new_all)
    print("New+split positive sweep:    ", sw_new_pos)

    pos_rows = [r for r in actor_rows if r["is_positive"] == "true"]
    print(f"\nTotal actor_cases={len(actor_rows)} | positives={len(pos_rows)} | non-positives={len(actor_rows)-len(pos_rows)}")
    print("Positives by grade:", dict(Counter(r["case_grade"] for r in pos_rows)))
    print("Positives by venue:", dict(Counter(r["venue"] for r in pos_rows)))
    print("Positives by event_type:", dict(Counter(r["event_type"] for r in pos_rows)))
    sf_counts = Counter(r["source_family"] for r in pos_rows)
    print("Positives by source_family:", dict(sf_counts))
    print("Positives by wallet_status:", dict(Counter(r["wallet_status"] for r in pos_rows)))
    print(f"Total claims={len(merged_claims)} | wallets={len(wallet_rows)} | aggregates={len(agg_list)} | contradictions={len(cx_rows)}")

    # Privacy check across EVERY CSV in dataset/v2/merged/ (excluding URL columns) using SHA-256 hashes only
    hashes = set(NAME_HASHES_PATH.read_text().splitlines()) if NAME_HASHES_PATH.exists() else set()
    extra_actor_hashes = {
        "42b5bf6a3fa51849bc05c7050141a81591133b5f470cdef4ff6628e1222ff0a1",
        "ffb622df7e9926a3b77284dcb024a2ca667e1c474dd644321e90a16330107519",
        "80fb65e296722c0ffe9240e1d7edcc63490ebc73b18dbde5000e6c4ccb360063",
        "a5412d7fca9299d102bd61f9f7c7787cfae055f6dd7323213f2167fe46d0ce5d",
        "fa1ba5c6f8f98332476af7324037940bd0d85da8cccea3f7249e226d0ba2561c",
        "5aedceeaf6c3e44b24504cf43568cd72fc2811b01219e9fcf68227d0e417f6f2",
        "8a3394e2c3114a591ddc8c46198510995b020ce4756509108d93109e33303641",
        "8ecb3601fc29d7ef39f25e072687f5e620c6ccdd1fafdfcc9d1583917918ad9b",
        "7f39a92bfb6c2e43ac4ce74c139c304188be0a3776871406a4f717b73cb0e698",
        "92ff140b3e0875dae5ea973e83f1f0c5e6de523348a1772f2ca1b596ba46b72b",
        "33f1ac9818eb1eb88c0156eada16bae1fc00fb98e89645aab3c084a86f66bc63",
        "819c1e0a334407ef9d2ef09859792a4ecb5affc10e6ffa5d291233a3ae36aa73",
        "a8a78b09ff1e0b3c73b26989bec02da90ef09de7a01e7784aab81d7a45b8cc07",
        "20246bb1bf5313e24f9bc9f020664a925d1e4c006e5baf09d0363b9cb457bdc2",
        "e126893893b45d63758e0828940a2b48b1f9fb8012531ae7f27c7c6ec8dbbbe7",
        "2cd921da338588b1fae3805c39c1e1299742e6e5544f6d3e735e922efd5fd234",
        "bb44bf07cf9a2db0554bba63a03d822c927deae77df101874496df5a6a3e896d",
        "1375a887a3c24321d5b345e0526d939556ea8ab20f17c2a205bd2ce652ad96f4",
        "41bc441fb8326e3d201a290ecfa81ccb9c7e033c5931337107cb7f7dece5bcc4",
        "7f05324720acf2530f39cd04712baaaa73781d49b3090f546d6ee482a1537f79",
        "208ad55e4c4200ca42a73ab260efd6df57efccc95aad25fe4d1f378e23a0acb6",
        "85a70bc9b5f557e89613081927ab4775977aaf623cacf83f149ba7ec0f94e12f",
        "591f92e979131fc6f58848f164c14a87b7d4065b2b2b069ec2605ee8830431b0",
        "a5ed602ee512bda8b2b18d6d4b06d6f176e7e3fb15a0cf5b23028b9849bd0d62",
        "0df2b318462f5a520d9afa4cc3de851e08302a52ebf0b9789a13132f34e2ab3a",
        "656636dc782296183d5eda3d897b3fd26383fcd8ddf247d5553f2d46898144e8",
        "61b2bbe8d77b50fd01a1691b1680a1e6cc49e6726599f08f2d6e163b53a5320b",
        "599792ddf8e510d5e8e5e5b82059a334c794c94937c8c838e0c04ea0cbcef50d",
        "45985cb0a2989d40fc9c24d312da0805e0cb6f25c9bb5f5ed291f2e398857bab",
        "4a955c76cf1e581b4981440c80ba7e518386ce82cc0cb3b19d15e96172ea92bb",
        "702cf5953f16ba99be933b4728b224988df800750430138c37590394ca2f5ee1",
        "d17108747e922613fe66bf5b0ec450801f513b92e91d7838f0b739df9f68ba98",
        "031ea04d3df0142f972bbaa6abc27a20b9e0e6bf4dec8ea526fa70c05276f416",
        "fdd8dd576392976ad322ee06a5519686bffb65e304c86205045106bb9155d205",
        "7928ee4c2dd369dace0c516e9d79009c8715d16d04484c317a546db0303a16b0",
    }
    all_hashes = hashes | extra_actor_hashes
    url_col_names = {"url", "post_url", "source_url", "evidence_file", "source1_url", "source2_url"}
    for csv_path in sorted(MERGED_DIR.glob("*.csv")):
        rows_check = load_csv(csv_path)
        tokens: set[str] = set()
        for r in rows_check:
            for k, v in r.items():
                if k in url_col_names:
                    continue
                # Market titles/slugs of public athletes/candidates (e.g. Ballon d'Or nominee Fabian Ruiz, already in v1 markets.csv) are allowed under PROTOCOL_v2 s8
                if csv_path.name == "market_map_v2.csv" and k in {"market_slug", "question"} and r.get("actor_case_id") == "ballon-dor-2026":
                    continue
                for tok in re.findall(r"[A-Za-z]{3,}", (v or "").lower()):
                    tokens.add(tok)
        hash_hits = sorted(t for t in tokens if hashlib.sha256(t.encode()).hexdigest() in all_hashes)
        if hash_hits:
            raise AssertionError(f"Privacy check failed in {csv_path.name}: hash_hits={hash_hits}")
    print("Privacy check PASSED across all merged CSVs (0 hash hits).")


if __name__ == "__main__":
    main()

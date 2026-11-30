"""A62: group the markets covered by the event-time verification by what they resolve on (market question type), from the
question text only, before any source is read. Writes logs/event_time_verification_markets.csv.
Usage: python3 build/v1/a62_groups.py"""
import os, re
import pandas as pd

D = os.path.join(os.path.dirname(__file__), "..", "..")
mk = pd.read_csv(os.path.join(D, "data", "markets.csv"), dtype=str, keep_default_na=False)
p = mk[(mk.t_news_reliable == "true") & (mk.t_news_market_method == "case_time") & (mk.t_news_precise_precision != "day_fallback")
       & (mk.t_news_precise_verified == "pending")].copy()
# A36: a shared market takes its cut from its source case; only times that are a sourced precise time of that case are in scope
src_prec = mk.drop_duplicates("case_id").set_index("case_id").t_news_precise_precision
p = p[p.t_news_market_source_case.map(src_prec) != "day_fallback"]
# (current cut, question pattern) -> (verification_id, market question type, what it resolves on)
RULES = [
    ("2023-03-16T13:00:00Z", r"Arbitrum airdrop", "V01", "airdrop by date", "the Arbitrum airdrop (its official announcement fixes the date)"),
    ("2024-01-10T20:50:00Z", r"Bitcoin ETF approved", "V02", "approval by date", "SEC approval of spot bitcoin ETFs"),
    ("2024-10-01T15:57:00Z", r"Iran strike on Israel", "V03", "strike by date / today", "an Iranian strike on Israel (the 2024-10-01 missile attack)"),
    ("2025-05-08T17:25:00Z", r"(?i)be the next pope", "V04", "identity of the next pope", "the name of the elected pope"),
    ("2025-05-08T17:25:00Z", r"no new pope be elected", "V05", "pope elected by date", "the election of a pope (white smoke)"),
    ("2025-06-13T00:00:00Z", r"military action against Iran", "V06", "Israeli military action by date", "the first Israeli strikes on Iran (Operation Rising Lion)"),
    ("2025-06-13T00:00:00Z", r"Israel strike on Iran on June", "V07", "Israeli strike on a named later day", "an Israeli strike on Iran on that calendar day (June 14-30)"),
    ("2025-06-21T23:50:00Z", r"US military action against Iran", "V08", "US military action by date", "the US strikes on Iranian nuclear sites"),
    ("2025-10-10T09:00:00Z", r"Nobel Peace Prize", "V09", "Nobel Peace Prize laureate", "the announced 2025 Nobel Peace Prize laureate"),
    ("2025-11-18T16:00:00Z", r"Gemini 3\.0 be released", "V10", "release by / on date", "the public release of Gemini 3"),
    ("2026-01-03T05:30:00Z", r"^Maduro out", "V11", "Maduro out by date", "Maduro ceasing to be in power (his capture)"),
    ("2026-01-03T05:30:00Z", r"US forces in Venezuela|US x Venezuela military engagement", "V12", "US military action in Venezuela by date", "US military strikes or forces in Venezuela"),
    ("2026-02-26T14:16:00Z", r"accused of insider trading", "V13", "company accused of insider trading", "ZachXBT's published accusation (naming Axiom)"),
    ("2026-02-28T06:15:00Z", r"^US strikes Iran by", "V14", "US strike on Iran by date", "the first US strikes on Iran (2026-02-28)"),
    ("2026-02-28T06:15:00Z", r"^Khamenei out", "V15", "Khamenei out by date", "Khamenei ceasing to be Supreme Leader (his reported death)"),
    ("2026-02-28T06:15:00Z", r"US x Iran ceasefire by March (2|6|15)\?", "V16", "ceasefire by an early-March date", "a US-Iran ceasefire"),
    ("2026-04-07T22:00:00Z", r"US x Iran ceasefire", "V17", "ceasefire by date", "the US-Iran two-week ceasefire (Trump's post accepting it)"),
]
rows = []
for r in p.itertuples():
    hit = [x for x in RULES if x[0] == r.t_news_market_utc and re.search(x[1], r.question)]
    assert len(hit) == 1, (r.case_id, r.question, r.t_news_market_utc, len(hit))
    _, _, vid, qtype, fact = hit[0]
    rows.append(dict(verification_id=vid, condition_id=r.condition_id, case_id=r.case_id, t_news_market_utc=r.t_news_market_utc,
                     market_question_type=qtype, resolves_on=fact))
out = pd.DataFrame(rows).sort_values(["verification_id", "case_id", "condition_id"])
out.to_csv(os.path.join(D, "logs", "event_time_verification_markets.csv"), index=False)
print(len(out), "market rows,", out.condition_id.nunique(), "markets,", out.t_news_market_utc.nunique(), "times,", out.case_id.nunique(), "cases")
print(out.groupby(["verification_id", "t_news_market_utc", "market_question_type"]).agg(rows=("condition_id", "size"), markets=("condition_id", "nunique")).to_string())

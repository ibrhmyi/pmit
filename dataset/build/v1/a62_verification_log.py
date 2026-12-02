"""A62: writes logs/event_time_verification.csv from the sources recorded below (search-result text, note to A62). Usage: python3 build/v1/a62_verification_log.py"""
import pandas as pd
A = "2026-11-30T21:00:00Z"
g = pd.read_csv("logs/event_time_verification_markets.csv")
meta = g.groupby("verification_id").agg(cases=("case_id", lambda s: ";".join(sorted(set(s)))), n_markets=("condition_id", "nunique"),
        market_question_type=("market_question_type", "first"), resolves_on=("resolves_on", "first"), current_cut_utc=("t_news_market_utc", "first"))
# (vid, role, verified_utc, precision, stated, url, quote<=15 words)
S = [
 ("V01","cited","2023-03-16T13:00:00Z","minute","article stamp 9:00 AM EDT","https://www.theblock.co/news/ecosystems/2023-03-16-arbitrums-long-awaited-airdrop-to-go-live-next-week-with-self-executing-dao-220486","Arbitrum's long-awaited airdrop to go live next week (dated March 16, 2023, 9:00AM EDT)"),
 ("V01","independent","2023-03-16T13:00:00Z","minute","article stamp 9:00 AM ET","https://fortune.com/crypto/2023/03/16/arbitrum-ethereum-arb-airdrop-dao-layer-3-arbitrum-orbit-offchain-labs/","March 16, 2023, 9:00 AM ET"),
 ("V02","cited","2024-01-10T20:50:00Z","minute","article stamp 3:50 PM ET","https://fortune.com/crypto/2024/01/10/sec-bitcoin-etfs-gary-gensler-blackrock-fidelity-hacking/","January 10, 2024, 3:50 PM ET"),
 ("V02","independent","2024-01-10T20:55:00Z","minute","article stamp 3:55 PM EST","https://www.theblock.co/post/271324/the-sec-said-it-has-approved-proposals-for-spot-bitcoin-etfs-on-an-accelerated-basis","SEC approves 11 spot bitcoin ETFs (January 10, 2024, 3:55PM EST)"),
 ("V02","independent","2024-01-10T21:00:00Z","hour","before 4 p.m. ET","https://www.etf.com/sections/news/spot-bitcoin-etf-wins-sec-approval","the order went public before 4 p.m. today"),
 ("V03","cited","2024-10-01T15:57:00Z","hour","article 21:27 IST (US warning of an imminent attack, not the strike)","https://businessinsider.in/international/news/iran-is-preparing-an-imminent-ballistic-missile-attack-against-israel-us-official/amp_articleshow/113858463.cms","Iran is preparing an imminent ballistic missile attack against Israel: US official"),
 ("V03","independent","2024-10-01T16:30:00Z","quarter_hour","around 7:30 p.m. Israel time (UTC+3), Reuters via Fortune","https://fortune.com/2024/10/01/iran-israel-ballistic-missiles-attack/","Iran launched an aerial attack against Israel around 7:30 p.m. local time"),
 ("V04","cited","2025-05-08T17:25:00Z","quarter_hour","about 7:25 p.m. Rome (UTC+2)","https://www.catholicnewsagency.com/news/263913/breaking-habemus-papam-white-smoke-rises-from-chimney-of-sistine-chapel","Peter's Basilica at approximately 7:25 p.m. local time"),
 ("V04","independent","2025-05-08T17:13:00Z","minute","7.13 p.m. Rome (SIR, Italian bishops' news agency)","https://www.agensir.it/?p=1457459","At 7.13 p.m., the cardinal protodeacon, Dominique Mamberti, made the solemn announcement"),
 ("V04","independent","2025-05-08T17:13:00Z","minute","7:13 p.m. Rome, 65 minutes after the white smoke","https://www.omnesmag.com/en/news/cardinal-prevost-is-the-new-pope-he-will-be-called-leon-xiv/","balcony at 7:13 p.m., 65 minutes after the white smoke"),
 ("V04","independent","2025-05-08T17:14:00Z","minute","7.14 p.m. Rome","https://www.americamagazine.org/faith/2025/05/08/white-smoke-new-pope-elected-250626/","At 7.14 p.m. Rome time ... Mamberti, 73, came to the central balcony"),
 ("V04","independent","2025-05-08T17:19:00Z","minute","Vatican News page stamp 19:19 Rome","https://www.vaticannews.va/en/pope/news/2025-05/cardinal-elected-pope-papal-name.print.html","Leo XIV is the new Pope"),
 ("V05","cited","2025-05-08T16:07:00Z","quarter_hour","white smoke 6:07 p.m. Rome (cited row's note)","https://www.ewtnnews.com/vatican/breaking-habemus-papam-white-smoke-rises-from-chimney-of-sistine-chapel","BREAKING: Habemus papam! White smoke rises from chimney of Sistine Chapel"),
 ("V05","independent","2025-05-08T16:07:00Z","minute","6:07 p.m. local (AP)","https://www.durangoherald.com/?p=247640","white smoke ... at 6:07 p.m. local time"),
 ("V05","independent","2025-05-08T16:08:00Z","minute","around 6:08 p.m. (1608 GMT), Reuters","https://interaksyon.philstar.com/?p=296012","around 6:08 p.m. (1608 GMT)"),
 ("V06","cited","2025-06-13T00:00:00Z","hour","about 03:00 Israel time (UTC+3)","https://www.fpri.org/article/2026/03/rising-lions-air-offensive-part-i/","Rising Lion's Air Offensive, Part I (cited row: about 03:00 Israel time)"),
 ("V06","independent","2025-06-12T23:30:00Z","hour","around 3 a.m. Tehran time (UTC+3:30), NPR","https://www.npr.org/2025/06/12/nx-s1-5431956/israel-strikes-iran-and-braces-for-retaliation","blasts were heard in the capital Tehran around 3am local time"),
 ("V06","independent","2025-06-13T00:00:00Z","hour","approximately 3 a.m. Israel time, sirens with the announcement","https://www.ibtimes.com/israeli-defense-minister-yisrael-katz-declares-state-emergency-amid-imminent-iranian-attack-3775490","at approximately three in the morning on June 13, sirens sounded"),
 ("V07","cited","2025-06-13T00:00:00Z","hour","first wave, 2025-06-13 (not the named later day)","https://www.fpri.org/article/2026/03/rising-lions-air-offensive-part-i/","Rising Lion's Air Offensive, Part I"),
 ("V07","independent","2025-06-14T00:00:00Z","day","question names a calendar day June 14-30; no report of a strike on that day can precede it","https://www.criticalthreats.org/analysis/iran-update-special-edition-israeli-strikes-on-iran-june-13-2025-200pm-et","the opening volley in a weekslong air campaign"),
 ("V08","cited","2025-06-21T23:50:00Z","minute","16:50 Pacific, Truth Social post log","https://www.presidency.ucsb.edu/documents/truth-social-posts-june-21-2025","We have completed our very successful attack on the three Nuclear sites"),
 ("V08","independent","2025-06-21T23:50:00Z","minute","7:50 p.m. ET, NBC News","https://www.nbcnews.com/politics/national-security/us-strikes-iranian-nuclear-site-trump-says-rcna213781","Trump first announced the strikes on Truth Social at 7:50 p.m. ET"),
 ("V09","cited","2025-10-10T09:00:00Z","minute","11:00 Oslo (UTC+2), scheduled announcement","https://www.nobelprize.org/prizes/peace/2025/press-release/","The Norwegian Nobel Committee has decided to award the Nobel Peace Prize for 2025"),
 ("V09","independent","2025-10-10T09:00:00Z","minute","11:00 am (0900 GMT), Gulf News","https://gulfnews.com/amp/story/world%2Famericas%2Fvenezuelas-maria-corina-machado-wins-nobel-peace-prize-2025-trump-misses-out-1.500301963","will be announced at 11:00 am (0900 GMT) in Oslo"),
 ("V09","independent","2025-10-10T09:00:00Z","minute","10am Irish time, RTE","https://www.rte.ie/news/world/2025/1010/1537809-nobel-peace-prize","announcement at the Nobel Institute in Oslo at 10am Irish time"),
 ("V10","cited","2025-11-18T16:00:00Z","minute","article stamp 11:00 AM ET","https://fortune.com/2025/11/18/google-releases-gemini-3-ai-model-search-ai-overviews/","November 18, 2025, 11:00 AM ET"),
 ("V10","independent","2025-11-18T16:00:00Z","minute","article stamp 11:00 AM ET","https://www.androidauthority.com/google-gemini-3-0-release-3616745/","Nov 18, 2025 — 11:00 AM ET"),
 ("V10","independent","2025-11-18T16:00:00Z","minute","Semafor, 11 a.m. ET","https://www.semafor.com/article/11/18/2025/google-releases-highly-anticipated-gemini-3","Google releases highly anticipated Gemini 3"),
 ("V11","cited","2026-01-03T05:30:00Z","quarter_hour","explosions about 1:30 a.m. Caracas (UTC-4); not Maduro's capture","https://eldiario.com/2026/01/03/reportan-explosiones-en-varias-zonas-de-caracas/","Los primeros reportes de explosiones iniciaron alrededor de la 1:30 am"),
 ("V11","independent","2026-01-03T09:21:00Z","minute","Truth Social post 4:21 a.m. ET (capture announced), Axios","https://www.axios.com/2026/01/03/trump-says-us-captured-venezuelan-president-nicolas-maduro","Trump posted the news on Truth Social at 4:21am ET"),
 ("V11","independent","2026-01-03T09:21:00Z","minute","4:21 a.m. ET, Talking Points Memo","https://talkingpointsmemo.com/news/trump-says-us-has-captured-venezuelas-president-maduro","Trump's full Truth Social post from 4:21 a.m. ET"),
 ("V12","cited","2026-01-03T05:30:00Z","quarter_hour","about 1:30 a.m. Caracas (UTC-4)","https://eldiario.com/2026/01/03/reportan-explosiones-en-varias-zonas-de-caracas/","Los primeros reportes de explosiones iniciaron alrededor de la 1:30 am"),
 ("V12","independent","2026-01-03T05:50:00Z","minute","approximately 1:50 a.m. local (CNN, via Tasnim)","https://www.tasnimnews.ir/en/news/2026/01/03/3486618/explosions-heard-in-caracas-amid-us-tensions/amp","The first blast was recorded at approximately 1:50 am local time"),
 ("V12","independent","2026-01-03T06:00:00Z","hour","around 2 a.m. local (AP)","https://abc7.com/post/least-7-explosions-low-flying-aircraft-are-heard-venezuelas-caracas/18345463/","at least seven explosions and low-flying aircraft were heard around 2 a.m."),
 ("V13","cited","2026-02-26T14:16:00Z","minute","article stamp 9:16 AM EST","https://www.theblock.co/news/ecosystems/2026-02-26-zachxbt-investigation-into-alleged-employee-insider-trading-391423","ZachXBT names Axiom in investigation into alleged employee insider trading"),
 ("V13","independent","2026-02-26T13:41:04Z","minute","primary record: X status id 2027016064534757659 decodes to 13:41:04 UTC (page shows 5:41 AM, Pacific)","https://x.com/zachxbt/status/2027016064534757659","1/ Meet @WheresBroox (Broox Bauer), one of the multiple @AxiomExchange employees"),
 ("V14","cited","2026-02-28T06:15:00Z","quarter_hour","about 1:15 a.m. ET","https://www.opb.org/article/2026/02/28/what-to-know-about-the-new-us-israel-attacks-on-iran","What to know about the new US-Israel attacks on Iran"),
 ("V14","independent","2026-02-28T06:15:00Z","quarter_hour","first blasts around 9:45 a.m. Tehran (UTC+3:30), Al Jazeera citing Eqtesad News","https://www.aljazeera.com/news/2026/2/28/explosions-in-downtown-tehran-smoke-seen-rising","first blasts were heard near Khamenei's compound ... at around 9:45am"),
 ("V14","independent","2026-02-28T07:02:00Z","minute","Israel's announcement, page stamp 09:02 Kyiv (UTC+2)","https://www.pravda.com.ua/eng/news/2026/02/28/8023225","Israel attacks Iran and Hezbollah in Lebanon, imposes state of emergency"),
 ("V15","cited","2026-02-28T06:15:00Z","quarter_hour","the strike; Khamenei's death reported later","https://www.opb.org/article/2026/02/28/what-to-know-about-the-new-us-israel-attacks-on-iran","What to know about the new US-Israel attacks on Iran"),
 ("V15","independent","2026-02-28T12:00:00Z","day","death first claimed later on 2026-02-28 (senior Israeli official); Iranian state TV confirmed on 2026-03-01","https://www.irishtimes.com/world/2026/02/28/irans-supreme-leader-ali-khameini-is-dead-senior-israeli-official-claims/","no official confirmation from Iranian sources of Ayatollah Ali Khamenei's death"),
 ("V15","independent","2026-03-01T00:00:00Z","day","Iranian state TV confirmation, 2026-03-01","https://www.bloomberg.com/news/articles/2026-03-01/iran-state-tv-confirms-khamenei-s-death","Iran State TV Confirms Khamenei's Death"),
 ("V16","cited","2026-02-28T06:15:00Z","quarter_hour","the strike, not a ceasefire","https://www.opb.org/article/2026/02/28/what-to-know-about-the-new-us-israel-attacks-on-iran","What to know about the new US-Israel attacks on Iran"),
 ("V16","independent","2026-04-07T22:00:00Z","window","the first ceasefire was accepted on 2026-04-07, after every early-March deadline","https://fortune.com/2026/04/07/trump-agrees-2-week-ceasefire-says-iran-has-proposed-a-workable-10-point-peace-plan/","Trump agrees to 2-week ceasefire, says Iran has proposed a workable 10-point peace plan"),
 ("V17","cited","2026-04-07T22:00:00Z","window","90 minutes to under two hours before the 8 p.m. EDT deadline","https://aljazeera.com/news/2026/4/7/trump-suspends-iran-bombing-for-two-weeks-following-dire-threats","Trump suspends Iran bombing for two weeks following dire threats"),
 ("V17","independent","2026-04-07T22:30:00Z","quarter_hour","90 minutes before the 8 p.m. EDT deadline","https://virginiamercury.com/2026/04/07/repub/trump-threatens-a-whole-civilization-will-die-in-iran-schumer-calls-him-extremely-sick/","accepted the ceasefire just 90 minutes before his threatened deadline"),
 ("V17","independent","2026-04-07T22:00:00Z","window","less than two hours before the deadline (Reuters, via The Star)","https://www.thestar.com.my/news/world/2026/04/08/trump-says-he-has-agreed-to-two-week-ceasefire-with-iran","less than two hours before his deadline"),
]
V = {  # verdict, verified (earliest credible) time, note
 "V01": ("confirm", "2023-03-16T13:00:00Z", ""),
 "V02": ("confirm", "2024-01-10T20:50:00Z", "a false approval was posted from the hacked SEC X account on 2024-01-09; the real order came 2024-01-10"),
 "V03": ("confirm", "2024-10-01T16:30:00Z", "the attack itself was first reported about 16:30 UTC, inside the cut's hour; the cut (15:57) is an earlier US warning of an imminent attack, so it is conservative"),
 "V04": ("earlier", "2025-05-08T17:13:00Z", "the cut was the balcony time; the name was announced at about 19:13 Rome (17:13 UTC)"),
 "V05": ("earlier", "2025-05-08T16:07:00Z", "white smoke (a pope elected) at 18:07 Rome (16:07 UTC), 78 minutes before the cut"),
 "V06": ("earlier", "2025-06-12T23:30:00Z", "first Tehran explosions about 03:00 Tehran time (23:30 UTC on 12 June), before Israel's 03:00 Israel-time announcement; the day cut moves to 2025-06-12 (A61)"),
 "V07": ("later", "2025-06-14T00:00:00Z", "these daily markets resolve on a strike on a named day June 14-30, which can only be reported on or after that day; cut kept (an early cut only drops pre-news trades)"),
 "V08": ("confirm", "2025-06-21T23:50:00Z", ""),
 "V09": ("confirm", "2025-10-10T09:00:00Z", "scheduled announcement"),
 "V10": ("confirm", "2025-11-18T16:00:00Z", "no earlier credible report of the public release found"),
 "V11": ("later", "2026-01-03T09:21:00Z", "Maduro's capture was first reported in Trump's 04:21 ET post; the cut (05:30 UTC, the first explosions) is kept"),
 "V12": ("confirm", "2026-01-03T05:30:00Z", "explosions first reported about 01:30 Caracas; attribution to the US came later that morning"),
 "V13": ("earlier", "2026-02-26T13:41:00Z", "taken at the minute (13:41:04 truncated); ZachXBT's thread naming Axiom is dated 13:41:04 UTC by its X status id, 35 minutes before The Block's 14:16 article"),
 "V14": ("confirm", "2026-02-28T06:15:00Z", "first blasts 09:45 Tehran = 06:15 UTC; US participation was stated within hours"),
 "V15": ("later", "2026-02-28T12:00:00Z", "the death was first claimed later on 28 February (Israeli official, time not stated) and confirmed by Iranian state TV on 1 March; cut kept"),
 "V16": ("later", "2026-04-07T22:00:00Z", "no US-Iran ceasefire before the April 7 acceptance; these early-March markets resolved No; cut kept"),
 "V17": ("confirm", "2026-04-07T22:00:00Z", "sources give 90 minutes to under two hours before the 20:00 EDT deadline, i.e. 22:00-22:30 UTC, the cut's window"),
}
# v1.5.1 (documentation fix (c) under A65; logs/review_v15.md section 2): the lead's later independent checks, recorded as an audit
# note; verdicts and cuts are unchanged. Full pages were read by the lead (HTTP 200), not by this build (search-result text only).
AUDIT = {
 "V04": "lead audit 2026-12-01: full pages read (HTTP 200): omnesmag.com 'At 7:13 p.m., 65 minutes after the white smoke'; americamagazine.org 'At 7.14 p.m. Rome time'; vaticannews.va page stamp 19:19 Rome; confirms 17:13 UTC",
 "V05": "lead audit 2026-12-01: full pages read: ewtnnews.com (HTTP 200) '6:09 p.m. Rome'; interaksyon.philstar.com / Reuters (HTTP 200) 'around 6:08 p.m. (1608 GMT)'; durangoherald.com 404; cut 16:07 UTC is 1-2 min before, no leakage",
 "V06": "lead audit 2026-12-01: full page read: npr.org (HTTP 200) 'Blasts were heard in the capital Tehran around 3am local time' = 23:30 UTC on 12 June (IRST UTC+3:30); confirms",
 "V13": "lead audit 2026-12-01: X Snowflake id decode of 2027016064534757659: (id >> 22) + 1288834974657 ms = 2026-02-26T13:41:04.579Z, truncated to 13:41Z; confirms",
}
rows = []
for vid, role, t, prec, stated, url, q in S:
    assert len(q.split()) <= 15, (vid, q)
    m = meta.loc[vid]; verdict, tv, note = V[vid]
    rows.append(dict(verification_id=vid, cases=m.cases, market_question_type=m.market_question_type, resolves_on=m.resolves_on, n_markets=m.n_markets,
                     current_cut_utc=m.current_cut_utc, source_role=role, source_time_utc=t, source_time_precision=prec, source_time_stated=stated,
                     url=url, quote=q, accessed_utc=A, evidence_via="search_result_text", verified_time_utc=tv, verdict=verdict,
                     new_cut_utc=tv if verdict == "earlier" else m.current_cut_utc, note=note, audit_note=AUDIT.get(vid, "")))
out = pd.DataFrame(rows)
for vid, g2 in out.groupby("verification_id"):
    assert (g2.source_role == "cited").sum() == 1 and (g2.source_role == "independent").sum() >= 1, vid
out.to_csv("logs/event_time_verification.csv", index=False)
print(out.drop_duplicates("verification_id")[["verification_id", "current_cut_utc", "verified_time_utc", "verdict", "n_markets"]].to_string())

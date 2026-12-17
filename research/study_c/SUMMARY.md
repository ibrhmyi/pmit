# Study (c) — Allegation reliability

These are public allegations, not findings of guilt. A trade record verifies trading, not intent.

| Sample | Groups | Cases | Claims | Wallet rows | Contradiction rows | Numeric amounts | Missing source family (cases) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| full | 97 | 111 | 280 | 308 | 40 | 178 | 39 |
| excl_dominant | 95 | 105 | 250 | 224 | 33 | 161 | 36 |

Estimates are equal-weighted across connected case groups; brackets are 95% cluster-bootstrap intervals (2,000 draws). Parentheses give eligible groups/cases/claims and, for rates, the raw numerator/denominator. Wallet claim counts include only linked claims. Rates at boundaries and strata with fewer than six groups should not be read as precise.

| Metric | Full | Excluding the two dominant clusters |
| --- | --- | --- |
| Claims with any contradiction | 9.0% [4.7%, 14.2%] (91/105/280; 27/280 rows) | 8.8% [4.6%, 14.2%] (89/99/250; 22/250 rows) |
| Cases with any contradiction | 20.0% [12.7%, 27.8%] (97/111/280; 26/111 rows) | 18.8% [11.4%, 26.8%] (95/105/250; 22/105 rows) |
| Timing contradiction (claims) | 4.6% [1.6%, 8.5%] (91/105/280; 15/280 rows) | 4.4% [1.4%, 8.3%] (89/99/250; 11/250 rows) |
| Amount contradiction (claims) | 3.2% [0.6%, 6.5%] (91/105/280; 10/280 rows) | 3.3% [0.7%, 6.8%] (89/99/250; 9/250 rows) |
| Trade_window contradiction (claims) | 0.3% [0.0%, 0.8%] (91/105/280; 3/280 rows) | 0.4% [0.0%, 0.9%] (89/99/250; 3/250 rows) |
| Other contradiction (claims) | 1.1% [0.0%, 2.8%] (91/105/280; 3/280 rows) | 1.1% [0.0%, 2.8%] (89/99/250; 2/250 rows) |
| Suspected wallets trade confirmed | 98.2% [94.9%, 100.0%] (29/34/64; 156/169 rows) | 98.5% [95.4%, 100.0%] (27/30/55; 80/85 rows) |
| Directional pre-news (reliable-cut wallets) | 86.1% [71.9%, 97.9%] (20/25/54; 142/159 rows) | 85.2% [68.5%, 98.6%] (18/21/45; 67/75 rows) |
| Alleged side matched (mappable wallets) | 86.7% [71.1%, 98.7%] (15/20/48; 104/128 rows) | 86.1% [68.1%, 100.0%] (13/16/39; 34/44 rows) |
| Alleged side matched (mappable directional wallets) | 95.4% [88.7%, 100.0%] (14/19/46; 104/113 rows) | 95.2% [86.9%, 100.0%] (12/15/37; 34/38 rows) |
| Multi-claim cases with amount disagreement | 53.7% [39.6%, 67.0%] (45/50/225; 28/50 rows) | 51.6% [37.6%, 65.1%] (43/46/197; 24/46 rows) |
| Stance: alleges | 84.4% [77.5%, 90.9%] (91/105/280; 243/280 rows) | 84.1% [77.0%, 90.6%] (89/99/250; 214/250 rows) |
| Stance: disputes | 2.0% [0.0%, 4.8%] (91/105/280; 5/280 rows) | 2.0% [0.0%, 5.0%] (89/99/250; 5/250 rows) |
| Stance: clears | 2.9% [0.2%, 6.5%] (91/105/280; 5/280 rows) | 3.0% [0.2%, 6.5%] (89/99/250; 5/250 rows) |
| Stance: confirms | 3.4% [0.9%, 6.5%] (91/105/280; 15/280 rows) | 3.4% [0.8%, 6.7%] (89/99/250; 15/250 rows) |
| Stance: context | 5.4% [1.5%, 10.3%] (91/105/280; 8/280 rows) | 5.4% [1.5%, 10.5%] (89/99/250; 7/250 rows) |
| Stance: neutral | 1.9% [0.3%, 4.1%] (91/105/280; 4/280 rows) | 2.0% [0.3%, 4.2%] (89/99/250; 4/250 rows) |
| Ex ante among timed claims | 25.7% [7.6%, 45.7%] (14/22/39; 10/39 rows) | 23.9% [3.3%, 47.2%] (12/17/26; 5/26 rows) |
| Ex post among timed claims | 74.3% [54.3%, 92.4%] (14/22/39; 29/39 rows) | 76.1% [52.8%, 96.7%] (12/17/26; 21/26 rows) |
| Ex ante, on resolution day | 10.7% [2.1%, 22.6%] (14/22/39; 7/39 rows) | 7.2% [0.0%, 20.0%] (12/17/26; 3/26 rows) |
| Ex ante, earlier UTC day | 15.0% [0.0%, 35.7%] (14/22/39; 3/39 rows) | 16.7% [0.0%, 41.7%] (12/17/26; 2/26 rows) |
| Untimed claims (all claims) | 92.4% [87.5%, 96.4%] (91/105/280; 241/280 rows) | 93.3% [88.3%, 97.2%] (89/99/250; 224/250 rows) |
| Type-matched mean log ratio | -0.036 [-0.159, 0.042] (16/16/18) | -0.042 [-0.183, 0.047] (14/14/16) |
| Type-matched mean relative error | 0.060 [0.007, 0.145] (16/16/18) | 0.068 [0.007, 0.154] (14/14/16) |
| Type-matched error >10% | 12.5% [0.0%, 31.2%] (16/16/18; 2/18 rows) | 14.3% [0.0%, 35.7%] (14/14/16; 2/16 rows) |
| Type-matched error >50% | 6.2% [0.0%, 18.8%] (16/16/18; 1/18 rows) | 7.1% [0.0%, 21.4%] (14/14/16; 1/16 rows) |
| Type-matched observed lower (overstatement) | 68.8% [43.8%, 87.5%] (16/16/18; 13/18 rows) | 71.4% [50.0%, 92.9%] (14/14/16; 12/16 rows) |
| Type-matched observed higher (understatement) | 31.2% [12.5%, 56.2%] (16/16/18; 5/18 rows) | 28.6% [7.1%, 50.0%] (14/14/16; 4/16 rows) |
| Legacy closest error >10% (observed denominator) | 15.5% [2.4%, 31.0%] (21/24/33; 5/33 rows) | 15.8% [0.0%, 31.6%] (19/20/28; 4/28 rows) |
| Run 7 flagged closest error >50% (observed denominator) | 37.5% [0.0%, 75.0%] (4/5/5; 2/5 rows) | 16.7% [0.0%, 50.0%] (3/4/4; 1/4 rows) |

## Coverage and interpretation

| Venue stratum | Full case view | Full claim view | Excluding dominant case view | Excluding dominant claim view |
| --- | ---: | ---: | ---: | ---: |
| polymarket_verifiable | 29/35/134 | 28/33/65 | 27/31/106 | 26/29/56 |
| polymarket_unmapped | 46/49/74 | 61/73/151 | 45/47/72 | 59/67/130 |
| kalshi_only | 19/19/46 | 15/15/48 | 19/19/46 | 15/15/48 |
| other_non_polymarket | 3/3/12 | 3/3/12 | 3/3/12 | 3/3/12 |
| mixed_or_unspecified | 5/5/14 | 4/4/4 | 5/5/14 | 4/4/4 |

Venue cells give groups/cases/claims. Case and claim venue assignments use their own platform and mappings; their columns are not nested samples.

- Polymarket verification requires a Polymarket platform plus a mapped market and wallet (known claim-to-wallet link for claim rows); mixed venues enter the verifiable stratum only for the mapped Polymarket component. Kalshi and other non-Polymarket wallets are structurally unobservable here. Unmapped and unspecified are not failures.
- Rates count any recorded row, not necessarily a refuted allegation or independent validation. Category precedence is amount, trade window, timing (including t_news_precise), other. Claim and case counts use their own direct release keys, retaining one inconsistent case linkage as recorded.
- One row per suspected case-wallet. Pre-news uses the standard-design positive directional episodes at precise reliable cuts; denominator is wallets in cases with at least one such mapped market. Overall match uses is_alleged_position and a case with at least one usable allegation mapping; source-class and claim-grade matching require wallet links and a mapped market/side for a claim in that stratum. A wallet can belong to several strata; n_claims counts distinct linked claims, not all claims in the wallet cases. No episode is a nondetection in eligible wallets, not proof there was no pre-news trading. The released suspected-side episodes depend on release wallet labels, which themselves require trade confirmation. No unconfirmed suspected wallet has a claim link in this release; claim-grade and class confirmation rates therefore describe linkable wallets, not every allegation.
- Typed checks match stake with buys or explicit profit with net PnL. They are scope-limited rather than forensic checks: source periods, market universes, economic sides, and PnL treatment can differ. A reviewed claim's expected episode wallet count and single mapped market must be covered in full. Settled-token PnL is the release's sells minus buys plus value of winning shares at settlement, not a redemption receipt. The case-wallet and episode reference comparisons are exploratory and can compare unlike amounts. Case CSV rows average checks, never sum allegations. The original Run 7 closest-of-six denominator was the claim; the new error denominator is observed USD. The full legacy log includes unflagged rows, preventing a flags-only denominator; its closest numbers are not necessarily type-matched. Nonpositive observations are counted separately, not used in log/relative errors. Recorded amount rows may document scope/type corrections or source disagreements rather than on-chain discrepancy; non-comparable text is not coerced to numeric.
- Disagreement is the case flag among cases with at least two claims, not independently verified source disagreement. Timing is relative to market resolution, not to the news cutoff. On the resolution day, day precision cannot establish intra-day order. Rates are reported both over all claims and conditional on assigned timing.

Panel A contrasts trade confirmation for linkable suspected wallets with recorded contradictions for all claims. Panel B plots each positive type-matched comparison; hollow points are removed in the sensitivity split. The ±10% band uses observed USD as the denominator.

Privacy verification: `common.check_no_personal_names` returned 0 hits on the script, generated text outputs, and figure labels.

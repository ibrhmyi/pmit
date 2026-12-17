# A72 Round 2

The merged Round 1 audit at `f1d575c` is the comparison baseline.
Round 2 reopens 92 `single_source` rows and 76 `no_public_time` rows;
the frozen `(case_id, condition_id)` scope and question groups do not change.
Prioritize the award-winner, Federal Reserve nomination and pardon groups.

Read the question and review primary records, full publications, and archived
copies without consulting market outcomes, prices, fills, or trades. For a
public post with a Snowflake ID, check that the post actually states the
predicate before using its decoded creation time. Establish the earliest
credible public report before looking for a second independent publisher
that corroborates the same fact and time at the stated precision. Keep
failed retrievals and searches in the research log rather than treating
them as evidence that no report exists. Check whether A71 W067 covers any
of the frozen A72 keys.

## Search log and dispositions

The ten entries below account for all 168 reopened case-market rows.

| Group | Rows | Sources reviewed and result |
| --- | ---: | --- |
| U001: men's Ballon d'Or winner | 89 | Multilingual searches found a 22:47 GMT [Flashscore paragraph](https://www.flashscore.co.uk/news/ballon-d-or-ceremony-live-harry-kane-lamine-yamal-kylian-mbappe-award-winners/dpo7Th5t/) and a SIC Notícias article (direct 403/empty; [Wayback replay](https://web.archive.org/web/20261027062852/https://sicnoticias.pt/desporto/futebol-internacional/2026-10-26-bola-de-ouro-2026-todos-os-vencedores-da-noite-f569b881)). Neither dates the first appearance of the winner text independently at 22:47. Retain `single_source`; see hostile review below. |
| U012: Fed candidates, including one catch-all | 37 | [White House transmission](https://www.whitehouse.gov/presidential-actions/2026/03/nominations-sent-to-the-senate-b376/) (March 4, 16:06:46Z), [Congress PN855-1](https://www.congress.gov/nomination/119th-congress/855/1) (date of receipt, no clock), and [Reuters](https://www.reuters.com/world/us/white-house-submits-warsh-nomination-fed-chair-senate-2026-03-04/) (17:09:30Z) establish the formal nominee, not a nomination of any of the 36 rivals. Reuters returned an empty browser body; [Wayback located a capture](https://web.archive.org/web/20260304233349/https://www.reuters.com/world/us/white-house-submits-warsh-nomination-fed-chair-senate-2026-03-04/) and the wire text was available through the web reader. The catch-all [572507](https://gamma-api.polymarket.com/markets/572507) moves to U020, along with the named nominee previously assessed against the January announcement. Neither Congress nor Reuters confirms 16:06; `single_source`, no new cut. |
| U010: 2025 presidential clemency | 23 | Read the [DOJ register](https://www.justice.gov/pardon/clemency-grants-president-donald-j-trump-2025-present) (including commutations), [congressional material](https://docs.house.gov/meetings/JU/JU00/20260113/118833/HMKP-119-JU00-20260113-SD007.pdf) and [press list](https://www.newsweek.com/full-list-of-donald-trump-pardons-for-2025-11151896). [Market 537911](https://gamma-api.polymarket.com/markets/537911) accepts pardon, commutation or reprieve. [Proclamation 10989](https://www.govinfo.gov/content/pkg/DCPD-202501105/html/DCPD-202501105.htm) matches its predicate. [CNN](https://www.cnn.com/2025/11/10/politics/trump-pardon-allies-2020-election-hnk) identifies the [announcement on X](https://x.com/EagleEdMartin/status/1987730498374828252) and [The National Pulse](https://thenationalpulse.com/2025/11/10/breaking-trump-issues-pardons-for-giuliani-eastman-75-others/) reports Sunday 10:54 p.m. EST, matching the ID's 03:54:15.716Z. U023 is `later_than_cut` (Nov 10 vs Oct 1). The remaining 22 stay `no_public_time`. |
| U009: outgoing presidential pardons | 8 | Read the [DOJ outgoing register](https://www.justice.gov/pardon/pardons-granted-president-joseph-biden-2021-2025) in the browser (nine tables) and checked [Reuters final-clemency coverage](https://www.reuters.com/world/us/biden-issues-pardons-protect-milley-fauci-others-trump-retaliation-statement-2025-01-20/) and the [official statement](https://www.govinfo.gov/content/pkg/DCPD-202500102/pdf/DCPD-202500102.pdf). The known timed grants have separate overrides, and no matching fine-grained disclosure was established for these eight predicates. |
| U008: original Romanian election winner | 6 | The [market rule](https://polymarket.com/event/romania-presidential-election) calls for official results of the original election; the [official first-round results](https://prezidentiale2024.bec.ro/rezultate-turul-i-2/) are not a final winner. The English court page showed a browser challenge ([Wayback candidate](https://web.archive.org/web/20250803141828/https://www.ccr.ro/en/press-release-6-dec/)); the [official PDF](https://www.ccr.ro/wp-content/uploads/2024/12/Comunicat-de-presa-6-decembrie-2024.pdf), [Reuters](https://www.reuters.com/world/europe/romanian-top-court-annuls-presidential-election-results-2024-12-06/) and [AP](https://apnews.com/article/romania-election-president-georgescu-court-585e8f8f3ce7013951f5c7cf4054179b) establish annulment, not a winner. The later rerun does not qualify. |
| U015: Strategy sale by May 31 | 1 | Browser read of [SEC acceptance](https://www.sec.gov/Archives/edgar/data/1050446/000119312526249768/0001193125-26-249768-index.htm) (June 1, 12:00:16Z; sale window May 26–31). [CoinDesk](https://www.coindesk.com/markets/2026/06/01/strategy-sold-32-btc-for-usd2-5-million-in-late-may-filing-shows) (12:07:17Z) and [CNBC](https://www.cnbc.com/2026/06/01/strategy-shares-fall-after-selling-2point5-million-in-bitcoin-its-first-sale-since-2022.html) (13:20:14Z) cite the same filing. [Bloomberg Wayback candidate](https://web.archive.org/web/20260609213332/https://www.bloomberg.com/news/articles/2026-06-01/saylor-s-strategy-follows-through-on-pledge-to-sell-some-bitcoin) did not furnish a second clock. No earlier or independently corroborated disclosure clock. |
| U016: Strategy sale by June 30 | 1 | The same transaction qualifies, but the same SEC and business reports provide no second disclosure clock and nothing finer than the multi-day sale window. The June report also postdates the frozen cut. |
| Strategy sale by December 31 | 1 | The longer period includes the same sale. The SEC and business reports above do not furnish a second disclosure clock; a later deadline is not evidence. |
| U013: no Fed-chair nomination | 1 | [Market 572506](https://gamma-api.polymarket.com/markets/572506) requires Senate submission. The March transmission defeats the no-nomination predicate; the independent wire does not confirm the official publication minute. Keep the Jan 1 cut, `single_source`. |
| U011: withheld pardon question | 1 | Checked the public DOJ register without reconstructing the withheld title. Cannot match a report to the exact predicate. |

### Hostile review: winner cut

**(a) Predicate.** The reviewer joined all 89 U001 keys to the frozen market
metadata and [Gamma event 48361](https://gamma-api.polymarket.com/events/48361).
All ask about the men's 2026 winner; none asks about a place, exact rank,
or different award. U002 is a separate head-to-head question: full
rankings on October 26 at 22:53Z (Olympics) and 22:55Z (organizer) are
later than its frozen cut, not substitutes for the winner announcement.

**(b) Earlier credible report.** None verified. The
[AP winner article](https://apnews.com/article/ballon-dor-kane-yamal-mbappe-messi-putellas-cf1d945b777b23c77c03f29d914b49ea)
was indexed at 22:37:55Z (syndication lead at 22:34:09Z with a women's award
slug); [Radio France](https://www.radiofrance.fr/franceinfo/podcasts/les-documents-franceinfo/ballon-d-or-2026-harry-kane-couronne-a-londres-devant-kylian-mbappe-et-lamine-yamal-3409025)
carries 22:45Z markup but later audio metadata. Neither dates the first
appearance of the relevant text. [So Foot](https://www.sofoot.com/articles/en-direct-suivez-la-ceremonie-de-remise-du-ballon-dor-2026-avec-kylian-mbappe-lamine-yamal-et-michael-olise)
and Le Figaro put the on-stage reveal at 22:50Z; a reveal and first public
publication are different clocks. Do not substitute 22:50 while earlier
candidates remain unresolved.

- [AP](https://apnews.com/article/ballon-dor-mistake-published-early-1c0a03f80e9310d3bbae296ae316ad7b)
  and the [organizer statement reported by Goal](https://www.goal.com/en/news/official-statement-from-the-ballon-d-or-after-the-glaring-error/blt031ae3ab5f18f20b)
  distinguish prematurely published drafts for multiple possible winners from
  the actual award. The drafts do not qualify.
- [Flashscore France](https://www.flashscore.fr/actualites/direct-harry-kane-et-alexia-putellas-sont-nommes-ballon-d-or-2026/48aAjzFb/)
  is the same publisher. The Eurosport 22:47 entry covers a different award.
  [Maisfutebol](https://maisfutebol.iol.pt/cronologia/6adf7b3dd34e9a786e75ddf7)
  lists the winner at 22:50/22:51; [Lusa](https://www.lusa.pt/desporto/article/2026-10-26/48014185/ingl%C3%AAs-harry-kane-conquista-a-bola-de-ouro-pela-primeira-vez)
  exposed no useful minute. [The organizer's winner article](https://ballondor.com/news/posts/harry-kane-wins-the-2026-ballon-dor)
  is later. Live-blog opening times are not winner-entry clocks.
- X IDs `2114852397130596538` (Bayern), `2114852585723273400`
  (Tottenham) and `2114858773101601042` decode to 22:51:18.190Z, 22:52:03.154Z
  and 23:16:38.340Z. IDs establish creation time, not post content. None corroborates 22:47.
**(c) Independence and archive.** SIC has its own byline and Portuguese copy;
no Flashscore citation or common feed was found. Its archive does not state
the minute in text: it has `datePublished=22:47:39.157Z` and an empty time
tag. The captured body embeds posts from 22:51:40Z and as late as 23:20:14Z
and records a 23:48:04Z update. Flashscore's bold paragraph clock also sits
on a mutable page whose winner block now includes the acceptance speech.
Neither revised page preserves the first appearance of the winner text.
These are uncorroborated clocks, not competing verified publication
minutes for the same report; all 89 remain `single_source`.

### Other null boundaries

- Strategy: [StreetInsider](https://www.streetinsider.com/Corporate+News/Strategy+Inc+sold+32+bitcoin+last+week/26579645.html)
  (12:04Z), CoinDesk (12:07Z) and [The Block](https://www.theblock.co/news/business/2026-06-01-michael-saylors-strategy-sells-bitcoin-403160)
  (12:09Z) document dissemination within the 12:00–12:15Z interval, not
  independent confirmation of the 12:00:16Z filing clock or of the sale
  instant. Even that coarser disclosure interval is after the frozen Dec 1, 2025 cut.
- Romania: [market 512342](https://gamma-api.polymarket.com/markets/512342)
  has an affirmative April 30, 2025 11:59 p.m. ET fallback if the result
  remains unknown, unlike the five named-candidate contracts. Annulment is
  neither a certified winner nor that fallback's expiration.
- W067 in [item a PR #14](https://github.com/ibrhmyi/pmit/pull/14) is the
  Walmart cut: one A71 row, zero matches to the frozen A72 keys.

`build_audit.py` regenerates the dispositions and evidence.
`round2.py` writes [round2_counts.csv](round2_counts.csv), checks W067 and
decodes the X IDs. Add `--archive` to compare SIC's metadata and visible
time label against the chronology of the full archived body's embedded posts.

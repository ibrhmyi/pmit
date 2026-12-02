# Handoff: reviewer session for CP191 / PMITC (as of 2026-11-27 23:40 ART)

> Historical document. It describes the state at run 11. For the current state read REVIEW_STATUS.md; where the two differ, REVIEW_STATUS.md wins. Kept for the history and the 7 audit checks.

You are picking up as the **reviewer and planner** for Tolga's (Ibrahim Yildiz's) CP191 Fall Nano Capstone at Minerva. The project is "Detecting Potential Insider Trading on Polymarket". Separate agent sessions do the heavy data work on his machine; your job is to audit what they push, find mistakes, decide method questions, and write the prompts he pastes into those agents. Be direct and critical. He writes casually and fast; answer in plain English, short, concrete, with ready-to-paste prompts in code blocks.

## Where things live

- **Repo:** `ibrhmyi/insider` (GitHub). Clone it, then `git fetch origin claude/pmitc-v1`.
  - `claude/pmitc-v1`: the dataset branch (folder `dataset/`). All dataset work is here.
  - `claude/hopeful-mendel-tado7n`: site and gate work (Gate 1 and Gate 2 results, web app). Leave `web/` alone unless asked.
  - Cloud agent workspaces often can't reach Polymarket, Hugging Face, Kalshi or CourtListener. Git clone and web search work.
- **Site:** https://iyildiz.me/research/insider/ (presented in a 5-minute video, recorded Nov 16).

## Project history in one paragraph

The original detector flagged big one-sided long-shot bets. Gate 1, pre-registered and frozen (443 events, 2,083 episodes), was null: excess −0.0079, CI −0.038 to +0.023. Gate 2 tested two new behavioural signals: A, buying again at 1.5× the price without selling; B, choosing the shortest deadline in a ladder. Both were null (A −0.005, B −0.009, intervals around 0). The user then made the main deliverable **PMITC**: an open, citable dataset of documented suspected informed trading, aimed at Kaggle, Hugging Face and Zenodo. The app is secondary for now.

## PMITC: method and current state

- **Protocol:** `dataset/PROTOCOL.md`, v1.0 frozen 2026-11-26, amendments A1 to A45. The rule: every change is a dated amendment, committed before anything is computed with it. Claims are never edited; contradictions become new rows. No personal names in data fields. No identity work. Labels are allegations ("flagged by …").
- **Evidence grades:** E1 final sanction, E2 charged, E3 official inquiry or referral, E4 analyst with transaction-level evidence, E5 pattern claim, E6 rule-based screen.
- **Sources:** press, official records (DOJ, CFTC, Kalshi notices, Israeli court), analyst posts via press (Bubblemaps, Lookonchain, Polysights, DefiOasis), GitHub repos (notably searadacunha/POLYMARKET-HOME-OF-THE-INSIDERS, Vedant-29), ForesightFlow FFIC, and the Polymarket-v1 trade tape (HF TimeSeventeen/Polymarket-v1, 1.2B trades to 2026-04-28), plus the Data API after that.
- **Scale (about run 10 or 11):** 66 cases, 124 claims, 260 labelled wallets (label sets: strict 19 / standard 112 / broad 119 before A35), about 11.7M positions, 2.2M minute rows, 1,118 case markets, placebo markets (crypto up/down and weather), twin markets, about 10k hard negatives, matched controls, benchmarks T1 to T3 (with T1s, T2s, T2w, T2-open), notebooks, card, datasheet, codebook, data-protection notes, and Kaggle, HF and Zenodo upload copies.
- **Run 11 amendments:**
  - A29: unreliable news times are flagged; 355 markets are out of the defaults.
  - A30: scheduled starts are checked against close time.
  - A34-A34.3: economic view (selling an unheld token is a buy of the other side; partial excess inferred; full sets netted out; entry-time columns).
  - A35: alleged positions. Positives are the market and side each claim names.
  - A36: one news time per market. A37: splits keep cases that share markets together. A38: twins must match question type.
  - A39: name scrub. A40: known-answer gates. A41: FTX scope. A42: ex-ante vs ex-post claim timing. A43: empty columns, lifetime share. A44: duplicate marker, event-date split.
- **Results worth keeping:**
  - The Maduro wallet `0x31a56e9e…` matches the CFTC complaint exactly: 436,759.61 Yes shares for $32,538.34.
  - AlphaRaccoon `0xee50a31c…` d4vd buys = $10,650.04. Both are known-answer gates.
  - Win rate doesn't separate suspects from matched controls (about 84% vs 84%).
  - Econ-only positions are least common in case markets (34% vs 40% twins vs 51% placebos).
  - In the strict Maduro fold, logistic regression ranks the charged wallet below all its controls (AUC 0.0).
  - Shortcuts: trade size (T1) and account age (T2) are produced by how cases get selected. Past win rate is still a shortcut.
  - The ACDC reconstruction gives 1,599 Orcas against their 556, so it's reported as a gap and not used.
  - The coordinated-buyer rule flagged about 1,300 wallets with a placebo ratio of 0.33. It's a rule output only, not in the wallets table.

## The 7 audit checks (rerun on every release; use audit_release.py)

1. Positives are alleged positions (A35), not every position of a labelled wallet. In an old version, Iran had 332 "suspected" positions, of which only 48 were the alleged Yes on Feb 28.
2. One `t_news` per condition_id per version.
3. No coarse case dates marked reliable, and the day cut equals the day of the precise cut whenever a precise time exists (the Gemini 3 day-cut error passed this check until 2026-11-30 because the check only looked at the case-level precision).
4. No condition_id or Gamma event appears in two splits or across train and test of any fold.
5. No withheld names in any string column; twins aren't placebo-type and match question type.
6. Known-answer gates pass. Ex-ante claims are reported with their win rate. No all-null columns (except the documented placeholder `claims.right_of_reply`), and `case_share_of_lifetime_volume` stays within [0, 1].
7. How many usable strict folds remain. If fewer than 4, the card must say plainly that strict can't support headline numbers.

## Release plan (the owner does the uploads)

1. Kaggle: private first, using the flat upload copy. Fill `dataset-metadata.json` `id`, check it, then make it public.
2. Hugging Face: `huggingface-cli upload <user>/pmitc <hf upload folder> . --repo-type dataset`; check the viewer.
3. Zenodo: upload the zip, CC-BY-4.0, get a DOI, and put the DOI in the card (next patch version).
4. Placeholders the owner fills in: contact e-mail, HF and Kaggle ids, the extractor credit with the model used.
5. **Never use, store or paste his API tokens.** Keep tokens on his own machine. Don't put tokens into agent prompts.

## Working style he responds to

- Lead with the answer or the verdict, then the evidence, then one prompt to paste.
- Critique honestly. He asked for criticism and accepts it. Don't hype.
- When an agent proposes a rule change after seeing results, call it tuning and require it to be a labelled amendment, or push it to the next version.
- He wants the dataset ready for research papers and ML: clean schema, documented leakage, honest benchmarks, a reproducible build.

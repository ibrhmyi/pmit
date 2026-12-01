# PMITC Blind Re-Extraction Instructions (v1.5)

**Time required:** about 45–60 minutes  
**File to fill in:** `form.csv` (54 rows: 18 `claim` rows and 36 `claim_position` rows, covering 26 unique URLs)

---

## Core rule

**Fill every row from the linked source URL ONLY. Do NOT open or look at the PMITC dataset, `key.csv`, `claims.csv`, or the GitHub repository.**

The goal of this exercise is an independent check of our extraction accuracy (PROTOCOL Section 7 & Amendment A4). Any honest disagreement helps us measure error rate and tighten the dataset.

---

## What to do

Open `form.csv` in a spreadsheet editor (Excel, Google Sheets, LibreOffice Calc) or text editor. Do **not** change `item_id`, `section`, or `source_url`. For each row, open `source_url` and fill the empty columns using **only** what that page states:

| Column | What to enter |
|---|---|
| `what_source_alleges` | One-sentence summary (under 30 words) of what the source alleges about suspected informed trading. |
| `platform` | Prediction-market platform named (e.g., `polymarket`, `kalshi`, `other`). |
| `market` | Market question or event described (e.g., `US strikes Iran by Feb 28`, `Tim Walz VP nominee`). Leave blank if the source does not identify a specific market or event. |
| `side` | Outcome side the source says was bought (`Yes`, `No`, or the named outcome). Leave blank if not stated. |
| `amount_usd` | Dollar amount claimed (profit or stake as stated, e.g., `1200000` or `$663k`). Leave blank if none given. |
| `event_date` | Date of the underlying event (not the article date) as `YYYY-MM-DD`, `YYYY-MM`, or `YYYY`. |
| `evidence_grade` | One code `E1`–`E6` using the table below. |
| `wallet_as_printed` | Exact `0x...` address (40 hex chars, or prefix only if only a prefix is printed — **never guess missing characters**) or account handle as printed in the source. Separate multiple values with `; `. Leave blank if none printed. |
| `checker_notes` | Optional: note paywalls, dead links (`404`), ambiguity, or anything needing adjudication. |

### Repeated URLs (`claim_position` rows)
Rows `V15-P01` through `V15-P36` sample individual `(claim, market)` position mappings. Some sources describe an event ladder (e.g., "US strikes Iran by [date]") that maps to multiple markets, so the **same URL appears on multiple `claim_position` rows**. You only need to read each unique URL once: fill in what the source says and copy your `platform`, `market` (or event ladder), `side`, `amount_usd`, `event_date`, `evidence_grade`, and `wallet_as_printed` across the repeated rows for that URL (or list distinct markets if the source names several).

### Privacy & ethics rules (strict)
- **No personal names** in any column (even if the article prints one — write e.g. `"charged officer"` or `"trader"`, not the person's name).
- **No identity work:** do not try to link a wallet to a person, exchange, or social profile. Record only what is printed on the page.

---

## Evidence grades (from `PROTOCOL.md`, Section 5 & Amendments A3, A12.1)

Assign **one** grade per item based on the strongest evidence directly reported in the source:

| Grade | Meaning |
|---|---|
| **E1** | **Adjudicated:** conviction, plea, or final regulatory or platform sanction. |
| **E2** | **Charged or formally sanctioned:** indictment, complaint, platform disciplinary notice. |
| **E3** | **Official inquiry reported:** referral, investigation, FOIA-confirmed inquiry, or employer disciplinary action (dismissal, suspension, formal finding) reported by a named outlet. |
| **E4** | **Analyst with transaction-level evidence:** on-chain links, funding paths, fills (specific tx hashes, funding traces, or wallet + market + amounts + times). |
| **E5** | **Analyst or journalist pattern claim:** timing, account age, win rate, without transaction-level links. |
| **E6** | **Rule-based flag:** meets a published screening rule. |

**Secondary-source cap (A3):** For Wikipedia or explainer pages, grade no stronger than the primary source they cite.

---

## When finished

Save `form.csv` (keeping UTF-8 CSV format) and send it back to the dataset owner. Do **not** open `key.csv` until after returning your completed `form.csv`.

# PMITC Blind Re-Extraction Instructions (v2)

**Time required:** about 60–90 minutes  
**File to fill in:** `form.csv` (40 stratified new/v1-split v2 claims, seed 192, order shuffled)

---

## Core rule

**Fill every row from the linked `source_url` ONLY. Do NOT open or inspect the PMITC dataset, `key.csv`, `claims.csv`, or the GitHub repository.**

---

## What to do

Open `form.csv` in a spreadsheet or text editor. Do **not** modify `item_id`, `section`, or `source_url`. For each row, open `source_url` and fill the empty columns using **only** what that page states:

| Column | What to enter |
|---|---|
| `what_source_alleges` | One-sentence summary (under 30 words) of what the source states or alleges. |
| `platform` | Venue named (e.g., `polymarket`, `kalshi`, `betfair`, `uk_bookmakers`, `other`). |
| `market` | Market question, contract, or event described (blank if not stated). |
| `side` | Outcome side bought (`Yes`, `No`, or named outcome; blank if not stated). |
| `amount_usd` | Dollar amount claimed (e.g., `17839.00` or `$142,042`; blank if not stated). |
| `event_date` | Date of the underlying event (`YYYY-MM-DD`, `YYYY-MM`, `YYYY`, or `A/B`). |
| `stance` | Source stance: `alleges`, `confirms`, `clears`, `disputes`, `context`, or `neutral`. |
| `evidence_grade` | One code `E1`–`E6` using the v2 grading rules below. |
| `wallet_as_printed` | Exact `0x...` address (or prefix only if only a prefix is printed) or account handle as printed. Separate multiple values with `; `. Blank if none printed. |
| `checker_notes` | Optional: paywall, dead link, HTTP 403, or comments for adjudication. |

### Privacy & ethics rules (strict)
- **No personal names** of alleged actors, defendants, disciplined traders, or private persons in any column (write e.g. `"charged trader"` or `"Kalshi member"`, never the person's name). Platform handles and market-subject public figures in market titles are permitted.
- **No identity work:** never link a wallet to a person or exchange account.

---

## Evidence grades (PROTOCOL v1 §5 + v2 R1–R5)

| Grade | Meaning |
|---|---|
| **E1** | **Adjudicated:** conviction, plea, or final regulatory/platform sanction (**requires reading the official document**). |
| **E2** | **Charged or formally sanctioned:** indictment, complaint, platform disciplinary notice (**requires reading the official document**). |
| **E3** | **Official inquiry reported:** referral, investigation, FOIA-confirmed inquiry, or employer disciplinary action (**requires reading the official document** where the source is an official release). |
| **E4** | **Analyst with transaction-level evidence:** on-chain links, funding paths, tx hashes, or wallet + market + amounts + times read on the page. |
| **E5** | **Analyst or journalist pattern claim:** timing, account age, win rate without transaction-level links (also used when only a press report of an E1–E3 action is read). |
| **E6** | **Rule-based flag:** meets a published screening rule (or snippet-only pending page read). |

---

## When finished

Save `form.csv` (UTF-8 CSV) and score against `key.csv` using:

```bash
python3 dataset/v2/merged/blind_check_v2/score_blind_check_v2.py \
  --form dataset/v2/merged/blind_check_v2/form.csv \
  --key dataset/v2/merged/blind_check_v2/key.csv
```

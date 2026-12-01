# Ethics Confirmation Email Draft (CP191)

> **Instructions for owner:** Replace every `[PLACEHOLDER]` before sending. Do not send until you have reviewed both the email and the one-paragraph attachment summary below.

---

**To:** Professor `[PROFESSOR_NAME]` `<[PROFESSOR_EMAIL]>`  
**From:** `[OWNER_NAME]` `<[OWNER_EMAIL]>`  
**Course:** CP191 (`[TERM / INSTITUTION]`)  
**Subject:** CP191 Ethics Check — Public Release of Prediction-Market Integrity Dataset (PMITC)

Dear Professor `[PROFESSOR_LAST_NAME]`,

Before I publish the dataset I built for CP191 — the Prediction Market Informed Trading Corpus (PMITC) — on Hugging Face, Kaggle, and Zenodo, I would like to confirm that its design meets our course and departmental ethics expectations (or whether you recommend a formal IRB/ethics review step first).

In brief, the dataset follows six strict safeguards:

1. **Public data only:** Every record comes from already-public sources — public Polygon blockchain settlements (via the CC-BY-4.0 `TimeSeventeen/Polymarket-v1` archive and public APIs), official regulatory/court releases, published journalism, and public on-chain analyst reports.
2. **Labels are allegations, not findings:** Every label records what a cited public source alleges, graded E1–E6 by evidence strength (from final sanction down to journalist pattern claims). The dataset makes no determination of wrongdoing or guilt.
3. **No personal names:** No personal names appear in any data field. An automated test suite checks every string column against a hashed name list and a "Name Surname" scan; market titles that name an alleged, charged, or sanctioned individual are withheld (`title_withheld = true`).
4. **No identity work:** We never attempt to link a pseudonymous wallet address to a real-world person, social-media account, or exchange account.
5. **Wallets only as published by sources:** Wallet addresses and handles are included only as explicitly published by the cited public sources; automated screening rules (e.g., timing or longshot screens) are stored separately as rule outputs, never as allegations.
6. **Takedown and right of reply:** The dataset card includes a published removal and right-of-reply policy: any flagged or contested row is suppressed pending review, replies from affected parties are added as new rows without altering the audit trail, and all requests are acknowledged within 7 days and resolved within 30 days.

I have attached a one-paragraph project summary (and can share the full `DATA_PROTECTION.md`, `TAKEDOWN_POLICY.md`, and `PROTOCOL.md` if helpful). Please let me know if this looks appropriate for public release, or if there is anything you would like me to adjust or submit for formal review first.

Best regards,  
`[OWNER_NAME]`  
`[STUDENT_ID / PROGRAM, OPTIONAL]`  
`[OWNER_EMAIL]`

---

## Attachment: One-Paragraph Summary

**Prediction Market Informed Trading Corpus (PMITC) — Research & Ethics Summary.** PMITC is an open benchmark dataset for studying market integrity and suspected informed trading on prediction markets, compiled exclusively from public records (public blockchain trade logs on Polygon, official regulatory and court releases, published journalism, and public on-chain analyses). It pairs 66 publicly documented cases and 124 sourced claims with pre-news trade histories, matched control traders, and same-category comparison markets so researchers can evaluate detection methods rigorously without estimating real-world prevalence. Every case label represents a sourced public allegation graded E1–E6 rather than a finding of guilt; rule-based screening outputs are separated from allegations and explicitly labelled as statistical rules. To protect privacy, the dataset contains zero personal names in any data field (verified by automated tests and withholding of identifying market titles), performs no deanonymisation or wallet-to-person linkage, records wallet addresses strictly as published by cited sources, and publishes a takedown and right-of-reply process under which contested rows are suppressed pending review and replies are appended as new dated rows.

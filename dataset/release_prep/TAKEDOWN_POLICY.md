# Takedown, Correction, and Right-of-Reply Policy

> **Card text draft:** Copy this section into the PMITC dataset card (`README.md`) and replace `[OWNER_CONTACT_EMAIL]` and `[GITHUB_REPO_ISSUES_URL]` before publication.

---

## Scope and Principles

PMITC compiles **public allegations** and public regulatory notices about suspected informed trading on prediction markets, paired with public blockchain trade data. Inclusion in PMITC reflects what a cited public source stated at the time of collection; it is **not** a finding of wrongdoing, illegality, or attribution.

PMITC stores no personal names in any data field and conducts no identity or deanonymisation work. Because pseudonymous wallet addresses and public handles can nonetheless affect individuals or entities, PMITC provides a clear mechanism for **removal**, **correction**, and **right of reply**.

---

## How to Submit a Request

You may request removal, a factual correction, or a right-of-reply entry through either channel:

1. **Private email (recommended for identity, privacy, or sensitive requests):**  
   Send an email to `[OWNER_CONTACT_EMAIL]` with the subject line `PMITC Request: [Removal / Correction / Right of Reply]`.
2. **Public issue tracker (for public corrections, retractions, or public replies):**  
   Open an issue at `[GITHUB_REPO_ISSUES_URL]` using the **Request removal** or **Correct a row** template.

Please include:
- The specific row identifier(s): `claim_id`, `case_id`, `wallet`, or `condition_id`.
- The action requested: **removal/suppression**, **correction**, or **right of reply**.
- Supporting context or links (for example, a retraction notice, an official clearance, a factual error, an identity concern, or the text of your reply).

---

## How Requests Are Handled

- **Immediate suppression pending review:** Whenever a row is flagged for removal, retraction, or a credible privacy/identity concern, the flagged row is **suppressed from active release tables pending review** (and marked as withheld/suppressed in the release changelog).
- **Right of reply is added as a new row:** PMITC uses an append-only claim log (`claims.csv` / `claims.parquet`). A subject's reply, dispute, or official clearance is **added as a new dated row** referencing the original `claim_id` (and linked in `right_of_reply`), rather than silently overwriting the historical record.
- **Grounds for permanent removal:**
  - The row's sole supporting source has been retracted or removed by its publisher (PROTOCOL Section 9).
  - The row inadvertently exposes a personal name or personally identifying information in a data field.
  - A credible legal, privacy, or data-protection objection (including applicable GDPR/UK GDPR rights) warrants erasure.
- **Audit trail:** Every suppression, removal, or added reply is recorded as a dated amendment in `PROTOCOL.md` and `CHANGELOG.md` and published in a new patch version across GitHub, Hugging Face, Kaggle, and Zenodo (under the same concept DOI).

---

## Response Times

- **Acknowledgement:** Within **7 calendar days** of receipt (credible identity/privacy flags are prioritized for suppression immediately upon acknowledgement).
- **Substantive decision and action:** Within **30 calendar days** of receipt, with written notice of the outcome and the release version in which the change takes effect.

---

## Contact

- **Dataset owner / privacy contact:** `[OWNER_CONTACT_EMAIL]`
- **Public issue tracker:** `[GITHUB_REPO_ISSUES_URL]`

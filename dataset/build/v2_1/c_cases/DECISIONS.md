# A73 decisions

- **2026-12-05 — Run weekly intake in dry-run mode.** The shipped runner's default writes to two CSVs next to the tool. Dry-run executes the same public queries without writing into the tool directory, which is outside this workstream's write scope. Record query results, failures and candidate URLs in the A73 outputs instead.
- **2026-12-05 — Track the page-read queue by input row.** Multiple rows can point to the same page; reuse a verified read where appropriate, but record a disposition for each row. A row without a direct page URL needs a documented disposition, not a successful-read entry.

# PMITC Release-Prep Status (`claude/pmitc-release-prep`)

**Branch:** `claude/pmitc-release-prep` (branched from `origin/claude/pmitc-v1` at `e3b439c`)  
**Updated:** 2026-12-01  
**Untouched (running elsewhere):** `dataset/build/`, `dataset/release/`, `dataset/v2/`, `dataset/PROTOCOL.md`.

---

## What Is Ready

| Part | Status | Deliverables |
|---|---|---|
| **Part 1: Blind Check Kits** | Ready & pushed | `dataset/release_prep/blind_check_v15/form.csv` (54 rows: 18 claims + 36 `claim_positions`, zero leaked values), `key.csv`, `INSTRUCTIONS.md`, `score_blind_check.py`, `build_v15_kit.py`.<br>`dataset/release_prep/blind_check_v2/build_v2_kit.py` + `README.md` (script only — `dataset/v2/merged/claims.csv` is not on `origin` yet). |
| **Part 2: Money-Graph Check** | Ready & pushed (code only) | `dataset/tools/moneygraph/moneygraph.py`, `README.md`, `.gitignore`. Reads `ETHERSCAN_API_KEY` (Etherscan API V2, `chainid=137`) or `POLYGON_RPC_URL` from env; exits cleanly if neither is set. Exact counts verified: **87** `L4_cluster_member` (`label_standard=True`), **107** all `L4_cluster_member`, **90** `link_only` (`label_standard`), **82** alleged-position wallets → **132** default flagged set (**112** with `--standard-only`), **284** claimed edges touching flagged set. |
| **Part 3: Licence Findings** | Ready & pushed | `dataset/release_prep/LICENCE_FINDINGS.md`: findings (not legal advice) on `TimeSeventeen/Polymarket-v1` (`CC-BY-4.0`, verified at commit `6d1bcd52`), Polymarket ToS / Data API v2 / Gamma, and Kalshi Data Terms of Use, with Options (a), (b), (c) and recommendation (**hybrid Option b2: ship HF fills under CC-BY-4.0 with attribution + `release_safe/` rebuild script for `data_api_v2` until owner verifies `polymarket.com/tos`**). |
| **Part 4: Ethics & Right of Reply** | Ready & pushed | `dataset/release_prep/ETHICS_EMAIL_DRAFT.md` (email to CP191 professor + one-paragraph attachment summary, all `[PLACEHOLDERS]`) and `dataset/release_prep/TAKEDOWN_POLICY.md` (removal/reply procedure, flagged row suppressed pending review, reply added as new row, 7d/30d SLA, contact placeholder). |
| **Part 5: Upload Checklists & Verifier** | Ready & pushed | `dataset/release_prep/UPLOAD_CHECKLIST.md` (Kaggle private→public, Hugging Face, Zenodo CC-BY-4.0 + Concept DOI, post-upload checklist) and `dataset/release_prep/verify_upload.py` (streaming SHA-256 verification against `MANIFEST.json` with built-in v1.4 upload guard). |
| **Part 6: X Sweep** | **Awaiting owner decision in chat** | Blocked pending owner's explicit **YES** (browser sweep at human pace) or **NO** (manual `form_x.csv` + instructions). |

---

## Owner Next Steps (In Order)

1. **Run the blind check (v1.5 now; v2 after merge)**
   - Send `dataset/release_prep/blind_check_v15/form.csv` and `INSTRUCTIONS.md` (NOT `key.csv`) to a classmate (~45–60 min).
   - Score the returned file:
     ```bash
     python3 dataset/release_prep/blind_check_v15/score_blind_check.py \
       --form path/to/filled_form.csv \
       --key dataset/release_prep/blind_check_v15/key.csv \
       --out-disagreements dataset/release_prep/blind_check_v15/disagreements.csv
     ```
   - Adjudicate any disagreements and record the error rate + Wilson 95% CI in the release docs.
   - *(Once `dataset/v2/merged/claims.csv` lands on `origin`, run `python3 dataset/release_prep/blind_check_v2/build_v2_kit.py` for the 40-row v2 sample.)*

2. **Set your own API key and run the money-graph check**
   - Get a free Etherscan API V2 key (`etherscan.io/myapikey`) and set it in your local shell only (never commit or paste in chat):
     ```bash
     export ETHERSCAN_API_KEY="<your-key>"
     python3 dataset/tools/moneygraph/moneygraph.py
     ```
   - Review `edges_checked.csv` and `claimed_links_checked.csv`. Any `not_found` link is reported, never removed; any label change requires a dated amendment proposal in `PROTOCOL.md`.

3. **Make the licence decision**
   - Review `dataset/release_prep/LICENCE_FINDINGS.md`.
   - Optionally open `https://polymarket.com/tos` in your own browser to inspect Polymarket's API/data redistribution clause.
   - Choose Option **(a)** full `release/`, **(b1)** full `release/` with verified ToS + explicit upstream attribution, **(b2 — recommended)** `release_safe/` (HF fills under CC-BY-4.0 + `rebuild_data_api_fills.py`), or **(c)** rebuild scripts + hashes only.

4. **Send the CP191 ethics email & finalize takedown contact**
   - Fill `[PLACEHOLDERS]` in `dataset/release_prep/ETHICS_EMAIL_DRAFT.md` and email your CP191 professor; wait for their OK.
   - Fill `[OWNER_CONTACT_EMAIL]` and `[GITHUB_REPO_ISSUES_URL]` in `TAKEDOWN_POLICY.md` and copy into the v1.5 dataset card.

5. **Decide on Part 6 (X sweep)**
   - Reply **YES** or **NO** in chat to either run the logged-in human-paced X sweep (closing A1) or receive the manual `form_x.csv` + instructions instead.

6. **Upload ONLY after run 14 pushes v1.5.0 and passes audit**
   - **Do NOT upload v1.4.**
   - After v1.5.0 passes its audit, regenerate upload copies (`python3 dataset/build/v1/upload_copies.py`), replace `<KAGGLE_USERNAME>` / `<HF_USERNAME>` / contact placeholders, and run:
     ```bash
     python3 dataset/release_prep/verify_upload.py
     ```
   - Only after `VERIFICATION PASSED`, execute the Kaggle (private first → preview → public), Hugging Face, and Zenodo (CC-BY-4.0, Concept DOI) commands in `dataset/release_prep/UPLOAD_CHECKLIST.md`, complete the post-upload checks, and add the Zenodo DOI into the card as patch `v1.5.1`.

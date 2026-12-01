# PMITC Upload Checklist (Owner Runs Every Command)

> **STOP — DO NOT UPLOAD v1.4.**  
> Wait until **run 14** finishes, pushes **v1.5.0**, and passes its audit. Then regenerate the upload copies and re-run `verify_upload.py` before running any upload command below.

> **Licence decision gate:** Decide between full `dataset/release/` vs `dataset/release_safe/` using `dataset/release_prep/LICENCE_FINDINGS.md` before building the upload copies.

> **Never** store, commit, or paste API tokens (Kaggle, Hugging Face, Zenodo) in git or chat. Authenticate locally via CLI login or environment variables in your own shell.

---

## Folder Mapping

`python3 dataset/build/v1/upload_copies.py` builds the dereferenced upload copies under `dataset/upload/` (or `dataset/release/upload/` if moved/linked there):

| Platform | Local folder / file | Notes |
|---|---|---|
| **Hugging Face** | `dataset/upload/hf/` *(or `dataset/release/upload/hf/`)* | Full folder tree (`data/`, `docs/`, `benchmarks/`, `notebooks/`, `README.md` with HF YAML header, `MANIFEST.json`). |
| **Kaggle** | `dataset/upload/kaggle/` *(or `dataset/release/upload/kaggle/`)* | Flat folder-prefixed filenames (`data__cases.parquet`, `docs__CODEBOOK.md`, …) + `dataset-metadata.json` with updated `id`. |
| **Zenodo** | `dataset/upload/zenodo/pmitc-v1.5.0.zip` *(+ `.sha256`)* | Single CRC-checked archive containing `pmitc-v1.5.0/<file>` for every file in `MANIFEST.json`. |

---

## Step 0: Pre-Upload Verification (Mandatory After v1.5.0 Lands)

1. Pull the v1.5.0 commit and confirm `dataset/release/MANIFEST.json` shows `"version": "1.5.0"` (never `1.4.0`).
2. Confirm contact e-mail and `<kaggle-username>` / `<hf-user>` placeholders are filled in the v1.5.0 card and `dataset-metadata.json`:
   - In `dataset/upload/kaggle/dataset-metadata.json`, set `"id": "<KAGGLE_USERNAME>/pmitc-prediction-market-informed-trading"`.
   - In `dataset/upload/hf/README.md`, replace `<hf-user>` and `<owner contact e-mail>` with your real values.
3. Build fresh upload copies for v1.5.0:
   ```bash
   python3 dataset/build/v1/upload_copies.py
   ```
4. Recompute and verify **every** SHA-256 across `hf/`, `kaggle/`, and the Zenodo `.zip` against `MANIFEST.json`:
   ```bash
   python3 dataset/release_prep/verify_upload.py \
     --manifest dataset/release/MANIFEST.json \
     --upload-root dataset/upload
   ```
   *(If you keep upload copies under `dataset/release/upload`, pass `--upload-root dataset/release/upload` — `verify_upload.py` auto-detects both. Do **not** proceed unless it prints `VERIFICATION PASSED` and exits with code 0.)*

---

## Step 1: Kaggle Upload (Private First, Then Public)

**Folder used:** `dataset/upload/kaggle/` (or `dataset/release/upload/kaggle/`)

### 1a. Install / authenticate Kaggle CLI locally
```bash
pip install --upgrade kaggle
# Ensure ~/.kaggle/kaggle.json exists with chmod 600 (never commit it)
chmod 600 ~/.kaggle/kaggle.json
```

### 1b. Create the dataset as **PRIVATE** first
*(Kaggle `datasets create` defaults to private; never pass `--public` until preview passes.)*
```bash
kaggle datasets create \
  -p dataset/upload/kaggle \
  --dir-mode skip
```

### 1c. Verify private preview on Kaggle web UI
- Open `https://www.kaggle.com/datasets/<KAGGLE_USERNAME>/pmitc-prediction-market-informed-trading`.
- Confirm all tables preview cleanly (no broken Parquet columns, `README` renders, licence shows **CC-BY-4.0**, zero personal names visible).

### 1d. Publish (switch from Private → Public)
- In the Kaggle UI: **Settings → Sharing → Public** (only after private preview and ethics OK are complete).

### 1e. Future patch / minor versions (e.g., v1.5.1 with Zenodo DOI)
```bash
kaggle datasets version \
  -p dataset/upload/kaggle \
  -m "PMITC v1.5.1: add Zenodo concept and version DOI to dataset card" \
  --dir-mode skip
```

---

## Step 2: Hugging Face Upload

**Folder used:** `dataset/upload/hf/` (or `dataset/release/upload/hf/`)

### 2a. Install / authenticate Hugging Face CLI locally
```bash
pip install --upgrade "huggingface_hub[cli]"
hf auth login
```

### 2b. Create dataset repository (private first recommended, then make public)
```bash
hf repo create <HF_USERNAME>/pmitc --repo-type dataset --private
```

### 2c. Upload the verified `hf/` directory (large Parquet files use Xet/LFS automatically)
```bash
hf upload-large-folder <HF_USERNAME>/pmitc dataset/upload/hf \
  --repo-type dataset \
  --commit-message "PMITC v1.5.0 release"
```
*(Alternative for single-commit upload if under file/commit limits: `hf upload <HF_USERNAME>/pmitc dataset/upload/hf . --repo-type dataset --commit-message "PMITC v1.5.0 release"`.)*

### 2d. Tag the release commit & switch visibility to Public
```bash
hf repo tag create <HF_USERNAME>/pmitc v1.5.0 --repo-type dataset
# After checking the Dataset Viewer in private mode:
# In HF web UI: Settings -> Change repository visibility -> Public
```

---

## Step 3: Zenodo Upload (CC-BY-4.0, Concept DOI + Version DOI)

**File used:** `dataset/upload/zenodo/pmitc-v1.5.0.zip` (and `pmitc-v1.5.0.zip.sha256`)

> **Concept DOI rule:** Zenodo automatically mints **two** DOIs on the first publication: a **Concept DOI** (`10.5281/zenodo.<CONCEPT_ID>`, always resolving to the latest version) and a **Version DOI** (`10.5281/zenodo.<VERSION_ID>`, pinned to v1.5.0). Publish all later versions (v1.5.1, v2.0.0) using **New Version** on the same Zenodo record so every release lives under the **same Concept DOI**.

### 3a. Recommended: Zenodo Web UI (simplest and safest for multi-GB zip)
1. Sign in at [https://zenodo.org/](https://zenodo.org/) (or test first on [https://sandbox.zenodo.org/](https://sandbox.zenodo.org/)).
2. Click **New upload**:
   - Upload `dataset/upload/zenodo/pmitc-v1.5.0.zip` and `dataset/upload/zenodo/pmitc-v1.5.0.zip.sha256`.
   - **Resource type:** Dataset.
   - **Title:** `PMITC: Prediction-Market Informed-Trading Casebook`
   - **Version:** `1.5.0`
   - **Licence:** `Creative Commons Attribution 4.0 International (CC-BY-4.0)`.
   - **Creators:** `[OWNER_NAME]` (with ORCID if you have one).
   - **Related identifiers:** GitHub repo `https://github.com/ibrhmyi/insider` (`isSupplementTo`), upstream `TimeSeventeen/Polymarket-v1` (`isDerivedFrom`).
   - Click **Reserve DOI** before publishing if you want to preview the DOI string; otherwise click **Publish** to mint both the Version DOI and the Concept DOI.

### 3b. Optional: Zenodo REST API CLI (using your own local `ZENODO_TOKEN` env var)
```bash
# Set token in your own shell only (never commit or paste in chat):
# export ZENODO_TOKEN="<your-zenodo-personal-access-token>"

# 1. Create draft deposition (reserve DOI)
DEPOSITION_JSON=$(curl -sS -X POST "https://zenodo.org/api/deposit/depositions" \
  -H "Authorization: Bearer ${ZENODO_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{}')
echo "$DEPOSITION_JSON" | python3 -c "import sys,json; d=json.load(sys.stdin); print('DEPOSITION_ID:', d['id']); print('BUCKET_URL:', d['links']['bucket'])"

# 2. Upload zip to bucket (streaming PUT supports files up to 50 GB)
curl --progress-bar -o /dev/null -X PUT \
  "<BUCKET_URL>/pmitc-v1.5.0.zip" \
  -H "Authorization: Bearer ${ZENODO_TOKEN}" \
  --upload-file dataset/upload/zenodo/pmitc-v1.5.0.zip

curl -sS -o /dev/null -X PUT \
  "<BUCKET_URL>/pmitc-v1.5.0.zip.sha256" \
  -H "Authorization: Bearer ${ZENODO_TOKEN}" \
  --upload-file dataset/upload/zenodo/pmitc-v1.5.0.zip.sha256

# 3. Set metadata (CC-BY-4.0, version 1.5.0)
curl -sS -X PUT "https://zenodo.org/api/deposit/depositions/<DEPOSITION_ID>" \
  -H "Authorization: Bearer ${ZENODO_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "metadata": {
      "title": "PMITC: Prediction-Market Informed-Trading Casebook",
      "upload_type": "dataset",
      "version": "1.5.0",
      "description": "Source-traced register of publicly documented suspected informed trading on prediction markets (Polymarket and Kalshi), joined to public trades, matched controls, twin markets, placebo markets, and benchmarks.",
      "creators": [{"name": "<LAST_NAME>, <FIRST_NAME>"}],
      "license": "cc-by-4.0"
    }
  }'

# 4. Inspect draft in browser at https://zenodo.org/uploads/<DEPOSITION_ID>, then publish:
curl -sS -X POST "https://zenodo.org/api/deposit/depositions/<DEPOSITION_ID>/actions/publish" \
  -H "Authorization: Bearer ${ZENODO_TOKEN}"
```

### 3c. Publishing later versions under the same Concept DOI
- In the Zenodo web UI: open the existing record → click **New version** → upload the new `pmitc-v<VER>.zip` → update `"version"` → publish.
- Or via API: `POST https://zenodo.org/api/deposit/depositions/<DEPOSITION_ID>/actions/newversion`.

---

## Step 4: Post-Upload Verification Checklist

Complete every box before announcing the release:

- [ ] **Hugging Face Dataset Viewer loads:** Open `https://huggingface.co/datasets/<HF_USERNAME>/pmitc`, verify the Dataset Viewer renders `cases`, `claims`, `wallets`, `markets`, `episodes`, and `controls` without YAML/schema errors, and verify `load_dataset("<HF_USERNAME>/pmitc", "wallets", split="train")` works in a fresh Python session.
- [ ] **Kaggle preview works:** Open `https://www.kaggle.com/datasets/<KAGGLE_USERNAME>/pmitc-prediction-market-informed-trading`, confirm the file list, column previews, licence badge (**CC-BY-4.0**), and rendered card all look clean; switch from **Private → Public**.
- [ ] **Zenodo DOI resolves:** Open both `https://doi.org/<ZENODO_CONCEPT_DOI>` and `https://doi.org/<ZENODO_VERSION_DOI>` in an incognito browser window; confirm they resolve to the published Zenodo record and that the displayed MD5/SHA-256 matches `pmitc-v1.5.0.zip.sha256`.
- [ ] **Add DOI into dataset card & `CITATION.cff` as a patch version (`v1.5.1`):**
  1. Insert the minted Concept DOI and Version DOI into `dataset/release/README.md`, `dataset/release/docs/CITATION.cff`, and `dataset/release/dataset-metadata.json`.
  2. Bump version to `1.5.1` (patch release — data tables unchanged), rebuild `MANIFEST.json` and upload copies, re-run `verify_upload.py`.
  3. Push the patch update to GitHub, Hugging Face (`v1.5.1`), Kaggle (`kaggle datasets version`), and optionally Zenodo (**New version** under the same Concept DOI).

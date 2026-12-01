# PMITC v2 Blind Check Kit (Pending v2 Merge on `origin`)

**Status:** `dataset/v2/merged/claims.csv` does not exist on `origin` yet (checked all remote branches on 2026-12-01). Per instructions, only the builder script (`build_v2_kit.py`) has been prepared here.

## How to generate the kit once `dataset/v2/merged/claims.csv` is available

```bash
python3 dataset/release_prep/blind_check_v2/build_v2_kit.py
```

This draws a deterministic 40-row random sample (seed `192`) and writes:
- `dataset/release_prep/blind_check_v2/form.csv` (blind form — no extracted values)
- `dataset/release_prep/blind_check_v2/key.csv` (kept separately for scoring)
- `dataset/release_prep/blind_check_v2/INSTRUCTIONS.md`

## How to score a completed form

```bash
python3 dataset/release_prep/blind_check_v15/score_blind_check.py \
  --form dataset/release_prep/blind_check_v2/form.csv \
  --key dataset/release_prep/blind_check_v2/key.csv \
  --out-disagreements dataset/release_prep/blind_check_v2/disagreements.csv
```

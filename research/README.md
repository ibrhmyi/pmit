# PMIT Research Paper & Reproducible Analysis (`research/`)

This directory contains the pre-registration, reproducible analysis scripts, outputs, figures, LaTeX source, and compiled PDF for the PMIT v2.0.0 research paper.

## Directory Layout

- `registry.md` — Pre-registration of all studies (a)–(d) and Appendices (e)–(f), committed prior to running any analysis.
- `DECISIONS.md` — Log of conservative methodological decisions.
- `common.py` — Shared data loaders (local release tables + on-demand Hugging Face `ibrhmyi/pmit` cache), cluster bootstrap over `benchmark_group_id`, dominant-cluster sensitivity wrapper, and personal-name scrub checker.
- `study_a/` — Study (a): Leakage event study (abnormal pre-news price drift, share of final move before `t_news`, abnormal volume; case vs twin vs placebo).
- `study_b/` — Study (b): Luck base rate (fresh-wallet longshot winners in placebo markets; implied false-positive rate and Bayes PPV of insider heuristics).
- `study_c/` — Study (c): Allegation reliability (trade confirmation, contradictions, and amount checks by evidence grade and source family/class).
- `study_d/` — Study (d): Who pays? (counterparties of alleged pre-news buys, realized losses, market-maker vs non-MM split, post-event volume/participation withdrawal).
- `appendix_e/` — Appendix (e): Descriptive event-to-claim latency by venue and source type.
- `appendix_f/` — Appendix (f): Descriptive Kalshi vs Polymarket comparison on the 4 dual-venue cases.
- `paper/` — LaTeX source (`main.tex`, `references.bib`), generated figures (`figures/`), build script (`build.sh`), and compiled PDF (`pmit_paper.pdf`).

## Reproducing All Results

```bash
# 1. Run all study scripts (downloads large HF tables to research/.cache/ on demand)
python3 research/study_a/run_study_a.py
python3 research/study_b/run_study_b.py
python3 research/study_c/run_study_c.py
python3 research/study_d/run_study_d.py
python3 research/appendix_e/run_appendix_e.py
python3 research/appendix_f/run_appendix_f.py

# 2. Compile the LaTeX paper
bash research/paper/build.sh

# 3. Verify existing repo tests and zero personal names
python3 -m pytest -q pilot/tests
python3 dataset/tests/test_release.py
```

#!/usr/bin/env bash
# A77 rebuild driver: from the data/ inputs (and the pinned tape / Data API pulls) to every release table, baselines and P4.
# Usage: rebuild.sh [stage ...]   (no stage = all, in order). Each stage logs to $LOGD/<stage>.log and stops the run on error.
# Stages: inputs v21 tape pull wl fills labels mm_dir coord episodes positions post tables bench docs p4 tests
#   (default: all but p4 and tests; phase 2 = `rebuild.sh` then `rebuild.sh p4 tests`)
# Env (defaults in brackets):
#   DS     dataset dir of the checkout to build in [the dataset/ this script lives in]
#   HF     Polymarket-v1 cleaned layers @ 6d1bcd52 (daily_aligned/, daily_aligned_multi/) [~/work/hf]
#   WORK   tape-pass work dir (A, B, B9, C, P layers) [~/work/hf_pass]
#   TMP    DuckDB spill / scratch [~/work/tmp]     APIC / APIT  Data API trades of case / twin markets [~/work/api/case, ~/work/api/twin]
#   LOGD   stage logs [~/work/logs/rebuild]        PROCS  tape-pass processes [4]
#   PULL_LISTS  1 = re-pull the condition ids of logs/data_api_snapshot_*.csv plus every case market of data/markets.csv not yet pulled [1]
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
DS=${DS:-$(cd "$HERE/../../.." && pwd)}
HF=${HF:-$HOME/work/hf}; WORK=${WORK:-$HOME/work/hf_pass}; TMP=${TMP:-$HOME/work/tmp}
APIC=${APIC:-$HOME/work/api/case}; APIT=${APIT:-$HOME/work/api/twin}; LOGD=${LOGD:-$HOME/work/logs/rebuild}; PROCS=${PROCS:-4}
FREEZE=${FREEZE:-f741311e0e40e23dd42065131cff622b4c2c5a51}
export PMITC_GAMMA_SNAPSHOT=${PMITC_GAMMA_SNAPSHOT:-logs/gamma_profiles_snapshot_v2.csv}
PY=${PY:-python3}
mkdir -p "$WORK" "$TMP" "$APIC" "$APIT" "$LOGD" "$DS/logs/gamma_raw"
cd "$DS"
DES="standard age_matched winrate_matched open"

st_inputs() {  # A66/A68 frozen v2 inputs -> out/v2/tables (aggregate disclosures, Kalshi)
  $PY build/v2/freeze_inputs.py "$FREEZE"
  $PY build/v2/integrate.py "out/v2/inputs/$FREEZE"
  $PY build/v2/kalshi_ingest.py "out/v2/inputs/$FREEZE"
  if [ -n "${KALSHI_EXTRA:-}" ]; then $PY "$KALSHI_EXTRA"; fi  # v2.1 hook: A75 twin/placebo bars, if the merged branch ships a merge step
}
st_v21() {  # v2.1 A71/A72: verified times / cuts into data/markets.csv and data/contradictions.csv (idempotent). Runs where
  # build/v1/market_times.py + build/v2/keep_v1_cuts.py would run; those two are not rerun here (data/ is the input, DECISIONS.md).
  if [ -f build/v2_1/apply_v21.py ]; then $PY build/v2_1/apply_v21.py; else echo "no build/v2_1/apply_v21.py (v2.0.0 inputs)"; fi
}
st_tape() {  # catalog, main pass (A/B/C/P), twin pass (B9)
  $PY build/hf_catalog.py "$HF"
  $PY build/hf_pass_v7.py "$HF" "$WORK" "$PROCS"
  $PY build/hf_pass_v9.py "$HF" "$WORK" "$PROCS"
}
st_pull() {  # Data API v2: case and twin market trades, labelled-wallet activity (resumable; existing files are kept)
  $PY "$HERE/pull_lists.py" "$DS" "$TMP/pull_lists"
  for f in "$TMP"/pull_lists/case_*.txt; do [ -s "$f" ] && xargs -a "$f" $PY build/pull_market_trades.py "$APIC" & done; wait
  for f in "$TMP"/pull_lists/twin_*.txt; do [ -s "$f" ] && xargs -a "$f" $PY build/pull_market_trades.py "$APIT" & done; wait
  for f in "$TMP"/pull_lists/wallets_*.txt; do [ -s "$f" ] && $PY build/pull_activity.py "$f" & done; wait
}
st_wl() { $PY build/weak_labels.py "$WORK"; }
st_fills() { $PY build/v1/fills.py "$WORK" "$APIC" "$TMP" "$APIT"; $PY build/v1/econ.py "$TMP"; }
st_labels() {
  $PY build/v1/labels.py confirm
  $PY build/v2/prefix_resolution.py "out/v2/inputs/$FREEZE" "out/v1/fills/fills_*.parquet"
  $PY build/v2/add_resolved_prefixes.py
  $PY build/v1/labels.py confirm
}
st_mm_dir() { $PY build/v1/market_makers.py "$TMP"; $PY build/v1/directional.py "$TMP"; }
st_coord() { $PY build/v1/coordinated.py "$WORK" "$TMP"; }
st_episodes() {
  local v d sd
  for v in precise day; do for d in $DES; do $PY build/v1/episodes.py "$WORK" $v $d; done; done
  for sd in 193 194 195 196; do for d in $DES; do $PY build/v1/episodes.py "$WORK" precise $d $sd; done; done
}
st_positions() { $PY build/v1/positions_buckets.py "$WORK" "$TMP/pos" 6; }
st_post() {
  $PY build/v1/label_sets.py
  $PY build/v1/minutes.py "$TMP"
  $PY build/v1/hard_negatives.py "$WORK"
  $PY build/v1/amount_checks.py
  $PY build/v1/splits.py
}
st_tables() {
  $PY build/v1/tables.py; $PY build/v1/fills_release.py "$TMP"; $PY "$HERE/release_v2_tables_v20.py"
  if [ -d build/v2_1/d_moneygraph ] && [ -d build/v2_1/e_kalshi ]; then $PY "$HERE/release_v21_tables.py"; fi  # v2.1 A74/A75 tables
}
st_bench() {  # a stale checkpoint from another build would be resumed: remove it
  rm -f release/benchmarks/baselines.json.partial.json
  (cd release/benchmarks && $PY pmitc_bench.py --data ../data --out baselines.json)
}
st_docs() {  # generated docs, MANIFEST last so it hashes the final files
  $PY build/v1/card.py; $PY build/v1/figure.py; $PY build/v1/notebooks.py; $PY build/v1/codebook.py
}
st_p4() {  # A70 double run; writes logs/p4_determinism_v2.json (exit 1 = failure), copied to the v2.1 name when the v2.1 inputs are present
  local rc=0; $PY build/v2/p4_determinism.py "$WORK" "$TMP/p4" || rc=$?
  if [ -f build/v2_1/apply_v21.py ]; then cp logs/p4_determinism_v2.json logs/p4_determinism_v21.json; fi
  return $rc
}
st_tests() { $PY -m pytest -q tests; }

ALL="inputs v21 tape pull wl fills labels mm_dir coord episodes positions post tables bench docs"
for s in ${@:-$ALL}; do
  echo "[$(date -u +%FT%TZ)] start $s" | tee -a "$LOGD/timings.log"
  t0=$(date +%s); "st_$s" > "$LOGD/$s.log" 2>&1 || { echo "[$(date -u +%FT%TZ)] FAIL $s (see $LOGD/$s.log)" | tee -a "$LOGD/timings.log"; exit 1; }
  echo "[$(date -u +%FT%TZ)] done $s $(( $(date +%s) - t0 ))s" | tee -a "$LOGD/timings.log"
done

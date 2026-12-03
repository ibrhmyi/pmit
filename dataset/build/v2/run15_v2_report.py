"""Writes logs/run15_v2_report.md: the v2.0.0 build report. Every number is read from the release Parquet/JSON files (v2.0.0 in release/,
v1.5.1 from git 68f654c) and the build logs; nothing is typed by hand. Usage: python3 build/v2/run15_v2_report.py"""
import json, os, subprocess, tempfile
import duckdb, pandas as pd, pyarrow.parquet as pq

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")); REPO = os.path.dirname(D); BASE = "68f654c"
REL = os.path.join(D, "release"); DATA = os.path.join(REL, "data"); tmp = tempfile.mkdtemp()
J = lambda p: json.load(open(os.path.join(D, p)))
man2 = J("release/MANIFEST.json")
man1 = json.loads(subprocess.check_output(["git", "-C", REPO, "show", f"{BASE}:dataset/release/MANIFEST.json"], text=True))
rows = lambda man: {f["path"]: f["rows"] for f in man["files"]}
r1, r2 = rows(man1), rows(man2)
TABS = ["cases", "claims", "wallets", "markets", "claim_positions", "claim_wallet_links", "contradictions", "edges", "placebo_markets", "twin_markets",
        "hard_negatives", "episodes", "controls", "positions", "weak_labels", "market_minutes", "aggregate_disclosures", "kalshi_markets", "kalshi_market_minutes"]
cnt = lambda r, t: (sum(v for k, v in r.items() if k.startswith("data/fills_part")) if t == "fills" else r.get(f"data/{t}.parquet"))
tab = "\n".join(f"| {t} | {cnt(r1, t) if cnt(r1, t) is not None else '-'} | {cnt(r2, t)} |" for t in TABS + ["fills"])
for t in TABS:  # verify the manifest row counts against the files themselves
    assert pq.ParquetFile(os.path.join(DATA, f"{t}.parquet")).metadata.num_rows == cnt(r2, t), t
Y = J("logs/v2_yield.json"); FZ = J("logs/v2_input_freeze.json"); MS = J("logs/v2_merge_sources.json"); IR = J("logs/v2_integration_report.json")
P4 = J("logs/p4_determinism_v2.json"); KI = J("logs/v2_kalshi_ingest.json")
pr = pd.read_csv(os.path.join(D, "logs", "v2_prefix_resolution.csv"))
B = J("release/benchmarks/baselines.json")
gates = J("logs/run15_v2_gates.json") if os.path.exists(os.path.join(D, "logs", "run15_v2_gates.json")) else {}
up = J("logs/upload_copies_check.json") if os.path.exists(os.path.join(D, "logs", "upload_copies_check.json")) else {}


def rng(task, s="label_standard", model="logistic_regression", key="summary"):
    r = B["precise"][s].get(task, {}).get(key, {}).get(model)
    if not r or r.get("loco_min") is None:
        return "no evaluable fold"
    return f"{r['loco_min']:.3f}-{r['loco_max']:.3f} ({r['n_loco_folds']} of {r['n_loco_folds_all']})"


yl = "\n".join(f"| {s} | {v['v1']} | {v['v2']} | +{v['new']} | {v['lost']} |" for s, v in Y["wallet_level"].items())
al = "\n".join(f"| {s} | {v['v1']} | {v['v2']} | +{v['new']} |" for s, v in Y["alleged_positions_episodes_precise_reliable"].items())
gr = "\n".join(f"| {s} | {v['v1_groups_with_positive']} | {v['v2_groups_with_positive']} | {v['new_independent_groups']} ({', '.join(v['new_groups'])}) |"
               for s, v in Y["groups"].items() if "v1_groups_with_positive" in v)
p4d = "\n".join(f"| {k} | {r['episodes']['pass']} | {r['controls']['pass']} |" for k, r in P4["designs"].items())
heads = ["T1s", "T2s_vs_same", "T2w_vs_same", "T2open_vs_same"]
bt = "\n".join(f"| {t} | {rng(t)} | {rng(t, key='summary_a51')} | {rng(t, 'label_strict')} | {rng(t, 'label_broad')} |" for t in heads)
p2 = "\n".join(f"| {t}_restricted | {rng(t + '_restricted')} |" for t in heads[1:] if t + "_restricted" in B["precise"]["label_standard"])
p3 = B["precise"]["all_case_markets"].get("P3_market_type_flag", {})
lost = Y["wallet_level"]["label_broad"]["lost_pairs"]
txt = f"""# Run 15, part 3: PMITC v2.0.0 (Phase B)

Date: 2026-12-02. Branch `claude/pmitc-v2-build`. Rules: A66-A70 (pre-registered before any v2 code ran) and the dated Phase-B notes to A66/A67 and A70 P4 in PROTOCOL.md. Every number below is read from the release files by `build/v2/run15_v2_report.py`.

## B.1 Frozen inputs
`origin/claude/pmitc-v2-merge` @ `{FZ['commit']}`: {FZ['n_manifest_files']} of {FZ['n_manifest_files']} manifest SHA-256 verified (`{FZ['status']}`; `logs/v2_input_freeze.json`). Merge (`logs/v2_merge_sources.json`): claims {MS['claims']['v1']} + {MS['claims']['appended']}; {len(MS['claims_excluded_aggregate_only'])} AGGREGATE_ONLY claim excluded ({', '.join(x['claim_id'] for x in MS['claims_excluded_aggregate_only'])}); wallets +{MS['wallets']['appended']} (address, case) pairs; markets +{MS['markets']['appended']} rows ({MS['markets']['new_condition_ids']} new condition ids); claim positions +{MS['claim_positions']['appended']} ({MS['claim_positions']['unspecified_side_not_mapped']} unspecified-side rows not mapped).

## Tables (rows, v1.5.1 -> v2.0.0; MANIFEST, checked against the parquet files)
| table | v1.5.1 | v2.0.0 |
|---|---|---|
{tab}

## B.2 Headline detection-learning yield (`logs/v2_yield.json`)
Wallet-level positives ((wallet, case) pairs):

| set | v1.5.1 | v2.0.0 | new | lost |
|---|---|---|---|---|
{yl}

Lost: {lost} (A19: a v2 E6 oracle-resolution claim makes the case's label family `informed_trading;oracle_resolution`).

Alleged positions (A35; reliable precise episodes, distinct case/market/wallet/side):

| set | v1.5.1 | v2.0.0 | new |
|---|---|---|---|
{al}

Independent connected A37 groups holding a positive:

| set | v1.5.1 | v2.0.0 | new groups |
|---|---|---|---|
{gr}

Benchmark folds (A37 groups with >= 3 `label_standard` wallets): {Y['groups']['benchmark_folds_A37_ge3_label_standard']['v1']} -> {Y['groups']['benchmark_folds_A37_ge3_label_standard']['v2']}.

A67 prefixes (`logs/v2_prefix_resolution.csv`): {len(pr)} rows; {', '.join(f'{k} {v}' for k, v in pr.status.value_counts().items())}.

## B.3 Kalshi (A68)
`kalshi_markets` {KI['checks']['markets_rows']} markets, `kalshi_market_minutes` {KI['checks']['minutes_rows']:,} bars; keys unique; trader-identifier columns: {KI['checks']['trader_identifier_columns'] or 'none'}; {len(KI['checks']['rows_without_ticker'])} listed rows without a public ticker and {len(KI['checks']['markets_without_minutes'])} markets without bars are logged, not imputed.

## B.4 P4 deterministic double run (`logs/p4_determinism_v2.json`): {'PASS' if P4['pass'] else 'FAIL'}
| design | episodes identical | controls identical |
|---|---|---|
{p4d}

positions: {P4.get('positions', {}).get('pass')} (rows {P4.get('positions', {}).get('rows_run1')}; differing columns {P4.get('positions', {}).get('column_diffs')}); weak_labels: {P4.get('weak_labels', {}).get('pass')} (bytes identical {P4.get('weak_labels', {}).get('bytes_identical')}). Earlier failed runs are kept (`logs/p4_determinism_v2_failed_run1.json`, `_failed_run2.json`, `_failed_run3.json`) with the three dated notes to A70 P4 that fixed them (exact sums in weak_labels and the weighted median, exact f5, exact sums throughout positions; precision 1e-12 by the note after the first gate run).

## Benchmarks (A64 headline, A51 alongside; precise; logistic regression)
| task | label_standard A64 | label_standard A51 | label_strict | label_broad |
|---|---|---|---|---|
{bt}

P2 (secondary):

| task | label_standard A64 |
|---|---|
{p2}

P3 market-type check: {p3}

## Gates
{json.dumps(gates, indent=1) if gates else 'see below (filled by the gate step)'}

Upload copies: {up}
"""
open(os.path.join(D, "logs", "run15_v2_report.md"), "w").write(txt)
print("report written")

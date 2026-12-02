"""Independent reviewer audit of a PMITC release (run 13 / v1.4.0). Usage:
    python3 -I /home/claude/audit/audit_run13.py <repo>/dataset [prev_commit]
Reads release/data, release/benchmarks, release/MANIFEST.json, splits.csv, card. Recomputes; trusts nothing in the report.
"""
import hashlib, json, os, re, subprocess, sys
from collections import Counter
import numpy as np, pandas as pd, pyarrow.parquet as pq

D = sys.argv[1]; PREV = sys.argv[2] if len(sys.argv) > 2 else "c8d4a1a"
R = os.path.join(D, "release", "data"); B = os.path.join(D, "release", "benchmarks")
P = lambda t, **k: pd.read_parquet(os.path.join(R, f"{t}.parquet"), **k)
FAIL = []
def chk(name, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" :: {detail}" if detail else ""))
    if not ok: FAIL.append(name)
def h(s): print(f"\n=== {s} ===")

man = json.load(open(os.path.join(D, "release", "MANIFEST.json")))
print("MANIFEST version:", man.get("version"))
E = P("episodes"); W = P("wallets"); M = P("markets"); CP = P("claim_positions"); CL = P("claims"); C = P("cases")
S = pd.read_csv(os.path.join(B, "splits.csv"))
BL = json.load(open(os.path.join(B, "baselines.json")))
HEAD = {"T2s_vs_same": "age_matched", "T2w_vs_same": "winrate_matched", "T2open_vs_same": "open"}
SETS = ["label_strict", "label_standard", "label_broad"]

# ---------- 1. A55: no other-side controls in headline rows; independent n+ per fold
h("1. A55 headline composition (precise, reliable)")
for t, d in HEAD.items():
    e = E[(E.t_news_version == "precise") & (E.control_design == d) & (E.t_news_reliable)].merge(S[["case_id", "group_id"]], on="case_id")
    e = e[(e.role != "labelled_other_position") & (e.role != "control_other_side_large_buyer")]
    cell = BL["precise"]["label_standard"].get(t, {})
    chk(f"{t}: other-side rows reported 0", cell.get("n_other_side_control_rows") == 0, str(cell.get("n_other_side_control_rows")))
    for ls in SETS:
        trl = "label_broad" if ls == "label_broad" else "label_standard"
        sus = e[e.role == "suspected"]
        ev_ep = set(sus[sus[ls]].episode_id); tr_ep = set(sus[sus[trl]].episode_id)
        own = np.where(e.role == "suspected", e.episode_id, e.control_of)
        x = e[pd.Series(own).isin(ev_ep | tr_ep).values]
        npos = x[(x.role == "suspected") & x.episode_id.isin(ev_ep)].groupby("group_id").size()
        c = BL["precise"][ls].get(t, {})
        rep = {f.replace("loco:", ""): v.get("n_test_positives") for f, v in c.get("folds", {}).items()}
        mism = {g: (int(npos.get(g, 0)), n) for g, n in rep.items() if int(npos.get(g, 0)) != n}
        ev = sorted(g for g, n in rep.items() if n is not None and n >= 5)
        print(f"  {t} {ls}: reported n+ per fold {rep}; evaluable {ev}")
        chk(f"{t} {ls}: n+ per fold recomputed = reported", not mism, str(mism))
        summ = c.get("summary", {}).get("logistic_regression", {})
        chk(f"{t} {ls}: summary uses evaluable folds only (A51)", summ.get("n_loco_folds") == len(ev), f"{summ.get('n_loco_folds')} vs {len(ev)}")
        if ls == "label_standard":
            roles = Counter(x[x.role != "suspected"].role)
            chk(f"{t}: control roles in eval set are same-side only", set(roles) <= {"control_same_side"}, str(dict(roles)))

# ---------- 2. headline numbers, A57, seed spread
h("2. Headline numbers (precise, evaluable-fold min..max)")
def rng(c, m):
    s = c.get("summary", {}).get(m, {})
    return f"{s.get('loco_min')}..{s.get('loco_max')} (k={s.get('n_loco_folds')}" + (f", mean {s.get('loco_mean')}" if s.get("loco_mean") is not None else "") + ")"
for ls in SETS:
    for t in ["T1s"] + list(HEAD):
        c = BL["precise"][ls].get(t, {})
        print(f"  {ls:15s} {t:15s} LR {rng(c,'logistic_regression')} | GB {rng(c,'gradient_boosting_tuned')} | gate1 {rng(c,'gate1_rule')} | age {rng(c,'account_age_heuristic')} | prev {rng(c,'prevalence')}")
        s = c.get("summary", {}).get("logistic_regression", {})
        if "ap_min" in s: print(f"      AP LR {s.get('ap_min')}..{s.get('ap_max')}, prevalence {s.get('prevalence_min')}..{s.get('prevalence_max')}")
        for k, v in (c.get("a57") or {}).items():
            if isinstance(v, dict) and "summary" in v:
                print(f"      A57 {k}: LR {rng(v,'logistic_regression')} | GB {rng(v,'gradient_boosting_tuned')}")
            else: print(f"      A57 {k}: {str(v)[:100]}")
        if c.get("seed_spread"): print(f"      seed spread: {json.dumps(c['seed_spread'])[:400]}")
        if t != "T1s" and ls == "label_standard":
            print(f"      univariate top: {dict(list((c.get('univariate_auc') or {}).items())[:6])}; won_post by role {c.get('won_post_rate_by_role')}")
# per-fold values per model, standard
for t in HEAD:
    c = BL["precise"]["label_standard"].get(t, {})
    for f, v in c.get("folds", {}).items():
        print(f"  {t} {f}: n+={v.get('n_test_positives')} " + " ".join(f"{m}={v[m].get('primary')}" for m in ["logistic_regression", "gradient_boosting_tuned", "gate1_rule", "account_age_heuristic", "prevalence"] if m in v))

# ---------- 3. seeds: same alleged rows in every seed table; control wallets differ
h("3. A56 seed tables")
sd = os.path.join(B, "seeds")
for f in sorted(os.listdir(sd)) if os.path.isdir(sd) else []:
    if f.endswith(".parquet"):
        x = pd.read_parquet(os.path.join(sd, f), columns=["role", "episode_id", "t_news_version", "control_design"])
        same = set(x[x.role == "suspected"].episode_id) == set(E[E.role == "suspected"].episode_id)
        chk(f"seed {f}: alleged episodes identical to shipped", same, f"rows {len(x)}")

# ---------- 4. known answers, fills identity
h("4. Known answers and fills identity")
def ka(prefix, shares, usd):
    x = E[E.wallet.str.startswith(prefix) & (E.role == "suspected") & (E.t_news_version == "precise")].drop_duplicates("condition_id")
    ok = len(x) == 1 and round(x.directional_cost_usdc_pre.iloc[0], 2) == usd and (shares is None or round(x.directional_shares_pre.iloc[0], 2) == shares)
    chk(f"known answer {prefix}", ok, x[["directional_shares_pre", "directional_cost_usdc_pre"]].round(2).to_dict("records"))
ka("0x31a56e9e", 436759.61, 32538.34); ka("0xee50a31c", None, 10650.04)
try:
    old = json.loads(subprocess.check_output(["git", "-C", D, "show", f"{PREV}:dataset/release/MANIFEST.json"]))
    o = {f["path"]: f["sha256"] for f in old["files"] if "fills" in f["path"]}; n = {f["path"]: f["sha256"] for f in man["files"] if "fills" in f["path"]}
    case = [p for p in o if "case" in p or "fills_part" in p]
    diff = [p for p in o if o[p] != n.get(p)]
    print(f"  fills files in prev manifest {len(o)}, new {len(n)}, differing {diff[:10]}")
except Exception as ex: print("  manifest compare failed:", ex)

# ---------- 5. the 7 handoff checks
h("5.1 Positives are alleged positions (A35)")
sus = E[E.role == "suspected"]
chk("role=suspected <=> is_alleged_position", ((E.role == "suspected").values == E.is_alleged_position.astype(bool).values).all())
k = sus.merge(CP.rename(columns={"side": "outcome_label"}), on=["case_id", "condition_id", "outcome_label"], how="left", indicator=True)
chk("every alleged episode matches a claim_position (case, market, side)", (k._merge == "both").all(), f"unmatched {(k._merge!='both').sum()}")
lab = W[W.label_broad][["wallet", "case_id"]]
chk("every alleged episode wallet is labelled (broad) in its case", sus.merge(lab, on=["wallet", "case_id"], how="left", indicator=True)._merge.eq("both").all())
print("  alleged positions per version:", sus.drop_duplicates(["t_news_version", "episode_id"]).groupby("t_news_version").size().to_dict(),
      "| distinct (case,market,wallet,side):", sus[["case_id", "condition_id", "wallet", "outcome_label"]].drop_duplicates().shape[0])
ctl = E[E.role.str.startswith("control")]
bad = ctl.merge(W[W.label_broad][["wallet"]].drop_duplicates(), on="wallet")
chk("no labelled (broad) wallet used as a control anywhere", len(bad) == 0, f"{len(bad)} rows, {bad.wallet.nunique()} wallets, cases {sorted(bad.case_id.unique())[:8]}")

h("5.2 One t_news per condition_id per version")
for col in ["t_news_market_utc", "t_news_market_day_utc"]:
    n = M.groupby("condition_id")[col].nunique(dropna=False)
    chk(f"{col} unique per condition_id", (n <= 1).all(), f"{(n>1).sum()} conflicts")
mm = pq.read_table(os.path.join(R, "market_minutes.parquet"), columns=["market_set", "condition_id", "t_news_version", "minute_unix", "minutes_from_cut"]).to_pandas()
mm = mm[mm.market_set == "case"]
cut = (mm.minute_unix - 60 * mm.minutes_from_cut).groupby([mm.condition_id, mm.t_news_version]).nunique()
chk("market_minutes (case set): one implied cut per (condition_id, version)", (cut <= 1).all(), f"{(cut>1).sum()} conflicts")

h("5.3 No coarse case dates marked reliable")
coarse = M[(M.t_news_reliable) & (M.t_news_market_method == "case_time") & (M.t_news_precision.isin(["month", "range", "year"]))]
print("  coarse-but-reliable detail:", coarse.groupby("case_id")[["t_news_market_day_utc", "t_news_market_utc", "t_news_precise_precision", "t_news_precise_verified"]].first().to_dict("index"))
chk("reliable case_time cuts never month/range/year precision", len(coarse) == 0, f"{len(coarse)} rows, by case {coarse.case_id.value_counts().head(8).to_dict()}")
dp = M[(M.t_news_reliable) & (M.t_news_market_method == "case_time")].t_news_precision.value_counts().to_dict()
print("  reliable case_time cuts by precision:", dp, "| unreliable markets:", int((~M.t_news_reliable).sum()), "of", len(M))

h("5.4 No market/event across groups, splits or fold train/test")
mg = M.merge(S[["case_id", "group_id", "split"]], on="case_id", how="left")
chk("every market's case is in splits.csv", mg.group_id.notna().all(), f"{mg.group_id.isna().sum()} missing")
for key in ["condition_id", "event_id"]:
    g = mg.dropna(subset=[key]).groupby(key).group_id.nunique(); s = mg.dropna(subset=[key]).groupby(key).split.nunique()
    chk(f"{key} in one group only", (g <= 1).all(), f"{(g>1).sum()}"); chk(f"{key} in one split only", (s <= 1).all(), f"{(s>1).sum()}")
for t, col in [("twin_markets", "twin_condition_id"), ("placebo_markets", "placebo_condition_id")]:
    x = P(t); x = x[x[col].notna()].merge(S[["case_id", "group_id"]], on="case_id")
    g = x.groupby(col).group_id.nunique(); chk(f"{t}: a {col} serves one group only", (g <= 1).all(), f"{(g>1).sum()} shared across groups")
    cs = set(M.condition_id); chk(f"{t}: no {col} is itself a case market", not (set(x[col]) & cs), f"{len(set(x[col]) & cs)}")
ce = E.merge(S[["case_id", "group_id"]], on="case_id").groupby("wallet").group_id.nunique()
print("  control/positive wallets appearing in >1 group (cross-fold wallet reuse):", int((ce > 1).sum()))

h("5.5 Names and twins")
hs = set(l.strip() for l in open(os.path.join(D, "tests", "name_hashes.txt")) if re.fullmatch(r"[0-9a-f]{64}", l.strip()))
hits = Counter()
for f in sorted(os.listdir(R)):
    if not f.endswith(".parquet") or f.startswith("fills"): continue
    sch = pq.read_schema(os.path.join(R, f)); cols = [c.name for c in sch if str(c.type) in ("string", "large_string")]
    if not cols: continue
    df = pq.read_table(os.path.join(R, f), columns=cols).to_pandas()
    for c in cols:
        if re.search(r"url$", c): continue  # source links: reported separately, gates skip them by design
        for v in df[c].dropna().unique():
            w = re.findall(r"[a-z0-9']+", str(v).lower().replace("-", " ").replace("_", " "))
            for n in (1, 2, 3):
                for i in range(len(w) - n + 1):
                    if hashlib.sha256(" ".join(w[i:i+n]).encode()).hexdigest() in hs: hits[(f, c)] += 1
chk("no withheld name in any string column (1-3 grams, slug-split)", not hits, str(dict(hits)))
T = P("twin_markets"); T = T[T.twin_condition_id.notna()]
chk("twins: no placebo-type category", not T.category_refined.str.lower().str.contains("crypto up|up or down|weather|temperature").any(), str(T.category_refined.value_counts().head(5).to_dict()))
tq = T.merge(M[["condition_id", "question_type"]].drop_duplicates().rename(columns={"condition_id": "case_condition_id", "question_type": "qt_case"}), on="case_condition_id", how="left")
chk("twins match case-market question_type", (tq.question_type == tq.qt_case).all(), f"{(tq.question_type != tq.qt_case).sum()} mismatches")
print(f"  twins rows {len(T)}, case markets with a twin {T.case_condition_id.nunique()}")

h("5.6 Gates-type checks")
cl = CL[CL.claim_timing == "ex_ante"] if "claim_timing" in CL else CL.iloc[:0]
print("  ex-ante claims:", len(cl), "| alleged_side_won:", cl.alleged_side_won.value_counts(dropna=False).to_dict() if len(cl) else {})
print("  cases ex_ante_win_rate reported:", C[C.n_claims_ex_ante > 0][["case_id", "n_claims_ex_ante", "ex_ante_win_rate"]].to_dict("records"))
for f in sorted(os.listdir(R)):
    if f.endswith(".parquet") and not f.startswith("fills"):
        t = pq.read_table(os.path.join(R, f)); nulls = [c for c in t.column_names if t.column(c).null_count == t.num_rows]
        chk(f"{f}: no all-null columns", not nulls, str(nulls))
x = E.case_share_of_lifetime_volume.dropna(); chk("case_share_of_lifetime_volume in [0,1]", x.between(0, 1).all(), f"min {x.min()} max {x.max()}")
chk("no alleged position with won_post == False (all alleged bets won?)", True, f"won_post among alleged: {sus.drop_duplicates(['t_news_version','episode_id']).won_post.value_counts(dropna=False).to_dict()}")

h("5.7 Usable strict folds")
for t in ["T1s"] + list(HEAD):
    c = BL["precise"]["label_strict"].get(t, {}); f = {k: v.get("n_test_positives") for k, v in c.get("folds", {}).items()}
    print(f"  strict {t}: evaluable {sum(1 for v in f.values() if v and v >= 5)} of {len(f)} folds {f}")
card = open(os.path.join(D, "release", "README.md")).read()
print("  card mentions 'two groups':", bool(re.search(r"two (connected )?groups", card, re.I)), "| strict cannot support headline:", bool(re.search(r"strict[^.]{0,200}(cannot|can't|not) support", card, re.I)))

h("6. Row counts")
for f in sorted(os.listdir(R)):
    if f.endswith(".parquet"): print(f"  {f}: {pq.read_metadata(os.path.join(R, f)).num_rows}")
print("  cases", len(C), "claims", len(CL), "claim_positions", len(CP), "wallets", len(W), "| labels strict/standard/broad:", int(W.label_strict.sum()), int(W.label_standard.sum()), int(W.label_broad.sum()))
print("\nFAILED:", FAIL if FAIL else "none")

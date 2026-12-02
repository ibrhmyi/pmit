"""v2.0 sections of the dataset card (imported by build/v1/card.py). Every number is computed here from the release tables and the frozen
v2 inputs (logs/v2_input_freeze.json names the commit): Chapman lower bound (recomputed from actor_cases and checked against the freeze
manifest), outside-list coverage, source concentration, venues / tiers / Kalshi scope, conduct_type vs charge_basis, the blind-check and
money-graph placeholders, and the explicit limits."""
import json, math, os
import pandas as pd


def chapman(a, b, m):
    nA, nB, S = a + m, b + m, a + b + m
    N = (nA + 1) * (nB + 1) / (m + 1) - 1
    var = (nA + 1) * (nB + 1) * a * b / ((m + 1) ** 2 * (m + 2))
    se = math.sqrt(var); f0 = N - S
    C = math.exp(1.96 * math.sqrt(math.log(1 + var / f0 ** 2))) if f0 > 0 else 1.0
    return dict(a_only=a, b_only=b, both=m, n_a=nA, n_b=nB, observed=S, N=N, se=se, log_lo=S + f0 / C, log_hi=S + f0 * C,
                wald_lo=max(S, N - 1.96 * se), wald_hi=N + 1.96 * se)


def sections(D, REL):
    fz = json.load(open(os.path.join(D, "logs", "v2_input_freeze.json")))
    IN = os.path.join(D, fz["extracted_to"])
    rd = lambda p: pd.read_csv(p, dtype=str, keep_default_na=False)
    ac = rd(os.path.join(IN, "actor_cases.csv"))
    man = json.load(open(os.path.join(IN, "FREEZE_MANIFEST_V2_META.json")))["summary_counts"]
    data = os.path.join(REL, "data")
    cs = pd.read_parquet(os.path.join(data, "cases.parquet"))
    out = {}
    # --- Chapman (A66 card requirement): new + v1-split positive actor_cases found in the fixed-matrix sweep
    s = ac[(ac.is_positive == "true") & ac.dedupe_v1.isin(["new_actor_case", "v1_split_actor_case"]) & (ac.in_sweep_overlap == "true")]
    fb = s.found_by.value_counts()
    ch = chapman(int(fb.get("A_only", 0)), int(fb.get("B_only", 0)), int(fb.get("both", 0)))
    mref = man["chapman_new_split_positive_post_step2"]
    assert abs(ch["N"] - mref["chapman_n"]) < 0.01 and (ch["a_only"], ch["b_only"], ch["both"]) == (mref["a_only"], mref["b_only"], mref["both"]), (ch, mref)
    allpos = ac[(ac.is_positive == "true") & (ac.in_sweep_overlap == "true")].found_by.value_counts()
    ch_all = chapman(int(allpos.get("A_only", 0)), int(allpos.get("B_only", 0)), int(allpos.get("both", 0)))
    cov = rd(os.path.join(IN, "coverage_comparison.csv"))
    g = cov.groupby("outside_list").agg(items=("outside_item", "size"), in_pmitc=("in_pmitc", lambda x: int((x == "true").sum())),
                                        out=("reason_if_out", lambda x: "; ".join(f"{k} {v}" for k, v in x[x != ""].value_counts().items()))).sort_values("items", ascending=False)
    rows = "\n".join(f"| {k} | {r['items']} | {r['in_pmitc']} | {r['out'] or '-'} |" for k, r in g.iterrows())
    out["coverage"] = f"""## Coverage (how much of the documented universe this is)

**Capture-recapture lower bound (Chapman).** Two independent searchers ran the same pre-registered query matrix (PROTOCOL_v2). Over the **new and v1-split positive actor-cases found in the matrix sweep**, searcher A found {ch['n_a']} and B found {ch['n_b']}, {ch['both']} by both ({ch['observed']} distinct). Chapman's estimate is **N̂ = {ch['N']:.2f}** (SE {ch['se']:.2f}; 95% CI {ch['log_lo']:.2f}-{ch['log_hi']:.2f} log-transformed, {ch['wald_lo']:.2f}-{ch['wald_hi']:.2f} Wald), i.e. the sweep observed about {ch['observed'] / ch['N']:.0%} of the estimated population. Over all positive actor-cases of the sweep (existing v1 cases included): A {ch_all['n_a']}, B {ch_all['n_b']}, both {ch_all['both']}, N̂ = {ch_all['N']:.2f} ({ch_all['log_lo']:.2f}-{ch_all['log_hi']:.2f}). **Read N̂ as a lower bound**: the searchers shared the query matrix, the official anchor documents (CFTC releases, the Kalshi notice bucket) and an open-source seed list, so their captures are positively dependent, which biases Chapman downward; it also counts only what is publicly documented. Numbers recomputed from `actor_cases` and equal to the frozen manifest.

**Outside-list check.** {len(cov)} items from {cov.outside_list.nunique()} outside lists were looked up: {int((cov.in_pmitc == 'true').sum())} are in PMITC; the {int((cov.in_pmitc != 'true').sum())} that are not are out of scope or unreadable (reasons below).

| Outside list | Items | In PMITC | Not in PMITC (reason) |
|---|---|---|---|
{rows}
"""
    # --- source concentration
    pos = cs[cs.is_positive == True]  # noqa: E712
    sf = pos.source_family.value_counts()
    acp = ac[ac.is_positive == "true"]
    org = acp.primary_source_org.value_counts()
    top_orgs = org[org == org.max()]
    out["sources"] = f"""## Source concentration

Of the {len(pos)} positive cases with a v2 actor-case, the largest source family is **{sf.index[0]}** ({sf.iloc[0]}, {sf.iloc[0] / len(pos):.1%}); then {", ".join(f"{k} {v} ({v / len(pos):.1%})" for k, v in sf.iloc[1:].items())}. The largest single primary source organisation{'s are' if len(top_orgs) > 1 else ' is'} {" and ".join(f"**{k}**" for k in top_orgs.index)} with {org.max()} of {len(acp)} positive actor-cases ({org.max() / len(acp):.1%}) each. No single organisation dominates, but each family brings its own selection rule (exchanges see their own KYC traders; on-chain analysts see fresh wallets with large longshot bets; watchdog screens see rule hits)."""
    # --- venues
    v = cs[cs.actor_case_id.notna()].groupby(["venue", "venue_tier"]).agg(cases=("case_id", "size"), positive=("is_positive", "sum")).reset_index()
    vrows = "\n".join(f"| {r.venue} | {r.venue_tier} | {r.cases} | {int(r.positive)} |" for r in v.itertuples())
    km, kmm = pd.read_parquet(os.path.join(data, "kalshi_markets.parquet")), pd.read_parquet(os.path.join(data, "kalshi_market_minutes.parquet"))
    out["venues"] = f"""## Venues, venue tiers and the Kalshi scope

| Venue | Tier | Cases (with a v2 actor-case) | Positive |
|---|---|---|---|
{vrows}

Wallet-level tables (fills, positions, episodes, controls, labels on addresses) cover **Polymarket only**. Kalshi cases have no public trader identifiers: they appear in `cases`, `claims` and, at market level only, in `kalshi_markets` ({len(km)} markets in {km.case_id.nunique()} cases) and `kalshi_market_minutes` ({len(kmm):,} minute bars of public trades: counts, volume and Yes-price bars, no account field). These two tables are for market-level analysis and are excluded from every wallet-level task (A68). Betting-exchange and UK bookmaker cases appear in `cases` and `claims` only."""
    # --- conduct vs charge basis
    ct = cs[cs.conduct_type.notna()].groupby("conduct_type").agg(cases=("case_id", "size"), positive=("is_positive", "sum"), with_charge=("charge_basis", lambda x: int(x.notna().sum())))
    crows = "\n".join(f"| {k} | {r.cases} | {int(r.positive)} | {r.with_charge} |" for k, r in ct.iterrows())
    out["conduct"] = f"""## Conduct type versus charge basis

`cases.conduct_type` is the v2 merge's classification of the alleged conduct (R1-R5: insider MNPI or outcome control are positive; manipulation without MNPI, wash or self trading, oracle disputes and unclear cases are not). `cases.charge_basis` is the regulator's, court's or exchange's own legal label, quoted where available. They are kept apart on purpose: an exchange can fine a trader under a rule named for manipulation for trading on a race they control, and a press "insider" story can carry no charge at all. Use `conduct_type` (and `is_positive`) for labels; use `charge_basis` only to describe the enforcement record.

| conduct_type | Cases | Positive | With a charge_basis |
|---|---|---|---|
{crows}"""
    # --- placeholders and limits
    bc = os.path.join(D, "logs", "blind_check_sample.csv")
    import csv
    n15 = sum(1 for _ in csv.reader(open(bc, newline=""))) - 1 if os.path.exists(bc) else 0
    kit = os.path.join(IN, "blind_check_v2", "form.csv")
    n20 = sum(1 for _ in csv.reader(open(kit, newline=""))) - 1 if os.path.exists(kit) else 0
    out["placeholders"] = f"""## Human verification (pending; placeholders)

| Check | Items | Status | Extraction error rate | Wilson 95% CI |
|---|---|---|---|---|
| Blind second extraction, v1.5 sample (`logs/blind_check_sample.csv`) | {n15} | pending (human reader) | _to be filled_ | _to be filled_ |
| Blind second extraction, v2.0 kit (`blind_check_v2/`, Cohen's kappa + Wilson CI script) | {n20} | pending (human reader) | _to be filled_ | _to be filled_ |
| `money_graph.py` funding-link verification | - | not run (needs an archive Polygon RPC) | verified links: _to be filled_ | - |

Until these are filled, the extraction error rate of the claims is unknown."""
    ep = pd.read_parquet(os.path.join(data, "episodes.parquet"), columns=["role", "is_alleged_position", "won_post", "t_news_version", "control_design"])
    al = ep[(ep.role == "suspected") & ep.is_alleged_position & (ep.control_design == "standard")]
    n_al, n_won, n_lost = len(al), int((al.won_post == True).sum()), int((al.won_post == False).sum())  # noqa: E712
    won_line = (f"**Every alleged bet won.** All {n_al} alleged episodes (standard design, both news-time versions) won"
                if n_lost == 0 else f"**Almost every alleged bet won.** {n_won} of {n_al} alleged episodes (standard design, both news-time versions) won, {n_lost} lost")
    out["limits"] = """## Explicit limits (read before using the labels)

- **Labels are selected allegations.** A row is a positive because a named source alleged it and the case passed the protocol, not because informed trading was proven; only E1 is adjudicated, and most E1 cases are Kalshi KYC traders without public wallets.
- """ + won_line + """; sources notice winners. Outcome-based features therefore cannot be validated as detectors here, and controls are matched to remove the outcome.
- **No trader identifiers on Kalshi.** Kalshi cases support market-level analysis only.
- **Unpublished enforcement is invisible.** Platforms and regulators handle cases they never publish (see `aggregate_disclosures`: e.g. hundreds of investigations announced without case detail); PMITC holds only what was made public, so prevalence cannot be estimated from it.
- **Coverage is a lower bound** (Chapman above), concentrated in a few source families and in viral, fresh-wallet, longshot patterns."""
    out["chapman"] = ch
    return out

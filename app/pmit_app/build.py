"""Deterministic public-only build. No network, private logs, or full fills needed."""
import argparse
import csv
import hashlib
import html
import json
import math
import re
import shutil
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
DISCLAIMER = "Labels are public allegations, not findings of guilt. Screens and winning trades do not establish informed trading."
EXCLUDED = {"bubblemaps-military-cluster", "zachxbt-axiom-2026-02"}
GRADES = {"E1": "Adjudicated", "E2": "Charged / sanctioned allegation", "E3": "Official investigation",
          "E4": "On-chain analysis", "E5": "Press / secondary report", "E6": "Rule screen"}


def h(value):
    return html.escape(str(value or ""), quote=True)


def read_csv(data, name):
    with (data / (name + ".csv")).open(newline="") as file:
        return list(csv.DictReader(file))


def number(value):
    try:
        x = float(value)
        return x if math.isfinite(x) else None
    except (ValueError, TypeError):
        return None


def safe_url(value):
    parsed = urlparse(str(value))
    return value if parsed.scheme in ("https", "http") and parsed.netloc and not parsed.username else ""


def json_script(value):
    return json.dumps(value, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c").replace("&", "\\u0026")


def group_rows(rows, key="case_id"):
    grouped = defaultdict(list)
    for row in rows:
        grouped[row[key]].append(row)
    return grouped


def independence(cases):
    def n(rows):
        return len({c["benchmark_group_id"] or c["case_id"] for c in rows})
    return {"all": n(cases), "without_two_groups": n([c for c in cases if
            (c["benchmark_group_id"] or c["case_id"]) not in EXCLUDED])}


def layout(title, body, depth=0, script="", data=None):
    prefix = "../" * depth
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="PMIT public allegations, evidence and matched prediction-market comparisons.">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'none'; object-src 'none'; base-uri 'none'">
<title>{h(title)} · PMIT</title><link rel="icon" href="{prefix}assets/icon.svg"><link rel="stylesheet" href="{prefix}assets/style.css"></head>
<body><a class="skip" href="#main">Skip to content</a><header><a class="brand" href="{prefix}index.html"><span class="mark">P</span> PMIT <span class="brand-sub">/ evidence explorer</span></a>
<a class="repo" href="https://github.com/ibrhmyi/pmit">Dataset & protocol ↗</a></header>
<main id="main">{body}</main><footer><strong>Research, not accusation.</strong> {h(DISCLAIMER)}<br>
<span>PMIT v2.0.0 · Public release snapshot · No live alerts, notifications or private forward-test data.</span>
<a href="https://github.com/ibrhmyi/pmit/blob/main/CONTRIBUTING.md">Corrections & right of reply ↗</a></footer>
{f'<script id="page-data" type="application/json">{json_script(data)}</script>' if data is not None else ''}
{f'<script src="{prefix}assets/{script}" defer></script>' if script else ''}</body></html>'''


def shrink_path(frame, x, y, limit=300):
    values = [(number(a), number(b)) for a, b in zip(frame[x], frame[y])]
    values = [(a, b) for a, b in values if a is not None and b is not None]
    values.sort()
    if len(values) > limit:
        # Preserve actual observations (not a falsely labelled average).
        indices = {round(i * (len(values) - 1) / (limit - 1)) for i in range(limit)}
        values = [values[i] for i in sorted(indices)]
    return [[round(a, 4), round(b, 6)] for a, b in values]


def price_paths(data):
    cols = ["market_set", "case_id", "condition_id", "t_news_version", "minutes_from_cut", "vwap_price_usdc", "usdc"]
    frame = pd.read_parquet(data / "market_minutes.parquet", columns=cols,
                            filters=[("t_news_version", "==", "precise")])
    paths = defaultdict(dict)
    for (case, market_set, condition), group in frame.groupby(["case_id", "market_set", "condition_id"], sort=True):
        paths[case][condition] = {"set": market_set, "points": shrink_path(group, "minutes_from_cut", "vwap_price_usdc"),
                                  "volume": round(float(group.usdc.sum()), 2), "original_minutes": len(group)}
    return paths


def public_wallets(data):
    # A public URL alone is not enough. Only address_in_claim provenance passes.
    claims = {c["claim_id"]: c for c in read_csv(data, "claims")}
    allowed = {}
    for link in read_csv(data, "claim_wallet_links"):
        claim = claims.get(link["claim_id"], {})
        url = safe_url(claim.get("url", ""))
        if link["link_type"] == "address_in_claim" and url and re.fullmatch(r"0x[0-9a-fA-F]{40}", link["wallet"]):
            allowed[(link["case_id"], link["wallet"].lower())] = url
    return allowed


def render_case(case, markets, claims, episodes, controls, twins, placebos, paths, kalshi, kalshi_bars, allowed):
    case_id = case["case_id"]
    grade = case["case_grade"]
    sources = sorted({(c["source_name"], safe_url(c["url"]), c["evidence_grade"], c["stance"], c["claim_date"]) for c in claims if safe_url(c["url"])})
    source_html = "".join(f'<li><div><a href="{h(url)}" rel="noreferrer">{h(name or urlparse(url).hostname)} ↗</a><span class="pill">{h(g)} · {h(GRADES.get(g, "Evidence grade unavailable"))}</span></div><small>{h(stance.replace("_", " "))} · {h(date)}</small></li>' for name, url, g, stance, date in sources)
    source_html = source_html or '<li>No public source URL in the release.</li>'
    market_data = []
    market_rows = []
    for m in markets:
        condition = m["condition_id"]
        path = paths.get(condition, {})
        alleged = [e for e in episodes if e["condition_id"] == condition]
        cutoff = m["t_news_precise_utc"]
        buys = []
        for e in alleged:
            hours = number(e["hours_first_buy_to_tnews"])
            price = number(e["first_price_usdc"])
            if hours is not None and price is not None:
                buys.append({"x": round(-60 * hours, 4), "y": price,
                             "amount": number(e["pre_buy_usdc"])})
        matched = []
        for label, rows, idcol, slugcol in [("Twin", twins, "twin_condition_id", "twin_slug"),
                                            ("Placebo", placebos, "placebo_condition_id", "placebo_slug")]:
            for row in rows:
                if row["case_condition_id"] != condition or not row[idcol]:
                    continue
                p = paths.get(row[idcol], {})
                matched.append({"kind": label, "id": row[idcol], "title": row[slugcol] or row[idcol],
                                "points": p.get("points", []), "relaxation": row["relaxation"]})
        market_data.append({"id": condition, "title": m["question"] or "Title withheld by release",
                            "venue": "Polymarket", "cutoff": cutoff, "reliable": m["t_news_reliable"] == "True",
                            "precision": m["t_news_precise_precision"], "cutoff_source": safe_url(m["t_news_precise_source"]),
                            "points": path.get("points", []), "buys": buys, "matched": matched,
                            "price_note": "Polymarket minute-level pooled-token VWAP; mixes outcomes, not a YES probability. Gold ticks mark alleged first-buy TIMES only, not prices on the pooled axis. The all-times view includes every released alleged-buy time; path data may cover less.",
                            "original_minutes": path.get("original_minutes", 0)})
        market_rows.append(f'<tr><td>{h(m["question"] or "Title withheld by release")}</td><td>{h(cutoff or "Unavailable")}</td><td>{h(m["t_news_precise_precision"] or "unknown")}</td><td>{"Reliable" if m["t_news_reliable"] == "True" else "Unreliable — excluded from default benchmarks"}</td></tr>')
    for market in kalshi:
        bars = [b for b in kalshi_bars if b["ticker"] == market["ticker"]]
        # Kalshi release has no verified market cut. Never manufacture one from a claim date.
        pts = [[datetime.fromisoformat(b["minute_utc"].replace("Z", "+00:00")).timestamp(), number(b["vwap_yes_price_usd"])] for b in bars]
        pts = [p for p in pts if p[1] is not None]
        if len(pts) > 300:
            pts = [pts[round(i * (len(pts) - 1) / 299)] for i in range(300)]
        market_data.append({"id": market["ticker"], "title": f'{market["title"] or "Kalshi contract"} · {market["ticker"]}', "venue": "Kalshi",
                            "cutoff": "", "reliable": False, "precision": "not released", "cutoff_source": "", "points": pts,
                            "buys": [], "matched": [], "price_note": "Kalshi YES VWAP in USD. Public market-level bars only; no trader IDs, alleged-buy attribution or verified cutoff released.",
                            "original_minutes": len(bars)})
    market_data.sort(key=lambda m: (-len(m["points"]), m["id"]))
    options = "".join(f'<option value="{i}">{h(m["venue"])} · {h(m["title"])}</option>' for i, m in enumerate(market_data))
    buy_rows = []
    market_titles = {m["condition_id"]: m["question"] or f"Released market {i + 1} (title withheld)"
                     for i, m in enumerate(markets)}
    for e in episodes:
        wallet = e["wallet"].lower()
        url = allowed.get((case_id, wallet))
        identity = f'<a class="address" href="{h(url)}" rel="noreferrer">{h(wallet)}</a>' if url else 'Attribution withheld'
        amount = number(e["pre_buy_usdc"])
        market_title = market_titles.get(e["condition_id"], "Market unavailable in release")
        buy_rows.append(f'<tr><td>{h(market_title)}</td><td>{identity}</td><td>{h(e["outcome_label"])}</td><td>{f"${amount:,.2f}" if amount is not None else "—"}</td><td>{h(e["first_price_usdc"])}</td><td>{h(e["hours_first_buy_to_tnews"])} h</td></tr>')
    sizes = [number(c["size_usdc"]) for c in controls]
    sizes = sorted(x for x in sizes if x is not None)
    ncontrols = len({(c["condition_id"], c["asset_id"], c["wallet"]) for c in controls})
    types = Counter(c["control_type"] for c in controls)
    control_html = "".join(f'<li>{h(name)}: {count:,} matched links</li>' for name, count in sorted(types.items()))
    comparison_rows = []
    for label, rows, field, slug in [("Twin", twins, "twin_condition_id", "twin_slug"), ("Placebo", placebos, "placebo_condition_id", "placebo_slug")]:
        for row in rows:
            if row[field]:
                comparison_rows.append(f'<tr><td>{label}</td><td>{h(row[slug] or "Title withheld")}</td><td>{h(row["relaxation"])}</td></tr>')
    path_count = sum(bool(m["points"]) for m in market_data)
    reliable_count = sum(bool(m["cutoff"]) and m["reliable"] for m in market_data)
    classification = {"True": "Positive allegation record", "False": "Non-positive / disputed record"}.get(case["is_positive"], "Undecided record")
    return layout(case["title"], f'''
<nav class="breadcrumb"><a href="../../index.html">All cases</a><span>/</span>{h(case_id)}</nav>
<section class="case-hero"><div class="eyebrow">CASE RECORD · {h(case["platform"].replace(";", " + "))}</div>
<h1>{h(case["title"])}</h1><div class="case-meta"><span class="grade {h(grade)}">{h(grade)}</span><span>{h(GRADES.get(grade, grade))}</span><span>·</span><span>{h(case["category"])}</span></div>
<p class="disclaimer">{h(DISCLAIMER)}</p><p class="case-context">First public claim: <strong>{h(case["first_claim_date"] or "Not dated in release")}</strong> · {h(classification)}. This classification describes the released record, not guilt.</p><p class="muted">Investigation status in snapshot: {h(case["investigation_outcome"].replace("_", " "))}. Independent group: {h(case["benchmark_group_id"] or case_id)}.</p>
<nav class="case-nav" aria-label="Case sections"><a href="#market-context">Price & timing</a><a href="#alleged-buys">Alleged buys</a><a href="#sources">Sources & evidence</a><a href="#controls">Controls</a><a href="#news-audit">Cutoff audit</a></nav></section>
<div class="metrics"><div><strong>{len(markets) + len(kalshi):,}</strong><span>released market links</span></div><div><strong>{len(sources):,}</strong><span>source records</span></div><div><strong>{len(episodes):,}</strong><span>alleged token positions</span></div><div><strong>{ncontrols:,}</strong><span>unique matched control positions</span></div></div>
<section class="coverage" aria-label="Released evidence coverage"><div><strong>{path_count} / {len(market_data)} price paths</strong><span>Markets with released observations</span></div><div><strong>{reliable_count} reliable cutoffs</strong><span>Missing or unreliable times are not inferred</span></div><div><strong>{h(GRADES.get(grade, grade))}</strong><span>{h(grade)} describes source evidence, not guilt</span></div></section>
<section class="panel" id="market-context"><div class="section-heading"><div><div class="eyebrow">MARKET CONTEXT</div><h2>Trading around the news</h2></div><span class="pill">Historical data only</span></div>
<label for="market-select">Market</label><select id="market-select">{options or '<option>No released market</option>'}</select>
<div class="chart-toolbar"><div><label for="chart-window">Time window</label><select id="chart-window"><option value="news">Around news (−48 h to +24 h)</option><option value="all">All alleged buy times</option></select></div><p id="window-note" class="note" role="status"></p></div>
<p id="cutoff" class="cutoff"></p><div class="chart-container"><svg id="price-chart" viewBox="0 0 1000 330" role="img" aria-labelledby="chart-title chart-description"><title id="chart-title">Historical trade-price path</title><desc id="chart-description">Chart is described by the cutoff, legend and observation table below.</desc></svg><p id="chart-empty" class="empty" hidden>No released price observations for this market.</p></div>
<div id="price-inspector" class="price-inspector"><label for="observation-slider">Inspect a displayed observation <output id="observation-value" for="observation-slider"></output></label><input id="observation-slider" type="range" min="0" max="0" value="0" step="1"></div>
<div class="legend"><span id="legend-market"><i class="line"></i><span id="market-line-label">Pooled market VWAP</span></span><span id="legend-twin"><i class="line twin"></i>Twin</span><span id="legend-placebo"><i class="line placebo"></i>Placebo</span><span id="legend-buys"><i class="buy-tick"></i>Alleged first-buy time (not price)</span><span id="legend-cutoff"><i class="cut"></i>Pre-news cutoff</span></div>
<p id="price-note" class="note"></p><p class="note">Lines join observed minutes across gaps; at most 300 actual observations per series. Comparisons are aligned to their own released reference cutoff, not calendar time.</p>
<label for="comparison-select">Matched price path</label><select id="comparison-select"><option value="">No comparison</option></select><p id="comparison-note" class="note"></p>
<details><summary>Accessible price observations</summary><div class="table-wrap"><table><thead><tr><th>Minutes from cutoff / UTC time</th><th>Trade price (USD)</th></tr></thead><tbody id="price-table"></tbody></table></div></details></section>
<div class="two-col"><section class="panel" id="alleged-buys"><div class="eyebrow">ATTRIBUTION</div><h2>Alleged pre-news buys</h2><p class="note">One row per released alleged token position, not an independent case or proof of guilt. Only explicit address-in-claim links display a wallet; other attributions stay withheld. UTC cutoff uses the precise release version.</p>
<div class="table-wrap"><table><thead><tr><th>Market</th><th>Public-source attribution</th><th>Side</th><th>Pre-news buys</th><th>First price</th><th>First buy before cut</th></tr></thead><tbody>{''.join(buy_rows) or '<tr><td colspan="6">No released alleged positions. No wallet inferred.</td></tr>'}</tbody></table></div></section>
<section class="panel sources" id="sources"><div class="eyebrow">PROVENANCE</div><h2>Sources & evidence</h2><ul>{source_html}</ul><p class="note">Grades describe source evidence, not confidence in guilt. Disputes and clearing statements remain visible.</p></section></div>
<section class="panel" id="controls"><div class="eyebrow">COUNTERFACTUAL CONTEXT</div><h2>Matched controls</h2><p>{ncontrols:,} unique age-matched control positions; wallet identifiers are not published. {len(comparison_rows):,} twin/placebo links.</p><ul>{control_html or '<li>No matched wallet controls released.</li>'}</ul>
<p class="note">Twins: same-category matched markets. Placebos: crypto-price or weather markets, not proven negative actors. Matching can be relaxed; each row preserves the release’s relaxation field. Counts are links, not independent cases.</p>
<details><summary>All twin and placebo matches</summary><div class="table-wrap"><table><thead><tr><th>Design</th><th>Market</th><th>Matching relaxation</th></tr></thead><tbody>{''.join(comparison_rows) or '<tr><td colspan="3">No released matches.</td></tr>'}</tbody></table></div></details></section>
<section class="panel" id="news-audit"><h2>News-time audit</h2><p class="note">Unreliable cuts are descriptive only and excluded from default benchmarks. Kalshi has no verified cut in these released tables.</p><div class="table-wrap"><table><thead><tr><th>Polymarket market</th><th>Pre-news cutoff (UTC)</th><th>Precision</th><th>Reliability</th></tr></thead><tbody>{''.join(market_rows) or '<tr><td colspan="4">No Polymarket market links.</td></tr>'}</tbody></table></div></section>
''', depth=2, script="case.js", data=market_data)


def build(data, output):
    data, output = Path(data).resolve(), Path(output).resolve()
    # Only permit a separate app output tree, never overwrite release or source.
    if output != ROOT / "dist":
        raise ValueError("output must be app/dist")
    tables = {t: read_csv(data, t) for t in ["cases", "claims", "markets", "episodes", "controls", "twin_markets", "placebo_markets", "kalshi_markets", "kalshi_market_minutes"]}
    cases = tables["cases"]
    for case in cases:
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", case["case_id"]):
            raise ValueError("unsafe case identifier")
    # Select precise/reliable-version data, without rewriting labels or cuts.
    tables["episodes"] = [e for e in tables["episodes"] if e["t_news_version"] == "precise" and e["control_design"] == "age_matched" and e["role"] == "suspected" and e["is_alleged_position"] == "True"]
    tables["controls"] = [c for c in tables["controls"] if c["t_news_version"] == "precise" and c["control_design"] == "age_matched"]
    groups = {t: group_rows(rows) for t, rows in tables.items() if t != "cases"}
    paths = price_paths(data)
    allowed = public_wallets(data)
    if output.exists():
        shutil.rmtree(output)  # no stale cases survive a removal or takedown
    output.mkdir(parents=True)
    shutil.copytree(ROOT / "static", output / "assets", dirs_exist_ok=True)
    summaries = []
    for case in sorted(cases, key=lambda c: c["case_id"]):
        cid = case["case_id"]
        directory = output / "cases" / cid
        directory.mkdir(parents=True, exist_ok=True)
        page = render_case(case, *[groups[t][cid] for t in ["markets", "claims", "episodes", "controls", "twin_markets", "placebo_markets"]],
                           paths[cid], groups["kalshi_markets"][cid], groups["kalshi_market_minutes"][cid], allowed)
        (directory / "index.html").write_text(page)
        summaries.append({k: case[k] for k in ["case_id", "title", "category", "platform", "case_grade", "benchmark_group_id", "first_claim_date", "is_positive"]} |
                         {"markets": len(groups["markets"][cid]) + len(groups["kalshi_markets"][cid]),
                          "sources": len({c["url"] for c in groups["claims"][cid] if safe_url(c["url"])}),
                          "has_path": any(p["set"] == "case" and p["points"] for p in paths[cid].values()) or bool(groups["kalshi_market_minutes"][cid]),
                          "grade_label": GRADES.get(case["case_grade"], "Unknown grade")})
    counts = independence(cases)
    all_categories = sorted({c["category"] for c in cases if c["category"]})
    categories = ''.join(f'<option>{h(c)}</option>' for c in all_categories)
    body = f'''<section class="hero"><div class="eyebrow">PREDICTION MARKETS INFORMED TRADING DATASET</div><h1>Follow the evidence.<br><span>Not the accusation.</span></h1><p class="intro">Explore public allegations across prediction markets, their trading context, and the comparisons that keep the story honest.</p><p class="disclaimer">{h(DISCLAIMER)}</p></section>
<div class="metrics"><div><strong>{len(cases):,}</strong><span>case records</span></div><div><strong>{counts['all']:,}</strong><span>case-record groups, including non-positive/undecided</span></div><div><strong>{counts['without_two_groups']:,}</strong><span>groups excluding two dominant clusters</span></div><div><strong>{independence([c for c in cases if c['is_positive'] == 'True'])['all']}</strong><span>positive-case groups ({independence([c for c in cases if c['is_positive'] == 'True'])['without_two_groups']} excluding clusters)</span></div></div>
<section class="catalog"><div class="section-heading"><div><div class="eyebrow">RELEASE v2.0.0</div><h2>Case explorer</h2></div><a href="#reading-guide" class="text-link">How to read this data ↓</a></div>
<div class="filters"><div class="search"><label for="search">Search cases</label><input id="search" type="search" placeholder="Search by title or case ID…"></div><div><label for="venue">Venue</label><select id="venue"><option value="">All venues</option><option value="polymarket">Polymarket</option><option value="kalshi">Kalshi</option></select></div><div><label for="category">Category</label><select id="category"><option value="">All categories</option>{categories}</select></div><div><label for="grade">Evidence grade</label><select id="grade"><option value="">All grades</option>{''.join(f'<option value="{g}">{g} · {h(label)}</option>' for g, label in GRADES.items())}</select></div><button id="reset" type="button">Reset</button></div>
<label class="checkbox"><input id="exclude-clusters" type="checkbox">Exclude bubblemaps-military-cluster and zachxbt-axiom-2026-02</label>
<div class="catalog-tools"><label class="checkbox"><input id="has-path" type="checkbox">Only records with released price observations</label><div><label for="sort">Order cases</label><select id="sort"><option value="title">Title A–Z</option><option value="newest">First public claim: newest</option><option value="grade">Evidence grade E1–E6 (not guilt)</option></select></div></div>
<p id="results-count" class="results-count" role="status" aria-live="polite"></p><div id="case-grid" class="case-grid"></div><p id="no-results" class="empty" hidden>No cases match these filters. Try resetting your filters.</p>
<noscript><p>Filters require JavaScript. Every case remains available below.</p><ul>{''.join(f'<li><a href="cases/{h(c["case_id"])}/index.html">{h(c["title"])}</a></li>' for c in cases)}</ul></noscript></section>
<section class="reading-guide panel" id="reading-guide"><div class="eyebrow">READ WITH CARE</div><h2>Evidence has a provenance, not a verdict.</h2><div class="guide-grid"><div><h3>Keep the unit honest</h3><p>Rows, wallets and matched links are not independent samples. Group counts, including the view without the two dominant clusters, are shown above.</p></div><div><h3>Know the cutoff</h3><p>The dashed line separates the released pre-news window. Unreliable cuts are marked; missing paths, buys and comparisons are left missing, not invented.</p></div><div><h3>Follow the source</h3><p>E1–E6 describe the source evidence. Read the source, disputes and corrections before drawing conclusions. No live detections are published here.</p></div></div></section>'''
    (output / "index.html").write_text(layout("Case explorer", body, script="index.js", data=summaries))
    provenance = {"release_version": "2.0.0", "case_records": len(cases), "independent_groups": counts,
                  "inputs": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(data.iterdir())
                             if p.name in {t + ".csv" for t in tables} | {"claim_wallet_links.csv", "market_minutes.parquet"}},
                  "public_wallet_policy": "only address_in_claim links with valid public claim source URL",
                  "private_data_included": False}
    (output / "build-manifest.json").write_text(json.dumps(provenance, indent=2) + "\n")
    print(json.dumps({"output": str(output), "cases": len(cases), "independent_groups": counts}))
    return provenance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=REPO / "dataset/release/data")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    build(args.data, args.output)


if __name__ == "__main__":
    main()

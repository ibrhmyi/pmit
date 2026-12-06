"use strict";
const markets = JSON.parse(document.getElementById("page-data").textContent);
const select = document.getElementById("market-select");
const comparison = document.getElementById("comparison-select");
const svg = document.getElementById("price-chart");
const windowPicker = document.getElementById("chart-window");
const slider = document.getElementById("observation-slider");
let inspection = null;
const ns = "http://www.w3.org/2000/svg";
function node(tag, attrs, content) { const el = document.createElementNS(ns, tag); Object.entries(attrs).forEach(([k,v]) => el.setAttribute(k,v)); if (content !== undefined) el.textContent=content; svg.appendChild(el); return el; }
function inspectPoint() {
  svg.querySelectorAll("[data-inspection]").forEach(el => el.remove());
  if (!inspection?.points.length) return;
  const {points, x, y, isKalshi} = inspection;
  const point = points[Math.min(Number(slider.value), points.length - 1)];
  const when = isKalshi ? new Date(point[0] * 1000).toISOString().replace("T", " ") : `${Number((point[0] / 60).toFixed(2))} h from cut`;
  const label = `${when} · ${(point[1] * 100).toFixed(2)}¢ ${isKalshi ? "YES VWAP" : "pooled-token VWAP"}`;
  document.getElementById("observation-value").textContent = label;
  slider.setAttribute("aria-valuetext", label);
  node("line", {x1:x(point[0]), x2:x(point[0]), y1:24, y2:286, stroke:"#7a8b84", "stroke-dasharray":"2 4", "data-inspection":""});
  node("circle", {cx:x(point[0]), cy:y(point[1]), r:4, fill:"#176957", stroke:"white", "stroke-width":2, "data-inspection":""});
}
function draw() {
  const market = markets[Number(select.value)];
  const matched = comparison.value === "" ? null : market?.matched[Number(comparison.value)];
  const hasChart = !!(market?.points.length || matched?.points.length || market?.buys.length);
  const width = Math.max(280, Math.min(1000, svg.parentElement.clientWidth));
  svg.setAttribute("viewBox", `0 0 ${width} 330`);
  svg.replaceChildren();
  inspection = null;
  node("title", {id:"chart-title"}, `Historical trade-price path: ${market?.title || "No released market"}`);
  node("desc", {id:"chart-description"}, !market ? "No released market or price observations." : market.venue === "Kalshi" ? `${market.title}. Historical UTC YES-token VWAP observations. No verified news cutoff or trader attribution is released. An accessible observation table follows.` : `${market.title}. Historical pooled-token VWAP, not a YES probability. Gold ticks, when present, show alleged-buy timing only, not prices. ${market.cutoff ? `The dashed line marks the released cutoff (${market.precision}; ${market.reliable ? "marked reliable" : "not marked reliable"}).` : "No verified news cutoff is released."} Exact displayed observations are in the table below.`);
  document.getElementById("chart-empty").hidden = hasChart;
  svg.toggleAttribute("hidden", !hasChart);
  document.querySelector(".legend").hidden = !hasChart;
  document.getElementById("price-inspector").hidden = !market?.points.length;
  document.getElementById("price-table").replaceChildren();
  comparison.disabled = !market?.matched.length;
  windowPicker.disabled = !hasChart || market.venue === "Kalshi";
  document.getElementById("window-note").textContent = "";
  document.getElementById("comparison-note").textContent = "No comparison selected. Only released matches are offered.";
  if (!market) { document.getElementById("cutoff").textContent = "No released market or verified cutoff. Sources and case information remain below."; document.getElementById("price-note").textContent="No released market price data."; return; }
  const points = market.points;
  const isKalshi = market.venue === "Kalshi";
  const all = windowPicker.value === "all";
  let lo = isKalshi ? Math.min(...points.map(p => p[0])) : all ? Math.min(-2880, ...market.buys.map(b => b.x), ...points.map(p => p[0])) : -2880;
  let hi = isKalshi ? Math.max(...points.map(p => p[0])) : all ? Math.max(1440, ...market.buys.map(b => b.x), ...points.map(p => p[0])) : 1440;
  if (!Number.isFinite(lo) || !Number.isFinite(hi)) {lo = 0; hi = 1;}
  if (hi <= lo) hi = lo + 60;
  const x = v => 48 + (v-lo)/(hi-lo)*(width-66);
  const y = v => 286 - v*250;
  for (const value of [0,.25,.5,.75,1]) { node("line",{x1:48,x2:width-18,y1:y(value),y2:y(value),stroke:"#e6ebe5"}); node("text",{x:40,y:y(value)+4,"text-anchor":"end"},`${Math.round(value*100)}¢`); }
  const ticks = isKalshi ? (width < 500 ? [lo, hi] : [lo, (lo+hi)/2, hi]) : [...new Set(width < 650 ? [lo,0,hi] : [lo,-1440,0,hi])];
  const labels = ticks.map(t => ({t, el:node("text",{x:x(t),y:310,"text-anchor":t===lo?"start":t===hi?"end":"middle"},isKalshi ? new Date(t*1000).toISOString().slice(5,width<500?10:16).replace("T"," ") : `${Number((t/60).toFixed(1))}h`)}));
  // Preserve both boundary labels. An interior cutoff tick can be too close to
  // the right boundary in an all-times mobile view; its dashed line remains.
  labels.filter(label => label.t !== lo && label.t !== hi).forEach(label => {
    const box = label.el.getBBox();
    if (labels.some(other => {
      if (other === label || !other.el.isConnected) return false;
      const adjacent = other.el.getBBox();
      return box.x < adjacent.x + adjacent.width + 6 && box.x + box.width + 6 > adjacent.x;
    })) label.el.remove();
  });
  if (!isKalshi && market.cutoff) { node("rect",{x:x(0),y:24,width:x(hi)-x(0),height:262,fill:"#f7f2e9",opacity:".6"}); node("line",{x1:x(0),x2:x(0),y1:24,y2:286,stroke:"#b65f50","stroke-dasharray":"5 5"}); node("text",{x:Math.min(x(0)+8,width-90),y:18},"News cutoff"); }
  function path(data, color, dashed=false) {
    const visible=data.filter(p=>p[0]>=lo&&p[0]<=hi);
    if(!visible.length)return;
    if (visible.length === 1) {
      const [when, price] = visible[0];
      const marker = node("circle", {cx:x(when), cy:y(price), r:3, fill:color});
      const title = document.createElementNS(ns, "title");
      title.textContent = `${dashed ? matched.kind : "Market"}: ${isKalshi ? new Date(when * 1000).toISOString() : `${when / 60} h from cut`} · ${(price * 100).toFixed(2)}¢`;
      marker.appendChild(title);
      return;
    }
    node("polyline",{points:visible.map(p=>`${x(p[0])},${y(p[1])}`).join(" "),fill:"none",stroke:color,"stroke-width":2,"stroke-dasharray":dashed?"4 3":"none"});
  }
  path(points,"#176957");
  if (matched) path(matched.points,matched.kind === "Twin" ? "#8c75b4" : "#8d9b61",true);
  // Timing rug only: token-specific buys must not share a pooled-outcome price axis.
  const shownBuys = market.buys.filter(b => b.x >= lo && b.x <= hi);
  shownBuys.forEach(b => {const mark=node("line",{x1:x(b.x),x2:x(b.x),y1:275,y2:287,stroke:"#b27722","stroke-width":3});const title=document.createElementNS(ns,"title");title.textContent=`Alleged first-buy time: ${(b.x/60).toFixed(1)} hours from cut. Token price ${(b.y*100).toFixed(1)}¢ is NOT comparable to the pooled line. Total pre-news buys: $${b.amount?.toLocaleString() || "unknown"}`;mark.appendChild(title);});
  const outside = market.buys.length - shownBuys.length;
  document.getElementById("window-note").textContent = isKalshi ? "UTC calendar time; no verified news cutoff released." : `${points.length ? "" : "No primary price observations released; any comparison and buy-time ticks are independent released observations. "}${outside ? `${outside} of ${market.buys.length} alleged first-buy times lie outside this view. Choose “All alleged buy times” to include them.` : `All ${market.buys.length} released alleged first-buy times are inside this view.`}`;
  document.getElementById("legend-market").hidden = !points.some(p => p[0] >= lo && p[0] <= hi);
  document.getElementById("market-line-label").textContent = isKalshi ? "YES-token VWAP" : "Pooled market VWAP";
  document.getElementById("legend-buys").hidden = !shownBuys.length;
  document.getElementById("legend-twin").hidden = !matched || matched.kind !== "Twin" || !matched.points.some(p => p[0] >= lo && p[0] <= hi);
  document.getElementById("legend-placebo").hidden = !matched || matched.kind !== "Placebo" || !matched.points.some(p => p[0] >= lo && p[0] <= hi);
  document.getElementById("legend-cutoff").hidden = isKalshi || !market.cutoff;
  document.getElementById("cutoff").textContent = market.cutoff ? `Pre-news cutoff: ${market.cutoff} · ${market.precision} precision · ${market.reliable ? "Reliable" : "Unreliable — descriptive only; excluded from default benchmarks"}` : isKalshi ? "No verified cutoff in released Kalshi tables; the x-axis shows UTC calendar time." : "No verified cutoff released for this market; do not infer a news time.";
  document.getElementById("price-note").textContent = `${market.title} · ${market.price_note} ${market.original_minutes.toLocaleString()} released trading minutes; ${points.length} sampled observations. ${points.length ? "Use the slider or observation table for exact displayed values." : "No price line or values have been inferred; see sources and attribution below."}`;
  document.getElementById("comparison-note").textContent = matched ? `${matched.kind}: ${matched.title} · matching: ${matched.relaxation}. ${matched.points.length ? "" : "No released precise price path for this match."}` : "No comparison selected. Only released matches are offered.";
  const body = document.getElementById("price-table"); body.replaceChildren();
  points.forEach(p=>{ const tr=document.createElement("tr"); [isKalshi?new Date(p[0]*1000).toISOString():p[0].toFixed(2),p[1].toFixed(4)].forEach(value=>{const td=document.createElement("td");td.textContent=value;tr.appendChild(td);});body.appendChild(tr); });
  const visible = points.filter(p => p[0] >= lo && p[0] <= hi);
  inspection = {points:visible, x, y, isKalshi};
  slider.max = String(Math.max(0, visible.length - 1));
  slider.value = String(visible.length ? visible.reduce((best,p,i) => Math.abs(p[0]) < Math.abs(visible[best][0]) ? i : best, 0) : 0);
  document.getElementById("price-inspector").hidden = !visible.length;
  inspectPoint();
}
function chooseMarket(value = "") { comparison.replaceChildren(new Option("No comparison", "")); const market=markets[Number(select.value)]; market?.matched.forEach((m,i)=>comparison.add(new Option(`${m.kind} · ${m.title}`,String(i)))); comparison.value = value; draw(); }
function save() { const url=new URL(location.href); url.searchParams.set("market",select.value); if(comparison.value!=="")url.searchParams.set("comparison",comparison.value);else url.searchParams.delete("comparison"); if(windowPicker.value==="all")url.searchParams.set("window","all");else url.searchParams.delete("window"); history.replaceState(null,"",url); }
function restore() { const params=new URL(location.href).searchParams; const value=Number(params.get("market")||0); select.value=String(Number.isInteger(value)&&value>=0&&value<markets.length?value:0); windowPicker.value=params.get("window")==="all"?"all":"news"; chooseMarket(params.get("comparison")||""); }
select.addEventListener("change",()=>{chooseMarket();save();}); comparison.addEventListener("change",()=>{draw();save();});
windowPicker.addEventListener("change",()=>{draw();save();});
slider.addEventListener("input",inspectPoint);
let resizeTimer;
window.addEventListener("resize",()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(draw,100);});
window.addEventListener("pageshow",()=>setTimeout(restore,0)); restore();

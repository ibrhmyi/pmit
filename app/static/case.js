"use strict";
const markets = JSON.parse(document.getElementById("page-data").textContent);
const select = document.getElementById("market-select");
const comparison = document.getElementById("comparison-select");
const svg = document.getElementById("price-chart");
const ns = "http://www.w3.org/2000/svg";
function node(tag, attrs, content) { const el = document.createElementNS(ns, tag); Object.entries(attrs).forEach(([k,v]) => el.setAttribute(k,v)); if (content !== undefined) el.textContent=content; svg.appendChild(el); return el; }
function draw() {
  const market = markets[Number(select.value)];
  svg.replaceChildren();
  node("title", {id:"chart-title"}, `Historical trade-price path: ${market?.title || "No released market"}`);
  node("desc", {id:"chart-description"}, `${market?.title || "No released market"}. Historical observed prices, matched paths, alleged first-buy timing ticks and the released pre-news cutoff. Exact observations are available in the table below.`);
  document.getElementById("chart-empty").hidden = !!market?.points.length;
  if (!market) { document.getElementById("cutoff").textContent = "No released market or verified cutoff. Sources and case information remain below."; document.getElementById("price-note").textContent="No released market price data."; return; }
  const matched = comparison.value === "" ? null : market.matched[Number(comparison.value)];
  const points = market.points;
  const isKalshi = market.venue === "Kalshi";
  let lo = isKalshi ? Math.min(...points.map(p => p[0])) : Math.min(-2880, ...market.buys.map(b => b.x));
  let hi = isKalshi ? Math.max(...points.map(p => p[0])) : Math.max(1440, ...market.buys.map(b => b.x));
  if (!Number.isFinite(lo) || !Number.isFinite(hi)) {lo = 0; hi = 1;}
  if (hi <= lo) hi = lo + 60;
  const x = v => 56 + (v-lo)/(hi-lo)*920;
  const y = v => 286 - v*250;
  for (const value of [0,.25,.5,.75,1]) { node("line",{x1:56,x2:976,y1:y(value),y2:y(value),stroke:"#e6ebe5"}); node("text",{x:43,y:y(value)+4,"text-anchor":"end"},`${Math.round(value*100)}¢`); }
  const ticks = isKalshi ? [lo, (lo+hi)/2, hi] : [...new Set([lo,-1440,0,hi])];
  ticks.forEach(t => node("text",{x:x(t),y:310,"text-anchor":t===lo?"start":t===hi?"end":"middle"},isKalshi ? new Date(t*1000).toISOString().slice(5,16).replace("T"," ") : `${Number((t/60).toFixed(1))}h`));
  if (!isKalshi && market.cutoff) { node("rect",{x:x(0),y:24,width:x(hi)-x(0),height:262,fill:"#f7f2e9",opacity:".6"}); node("line",{x1:x(0),x2:x(0),y1:24,y2:286,stroke:"#b65f50","stroke-dasharray":"5 5"}); node("text",{x:x(0)+8,y:18},"News cutoff"); }
  function path(data, color, dashed=false) { const visible=data.filter(p=>p[0]>=lo&&p[0]<=hi); if(!visible.length)return; node("polyline",{points:visible.map(p=>`${x(p[0])},${y(p[1])}`).join(" "),fill:"none",stroke:color,"stroke-width":2,"stroke-dasharray":dashed?"4 3":"none"}); }
  path(points,"#176957");
  if (matched) path(matched.points,matched.kind === "Twin" ? "#8c75b4" : "#8d9b61",true);
  // Timing rug only: token-specific buys must not share a pooled-outcome price axis.
  market.buys.forEach(b => {const mark=node("line",{x1:x(b.x),x2:x(b.x),y1:275,y2:287,stroke:"#b27722","stroke-width":3});const title=document.createElementNS(ns,"title");title.textContent=`Alleged first-buy time: ${(b.x/60).toFixed(1)} hours from cut. Token price ${(b.y*100).toFixed(1)}¢ is NOT comparable to the pooled line. Total pre-news buys: $${b.amount?.toLocaleString() || "unknown"}`;mark.appendChild(title);});
  document.getElementById("cutoff").textContent = market.cutoff ? `Pre-news cutoff: ${market.cutoff} · ${market.precision} precision · ${market.reliable ? "Reliable" : "Unreliable — descriptive only; excluded from default benchmarks"}` : "No verified cutoff in released Kalshi tables; the x-axis shows UTC calendar time.";
  document.getElementById("price-note").textContent = `${market.title} · ${market.price_note} ${market.original_minutes.toLocaleString()} released trading minutes; ${points.length} displayed observations. On narrow screens, scroll the chart horizontally or use the observation table.`;
  document.getElementById("comparison-note").textContent = matched ? `${matched.kind}: ${matched.title} · matching: ${matched.relaxation}. ${matched.points.length ? "" : "No released precise price path for this match."}` : "No comparison selected. Only released matches are offered.";
  const body = document.getElementById("price-table"); body.replaceChildren();
  points.forEach(p=>{ const tr=document.createElement("tr"); [isKalshi?new Date(p[0]*1000).toISOString():p[0].toFixed(2),p[1].toFixed(4)].forEach(value=>{const td=document.createElement("td");td.textContent=value;tr.appendChild(td);});body.appendChild(tr); });
}
function chooseMarket(value = "") { comparison.replaceChildren(new Option("No comparison", "")); const market=markets[Number(select.value)]; market?.matched.forEach((m,i)=>comparison.add(new Option(`${m.kind} · ${m.title}`,String(i)))); comparison.value = value; draw(); }
function save() { const url=new URL(location.href); url.searchParams.set("market",select.value); if(comparison.value!=="")url.searchParams.set("comparison",comparison.value);else url.searchParams.delete("comparison"); history.replaceState(null,"",url); }
function restore() { const params=new URL(location.href).searchParams; const value=Number(params.get("market")||0); select.value=String(Number.isInteger(value)&&value>=0&&value<markets.length?value:0); chooseMarket(params.get("comparison")||""); }
select.addEventListener("change",()=>{chooseMarket();save();}); comparison.addEventListener("change",()=>{draw();save();});
window.addEventListener("pageshow",()=>setTimeout(restore,0)); restore();

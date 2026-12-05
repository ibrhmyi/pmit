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
  node("title", {id:"chart-title"}, "Historical trade-price path");
  node("desc", {id:"chart-description"}, "Historical observed prices, matched paths, alleged first buys and the released pre-news cutoff. Exact observations are available in the table below.");
  document.getElementById("chart-empty").hidden = !!market?.points.length;
  if (!market) { document.getElementById("cutoff").textContent = "No released market or verified cutoff. Sources and case information remain below."; document.getElementById("price-note").textContent="No released market price data."; return; }
  const matched = comparison.value === "" ? null : market.matched[Number(comparison.value)];
  const points = market.points;
  const allPoints = [...points, ...(matched?.points || [])];
  const isKalshi = market.venue === "Kalshi";
  let lo = isKalshi ? Math.min(...points.map(p => p[0])) : -2880;
  let hi = isKalshi ? Math.max(...points.map(p => p[0])) : 1440;
  if (!Number.isFinite(lo) || !Number.isFinite(hi)) {lo = 0; hi = 1;}
  if (hi <= lo) hi = lo + 60;
  const x = v => 56 + (v-lo)/(hi-lo)*920;
  const y = v => 286 - v*250;
  for (const value of [0,.25,.5,.75,1]) { node("line",{x1:56,x2:976,y1:y(value),y2:y(value),stroke:"#e6ebe5"}); node("text",{x:43,y:y(value)+4,"text-anchor":"end"},`${Math.round(value*100)}¢`); }
  const ticks = isKalshi ? [lo, (lo+hi)/2, hi] : [-2880,-1440,0,1440];
  ticks.forEach(t => node("text",{x:x(t),y:310,"text-anchor":"middle"},isKalshi ? new Date(t*1000).toISOString().slice(5,16).replace("T"," ") : `${t/60}h`));
  if (!isKalshi && market.cutoff) { node("rect",{x:x(0),y:24,width:x(hi)-x(0),height:262,fill:"#f7f2e9",opacity:".6"}); node("line",{x1:x(0),x2:x(0),y1:24,y2:286,stroke:"#b65f50","stroke-dasharray":"5 5"}); node("text",{x:x(0)+8,y:18},"News cutoff"); }
  function path(data, color, dashed=false) { const visible=data.filter(p=>p[0]>=lo&&p[0]<=hi); if(!visible.length)return; node("polyline",{points:visible.map(p=>`${x(p[0])},${y(p[1])}`).join(" "),fill:"none",stroke:color,"stroke-width":2,"stroke-dasharray":dashed?"4 3":"none"}); }
  path(points,"#176957");
  if (matched) path(matched.points,matched.kind === "Twin" ? "#8c75b4" : "#8d9b61",true);
  market.buys.filter(b=>b.x>=lo&&b.x<=hi).forEach(b => {const circle=node("circle",{cx:x(b.x),cy:y(b.y),r:4,fill:"#c88c32",stroke:"white","stroke-width":1});const title=document.createElementNS(ns,"title");title.textContent=`Alleged first buy: ${(b.x/60).toFixed(1)} hours from cut, ${(b.y*100).toFixed(1)}¢. Total pre-news buys: $${b.amount?.toLocaleString() || "unknown"}`;circle.appendChild(title);});
  document.getElementById("cutoff").textContent = market.cutoff ? `Pre-news cutoff: ${market.cutoff} · ${market.precision} precision · ${market.reliable ? "Reliable" : "Unreliable — descriptive only; excluded from default benchmarks"}` : "No verified cutoff in released Kalshi tables; the x-axis shows UTC calendar time.";
  document.getElementById("price-note").textContent = `${market.price_note} ${market.original_minutes.toLocaleString()} released trading minutes; ${points.length} displayed observations.`;
  document.getElementById("comparison-note").textContent = matched ? `${matched.kind}: ${matched.title} · matching: ${matched.relaxation}. ${matched.points.length ? "" : "No released precise price path for this match."}` : "No comparison selected. Only released matches are offered.";
  const body = document.getElementById("price-table"); body.replaceChildren();
  points.forEach(p=>{ const tr=document.createElement("tr"); [isKalshi?new Date(p[0]*1000).toISOString():p[0].toFixed(2),p[1].toFixed(4)].forEach(value=>{const td=document.createElement("td");td.textContent=value;tr.appendChild(td);});body.appendChild(tr); });
}
function chooseMarket() { comparison.replaceChildren(new Option("No comparison", "")); const market=markets[Number(select.value)]; market?.matched.forEach((m,i)=>comparison.add(new Option(`${m.kind} · ${m.title}`,String(i)))); draw(); }
select.addEventListener("change",chooseMarket); comparison.addEventListener("change",draw); chooseMarket();

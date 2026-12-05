"use strict";
const cases = JSON.parse(document.getElementById("page-data").textContent);
const elements = Object.fromEntries(["search", "venue", "category", "grade", "exclude-clusters"].map(id => [id, document.getElementById(id)]));
const excluded = new Set(["bubblemaps-military-cluster", "zachxbt-axiom-2026-02"]);
const escapeHtml = value => String(value).replace(/[&<>"']/g, ch => ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"}[ch]));
function render() {
  const query = elements.search.value.trim().toLowerCase();
  const filtered = cases.filter(c => (!query || `${c.title} ${c.case_id}`.toLowerCase().includes(query)) &&
    (!elements.venue.value || c.platform.split(";").includes(elements.venue.value)) &&
    (!elements.category.value || c.category === elements.category.value) &&
    (!elements.grade.value || c.case_grade === elements.grade.value) &&
    (!elements["exclude-clusters"].checked || !excluded.has(c.benchmark_group_id || c.case_id)));
  const groupCount = rows => new Set(rows.map(c => c.benchmark_group_id || c.case_id)).size;
  const without = filtered.filter(c => !excluded.has(c.benchmark_group_id || c.case_id));
  const positive = filtered.filter(c => c.is_positive === "True");
  document.getElementById("results-count").textContent = `${filtered.length} case records · ${groupCount(filtered)} case-record groups (including non-positive/undecided) · ${groupCount(without)} groups excluding the two dominant clusters · ${groupCount(positive)} positive-case groups (${groupCount(positive.filter(c => !excluded.has(c.benchmark_group_id || c.case_id)))} excluding clusters)`;
  document.getElementById("no-results").hidden = filtered.length !== 0;
  document.getElementById("case-grid").innerHTML = filtered.map(c => `<a class="case-card" href="cases/${encodeURIComponent(c.case_id)}/index.html"><div class="card-top"><span class="venue">${escapeHtml(c.platform.replaceAll(";", " + "))}</span><span class="grade ${escapeHtml(c.case_grade)}">${escapeHtml(c.case_grade)}</span></div><h3>${escapeHtml(c.title)}</h3><div class="category">${escapeHtml(c.category || "Uncategorised")}${c.is_positive === "False" ? " · Non-positive / disputed case" : ""}</div><div class="card-bottom"><span>${c.markets} markets</span><span>${c.sources} sources</span><b aria-hidden="true">↗</b></div></a>`).join("");
}
function save() {
  const url = new URL(location.href);
  Object.entries(elements).forEach(([id, el]) => {
    const value = el.type === "checkbox" ? (el.checked ? "1" : "") : el.value;
    if (value) url.searchParams.set(id, value); else url.searchParams.delete(id);
  });
  history.replaceState(null, "", url); render();
}
function restore() {
  const params = new URL(location.href).searchParams;
  Object.entries(elements).forEach(([id, el]) => el.type === "checkbox" ? el.checked = params.get(id) === "1" : el.value = params.get(id) || "");
  render();
}
Object.values(elements).forEach(el => el.addEventListener(el.type === "search" ? "input" : "change", save));
document.getElementById("reset").addEventListener("click", () => { Object.values(elements).forEach(el => el.type === "checkbox" ? el.checked = false : el.value = ""); save(); elements.search.focus(); });
// Browser form restoration can happen after scripts/pageshow, even without BFCache.
window.addEventListener("pageshow", () => setTimeout(restore, 0));
restore();

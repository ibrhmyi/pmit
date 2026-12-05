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
  document.getElementById("results-count").textContent = `${filtered.length} case records · ${groupCount(filtered)} independent groups · ${groupCount(without)} groups excluding the two dominant clusters`;
  document.getElementById("no-results").hidden = filtered.length !== 0;
  document.getElementById("case-grid").innerHTML = filtered.map(c => `<a class="case-card" href="cases/${encodeURIComponent(c.case_id)}/index.html"><div class="card-top"><span class="venue">${escapeHtml(c.platform.replaceAll(";", " + "))}</span><span class="grade ${escapeHtml(c.case_grade)}">${escapeHtml(c.case_grade)}</span></div><h3>${escapeHtml(c.title)}</h3><div class="category">${escapeHtml(c.category || "Uncategorised")}${c.is_positive === "False" ? " · Non-positive / disputed case" : ""}</div><div class="card-bottom"><span>${c.markets} markets</span><span>${c.sources} sources</span><b aria-hidden="true">↗</b></div></a>`).join("");
}
Object.values(elements).forEach(el => el.addEventListener(el.type === "search" ? "input" : "change", render));
document.getElementById("reset").addEventListener("click", () => { Object.values(elements).forEach(el => el.type === "checkbox" ? el.checked = false : el.value = ""); render(); elements.search.focus(); });
render();

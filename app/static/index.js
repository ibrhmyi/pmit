"use strict";
const cases = JSON.parse(document.getElementById("page-data").textContent);
const elements = Object.fromEntries(["search", "venue", "category", "grade", "exclude-clusters", "has-path", "sort"].map(id => [id, document.getElementById(id)]));
const excluded = new Set(["bubblemaps-military-cluster", "zachxbt-axiom-2026-02"]);
const escapeHtml = value => String(value).replace(/[&<>"']/g, ch => ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"}[ch]));
function render() {
  const query = elements.search.value.trim().toLowerCase();
  const filtered = cases.filter(c => (!query || `${c.title} ${c.case_id}`.toLowerCase().includes(query)) &&
    (!elements.venue.value || c.platform.split(";").includes(elements.venue.value)) &&
    (!elements.category.value || c.category === elements.category.value) &&
    (!elements.grade.value || c.case_grade === elements.grade.value) &&
    (!elements["exclude-clusters"].checked || !excluded.has(c.benchmark_group_id || c.case_id)) &&
    (!elements["has-path"].checked || c.has_path));
  filtered.sort((a,b) => (elements.sort.value === "newest" ? (b.first_claim_date || "").localeCompare(a.first_claim_date || "") :
    elements.sort.value === "grade" ? a.case_grade.localeCompare(b.case_grade) : 0) || a.title.localeCompare(b.title));
  const groupCount = rows => new Set(rows.map(c => c.benchmark_group_id || c.case_id)).size;
  const without = filtered.filter(c => !excluded.has(c.benchmark_group_id || c.case_id));
  const positive = filtered.filter(c => c.is_positive === "True");
  document.getElementById("results-count").textContent = `${filtered.length} case records · ${groupCount(filtered)} case-record groups (including non-positive/undecided) · ${groupCount(without)} groups excluding the two dominant clusters · ${groupCount(positive)} positive-case groups (${groupCount(positive.filter(c => !excluded.has(c.benchmark_group_id || c.case_id)))} excluding clusters)`;
  document.getElementById("no-results").hidden = filtered.length !== 0;
  document.getElementById("case-grid").innerHTML = filtered.map(c => `<a class="case-card" href="cases/${encodeURIComponent(c.case_id)}/index.html"><div class="card-top"><span class="venue">${escapeHtml(c.platform.replaceAll(";", " + "))}</span><span class="grade ${escapeHtml(c.case_grade)}" title="${escapeHtml(c.grade_label)}">${escapeHtml(c.case_grade)} · ${escapeHtml(c.grade_label)}</span></div><h3>${escapeHtml(c.title)}</h3><div class="category">${escapeHtml(c.category || "Uncategorised")}${c.is_positive === "False" ? " · Non-positive / disputed case" : c.is_positive !== "True" ? " · Undecided record" : ""}</div><p class="card-date">First claim ${escapeHtml(c.first_claim_date || "not dated")}</p><div class="card-bottom"><span class="availability ${c.has_path ? "available" : ""}">${c.has_path ? "Price path available" : "No price path released"}</span><span>${c.sources} sources</span><b aria-hidden="true">↗</b></div></a>`).join("");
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
  Object.entries(elements).forEach(([id, el]) => el.type === "checkbox" ? el.checked = params.get(id) === "1" : el.value = params.get(id) || (id === "sort" ? "title" : ""));
  render();
}
Object.values(elements).forEach(el => el.addEventListener(el.type === "search" ? "input" : "change", save));
document.getElementById("reset").addEventListener("click", () => { Object.entries(elements).forEach(([id, el]) => el.type === "checkbox" ? el.checked = false : el.value = id === "sort" ? "title" : ""); save(); elements.search.focus(); });
// Browser form restoration can happen after scripts/pageshow, even without BFCache.
window.addEventListener("pageshow", () => setTimeout(restore, 0));
restore();

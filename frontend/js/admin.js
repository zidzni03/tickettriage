import { api, esc, formatDate, setAdminKey, statusClass } from "./api.js";

const els = {
  banner: document.getElementById("banner"), stats: document.getElementById("stats"), rows: document.getElementById("rows"), count: document.getElementById("result-count"),
  category: document.getElementById("f-category"), status: document.getElementById("f-status"), email: document.getElementById("f-email"), q: document.getElementById("f-q"),
  apply: document.getElementById("apply"), clear: document.getElementById("clear"), refresh: document.getElementById("refresh"), adminKey: document.getElementById("admin-key"),
  drawer: document.getElementById("drawer"), drawerContent: document.getElementById("drawer-content"),
};
let reference = { categories: [], statuses: [], priorities: [] };
let currentItems = [];

function setBanner(kind, message) { els.banner.innerHTML = message ? `<div class="notice ${kind}">${message}</div>` : ""; }
function methodShort(method) { return ({ "azure-ai-language-custom":"AI custom model", "azure-ai-language-keyphrase":"AI key phrases", "keyword-rules":"Keyword rules" })[method] || method || "Unknown"; }
function pct(value) { const n = Number(value); return Number.isFinite(n) ? Math.round(n * 100) : 0; }

async function loadReference() {
  reference = await api.categories();
  reference.categories.forEach((c) => els.category.add(new Option(c, c)));
  reference.statuses.forEach((s) => els.status.add(new Option(s, s)));
}

async function loadHealth() {
  try {
    const health = await api.health();
    const warnings = health.warnings || [];
    els.stats.innerHTML = `
      <div class="panel stat"><div class="stat-icon">#</div><div><div class="n">${esc(health.stats?.total ?? 0)}</div><span class="k">Total tickets</span></div></div>
      <div class="panel stat"><div class="stat-icon">DB</div><div><div class="n" style="font-size:1.05rem">${esc(health.storage || "unknown")}</div><span class="k">Storage mode</span></div></div>
      <div class="panel stat"><div class="stat-icon">AI</div><div><div class="n" style="font-size:1.05rem">${esc(methodShort(health.classifierChain?.[0]))}</div><span class="k">Primary classifier</span></div></div>`;
    if (warnings.length) setBanner("warn", `<strong>Configuration notes</strong><ul style="margin:6px 0 0 18px;padding:0">${warnings.map((w) => `<li>${esc(w)}</li>`).join("")}</ul>`);
  } catch { els.stats.innerHTML = ""; }
}

function rowHtml(ticket) {
  const statusOptions = reference.statuses.map((s) => `<option value="${esc(s)}"${s === ticket.status ? " selected" : ""}>${esc(s)}</option>`).join("");
  const categoryOptions = reference.categories.map((c) => `<option value="${esc(c)}"${c === ticket.category ? " selected" : ""}>${esc(c)}</option>`).join("");
  const confidence = pct(ticket.classificationConfidence);
  return `<tr>
    <td><button class="detail-link" data-detail-id="${esc(ticket.id)}">View ticket</button><div class="ticket-id mono">${esc(ticket.id).slice(0,8)}…</div><div class="muted" style="font-size:.64rem">${esc(formatDate(ticket.createdAt))}</div></td>
    <td class="requester"><strong>${esc(ticket.name)}</strong><span class="muted">${esc(ticket.email)}</span></td>
    <td><span class="pill cat">${esc(ticket.category)}</span><button class="detail-link" data-detail-id="${esc(ticket.id)}">Details</button></td>
    <td><span class="pill ${esc(String(ticket.priority).toLowerCase())}">${esc(ticket.priority)}</span></td>
    <td><span class="pill ${esc(statusClass(ticket.status))}">${esc(ticket.status)}</span></td>
    <td class="classification"><strong>${esc(methodShort(ticket.classificationMethod))}</strong><div class="confidence">${confidence}% confidence</div><div class="confidence-bar"><span style="width:${confidence}%"></span></div></td>
    <td><div class="row-actions"><select class="js-status" data-id="${esc(ticket.id)}" aria-label="Status for ${esc(ticket.title)}">${statusOptions}</select><select class="js-category" data-id="${esc(ticket.id)}" aria-label="Category for ${esc(ticket.title)}">${categoryOptions}</select><button class="btn primary js-save" data-id="${esc(ticket.id)}" type="button">Save</button></div></td>
  </tr>`;
}

function renderRows(items) {
  currentItems = items;
  els.count.textContent = `${items.length} result${items.length === 1 ? "" : "s"}`;
  if (!items.length) { els.rows.innerHTML = `<tr><td colspan="7" class="empty-state">No tickets match these filters.</td></tr>`; return; }
  els.rows.innerHTML = items.map(rowHtml).join("");
  els.rows.querySelectorAll(".js-save").forEach((button) => button.addEventListener("click", () => saveTicket(button.dataset.id, button)));
  els.rows.querySelectorAll("[data-detail-id]").forEach((button) => button.addEventListener("click", () => openDrawer(button.dataset.detailId)));
}

function openDrawer(id) {
  const ticket = currentItems.find((item) => item.id === id);
  if (!ticket) return;
  const evidence = (ticket.classificationEvidence || []).map((item) => `<span class="chip">${esc(item)}</span>`).join(" ") || `<span class="muted">No evidence recorded.</span>`;
  const history = (ticket.statusHistory || []).map((entry) => `<li><strong>${esc(entry.status)}</strong>${entry.note ? ` · ${esc(entry.note)}` : ""}<time>${esc(formatDate(entry.at))} · ${esc(entry.by || "system")}</time></li>`).join("");
  els.drawerContent.innerHTML = `
    <div class="detail-header"><span class="section-kicker">TICKET DETAIL</span><h2 id="drawer-title">${esc(ticket.title)}</h2><p>${esc(ticket.id)}</p></div>
    <div class="detail-section"><h3>Requester</h3><div class="detail-grid"><div class="detail-box"><span>Name</span><strong>${esc(ticket.name)}</strong></div><div class="detail-box"><span>Email</span><strong>${esc(ticket.email)}</strong></div></div></div>
    <div class="detail-section"><h3>Description</h3><p>${esc(ticket.description)}</p></div>
    <div class="detail-section"><h3>Triage</h3><div class="detail-grid"><div class="detail-box"><span>Category</span><strong>${esc(ticket.category)}</strong></div><div class="detail-box"><span>Priority</span><strong>${esc(ticket.priority)}</strong></div><div class="detail-box"><span>Status</span><strong>${esc(ticket.status)}</strong></div><div class="detail-box"><span>Source</span><strong>${esc(ticket.categorySource || "auto")}</strong></div></div></div>
    <div class="detail-section"><h3>Classification evidence</h3><div class="chip-list">${evidence}</div><p style="margin-top:10px;color:#66738a">Suggested <strong>${esc(ticket.suggestedCategory)}</strong> · ${esc(methodShort(ticket.classificationMethod))} · ${pct(ticket.classificationConfidence)}% confidence</p></div>
    <div class="detail-section"><h3>Status history</h3><ul class="history">${history || "<li>No history recorded.</li>"}</ul></div>`;
  els.drawer.classList.add("open"); els.drawer.setAttribute("aria-hidden", "false"); document.body.style.overflow = "hidden";
}
function closeDrawer() { els.drawer.classList.remove("open"); els.drawer.setAttribute("aria-hidden", "true"); document.body.style.overflow = ""; }

document.querySelectorAll("[data-close-drawer]").forEach((node) => node.addEventListener("click", closeDrawer));
document.addEventListener("keydown", (event) => { if (event.key === "Escape") closeDrawer(); });

async function saveTicket(id, button) {
  const status = els.rows.querySelector(`.js-status[data-id="${CSS.escape(id)}"]`).value;
  const category = els.rows.querySelector(`.js-category[data-id="${CSS.escape(id)}"]`).value;
  button.disabled = true; button.textContent = "…";
  try {
    setAdminKey(els.adminKey.value);
    await api.updateTicket(id, { status, category });
    setBanner("ok", "Ticket updated successfully.");
    await Promise.all([loadTickets(), loadHealth()]);
  } catch (error) {
    setBanner("bad", esc(error.message || "Could not update the ticket."));
    button.disabled = false; button.textContent = "Save";
  }
}

async function loadTickets() {
  els.rows.innerHTML = `<tr><td colspan="7" class="empty-state">Loading tickets…</td></tr>`;
  try {
    const data = await api.listTickets({ category: els.category.value, status: els.status.value, email: els.email.value, q: els.q.value });
    renderRows(data.items || []);
  } catch (error) {
    els.count.textContent = "Unavailable";
    els.rows.innerHTML = `<tr><td colspan="7" class="empty-state">${esc(error.message || "Could not load tickets.")}</td></tr>`;
  }
}

els.apply.addEventListener("click", loadTickets);
els.refresh.addEventListener("click", () => { setBanner("", ""); Promise.all([loadTickets(), loadHealth()]); });
els.clear.addEventListener("click", () => { els.category.value=""; els.status.value=""; els.email.value=""; els.q.value=""; loadTickets(); });
[els.email, els.q].forEach((input) => input.addEventListener("keydown", (event) => { if (event.key === "Enter") loadTickets(); }));
els.adminKey.addEventListener("change", () => setAdminKey(els.adminKey.value));

(async function init() {
  try { await loadReference(); } catch { setBanner("warn", "Reference lists could not be loaded. Check that the API is running."); }
  await Promise.all([loadTickets(), loadHealth()]);
})();

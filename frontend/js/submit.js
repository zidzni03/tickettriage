import { api, esc, formatDate, statusClass } from "./api.js";

const form = document.getElementById("ticket-form");
const submitBtn = document.getElementById("submit-btn");
const resetBtn = document.getElementById("reset-btn");
const banner = document.getElementById("banner");
const result = document.getElementById("result");
const description = document.getElementById("description");
const descriptionCount = document.getElementById("description-count");
const categorySelect = document.getElementById("category");
const chips = document.getElementById("category-chips");
const trackId = document.getElementById("track-id");
const trackBtn = document.getElementById("track-btn");
const trackResult = document.getElementById("track-result");

function clearFieldErrors() {
  document.querySelectorAll(".field").forEach((field) => {
    field.classList.remove("invalid");
    const err = field.querySelector(".err");
    if (err) err.textContent = "";
  });
}
function showFieldErrors(fields = {}) {
  Object.entries(fields).forEach(([name, message]) => {
    const field = document.querySelector(`.field[data-field="${name}"]`);
    if (!field) return;
    field.classList.add("invalid");
    const err = field.querySelector(".err");
    if (err) err.textContent = message;
  });
}
function setBanner(kind, message) {
  banner.innerHTML = message ? `<div class="notice ${kind}">${esc(message)}</div>` : "";
}
function updateCount() { descriptionCount.textContent = `${description.value.length} / 4000`; }
function methodLabel(method) {
  return ({
    "azure-ai-language-custom": "Azure AI Language · custom model",
    "azure-ai-language-keyphrase": "Azure AI Language · key phrases",
    "keyword-rules": "Keyword rules · offline fallback",
  })[method] || method || "Unknown";
}
function confidencePercent(value) {
  const n = Number(value);
  return Number.isFinite(n) ? `${Math.round(n * 100)}%` : "—";
}

async function loadReference() {
  try {
    const data = await api.categories();
    data.categories.forEach((category) => categorySelect.add(new Option(category, category)));
    chips.innerHTML = data.categories.map((category) => `<span class="chip">${esc(category)}</span>`).join("");
  } catch {
    chips.innerHTML = `<span class="chip">IT Support</span><span class="chip">Facilities</span><span class="chip">Course Registration</span><span class="chip">Student Finance</span><span class="chip">Library Services</span><span class="chip">General Enquiry</span>`;
    setBanner("warn", "The category list could not be loaded. You can still submit a ticket if the API is available.");
  }
}

function renderResult(ticket) {
  const auto = ticket.categorySource === "auto";
  const evidence = (ticket.classificationEvidence || []).map(esc).join(", ");
  const status = statusClass(ticket.status);
  result.innerHTML = `
    <section class="panel result-card">
      <div class="result-head">
        <div><h2>Ticket submitted successfully</h2><p>Keep the reference below if you need to follow up.</p></div>
        <div class="success-icon" aria-hidden="true">✓</div>
      </div>
      <div class="result-grid">
        <div class="result-item"><span>Reference</span><strong class="mono">${esc(ticket.id)}</strong></div>
        <div class="result-item"><span>Category</span><strong><span class="pill cat">${esc(ticket.category)}</span></strong></div>
        <div class="result-item"><span>Status</span><strong><span class="pill ${esc(status)}">${esc(ticket.status)}</span></strong></div>
        <div class="result-item"><span>Priority</span><strong>${esc(ticket.priority)}</strong></div>
        <div class="result-item"><span>Classification</span><strong>${esc(methodLabel(ticket.classificationMethod))}</strong></div>
        <div class="result-item"><span>Confidence</span><strong>${esc(confidencePercent(ticket.classificationConfidence))}</strong></div>
      </div>
      <p class="muted" style="margin:14px 0 0;font-size:.73rem;">${auto ? "Category suggested automatically." : "Category selected by you."} Submitted ${esc(formatDate(ticket.createdAt))}.${evidence ? ` Evidence: ${evidence}.` : ""}</p>
    </section>`;
  result.scrollIntoView({ behavior: "smooth", block: "start" });
}

async function trackTicket() {
  const id = trackId.value.trim();
  trackResult.innerHTML = "";
  if (!id) { trackResult.innerHTML = `<div class="track-card">Enter a ticket reference first.</div>`; return; }
  trackBtn.disabled = true;
  trackBtn.textContent = "…";
  try {
    const ticket = await api.getTicket(id);
    trackResult.innerHTML = `<div class="track-card"><strong>${esc(ticket.title)}</strong><span>${esc(ticket.category)} · <span class="pill ${esc(statusClass(ticket.status))}">${esc(ticket.status)}</span></span><span>Updated ${esc(formatDate(ticket.updatedAt))}</span></div>`;
  } catch (error) {
    trackResult.innerHTML = `<div class="track-card">${esc(error.message || "Ticket not found.")}</div>`;
  } finally {
    trackBtn.disabled = false;
    trackBtn.textContent = "Track";
  }
}

description.addEventListener("input", updateCount);
trackBtn.addEventListener("click", trackTicket);
trackId.addEventListener("keydown", (event) => { if (event.key === "Enter") trackTicket(); });

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearFieldErrors(); setBanner("", ""); result.innerHTML = "";
  const payload = {
    name: document.getElementById("name").value,
    email: document.getElementById("email").value,
    title: document.getElementById("title").value,
    description: description.value,
    priority: document.getElementById("priority").value,
    category: categorySelect.value,
    website: document.getElementById("website").value,
  };
  submitBtn.disabled = true;
  submitBtn.querySelector("span:first-child").textContent = "Submitting…";
  try {
    const ticket = await api.createTicket(payload);
    renderResult(ticket);
    form.reset();
    updateCount();
    categorySelect.value = "";
    setBanner("ok", "Your support request has been received.");
  } catch (error) {
    showFieldErrors(error.fields);
    setBanner("bad", error.message || "Could not submit the ticket.");
  } finally {
    submitBtn.disabled = false;
    submitBtn.querySelector("span:first-child").textContent = "Submit ticket";
  }
});

resetBtn.addEventListener("click", () => {
  form.reset(); categorySelect.value = ""; clearFieldErrors(); setBanner("", ""); result.innerHTML = ""; updateCount();
});

updateCount();
loadReference();

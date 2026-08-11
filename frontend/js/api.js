/* Thin, dependency-free wrapper around the /api routes. */
const API_BASE = "/api";
let adminKey = "";
export function setAdminKey(value) { adminKey = (value || "").trim(); }
export function getAdminKey() { return adminKey; }

async function request(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (adminKey) headers["x-admin-key"] = adminKey;
  let response;
  try { response = await fetch(`${API_BASE}${path}`, { ...options, headers }); }
  catch { throw new Error("Cannot reach the API. Is the function app running?"); }
  const text = await response.text();
  let body = null;
  if (text) { try { body = JSON.parse(text); } catch { body = { error: text }; } }
  if (!response.ok) {
    const error = new Error((body && body.error) || `Request failed (${response.status})`);
    error.status = response.status; error.fields = (body && body.fields) || {};
    throw error;
  }
  return body;
}

export const api = {
  health: () => request("/health"),
  categories: () => request("/categories"),
  createTicket: (payload) => request("/tickets", { method:"POST", body:JSON.stringify(payload) }),
  listTickets: (filters = {}) => {
    const qs = new URLSearchParams(); Object.entries(filters).forEach(([key,value]) => { if (value) qs.append(key,value); });
    return request(`/tickets${qs.toString() ? `?${qs}` : ""}`);
  },
  getTicket: (id) => request(`/tickets/${encodeURIComponent(id)}`),
  updateTicket: (id, payload) => request(`/tickets/${encodeURIComponent(id)}`, { method:"PATCH", body:JSON.stringify(payload) }),
};

export function statusClass(status) { return ({"New":"new","Categorised":"categorised","In Progress":"progress","Resolved":"resolved"})[status] || "cat"; }
export function formatDate(iso) {
  if (!iso) return ""; const date = new Date(iso); if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleString(undefined,{day:"2-digit",month:"short",year:"numeric",hour:"2-digit",minute:"2-digit"});
}
export function esc(value) { return String(value ?? "").replace(/[&<>"']/g,(c)=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }

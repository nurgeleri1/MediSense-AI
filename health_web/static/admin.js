"use strict";
// MediSense AI - yönetim paneli. Framework yok; metinler yalnız textContent ile basılır.
// Yetki burada değil sunucuda kontrol edilir (app.py require_admin); bu dosya yalnız gösterir.

const csrf = document.querySelector('meta[name="csrf-token"]').content;
const $ = (selector) => document.querySelector(selector);
const dateFormat = new Intl.DateTimeFormat("tr-TR", { dateStyle: "medium", timeStyle: "short" });
let pending = null; // onay penceresinde bekleyen işlem: { user, active }

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function show(selector, text) {
  const node = $(selector);
  node.textContent = text || "";
  node.hidden = !text;
}

async function api(path, options = {}) {
  let response;
  try {
    response = await fetch(path, {
      ...options,
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf },
    });
  } catch {
    throw new Error("Sunucuya ulaşılamadı. Bağlantınızı kontrol edip tekrar deneyin.");
  }
  let data = null;
  try { data = await response.json(); } catch { data = null; }
  if (response.status === 401) { window.location.assign("/login"); throw new Error(""); }
  if (response.status === 403 && data && data.code === "csrf") {
    throw new Error("Oturum süresi dolmuş olabilir. Sayfayı yenileyin.");
  }
  if (response.status === 403) { window.location.assign("/"); throw new Error(""); }
  if (!response.ok) throw new Error((data && data.error) || "İşlem tamamlanamadı. Lütfen tekrar deneyin.");
  return data;
}

async function loadStats() {
  const { stats } = await api("/api/admin/stats");
  $("#stat-total").textContent = stats.total_users;
  $("#stat-active").textContent = stats.active_users;
  $("#stat-chats").textContent = stats.total_chats;
}

function renderUsers(users) {
  const body = $("#users-body");
  body.replaceChildren();
  $("#users-table").hidden = users.length === 0;
  show("#users-status", users.length ? "" : "Kayıtlı kullanıcı yok.");
  for (const user of users) {
    const row = el("tr");
    const email = el("td", "admin-email", user.email);
    email.dataset.label = "E-posta";
    const role = el("td", "", user.role === "admin" ? "Yönetici" : "Kullanıcı");
    role.dataset.label = "Rol";
    const status = el("td");
    status.dataset.label = "Durum";
    const badge = el("span", "admin-badge", user.is_active ? "Aktif" : "Devre dışı");
    badge.dataset.tone = user.is_active ? "active" : "disabled";
    status.append(badge);
    const created = el("td", "", user.created_at ? dateFormat.format(new Date(user.created_at)) : "Bilinmiyor");
    created.dataset.label = "Kayıt tarihi";
    const action = el("td", "admin-action");
    const button = el("button", user.is_active ? "admin-button danger" : "admin-button",
                      user.is_active ? "Devre dışı bırak" : "Yeniden aç");
    button.type = "button";
    button.setAttribute("aria-label", `${user.email} hesabını ${user.is_active ? "devre dışı bırak" : "yeniden aç"}`);
    button.addEventListener("click", () => askConfirm(user, !user.is_active));
    action.append(button);
    row.append(email, role, status, created, action);
    body.append(row);
  }
}

async function loadUsers() {
  const { users } = await api("/api/admin/users");
  renderUsers(users);
}

function askConfirm(user, active) {
  pending = { user, active };
  $("#status-title").textContent = active ? "Hesap yeniden açılsın mı?" : "Hesap devre dışı bırakılsın mı?";
  $("#status-text").textContent = active
    ? `${user.email} hesabı yeniden giriş yapabilecek.`
    : `${user.email} hesabı giriş yapamayacak ve açık oturumu bir sonraki işleminde kapanacak. Sohbetleri silinmez.`;
  const confirm = $("#status-confirm");
  confirm.textContent = active ? "Yeniden aç" : "Devre dışı bırak";
  confirm.className = active ? "" : "danger";
  $("#status-dialog").showModal();
}

async function applyStatus() {
  if (!pending) return;
  const { user, active } = pending;
  pending = null;
  $("#status-dialog").close();
  show("#admin-error", "");
  try {
    await api(`/api/admin/users/${encodeURIComponent(user.id)}`, {
      method: "PATCH",
      body: JSON.stringify({ is_active: active }),
    });
    show("#admin-info", active ? `${user.email} yeniden açıldı.` : `${user.email} devre dışı bırakıldı.`);
    await Promise.all([loadStats(), loadUsers()]);
  } catch (error) {
    if (error.message) show("#admin-error", error.message);
  }
}

$("#status-cancel").addEventListener("click", () => { pending = null; $("#status-dialog").close(); });
$("#status-confirm").addEventListener("click", applyStatus);

Promise.all([loadStats(), loadUsers()]).catch((error) => {
  show("#users-status", "");
  if (error.message) show("#admin-error", error.message);
});

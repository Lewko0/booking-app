"use strict";
/* Клиентская часть: SPA без фреймворков. Работает только через REST API (/api/...). */

const EQUIP = {
  "TV": "Телевизор", "Whiteboard": "Маркерная доска", "Projector": "Проектор",
  "Video conferencing": "Видеосвязь", "Phone": "Телефон", "Microphones": "Микрофоны",
};
const OPEN = 8, CLOSE = 22, SPAN = (CLOSE - OPEN) * 60;   // шкала времени 08:00–22:00

const $ = (s) => document.querySelector(s);
const $$ = (s) => [...document.querySelectorAll(s)];
const pad = (n) => String(n).padStart(2, "0");
const ymd = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const minutes = (iso) => +iso.slice(11, 13) * 60 + +iso.slice(14, 16);
const hhmm = (m) => `${pad(Math.floor(m / 60))}:${pad(m % 60)}`;
const fmtDay = (iso) => new Date(iso.slice(0, 10) + "T00:00").toLocaleDateString("ru-RU", { day: "numeric", month: "long", weekday: "short" });
const equipLabel = (e) => EQUIP[e] || e;

const store = {
  get(k) { try { return localStorage.getItem(k); } catch { return null; } },
  set(k, v) { try { v === null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch { /* приватный режим */ } },
};
const state = { token: store.get("token"), user: null, day: ymd(new Date()), tab: "schedule", rooms: [] };

/* ---------- HTTP-клиент ---------- */
async function api(path, { method = "GET", body } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (state.token) headers.Authorization = "Bearer " + state.token;
  const res = await fetch(path, { method, headers, body: body ? JSON.stringify(body) : undefined });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (res.status === 401 && state.token && !path.startsWith("/api/auth/")) logout();
    const err = new Error(data.error?.message || "Ошибка запроса");
    err.status = res.status; err.field = data.error?.field;
    throw err;
  }
  return data;
}

function toast(text, isErr = false) {
  const t = $("#toast");
  t.textContent = text; t.className = "toast" + (isErr ? " err" : ""); t.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => (t.hidden = true), 3200);
}

/* ---------- Авторизация ---------- */
let registerMode = false;
function setAuthMode(reg) {
  registerMode = reg;
  $("#name-field").hidden = !reg;
  $("#auth-submit").textContent = reg ? "Зарегистрироваться" : "Войти";
  $("#auth-toggle").textContent = reg ? "Уже есть аккаунт? Войти" : "Нет аккаунта? Зарегистрироваться";
  $("#auth-subtitle").textContent = reg ? "Создайте учётную запись сотрудника" : "Войдите, чтобы забронировать комнату";
  $("#auth-error").textContent = "";
}

$("#auth-toggle").onclick = () => setAuthMode(!registerMode);
$("#auth-form").onsubmit = async (e) => {
  e.preventDefault();
  const f = new FormData(e.target);
  try {
    const res = await api(registerMode ? "/api/auth/register" : "/api/auth/login", {
      method: "POST",
      body: { email: f.get("email"), name: f.get("name"), password: f.get("password") },
    });
    state.token = res.token; store.set("token", res.token);
    state.user = res.user; showApp();
  } catch (err) { $("#auth-error").textContent = err.message; }
};

function logout() {
  state.token = null; state.user = null; store.set("token", null);
  $("#app-view").hidden = true; $("#auth-view").hidden = false; closeModal();
}
$("#logout").onclick = logout;

function showApp() {
  $("#auth-view").hidden = true; $("#app-view").hidden = false;
  $("#user-name").textContent = state.user.name;
  const role = $("#user-role");
  role.textContent = state.user.role === "admin" ? "администратор" : "сотрудник";
  role.className = "badge " + (state.user.role === "admin" ? "admin" : "");
  $("#tab-admin").hidden = state.user.role !== "admin";   // кнопка вкладки
  buildEquipFilter(); switchTab(state.tab);
}

/* ---------- Вкладки ---------- */
function switchTab(name) {
  state.tab = name;
  $$("#tabs button").forEach((b) => b.classList.toggle("active", b.dataset.tab === name));
  $$("section.tab").forEach((s) => (s.hidden = s.id !== "tab-" + name));
  ({ schedule: renderSchedule, rooms: renderRooms, mine: renderMine, admin: renderAdmin })[name]();
}
$("#tabs").onclick = (e) => { if (e.target.dataset.tab) switchTab(e.target.dataset.tab); };
const refresh = () => switchTab(state.tab);

/* ---------- Расписание (таймлайн) ---------- */
$("#day-input").onchange = (e) => { if (e.target.value) { state.day = e.target.value; renderSchedule(); } };
const shiftDay = (n) => { const d = new Date(state.day + "T00:00"); d.setDate(d.getDate() + n); state.day = ymd(d); renderSchedule(); };
$("#day-prev").onclick = () => shiftDay(-1);
$("#day-next").onclick = () => shiftDay(1);
$("#day-today").onclick = () => { state.day = ymd(new Date()); renderSchedule(); };
$("#new-booking").onclick = () => openBookingForm({ date: state.day });

async function renderSchedule() {
  $("#day-input").value = state.day;
  const tl = $("#timeline");
  try { state.rooms = await api("/api/schedule?date=" + state.day); }
  catch (err) { tl.innerHTML = `<div class="empty">${esc(err.message)}</div>`; return; }

  const now = new Date(), today = ymd(now), nowMin = now.getHours() * 60 + now.getMinutes();
  let shade = 0;
  if (state.day < today) shade = 100;
  else if (state.day === today) shade = Math.max(0, Math.min(100, ((nowMin - OPEN * 60) / SPAN) * 100));

  let html = `<div class="tl-row tl-head"><div class="tl-room">Комната</div><div class="tl-hours">`;
  for (let h = OPEN; h < CLOSE; h++) html += `<span style="left:${((h - OPEN) * 60 / SPAN) * 100}%">${pad(h)}:00</span>`;
  html += `</div></div>`;

  for (const r of state.rooms) {
    html += `<div class="tl-row"><div class="tl-room"><b>${esc(r.name)}</b><small>${r.capacity} чел. · ${r.floor} этаж</small></div>
      <div class="tl-track" data-room="${r.id}">`;
    if (shade > 0) html += `<div class="past-shade" style="width:${shade}%"></div>`;
    if (state.day === today && shade > 0 && shade < 100) html += `<div class="now-line" style="left:${shade}%"></div>`;
    for (const b of r.bookings) {
      const s = Math.max(minutes(b.start_time), OPEN * 60), e = Math.min(minutes(b.end_time), CLOSE * 60);
      const own = b.user_id === state.user.id;
      const title = own || state.user.role === "admin" ? b.title : "Занято";
      html += `<button class="bk ${own ? "mine" : ""}" data-booking="${b.id}" style="left:${((s - OPEN * 60) / SPAN) * 100}%;width:${((e - s) / SPAN) * 100}%"
        title="${esc(b.title)} · ${esc(b.user_name)}"><b>${esc(title)}</b><span>${b.start_time.slice(11)}–${b.end_time.slice(11)} · ${esc(b.user_name)}</span></button>`;
    }
    html += `</div></div>`;
  }
  tl.innerHTML = state.rooms.length ? html : `<div class="empty">Нет доступных комнат</div>`;
}

$("#timeline").onclick = (e) => {
  const bk = e.target.closest(".bk");
  if (bk) {
    const b = state.rooms.flatMap((r) => r.bookings).find((x) => x.id === +bk.dataset.booking);
    return openBookingDetails(b);
  }
  const track = e.target.closest(".tl-track");
  if (!track) return;
  const rect = track.getBoundingClientRect();
  const m = Math.floor((OPEN * 60 + ((e.clientX - rect.left) / rect.width) * SPAN) / 30) * 30;   // шаг 30 мин
  openBookingForm({ room_id: +track.dataset.room, date: state.day, start: hhmm(m), end: hhmm(Math.min(m + 60, CLOSE * 60)) });
};

/* ---------- Комнаты и фильтры ---------- */
function buildEquipFilter() {
  $("#equip-filter").innerHTML = `<legend>Оборудование</legend>` + Object.entries(EQUIP)
    .map(([k, v]) => `<label><input type="checkbox" name="equip" value="${esc(k)}"> ${esc(v)}</label>`).join("");
}
$("#filters").onsubmit = (e) => { e.preventDefault(); renderRooms(); };
$("#filters").onreset = () => setTimeout(renderRooms);

async function renderRooms() {
  const f = new FormData($("#filters")), q = new URLSearchParams();
  if (f.get("capacity")) q.set("capacity", f.get("capacity"));
  const equip = f.getAll("equip"); if (equip.length) q.set("equipment", equip.join(","));
  const date = f.get("date") || state.day;
  if (f.get("from") && f.get("to")) { q.set("start", `${date}T${f.get("from")}`); q.set("end", `${date}T${f.get("to")}`); }
  const grid = $("#rooms-grid");
  try {
    const rooms = await api("/api/rooms?" + q);
    grid.innerHTML = rooms.length ? rooms.map((r) => `
      <article class="card room-card">
        <h3>${esc(r.name)}</h3>
        <div class="meta">${r.capacity} чел. · ${r.floor} этаж</div>
        <div class="tags">${r.equipment.map((x) => `<span class="tag">${esc(equipLabel(x))}</span>`).join("") || `<span class="muted">без оборудования</span>`}</div>
        <button class="btn primary" data-book="${r.id}">Забронировать</button>
      </article>`).join("") : `<div class="card empty" style="grid-column:1/-1">Подходящих комнат не найдено</div>`;
    grid.onclick = (e) => {
      const id = e.target.dataset.book; if (!id) return;
      openBookingForm({ room_id: +id, date, start: f.get("from") || "", end: f.get("to") || "" });
    };
  } catch (err) { grid.innerHTML = `<div class="card empty">${esc(err.message)}</div>`; }
}

/* ---------- Мои брони ---------- */
const statusBadge = (b) => `<span class="badge ${b.status}">${b.status === "active" ? "активна" : "отменена"}</span>`;
const nowIso = () => { const n = new Date(); return `${ymd(n)}T${pad(n.getHours())}:${pad(n.getMinutes())}`; };

async function renderMine() {
  const box = $("#mine-list");
  try {
    const list = await api("/api/bookings");
    box.innerHTML = list.length ? list.map((b) => {
      const editable = b.status === "active" && b.end_time > nowIso();
      return `<div class="row"><div class="grow"><b>${esc(b.title)}</b><br>
        <span class="muted">${esc(b.room_name)} · ${fmtDay(b.start_time)}, ${b.start_time.slice(11)}–${b.end_time.slice(11)} · ${b.attendees} чел.</span></div>
        ${statusBadge(b)}
        <div class="actions">${editable ? `<button class="btn small" data-edit="${b.id}">Изменить</button><button class="btn small danger" data-cancel="${b.id}">Отменить</button>` : ""}</div></div>`;
    }).join("") : `<div class="empty">У вас пока нет броней. Создайте первую на вкладке «Расписание».</div>`;
    box.onclick = (e) => rowActions(e, list);
  } catch (err) { box.innerHTML = `<div class="empty">${esc(err.message)}</div>`; }
}

async function rowActions(e, list) {
  const edit = e.target.dataset.edit, cancel = e.target.dataset.cancel;
  if (edit) openBookingForm({ booking: list.find((b) => b.id === +edit) });
  if (cancel) cancelBooking(+cancel);
}

async function cancelBooking(id) {
  if (!confirm("Отменить бронь?")) return;
  try { await api("/api/bookings/" + id, { method: "DELETE" }); toast("Бронь отменена"); closeModal(); refresh(); }
  catch (err) { toast(err.message, true); }
}

/* ---------- Администрирование ---------- */
async function renderAdmin() {
  try {
    const [rooms, bookings] = await Promise.all([api("/api/rooms?all=1"), api("/api/bookings?all=1")]);
    $("#admin-rooms").innerHTML = `<tr><th>Название</th><th>Вместимость</th><th>Этаж</th><th>Оборудование</th><th>Статус</th><th></th></tr>` +
      rooms.map((r) => `<tr><td><b>${esc(r.name)}</b></td><td>${r.capacity}</td><td>${r.floor}</td>
        <td>${esc(r.equipment.map(equipLabel).join(", ") || "—")}</td>
        <td><span class="badge ${r.is_active ? "active" : "cancelled"}">${r.is_active ? "активна" : "отключена"}</span></td>
        <td><button class="btn small" data-room-edit="${r.id}">Изменить</button></td></tr>`).join("");
    $("#admin-rooms").onclick = (e) => { const id = e.target.dataset.roomEdit; if (id) openRoomForm(rooms.find((r) => r.id === +id)); };
    $("#admin-bookings").innerHTML = `<tr><th>№</th><th>Встреча</th><th>Комната</th><th>Сотрудник</th><th>Время</th><th>Статус</th><th></th></tr>` +
      bookings.map((b) => `<tr><td>${b.id}</td><td>${esc(b.title)}</td><td>${esc(b.room_name)}</td><td>${esc(b.user_name)}</td>
        <td>${b.start_time.slice(0, 10)} ${b.start_time.slice(11)}–${b.end_time.slice(11)}</td><td>${statusBadge(b)}</td>
        <td>${b.status === "active" ? `<button class="btn small danger" data-cancel="${b.id}">Отменить</button>` : ""}</td></tr>`).join("");
    $("#admin-bookings").onclick = (e) => { if (e.target.dataset.cancel) cancelBooking(+e.target.dataset.cancel); };
  } catch (err) { toast(err.message, true); }
}
$("#room-add").onclick = () => openRoomForm(null);

/* ---------- Модальные окна ---------- */
function openModal(html) { $("#modal-body").innerHTML = html; $("#modal").hidden = false; }
function closeModal() { $("#modal").hidden = true; $("#modal-body").innerHTML = ""; }
$("#modal-close").onclick = closeModal;
$("#modal").onclick = (e) => { if (e.target.id === "modal") closeModal(); };
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeModal(); });

function openBookingDetails(b) {
  const can = b.status === "active" && (state.user.role === "admin" || b.user_id === state.user.id);
  const own = can || b.user_id === state.user.id;
  openModal(`<h3>${esc(own ? b.title : "Занято")}</h3>
    <dl class="details"><dt>Комната</dt><dd>${esc(b.room_name)}</dd><dt>Организатор</dt><dd>${esc(b.user_name)}</dd>
    <dt>Дата</dt><dd>${fmtDay(b.start_time)}</dd><dt>Время</dt><dd>${b.start_time.slice(11)}–${b.end_time.slice(11)}</dd>
    <dt>Участников</dt><dd>${b.attendees}</dd></dl>
    ${can ? `<div class="form-actions"><button class="btn danger" id="d-cancel">Отменить бронь</button><button class="btn primary" id="d-edit">Изменить</button></div>` : ""}`);
  if (can) { $("#d-cancel").onclick = () => cancelBooking(b.id); $("#d-edit").onclick = () => openBookingForm({ booking: b }); }
}

async function openBookingForm({ booking, room_id, date, start = "", end = "" } = {}) {
  let rooms = state.rooms;
  try { rooms = await api("/api/rooms"); } catch { /* используем кэш */ }
  const b = booking;
  const v = b ? { room_id: b.room_id, title: b.title, attendees: b.attendees, date: b.start_time.slice(0, 10), start: b.start_time.slice(11), end: b.end_time.slice(11) }
    : { room_id: room_id || rooms[0]?.id, title: "", attendees: 2, date: date || state.day, start, end };
  openModal(`<h3>${b ? "Изменить бронь" : "Новая бронь"}</h3>
    <form id="bk-form">
      <label>Комната<select name="room_id">${rooms.map((r) => `<option value="${r.id}" ${r.id === v.room_id ? "selected" : ""}>${esc(r.name)} · до ${r.capacity} чел.</option>`).join("")}</select></label>
      <label>Название встречи<input name="title" required maxlength="100" value="${esc(v.title)}" placeholder="Например, планёрка"></label>
      <div class="two">
        <label>Дата<input type="date" name="date" required value="${v.date}"></label>
        <label>Участников<input type="number" name="attendees" min="1" required value="${v.attendees}"></label>
        <label>Начало<input type="time" name="start" step="900" required value="${v.start}"></label>
        <label>Окончание<input type="time" name="end" step="900" required value="${v.end}"></label>
      </div>
      <p class="error" id="bk-error" role="alert"></p>
      <div class="form-actions"><button type="button" class="btn" id="bk-cancel">Закрыть</button><button class="btn primary" type="submit">${b ? "Сохранить" : "Забронировать"}</button></div>
    </form>`);
  $("#bk-cancel").onclick = closeModal;
  $("#bk-form").onsubmit = async (e) => {
    e.preventDefault();
    const f = new FormData(e.target);
    const body = { room_id: +f.get("room_id"), title: f.get("title"), attendees: +f.get("attendees"),
      start: `${f.get("date")}T${f.get("start")}`, end: `${f.get("date")}T${f.get("end")}` };
    try {
      await api(b ? "/api/bookings/" + b.id : "/api/bookings", { method: b ? "PUT" : "POST", body });
      closeModal(); toast(b ? "Бронь обновлена" : "Бронь создана");
      if (f.get("date") !== state.day && state.tab === "schedule") state.day = f.get("date");
      refresh();
    } catch (err) { $("#bk-error").textContent = err.message; }
  };
}

function openRoomForm(room) {
  const eq = new Set(room?.equipment || []);
  openModal(`<h3>${room ? "Изменить комнату" : "Новая комната"}</h3>
    <form id="room-form">
      <label>Название<input name="name" required minlength="2" maxlength="60" value="${esc(room?.name || "")}"></label>
      <div class="two"><label>Вместимость<input type="number" name="capacity" min="1" max="500" required value="${room?.capacity || 6}"></label>
      <label>Этаж<input type="number" name="floor" required value="${room?.floor || 1}"></label></div>
      <fieldset class="equip"><legend>Оборудование</legend>${Object.entries(EQUIP).map(([k, t]) =>
        `<label><input type="checkbox" name="equip" value="${esc(k)}" ${eq.has(k) ? "checked" : ""}> ${esc(t)}</label>`).join("")}</fieldset>
      ${room ? `<label style="display:flex;gap:8px;align-items:center"><input style="width:auto;margin:0" type="checkbox" name="active" ${room.is_active ? "checked" : ""}> Комната доступна для бронирования</label>` : ""}
      <p class="error" id="room-error" role="alert"></p>
      <div class="form-actions"><button type="button" class="btn" id="room-cancel">Закрыть</button><button class="btn primary" type="submit">Сохранить</button></div>
    </form>`);
  $("#room-cancel").onclick = closeModal;
  $("#room-form").onsubmit = async (e) => {
    e.preventDefault();
    const f = new FormData(e.target);
    const body = { name: f.get("name"), capacity: +f.get("capacity"), floor: +f.get("floor"), equipment: f.getAll("equip"),
      is_active: room ? f.get("active") === "on" : true };
    try {
      await api(room ? "/api/rooms/" + room.id : "/api/rooms", { method: room ? "PUT" : "POST", body });
      closeModal(); toast("Комната сохранена"); refresh();
    } catch (err) { $("#room-error").textContent = err.message; }
  };
}

/* ---------- Старт ---------- */
(async function init() {
  if (state.token) {
    try { state.user = await api("/api/auth/me"); return showApp(); } catch { logout(); }
  }
  $("#auth-view").hidden = false;
})();

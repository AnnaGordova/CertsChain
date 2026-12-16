const Auth = {
  save(data) {
    localStorage.setItem("token", data.access_token);
    localStorage.setItem("role", data.role);
    localStorage.setItem("name", data.display_name);
  },
  token: () => localStorage.getItem("token"),
  role: () => localStorage.getItem("role"),
  name: () => localStorage.getItem("name"),
  logout() {
    localStorage.clear();
    location.href = "/";
  },
  require(role) {
    if (!Auth.token() || (role && Auth.role() !== role)) location.href = "/";
  },
  home: () => (Auth.role() === "company" ? "company.html" : "student.html"),
};

async function api(path, { method = "GET", body } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (Auth.token()) headers.Authorization = "Bearer " + Auth.token();
  const res = await fetch(path, { method, headers, body: body ? JSON.stringify(body) : undefined });
  if (res.status === 401 && Auth.token()) {
    Auth.logout();
    return;
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    let msg = data.detail || "Ошибка " + res.status;
    if (Array.isArray(msg)) msg = msg.map((e) => e.msg).join("; ");
    throw new Error(msg);
  }
  return data;
}

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function fmtDate(iso, withTime = false) {
  if (!iso) return "—";
  const d = new Date(iso.endsWith("Z") ? iso : iso + "Z");
  const opts = { day: "2-digit", month: "long", year: "numeric" };
  if (withTime) Object.assign(opts, { hour: "2-digit", minute: "2-digit" });
  return d.toLocaleString("ru-RU", opts);
}

function queryFromForm(form) {
  const params = new URLSearchParams();
  for (const [k, v] of new FormData(form)) if (String(v).trim()) params.set(k, String(v).trim());
  const s = params.toString();
  return s ? "?" + s : "";
}

function showError(el, err) {
  el.textContent = err.message || String(err);
  el.classList.remove("hidden");
}

function renderTopbar() {
  const bar = document.getElementById("topbar");
  if (!bar) return;
  const roleTitle = Auth.role() === "company" ? "Представитель компании" : "Студент";
  bar.innerHTML = `
    <a class="brand" href="${Auth.home()}">Cert<span>Chain</span></a>
    <div class="user">
      <span><span class="role">${roleTitle}:</span> <b>${esc(Auth.name())}</b></span>
      <button class="btn ghost" id="logout">Выйти</button>
    </div>`;
  document.getElementById("logout").onclick = Auth.logout;
}

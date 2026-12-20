Auth.require("company");
renderTopbar();

const form = document.getElementById("filters");
const rows = document.getElementById("rows");
const counter = document.getElementById("counter");
const errorBox = document.getElementById("error");

async function load() {
  errorBox.classList.add("hidden");
  try {
    const certs = await api("/api/company/certificates" + queryFromForm(form));
    counter.textContent = `Найдено: ${certs.length}`;
    rows.innerHTML = certs.length
      ? certs.map((c) => `
          <tr data-id="${c.id}">
            <td>${c.id}</td>
            <td>${esc(c.student_full_name)}</td>
            <td>${esc(c.course_name)}</td>
            <td>${fmtDate(c.issued_at)}</td>
            <td>${c.status === "issued" ? `<span class="status issued">Выдан</span>` : `<span class="status pending">Не подписан</span>`}</td>
          </tr>`).join("")
      : `<tr><td colspan="5" class="empty">Сертификатов не найдено</td></tr>`;
  } catch (err) {
    showError(errorBox, err);
  }
}

rows.onclick = (e) => {
  const tr = e.target.closest("tr[data-id]");
  if (tr) location.href = "certificate.html?id=" + tr.dataset.id;
};
form.onsubmit = (e) => { e.preventDefault(); load(); };
form.onreset = () => setTimeout(load);
load();

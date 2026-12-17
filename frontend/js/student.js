Auth.require("student");
renderTopbar();

const form = document.getElementById("filters");
const list = document.getElementById("list");
const counter = document.getElementById("counter");
const errorBox = document.getElementById("error");

async function load() {
  errorBox.classList.add("hidden");
  try {
    const certs = await api("/api/student/certificates" + queryFromForm(form));
    counter.textContent = `Найдено: ${certs.length}`;
    list.innerHTML = certs.length
      ? certs.map((c) => `
          <a class="cert-card" href="certificate.html?id=${c.id}">
            <div class="company">${esc(c.company_title)}</div>
            <div class="course">${esc(c.course_name)}</div>
            <div class="date">Выдан ${fmtDate(c.issued_at)}</div>
          </a>`).join("")
      : `<div class="card empty" style="grid-column:1/-1">Сертификатов не найдено</div>`;
  } catch (err) {
    showError(errorBox, err);
  }
}

form.onsubmit = (e) => { e.preventDefault(); load(); };
form.onreset = () => setTimeout(load); // после очистки полей
load();

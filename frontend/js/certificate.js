Auth.require();
renderTopbar();

const id = new URLSearchParams(location.search).get("id");
const base = Auth.role() === "company" ? "/api/company" : "/api/student";
document.getElementById("back").href = Auth.home();

function link(url, text) {
  return url ? `<a href="${esc(url)}" target="_blank" rel="noopener">${esc(text)}</a>` : esc(text);
}

function renderDiploma(c) {
  const rows = c.fields.map((f) => `<tr><td>${esc(f.label)}</td><td>${esc(f.value)}</td></tr>`).join("");
  document.getElementById("diploma").innerHTML = `
    <div class="company">${esc(c.company_title)} · ${esc(c.company_description)}</div>
    <div class="title">Сертификат</div>
    <div class="label">настоящим подтверждается, что</div>
    <div class="name">${esc(c.student_full_name)}</div>
    <div class="label">успешно завершил(а) курс</div>
    <div class="course">«${esc(c.course_name)}»</div>
    <table class="kv">${rows}</table>
    <div class="issued">Дата выдачи: ${fmtDate(c.issued_at)} · ${esc(c.student_email)}</div>`;
}

function renderChain(b, status) {
  const badge = status === "pending"
    ? `<span class="badge warn">Не подписан</span>`
    : b.verified ? `<span class="badge ok">Подлинный</span>` : `<span class="badge bad">Не подтверждён</span>`;
  const checks = b.checks.map((ch) => `<li class="${ch.ok ? "ok" : "bad"}">${esc(ch.name)}</li>`).join("");
  const onchain = b.onchain_data.map((d) => `<dt>${esc(d.label)}</dt><dd class="${String(d.value).startsWith("0x") ? "hash" : ""}">${esc(d.value)}</dd>`).join("");

  document.getElementById("chain").innerHTML = `
    <h3>Блокчейн ${badge}</h3>
    ${b.error ? `<div class="alert ${status === "pending" ? "info" : "error"}">${esc(b.error)}</div>` : ""}
    ${status === "pending" && Auth.role() === "company" ? `
      <div class="actions-row">
        <button class="btn" id="sign">Подписать в MetaMask</button>
        <button class="btn secondary" id="delete">Удалить черновик</button>
      </div>` : ""}
    <ul class="checks">${checks}</ul>
    <dl>
      <dt>Хэш сертификата (certHash)</dt><dd class="hash">${esc(b.cert_hash)}</dd>
      <dt>Хэш студента (studentHash)</dt><dd class="hash">${esc(b.student_hash)}</dd>
      <dt>Транзакция</dt><dd class="hash">${b.tx_hash ? link(b.tx_url, b.tx_hash) : "—"}</dd>
      <dt>Контракт компании · № сертификата</dt>
      <dd class="hash">${link(b.contract_url, b.contract_address || "—")} · ${b.onchain_id ? "#" + b.onchain_id : "—"}</dd>
      ${b.onchain_issued_at ? `<dt>Время блока</dt><dd>${fmtDate(b.onchain_issued_at, true)}</dd>` : ""}
    </dl>
    ${onchain ? `<h3 style="margin-top:22px">Данные в контракте</h3><dl>${onchain}</dl>` : ""}`;
}

function bindDraftActions() {
  const errorBox = document.getElementById("error");
  const signBtn = document.getElementById("sign");
  if (!signBtn) return;
  signBtn.onclick = async () => {
    signBtn.disabled = true;
    errorBox.classList.add("hidden");
    try {
      const tx = await api(`/api/company/certificates/${id}/issue-tx`);
      const txHash = await Wallet.send(tx);
      signBtn.textContent = "Ждём включения в блок…";
      await api(`/api/company/certificates/${id}/confirm`, { method: "POST", body: { tx_hash: txHash } });
      load();
    } catch (err) {
      showError(errorBox, err);
      signBtn.disabled = false;
    }
  };
  document.getElementById("delete").onclick = async () => {
    try {
      await api(`/api/company/certificates/${id}`, { method: "DELETE" });
      location.href = "company.html";
    } catch (err) {
      showError(errorBox, err);
    }
  };
}

async function load() {
  try {
    const cert = await api(`${base}/certificates/${encodeURIComponent(id)}`);
    renderDiploma(cert);
    renderChain(cert.blockchain, cert.status);
    bindDraftActions();
    document.getElementById("content").classList.remove("hidden");
  } catch (err) {
    showError(document.getElementById("error"), err);
  } finally {
    document.getElementById("loading").classList.add("hidden");
  }
}
load();

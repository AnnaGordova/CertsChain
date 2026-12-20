Auth.require("company");
renderTopbar();

const form = document.getElementById("issue");
const errorBox = document.getElementById("error");
const progress = document.getElementById("progress");
const submitBtn = document.getElementById("submit");
let schema = null;

function fieldHtml(f) {
  const name = `f_${f.key}`;
  const hint = f.personal ? `<div class="hint">Персональные данные: в блокчейн попадёт только хэш</div>` : "";
  if (f.type === "bool") {
    return `<div class="field"><label class="checkbox"><input type="checkbox" name="${name}"> ${esc(f.label)}</label></div>`;
  }
  if (f.type === "select") {
    const opts = f.options.map((o) => `<option>${esc(o)}</option>`).join("");
    return `<div class="field"><label>${esc(f.label)}</label><select name="${name}" required>${opts}</select></div>`;
  }
  const attrs = f.type === "int" ? `type="number" step="1" min="${f.min ?? ""}" max="${f.max ?? ""}"` : `type="text"`;
  return `<div class="field"><label>${esc(f.label)}</label><input name="${name}" ${attrs} required>${hint}</div>`;
}

async function init() {
  try {
    schema = await api("/api/company/schema");
    document.getElementById("company-title").textContent = `${schema.title} · ${schema.description}`;
    document.getElementById("company-fields").innerHTML = schema.fields.map(fieldHtml).join("");
  } catch (err) {
    showError(errorBox, err);
  }
}

form.onsubmit = async (e) => {
  e.preventDefault();
  errorBox.classList.add("hidden");
  const fd = new FormData(form);
  const fields = {};
  for (const f of schema.fields) {
    fields[f.key] = f.type === "bool" ? fd.has(`f_${f.key}`) : fd.get(`f_${f.key}`);
  }
  const body = {
    student_full_name: fd.get("student_full_name"),
    student_email: fd.get("student_email"),
    course_name: fd.get("course_name"),
    fields,
  };

  submitBtn.disabled = true;
  submitBtn.innerHTML = `<span class="spinner"></span> Подпишите транзакцию в MetaMask…`;
  let certId = null;
  try {
    await Wallet.ensure(schema.chain_id, schema.wallet);
    const prepared = await api("/api/company/certificates", { method: "POST", body });
    certId = prepared.certificate_id;
    const txHash = await Wallet.send(prepared.tx);
    submitBtn.innerHTML = `<span class="spinner"></span> Ждём включения в блок…`;
    progress.classList.remove("hidden");
    await api(`/api/company/certificates/${certId}/confirm`, { method: "POST", body: { tx_hash: txHash } });
    location.href = "certificate.html?id=" + certId;
  } catch (err) {
    showError(errorBox, err);
    if (certId) errorBox.innerHTML += ` <a href="certificate.html?id=${certId}">Открыть черновик</a>`;
    submitBtn.disabled = false;
    submitBtn.textContent = "Подписать и выдать";
    progress.classList.add("hidden");
  }
};

init();

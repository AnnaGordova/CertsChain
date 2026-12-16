if (Auth.token()) location.href = Auth.home();

const errorBox = document.getElementById("error");
const forms = {
  studentLogin: document.getElementById("student-login"),
  studentRegister: document.getElementById("student-register"),
  companyLogin: document.getElementById("company-login"),
};

function show(form) {
  Object.values(forms).forEach((f) => f.classList.toggle("hidden", f !== form));
  errorBox.classList.add("hidden");
}

document.querySelectorAll(".tab").forEach((tab) => {
  tab.onclick = () => {
    document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t === tab));
    show(tab.dataset.tab === "company" ? forms.companyLogin : forms.studentLogin);
  };
});
document.getElementById("to-register").onclick = (e) => { e.preventDefault(); show(forms.studentRegister); };
document.getElementById("to-login").onclick = (e) => { e.preventDefault(); show(forms.studentLogin); };

function bind(form, url) {
  form.onsubmit = async (e) => {
    e.preventDefault();
    const btn = form.querySelector("button");
    btn.disabled = true;
    try {
      const data = await api(url, { method: "POST", body: Object.fromEntries(new FormData(form)) });
      Auth.save(data);
      location.href = Auth.home();
    } catch (err) {
      showError(errorBox, err);
    } finally {
      btn.disabled = false;
    }
  };
}

bind(forms.studentLogin, "/api/auth/student/login");
bind(forms.studentRegister, "/api/auth/student/register");
bind(forms.companyLogin, "/api/auth/company/login");

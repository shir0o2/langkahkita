const DEMO = { customer: "ler / ler123", admin: "admin / admin123" };
let peran = "customer";
let mendaftar = false;

function tampilkan() {
  const label = peran === "admin" ? "Admin" : "Customer";
  document.querySelector("#judul").textContent = mendaftar ? "Daftar akun Customer" : "Masuk sebagai " + label;
  document.querySelector("#kirim").textContent = mendaftar ? "Daftar" : "Masuk";
  const g = document.querySelector("#ganti-mode");
  g.textContent = mendaftar ? "Sudah punya akun? Masuk" : "Belum punya akun? Daftar";
  g.hidden = peran === "admin";
  document.querySelector("#demo").textContent = mendaftar ? "Kata sandi minimal 6 karakter." : "Akun demo: " + DEMO[peran];
  document.querySelector("#galat").textContent = "";
}
document.querySelector("#ganti-mode").onclick = () => {
  mendaftar = !mendaftar;
  tampilkan();
};

function pilih(p) {
  peran = p;
  document.querySelectorAll("[data-peran]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.peran === p));
  mendaftar = false;
  tampilkan();
}
document.querySelectorAll("[data-peran]").forEach((b) => (b.onclick = () => pilih(b.dataset.peran)));
pilih("customer");

document.querySelector("#login").onsubmit = async (e) => {
  e.preventDefault();
  const f = e.target;
  try {
    const r = await fetch(mendaftar ? "/api/daftar" : "/api/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: f.username.value.trim(), sandi: f.sandi.value, peran }),
    });
    const d = await r.json();
    if (d.ok) location.href = d.ke;
    else document.querySelector("#galat").textContent = d.pesan;
  } catch {
    document.querySelector("#galat").textContent = "Server tidak dapat dihubungi.";
  }
};

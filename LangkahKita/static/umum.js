const $ = (s) => document.querySelector(s);
const rupiah = (n) => "Rp" + n.toLocaleString("id-ID");

async function api(url, data) {
  const r = await fetch(url, data && {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (r.status === 401) location.href = "/login";
  return r.json();
}

// Isi sel memakai textContent / elemen, sehingga teks pengguna tidak dibaca sebagai HTML.
function isiTabel(tbody, baris, kosong) {
  tbody.replaceChildren();
  if (!baris.length) baris = [[kosong]];
  for (const kolom of baris) {
    const tr = tbody.insertRow();
    for (const isi of kolom) tr.insertCell().append(isi);
    if (kolom.length === 1) tr.cells[0].colSpan = 9;
  }
}

let namaSaya = "";
api("/api/saya").then((u) => {
  namaSaya = u.nama;
  const profil = $("#saya");
  if (profil) profil.textContent = u.nama;
  const pemilik = $("#history-owner");
  if (pemilik) pemilik.textContent = u.nama.toUpperCase();
  const kolom = $("[name=pemesan]");  // nama pemesan terisi sesuai akun
  if (kolom && !kolom.value) kolom.value = u.nama;
});
const keluar = $("#keluar");
if (keluar) keluar.onclick = async () => {
  await api("/api/logout", {});
  location.href = "/login";
};

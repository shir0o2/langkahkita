const STATUS = ["Diproses", "Dikirim", "Selesai", "Dibatalkan"];
const baris = {};  // id produk -> kolom isian

async function ubah(url, data) {
  const d = await api(url, data);
  $("#hasil").textContent = d.pesan;
  muat();
}

function pilihStatus(p) {
  const s = document.createElement("select");
  STATUS.forEach((x) => s.add(new Option(x, x, false, x === p.status)));
  s.disabled = p.status === "Dibatalkan";
  s.onchange = () => ubah("/api/admin/status", { nomor: p.nomor, status: s.value });
  return s;
}

// Isian yang sedang diubah admin tidak ditimpa oleh pembaruan otomatis.
const berubah = (i) => i.dataset.asli !== undefined && i.value !== i.dataset.asli;

function setel(input, nilai) {
  input.value = input.dataset.asli = nilai;
}

function buatBaris(id) {
  const kolom = {};
  for (const [nama, tipe, label] of [["nama", "text", "Nama barang"], ["harga", "number", "Harga"], ["stok", "number", "Jumlah stok"]]) {
    const i = (kolom[nama] = document.createElement("input"));
    i.type = tipe;
    i.setAttribute("aria-label", `${label} ${id}`);
    i.name = nama;
    if (nama === "nama") i.maxLength = 40;
    else i.min = nama === "harga" ? 1000 : 0;
  }
  const b = document.createElement("button");
  b.className = "kecil";
  b.textContent = "Simpan";
  b.onclick = async () => {
    const data = { produk: id };
    for (const [nama, i] of Object.entries(kolom)) {
      if (!berubah(i) && !i.validity.badInput) continue;  // kirim hanya yang diubah
      if (nama !== "nama" && i.value === "") {
        $("#hasil").textContent = "Harga dan stok tidak boleh kosong.";
        return;
      }
      data[nama] = nama === "nama" ? i.value : Number(i.value);
    }
    const d = await api("/api/admin/produk", data);
    $("#hasil").textContent = d.pesan;
    $("#hasil").scrollIntoView({ block: "nearest" });
    if (d.ok) Object.values(kolom).forEach((i) => (i.dataset.asli = i.value));
    muat();
  };
  const tr = $("#daftar-produk").insertRow();
  for (const el of [...Object.values(kolom), b]) tr.insertCell().append(el);
  return kolom;
}

async function muat() {
  // Jangan menggambar ulang saat admin sedang mengisi atau memilih.
  const d = await api("/api/admin/data");
  const k = await api("/api/produk");
  if (!d.ok || !k.ok) { $("#hasil").textContent = d.pesan || k.pesan; return; }
  for (const [id, p] of Object.entries(k.produk)) {
    baris[id] ||= buatBaris(id);
    for (const [nama, i] of Object.entries(baris[id])) {
      if (document.activeElement !== i && !berubah(i)) setel(i, String(p[nama]));
    }
  }
  const aktif = d.pesanan.filter((p) => p.status !== "Dibatalkan");
  $("#jml").textContent = aktif.length;
  $("#pasang").textContent = aktif.reduce((t, p) => t + p.jumlah, 0);
  $("#omzet").textContent = rupiah(aktif.reduce((t, p) => t + p.total, 0));
  if (!document.activeElement.matches("select")) {
    isiTabel($("#pesanan"), [...d.pesanan].reverse().map((p) =>
      [p.nomor, p.pemesan || p.nama, p.nama, p.nama_produk || k.produk[p.produk].nama, p.jumlah, rupiah(p.total), pilihStatus(p)]), "Belum ada pesanan.");
  }
  const u = await api("/api/promo");
  $("#udp").textContent = `${u.diterima} / ${u.hilang}`;
}

const dialog = $("#dialog-tambah");
$("#buka-tambah").onclick = () => {
  $("#form-tambah").reset();
  $("#galat-tambah").textContent = "";
  dialog.showModal();
};
$("#batal-tambah").onclick = () => dialog.close();
$("#form-tambah").onsubmit = async (e) => {
  e.preventDefault();
  const f = e.target, tombol = f.querySelector(".tombol");
  tombol.disabled = true;  // cegah klik ganda
  try {
    const d = await api("/api/admin/tambah", {
      nama: f.elements.nama.value, kategori: f.kategori.value,
      harga: Number(f.harga.value), stok: Number(f.stok.value), warna: f.warna.value,
    });
    if (d.ok) {
      dialog.close();
      $("#hasil").textContent = d.pesan;
      await muat();
    } else $("#galat-tambah").textContent = d.pesan;
  } catch {
    $("#galat-tambah").textContent = "Gagal menghubungi server.";
  }
  tombol.disabled = false;
};

muat();
setInterval(muat, 4000);

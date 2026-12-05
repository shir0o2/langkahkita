const sepatu = (warna, variasi = 0) => `<svg viewBox="0 0 360 210" role="img" aria-label="Ilustrasi sepatu">
  <defs><linearGradient id="gradasi-${variasi}" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#fff" stop-opacity=".25"/><stop offset="1" stop-color="#071c24" stop-opacity=".27"/></linearGradient></defs>
  <ellipse cx="179" cy="171" rx="142" ry="13" fill="#162226" opacity=".13"/>
  <g transform="rotate(-9 180 110)">
    <path d="M36 117c22-4 42-18 58-41l35-48c8-11 21-13 32-5l65 51c20 16 47 25 77 27l29 2c12 1 21 10 23 22l2 11H33c-14 0-21-8-18-17 1-2 8-2 21-2Z" fill="${warna}"/>
    <path d="m128 31 30-9c9-3 16 0 22 6l57 46-35 32-66-50c-10-8-14-15-8-25Z" fill="url(#gradasi-${variasi})"/>
    <path d="M35 130c51 8 108 10 171 7 52-2 100-10 140-7 10 1 15 6 16 13 1 8-6 14-18 15-93 8-205 8-314 0-12-1-18-6-18-13 0-9 8-16 23-15Z" fill="#faf9f4"/>
    <path d="M49 152c89 9 207 9 294 0" fill="none" stroke="#d2d3cc" stroke-width="4" stroke-linecap="round"/>
    <path d="m147 36 53 45m-69-31 53 48m-68-31 53 47" fill="none" stroke="#fff" stroke-opacity=".82" stroke-width="5" stroke-linecap="round"/>
    <path d="m197 49 22-24" fill="none" stroke="#fff" stroke-opacity=".55" stroke-width="7" stroke-linecap="round"/>
  </g>
</svg>`;

let produk = {};
let versi = "";
let filterAktif = "Semua";

async function muatRiwayat() {
  const d = await api("/api/pesanan-saya");
  if (!d.ok) return;
  isiTabel($("#baris"), [...d.pesanan].reverse().map((p) =>
    [p.nomor, p.pemesan || p.nama, p.nama_produk || produk[p.produk]?.nama, p.jumlah, rupiah(p.total), p.status]), "Belum ada pesanan. Pesanan barumu akan muncul di sini.");
}

function tampilkanFilter() {
  const kategori = ["Semua", ...new Set(Object.values(produk).map((p) => p.kategori))];
  const area = $("#filter-koleksi");
  area.replaceChildren();
  for (const label of kategori) {
    const tombol = document.createElement("button");
    tombol.type = "button";
    tombol.className = "filter-chip";
    tombol.textContent = label;
    tombol.setAttribute("aria-pressed", String(label === filterAktif));
    tombol.onclick = () => {
      filterAktif = label;
      tampilkanFilter();
      gambarProduk();
    };
    area.append(tombol);
  }
}

function gambarProduk() {
  const daftar = $("#daftar");
  daftar.replaceChildren();
  const pilihan = $("#produk-pilihan").value;
  $("#produk-pilihan").replaceChildren();
  const items = Object.entries(produk).filter(([, p]) => filterAktif === "Semua" || p.kategori === filterAktif);
  if (!items.length) {
    const kosong = document.createElement("p");
    kosong.className = "empty-products";
    kosong.textContent = "Koleksi untuk kategori ini akan segera hadir.";
    daftar.append(kosong);
  }
  items.forEach(([id, p], index) => {
    const kartu = document.createElement("article");
    kartu.className = "product-card";
    const warna = /^#[\da-f]{6}$/i.test(p.warna) ? p.warna : "#c7dce0";
    const art = document.createElement("div");
    art.className = `product-art art-tone-${index % 4}`;
    art.style.setProperty("--shoe-color", warna);
    art.innerHTML = `<span class="product-art-index">LK / ${String(index + 1).padStart(2, "0")}</span>${sepatu(warna, index)}<span class="art-caption">LANGKAHKITA / 2026</span>`;
    const info = document.createElement("div");
    info.className = "product-info";
    const top = document.createElement("div");
    top.className = "product-title-row";
    const identity = document.createElement("div");
    const category = document.createElement("p");
    category.className = "product-category";
    category.textContent = p.kategori;
    const title = document.createElement("h3");
    title.textContent = p.nama;
    identity.append(category, title);
    const price = document.createElement("span");
    price.className = "product-price";
    price.textContent = rupiah(p.harga);
    top.append(identity, price);
    const foot = document.createElement("div");
    foot.className = "product-foot";
    const stock = document.createElement("span");
    stock.className = `stock-note${p.stok ? "" : " stock-empty"}`;
    const stockDot = document.createElement("i");
    stockDot.setAttribute("aria-hidden", "true");
    stock.append(stockDot, document.createTextNode(p.stok ? `SISA ${p.stok} PASANG` : "STOK HABIS"));
    const tombol = document.createElement("button");
    tombol.type = "button";
    tombol.className = "product-choose";
    tombol.textContent = p.stok ? "Pilih sepatu" : "Tidak tersedia";
    tombol.disabled = !p.stok;
    tombol.setAttribute("aria-label", `${p.stok ? "Pilih" : "Stok habis"} ${p.nama}`);
    tombol.onclick = () => {
      $("#produk-pilihan").value = id;
      $("#pesan").scrollIntoView({ behavior: "smooth" });
    };
    foot.append(stock, tombol);
    info.append(top, foot);
    kartu.append(art, info);
    daftar.append(kartu);
  });
  for (const [id, p] of Object.entries(produk)) {
    const option = new Option(`${p.nama} — ${rupiah(p.harga)}${p.stok ? "" : " (Habis)"}`, id);
    option.disabled = !p.stok;
    $("#produk-pilihan").add(option);
  }
  if (pilihan && produk[pilihan]?.stok) $("#produk-pilihan").value = pilihan;
}

async function muatProduk() {
  try {
    const d = await api("/api/produk");
    if (!d.ok) throw new Error(d.pesan);
    const teks = JSON.stringify(d.produk);
    if (teks === versi) return;
    versi = teks;
    produk = d.produk;
    if (!Object.values(produk).some((p) => p.kategori === filterAktif)) filterAktif = "Semua";
    tampilkanFilter();
    gambarProduk();
  } catch {
    versi = "";
    $("#daftar").textContent = "Koleksi belum dapat dimuat. Pastikan server toko berjalan.";
  }
}

$("#form").onsubmit = async (e) => {
  e.preventDefault();
  const f = e.target, tombol = f.querySelector("button"), awal = tombol.innerHTML;
  tombol.disabled = true;
  tombol.textContent = "MENGIRIM...";
  $("#hasil").textContent = "Pesananmu sedang dikirim...";
  try {
    const d = await api("/api/pesan", { pemesan: f.pemesan.value.trim(), produk: f.produk.value, jumlah: Number(f.jumlah.value) });
    $("#hasil").textContent = d.ok ? `${d.pesan} Nomor pesanan: ${d.nomor}` : d.pesan;
    $("#hasil").className = d.ok ? "message-success" : "message-error";
    if (d.ok) f.pemesan.value = namaSaya;
    await Promise.all([muatRiwayat(), muatProduk()]);
  } catch {
    $("#hasil").textContent = "Server toko belum dapat dihubungi. Coba kembali sebentar lagi.";
    $("#hasil").className = "message-error";
  }
  tombol.disabled = false;
  tombol.innerHTML = awal;
};

async function cekPromo() {
  try {
    const d = await api("/api/promo");
    $("#promo").textContent = d.aktif ? `#${d.seq} / ${d.teks}` : "Langkah baru, cerita baru — lihat koleksi terbaru";
    $("#diterima").textContent = d.diterima;
    $("#hilang").textContent = d.hilang;
  } catch {
    $("#promo").textContent = "Langkah baru, cerita baru — lihat koleksi terbaru";
  }
}

muatProduk().then(muatRiwayat);
cekPromo();
setInterval(muatProduk, 4000);
setInterval(cekPromo, 2000);
setInterval(() => muatRiwayat().catch(() => {}), 5000);

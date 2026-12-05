"""Node 2: server pesanan lewat TCP dengan penyimpanan SQLite."""
import json
import re
import socketserver
import threading
import uuid
from pathlib import Path

from database import koneksi, siapkan
from produk import PRODUK

ALAMAT = ("127.0.0.1", 5000)
FILE_DATA = Path(__file__).with_name("data_toko.json")
STATUS = ["Diproses", "Dikirim", "Selesai", "Dibatalkan"]
kunci = threading.Lock()


def siapkan_data():
    """Buat katalog awal atau migrasikan file JSON lama ke SQLite sekali saja."""
    siapkan()
    with koneksi() as db:
        if db.execute("SELECT 1 FROM produk LIMIT 1").fetchone():
            return
        lama = {}
        if FILE_DATA.exists():
            try:
                lama = json.loads(FILE_DATA.read_text())
            except (OSError, ValueError):
                lama = {}
        if not isinstance(lama, dict):
            lama = {}
        sumber = lama.get("produk")
        if not isinstance(sumber, dict) or not sumber:
            sumber = PRODUK
        stok_lama = lama.get("stok", {})
        if not isinstance(stok_lama, dict):
            stok_lama = {}
        produk = {}
        for pid, p in sumber.items():
            dasar = PRODUK.get(pid, p)
            produk[pid] = {
                "nama": p.get("nama", dasar["nama"]),
                "kategori": p.get("kategori", dasar.get("kategori", "Kasual")),
                "harga": p.get("harga", dasar["harga"]),
                "stok": stok_lama.get(pid, p.get("stok", dasar.get("stok", 0))),
                "warna": p.get("warna", dasar.get("warna", "#30343b")),
            }
        db.executemany(
            "INSERT INTO produk(id, nama, kategori, harga, stok, warna) VALUES (?, ?, ?, ?, ?, ?)",
            [(pid, p["nama"], p["kategori"], p["harga"], p["stok"], p["warna"])
             for pid, p in produk.items()],
        )
        pesanan = lama.get("pesanan", [])
        if not isinstance(pesanan, list):
            pesanan = []
        db.executemany("""
            INSERT OR IGNORE INTO pesanan
            (nomor, username, nama, pemesan, produk, nama_produk, jumlah, total, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [(
            p["nomor"], p.get("username", "ler"), p.get("nama", "ler"), p.get("pemesan", p.get("nama", "ler")),
            p["produk"], p.get("nama_produk", produk.get(p["produk"], {}).get("nama", "Produk")),
            p["jumlah"], p["total"], p.get("status", "Diproses"),
        ) for p in pesanan])


siapkan_data()


def muat():
    with koneksi() as db:
        produk = {}
        stok = {}
        for p in db.execute("SELECT id, nama, kategori, harga, stok, warna FROM produk ORDER BY rowid"):
            produk[p["id"]] = {k: p[k] for k in ("nama", "kategori", "harga", "warna")}
            stok[p["id"]] = p["stok"]
        pesanan = [dict(p) for p in db.execute(
            "SELECT nomor, username, nama, pemesan, produk, nama_produk, jumlah, total, status FROM pesanan ORDER BY rowid"
        )]
    return {"produk": produk, "stok": stok, "pesanan": pesanan}


def daftar_produk(data):
    return {k: {**p, "stok": data["stok"][k]} for k, p in data["produk"].items()}


def simpan(data):
    with koneksi() as db:
        db.execute("DELETE FROM produk")
        db.execute("DELETE FROM pesanan")
        db.executemany(
            "INSERT INTO produk(id, nama, kategori, harga, stok, warna) VALUES (?, ?, ?, ?, ?, ?)",
            [(pid, p["nama"], p["kategori"], p["harga"], data["stok"][pid], p["warna"])
             for pid, p in data["produk"].items()],
        )
        db.executemany("""
            INSERT INTO pesanan
            (nomor, username, nama, pemesan, produk, nama_produk, jumlah, total, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [(
            p["nomor"], p["username"], p["nama"], p["pemesan"], p["produk"], p["nama_produk"],
            p["jumlah"], p["total"], p["status"],
        ) for p in data["pesanan"]])


def gagal(pesan):
    return {"ok": False, "pesan": pesan}


def buat_pesanan(data, m):
    pid, jumlah = m.get("produk"), m.get("jumlah")
    pemesan = " ".join(str(m.get("pemesan", "")).split())
    if not 1 <= len(pemesan) <= 60:
        return gagal("Nama pemesan wajib diisi (maksimal 60 karakter).")
    if pid not in data["produk"] or type(jumlah) is not int or jumlah < 1:
        return gagal("Data pesanan tidak valid.")
    if jumlah > data["stok"][pid]:
        return gagal(f"Stok tidak cukup. Sisa {data['stok'][pid]} pasang.")
    data["stok"][pid] -= jumlah
    nomor = uuid.uuid4().hex[:8].upper()
    data["pesanan"].append({"nomor": nomor, "username": m["username"], "nama": m["nama"], "pemesan": pemesan,
                            "produk": pid, "nama_produk": data["produk"][pid]["nama"],
                            "jumlah": jumlah, "total": jumlah * data["produk"][pid]["harga"], "status": "Diproses"})
    simpan(data)
    return {"ok": True, "nomor": nomor, "pesan": "Pesanan tersimpan."}


def ubah_status(data, m):
    p = next((x for x in data["pesanan"] if x["nomor"] == m.get("nomor")), None)
    status = m.get("status")
    if not p or status not in STATUS:
        return gagal("Pesanan atau status tidak dikenal.")
    if p["status"] == "Dibatalkan":
        return gagal("Pesanan yang dibatalkan tidak bisa diubah.")
    if status == "Dibatalkan":
        data["stok"][p["produk"]] += p["jumlah"]  # stok dikembalikan
    p["status"] = status
    simpan(data)
    return {"ok": True, "pesan": f"Status {p['nomor']} menjadi {status}."}


def ubah_produk(data, m):
    """Hanya kolom yang dikirim yang diubah. Semua diperiksa sebelum disimpan."""
    pid = m.get("produk")
    if pid not in data["produk"]:
        return gagal("Produk tidak dikenal.")
    baru = {}
    if m.get("nama") is not None:
        nama = " ".join(str(m["nama"]).split())
        if not 1 <= len(nama) <= 40:
            return gagal("Nama barang harus 1 sampai 40 karakter.")
        if any(k != pid and p["nama"].lower() == nama.lower() for k, p in data["produk"].items()):
            return gagal("Nama barang sudah dipakai produk lain.")
        baru["nama"] = nama
    for kunci_data, label, awal, akhir in (("harga", "Harga", 1000, 100_000_000), ("stok", "Stok", 0, 9999)):
        nilai = m.get(kunci_data)
        if nilai is not None:
            if type(nilai) is not int or not awal <= nilai <= akhir:
                return gagal(f"{label} harus angka bulat {awal} sampai {akhir}.")
            baru[kunci_data] = nilai
    if not baru:
        return gagal("Tidak ada perubahan.")
    if "stok" in baru:
        data["stok"][pid] = baru.pop("stok")
    data["produk"][pid].update(baru)
    simpan(data)
    return {"ok": True, "pesan": f"Produk {data['produk'][pid]['nama']} diperbarui."}


def tambah_produk(data, m):
    if len(data["produk"]) >= 50:
        return gagal("Maksimal 50 produk.")
    nama = " ".join(str(m.get("nama") or "").split())
    kategori = " ".join(str(m.get("kategori") or "").split())
    warna, harga, stok = str(m.get("warna")), m.get("harga"), m.get("stok")
    if not 1 <= len(nama) <= 40:
        return gagal("Nama barang harus 1 sampai 40 karakter.")
    if any(p["nama"].lower() == nama.lower() for p in data["produk"].values()):
        return gagal("Nama barang sudah dipakai produk lain.")
    if not 1 <= len(kategori) <= 20:
        return gagal("Kategori harus 1 sampai 20 karakter.")
    if type(harga) is not int or not 1000 <= harga <= 100_000_000:
        return gagal("Harga harus angka bulat 1000 sampai 100000000.")
    if type(stok) is not int or not 0 <= stok <= 9999:
        return gagal("Stok harus angka bulat 0 sampai 9999.")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", warna):  # warna dipakai di gambar, jadi diperiksa
        return gagal("Warna tidak valid.")
    pid = "p" + uuid.uuid4().hex[:8]
    data["produk"][pid] = {"nama": nama, "harga": harga, "kategori": kategori, "warna": warna}
    data["stok"][pid] = stok
    simpan(data)
    return {"ok": True, "pesan": f"Produk {nama} ditambahkan."}


def proses(m):
    with kunci:
        data = muat()
        aksi = m.get("aksi")
        if aksi == "pesan":
            return buat_pesanan(data, m)
        if aksi == "status":
            return ubah_status(data, m)
        if aksi == "ubah_produk":
            return ubah_produk(data, m)
        if aksi == "tambah_produk":
            return tambah_produk(data, m)
        if aksi == "produk":
            return {"ok": True, "produk": daftar_produk(data)}
        if aksi == "lihat":  # username kosong berarti semua pesanan (admin)
            u = m.get("username")
            daftar = [p for p in data["pesanan"] if u is None or p["username"] == u]
            return {"ok": True, "pesanan": daftar}
        return gagal("Aksi tidak dikenal.")


class Penangan(socketserver.StreamRequestHandler):
    def handle(self):
        # TCP adalah aliran byte, jadi setiap pesan diakhiri baris baru.
        try:
            balasan = proses(json.loads(self.rfile.readline(4096)))
        except (ValueError, AttributeError):
            balasan = {"ok": False, "pesan": "Format pesan salah."}
        print("[TCP]", self.client_address, "ok" if balasan["ok"] else balasan["pesan"])
        self.wfile.write((json.dumps(balasan) + "\n").encode())


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    with Server(ALAMAT, Penangan) as s:
        print("Server pesanan (TCP) aktif di port 5000")
        s.serve_forever()

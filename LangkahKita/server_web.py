"""Node 1: server web. Menyajikan website, meneruskan pesanan (TCP), menerima promo (UDP)."""
import json
import secrets
import socket
import threading
import time
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from akun import daftar, periksa

SESI = {}  # token -> data pengguna (hilang jika server dimatikan)
MASA_SESI = 3600
FOLDER = Path(__file__).with_name("static")
BERKAS = {  # hanya berkas ini yang boleh diakses; peran None = bebas
    "/login": ("login.html", None),
    "/toko": ("index.html", "customer"),
    "/admin": ("admin.html", "admin"),
    "/style.css": ("style.css", None),
    "/login.js": ("login.js", None),
    "/umum.js": ("umum.js", None),
    "/app.js": ("app.js", None),
    "/admin.js": ("admin.js", None),
}
TIPE = {".html": "text/html", ".css": "text/css", ".js": "text/javascript"}
HALAMAN = {"admin": "/admin", "customer": "/toko"}

promo = {"seq": 0, "teks": "", "diterima": 0, "hilang": 0, "waktu": 0}


def dengar_udp():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", 5001))
        while True:
            try:
                d = json.loads(s.recvfrom(2048)[0])
                seq, teks = int(d["seq"]), str(d["teks"])
            except (ValueError, KeyError, TypeError, OSError):
                continue
            if seq < promo["seq"]:  # pemancar dijalankan ulang
                promo.update(seq=0, diterima=0, hilang=0)
            if seq == promo["seq"]:
                continue
            if promo["seq"]:
                promo["hilang"] += seq - promo["seq"] - 1
            promo.update(seq=seq, teks=teks, diterima=promo["diterima"] + 1, waktu=time.time())


def kirim_tcp(pesanan):
    with socket.create_connection(("127.0.0.1", 5000), timeout=3) as s:
        s.sendall((json.dumps(pesanan) + "\n").encode())
        with s.makefile("rb") as f:
            return json.loads(f.readline())


class Web(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def kirim(self, status, tipe, isi, header=()):
        self.send_response(status)
        self.send_header("Content-Type", tipe + "; charset=utf-8")
        self.send_header("Content-Length", str(len(isi)))
        self.send_header("Cache-Control", "no-store")
        for nama, nilai in header:
            self.send_header(nama, nilai)
        self.end_headers()
        self.wfile.write(isi)

    def balas(self, data, status=200, header=()):
        self.kirim(status, "application/json", json.dumps(data).encode(), header)

    def token(self):
        try:
            c = SimpleCookie(self.headers.get("Cookie", ""))
        except CookieError:
            return ""
        return c["sesi"].value if "sesi" in c else ""

    def pengguna(self):
        u = SESI.get(self.token())
        return u if u and u["kedaluwarsa"] > time.time() else None

    def boleh(self, peran):
        """Otorisasi untuk API: 401 jika belum login, 403 jika peran salah."""
        u = self.pengguna()
        if not u:
            self.balas({"ok": False, "pesan": "Silakan login dulu."}, 401)
        elif peran and u["peran"] != peran:
            self.balas({"ok": False, "pesan": "Akses ditolak."}, 403)
        else:
            return u
        return None

    def teruskan(self, pesan):
        try:
            self.balas(kirim_tcp(pesan))
        except (OSError, ValueError):
            self.balas({"ok": False, "pesan": "Server pesanan tidak merespons. Status permintaan belum pasti."}, 503)

    def alihkan(self, ke):
        self.kirim(302, "text/plain", b"", [("Location", ke)])

    def do_GET(self):
        if self.path == "/":
            u = self.pengguna()
            return self.alihkan(HALAMAN[u["peran"]] if u else "/login")
        if self.path in BERKAS:
            nama, peran = BERKAS[self.path]
            u = self.pengguna()
            if peran and (not u or u["peran"] != peran):
                return self.alihkan("/")
            f = FOLDER / nama
            return self.kirim(200, TIPE[f.suffix], f.read_bytes())
        if self.path == "/api/saya":
            u = self.boleh(None)
            return u and self.balas({"nama": u["nama"], "peran": u["peran"]})
        if self.path == "/api/produk":
            return self.boleh(None) and self.teruskan({"aksi": "produk"})
        if self.path == "/api/promo":
            return self.boleh(None) and self.balas({**promo, "aktif": time.time() - promo["waktu"] < 10})
        if self.path == "/api/pesanan-saya":
            u = self.boleh("customer")
            return u and self.teruskan({"aksi": "lihat", "username": u["username"]})
        if self.path == "/api/admin/data":
            return self.boleh("admin") and self.teruskan({"aksi": "lihat"})
        self.balas({"ok": False, "pesan": "Tidak ditemukan."}, 404)

    def do_POST(self):
        if self.headers.get_content_type() != "application/json":
            return self.balas({"ok": False, "pesan": "Permintaan ditolak."}, 400)
        try:
            panjang = int(self.headers.get("Content-Length", 0))
            if not 0 < panjang <= 2048:
                raise ValueError
            m = json.loads(self.rfile.read(panjang))
            if not isinstance(m, dict):
                raise ValueError
        except ValueError:
            return self.balas({"ok": False, "pesan": "Data tidak terbaca."}, 400)

        if self.path == "/api/daftar":
            galat = daftar(str(m.get("username", "")), str(m.get("sandi", "")))
            if galat:
                return self.balas({"ok": False, "pesan": galat}, 400)
            m["peran"] = "customer"  # pendaftaran hanya untuk customer, lalu langsung masuk
        if self.path in ("/api/login", "/api/daftar"):
            u = periksa(str(m.get("username", "")), str(m.get("sandi", "")), m.get("peran"))
            if not u:
                return self.balas({"ok": False, "pesan": "Username, kata sandi, atau peran salah."}, 401)
            token = secrets.token_urlsafe(32)
            SESI[token] = {**u, "kedaluwarsa": time.time() + MASA_SESI}
            cookie = f"sesi={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age={MASA_SESI}"
            return self.balas({"ok": True, "ke": HALAMAN[u["peran"]]}, header=[("Set-Cookie", cookie)])
        if self.path == "/api/logout":
            SESI.pop(self.token(), None)
            return self.balas({"ok": True}, header=[("Set-Cookie", "sesi=; Path=/; Max-Age=0")])
        if self.path == "/api/pesan":
            u = self.boleh("customer")
            return u and self.teruskan({"aksi": "pesan", "username": u["username"], "nama": u["nama"],
                                        "pemesan": str(m.get("pemesan") or ""), "produk": str(m.get("produk")), "jumlah": m.get("jumlah")})
        if self.path == "/api/admin/status":
            return self.boleh("admin") and self.teruskan(
                {"aksi": "status", "nomor": m.get("nomor"), "status": m.get("status")})
        if self.path == "/api/admin/tambah":
            return self.boleh("admin") and self.teruskan(
                {"aksi": "tambah_produk", **{k: m.get(k) for k in ("nama", "kategori", "harga", "stok", "warna")}})
        if self.path == "/api/admin/produk":
            return self.boleh("admin") and self.teruskan(
                {"aksi": "ubah_produk", "produk": str(m.get("produk")), "nama": m.get("nama"),
                 "harga": m.get("harga"), "stok": m.get("stok")})
        self.balas({"ok": False, "pesan": "Tidak ditemukan."}, 404)


if __name__ == "__main__":
    threading.Thread(target=dengar_udp, daemon=True).start()
    with ThreadingHTTPServer(("127.0.0.1", 8000), Web) as s:
        print("Website aktif: http://127.0.0.1:8000")
        s.serve_forever()

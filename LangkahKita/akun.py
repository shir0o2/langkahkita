"""Akun. Kata sandi disimpan sebagai hash bersalt, bukan teks asli."""
import hashlib
import hmac
import os
import re
import sqlite3
import threading
from pathlib import Path

from database import koneksi, siapkan

FILE_AKUN_LAMA = Path(__file__).with_name("data_akun.json")
kunci = threading.Lock()


def _hash(sandi, salt):
    return hashlib.pbkdf2_hmac("sha256", sandi.encode(), salt, 200_000)


def _akun(nama, peran, sandi):
    salt = os.urandom(16)
    return {"nama": nama, "peran": peran, "salt": salt.hex(), "hash": _hash(sandi, salt).hex()}


def siapkan_akun():
    """Pastikan akun demo tersedia dan impor pendaftaran lama sekali saja."""
    siapkan()
    awal = {
        "admin": _akun("Admin Toko", "admin", "admin123"),
        "ler": _akun("ler", "customer", "ler123"),
    }
    if FILE_AKUN_LAMA.exists():
        try:
            import json
            lama = json.loads(FILE_AKUN_LAMA.read_text())
            if isinstance(lama, dict):
                awal.update(lama)
        except (OSError, ValueError):
            pass
    with koneksi() as db:
        db.executemany(
            "INSERT OR IGNORE INTO akun(username, nama, peran, salt, hash) VALUES (?, ?, ?, ?, ?)",
            [(u.lower(), a["nama"], a["peran"], a["salt"], a["hash"]) for u, a in awal.items()],
        )


siapkan_akun()


def periksa(nama, sandi, peran):
    username = " ".join(nama.split()).lower()  # huruf besar/kecil dianggap sama
    with koneksi() as db:
        a = db.execute("SELECT nama, peran, salt, hash FROM akun WHERE username = ?", (username,)).fetchone()
    if a and a["peran"] == peran and hmac.compare_digest(a["hash"], _hash(sandi, bytes.fromhex(a["salt"])).hex()):
        return {"username": username, "nama": a["nama"], "peran": peran}
    return None


def daftar(nama, sandi):
    """Membuat akun customer. Mengembalikan pesan galat, atau None jika berhasil."""
    nama = " ".join(nama.split())
    if not re.fullmatch(r"[A-Za-z0-9 .'_-]{2,30}", nama):
        return "Nama 2-30 karakter: huruf, angka, spasi, titik, atau tanda hubung."
    if len(sandi) < 6:
        return "Kata sandi minimal 6 karakter."
    with kunci:
        a = _akun(nama, "customer", sandi)
        try:
            with koneksi() as db:
                db.execute("INSERT INTO akun(username, nama, peran, salt, hash) VALUES (?, ?, ?, ?, ?)",
                           (nama.lower(), a["nama"], a["peran"], a["salt"], a["hash"]))
        except sqlite3.IntegrityError:
            return "Nama itu sudah terdaftar."
    return None

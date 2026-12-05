"""Koneksi dan skema database SQLite untuk LangkahKita."""
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path

FILE_DATABASE = Path(__file__).with_name("data_toko.sqlite3")
_KUNCI_SKEMA = threading.Lock()


@contextmanager
def koneksi():
    db = sqlite3.connect(FILE_DATABASE, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA busy_timeout = 10000")
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def siapkan():
    """Buat tabel jika database baru atau pertama kali dijalankan."""
    with _KUNCI_SKEMA, koneksi() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS akun (
                username TEXT PRIMARY KEY COLLATE NOCASE,
                nama TEXT NOT NULL,
                peran TEXT NOT NULL CHECK (peran IN ('admin', 'customer')),
                salt TEXT NOT NULL,
                hash TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS produk (
                id TEXT PRIMARY KEY,
                nama TEXT NOT NULL UNIQUE COLLATE NOCASE,
                kategori TEXT NOT NULL,
                harga INTEGER NOT NULL CHECK (harga >= 0),
                stok INTEGER NOT NULL CHECK (stok >= 0),
                warna TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS pesanan (
                nomor TEXT PRIMARY KEY,
                username TEXT NOT NULL,
                nama TEXT NOT NULL,
                pemesan TEXT NOT NULL,
                produk TEXT NOT NULL,
                nama_produk TEXT NOT NULL,
                jumlah INTEGER NOT NULL CHECK (jumlah > 0),
                total INTEGER NOT NULL CHECK (total >= 0),
                status TEXT NOT NULL,
                dibuat_pada TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE INDEX IF NOT EXISTS idx_pesanan_username ON pesanan(username);
            CREATE INDEX IF NOT EXISTS idx_pesanan_dibuat ON pesanan(dibuat_pada);
        """)

"""Node 3: pemancar info promo lewat UDP. Tidak menunggu konfirmasi."""
import itertools
import json
import random
import socket
import time

from produk import PRODUK

TUJUAN = ("127.0.0.1", 5001)
PELUANG_HILANG = 0.2  # simulasi packet loss 20%

def ambil_produk():
    """Meminta nama produk terbaru ke server pesanan lewat TCP."""
    try:
        with socket.create_connection(("127.0.0.1", 5000), timeout=2) as t:
            t.sendall(b'{"aksi": "produk"}\n')
            with t.makefile("rb") as f:
                return json.loads(f.readline())["produk"]
    except (OSError, ValueError, KeyError):
        return PRODUK  # server pesanan mati: pakai data awal


if __name__ == "__main__":
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        print("Pemancar promo (UDP) mengirim ke port 5001")
        for seq in itertools.count(1):
            p = random.choice(list(ambil_produk().values()))
            teks = random.choice([
                f"{p['nama']} sedang banyak dilihat",
                f"Promo hari ini: gratis kaus kaki untuk {p['nama']}",
                f"Koleksi {p['kategori']} sudah tersedia",
            ])
            if random.random() < PELUANG_HILANG:
                print("[UDP] datagram", seq, "hilang (simulasi)")
            else:
                s.sendto(json.dumps({"seq": seq, "teks": teks}).encode(), TUJUAN)
            time.sleep(3)

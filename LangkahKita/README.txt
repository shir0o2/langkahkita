TOKO SEPATU LANGKAHKITA (konsep TCP, UDP, dan SQLite)

Kebutuhan: Python 3.8 atau lebih baru. Tidak perlu install library.

CARA MENJALANKAN
1. Ekstrak file zip.
2. Buka terminal di folder ini.
3. Windows: python jalankan.py     Mac/Linux: python3 jalankan.py
4. Buka http://127.0.0.1:8000
Berhenti: Ctrl+C

Jangan membuka index.html langsung; produk dan pesanan butuh server.

AKUN DEMO
Admin    : admin / admin123
Customer : ler / ler123
Customer lain: klik "Daftar" di halaman login. Nama yang didaftarkan
menjadi nama akun dan otomatis mengisi nama pemesan. Akun baru tersimpan
di database SQLite.

HALAMAN
/login  pilih Customer atau Admin
/toko   khusus customer: belanja dan riwayat pesanan sendiri
/admin  khusus admin: ringkasan, status pesanan, tambah produk, edit nama barang, harga, dan stok

STRUKTUR
server_web.py      Node 1: website (port 8000), login, otorisasi, penerima UDP (port 5001)
server_pesanan.py  Node 2: pesanan dan stok lewat TCP (port 5000), disimpan ke SQLite
server_promo.py    Node 3: pengirim promo UDP
akun.py            akun demo dan customer (hash kata sandi di SQLite)
produk.py          data awal produk
database.py        skema, koneksi, dan lokasi database SQLite
static/            tampilan website
data_toko.sqlite3  database akun, produk, stok, dan pesanan; dibuat otomatis

Jika data_toko.json atau data_akun.json dari versi lama ditemukan, isinya diimpor
satu kali saat database SQLite dibuat. File lama tidak dihapus.

ALUR
Pesanan : Browser --HTTP--> Node 1 --TCP--> Node 2 --balasan--> Node 1
Promo   : Node 3 --UDP--> Node 1 <--HTTP (tiap 2 detik)-- Browser

SKENARIO UJI
0. Isi nama pemesan saat memesan; nama itu tampil di kolom "Atas nama" milik admin.
1. Login admin dengan pilihan Customer: ditolak.
2. Login customer lalu buka /admin: dialihkan kembali ke /toko.
3. Customer memesan, admin mengubah statusnya, customer melihat status baru.
4. Matikan server_pesanan.py lalu pesan: muncul pesan gagal.
5. Matikan server_promo.py: promo berhenti, toko tetap bisa dipakai.
Untuk mencoba admin dan customer bersamaan, pakai dua browser berbeda
atau satu jendela biasa dan satu jendela samaran.

BATASAN
Simulasi di satu komputer (127.0.0.1), tanpa HTTPS dan pembayaran.
Sesi login hilang saat server dimatikan. Database SQLite ada di folder proyek.

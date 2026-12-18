# Analisa Saham IHSG (alat belajar)

**Bukan nasihat investasi.** Alat belajar pribadi: laporan harian seluruh saham BEI
dengan skor teknikal, fundamental per industri, siklus 15 tahun, skenario harga dan
ringkasan per emiten. Data: Yahoo Finance (bisa terlambat/salah; cocokkan dengan idx.co.id).

- Jalan otomatis Senin-Jumat 16:30 WIB lewat GitHub Actions (`.github/workflows/harian.yml`).
  Jalankan manual: tab **Actions** -> *Analisa Saham Harian* -> **Run workflow**
  (isian `kode` untuk saham tambahan, mis. `BBRI,TLKM`).
- Hasil terbit di GitHub Pages repo ini (beranda = daftar laporan terbaru).
- Lokal: `python laporan_ihsg.py --tahun 15 [--kode BBRI,TLKM]` (Python 3.11+, tanpa paket tambahan).
- Kepemilikan anak usaha: `anak_usaha.csv` (isi sendiri). Saham pantauan: `pantauan.txt`.

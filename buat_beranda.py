"""Beranda hasil/index.html: tautan ke laporan, panduan, skenario dan ringkasan
terbaru (dipakai di laptop maupun GitHub Pages)."""
import glob
import os

FOLDER = os.path.dirname(os.path.abspath(__file__))
HASIL = os.path.join(FOLDER, "hasil")


def terbaru(pola):
    xs = sorted(glob.glob(os.path.join(HASIL, pola)))
    return os.path.basename(xs[-1]) if xs else None


def main():
    os.makedirs(HASIL, exist_ok=True)
    try:
        import ringkasan as RK
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "petunjuk_isi.html"), encoding="utf-8") as f:
            isi = f.read()
        with open(os.path.join(HASIL, "petunjuk.html"), "w", encoding="utf-8") as f:
            f.write(RK.halaman("Petunjuk cara pakai", isi))
    except Exception as ex:
        print("Petunjuk gagal dibuat:", ex)
    item = [("Petunjuk cara pakai (baca dulu)", "petunjuk.html" if os.path.exists(os.path.join(HASIL, "petunjuk.html")) else None),
            ("Ringkasan semua saham (cari kode, kelompok, karakter)", "emiten/index.html"
             if os.path.exists(os.path.join(HASIL, "emiten", "index.html")) else None),
            ("Indeks Takut–Serakah BEI (suasana pasar)", "takut_serakah.html"
             if os.path.exists(os.path.join(HASIL, "takut_serakah.html")) else None),
            ("Peringkat dividen (filter dividen tertinggi, uji mundur)", "dividen.html"
             if os.path.exists(os.path.join(HASIL, "dividen.html")) else None),
            ("Ringkasan pantauan + kandidat", terbaru("ringkasan_*.html")),
            ("Laporan harian seluruh IHSG", terbaru("laporan_*.html")),
            ("Skenario arah harga + rapor ketepatan", terbaru("skenario_*.html")),
            ("Uji mundur: potensi harga, fundamental, risk & reward", "uji_backtest.html"
             if os.path.exists(os.path.join(HASIL, "uji_backtest.html")) else None),
            ("Panduan investasi (sejarah 15 tahun)", terbaru("panduan_*.html"))]
    li = "".join(f'<li><a href="{u}">{n}</a> <small>{u}</small></li>' for n, u in item if u)
    with open(os.path.join(HASIL, "index.html"), "w", encoding="utf-8") as f:
        f.write('<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1"><title>Analisa Saham IHSG</title>'
                '<style>body{margin:0;background:#0d1117;color:#e6edf3;font:16px/1.6 system-ui,sans-serif}'
                'main{max-width:640px;margin:auto;padding:16px}a{color:#58a6ff}small{color:#8b949e;display:block}'
                'li{margin:12px 0}.p{background:#2d2210;border-left:4px solid #d29922;padding:8px 12px;border-radius:6px;font-size:14px}'
                '</style></head><body><main><h1>Analisa Saham IHSG</h1>'
                '<p class="p"><b>Alat belajar, bukan nasihat investasi.</b></p>'
                f'<ul>{li}</ul></main></body></html>')


if __name__ == "__main__":
    main()

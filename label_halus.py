"""Langkah TERAKHIR: ganti nama tampilan label perintah menjadi penilaian (24 Des 2026, uji PROTOKOL_gabungan.txt).
Nama kunci (BELI bertahap / TAHAN / tunggu / JUAL / hindari) TETAP dipakai di data, arsip, dan antar-program supaya rapor yang
sudah dikunci dan filter tidak rusak; hanya teks yang dibaca pengguna yang berubah. Isi <script> tidak disentuh (JS memakai NM)."""
import glob, os, re
from multiprocessing.dummy import Pool
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hasil")
NAMA = {"BELI bertahap": "Bisnis kuat", "TAHAN / tunggu": "Bisnis biasa", "JUAL / hindari": "Risiko tinggi"}
GANTI = [("BELI / TAHAN / JUAL", "Bisnis kuat / biasa / risiko tinggi"), ("BELI/TAHAN/JUAL", "bisnis kuat/biasa/risiko tinggi"), ("BELI bertahap / TAHAN / JUAL-hindari", "Bisnis kuat / biasa / risiko tinggi"),
         *NAMA.items(), ("JUAL/hindari", "Risiko tinggi"), ("JUAL-hindari", "Risiko tinggi"), ("BELI/JUAL", "bisnis kuat/risiko tinggi")]
PISAH = re.compile(r"(<script\b.*?</script>)", re.S | re.I); OPSI = re.compile(r"<option>(BELI bertahap|TAHAN / tunggu|JUAL / hindari)</option>")


def halus(h):
    b = PISAH.split(h)
    for i in range(0, len(b), 2):
        x = OPSI.sub(lambda m: f'<option value="{{{list(NAMA).index(m[1])}}}">{NAMA[m[1]]}</option>', b[i])
        x = x.replace('value="BELI bertahap"', 'value="{0}"').replace('value="TAHAN / tunggu"', 'value="{1}"').replace('value="JUAL / hindari"', 'value="{2}"')
        for a, z in GANTI:
            x = x.replace(a, z)
        for j, k in enumerate(NAMA):
            x = x.replace(f'value="{{{j}}}"', f'value="{k}"')
        b[i] = x
    return "".join(b)


def satu(p):
    with open(p, encoding="utf-8", newline="") as f:
        h = f.read()
    z = halus(h)
    if z != h:
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(z)
    return z != h


if __name__ == "__main__":
    with Pool(4) as pl:
        n = sum(pl.map(satu, glob.glob(os.path.join(H, "*.html")) + glob.glob(os.path.join(H, "emiten", "*.html"))))
    print(f"Label diperhalus di {n} halaman.")

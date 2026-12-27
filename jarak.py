"""Kotak "Jarak ke puncak" di kartu (pengguna 27 Des 2026: "Ya, tambahkan"). FREKUENSI SEJARAH, bukan ramalan dan bukan tanda beli. Dasar: PROTOKOL_dasarpuncak.txt, alat_uji/uji_jarakpuncak.py.

Puncak = tutup tertinggi 750 hari bursa terakhir (atau seluruh riwayat bila 256-749 hari). TABEL = angka tetap Indonesia 2003-2026 menurut golongan turunnya.
Dipanggil naik_turun.py paling akhir; `python jarak.py` memasang ulang di kartu yang sudah ada (pratinjau lokal).
"""
import glob, json, os, re
from datetime import date, timedelta
FOLDER = os.path.dirname(os.path.abspath(__file__)); HASIL = os.path.join(FOLDER, "hasil")
BATAS = (.10, .25, .40, .55, .70, .80, 9)
NAMA = ("kurang dari 10%", "10–25%", "25–40%", "40–55%", "55–70%", "70–80%", "80% atau lebih")
TABEL = (None, (47, 65, 46, 40, 60), (23, 43, 41, 43, 43), (14, 27, 40, 47, 23), (7, 18, 39, 50, 14), (4, 14, 35, 56, 6), (1, 5, 27, 61, 4))    # kembali 1 th, kembali 3 th, untung 3 th, turun lagi (tengah), kembali 3 th di BEI resmi
rp = lambda x: f"Rp{x:,.0f}".replace(",", ".")


def hitung(cache):
    """{kode: (tutup, puncak, tanggal puncak, porsi turun, riwayat penuh?)}"""
    O = {}; akhir = [x["t"] for x in json.load(open(os.path.join(cache, "IHSG_15th.json"))) if x.get("c")][-1]; segar = (date.fromisoformat(akhir) - timedelta(days=7)).isoformat()
    for p in glob.glob(os.path.join(cache, "*_15th.json")):
        k = os.path.basename(p)[:-10]
        if k == "IHSG": continue
        b = [(x["t"], x["c"]) for x in json.load(open(p)) if x.get("c")]; penuh = len(b) >= 750; b = b[-750:]
        if len(b) < 256 or b[-1][0] < segar: continue
        i = max(range(len(b)), key=lambda j: (b[j][1], j)); j0 = min(i + 1, len(b) - 250)
        if any(not .4 <= b[j][1] / b[j - 1][1] <= 2.5 for j in range(j0, len(b))): continue       # lompatan data
        O[k] = (b[-1][1], b[i][1], b[i][0], 1 - b[-1][1] / b[i][1], penuh)
    return O


def golongan(t): return next(g for g, x in enumerate(BATAS) if t < x)


def kotak(x):
    c, p, tg, t, penuh = x; g = golongan(t); perlu = 100 * (p / c - 1); T = "-".join(reversed(tg.split("-"))); masa = "3 tahun" if penuh else "sejak datanya tersedia"
    kepala = ('<!--JARAK--><div class="kotak" id="jarak"><h3>Jarak ke puncak</h3>'
              + (f'<p>Harga {rp(c)} sama dengan harga tutup tertinggi {masa}.</p>' if t < .0005 else
                 f'<p>Harga {rp(c)}, <b>turun {100 * t:.0f}%</b> dari tertinggi {masa} ({rp(p)}, {T}). Untuk kembali ke sana perlu <b>naik {perlu:.0f}%</b>.</p>'
                 f'<div style="background:#21262d;border-radius:6px;height:10px;margin:10px 0"><div style="background:#58a6ff;border-radius:6px;height:10px;width:{max(2, 100 * c / p):.0f}%"></div></div>'))
    if g == 0: isi = '<p>Saham ini berada di dekat puncaknya, jadi peluang "kembali ke puncak" tidak perlu dihitung.</p>'
    else:
        a = TABEL[g]
        isi = (f'<p>Dari 100 saham ramai yang dulu turun {NAMA[g]}, <b>{a[1]} kembali ke puncaknya dalam 3 tahun</b> ({a[0]} dalam setahun). Sesudah 3 tahun, {a[2]} harganya lebih tinggi daripada saat itu.</p>'
               f'<p>Dalam 3 tahun itu harganya sempat turun lagi, dengan nilai tengah <b>{a[3]}%</b>.</p>')
    return (kepala + isi + '<details><summary>Bandingkan menurut dalamnya turun</summary><div class="gulir"><table><tr><th style="text-align:left">Turun dari puncak</th><th>Kembali 1 tahun</th><th>Kembali 3 tahun</th><th>Untung 3 tahun</th></tr>'
            + "".join(f'<tr{" class=ini" if q == g else ""}><td>{NAMA[q]}</td><td>{a[0]}</td><td>{a[1]}</td><td>{a[2]}</td></tr>' for q, a in enumerate(TABEL) if a) + '</table></div></details>'
            '<p class="redup">Dari 100 catatan, Indonesia 2003–2026, tanpa dividen dan biaya. Saham yang sudah dihapus kurang terwakili, jadi kenyataannya cenderung lebih buruk'
            + (f'; di data resmi BEI 2020–2026 yang kembali dalam 3 tahun {TABEL[g][4]}' if g else '') + '. Ini sejarah, bukan ramalan, dan turun dalam bukan tanda sudah di dasar. Bukan saran. <a href="../pembanding.html#dasarpuncak">Buktinya</a></p></div><!--/JARAK-->')


def pasang(cache):
    O = hitung(cache); n = lewat = 0
    for p in glob.glob(os.path.join(HASIL, "emiten", "*.html")):
        k = os.path.basename(p)[:-5]
        if k == "index": continue
        h = open(p, encoding="utf-8", newline="").read(); b = re.sub(r"<!--JARAK-->.*?<!--/JARAK-->", "", h, flags=re.S)
        j = next((x for x in ("<!--/BENDERA-->", "<!--/JATUH6-->", "<!--TAHAN3-->") if x in b), None)
        if k in O and j: b = b.replace(j, j + kotak(O[k]) if "/" in j else kotak(O[k]) + j, 1); n += 1
        else: lewat += 1
        if b != h:
            with open(p, "w", encoding="utf-8", newline="") as f: f.write(b)
    print(f"Jarak ke puncak: {n} kartu, {lewat} dilewati (riwayat < 256 hari, data melompat, atau kartu tanpa tempat)")


if __name__ == "__main__":
    from aturan_hari_ini import cache_terbaru
    pasang(cache_terbaru())

"""
MAKRO: suku bunga The Fed & BI, kurs USD/IDR, dan komoditas (pengguna 21 Des 2026: pakai sebagai bahan pelajaran dan
perbaikan prediksi). Hasil uji (dikunci 21 Des 2026; aturan ditulis SEBELUM hasil dilihat, data >= 2019 dibuka sekali):

  A. Keadaan IHSG saat Fed/BI naik, tetap, turun: hanya 3-12 masa terpisah per keadaan -> pelajaran, bukan aturan.
  B. 20 uji "komoditas/suku bunga/kurs 3 bulan terakhir -> hasil kelompok saham BERIKUTNYA": 0 lolos.
     Hubungan SERENTAK (3 bulan yang sama) nyata: batu bara 0,46, emas 0,45, tembaga 0,43, minyak 0,42.
  C. Skor makro per saham: IC latih +0,055 (t 1,7; positif semua tahun) -> uji -0,024 (t -0,9). GAGAL.
  D. Menambah makro ke skor potensi: tidak mengubah apa pun (selisih desil 12 bln +16,55% -> +16,55%).
  E. KEPEKAAN sebagai ukuran risiko (kalau faktornya bergerak, apakah saham ikut searah betanya?): hanya minyak
     (arah tepat 56,5%, t 2,6) dan imbal hasil obligasi AS 10 th (55,8%, t 2,1) lolos di kedua periode.
     Kurs 53,1%, emas 52,6%, tembaga 51,7%, minyak kedelai 55,4% (t 1,9) tidak lolos -> tidak ditampilkan di kartu.
     Penjaga tambahan: faktor hanya masuk kartu bila saham yang peka minimal 2x jumlah yang wajar karena kebetulan (4,6%).

  F. "Bunga tinggi membuat bursa sepi" (dugaan pengguna): keramaian BEI (nilai transaksi tiap saham / median 36 bulan
     sebelumnya) vs BI-Rate r -0,67 (<2020 -0,64; >=2020 -0,62) = cocok, serentak. Bunga AS tidak tetap arahnya.
     Hasil IHSG 12 bln sesudah bunga AS >= 4%: +3,2% vs +12,8% (sejak 1990, banyak dari < 2008); S&P 500 dan EEM justru lebih baik.
  G. Bunga RIIL (BI - inflasi, saran pengguna): ukuran ketat/longgar yang benar, tetapi bukan peramal (keramaian r +0,02).
  H. 21 uji lagi: saham dividen (6), konsumsi pokok dan belanja/otomotif (12), selisih BI-AS -> USD/IDR (3): 0 lolos.
     Utang/ekuitas >= 1 vs <= 0,3 (hanya sejak Apr 2023): 12 bln -2,8%, 10% terburuk -3,8%; 10 hari sesudah keputusan BI ~0.
  Jumlah uji ramalan ber-ambang B + H = 41, lolos 0.

Karena itu makro TIDAK dipakai dalam skor, sinyal, atau perkiraan harga. Angka uji di bawah sengaja tetap (tidak dihitung
ulang harian) supaya tidak ikut disetel; mengubah aturan = uji baru dengan data yang belum pernah dilihat.

inflasi.csv (inflasi tahunan, tabel bi.go.id) diisi TANGAN tiap awal bulan. suku_bunga.csv diisi TANGAN setiap The Fed / BI mengubah suku bunga (dan majukan DICEK). BI sebelum April 2016 = BI Rate
lama, tanggalnya belum dicek ke tabel resmi; dikurangi 1,25 agar bersambung (April 2016 ganti instrumen, bukan penurunan).
Keluaran: hasil/makro.html + kotak <!--MAKRO--> di kartu. Alat belajar, bukan nasihat investasi.
"""
import bisect
import csv
import glob
import json
import math
import os
import statistics
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

import ringkasan as RK
import takut_serakah as T
import uji_backtest as U

FOLDER = os.path.dirname(os.path.abspath(__file__))
HASIL = os.path.join(FOLDER, "hasil")
DICEK = date(2026, 12, 21)              # suku_bunga.csv terakhir dicocokkan dengan federalreserve.gov dan bi.go.id
SIMBOL = {"usd": ("IDR=X", "USD/IDR", "Rp"), "ust": ("^TNX", "Obligasi AS 10 tahun", "%"),
          "minyak": ("BZ=F", "Minyak Brent", "US$"), "emas": ("GC=F", "Emas", "US$"),
          "tembaga": ("HG=F", "Tembaga", "US$"), "kedelai": ("ZL=F", "Minyak kedelai (wakil sawit)", "US¢")}
# faktor yang lolos uji E: (nama, langkah contoh, teks langkah, penyusutan = kemiringan nyata / taksiran)
PEKA = {"minyak": ("harga minyak", math.log(1.1), "naik 10%", 0.55),
        "ust": ("imbal hasil obligasi AS 10 tahun", 0.5, "naik 0,5 poin", 0.39)}
KELOMPOK = [("Batu bara", "harga batu bara", 0.46, 3.6), ("Emas", "harga emas", 0.45, 3.6), ("Logam", "harga tembaga", 0.43, 3.5),
            ("Migas", "harga minyak", 0.42, 3.3), ("Sawit", "minyak kedelai", 0.25, 1.9), ("Bank", "imbal hasil obligasi AS", 0.11, 0.8),
            ("Bank", "suku bunga BI", 0.06, 0.4), ("Properti", "suku bunga BI", 0.03, 0.2),
            ("Eksportir", "USD/IDR", -0.12, -0.9), ("Properti", "imbal hasil obligasi AS", -0.17, -1.2)]
KEADAAN = [("The Fed 6 bulan terakhir", "naik", 4, 2.0, 3.3, 3.3), ("", "tetap", 7, 2.8, 5.0, 5.6), ("", "turun", 3, -2.4, -8.8, 7.5),
           ("BI 6 bulan terakhir", "naik", 7, 1.1, 1.6, 4.6), ("", "tetap", 12, 2.1, 4.4, 0.6), ("", "turun", 6, 2.4, 5.0, 11.4),
           ("Dolar thd rupiah 3 bulan", "naik > 3%", 41, 2.7, 6.1, 8.7), ("", "di antaranya", 74, 2.1, 3.3, 1.3), ("", "turun > 1%", 40, 0.4, 3.0, 7.5)]


# tahun, BI-Rate rata-rata (disambung), inflasi, riil, keramaian BEI, IHSG % (dihitung 21 Des 2026; 2026 s.d. November)
TAHUNAN = [(2015, 6.27, 6.80, -0.53, 0.60, -12), (2016, 5.27, 3.56, 1.71, 0.91, 15), (2017, 4.56, 3.76, 0.80, 1.19, 20),
           (2018, 5.04, 3.24, 1.80, 1.13, -3), (2019, 5.62, 3.06, 2.56, 0.95, 2), (2020, 4.25, 2.12, 2.13, 1.25, -5),
           (2021, 3.52, 1.54, 1.98, 1.77, 10), (2022, 4.00, 3.90, 0.10, 1.39, 4), (2023, 5.81, 3.93, 1.89, 0.86, 6),
           (2024, 6.10, 2.39, 3.71, 0.85, -3), (2025, 5.27, 1.80, 3.47, 1.29, 22), (2026, 5.36, 3.28, 2.08, 1.58, -38)]
DAMPAK = [("Dana pindah ke deposito/obligasi, bursa sepi", "Seluruh bursa", "✅ Cocok dengan BI-Rate (korelasi −0,67)"),
          ("Rupiah melemah", "Importir, yang berutang dolar", "❌ Kepekaan per saham terhadap kurs tidak lolos"),
          ("Selisih bunga BI–AS mengecil", "Rupiah", "❌ Tidak meramal kurs 3–12 bulan berikutnya"),
          ("Kredit mahal", "Properti", "❌ Tidak terlihat jelas"),
          ("Margin bunga dan kredit macet", "Bank", "❌ Tidak terlihat jelas"),
          ("Beban bunga naik", "Utang ≥ 1x ekuitas", "🟡 Petunjuk saja (data sejak 2023): 12 bulan 2,8% lebih buruk daripada yang utangnya kecil; 10 hari sesudah keputusan BI hampir tidak berbeda"),
          ("Dividen kalah dari deposito", "Saham dividen tinggi", "❌ Hasilnya tidak berhubungan jelas dengan naik turunnya BI"),
          ("Belanja melambat", "Konsumsi, ritel, otomotif", "❌ Arah tidak tetap antara data lama dan baru"),
          ("Dana asing keluar", "Saham besar", "Belum ada datanya")]


def ang(v, d=2, tanda=False):
    return f"{v:{'+' if tanda else ''},.{d}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def pc(v, d=1):
    return ang(100 * v, d, True) + "%"


# ------------------------------------------------------------------ data
def ambil(cache, k):
    """[(tanggal, harga)] sejak 2010, disimpan di cache hari itu. Titik yang menyimpang > 8% dari tetangganya dibuang (kurs)."""
    p = os.path.join(cache, f"MAKRO_{k}.json")
    if not os.path.exists(p):
        u = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(SIMBOL[k][0])}"
             f"?period1=1262304000&period2={int(time.time())}&interval=1d")
        for coba in range(3):
            try:
                with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40) as f:
                    r = json.load(f)["chart"]["result"][0]
                break
            except Exception:
                if coba == 2:
                    raise
                time.sleep(3)
        g = r["meta"].get("gmtoffset", 0)
        d = [[datetime.fromtimestamp(t + g, timezone.utc).date().isoformat(), c]
             for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c]
        with open(p, "w", encoding="utf-8") as f:
            json.dump(d, f)
    with open(p, encoding="utf-8") as f:
        d = [(date.fromisoformat(a), b) for a, b in json.load(f)]
    if k == "usd":
        d = [x for i, x in enumerate(d) if abs(x[1] / statistics.median(y[1] for y in d[max(0, i - 2):i + 3]) - 1) <= 0.08]
    return d


def suku(bank, sambung=False):
    o = []
    with open(os.path.join(FOLDER, "suku_bunga.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["bank"] == bank:
                t, v = date.fromisoformat(r["tanggal"]), float(r["suku_bunga"])
                o.append((t, v - 1.25 if sambung and bank == "BI" and t < date(2016, 4, 1) else v))
    return o


def inflasi():
    with open(os.path.join(FOLDER, "inflasi.csv"), encoding="utf-8") as f:
        return [(date.fromisoformat(r["bulan"] + "-01"), float(r["inflasi_tahunan"])) for r in csv.DictReader(f)]


def riil():
    """[(bulan, BI disambung - inflasi bulan sebelumnya)]: memakai angka inflasi yang sudah terbit saat itu."""
    bi, inf = suku("BI", True), inflasi()
    return [(b, sebelum(bi, b + timedelta(days=28)) - v0) for (_, v0), (b, _) in zip(inf, inf[1:])]


def sebelum(seri, t):
    """Nilai terakhir SEBELUM tanggal t (pasar AS tutup sesudah BEI)."""
    i = bisect.bisect_left(seri, (t,))
    return seri[i - 1][1] if i else None


def ubahan(k, a, b):
    return b - a if k == "ust" else math.log(b / a)


# ------------------------------------------------------------------ kepekaan
def kepekaan(b, tt, ci, fx):
    """{faktor: (r, beta)} dari 100 minggu terakhir, return 5 hari saham dikurangi IHSG. Sama persis dengan uji E."""
    pos = {x["t"]: i for i, x in enumerate(b)}
    c = [x["c"] for x in b]
    n = len(c)
    if n < 520 or c[-1] <= 50 or sum(1 for q in range(n - 120, n) if c[q] == c[q - 1]) >= 36:
        return None
    rs, ok, j = [], [], len(tt) - 1
    for w in range(100):
        e, s = j - 5 * w, j - 5 * w - 5
        a1, a0 = pos.get(tt[e]), pos.get(tt[s])
        if a1 is None or a0 is None or c[a1] <= 0 or c[a0] <= 0:
            continue
        rs.append(math.log(c[a1] / c[a0]) - math.log(ci[e] / ci[s]))
        ok.append((s, e))
    if len(rs) < 80:
        return None
    o = {}
    mr, sr = statistics.mean(rs), statistics.pstdev(rs)
    for k in PEKA:
        xs = [ubahan(k, fx[k][s], fx[k][e]) for s, e in ok]
        mx, sx = statistics.mean(xs), statistics.pstdev(xs)
        if not sr or not sx:
            continue
        r = statistics.mean((x - mx) * (y - mr) for x, y in zip(xs, rs)) / (sr * sx)
        o[k] = (r, r * sr / sx)
    return o


KEBETULAN = 0.046       # peluang |r| >= 0,2 dari 100 minggu acak tanpa hubungan apa pun


def hitung_peka(peka, k):
    """(jumlah saham peka, jumlah yang wajar muncul karena kebetulan, layak masuk kartu?). Layak = minimal 2x kebetulan."""
    ps = [p[k][0] for p in peka.values() if p and k in p]
    n, kb = sum(1 for r in ps if abs(r) >= 0.2), KEBETULAN * len(ps)
    return n, kb, n >= 2 * kb and n > 0


def dampak(k, beta):
    """Perkiraan selisih thd IHSG untuk langkah contoh, sudah disusutkan sesuai uji."""
    return math.exp(beta * PEKA[k][1] * PEKA[k][3]) - 1


def kotak(pk, layak):
    isi = ""
    if not layak:
        return ""
    for k, (r, be) in (pk or {}).items():
        if k in layak and abs(r) >= 0.2:
            d = dampak(k, be)
            isi += (f"<li>Bila {PEKA[k][0]} <b>{PEKA[k][2]}</b>, saham ini cenderung <b style='color:{'#3fb950' if d > 0 else '#f85149'}'>"
                    f"{ang(abs(100 * d), 1)}% {'lebih baik' if d > 0 else 'lebih buruk'}</b> daripada IHSG (korelasi {ang(r, 2, True)}).</li>")
    if pk is None:
        isi = "<p>Data terlalu pendek atau sahamnya jarang bergerak, jadi kepekaannya tidak dihitung.</p>"
    elif not isi:
        isi = "<p>Tidak terlihat peka terhadap " + " maupun ".join(PEKA[k][0] for k in layak) + " dalam 100 minggu terakhir.</p>"
    else:
        isi = f"<ul class='akar'>{isi}</ul>"
    return f"""<div class="kotak" id="makro"><h4>Peka terhadap {" dan ".join(PEKA[k][0] for k in layak)}?</h4>{isi}
<p class="redup">Ini ukuran <b>risiko</b>, bukan prediksi: arahnya tepat hanya ±56% di uji, dan tidak memberi tahu ke mana pendorongnya akan bergerak.
Tidak dipakai dalam skor atau sinyal. <a href="../makro.html">Pelajaran makro: suku bunga, kurs, komoditas</a>. Alat belajar, bukan nasihat investasi.</p></div>"""


# ------------------------------------------------------------------ halaman
def grafik(seri, tangga=False, satuan="%", d=2):
    """SVG garis sederhana sejak 2012. seri = [(nama, warna, [(t, v)])]."""
    W, H, L, R, A, B = 720, 230, 52, 104, 12, 24
    t0, t1 = date(2012, 1, 1), max(t for _, _, s in seri for t, _ in s)
    pot = []
    for n, w, s in seri:
        awal = sebelum(s, t0)
        pot.append((n, w, ([(t0, awal)] if awal is not None else []) + [x for x in s if x[0] >= t0]))
    vs = [v for _, _, s in pot for _, v in s]
    lo, hi = min(vs), max(vs)
    lk = next(m for m in (1, 2, 2.5, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 2500, 5000) if (hi - lo) / m <= 5)
    lo, hi = math.floor(lo / lk) * lk, math.ceil(hi / lk) * lk
    X = lambda t: L + (W - L - R) * (t - t0).days / (t1 - t0).days
    Y = lambda v: A + (H - A - B) * (hi - v) / (hi - lo)
    o = ""
    for q in range(round((hi - lo) / lk) + 1):
        v = lo + lk * q
        o += f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.0f}" y2="{Y(v):.0f}" stroke="#30363d"/><text x="{L - 6}" y="{Y(v) + 4:.0f}" text-anchor="end">{ang(v, 0)}</text>'
    for th in range(2012, t1.year + 1, 2):
        o += f'<text x="{X(date(th, 1, 1)):.0f}" y="{H - 6}" text-anchor="middle">{th}</text>'
    ujung = []
    for n, w, s in pot:
        if not tangga:
            s = s[:-1:5] + s[-1:]
        jl = f"M{X(s[0][0]):.1f} {Y(s[0][1]):.1f}"
        for (_, v0), (t, v) in zip(s, s[1:]):
            jl += (f"L{X(t):.1f} {Y(v0):.1f}" if tangga else "") + f"L{X(t):.1f} {Y(v):.1f}"
        if tangga:
            jl += f"L{W - R} {Y(s[-1][1]):.1f}"
        o += f'<path d="{jl}" fill="none" stroke="{w}" stroke-width="2"/>'
        ujung.append((Y(s[-1][1]), n, w, s[-1][1]))
    ujung.sort()
    for i in range(1, len(ujung)):                      # label tidak saling menimpa
        if ujung[i][0] - ujung[i - 1][0] < 14:
            ujung[i] = (ujung[i - 1][0] + 14,) + ujung[i][1:]
    for y, n, w, v in ujung:
        o += (f'<circle cx="{W - R}" cy="{y:.1f}" r="3" fill="{w}"/><text x="{W - R + 7}" y="{y + 4:.0f}" style="fill:#c9d1d9">'
              f'{n} {ang(v, d)}{satuan}</text>')
    return f'<svg class="gm" viewBox="0 0 {W} {H}" role="img" aria-label="{", ".join(n for n, _, _ in seri)}">{o}</svg>'


def tulis_halaman(data, peka, nama, t_kini):
    fed, bi = suku("FED"), suku("BI")
    baris = ""
    for bank, s, ket in (("The Fed (batas atas)", fed, "Naik = dolar cenderung kuat, dana asing keluar dari pasar berkembang"),
                         ("BI-Rate", bi, "Naik = kredit lebih mahal, tetapi menahan pelemahan rupiah")):
        th = sum(1 for t, _ in s if t.year == t_kini.year)
        lalu = sebelum(s, t_kini - timedelta(days=365))
        baris += (f"<tr><td class='kiri'><b>{bank}</b></td><td>{ang(s[-1][1])}%</td><td>{ang(s[-1][1] - lalu, 2, True)} poin</td>"
                  f"<td class='kiri'>Terakhir diubah {s[-1][0]:%d-%m-%Y}; {th} perubahan di {t_kini.year}. {ket}.</td></tr>")
    inf = inflasi()
    r_kini = bi[-1][1] - inf[-1][1]
    rr = [v for _, v in riil()]
    pr = 100 * sum(1 for v in rr if v < r_kini) / len(rr)
    baris += (f"<tr><td class='kiri'><b>Inflasi Indonesia</b></td><td>{ang(inf[-1][1])}%</td><td>{ang(inf[-1][1] - inf[-13][1], 2, True)} poin</td>"
              f"<td class='kiri'>Inflasi tahunan bulan {inf[-1][0]:%m-%Y}.</td></tr>"
              f"<tr><td class='kiri'><b>BI-Rate riil</b><div class='kecil2'>BI-Rate − inflasi</div></td><td>{ang(r_kini, 2, True)} poin</td><td></td>"
              f"<td class='kiri'>Lebih tinggi dari {pr:.0f}% bulan sejak 2010 (median {ang(statistics.median(rr), 2, True)}): "
              f"{'uang tergolong ketat' if pr >= 67 else 'uang tergolong longgar' if pr <= 33 else 'biasa saja'}.</td></tr>")
    ARTI = {"usd": "Naik = rupiah melemah", "ust": "Pesaing saham bagi dana asing", "minyak": "Emiten migas; biaya bagi transportasi",
            "emas": "Penambang emas", "tembaga": "Penambang logam", "kedelai": "Bergerak mirip harga sawit"}
    for k, (_, nm, sat) in SIMBOL.items():
        if k not in data:
            continue
        s = data[k]
        v, l3, l12 = s[-1][1], sebelum(s, s[-1][0] - timedelta(days=91)), sebelum(s, s[-1][0] - timedelta(days=365))
        d = 0 if k == "usd" else 2
        teks = f"{ang(v, d)}%" if k == "ust" else f"{sat}{'' if sat != 'US¢' else ' '}{ang(v, d)}"
        ub = (lambda x: f"{ang(v - x, 2, True)} poin") if k == "ust" else (lambda x: pc(v / x - 1))
        baris += (f"<tr><td class='kiri'><b>{nm}</b></td><td>{teks}</td><td>{ub(l12)}</td>"
                  f"<td class='kiri'>3 bulan: {ub(l3)}. {ARTI[k]}.</td></tr>")
    usia = (t_kini - DICEK).days
    basi = (f"<p style='color:#d29922'><b>Perhatian:</b> data suku bunga terakhir dicocokkan {DICEK:%d-%m-%Y} ({usia} hari lalu). "
            "Bisa jadi sudah ada perubahan yang belum tercatat.</p>" if usia > 35 else
            f"<p class='redup'>Suku bunga dicocokkan dengan situs The Fed dan BI per {DICEK:%d-%m-%Y}; kurs dan komoditas diperbarui otomatis.</p>")
    telat = (t_kini - inf[-1][0]).days
    if telat > 75:
        basi += f"<p style='color:#d29922'><b>Perhatian:</b> data inflasi terakhir {inf[-1][0]:%m-%Y}; bunga riil di atas bisa sudah berubah.</p>"
    thn = "".join(f"<tr><td class='kiri'>{a}</td><td>{ang(b)}%</td><td>{ang(c)}%</td><td style='color:{'#d29922' if d >= 2.5 else '#3fb950' if d < 0.5 else 'inherit'}'>{ang(d, 2, True)}</td>"
                  f"<td>{ang(e)}x</td><td>{f:+d}%</td></tr>" for a, b, c, d, e, f in TAHUNAN).replace("+-", "-")
    dmp = "".join(f"<tr><td class='kiri'>{a}</td><td class='kiri'>{b}</td><td class='kiri'>{c}</td></tr>" for a, b, c in DAMPAK)
    kd = "".join(f"<tr><td class='kiri'>{a}</td><td class='kiri'>{b}</td><td>{n}</td><td>{ang(x, 1, True)}%</td><td>{ang(y, 1, True)}%</td><td>{ang(z, 1, True)}%</td></tr>"
                 for a, b, n, x, y, z in KEADAAN)
    kl = "".join(f"<tr><td class='kiri'>{a}</td><td class='kiri'>{b}</td><td>{ang(r, 2, True)}</td><td class='kiri'>{'nyata' if abs(t) >= 2 else 'tidak jelas'}</td>"
                 "<td class='kiri'>tidak lolos</td></tr>" for a, b, r, t in KELOMPOK)
    daftar = ""
    for k in PEKA:
        xs = sorted(((dampak(k, p[k][1]), kd_, p[k][0]) for kd_, p in peka.items() if p and k in p and abs(p[k][0]) >= 0.2))
        def tb(ys):
            return "".join(f"<tr><td class='kiri'><a href='emiten/{c}.html'><b>{c}</b></a><div class='kecil2'>{RK.e(nama.get(c, ''))}</div></td>"
                           f"<td>{pc(d)}</td><td>{ang(r, 2, True)}</td></tr>" for d, c, r in ys) or "<tr><td class='kiri' colspan='3'>tidak ada</td></tr>"
        kep = "<tr><th class='kiri'>Saham</th><th>vs IHSG</th><th>Korelasi</th></tr>"
        untung, rugi = [x for x in xs if x[0] > 0][::-1][:10], [x for x in xs if x[0] < 0][:10]
        nk, kb, ok_ = hitung_peka(peka, k)
        cat = (f"<p class='redup'>Sekitar {kb:.0f} saham bisa tampak peka karena kebetulan saja, jadi sebagian daftar ini bisa tidak nyata.</p>" if ok_ else
               f"<p style='color:#d29922'>Hati-hati: {nk} saham peka, padahal ±{kb:.0f} bisa muncul karena kebetulan saja. Saat ini daftar ini tidak bisa dibedakan dari kebetulan, jadi tidak ditampilkan di kartu.</p>")
        daftar += (f"<h4>Bila {PEKA[k][0]} {PEKA[k][2]} ({len(xs)} saham peka)</h4>{cat}<div class='dua'><div><p>Cenderung lebih baik dari IHSG</p>"
                   f"<table class='kpi'>{kep}{tb(untung)}</table></div><div><p>Cenderung lebih buruk dari IHSG</p><table class='kpi'>{kep}{tb(rugi)}</table></div></div>")
    isi = f"""<nav><a href="index.html">&#8592; beranda</a> · <a href="emiten/index.html">semua saham</a> · <a href="uji_backtest.html">uji mundur</a></nav>
<h1>Pelajaran makro: suku bunga, kurs, komoditas</h1>
<p class="redup">Data {t_kini:%d-%m-%Y}.</p>
<div class="kotak analisa"><h4>Kesimpulan uji (jujur)</h4><ul class="akar">
<li><b>Makro menjelaskan, tetapi tidak meramal.</b> Saham batu bara, emas, logam dan migas jelas bergerak <b>bersamaan</b> dengan komoditasnya.
Tetapi kenaikan komoditas 3 bulan terakhir tidak memberi tahu hasil sahamnya <b>sesudah itu</b>: dari 41 uji, tidak satu pun lolos.</li>
<li><b>Bunga BI tinggi = bursa sepi.</b> Ini hubungan makro terkuat yang ditemukan, dan bertahan sebelum maupun sesudah 2020. Tetapi sepi atau ramai
tidak sama dengan turun atau naik: 2026 ramai sekali padahal IHSG jatuh.</li>
<li><b>Nilai bunga harus dibanding inflasi.</b> Tahun 2015 BI Rate di atas 7% masih setara inflasi; sekarang bunga jauh di atas inflasi, jadi keadaannya lebih ketat.</li>
<li><b>Skor makro per saham gagal.</b> Di data 2012–2018 ia tampak bagus (positif di semua tahun), lalu berbalik arah di 2019–2026.
Contoh nyata mengapa pola yang indah di masa lalu harus diuji di data yang belum pernah dilihat.</li>
<li><b>Karena itu skor, sinyal dan perkiraan harga alat ini tidak diubah.</b> Memasukkan makro tidak menambah ketepatan sama sekali.</li>
<li><b>Yang berguna: ukuran risiko.</b> Kepekaan terhadap minyak dan imbal hasil obligasi AS cukup bertahan (arah tepat ±56%).
Kepekaan terhadap kurs, emas, tembaga dan minyak kedelai tidak lolos, jadi tidak ditampilkan per saham.</li></ul></div>
<div class="kotak"><h4>Keadaan sekarang</h4><div class="gulir"><table class="kpi"><tr><th class="kiri">Ukuran</th><th>Nilai</th><th>12 bulan</th><th class="kiri">Catatan</th></tr>{baris}</table></div>{basi}</div>
<div class="kotak" id="riil"><h4>BI-Rate dibanding inflasi</h4>{grafik([("BI", "#d29922", bi), ("Inflasi", "#f778ba", inf)], True)}
<p>Garis BI di atas inflasi = uang ketat (menabung menguntungkan). Di bawahnya = uang longgar (tabungan tergerus).</p>
<div class="gulir"><table class="kpi"><tr><th class="kiri">Tahun</th><th>BI-Rate*</th><th>Inflasi</th><th>Riil</th><th>Keramaian BEI</th><th>IHSG</th></tr>{thn}</table></div>
<p class="redup">Rata-rata per tahun, dihitung 21-12-2026; 2026 sampai November. Keramaian = nilai transaksi saham dibanding kebiasaannya 3 tahun sebelumnya (1x = biasa).
*Sebelum April 2016 angkanya sudah dikurangi 1,25 poin karena BI mengganti jenis suku bunganya; BI Rate resmi 2015 adalah 7,50–7,75%.
Bunga riil bagus untuk menilai ketat atau longgarnya keadaan, tetapi tidak meramal: keramaian lebih mengikuti angka nominalnya.</p></div>
<div class="kotak" id="dampak"><h4>Lewat mana suku bunga memengaruhi saham?</h4><div class="gulir"><table class="kpi">
<tr><th class="kiri">Jalur</th><th class="kiri">Yang kena</th><th class="kiri">Hasil uji di BEI</th></tr>{dmp}</table></div>
<p class="redup">"Tidak terlihat" bukan berarti jalurnya tidak ada, hanya tidak cukup jelas atau tidak cukup tetap untuk dipakai meramal.
Bunga AS tinggi (4% ke atas): IHSG 12 bulan berikutnya +3,2% dibanding +12,8% saat bunga rendah (sejak 1990, banyak dipengaruhi krisis 1998);
di bursa AS justru sebaliknya (+16,3% dibanding +9,7%).</p></div>
<div class="kotak"><h4>Suku bunga The Fed dan BI</h4>{grafik([("BI", "#d29922", bi), ("Fed", "#58a6ff", fed)], True)}
<p class="redup">April 2016 BI berganti suku bunga acuan (6,75% ke 5,50%); itu pergantian ukuran, bukan penurunan. Tanggal BI sebelum April 2016 belum dicocokkan dengan tabel resmi.</p></div>
{f'<div class="kotak"><h4>Dolar terhadap rupiah</h4>{grafik([("Rp", "#3fb950", data["usd"])], False, "", 0)}</div>' if "usd" in data else ""}
<div class="kotak"><h4>IHSG sesudah tiap keadaan (median, sejak 2012)</h4><div class="gulir"><table class="kpi">
<tr><th class="kiri">Ukuran</th><th class="kiri">Keadaan</th><th>Masa terpisah</th><th>3 bulan</th><th>6 bulan</th><th>12 bulan</th></tr>{kd}</table></div>
<p class="redup">Baca hati-hati: suku bunga hanya punya 3–12 masa terpisah per keadaan. Masa "The Fed turun" termasuk awal 2020 (pandemi),
saat bursa jatuh karena krisisnya, bukan karena penurunan bunganya.</p></div>
<div class="kotak"><h4>Kelompok saham dan pendorongnya</h4><div class="gulir"><table class="kpi">
<tr><th class="kiri">Kelompok</th><th class="kiri">Pendorong</th><th>Korelasi 3 bulan yang sama</th><th class="kiri">Hubungan serentak</th><th class="kiri">Meramal 1–3 bulan berikutnya?</th></tr>{kl}</table></div>
<p class="redup">Korelasi 0 = tidak berhubungan, 1 = selalu searah. Hasil kelompok dihitung relatif terhadap median semua saham. Yang tak terduga: bank dan properti
tidak terlihat berhubungan jelas dengan suku bunga BI.</p></div>
<div class="kotak" id="peka"><h4>Saham yang paling peka</h4>
<p>Pakai untuk menjawab "kalau ini terjadi, saham mana yang kena?", bukan untuk menebak apa yang akan terjadi.</p>{daftar}
<p class="redup">Dari 100 minggu terakhir, sudah disusutkan karena di uji gerak nyatanya hanya ±40–55% dari taksiran mentah. Korelasi minimal 0,2.</p></div>
<div class="kotak"><h4>Cara menguji</h4><ul class="akar"><li>Dugaan, daftar saham dan ambang ditulis sebelum hasil dilihat. Aturan dinilai di data sampai 2018, lalu data 2019–2026 dibuka satu kali.</li>
<li>Uji keramaian, bunga riil, utang, dividen dan konsumsi ditambahkan sesudah hasil pertama terlihat, juga dengan dugaan yang ditulis dulu.</li>
<li>Kepekaan (risiko) diuji belakangan, sesudah uji ramalan gagal: 6 pendorong dicoba, 2 lolos di keseluruhan data dan di atas 50% di kedua periode. Buktinya lebih lemah daripada uji di data yang belum pernah dilihat.</li>
<li>Nilai makro selalu dari hari sebelum tanggal uji, karena pasar AS tutup sesudah BEI.</li>
<li>Hanya saham yang masih tercatat dan likuid hari ini yang ikut (bias selamat). Data batu bara berhenti Desember 2025. Minyak sawit diwakili minyak kedelai; nikel dan timah tidak ada datanya.</li></ul></div>
<p class="redup">Saya bukan penasihat berlisensi; ini keluaran aturan yang sama untuk semua saham. Alat belajar, bukan nasihat investasi.
Sumber: federalreserve.gov, bi.go.id (suku bunga dan inflasi), Yahoo Finance.</p>"""
    gaya = ("<style>a{color:#58a6ff}.kpi th.kiri,.kpi td.kiri,.kpi td.kiri *{text-align:left}.gm{width:100%;height:auto}"
            ".gm text{fill:#8b949e;font-size:12px}</style>")
    with open(os.path.join(HASIL, "makro.html"), "w", encoding="utf-8") as f:
        f.write(RK.halaman("Pelajaran makro", gaya + isi))


def main():
    cache = U.folder_cache()

    def satu(k):
        try:
            return k, ambil(cache, k)
        except Exception as ex:
            print(f"  makro {k}: gagal ({ex})")
            return k, None
    with ThreadPoolExecutor(6) as ex:
        data = {k: v for k, v in ex.map(satu, SIMBOL) if v}
    ih = T.ihsg(cache)
    tt, ci = [t for t, _ in ih], [c for _, c in ih]
    kode = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(HASIL, "emiten", "*.html")) if not p.endswith("index.html"))
    peka, n = {}, 0
    if all(k in data for k in PEKA):
        fx = {k: [sebelum(data[k], t) for t in tt] for k in PEKA}
        for k in kode:
            try:
                peka[k] = kepekaan(U.muat(cache, k), tt, ci, fx)
            except Exception as ex:
                print(f"  {k}: gagal ({ex})")
        layak = [k for k in PEKA if hitung_peka(peka, k)[2]]
        print("  " + "; ".join(f"{k}: {hitung_peka(peka, k)[0]} peka vs ±{hitung_peka(peka, k)[1]:.0f} kebetulan" for k in PEKA) + f" -> kartu: {layak}")
        for k in kode:
            p = os.path.join(HASIL, "emiten", f"{k}.html")
            with open(p, encoding="utf-8") as f:
                s = f.read()
            if "<!--MAKRO-->" in s:
                with open(p, "w", encoding="utf-8") as f:
                    f.write(s.replace("<!--MAKRO-->", kotak(peka.get(k), layak)))
                n += 1
    with open(os.path.join(FOLDER, "daftar_emiten.csv"), encoding="utf-8") as f:
        nama = {r["kode"]: r["nama"] for r in csv.DictReader(f)}
    tulis_halaman(data, peka, nama, tt[-1])
    print(f"hasil/makro.html; kepekaan {sum(1 for p in peka.values() if p)} saham, kotak ditempel ke {n} kartu.")


if __name__ == "__main__":
    main()

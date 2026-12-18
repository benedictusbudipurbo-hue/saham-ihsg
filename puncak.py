"""
Perkiraan RENTANG puncak (uptrend) / dasar (downtrend) dari statistik episode tren.

Bukan Elliott Wave / Fibonacci (subjektif, tidak bisa diuji jujur). Caranya:
- Episode NAIK mulai saat harga > MA200 dan MA200 menanjak (vs 20 hari lalu), selesai setelah
  SELESAI_HARI penutupan berturut-turut di bawah MA200. Episode TURUN kebalikannya.
- Ukuran episode = log(ekstrem / harga awal) dibagi volatilitas tahunan saham itu sebelum episode
  (z), supaya saham tenang dan saham liar bisa dibandingkan.
- Untuk tren yang sedang berjalan: ambil episode lampau (semua saham) yang SUDAH sejauh tren
  sekarang, lihat sebaran puncak/dasar akhirnya -> rentang 10/50/90% dalam harga + waktu.
- Uji mundur: pada tanggal lampau, rentang dibuat hanya dari episode yang sudah selesai sebelum
  tanggal itu, lalu dicek berapa persen puncak/dasar nyata jatuh dalam rentang 80%.

Ditempel ke kartu lewat penanda <!--PUNCAK--> dan ke hasil/uji_backtest.html (bagian sendiri).
  python puncak.py      (jalankan sesudah laporan_ihsg.py)
Alat belajar, bukan nasihat investasi.
"""
import bisect
import glob
import json
import math
import os
import statistics
from datetime import date

import uji_backtest as U

FOLDER = os.path.dirname(os.path.abspath(__file__))
SELESAI_HARI = 10
# horizon: nama -> (panjang MA, kemiringan dibanding N hari lalu, penutupan berturut-turut di sisi lain = selesai, judul)
HORIZON = {
    "pendek": (20, 5, 3, "jangka pendek (MA20, hitungan minggu)"),
    "menengah": (200, 20, 10, "jangka menengah (MA200, hitungan bulan)"),
}
MIN_PANJANG = 20


def ma(c, n):
    out, s = [None] * len(c), 0.0
    for i, v in enumerate(c):
        s += v
        if i >= n:
            s -= c[i - n]
        if i >= n - 1:
            out[i] = s / n
    return out


def volatilitas(c, i):
    if i < 130:
        return None
    r = [math.log(c[j] / c[j - 1]) for j in range(max(1, i - 250), i + 1) if c[j - 1] > 0 and c[j] > 0]
    return statistics.pstdev(r) * math.sqrt(250) if len(r) > 100 else None


def episode(b, n_ma=200, miring=20, selesai=SELESAI_HARI):
    """Daftar episode {arah, s, e (None = masih berjalan), akhir, awal, vol, ...} dari bar harian."""
    c = [x["c"] for x in b]
    m = ma(c, n_ma)
    out = []
    i = 220
    while i < len(b):
        if m[i] is None or m[i - miring] is None:
            i += 1
            continue
        naik = c[i] > m[i] and m[i] > m[i - miring]
        turun = c[i] < m[i] and m[i] < m[i - miring]
        if not (naik or turun):
            i += 1
            continue
        arah = 1 if naik else -1
        vol = volatilitas(c, i)
        s, salah, j = i, 0, i + 1
        while j < len(b):
            salah = salah + 1 if (c[j] < m[j] if arah == 1 else c[j] > m[j]) else 0
            if salah >= selesai:
                break
            j += 1
        e = j if j < len(b) else None
        akhir = (e - selesai + 1) if e is not None else len(b)    # indeks sesudah hari terakhir dalam tren
        rentang = range(s, akhir)
        if arah == 1:
            k = max(rentang, key=lambda t: b[t]["h"])
            ek = b[k]["h"]
        else:
            k = min(rentang, key=lambda t: b[t]["l"])
            ek = b[k]["l"]
        if vol:
            zh, ek_j = {}, c[s]
            for t in rentang:
                ek_j = max(ek_j, b[t]["h"]) if arah == 1 else min(ek_j, b[t]["l"])
                zh[t - s] = arah * math.log(ek_j / c[s]) / vol
            out.append({"zh": zh, "akhir": akhir, "arah": arah, "s": s, "e": e, "awal": c[s], "vol": vol, "k": k,
                        "z": arah * math.log(ek / c[s]) / vol, "hari_k": k - s,
                        "t_s": b[s]["t"], "t_e": b[e]["t"] if e is not None else None})
        i = (e + 1) if e is not None else len(b)
    return out


def sejauh(b, ep, i):
    """Kemajuan episode sampai hari i: (z_sudah, hari_berjalan)."""
    if ep["arah"] == 1:
        ek = max(x["h"] for x in b[ep["s"]:i + 1])
    else:
        ek = min(x["l"] for x in b[ep["s"]:i + 1])
    return ep["arah"] * math.log(ek / ep["awal"]) / ep["vol"], i - ep["s"]


TETANGGA = 150


def rentang(pool, arah, z_now, hari):
    """Ambil TETANGGA episode lampau yang pada hari ke-`hari` masih berjalan dan jaraknya paling mirip
    dengan z_now; z akhir = z_now + tambahan yang mereka tempuh sesudah hari itu."""
    calon = [p for p in pool if p["arah"] == arah and p["e"] is not None
             and p["akhir"] - p["s"] > hari]
    if len(calon) < 30:
        return None
    calon.sort(key=lambda p: abs(p["zh"][hari] - z_now))
    xs = calon[:TETANGGA]
    zs = sorted(z_now + (p["z"] - p["zh"][hari]) for p in xs)
    q = lambda v, f: v[min(len(v) - 1, int(f * len(v)))]
    sisa = sorted(max(0, p["hari_k"] - hari) for p in xs)
    akhir_semua = [p["z"] for p in pool if p["arah"] == arah and p["e"] is not None]
    return {"n": len(xs), "z10": q(zs, .1), "z50": q(zs, .5), "z90": q(zs, .9),
            "h50": q(sisa, .5), "h10": q(sisa, .1), "h90": q(sisa, .9),
            "persentil": 100 * sum(1 for z in akhir_semua if z < z_now) / len(akhir_semua) if akhir_semua else None}


def harga_z(ep, z):
    return ep["awal"] * math.exp(ep["arah"] * z * ep["vol"])


def uji(data, tgl):
    """Cakupan rentang 80% pada tanggal-tanggal lampau (target: ±80%)."""
    semua = [(k, ep) for k, (b, eps) in data.items() for ep in eps]
    semua.sort(key=lambda x: x[1]["t_e"] or date.max)
    tanggal_selesai = [x[1]["t_e"] or date.max for x in semua]
    hasil = {1: [], -1: []}
    for t in tgl:
        pool = [x[1] for x in semua[:bisect.bisect_left(tanggal_selesai, t)]]
        for kode, (b, eps) in data.items():
            idx = next((i for i, x in enumerate(b) if x["t"] == t), None)
            if idx is None:
                continue
            ep = next((p for p in eps if p["s"] <= idx and p["e"] is not None and idx < p["akhir"]), None)
            if not ep:
                continue
            z_now, hari = sejauh(b, ep, idx)
            r = rentang(pool, ep["arah"], z_now, hari)
            if not r:
                continue
            hasil[ep["arah"]].append({"dalam": r["z10"] <= ep["z"] <= r["z90"], "bawah50": ep["z"] <= r["z50"],
                                      "lewat90": ep["z"] > r["z90"]})
    out = {}
    for a, xs in hasil.items():
        if xs:
            out[a] = {"n": len(xs), "dalam": sum(x["dalam"] for x in xs) / len(xs),
                      "bawah50": sum(x["bawah50"] for x in xs) / len(xs),
                      "lewat90": sum(x["lewat90"] for x in xs) / len(xs)}
    return out


def pc(v):
    return f"{v:+.1f}%".replace(".", ",")


def rp(v):
    return f"{v:,.0f}".replace(",", ".")


def blok(kode, b, eps, pool, cakupan, judul="jangka menengah (MA200)", n_ma=200):
    i = len(b) - 1
    ep = next((p for p in eps if p["e"] is None), None)
    if not ep:
        return (f'<div class="kotak"><h4>Puncak / dasar {judul}</h4><p>Saat ini tidak sedang dalam tren yang jelas '
                f'(harga dan MA{n_ma} tidak searah), jadi tidak ada puncak/dasar yang diperkirakan.</p></div>')
    z_now, hari = sejauh(b, ep, i)
    r = rentang([p for p in pool if p is not ep], ep["arah"], z_now, hari)
    naik = ep["arah"] == 1
    kata, ek = ("puncak", "naik") if naik else ("dasar", "turun")
    ekstrem = (max if naik else min)(x["h" if naik else "l"] for x in b[ep["s"]:])
    sudah = 100 * (ekstrem / ep["awal"] - 1)
    if not r:
        return (f'<div class="kotak"><h4>Perkiraan {kata} {judul}</h4><p>Tren {ek} sejak {ep["t_s"]:%d-%m-%Y}, '
                f'tetapi episode lampau yang bertahan selama ini terlalu sedikit untuk membuat rentang.</p></div>')
    p10, p50, p90 = (harga_z(ep, r[k]) for k in ("z10", "z50", "z90"))
    c = cakupan.get(ep["arah"])
    uji_t = (f" Uji mundur: rentang 80% seperti ini memuat {kata} nyata {100 * c['dalam']:.0f}% kejadian "
             f"(idealnya 80%), {100 * c['lewat90']:.0f}% melewati batas {'atas' if naik else 'bawah'}.") if c else ""
    pers = (f"Kemajuan tren ini sudah lebih jauh dari {r['persentil']:.0f}% episode {ek} lampau sampai selesainya. "
            if r["persentil"] is not None else "")
    saran = ""
    if naik and b[-1]["c"] >= p50:
        saran = " Harga sudah di atas median puncak episode serupa: zona yang biasa dipakai untuk mengambil untung sebagian."
    if not naik and b[-1]["c"] <= p50:
        saran = " Harga sudah di bawah median dasar episode serupa: penurunan lanjutan masih mungkin, tetapi ruangnya makin kecil."
    return f"""<div class="kotak"><h4>Perkiraan {kata} tren {ek}, {judul}</h4>
<p>Tren {ek} sejak <b>{ep["t_s"]:%d-%m-%Y}</b> ({hari} hari bursa), harga awal Rp{rp(ep["awal"])}; {ek} terjauh sejauh ini
Rp{rp(ekstrem)} ({pc(sudah)}). {pers}Dari {r["n"]} episode {ek} lampau (semua saham) yang paling mirip keadaannya pada umur yang sama,
{kata} akhirnya:</p>
<div class="gulir"><table class="kpi"><tr><th></th><th>{'Rendah' if naik else 'Dangkal'} (10%)</th><th>Median</th><th>{'Tinggi' if naik else 'Dalam'} (90%)</th></tr>
<tr><td>{kata.capitalize()} harga</td><td>Rp{rp(p10)}</td><td><b>Rp{rp(p50)}</b></td><td>Rp{rp(p90)}</td></tr>
<tr><td>Dari harga kini</td><td>{pc(100 * (p10 / b[-1]["c"] - 1))}</td><td>{pc(100 * (p50 / b[-1]["c"] - 1))}</td><td>{pc(100 * (p90 / b[-1]["c"] - 1))}</td></tr>
<tr><td>Sisa waktu sampai {kata} (hari bursa)</td><td>{r["h10"]} hari</td><td>{r["h50"]} hari</td><td>{r["h90"]} hari</td></tr></table></div>
<p class="redup">8 dari 10 episode serupa berakhir di antara batas 10% dan 90%. Baris waktu adalah sebaran tersendiri
(cepat/median/lama), bukan pasangan kolom harga di atasnya; 0 = {kata} episode itu sudah lewat pada umur ini.{saran}{uji_t} Rentang dari sejarah, bukan janji; tren bisa patah kapan saja oleh berita/laporan.</p></div>"""


def main():
    cache = U.folder_cache()
    kode_list = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(FOLDER, "hasil", "emiten", "*.html"))
                       if not p.endswith("index.html"))
    bars = {}
    for k in kode_list:
        try:
            bars[k] = U.muat(cache, k)
        except Exception:
            pass
    tgl = U.tanggal_uji(cache)
    blok_k = {k: [] for k in bars}
    bagian = []
    for nama, (n_ma, miring, selesai, judul) in HORIZON.items():
        data = {k: (b, episode(b, n_ma, miring, selesai)) for k, b in bars.items()}
        pool = [ep for b, eps in data.values() for ep in eps]
        cakupan = uji(data, tgl)
        for k, (b, eps) in data.items():
            blok_k[k].append(blok(k, b, eps, pool, cakupan, judul, n_ma))
        lama = sorted(p["akhir"] - p["s"] for p in pool if p["e"] is not None)
        teks = []
        for a, nm in ((1, "puncak uptrend"), (-1, "dasar downtrend")):
            c = cakupan.get(a)
            if c:
                teks.append(f"<li><b>{nm.capitalize()}</b> ({c['n']} kejadian): rentang 80% memuat nilai nyata "
                            f"<b>{100 * c['dalam']:.0f}%</b> kejadian (ideal 80%); {100 * c['bawah50']:.0f}% berakhir di bawah median "
                            f"(ideal 50%); {100 * c['lewat90']:.0f}% melewati batas 90% (ideal 10%).</li>")
        bagian.append(f'<h3>{judul.capitalize()}: {len(pool)} episode, lama tren median {lama[len(lama) // 2] if lama else "-"} hari bursa</h3>'
                      f'<ul class="akar">{"".join(teks)}</ul>')
        print(f"{nama}: {len(pool)} episode, lama median {lama[len(lama) // 2] if lama else '-'} hari")
        for a, c in cakupan.items():
            print(f"  arah {a:+d}: n={c['n']} dalam 80%: {100 * c['dalam']:.0f}%  di bawah median: {100 * c['bawah50']:.0f}%  "
                  f"lewat 90%: {100 * c['lewat90']:.0f}%")
    n = 0
    for k, bl in blok_k.items():
        p = os.path.join(FOLDER, "hasil", "emiten", f"{k}.html")
        with open(p, encoding="utf-8") as f:
            isi = f.read()
        if "<!--PUNCAK-->" not in isi:
            continue
        with open(p, "w", encoding="utf-8") as f:
            f.write(isi.replace("<!--PUNCAK-->", "".join(bl)))
        n += 1
    uj = os.path.join(FOLDER, "hasil", "uji_backtest.html")
    if os.path.exists(uj):
        with open(uj, encoding="utf-8") as f:
            isi = f.read()
        bag = (f'<div class="kotak"><h4>Perkiraan puncak/dasar tren (statistik episode, {len(bars)} saham)</h4>{"".join(bagian)}'
               f'<p class="redup">Rentang dibuat hanya dari episode yang sudah selesai sebelum tanggal uji. Hanya episode yang kini '
               f'sudah selesai yang bisa dinilai.</p></div>')
        isi = isi.replace('<p class="kaki">Batas uji', bag + '<p class="kaki">Batas uji', 1)
        with open(uj, "w", encoding="utf-8") as f:
            f.write(isi)
    print(f"Puncak/dasar ditempel ke {n} kartu.")


if __name__ == "__main__":
    main()

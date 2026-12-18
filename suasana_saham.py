"""
Suasana Takut-Serakah PER SAHAM + uji mundurnya.

Komponen (tinggi = serakah), masing-masing persentil 0-100 terhadap 3 tahun SEBELUMNYA saham itu sendiri:
1. Jarak harga dari MA200.   2. Jarak harga dari MA50.
3. Posisi di rentang 52 minggu (0 = di dasar, 1 = di puncak).
4. RSI 14 hari.   5. Ketenangan (kebalikan gejolak 20 hari vs 1 tahun).
6. Porsi volume di hari naik (20 hari).
Rata-rata -> 0-100: < 20 takut ekstrem ... >= 80 serakah ekstrem.

Uji mundur: tiap 10 hari bursa, hasil 3 dan 12 bulan sesudahnya dibanding median semua saham pada
tanggal yang sama (saham = yang likuid hari ini).
Ditempel ke kartu: kotak (<!--SUASANA_KOTAK-->) dan baris Sekilas (<!--SUASANA-->).
Alat belajar, bukan nasihat investasi.
"""
import bisect
import glob
import math
import os
import statistics

import puncak as P
import takut_serakah as T
import uji_backtest as U

FOLDER = os.path.dirname(os.path.abspath(__file__))
JENDELA = 756
KOMP = [("ma200", "Jarak dari MA200"), ("ma50", "Jarak dari MA50"), ("pos52", "Posisi di rentang 52 minggu"),
        ("rsi", "RSI 14 hari"), ("tenang", "Ketenangan (kebalikan gejolak)"), ("vnaik", "Porsi volume di hari naik")]


def mentah(b):
    c = [x["c"] for x in b]
    m200, m50 = P.ma(c, 200), P.ma(c, 50)
    hmax = T.geser_maks([x["h"] for x in b], 250, max)
    lmin = T.geser_maks([x["l"] for x in b], 250, min)
    r = [math.log(c[i] / c[i - 1]) if i and c[i - 1] > 0 and c[i] > 0 else 0 for i in range(len(c))]
    out = [None] * len(b)
    for i in range(260, len(b)):
        if not (m200[i] and m50[i] and hmax[i] and lmin[i] is not None and b[i].get("rsi") is not None):
            continue
        rng = max(hmax[i], b[i]["h"]) - min(lmin[i], b[i]["l"])
        v20 = statistics.pstdev(r[i - 19:i + 1])
        v250 = statistics.pstdev(r[i - 249:i + 1]) or 1
        vn = sum(b[k]["v"] for k in range(i - 19, i + 1) if c[k] > c[k - 1])
        vt = sum(b[k]["v"] for k in range(i - 19, i + 1)) or 1
        out[i] = {"ma200": c[i] / m200[i] - 1, "ma50": c[i] / m50[i] - 1,
                  "pos52": (c[i] - min(lmin[i], b[i]["l"])) / rng if rng else 0.5,
                  "rsi": b[i]["rsi"], "tenang": -v20 / v250, "vnaik": vn / vt}
    return out


def indeks(m):
    urut = {k: [] for k, _ in KOMP}     # jendela terurut (insort)
    antre = {k: [] for k, _ in KOMP}    # urutan masuk, untuk membuang yang tertua
    hasil = [None] * len(m)
    for i, x in enumerate(m):
        if x is None:
            continue
        nilai = {}
        for k, _ in KOMP:
            if len(urut[k]) >= 250:
                nilai[k] = 100 * bisect.bisect_left(urut[k], x[k]) / len(urut[k])
            bisect.insort(urut[k], x[k])
            antre[k].append(x[k])
            if len(antre[k]) > JENDELA:
                tua = antre[k].pop(0)
                del urut[k][bisect.bisect_left(urut[k], tua)]
        if len(nilai) == len(KOMP):
            hasil[i] = {"nilai": statistics.mean(nilai.values()), "komp": nilai, "mentah": x}
    return hasil


def uji(data, tanggal):
    """tanggal = himpunan tanggal uji yang SAMA untuk semua saham (tiap 10 hari bursa IHSG)."""
    kej = []
    for k, (b, ind) in data.items():
        for i in range(0, len(b) - 63):
            if b[i]["t"] not in tanggal or not ind[i]:
                continue
            c = b[i]["c"]
            j12 = i + 250 if i + 250 < len(b) else None
            kej.append({"t": b[i]["t"], "g": T.golongan(ind[i]["nilai"])[0], "r3": b[i + 63]["c"] / c - 1,
                        "r12": b[j12]["c"] / c - 1 if j12 else None,
                        "mae": min(x["l"] for x in b[i + 1:i + 64]) / c - 1})
    med3, med12 = {}, {}
    for x in kej:
        med3.setdefault(x["t"], []).append(x["r3"])
        if x["r12"] is not None:
            med12.setdefault(x["t"], []).append(x["r12"])
    med3 = {t: statistics.median(v) for t, v in med3.items()}
    med12 = {t: statistics.median(v) for t, v in med12.items()}
    hasil = {}
    for _, g, _ in T.GOL:
        xs = [x for x in kej if x["g"] == g]
        if not xs:
            continue
        x12 = [x for x in xs if x["r12"] is not None]
        m = sorted(x["mae"] for x in xs)
        hasil[g] = {"n": len(xs), "l3": statistics.median(x["r3"] - med3[x["t"]] for x in xs),
                    "w3": sum(1 for x in xs if x["r3"] > 0) / len(xs), "buruk": m[len(m) // 10],
                    "l12": statistics.median(x["r12"] - med12[x["t"]] for x in x12) if x12 else None,
                    "w12": sum(1 for x in x12 if x["r12"] > 0) / len(x12) if x12 else None}
    return hasil, len(kej)


def pc(v):
    return "–" if v is None else P.pc(100 * v)


def svg(b, ind):
    W, Ht, L, R = 900, 220, 8, 100
    awal = max(0, len(b) - 500)
    xs = [(i, ind[i]) for i in range(awal, len(b)) if ind[i]]
    if len(xs) < 20:
        return ""
    n = len(b) - awal
    X = lambda i: L + (W - L - R) * (i - awal) / (n - 1)
    Yi = lambda v: 10 + 110 * (1 - v / 100)
    cs = [x["c"] for x in b[awal:]]
    lo, hi = min(cs), max(cs)
    Yh = lambda v: 140 + 60 * (1 - (math.log(v) - math.log(lo)) / ((math.log(hi) - math.log(lo)) or 1))
    s = [f'<svg viewBox="0 0 {W} {Ht}" style="width:100%;height:auto;display:block" font-family="system-ui" font-size="11">']
    bt = 0
    for b_, nm, w in T.GOL:
        y1, y2 = Yi(min(b_, 100)), Yi(bt)
        s.append(f'<rect x="{L}" y="{y1:.1f}" width="{W - L - R}" height="{y2 - y1:.1f}" fill="{w}" opacity=".08"/>'
                 f'<text x="{W - R + 4}" y="{(y1 + y2) / 2 + 4:.1f}" fill="{w}">{nm}</text>')
        bt = b_
    s.append('<polyline fill="none" stroke="#e6edf3" stroke-width="1.3" points="'
             + " ".join(f"{X(i):.1f},{Yi(x['nilai']):.1f}" for i, x in xs) + '"/>')
    s.append('<polyline fill="none" stroke="#58a6ff" stroke-width="1.2" points="'
             + " ".join(f"{X(awal + k):.1f},{Yh(v):.1f}" for k, v in enumerate(cs) if v > 0) + '"/>'
             f'<text x="{L + 2}" y="136" fill="#8b949e">harga</text>')
    for i in range(awal + 1, len(b)):
        if b[i]["t"].year != b[i - 1]["t"].year:
            s.append(f'<text x="{X(i):.1f}" y="{Ht - 4}" fill="#8b949e" text-anchor="middle">{b[i]["t"].year}</text>')
    s.append("</svg>")
    return "".join(s)


def kotak(kode, b, ind, hasil):
    kini_i = max((i for i, x in enumerate(ind) if x), default=None)
    if kini_i is None:
        return '<div class="kotak"><h4>Suasana saham ini</h4><p>Data belum cukup (perlu ±4 tahun riwayat).</p></div>', ""
    x = ind[kini_i]
    nm, w = T.golongan(x["nilai"])
    lalu = " · ".join(f"{lbl}: <b>{ind[kini_i - d]['nilai']:.0f}</b>" for lbl, d in
                      (("1 minggu lalu", 5), ("1 bulan lalu", 21), ("3 bulan lalu", 63)) if kini_i - d >= 0 and ind[kini_i - d])
    teks_m = {"ma200": lambda v: pc(v), "ma50": lambda v: pc(v), "pos52": lambda v: f"{100 * v:.0f}% dari dasar ke puncak",
              "rsi": lambda v: f"{v:.0f}", "tenang": lambda v: f"gejolak {-v:.2f}x normal".replace(".", ","),
              "vnaik": lambda v: f"{100 * v:.0f}% volume"}
    baris = "".join(f"<tr><td class='kiri'>{n}</td><td><b>{x['komp'][k]:.0f}</b></td><td class='kiri'>{teks_m[k](x['mentah'][k])}</td></tr>"
                    for k, n in KOMP)
    h = hasil.get(nm)
    uj = ""
    if h:
        uj = (f"<p>Dulu, saham dalam suasana <b>{nm.lower()}</b> terhadap sejarahnya sendiri: 3 bulan kemudian {pc(h['l3'])} "
              f"dibanding saham biasa (naik {100 * h['w3']:.0f}%), 12 bulan kemudian {pc(h['l12'])} (naik "
              f"{100 * h['w12']:.0f}%); 1 dari 10 sempat turun {pc(h['buruk'])} dalam 3 bulan.</p>") if h["l12"] is not None else ""
    tab = "".join(f"<tr><td class='kiri' style='color:{wg}'>{g}</td><td>{hasil[g]['n']}</td><td>{pc(hasil[g]['l3'])}</td>"
                  f"<td>{pc(hasil[g]['l12'])}</td><td>{pc(hasil[g]['buruk'])}</td></tr>" for _, g, wg in T.GOL if g in hasil)
    uj += ('<p><b>Pelajaran uji:</b> berbeda dengan indeks pasar, di tingkat saham "takut" bukan tanda murah. Saham yang '
           'sedang serakah (kuat terhadap sejarahnya) sedikit lebih baik sesudahnya, saham yang sedang takut sedikit lebih buruk; '
           'selisihnya kecil (±2%). Pakai untuk mengenali saham yang sedang kuat atau lemah, bukan sebagai tanda beli murah.</p>')
    box = f"""<div class="kotak" style="border-left:5px solid {w}"><h4>Suasana saham ini (takut–serakah terhadap sejarahnya sendiri)</h4>
<h3 style="font-size:30px;margin:2px 0;color:{w}">{x['nilai']:.0f} · {nm}</h3>
<div style="position:relative;height:12px;border-radius:6px;background:linear-gradient(90deg,#f85149,#f0883e,#8b949e,#7ee787,#3fb950)">
<div style="position:absolute;left:calc({x['nilai']:.0f}% - 5px);top:-4px;width:10px;height:20px;background:#e6edf3;border-radius:3px"></div></div>
<p class="redup">{lalu}</p>{uj}
<div class="gulir"><table class="kpi"><tr><th class="kiri">Ukuran</th><th>Skor 0-100</th><th class="kiri">Nilai</th></tr>{baris}</table></div>
{svg(b, ind)}
<details><summary class="redup">Uji mundur semua saham (median vs saham biasa)</summary><div class="gulir"><table class="kpi">
<tr><th class="kiri">Suasana</th><th>n</th><th>3 bln</th><th>12 bln</th><th>Risk 10% terburuk (3 bln)</th></tr>{tab}</table></div></details>
<p class="redup">0 = paling takut, 100 = paling serakah dibanding 3 tahun terakhir saham ini sendiri. Garis putih = suasana 2 tahun, biru = harga.</p></div>"""
    baris_s = f'<li>Suasana saham ini: <b style="color:{w}">{x["nilai"]:.0f} · {nm}</b> terhadap sejarahnya sendiri</li>'
    return box, baris_s


def main():
    cache = U.folder_cache()
    data = {}
    for p in glob.glob(os.path.join(FOLDER, "hasil", "emiten", "*.html")):
        k = os.path.basename(p)[:-5]
        if k == "index":
            continue
        try:
            b = U.muat(cache, k)
        except Exception:
            continue
        data[k] = (b, indeks(mentah(b)))
    tgl_ih = [t for t, _ in T.ihsg(cache)]
    hasil, n_kej = uji(data, set(tgl_ih[::10]))
    n = 0
    for k, (b, ind) in data.items():
        p = os.path.join(FOLDER, "hasil", "emiten", f"{k}.html")
        with open(p, encoding="utf-8") as f:
            s = f.read()
        if "<!--SUASANA_KOTAK-->" not in s:
            continue
        box, baris = kotak(k, b, ind, hasil)
        s = s.replace("<!--SUASANA_KOTAK-->", box).replace("<!--SUASANA-->", baris)
        with open(p, "w", encoding="utf-8") as f:
            f.write(s)
        n += 1
    uj = os.path.join(FOLDER, "hasil", "uji_backtest.html")
    if os.path.exists(uj):
        with open(uj, encoding="utf-8") as f:
            s = f.read()
        tab = "".join(f"<tr><td class='kiri' style='color:{wg}'>{g}</td><td>{hasil[g]['n']}</td><td>{pc(hasil[g]['l3'])}</td>"
                      f"<td>{100 * hasil[g]['w3']:.0f}%</td><td>{pc(hasil[g]['l12'])}</td><td>{pc(hasil[g]['buruk'])}</td></tr>"
                      for _, g, wg in T.GOL if g in hasil)
        bag = (f'<div class="kotak"><h4>Suasana takut–serakah per saham ({n_kej} kejadian)</h4><div class="gulir"><table class="kpi">'
               f'<tr><th class="kiri">Suasana</th><th>n</th><th>3 bln vs biasa</th><th>Naik 3 bln</th><th>12 bln vs biasa</th>'
               f'<th>Risk 10% terburuk</th></tr>{tab}</table></div><p>Berbeda dengan indeks pasar (takut ekstrem diikuti kenaikan '
               f'IHSG), di tingkat saham suasana takut tidak diikuti hasil lebih baik; saham yang sedang serakah (momentum kuat) '
               f'sedikit lebih baik. Selisih kecil.</p></div>')
        s = s.replace('<p class="kaki">Batas uji', bag + '<p class="kaki">Batas uji', 1)
        with open(uj, "w", encoding="utf-8") as f:
            f.write(s)
    print(f"Suasana per saham: {n} kartu, {n_kej} kejadian uji.")
    for _, g, _ in T.GOL:
        h = hasil.get(g)
        if h:
            print(f"  {g:16} n={h['n']:5} 3bln vs biasa {100 * h['l3']:+5.1f}% naik {100 * h['w3']:3.0f}%  "
                  f"12bln vs biasa {100 * (h['l12'] or 0):+5.1f}%  buruk10 {100 * h['buruk']:+5.1f}%")


if __name__ == "__main__":
    main()

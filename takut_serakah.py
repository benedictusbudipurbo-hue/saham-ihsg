"""
Indeks Takut-Serakah BEI (buatan sendiri; tidak ada versi resmi untuk BEI) + uji mundurnya.

Komponen (semakin tinggi = semakin serakah), masing-masing diubah ke peringkat persentil 0-100
terhadap 3 tahun SEBELUMNYA saja (tanpa mengintip masa depan), lalu dirata-rata:
1. Lebar pasar 200: % saham di atas MA200.
2. Lebar pasar 50: % saham di atas MA50.
3. Puncak vs dasar baru: (% saham di tertinggi 52 minggu) - (% di terendah 52 minggu), rata-rata 10 hari.
4. Momentum IHSG: jarak IHSG dari rata-rata 125 hari.
5. Ketenangan: kebalikan volatilitas IHSG 20 hari dibanding 1 tahun (gejolak tinggi = takut).
6. Kekuatan volume: porsi nilai transaksi saham yang naik dalam 10 hari.
Saham = yang likuid HARI INI (halaman emiten), jadi lebar pasar lampau sedikit bias (saham yang sudah
delisting tidak ikut).

Uji mundur: kenaikan IHSG 1/3/6/12 bulan sesudah tiap golongan (takut ekstrem ... serakah ekstrem).
Hasil: hasil/takut_serakah.html + baris di kotak Sekilas tiap kartu (penanda <!--PASAR-->).
Alat belajar, bukan nasihat investasi.
"""
import bisect
import glob
import json
import math
import os
import statistics
from datetime import date

import puncak as P
import uji_backtest as U

FOLDER = os.path.dirname(os.path.abspath(__file__))
JENDELA = 756
GOL = [(20, "Takut ekstrem", "#f85149"), (40, "Takut", "#f0883e"), (60, "Netral", "#8b949e"),
       (80, "Serakah", "#7ee787"), (101, "Serakah ekstrem", "#3fb950")]
KOMP = [("lebar200", "Saham di atas MA200"), ("lebar50", "Saham di atas MA50"),
        ("hilo", "Puncak baru vs dasar baru (52 minggu)"), ("mom", "IHSG vs rata-rata 125 hari"),
        ("tenang", "Ketenangan (kebalikan gejolak IHSG)"), ("volnaik", "Porsi transaksi di saham naik")]


def golongan(v):
    return next((n, w) for b, n, w in GOL if v < b)


def ihsg(cache):
    with open(os.path.join(cache, "IHSG_15th.json"), encoding="utf-8") as f:
        b = json.load(f)
    return [(date.fromisoformat(x["t"]), x["c"]) for x in b if x["c"]]


def geser_maks(xs, n, f=max):
    """Nilai maks/min dari n elemen SEBELUM indeks i (deque monoton)."""
    from collections import deque
    out, dq = [None] * len(xs), deque()
    lebih = (lambda a, b: a >= b) if f is max else (lambda a, b: a <= b)
    for i, v in enumerate(xs):
        while dq and dq[0] < i - n:
            dq.popleft()
        out[i] = xs[dq[0]] if dq and i >= n else None
        while dq and lebih(v, xs[dq[-1]]):
            dq.pop()
        dq.append(i)
    return out


def bahan(cache):
    ih = ihsg(cache)
    tgl = [t for t, _ in ih]
    pos = {t: i for i, t in enumerate(tgl)}
    n = len(tgl)
    atas200, atas50, ada200, ada50 = [0] * n, [0] * n, [0] * n, [0] * n
    hi, lo, ada52 = [0] * n, [0] * n, [0] * n
    vn, vt = [0.0] * n, [0.0] * n
    for p in glob.glob(os.path.join(FOLDER, "hasil", "emiten", "*.html")):
        k = os.path.basename(p)[:-5]
        if k == "index":
            continue
        try:
            b = U.muat(cache, k)
        except Exception:
            continue
        c = [x["c"] for x in b]
        m200, m50 = P.ma(c, 200), P.ma(c, 50)
        hmax = geser_maks([x["h"] for x in b], 250, max)
        lmin = geser_maks([x["l"] for x in b], 250, min)
        for i, x in enumerate(b):
            j = pos.get(x["t"])
            if j is None:
                continue
            if m200[i]:
                ada200[j] += 1
                atas200[j] += c[i] > m200[i]
            if m50[i]:
                ada50[j] += 1
                atas50[j] += c[i] > m50[i]
            if hmax[i] is not None:
                ada52[j] += 1
                hi[j] += x["h"] >= hmax[i]
                lo[j] += x["l"] <= lmin[i]
            if i:
                nilai = x["v"] * x["c"]
                vt[j] += nilai
                if x["c"] > b[i - 1]["c"]:
                    vn[j] += nilai
    cl = [v for _, v in ih]
    r = [math.log(cl[i] / cl[i - 1]) if i else 0 for i in range(n)]
    ma125 = P.ma(cl, 125)
    mentah = []
    for i in range(n):
        if i < 260 or not ada200[i] or not ada52[i]:
            mentah.append(None)
            continue
        hl = statistics.mean((hi[k] - lo[k]) / ada52[k] for k in range(i - 9, i + 1) if ada52[k])
        v20 = statistics.pstdev(r[i - 19:i + 1])
        v250 = statistics.pstdev(r[i - 249:i + 1]) or 1
        vtot = sum(vt[i - 9:i + 1]) or 1
        mentah.append({"lebar200": atas200[i] / ada200[i], "lebar50": atas50[i] / (ada50[i] or 1),
                       "hilo": hl, "mom": cl[i] / ma125[i] - 1, "tenang": -v20 / v250,
                       "volnaik": sum(vn[i - 9:i + 1]) / vtot})
    return tgl, cl, mentah


def indeks(mentah):
    """Persentil tiap komponen terhadap JENDELA hari sebelumnya -> rata-rata 0-100."""
    seri = {k: [] for k, _ in KOMP}
    hasil = [None] * len(mentah)
    for i, m in enumerate(mentah):
        if m is None:
            continue
        nilai = {}
        for k, _ in KOMP:
            lalu = seri[k][-JENDELA:]
            if len(lalu) >= 250:
                nilai[k] = 100 * bisect.bisect_left(sorted(lalu), m[k]) / len(lalu)
            seri[k].append(m[k])
        if len(nilai) == len(KOMP):
            hasil[i] = {"nilai": statistics.mean(nilai.values()), "komp": nilai, "mentah": m}
    return hasil


def uji(tgl, cl, ind):
    maju = {"1 bln": 21, "3 bln": 63, "6 bln": 126, "12 bln": 250}
    per = {n: {h: [] for h in maju} for _, n, _ in GOL}
    semua = {h: [] for h in maju}
    for i, x in enumerate(ind):
        if not x:
            continue
        g = golongan(x["nilai"])[0]
        for h, d in maju.items():
            if i + d < len(cl):
                r = cl[i + d] / cl[i] - 1
                per[g][h].append(r)
                semua[h].append(r)
    hari = {g: sum(1 for x in ind if x and golongan(x["nilai"])[0] == g) for _, g, _ in GOL}
    # masa terpisah: deretan hari bergolongan sama (jeda <= 10 hari dianggap masa yang sama)
    masa = {g: 0 for _, g, _ in GOL}
    akhir = {g: -99 for _, g, _ in GOL}
    for i, x in enumerate(ind):
        if x:
            g = golongan(x["nilai"])[0]
            if i - akhir[g] > 10:
                masa[g] += 1
            akhir[g] = i
    return maju, per, semua, {g: (hari[g], masa[g]) for g in hari}


def pc(v):
    return P.pc(100 * v)


def svg(tgl, cl, ind):
    W, Ht, L, R = 900, 300, 8, 100
    awal = max(0, len(tgl) - 5 * 250)
    xs = [(i, x) for i, x in enumerate(ind) if x and i >= awal]
    if not xs:
        return ""
    n = len(tgl) - awal
    X = lambda i: L + (W - L - R) * (i - awal) / (n - 1)
    Yi = lambda v: 14 + (Ht - 150) * (1 - v / 100)
    lo, hi = min(cl[awal:]), max(cl[awal:])
    Yh = lambda v: Ht - 120 + 90 * (1 - (v - lo) / (hi - lo or 1))
    s = [f'<svg viewBox="0 0 {W} {Ht}" style="width:100%;height:auto;display:block" font-family="system-ui" font-size="12">']
    batas = 0
    for b_, nm, w in GOL:
        y1, y2 = Yi(min(b_, 100)), Yi(batas)
        s.append(f'<rect x="{L}" y="{y1:.1f}" width="{W - L - R}" height="{y2 - y1:.1f}" fill="{w}" opacity=".08"/>'
                 f'<text x="{W - R + 4}" y="{(y1 + y2) / 2 + 4:.1f}" fill="{w}" font-size="10">{nm}</text>')
        batas = b_
    s.append('<polyline fill="none" stroke="#e6edf3" stroke-width="1.3" points="'
             + " ".join(f"{X(i):.1f},{Yi(x['nilai']):.1f}" for i, x in xs) + '"/>')
    s.append(f'<text x="{L + 2}" y="{Ht - 124}" fill="#8b949e">IHSG</text>')
    s.append('<polyline fill="none" stroke="#58a6ff" stroke-width="1.2" points="'
             + " ".join(f"{X(i):.1f},{Yh(cl[i]):.1f}" for i in range(awal, len(cl))) + '"/>')
    for i in range(awal + 1, len(tgl)):
        if tgl[i].year != tgl[i - 1].year:
            s.append(f'<line x1="{X(i):.1f}" x2="{X(i):.1f}" y1="12" y2="{Ht - 24}" stroke="#30363d"/>'
                     f'<text x="{X(i):.1f}" y="{Ht - 8}" fill="#8b949e" text-anchor="middle">{tgl[i].year}</text>')
    s.append("</svg>")
    return "".join(s)


def main():
    import ringkasan as RK
    cache = U.folder_cache()
    tgl, cl, mentah = bahan(cache)
    ind = indeks(mentah)
    kini_i = max(i for i, x in enumerate(ind) if x)
    kini = ind[kini_i]
    nm, w = golongan(kini["nilai"])
    maju, per, semua, hari = uji(tgl, cl, ind)
    lalu = {lbl: ind[kini_i - d] for lbl, d in (("1 minggu lalu", 5), ("1 bulan lalu", 21), ("3 bulan lalu", 63))
            if kini_i - d >= 0 and ind[kini_i - d]}
    baris_k = "".join(
        f"<tr><td class='kiri'>{nama}</td><td><b>{kini['komp'][k]:.0f}</b></td><td class='kiri'>"
        + {"lebar200": f"{100 * kini['mentah'][k]:.0f}% saham", "lebar50": f"{100 * kini['mentah'][k]:.0f}% saham",
           "hilo": f"{100 * kini['mentah'][k]:+.1f} poin".replace(".", ","), "mom": pc(kini['mentah'][k]),
           "tenang": f"gejolak {-kini['mentah'][k]:.2f}x normal".replace(".", ","), "volnaik": f"{100 * kini['mentah'][k]:.0f}% transaksi"}[k]
        + "</td></tr>" for k, nama in KOMP)
    med = {h: statistics.median(v) for h, v in semua.items() if v}
    baris_u = ""
    for _, g, wg in GOL:
        sel = "".join(
            f"<td>{pc(statistics.median(per[g][h]))}<div class='kecil2'>naik {100 * sum(1 for r in per[g][h] if r > 0) / len(per[g][h]):.0f}%</div></td>"
            if per[g][h] else "<td>–</td>" for h in maju)
        baris_u += f"<tr><td class='kiri' style='color:{wg}'><b>{g}</b></td><td>{hari[g][0]}<div class='kecil2'>{hari[g][1]} masa</div></td>{sel}</tr>"
    baris_u += ("<tr><td class='kiri'>Semua hari</td><td>" + str(sum(h[0] for h in hari.values())) + "</td>"
                + "".join(f"<td>{pc(med[h])}</td>" for h in maju) + "</tr>")
    te, se = per["Takut ekstrem"]["12 bln"], per["Serakah ekstrem"]["12 bln"]
    kes = []
    if te and se:
        kes.append(f"12 bulan sesudah <b>takut ekstrem</b>, median IHSG {pc(statistics.median(te))} "
                   f"(naik di {100 * sum(1 for r in te if r > 0) / len(te):.0f}% hari); sesudah <b>serakah ekstrem</b> "
                   f"{pc(statistics.median(se))} (naik di {100 * sum(1 for r in se if r > 0) / len(se):.0f}% hari); "
                   f"semua hari {pc(med['12 bln'])}.")
    t3, s3 = per["Takut ekstrem"]["3 bln"], per["Serakah ekstrem"]["3 bln"]
    if t3 and s3:
        kes.append(f"3 bulan: takut ekstrem {pc(statistics.median(t3))} vs serakah ekstrem {pc(statistics.median(s3))}.")
    kes.append(f"Hari-hari berurutan dalam satu masa saling terkait: takut ekstrem hanya {hari['Takut ekstrem'][1]} masa terpisah, "
               f"serakah ekstrem {hari['Serakah ekstrem'][1]} masa, dalam ±12 tahun. Anggap ini petunjuk, bukan kepastian.")
    isi = f"""<nav><a href="index.html">&#8592; beranda</a></nav>
<h2 style="font-size:24px">Indeks Takut–Serakah BEI</h2>
<p class="redup">Buatan alat ini (tidak ada versi resmi untuk BEI), data {tgl[kini_i]:%d-%m-%Y}. Enam ukuran suasana pasar,
masing-masing dibandingkan dengan 3 tahun sebelumnya (0 = paling takut, 100 = paling serakah), lalu dirata-rata.</p>
<div class="kotak" style="border-left:5px solid {w}"><div class="kecil">SUASANA PASAR SEKARANG</div>
<h3 style="font-size:40px;margin:4px 0;color:{w}">{kini['nilai']:.0f} · {nm}</h3>
<div style="position:relative;height:14px;border-radius:7px;background:linear-gradient(90deg,#f85149,#f0883e,#8b949e,#7ee787,#3fb950)">
<div style="position:absolute;left:calc({kini['nilai']:.0f}% - 6px);top:-4px;width:12px;height:22px;background:#e6edf3;border-radius:3px"></div></div>
<p>{" · ".join(f"{k}: <b>{v['nilai']:.0f}</b> ({golongan(v['nilai'])[0]})" for k, v in lalu.items())}</p></div>
<div class="kotak"><h4>Komponen hari ini</h4><div class="gulir"><table class="kpi"><tr><th class="kiri">Ukuran</th><th>Skor 0-100</th><th class="kiri">Nilai</th></tr>{baris_k}</table></div></div>
<div class="kotak"><h4>Indeks 5 tahun (putih) dan IHSG (biru)</h4>{svg(tgl, cl, ind)}</div>
<div class="kotak analisa"><h4>Uji mundur: IHSG sesudah tiap suasana ({tgl[next(i for i, x in enumerate(ind) if x)]:%Y}–{tgl[kini_i]:%Y})</h4>
<ul class="akar">{"".join(f"<li>{x}</li>" for x in kes)}</ul>
<div class="gulir"><table class="kpi"><tr><th class="kiri">Suasana</th><th>Hari / masa</th>{"".join(f"<th>{h}</th>" for h in maju)}</tr>{baris_u}</table></div>
<p class="redup">Angka = median kenaikan IHSG sesudahnya (tanpa dividen); "naik" = persen hari yang hasilnya positif.</p></div>
<p class="kaki">Lebar pasar dihitung dari saham yang likuid hari ini (saham yang sudah delisting tidak ikut). Alat belajar, bukan nasihat investasi.</p>"""
    with open(os.path.join(FOLDER, "hasil", "takut_serakah.html"), "w", encoding="utf-8") as f:
        f.write(RK.halaman("Indeks Takut-Serakah BEI", isi))
    baris = (f'<li>Suasana pasar (Indeks Takut–Serakah BEI): <b style="color:{w}">{kini["nilai"]:.0f} · {nm}</b> '
             f'(<a href="../takut_serakah.html">lihat</a>)</li>')
    n = 0
    for p in glob.glob(os.path.join(FOLDER, "hasil", "emiten", "*.html")):
        with open(p, encoding="utf-8") as f:
            s = f.read()
        if "<!--PASAR-->" in s:
            with open(p, "w", encoding="utf-8") as f:
                f.write(s.replace("<!--PASAR-->", baris))
            n += 1
    print(f"Takut-Serakah {tgl[kini_i]}: {kini['nilai']:.0f} {nm}; ditempel ke {n} kartu.")
    for x in kes[:2]:
        print(" ", x.replace("<b>", "").replace("</b>", ""))


if __name__ == "__main__":
    main()

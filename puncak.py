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


def info_horizon(b, eps, pool):
    """Ringkasan tren berjalan untuk grafik/Sekilas: None bila tidak sedang dalam tren."""
    ep = next((p for p in eps if p["e"] is None), None)
    if not ep:
        return None
    z_now, hari = sejauh(b, ep, len(b) - 1)
    r = rentang([p for p in pool if p is not ep], ep["arah"], z_now, hari)
    out = {"ep": ep, "hari": hari, "arah": ep["arah"],
           "ekstrem": (max if ep["arah"] == 1 else min)(x["h" if ep["arah"] == 1 else "l"] for x in b[ep["s"]:])}
    if r:
        out.update({k: harga_z(ep, r[z]) for k, z in (("p10", "z10"), ("p50", "z50"), ("p90", "z90"))})
        out.update({"h10": r["h10"], "h50": r["h50"], "h90": r["h90"]})
    return out


WARNA_H = {"pendek": "#d29922", "menengah": "#bc8cff"}


def grafik(b, sk, infos):
    """Grafik gelap 1 tahun: harga, MA20, MA200, support/resistance, sebaran 1/3/6 bln, batas skenario,
    zona perkiraan puncak/dasar per horizon."""
    W, Ht, L, R = 900, 360, 8, 78
    HV = 80                       # panel volume di bawah
    hist = b[-250:]
    maju = 130
    n = len(hist) + maju
    X = lambda i: L + (W - L - R) * i / (n - 1)
    i0 = len(hist) - 1
    harga = hist[-1]["c"]
    lo_h, hi_h = min(x["l"] for x in hist), max(x["h"] for x in hist)
    vals = [lo_h, hi_h]
    if sk:
        vals += [sk["naik_t"], sk["turun_t"]] + [v["10"] for v in sk["rentang"].values()] + [v["90"] for v in sk["rentang"].values()]
    for inf in infos.values():
        if inf and "p50" in inf:
            vals += [inf["p10"], inf["p90"]]
    lo = max(min(vals) * 0.97, lo_h * 0.5)
    hi = min(max(vals) * 1.03, hi_h * 2.0)
    Y = lambda v: 16 + (Ht - 44) * (1 - (math.log(min(max(v, lo), hi)) - math.log(lo)) / (math.log(hi) - math.log(lo)))
    s = [f'<svg viewBox="0 0 {W} {Ht + HV}" style="width:100%;height:auto;display:block" font-family="system-ui" font-size="12">']
    # garis bantu harga
    for k in range(5):
        v = math.exp(math.log(lo) + (math.log(hi) - math.log(lo)) * k / 4)
        s.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#30363d"/>'
                 f'<text x="{L + 2}" y="{Y(v) - 3:.1f}" fill="#6e7681">{rp(v)}</text>')
    # pemisah hari ini
    s.append(f'<line x1="{X(i0):.1f}" x2="{X(i0):.1f}" y1="12" y2="{Ht - 28}" stroke="#6e7681" stroke-dasharray="2 3"/>'
             f'<text x="{X(i0) + 4:.1f}" y="24" fill="#8b949e">ke depan →</text>')
    if sk:
        rg = sk["rentang"]
        titik = [(0, harga, harga, harga, harga)]
        for lbl, hr in (("1 bulan", 21), ("3 bulan", 63), ("6 bulan", 126)):
            if lbl in rg:
                v = rg[lbl]
                titik.append((hr, v["10"], v["25"], v["75"], v["90"]))
        if len(titik) > 1:
            luar = [(X(i0 + d), Y(p90)) for d, _, _, _, p90 in titik] + [(X(i0 + d), Y(p10)) for d, p10, _, _, _ in reversed(titik)]
            dalam = [(X(i0 + d), Y(p75)) for d, _, _, p75, _ in titik] + [(X(i0 + d), Y(p25)) for d, _, p25, _, _ in reversed(titik)]
            s.append('<polygon fill="#58a6ff" opacity=".10" points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in luar) + '"/>')
            s.append('<polygon fill="#58a6ff" opacity=".18" points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in dalam) + '"/>')
            for d, *_ in titik[1:]:
                s.append(f'<text x="{X(i0 + d):.1f}" y="{Ht + HV - 6}" fill="#8b949e" text-anchor="middle">+{d // 21} bln</text>')
        for v, _ in sk["atas"][:2]:
            s.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#3fb950" stroke-dasharray="4 4" opacity=".55"/>'
                     f'<text x="{W - R + 4}" y="{Y(v) + 4:.1f}" fill="#3fb950">{rp(v)}</text>')
        for v, _ in sk["bawah"][:2]:
            s.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#f85149" stroke-dasharray="4 4" opacity=".55"/>'
                     f'<text x="{W - R + 4}" y="{Y(v) + 4:.1f}" fill="#f85149">{rp(v)}</text>')
        for v, w in ((sk["naik_t"], "#3fb950"), (sk["turun_t"], "#f85149")):
            s.append(f'<line x1="{X(i0):.1f}" x2="{X(i0 + 63):.1f}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{w}" stroke-width="2.5"/>')
    # bulan
    for i, x in enumerate(hist):
        if i and x["t"].month != hist[i - 1]["t"].month and x["t"].month % 2 == 1:
            s.append(f'<text x="{X(i):.1f}" y="{Ht + HV - 6}" fill="#8b949e" text-anchor="middle">{x["t"]:%m/%y}</text>')
    c_all = [x["c"] for x in b]
    for n_ma, w in ((200, WARNA_H["menengah"]), (20, WARNA_H["pendek"])):
        m = ma(c_all, n_ma)[-250:]
        s.append(f'<polyline fill="none" stroke="{w}" stroke-width="1.2" opacity=".8" points="'
                 + " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(m) if v) + '"/>')
    s.append('<polyline fill="none" stroke="#e6edf3" stroke-width="1.6" points="'
             + " ".join(f"{X(i):.1f},{Y(x['c']):.1f}" for i, x in enumerate(hist)) + '"/>')
    # awal tren + zona puncak/dasar
    geser = {"pendek": -7, "menengah": 7}
    for nama, inf in infos.items():
        if not inf:
            continue
        w = WARNA_H[nama]
        j = inf["ep"]["s"] - (len(b) - len(hist))
        if 0 <= j < len(hist):
            y = Y(hist[j]["c"])
            s.append(f'<path d="M{X(j):.1f},{y + 7:.1f} l-5,8 h10z" fill="{w}"/>' if inf["arah"] == 1 else
                     f'<path d="M{X(j):.1f},{y - 7:.1f} l-5,-8 h10z" fill="{w}"/>')
        if "p50" in inf:
            x = X(i0 + max(3, min(maju - 6, inf["h50"]))) + geser[nama]
            kata = "puncak" if inf["arah"] == 1 else "dasar"
            s.append(f'<rect x="{x - 5:.1f}" y="{min(Y(inf["p10"]), Y(inf["p90"])):.1f}" width="10" '
                     f'height="{abs(Y(inf["p10"]) - Y(inf["p90"])) + 0.5:.1f}" rx="3" fill="{w}" opacity=".35"/>'
                     f'<circle cx="{x:.1f}" cy="{Y(inf["p50"]):.1f}" r="5" fill="{w}"/>'
                     f'<line x1="{X(i0):.1f}" x2="{x:.1f}" y1="{Y(harga):.1f}" y2="{Y(inf["p50"]):.1f}" stroke="{w}" stroke-dasharray="3 3"/>'
                     f'<text x="{x + 8:.1f}" y="{Y(inf["p50"]) + 4:.1f}" fill="{w}">{kata} {nama} {rp(inf["p50"])}</text>')
    # panel volume: hijau hari naik, merah hari turun, garis = rata-rata 20 hari
    vs = [x["v"] for x in hist]
    vmax = sorted(vs)[int(0.98 * (len(vs) - 1))] or 1
    y0, y1 = Ht - 22, Ht + HV - 22
    s.append(f'<line x1="{L}" x2="{W - R}" y1="{y0 - 2}" y2="{y0 - 2}" stroke="#30363d"/>'
             f'<text x="{L + 2}" y="{y0 + 10}" fill="#6e7681">volume</text>')
    lebar = max(1.0, (W - L - R) / n * 0.8)
    for k, x in enumerate(hist):
        if k == 0:
            continue
        hgt = (y1 - y0) * min(1.0, x["v"] / vmax)
        w = "#3fb950" if x["c"] >= hist[k - 1]["c"] else "#f85149"
        s.append(f'<rect x="{X(k) - lebar / 2:.1f}" y="{y1 - hgt:.1f}" width="{lebar:.1f}" height="{hgt:.1f}" fill="{w}" opacity=".55"/>')
    r20 = [statistics.mean(vs[max(0, k - 19):k + 1]) for k in range(len(vs))]
    s.append('<polyline fill="none" stroke="#d29922" stroke-width="1.2" points="'
             + " ".join(f"{X(k):.1f},{y1 - (y1 - y0) * min(1.0, v / vmax):.1f}" for k, v in enumerate(r20)) + '"/>')
    s.append(f'<circle cx="{X(i0):.1f}" cy="{Y(harga):.1f}" r="4" fill="#e6edf3"/></svg>')
    leg = ('<div class="legenda"><i style="background:#e6edf3"></i>Harga <i style="background:#d29922"></i>MA20 / jangka pendek '
           '<i style="background:#bc8cff"></i>MA200 / jangka menengah <i style="background:#58a6ff"></i>Sebaran 1-3-6 bln '
           '<i style="background:#3fb950"></i>Resistance / batas naik / volume hari naik <i style="background:#f85149"></i>Support / batas turun / volume hari turun</div>')
    ket = ('<p class="redup">Segitiga = awal tren berjalan. Batang ke depan = perkiraan puncak/dasar akhir tren (8 dari 10 episode serupa '
           'berakhir di dalam batang, titik = median, posisinya = median waktu). Garis tebal hijau/merah = target skenario 3 bulan; '
           'area biru = sebaran harga masa lalu dari keadaan yang sama (gelap 50%, terang 80%). Panel bawah: volume harian, garis oranye = rata-rata 20 hari.</p>')
    return "".join(s) + leg + ket


def sekilas(isi_kartu, b, sk, infos):
    import re
    m = re.search(r'>(BELI bertahap|TAHAN / tunggu|JUAL / hindari)</h3>', isi_kartu)
    sinyal = m.group(1) if m else None
    warna = {"BELI bertahap": "pos", "TAHAN / tunggu": "kun", "JUAL / hindari": "neg"}.get(sinyal, "")
    harga = b[-1]["c"]
    li = ["<!--PASAR-->", "<!--SUASANA-->", "<!--TEMBUS_SK-->", "<!--DIVIDEN_SK-->", "<!--POTENSI_SK-->", "<!--MURAH_SK-->", "<!--SIKLUS_SK-->"]
    if sinyal:
        li.append(f'<li>Penilaian bisnis: <b class="{warna}">{sinyal}</b> (alasan di kotak Penilaian)</li>')
    if sk:
        p = sk.get("p", {})
        li.append(f'<li>Arah harga 3 bulan: <b>{sk["arah"]}</b>. Dalam 3 bulan, mana yang tersentuh dulu (sejarah keadaan serupa): '
                  f'<span class="pos">Rp{rp(sk["naik_t"])} ({pc(100 * (sk["naik_t"] / harga - 1))}) {p.get("Naik", "-")}%</span>, '
                  f'<span class="neg">Rp{rp(sk["turun_t"])} ({pc(100 * (sk["turun_t"] / harga - 1))}) {p.get("Turun", "-")}%</span>, '
                  f'tidak keduanya {p.get("Mendatar", "-")}%</li>')
    for nama, judul in (("menengah", "Tren menengah (bulan)"), ("pendek", "Tren pendek (minggu)")):
        inf = infos.get(nama)
        if not inf:
            li.append(f"<li>{judul}: tidak ada tren jelas</li>")
            continue
        naik = inf["arah"] == 1
        t = (f'<li>{judul}: <b class="{"pos" if naik else "neg"}">{"naik" if naik else "turun"}</b> sejak '
             f'{inf["ep"]["t_s"]:%d-%m-%Y} ({pc(100 * (harga / inf["ep"]["awal"] - 1))})')
        if "p50" in inf:
            t += (f'; perkiraan {"puncak" if naik else "dasar"} median <b>Rp{rp(inf["p50"])}</b> '
                  f'({pc(100 * (inf["p50"] / harga - 1))}), ±{inf["h50"]} hari bursa lagi; 8 dari 10: Rp{rp(inf["p10"])}–Rp{rp(inf["p90"])}')
        li.append(t + "</li>")
    li.append("<!--SEKILAS_ELLIOTT-->")
    if sk:
        a = sk["atas"][0][0] if sk["atas"] else sk["naik_t"]
        bw = sk["bawah"][0][0] if sk["bawah"] else sk["turun_t"]
        li.append(f'<li>Awasi: tembus <b class="pos">Rp{rp(a)}</b> dengan volume = tanda naik; tutup di bawah '
                  f'<b class="neg">Rp{rp(bw)}</b> = tanda turun</li>')
    return (f'<div class="kotak"><h4>Sekilas: hal terpenting</h4><ul class="akar">{"".join(li)}</ul></div><!--SINYAL_GRAFIK-->'
            f'<div class="kotak"><h4>Grafik harga 1 tahun + perkiraan</h4>{grafik(b, sk, infos)}</div>')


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
    info_k = {k: {} for k in bars}
    bagian = []
    for nama, (n_ma, miring, selesai, judul) in HORIZON.items():
        data = {k: (b, episode(b, n_ma, miring, selesai)) for k, b in bars.items()}
        pool = [ep for b, eps in data.values() for ep in eps]
        cakupan = uji(data, tgl)
        for k, (b, eps) in data.items():
            blok_k[k].append(blok(k, b, eps, pool, cakupan, judul, n_ma))
            info_k[k][nama] = info_horizon(b, eps, pool)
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
        isi = isi.replace("<!--PUNCAK-->", "".join(bl))
        if "<!--GRAFIK-->" in isi:
            import re
            m = re.search(r"<!--SK:(.*?)-->", isi)
            sk = json.loads(m.group(1).replace("- -", "--")) if m else None
            try:
                isi = isi.replace("<!--GRAFIK-->", sekilas(isi, bars[k], sk, info_k[k]))
            except Exception as ex:
                print(f"  grafik {k} gagal: {ex}")
        with open(p, "w", encoding="utf-8") as f:
            f.write(isi)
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

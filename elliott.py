"""
Pendapat kedua: Elliott Wave + Fibonacci OTOMATIS (aturan tetap, bisa diuji mundur).

1. Titik balik (zigzag): puncak/lembah dikunci setelah harga berbalik >= AMBANG (25% dari volatilitas
   tahunan saham, min 6%). Titik dikunci pada hari konfirmasinya, jadi uji mundur tidak mengintip.
2. Hitungan: dari titik-titik terakhir + ekstrem yang sedang berjalan, dicari hitungan terpanjang
   (1-2-3-4-5 lalu A-B-C) yang lolos aturan baku:
   - gelombang 2 tidak melewati awal gelombang 1;
   - gelombang 3 melewati ujung gelombang 1 dan bukan yang terpendek (bila 5 sudah ada);
   - gelombang 4 tidak masuk wilayah gelombang 1;
   - gelombang 5 melewati ujung gelombang 3; B tidak melewati ujung gelombang 5.
3. Target Fibonacci untuk gelombang yang sedang berjalan + level batal hitungan.
4. Uji mundur: (a) arah gelombang berjalan vs hasil 3 bulan; (b) target Fibonacci tersentuh vs
   target cermin di arah sebaliknya dengan jarak sama; (c) apakah pembalikan lebih sering terjadi
   dekat rasio Fibonacci (38,2/50/61,8%) daripada di rasio pembanding.
Ditempel ke kartu lewat penanda <!--ELLIOTT--> (kartu dari ringkasan.py), sesudah puncak.py.
Alat belajar, bukan nasihat investasi.
"""
import glob
import math
import os
import re
import statistics

import puncak as P
import uji_backtest as U

FOLDER = os.path.dirname(os.path.abspath(__file__))
H = 63
NAMA = ["1", "2", "3", "4", "5", "A", "B", "C"]
# rasio target (rendah, tengah, tinggi) per gelombang yang sedang berjalan
RASIO = {"2": (0.5, 0.618, 0.786), "3": (1.0, 1.618, 2.618), "4": (0.236, 0.382, 0.5),
         "5": (0.618, 1.0, 1.618), "A": (0.382, 0.5, 0.618), "B": (0.382, 0.5, 0.786), "C": (0.618, 1.0, 1.618)}
FIB = (0.382, 0.5, 0.618)
TOL = 0.025


def ambang(b):
    v = P.volatilitas([x["c"] for x in b], len(b) - 1) or 0.3
    return max(0.06, 0.25 * v)


def zigzag(b, th):
    """Titik balik terkunci: [(idx, harga, jenis +1 puncak/-1 lembah, idx_konfirmasi)]."""
    piv, arah = [], 0
    hi_i = lo_i = 0
    hi, lo = b[0]["h"], b[0]["l"]
    ek = ek_i = None
    for i, x in enumerate(b):
        if arah == 0:
            if x["h"] > hi:
                hi, hi_i = x["h"], i
            if x["l"] < lo:
                lo, lo_i = x["l"], i
            if hi >= lo * (1 + th) and hi_i > lo_i:
                piv.append((lo_i, lo, -1, i))
                arah, ek, ek_i = 1, hi, hi_i
            elif lo <= hi * (1 - th) and lo_i > hi_i:
                piv.append((hi_i, hi, 1, i))
                arah, ek, ek_i = -1, lo, lo_i
        elif arah == 1:
            if x["h"] >= ek:
                ek, ek_i = x["h"], i
            elif x["l"] <= ek * (1 - th):
                piv.append((ek_i, ek, 1, i))
                arah, ek, ek_i = -1, x["l"], i
        else:
            if x["l"] <= ek:
                ek, ek_i = x["l"], i
            elif x["h"] >= ek * (1 + th):
                piv.append((ek_i, ek, -1, i))
                arah, ek, ek_i = 1, x["h"], i
    return piv


def keadaan_pada(b, piv, t):
    """Titik terkunci sampai hari t + ekstrem berjalan (idx, harga)."""
    p = [x for x in piv if x[3] <= t]
    if not p:
        return None, None
    i0, _, jenis, _ = p[-1]
    seg = b[i0 + 1:t + 1]
    if not seg:
        return p, None
    if jenis == 1:      # sesudah puncak: sedang turun
        k = min(range(len(seg)), key=lambda j: seg[j]["l"])
        return p, (i0 + 1 + k, seg[k]["l"])
    k = max(range(len(seg)), key=lambda j: seg[j]["h"])
    return p, (i0 + 1 + k, seg[k]["h"])


def sah(pts):
    """Cek aturan baku untuk deret harga titik (titik terakhir = ekstrem berjalan)."""
    L = len(pts) - 1
    if L < 2 or L > 8:
        return False
    d = 1 if pts[1] > pts[0] else -1
    w = lambda k: abs(pts[k] - pts[k - 1])
    if L >= 2 and d * (pts[2] - pts[0]) <= 0:
        return False
    if L >= 3 and d * (pts[3] - pts[1]) <= 0:
        return False
    if L >= 4 and d * (pts[4] - pts[1]) <= 0:
        return False
    if L >= 5:
        if d * (pts[5] - pts[3]) <= 0:
            return False
        if w(3) < w(1) and w(3) < w(5):
            return False
    if L >= 7 and d * (pts[5] - pts[7]) <= 0:      # B tidak melewati ujung gelombang 5
        return False
    return True


def hitung(b, piv, t, maks_titik=9):
    """Hitungan terpanjang yang sah + target untuk gelombang berjalan."""
    p, berjalan = keadaan_pada(b, piv, t)
    if not p or not berjalan:
        return None
    titik = [(x[0], x[1]) for x in p] + [berjalan]
    pilih = None
    for s in range(max(0, len(titik) - maks_titik), len(titik) - 2):
        pts = [v for _, v in titik[s:]]
        if sah(pts):
            pilih = s
            break                       # s terkecil = hitungan terpanjang
    if pilih is None:
        return None
    pts = titik[pilih:]
    v = [x for _, x in pts]
    L = len(v) - 1
    d = 1 if v[1] > v[0] else -1
    sedang = NAMA[L - 1]
    lo, mid, hi = RASIO[sedang]
    if sedang == "2":
        ref, dasar, arah = v[1] - v[0], v[1], -1
        batal = v[0]
    elif sedang == "3":
        ref, dasar, arah, batal = v[1] - v[0], v[2], 1, v[2]
    elif sedang == "4":
        ref, dasar, arah, batal = v[3] - v[2], v[3], -1, v[1]
    elif sedang == "5":
        ref, dasar, arah, batal = v[1] - v[0], v[4], 1, v[4]
    elif sedang == "A":
        ref, dasar, arah, batal = v[5] - v[0], v[5], -1, v[5]
    elif sedang == "B":
        ref, dasar, arah, batal = v[6] - v[5], v[6], -1, v[5]   # B memantul sebagian dari A
        arah = -1
    else:   # C
        ref, dasar, arah, batal = v[6] - v[5], v[7], 1, v[7]
    # arah relatif d: gelombang searah tren (1,3,5,C searah A) vs koreksi
    if sedang == "B":
        tgt = [dasar - r * ref for r in (lo, mid, hi)]          # ref = A (bertanda), B berlawanan A
    elif sedang == "C":
        tgt = [dasar + r * ref for r in (lo, mid, hi)]          # C searah A
    elif arah == 1:
        tgt = [dasar + r * ref for r in (lo, mid, hi)]
    else:
        tgt = [dasar - r * ref for r in (lo, mid, hi)]
    tgt = [max(1.0, v) for v in tgt]          # rasio besar bisa memberi harga negatif: batasi Rp1
    naik = tgt[1] > b[t]["c"]
    return {"titik": pts, "label": NAMA[:L], "sedang": sedang, "d": d, "target": tgt, "batal": batal,
            "naik": naik, "fase": "impuls" if L <= 5 else "koreksi"}


def rasio_fib(piv):
    """Rasio retracement setiap ayunan terhadap ayunan sebelumnya (0,2-1,0)."""
    r = []
    for k in range(2, len(piv)):
        a = abs(piv[k - 1][1] - piv[k - 2][1])
        c = abs(piv[k][1] - piv[k - 1][1])
        if a > 0 and 0.2 < c / a < 1.0:
            r.append(c / a)
    return r


def dekat(rs, levels):
    return sum(1 for x in rs if any(abs(x - l) <= TOL for l in levels)) / len(rs) if rs else 0


def uji(data, tgl_idx):
    arah_ok, kena, cermin, n = 0, 0, 0, 0
    for k, (b, piv) in data.items():
        idx = {x["t"]: i for i, x in enumerate(b)}
        for t in tgl_idx:
            i = idx.get(t)
            if i is None or i + H >= len(b):
                continue
            h = hitung(b, piv, i)
            if not h:
                continue
            c = b[i]["c"]
            T = h["target"][1]
            if abs(T / c - 1) < 0.01:
                continue
            Tm = 2 * c - T
            ses = b[i + 1:i + 1 + H]
            n += 1
            arah_ok += (ses[-1]["c"] > c) == h["naik"]
            if h["naik"]:
                kena += any(x["h"] >= T for x in ses)
                cermin += any(x["l"] <= Tm for x in ses)
            else:
                kena += any(x["l"] <= T for x in ses)
                cermin += any(x["h"] >= Tm for x in ses)
    if not n:
        return None
    rs = [r for b, piv in data.values() for r in rasio_fib(piv)]
    kontrol = statistics.mean(dekat(rs, [l + s for l in FIB]) for s in (-0.08, -0.06, 0.06, 0.08))
    return {"n": n, "arah": arah_ok / n, "kena": kena / n, "cermin": cermin / n,
            "fib": dekat(rs, FIB), "kontrol": kontrol, "n_ayun": len(rs)}


def pc(v):
    return P.pc(v)


def svg(b, h):
    W, Ht, L, R = 900, 300, 8, 78
    n0 = max(0, len(b) - 400)
    hist = b[n0:]
    maju = 60
    n = len(hist) + maju
    X = lambda i: L + (W - L - R) * (i - n0) / (n - 1)
    i0 = len(b) - 1
    vals = [x["l"] for x in hist] + [x["h"] for x in hist] + h["target"] + [h["batal"]]
    lo, hi = min(vals) * 0.97, max(vals) * 1.03
    Y = lambda v: 14 + (Ht - 40) * (1 - (math.log(max(v, lo)) - math.log(lo)) / (math.log(hi) - math.log(lo)))
    s = [f'<svg viewBox="0 0 {W} {Ht}" style="width:100%;height:auto;display:block" font-family="system-ui" font-size="12">']
    for k in range(5):
        v = math.exp(math.log(lo) + (math.log(hi) - math.log(lo)) * k / 4)
        s.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#30363d"/>'
                 f'<text x="{L + 2}" y="{Y(v) - 3:.1f}" fill="#6e7681">{P.rp(v)}</text>')
    for i in range(1, len(hist)):
        if hist[i]["t"].month != hist[i - 1]["t"].month and hist[i]["t"].month % 3 == 1:
            s.append(f'<text x="{X(n0 + i):.1f}" y="{Ht - 8}" fill="#8b949e" text-anchor="middle">{hist[i]["t"]:%m/%y}</text>')
    s.append('<polyline fill="none" stroke="#6e7681" stroke-width="1" points="'
             + " ".join(f"{X(n0 + i):.1f},{Y(x['c']):.1f}" for i, x in enumerate(hist)) + '"/>')
    pts = [(i, v) for i, v in h["titik"] if i >= n0]
    s.append('<polyline fill="none" stroke="#e6edf3" stroke-width="2" points="'
             + " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in pts) + f' {X(i0):.1f},{Y(b[-1]["c"]):.1f}"/>')
    lab = ["0"] + h["label"]
    for (i, v), nm in zip(h["titik"], lab):
        if i < n0:
            continue
        atas = (nm in ("1", "3", "5", "B") and h["d"] == 1) or (nm in ("2", "4", "A", "C") and h["d"] == -1)
        if nm == "0":
            atas = h["d"] == -1
        yy = Y(v) - 9 if atas else Y(v) + 17
        akhir = nm == lab[-1]
        s.append(f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="3" fill="#e6edf3"/>'
                 f'<text x="{X(i):.1f}" y="{yy:.1f}" fill="{"#d29922" if akhir else "#e6edf3"}" text-anchor="middle" '
                 f'font-weight="700" font-size="14">{nm}{"?" if akhir else ""}</text>')
    lo_t, mid, hi_t = h["target"]
    x1, x2 = X(i0), X(i0 + maju - 4)
    s.append(f'<rect x="{x1:.1f}" y="{min(Y(lo_t), Y(hi_t)):.1f}" width="{x2 - x1:.1f}" height="{abs(Y(lo_t) - Y(hi_t)) + .5:.1f}" '
             f'fill="#d29922" opacity=".18"/><line x1="{x1:.1f}" x2="{x2:.1f}" y1="{Y(mid):.1f}" y2="{Y(mid):.1f}" stroke="#d29922" stroke-width="2"/>'
             f'<text x="{W - R + 4}" y="{Y(mid) + 4:.1f}" fill="#d29922">{P.rp(mid)}</text>'
             f'<line x1="{L}" x2="{W - R}" y1="{Y(h["batal"]):.1f}" y2="{Y(h["batal"]):.1f}" stroke="#f85149" stroke-dasharray="5 4"/>'
             f'<text x="{W - R + 4}" y="{Y(h["batal"]) + 4:.1f}" fill="#f85149">batal {P.rp(h["batal"])}</text>'
             f'<circle cx="{X(i0):.1f}" cy="{Y(b[-1]["c"]):.1f}" r="4" fill="#d29922"/></svg>')
    return "".join(s)


ARTI = {"2": "koreksi gelombang 2 (turun sementara sesudah dorongan naik pertama)",
        "3": "gelombang 3 (biasanya dorongan terkuat)", "4": "koreksi gelombang 4 (jeda sebelum dorongan terakhir)",
        "5": "gelombang 5 (dorongan terakhir, sesudahnya biasanya koreksi besar)",
        "A": "koreksi A (awal koreksi sesudah 5 gelombang selesai)", "B": "pantulan B (naik sementara di dalam koreksi)",
        "C": "koreksi C (bagian akhir koreksi)"}


def blok(kode, b, piv, hasil_uji):
    h = hitung(b, piv, len(b) - 1)
    judul = '<h4>Pendapat kedua: Elliott Wave + Fibonacci (otomatis)</h4>'
    if not h:
        return (f'<div class="kotak">{judul}<p>Tidak ada hitungan gelombang yang lolos aturan baku untuk {kode} saat ini; '
                f'Elliott tidak memberi pendapat.</p></div>')
    c = b[-1]["c"]
    lo_t, mid, hi_t = h["target"]
    tren = "naik" if h["d"] == 1 else "turun"
    sed = h["sedang"]
    arti = ARTI[sed].replace("naik pertama", "pertama")
    rasio = RASIO[sed]
    ref_nama = {"2": "gelombang 1", "3": "gelombang 1", "4": "gelombang 3", "5": "gelombang 1",
                "A": "seluruh gelombang 1-5", "B": "gelombang A", "C": "gelombang A"}[sed]
    uj = ""
    if hasil_uji:
        u = hasil_uji
        uj = (f'<p class="redup">Uji mundur hitungan otomatis ini ({u["n"]} kejadian, semua saham, 3 bulan): arah tepat '
              f'{100 * u["arah"]:.0f}% (tebakan 50%); target Fibonacci tersentuh {100 * u["kena"]:.0f}% vs target cermin di arah '
              f'sebaliknya {100 * u["cermin"]:.0f}%. Pembalikan dekat rasio 38,2/50/61,8%: {100 * u["fib"]:.0f}% ayunan vs '
              f'{100 * u["kontrol"]:.0f}% di rasio pembanding ({u["n_ayun"]} ayunan).</p>')
        if abs(u["arah"] - 0.5) < 0.04 and abs(u["kena"] - u["cermin"]) < 0.04:
            uj += ('<p><b>Kesimpulan uji: setara tebakan.</b> Di data BEI, hitungan Elliott otomatis dan level Fibonacci tidak '
                   'memprediksi lebih baik dari kebetulan. Pakai sebagai gambaran pola, bukan dasar keputusan; perkiraan '
                   'statistik di atas lolos uji kalibrasi.</p>')
    return f"""<div class="kotak">{judul}
<p>Tren gelombang besar: <b>{tren}</b>. Posisi sekarang menurut hitungan otomatis: <b>{arti}</b>, gelombang {sed}
{'naik' if h['naik'] else 'turun'} menuju target Fibonacci <b>Rp{P.rp(mid)}</b> ({pc(100 * (mid / c - 1))}; zona
Rp{P.rp(min(lo_t, hi_t))}–Rp{P.rp(max(lo_t, hi_t))} = {rasio[0]}–{rasio[2]} × {ref_nama}). Hitungan ini batal bila harga
melewati <b>Rp{P.rp(h['batal'])}</b>.</p>
{svg(b, h)}
<p class="redup">Garis putih = ayunan terkunci (zigzag, ambang ±{100 * ambang(b):.0f}%), angka = label gelombang, "?" = gelombang yang
masih berjalan; pita oranye = zona target, garis merah = batas batal. Hitungan dipilih mesin dengan aturan tetap; analis lain bisa
menghitung berbeda. Pendapat ini terpisah dari perkiraan statistik di atas.</p>{uj}</div>"""


def main():
    cache = U.folder_cache()
    kode_list = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(FOLDER, "hasil", "emiten", "*.html"))
                       if not p.endswith("index.html"))
    data = {}
    for k in kode_list:
        try:
            b = U.muat(cache, k)
        except Exception:
            continue
        data[k] = (b, zigzag(b, ambang(b)))
    hasil = uji(data, U.tanggal_uji(cache))
    n = 0
    ringkas = {}
    for k, (b, piv) in data.items():
        p = os.path.join(FOLDER, "hasil", "emiten", f"{k}.html")
        with open(p, encoding="utf-8") as f:
            isi = f.read()
        if "<!--ELLIOTT-->" not in isi:
            continue
        isi = isi.replace("<!--ELLIOTT-->", blok(k, b, piv, hasil))
        h = hitung(b, piv, len(b) - 1)
        if h:
            ringkas[k] = h
            baris = (f'<li>Pendapat kedua (Elliott otomatis): gelombang <b>{h["sedang"]}</b> '
                     f'{"naik" if h["naik"] else "turun"} menuju Rp{P.rp(h["target"][1])} '
                     f'({pc(100 * (h["target"][1] / b[-1]["c"] - 1))}); batal di Rp{P.rp(h["batal"])}</li>')
            isi = isi.replace("<!--SEKILAS_ELLIOTT-->", baris)
        with open(p, "w", encoding="utf-8") as f:
            f.write(isi)
        n += 1
    uj = os.path.join(FOLDER, "hasil", "uji_backtest.html")
    if hasil and os.path.exists(uj):
        with open(uj, encoding="utf-8") as f:
            isi = f.read()
        bag = (f'<div class="kotak"><h4>Elliott Wave + Fibonacci otomatis ({hasil["n"]} kejadian)</h4><ul class="akar">'
               f'<li>Arah gelombang berjalan vs harga 3 bulan kemudian: tepat <b>{100 * hasil["arah"]:.0f}%</b> (tebakan koin 50%).</li>'
               f'<li>Target Fibonacci (rasio tengah) tersentuh dalam 3 bulan: <b>{100 * hasil["kena"]:.0f}%</b>; target cermin '
               f'dengan jarak sama di arah sebaliknya: {100 * hasil["cermin"]:.0f}%. Kalau dua angka ini mirip, target Elliott tidak '
               f'lebih baik dari kebetulan.</li>'
               f'<li>Dari {hasil["n_ayun"]} ayunan, {100 * hasil["fib"]:.0f}% berbalik dalam ±2,5 poin dari rasio 38,2/50/61,8%, '
               f'dibanding {100 * hasil["kontrol"]:.0f}% di rasio pembanding (digeser ±6–8 poin).</li></ul>'
               f'<p class="redup">Hitungan dibuat mesin dengan aturan tetap dan titik balik yang dikunci saat itu (tanpa mengintip). '
               f'Hitungan manual analis tidak bisa diuji dengan cara ini.</p></div>')
        isi = isi.replace('<p class="kaki">Batas uji', bag + '<p class="kaki">Batas uji', 1)
        with open(uj, "w", encoding="utf-8") as f:
            f.write(isi)
    print(f"Elliott: {len(ringkas)} hitungan dari {n} kartu.")
    if hasil:
        print(f"  uji: n={hasil['n']} arah {100 * hasil['arah']:.0f}%  target {100 * hasil['kena']:.0f}% vs cermin "
              f"{100 * hasil['cermin']:.0f}%  fib {100 * hasil['fib']:.1f}% vs kontrol {100 * hasil['kontrol']:.1f}%")


if __name__ == "__main__":
    main()

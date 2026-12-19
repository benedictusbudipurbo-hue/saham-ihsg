"""
Saham berpotensi 3 / 6 / 12 bulan: skor gabungan dari faktor yang LOLOS uji mundur, dengan alasan.

Faktor (semua bisa dihitung ulang pada tanggal lampau, tanpa melihat masa depan):
  mom12  kenaikan 12 bulan tanpa bulan terakhir (momentum)
  mom3   kenaikan 3 bulan
  ma200  jarak harga dari MA200
  dd52   jarak dari puncak 52 minggu
  vol    gejolak harian 6 bulan
  yld    dividen 12 bulan terakhir / harga
  nilai  rata-rata nilai transaksi 20 hari (likuiditas)
  sek    kekuatan sektor (median kenaikan 3 bulan saham satu sektor)
Hasil yang diuji = hasil TOTAL (harga + dividen) h hari bursa ke depan dikurangi median semua saham
pada tanggal yang sama ("lebih dari saham biasa").

Cara memilih bobot (walk-forward, supaya jujur): untuk menguji tahun Y, bobot tiap faktor = rata-rata
korelasi peringkat (IC) faktor itu dengan hasil, dihitung HANYA dari kejadian yang hasilnya sudah
diketahui sebelum 1 Januari Y; faktor dipakai hanya bila t >= 2 di data latih. Skor hari ini memakai
bobot dari seluruh sejarah.

Lapisan di luar skor (tidak bisa diuji 15 tahun, jadi ditampilkan sebagai alasan/penyaring):
  - fundamental (skor laporan keuangan per industri): skor lemah (< 0) DIKELUARKAN dari unggulan
    karena di uji mundur 12 bulan 1 dari 10 kejadian ambruk ±80%;
  - arah laba kuartal (YoY), suasana pasar (Indeks Takut-Serakah) untuk konteks waktu.
Keluaran: hasil/potensi.html + baris Sekilas di kartu (<!--POTENSI_SK-->).
Alat belajar, bukan nasihat investasi.
"""
import bisect
import csv
import glob
import json
import math
import os
import statistics
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import fundamental as F
import ringkasan as RK
import sektor as SE
import takut_serakah as T
import uji_backtest as U

FOLDER = os.path.dirname(os.path.abspath(__file__))
HASIL = os.path.join(FOLDER, "hasil")
HOR = [("3 bulan", 63), ("6 bulan", 126), ("12 bulan", 250)]
FAKTOR = [("mom12", "Momentum 12 bulan"), ("mom3", "Kenaikan 3 bulan"), ("ma200", "Jarak dari MA200"),
          ("dd52", "Jarak dari puncak 52 minggu"), ("vol", "Gejolak 6 bulan"), ("yld", "Dividen 12 bulan"),
          ("nilai", "Likuiditas (nilai transaksi)"), ("sek", "Kekuatan sektor 3 bulan")]
TIAP = 21
MULAI_UJI = 2016


# ------------------------------------------------------------------ data
def muat_div(cache, kode):
    p = os.path.join(cache, f"{kode}_div.json")
    if not os.path.exists(p):
        import dividen as DV
        try:
            return DV.ambil_div(cache, kode)
        except Exception:
            return []
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def faktor_saham(b, div, tgl_uji):
    """{tanggal: {faktor: nilai, 'r': {h: hasil total}, 'c': harga}} pada tanggal uji + hari terakhir."""
    c = [x["c"] for x in b]
    dd = [date.fromisoformat(d) for d, _ in div]
    vv = [v for _, v in div]
    lg = [math.log(c[i] / c[i - 1]) if i and c[i] > 0 and c[i - 1] > 0 else 0.0 for i in range(len(c))]
    cum = [0.0]
    for x in b:
        cum.append(cum[-1] + x["c"] * x["v"])
    out = {}
    akhir = len(b) - 1
    for i, x in enumerate(b):
        if i < 260 or (x["t"] not in tgl_uji and i != akhir) or c[i] <= 0 or c[i - 252] <= 0 or c[i - 21] <= 0:
            continue
        # saham tidak aktif (harga diam di >= 30% hari dalam 6 bulan, atau Rp50 ke bawah) tidak dinilai: "gejolak rendah"-nya
        # bukan tanda tenang tapi tanda tidak ada yang bertransaksi
        if c[i] <= 50 or sum(1 for j in range(i - 119, i + 1) if c[j] == c[j - 1]) >= 36:
            continue
        ma = sum(c[i - 199:i + 1]) / 200
        hi = max(y["h"] for y in b[i - 249:i + 1])
        t0 = x["t"]
        k0, k1 = bisect.bisect_right(dd, t0 - timedelta(days=365)), bisect.bisect_right(dd, t0)
        f = {"mom12": c[i - 21] / c[i - 252] - 1, "mom3": c[i] / c[i - 63] - 1, "ma200": c[i] / ma - 1,
             "dd52": c[i] / hi - 1 if hi else None, "vol": statistics.pstdev(lg[i - 119:i + 1]),
             "yld": sum(vv[k0:k1]) / c[i], "nilai": math.log((cum[i + 1] - cum[i - 19]) / 20 + 1),
             "c": c[i], "r": {}, "buruk": {}}
        for _, h in HOR:
            if i + h < len(b):
                k2 = bisect.bisect_right(dd, b[i + h]["t"])
                f["r"][h] = (c[i + h] + sum(vv[k1:k2])) / c[i] - 1
                f.setdefault("rh", {})[h] = c[i + h] / c[i] - 1            # harga saja (untuk perkiraan harga)
                f["buruk"][h] = min(y["l"] for y in b[i + 1:i + h + 1]) / c[i] - 1
        out[t0] = f
    return out


def peringkat(xs):
    """Persentil 0..1 (rata-rata untuk nilai sama)."""
    urut = sorted(range(len(xs)), key=lambda k: xs[k])
    p = [0.0] * len(xs)
    i = 0
    while i < len(urut):
        j = i
        while j + 1 < len(urut) and xs[urut[j + 1]] == xs[urut[i]]:
            j += 1
        for k in range(i, j + 1):
            p[urut[k]] = (i + j) / 2 / max(len(xs) - 1, 1)
        i = j + 1
    return p


def korelasi(a, b):
    ma, mb = statistics.mean(a), statistics.mean(b)
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((x - mb) ** 2 for x in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb) if sa and sb else 0.0


# ------------------------------------------------------------------ uji
def penampang(data, tgl, sektor):
    """Per tanggal: daftar baris {kode, persentil faktor, hasil lebih}."""
    per_t = {}
    for k, fs in data.items():
        for t, f in fs.items():
            per_t.setdefault(t, []).append((k, f))
    hasil = {}
    for t, xs in per_t.items():
        if len(xs) < 30:
            continue
        # sektor: median mom3 per sektor
        ms = {}
        for k, f in xs:
            ms.setdefault(sektor.get(k, "?"), []).append(f["mom3"])
        ms = {s: statistics.median(v) for s, v in ms.items()}
        for k, f in xs:
            f["sek"] = ms[sektor.get(k, "?")]
        pr = {}
        for fk, _ in FAKTOR:
            ok = [i for i, (_, f) in enumerate(xs) if f.get(fk) is not None]
            pv = peringkat([xs[i][1][fk] for i in ok])
            pr[fk] = {xs[i][0]: p for i, p in zip(ok, pv)}
        lebih = {}
        for _, h in HOR:
            rs = [f["r"][h] for _, f in xs if h in f["r"]]
            if len(rs) >= 30:
                m = statistics.median(rs)
                lebih[h] = {k: f["r"][h] - m for k, f in xs if h in f["r"]}
        hasil[t] = {"pr": pr, "lebih": lebih, "f": dict(xs)}
    return hasil


def ic_tanggal(sl, fk, h):
    if h not in sl["lebih"]:
        return None
    ks = [k for k in sl["lebih"][h] if k in sl["pr"][fk]]
    if len(ks) < 30:
        return None
    return korelasi([sl["pr"][fk][k] for k in ks], peringkat([sl["lebih"][h][k] for k in ks]))


def statistik_ic(pen, tgl_list, fk, h):
    ics = [(t, ic_tanggal(pen[t], fk, h)) for t in tgl_list]
    ics = [(t, v) for t, v in ics if v is not None]
    if len(ics) < 12:
        return None
    vs = [v for _, v in ics]
    m, sd = statistics.mean(vs), statistics.pstdev(vs) or 1e-9
    n_ef = len(vs) / max(h / TIAP, 1)           # kejadian bertumpang tindih -> jumlah efektif lebih kecil
    per_th = {}
    for t, v in ics:
        per_th.setdefault(t.year, []).append(v)
    th_pos = sum(1 for v in per_th.values() if statistics.mean(v) > 0) / len(per_th)
    return {"ic": m, "t": m / sd * math.sqrt(n_ef), "n": len(vs), "th_pos": th_pos, "th": len(per_th)}


TANPA = {"nilai": "tidak dipakai: saham kecil terlihat lebih baik karena saham kecil yang bangkrut/delisting tidak ada di data"}


def bobot_dari(pen, tgl_latih, h):
    """Faktor dipilih dari uji 3 bulan (data terbanyak): |t| >= 1,5 dan searah di >= 60% tahun. Bobot untuk jangka h =
    IC faktor itu pada jangka h, hanya bila arahnya sama dengan di 3 bulan (pola yang konsisten lintas jangka)."""
    w = {}
    for fk, _ in FAKTOR:
        if fk in TANPA:
            continue
        s3 = statistik_ic(pen, tgl_latih, fk, 63)
        if not s3 or abs(s3["t"]) < 1.5:
            continue
        searah = s3["th_pos"] if s3["ic"] > 0 else 1 - s3["th_pos"]
        if searah < 0.6:
            continue
        sh = s3 if h == 63 else statistik_ic(pen, tgl_latih, fk, h)
        if sh and sh["ic"] * s3["ic"] > 0:
            w[fk] = sh["ic"]
    return w


def skor(sl, k, w):
    return sum(wv * (sl["pr"][fk].get(k, 0.5) - 0.5) for fk, wv in w.items())


def uji_gabungan(pen, tgl_all, h):
    """Walk-forward per tahun: bobot dari kejadian yang sudah selesai sebelum tahun uji."""
    hari_h = timedelta(days=int(h * 1.45))
    kej = []          # (tanggal, desil 0..9, lebih, total, buruk)
    per_th = {}
    for th in sorted({t.year for t in tgl_all}):
        if th < MULAI_UJI:
            continue
        awal = date(th, 1, 1)
        latih = [t for t in tgl_all if t + hari_h < awal]
        w = bobot_dari(pen, latih, h)
        if not w:
            continue
        for t in [t for t in tgl_all if t.year == th]:
            sl = pen[t]
            if h not in sl["lebih"]:
                continue
            ks = list(sl["lebih"][h])
            sk = [skor(sl, k, w) for k in ks]
            pr = peringkat(sk)
            for k, p in zip(ks, pr):
                d = min(int(p * 10), 9)
                f = sl["f"][k]
                # z = kenaikan harga (log) dibagi gejolak saham itu selama h hari -> bisa dipakai untuk saham lain
                z = math.log(max(1 + f["rh"][h], 0.01)) / (f["vol"] * math.sqrt(h)) if f["vol"] else 0
                kej.append((t, d, sl["lebih"][h][k], f["r"][h], f["buruk"][h], z))
                per_th.setdefault(th, {}).setdefault(d, []).append(sl["lebih"][h][k])
    desil = {}
    for d in range(10):
        xs = [x for x in kej if x[1] == d]
        if xs:
            bur = sorted(x[4] for x in xs)
            desil[d] = {"n": len(xs), "lebih": statistics.median(x[2] for x in xs), "tot": statistics.median(x[3] for x in xs),
                        "untung": sum(1 for x in xs if x[3] > 0) / len(xs), "buruk": bur[len(bur) // 10],
                        "rata_lebih": statistics.mean(x[2] for x in xs)}
            zz = sorted(x[5] for x in xs)
            desil[d]["z"] = (zz[len(zz) // 10], zz[len(zz) // 4], zz[len(zz) // 2], zz[3 * len(zz) // 4], zz[9 * len(zz) // 10])
    tahun = {th: (statistics.median(v.get(9, [0])) if v.get(9) else None,
                  statistics.median(v.get(0, [0])) if v.get(0) else None) for th, v in per_th.items()}
    return desil, tahun


# ------------------------------------------------------------------ alasan
KATA = {
    "mom12": lambda v: f"naik {RK.pct(100 * v)} dalam 12 bulan (tanpa bulan terakhir)",
    "mom3": lambda v: f"harga {RK.pct(100 * v)} dalam 3 bulan",
    "ma200": lambda v: f"harga {RK.pct(100 * v)} dari MA200",
    "dd52": lambda v: f"harga {RK.pct(100 * v)} dari puncak 52 minggu",
    "vol": lambda v: f"gejolak harian {100 * v:.1f}%".replace(".", ","),
    "yld": lambda v: f"dividen 12 bulan {100 * v:.1f}%".replace(".", ","),
    "nilai": lambda v: f"transaksi ±Rp{math.exp(v) / 1e9:,.1f} M/hari".replace(",", "#").replace(".", ",").replace("#", "."),
    "sek": lambda v: f"sektornya {RK.pct(100 * v)} dalam 3 bulan",
}


def alasan(sl, k, w):
    sumb = sorted(((wv * (sl["pr"][fk].get(k, 0.5) - 0.5), fk) for fk, wv in w.items()), reverse=True)
    f = sl["f"][k]
    kap = lambda t: t[0].upper() + t[1:]
    plus = [kap(KATA[fk](f[fk])) for v, fk in sumb if v > 0.002][:3]
    minus = [kap(KATA[fk](f[fk])) for v, fk in reversed(sumb) if v < -0.002][:2]
    return plus, minus


def fundamental_kini(cache, kode, harga, sektor_, profil):
    try:
        with open(os.path.join(cache, f"{kode}_fund.json"), encoding="utf-8") as f:
            fd = json.load(f)
        n = F.nilai_fundamental(fd, harga, sektor_, profil)
    except Exception:
        n = None
    yoy = None
    p = os.path.join(FOLDER, "arsip_kuartal", f"{kode}.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            a = json.load(f)
        ni = dict(RK.kuartal_bersih(sorted((a.get("NetIncomeCommonStockholders") or {}).items())))
        if ni:
            d = max(ni)
            lalu = f"{int(d[:4]) - 1}{d[4:]}"
            if lalu in ni and ni[lalu] > 0:
                yoy = (d, ni[d] / ni[lalu] - 1)
    return n, yoy


# ------------------------------------------------------------------ main
def main():
    cache = U.folder_cache()
    tgl_ih = [t for t, _ in T.ihsg(cache)]
    tgl_uji = set(tgl_ih[260::TIAP])
    kode = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(HASIL, "emiten", "*.html"))
                  if not p.endswith("index.html"))
    nama, sektor, profil, sek_asli = {}, {}, {}, {}
    with open(os.path.join(FOLDER, "daftar_emiten.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            nama[r["kode"]], sek_asli[r["kode"]] = r["nama"], r["sektor"]
            profil[r["kode"]] = SE.profil_untuk(r["kode"], r["nama"], r["sektor"])
            sektor[r["kode"]] = "Bank" if profil[r["kode"]] == "bank" else r["sektor"]

    def satu(k):
        try:
            return k, faktor_saham(U.muat(cache, k), muat_div(cache, k), tgl_uji)
        except Exception as ex:
            print(f"  {k}: gagal ({ex})")
            return k, None

    with ThreadPoolExecutor(6) as ex:
        data = {k: v for k, v in ex.map(satu, kode) if v}
    pen = penampang(data, tgl_uji, sektor)
    tgl_all = sorted(t for t in pen if t in tgl_uji)
    t_kini = max(pen)
    sl_kini = pen[t_kini]

    # pasar
    tgl_p, cl_p, mentah = T.bahan(cache)
    ind = T.indeks(mentah)
    ki = max(i for i, x in enumerate(ind) if x)
    nm_pasar, w_pasar = T.golongan(ind[ki]["nilai"])
    _, per_p, semua_p, _ = T.uji(tgl_p, cl_p, ind)
    pasar = {}
    for lbl, h in HOR:
        kunci = {"3 bulan": "3 bln", "6 bulan": "6 bln", "12 bulan": "12 bln"}[lbl]
        xs = per_p[nm_pasar].get(kunci) or []
        pasar[h] = (statistics.median(xs) if xs else None, sum(1 for r in xs if r > 0) / len(xs) if xs else None,
                    statistics.median(semua_p[kunci]) if semua_p.get(kunci) else None)

    hasil_h = {}
    for lbl, h in HOR:
        stat = {fk: statistik_ic(pen, tgl_all, fk, h) for fk, _ in FAKTOR}
        desil, tahun = uji_gabungan(pen, tgl_all, h)
        selesai = [t for t in tgl_all if t + timedelta(days=int(h * 1.45)) < t_kini]
        w = bobot_dari(pen, selesai, h)
        ks = [k for k in sl_kini["f"]]
        sk = {k: skor(sl_kini, k, w) for k in ks}
        pr = dict(zip(ks, peringkat([sk[k] for k in ks])))
        hasil_h[h] = {"f_kini": sl_kini["f"], "lbl": lbl, "stat": stat, "desil": desil, "tahun": tahun, "w": w, "sk": sk, "pr": pr}
        print(f"{lbl}: bobot {', '.join(f'{fk} {v:+.3f}' for fk, v in w.items())}")
        for d in (9, 8, 5, 0):
            if d in desil:
                x = desil[d]
                print(f"   desil {d + 1:2}: lebih {100 * x['lebih']:+5.1f}%  total {100 * x['tot']:+5.1f}%  untung {100 * x['untung']:.0f}%"
                      f"  buruk10 {100 * x['buruk']:+.0f}%  n={x['n']}")
        top_th = [v[0] for v in tahun.values() if v[0] is not None]
        if top_th:
            print(f"   desil teratas > saham biasa di {sum(1 for v in top_th if v > 0)}/{len(top_th)} tahun uji")

    # fundamental kini + daftar unggulan
    fund = {}
    for k in sl_kini["f"]:
        fund[k] = fundamental_kini(cache, k, sl_kini["f"][k]["c"], sek_asli.get(k, ""), profil.get(k, "umum"))
    tulis_halaman(hasil_h, sl_kini, fund, nama, sektor, pasar, nm_pasar, w_pasar, ind[ki]["nilai"], t_kini)
    tempel(hasil_h, fund)


def label_f(n):
    if not n:
        return None, "laporan tidak tersedia"
    s = n["f_skor"]
    return s, ("kuat" if s >= 4 else "baik" if s >= 2 else "netral" if s >= 0 else "lemah") + f" (skor {s:+d})"


def kartu_baris(k, h, H_, sl, fund, nama, sektor, no):
    plus, minus = alasan(sl, k, H_["w"])
    d = min(int(H_["pr"][k] * 10), 9)
    x = H_["desil"].get(d)
    n, yoy = fund.get(k, (None, None))
    s, lf = label_f(n)
    ff = []
    if n:
        ff.append(f"Fundamental {lf}" + (": " + "; ".join(n["f_alasan"][:2]) if n.get("f_alasan") else ""))
    if yoy:
        ff.append(f"Laba bersih kuartal {yoy[0][5:7]}/{yoy[0][:4]} {RK.pct(100 * yoy[1])} dibanding kuartal sama tahun lalu")
    sej = (f"Dulu, saham di desil skor ini: {H_['lbl']} kemudian median {RK.pct(100 * x['lebih'])} di atas saham biasa, "
           f"hasil total {RK.pct(100 * x['tot'])}, untung {100 * x['untung']:.0f}%, 1 dari 10 sempat turun {RK.pct(100 * x['buruk'])}."
           if x else "")
    harga = ""
    if x and x.get("z") and sl["f"][k]["vol"]:
        c0, v = sl["f"][k]["c"], sl["f"][k]["vol"] * math.sqrt(h)
        q = [c0 * math.exp(z * v) for z in x["z"]]
        harga = (f"<div class='potharga'>Perkiraan harga {H_['lbl']} lagi (dari Rp{RK.ribu(c0)}): median <b>Rp{RK.ribu(q[2])}</b> "
                 f"({RK.pct(100 * (q[2] / c0 - 1))}); separuh kejadian Rp{RK.ribu(q[1])}–Rp{RK.ribu(q[3])}; "
                 f"8 dari 10 Rp{RK.ribu(q[0])}–Rp{RK.ribu(q[4])} ({RK.pct(100 * (q[0] / c0 - 1))} s.d. {RK.pct(100 * (q[4] / c0 - 1))}).</div>")
    li = "".join(f"<li class='plus'>{e}</li>" for e in plus) + "".join(f"<li class='minus'>{e}</li>" for e in minus) + \
        "".join(f"<li>{e}</li>" for e in ff)
    return (f"<tr><td>{no}</td><td class='kiri'><a href='emiten/{k}.html'><b>{k}</b></a><div class='kecil2'>{RK.e(nama.get(k, ''))}"
            f" · {RK.e(sektor.get(k, ''))}</div></td><td><b>{100 * H_['pr'][k]:.0f}</b></td>"
            f"<td class='kiri'>{harga}<ul class='akar'>{li}</ul><div class='redup'>{sej}</div></td></tr>")


def tulis_halaman(hasil_h, sl, fund, nama, sektor, pasar, nm_pasar, w_pasar, nilai_pasar, t_kini):
    tab, bag = [], []
    for lbl, h in HOR:
        H_ = hasil_h[h]
        if not H_["w"]:
            bag.append(f"<div class='kotak'><h4>{lbl}</h4><p>Tidak ada faktor yang lolos uji untuk jangka ini.</p></div>")
            continue
        kand = sorted(H_["sk"], key=lambda k: -H_["sk"][k])
        unggul, keluar = [], []
        for k in kand:
            s, _ = label_f(fund.get(k, (None, None))[0])
            (keluar if s is not None and s < 0 else unggul).append(k)
        baris = "".join(kartu_baris(k, h, H_, sl, fund, nama, sektor, i + 1) for i, k in enumerate(unggul[:20]))
        bob = ", ".join(f"{dict(FAKTOR)[fk]} ({'lebih tinggi lebih baik' if v > 0 else 'lebih rendah lebih baik'})"
                        for fk, v in sorted(H_["w"].items(), key=lambda x: -abs(x[1])))
        st = "".join(
            f"<tr><td class='kiri'>{nmf}</td><td>{s['ic']:+.3f}</td><td>{s['t']:+.1f}</td><td>{100 * s['th_pos']:.0f}% dari {s['th']}</td>"
            f"<td class='kiri'>{'dipakai' if fk in H_['w'] else TANPA.get(fk, '–')}</td></tr>".replace(".", ",") if s else ""
            for fk, nmf in FAKTOR for s in [H_["stat"][fk]])
        ds = "".join(f"<tr><td class='kiri'>{d + 1}{' (skor tertinggi)' if d == 9 else ' (terendah)' if d == 0 else ''}</td><td>{x['n']}</td>"
                     f"<td>{RK.pct(100 * x['lebih'])}</td><td>{RK.pct(100 * x['tot'])}</td><td>{100 * x['untung']:.0f}%</td>"
                     f"<td>{RK.pct(100 * x['buruk'])}</td></tr>" for d, x in sorted(H_["desil"].items(), reverse=True))
        th = "".join(f"<td>{RK.pct(100 * v[0]) if v[0] is not None else '–'}</td>" for _, v in sorted(H_["tahun"].items()))
        thh = "".join(f"<th>{t}</th>" for t in sorted(H_["tahun"]))
        top = [v[0] for v in H_["tahun"].values() if v[0] is not None]
        x9, x0 = H_["desil"].get(9), H_["desil"].get(0)
        kes = ""
        if x9 and x0:
            kes = (f"Uji jujur (bobot hanya dari masa lalu): 10% saham berskor tertinggi {lbl} kemudian median "
                   f"<b>{RK.pct(100 * x9['lebih'])}</b> di atas saham biasa (10% terendah {RK.pct(100 * x0['lebih'])}); "
                   f"menang dari saham biasa di {sum(1 for v in top if v > 0)} dari {len(top)} tahun uji.")
        pm, pn, pa = pasar[h]
        konteks = (f"Suasana pasar sekarang <b style='color:{w_pasar}'>{nilai_pasar:.0f} · {nm_pasar}</b>. Dulu dalam suasana ini, IHSG "
                   f"{lbl} kemudian median {RK.pct(100 * pm)} (naik {100 * pn:.0f}%); semua hari {RK.pct(100 * pa)}."
                   if pm is not None else "")
        tab.append(f"<a href='#h{h}'>{lbl}</a>")
        bag.append(f"""<div class="kotak" id="h{h}"><h4>Berpotensi {lbl} ke depan</h4>
<p>{kes}</p><p>{konteks}</p>
<p class="redup">Faktor yang dipakai (lolos uji untuk jangka ini): {bob}. Saham dengan fundamental <b>lemah</b> ({len(keluar[:999])} saham) dikeluarkan dari daftar.</p>
<div class="gulir"><table class="kpi"><tr><th>#</th><th class="kiri">Saham</th><th>Skor (0–100)</th><th class="kiri">Alasan (hijau = mendukung, merah = menahan)</th></tr>{baris}</table></div>
<details><summary class="redup">Uji mundur skor {lbl} per desil dan per tahun</summary>
<div class="gulir"><table class="kpi"><tr><th class="kiri">Desil skor</th><th>n</th><th>vs saham biasa</th><th>Hasil total</th><th>Untung</th><th>10% terburuk</th></tr>{ds}</table></div>
<p class="redup">Desil teratas vs saham biasa per tahun uji:</p><div class="gulir"><table class="kpi"><tr>{thh}</tr><tr>{th}</tr></table></div>
<div class="gulir"><table class="kpi"><tr><th class="kiri">Faktor</th><th>IC rata-rata</th><th>t</th><th>Tahun searah</th><th>Status</th></tr>{st}</table></div>
<p class="redup">IC = korelasi peringkat faktor dengan hasil sesudahnya pada tanggal yang sama (0 = tak berguna; positif = lebih tinggi lebih baik).
t memperhitungkan kejadian yang bertumpang tindih. Faktor dipilih dari uji 3 bulan (|t| ≥ 1,5 dan searah di ≥ 60% tahun) dan dipakai
untuk 6/12 bulan bila arahnya sama.</p></details></div>""")
    isi = f"""<nav><a href="index.html">&#8592; beranda</a> · <a href="emiten/index.html">semua saham</a> · {' · '.join(tab)}</nav>
<h1>Saham berpotensi 3, 6, dan 12 bulan</h1>
<p class="redup">Data {t_kini.strftime('%d-%m-%Y')}. Skor gabungan dari faktor yang lolos uji mundur 15 tahun ({len(sl['f'])} saham), bobot dihitung
ulang tiap hari dari sejarah. Alasan tiap saham = faktor yang paling menaikkan dan menurunkan skornya, ditambah fundamental dan arah laba.</p>
<div class="kotak analisa"><h4>Cara membaca</h4><ul class="akar">
<li>Skor 0–100 = peringkat saham dibanding semua saham hari ini untuk jangka itu (100 = paling cocok dengan pola yang dulu menang).</li>
<li>Angka "dulu" = hasil nyata saham dengan skor serupa di masa lalu, termasuk dividen. Itu median: separuh kejadian lebih buruk.</li>
<li>Selisih dengan saham biasa kecil dibanding naik-turun harga; satu saham bisa jatuh dalam. Sebar ke banyak saham, bukan satu.</li>
<li>Perkiraan harga = sebaran kenaikan harga (tanpa dividen) saham berskor serupa di masa lalu, disesuaikan dengan gejolak saham
itu sendiri; median berarti separuh kejadian di bawahnya, dan rentang 8 dari 10 sengaja lebar karena memang begitu kenyataannya.</li>
<li>Berita, laporan baru dan kejadian luar biasa tidak masuk skor. Cek kartu saham dan pengumuman resmi.</li></ul></div>
{''.join(bag)}
<p class="redup">Saham yang sudah delisting tidak ikut uji (hasil sedikit terlalu bagus). Saya bukan penasihat berlisensi; ini keluaran aturan
yang sama untuk semua saham, bukan saran untuk keadaan keuanganmu. Alat belajar, bukan nasihat investasi.</p>"""
    gaya = ("<style>a{color:#58a6ff}.kpi td.kiri,.kpi td.kiri *{text-align:left}li.plus{color:#7ee787}li.minus{color:#ff7b72}.potharga{background:#161b22;border:1px solid #30363d;"
            "border-radius:6px;padding:6px 8px;margin:2px 0 6px}</style>")
    with open(os.path.join(HASIL, "potensi.html"), "w", encoding="utf-8") as f:
        f.write(RK.halaman("Saham berpotensi", gaya + isi))


def tempel(hasil_h, fund):
    n = 0
    for p in glob.glob(os.path.join(HASIL, "emiten", "*.html")):
        k = os.path.basename(p)[:-5]
        with open(p, encoding="utf-8") as f:
            s = f.read()
        if "<!--POTENSI_SK-->" not in s:
            continue
        bag = []
        for lbl, h in HOR:
            H_ = hasil_h[h]
            if k in H_["pr"] and H_["w"]:
                d = min(int(H_["pr"][k] * 10), 9)
                x, f0 = H_["desil"].get(d), H_.get("f_kini", {}).get(k)
                med = ""
                if x and x.get("z") and f0 and f0["vol"]:
                    med = f" (median {RK.pct(100 * (math.exp(x['z'][2] * f0['vol'] * math.sqrt(h)) - 1))})"
                bag.append(f"{lbl} <b>{100 * H_['pr'][k]:.0f}</b>{med}")
        sf, _ = label_f(fund.get(k, (None, None))[0])
        cat = " (fundamental lemah: tidak masuk daftar unggulan)" if sf is not None and sf < 0 else ""
        baris = (f"<li>Skor potensi (0–100, <a href='../potensi.html'>lihat daftar</a>): {' · '.join(bag)}{cat}</li>" if bag else "")
        s = s.replace("<!--POTENSI_SK-->", baris)
        with open(p, "w", encoding="utf-8") as f:
            f.write(s)
        n += 1
    print(f"Skor potensi ditempel ke {n} kartu; hasil/potensi.html.")


if __name__ == "__main__":
    main()

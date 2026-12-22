"""Pola 15 tahun IHSG dihubungkan dengan peristiwa (aturan bursa, MSCI, pemeringkat, geopolitik, kebijakan) dan instrumen lain.

Aturan uji ditulis lebih dulu di PROTOKOL_pola.txt. Bagian A dan B = pelajaran sejarah (deskriptif), bagian C = pola yang diuji
latih 2011-2018 / uji 2019-2026. Tanggal peristiwa di peristiwa.csv diisi dari ingatan dan wajib dicek ke sumber resmi.
Alat belajar, bukan nasihat investasi.
"""
import bisect, csv, glob, json, math, os, statistics, sys
from datetime import date

FOLDER = os.path.dirname(os.path.abspath(__file__))
LATIH = "2019"


SIMBOL = {"spx": "^GSPC", "vix": "^VIX", "dxy": "DX-Y.NYB", "eido": "EIDO", "hsi": "^HSI", "batubara": "MTF=F"}


def cache_terbaru():
    """Folder cache terbaru yang berisi IHSG; seri tambahan (S&P, VIX, EIDO, ...) diunduh dari Yahoo bila belum ada."""
    import time, urllib.parse, urllib.request
    from datetime import datetime, timezone
    xs = sorted(d for d in glob.glob(os.path.join(FOLDER, "cache", "20*")) if os.path.exists(os.path.join(d, "IHSG_15th.json"))
                and os.path.exists(os.path.join(d, "MAKRO_usd.json")))
    if not xs:
        return None
    def akhir(d):
        try:
            return json.load(open(os.path.join(d, "IHSG_15th.json")))[-1]["t"]
        except Exception:
            return ""
    c = max(xs, key=lambda d: (akhir(d), d))    # IHSG paling baru (unduhan pagi kadang berhenti di hari sebelumnya)
    for k, sim in SIMBOL.items():
        p = os.path.join(c, f"POLA_{k}.json")
        if os.path.exists(p):
            continue
        u = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sim)}"
             f"?period1=1262304000&period2={int(time.time())}&interval=1d")
        for coba in range(3):
            try:
                with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40) as f:
                    r = json.load(f)["chart"]["result"][0]
                break
            except Exception as ex:
                if coba == 2:
                    print(f"Pola: {sim} gagal diunduh ({ex}); pakai berkas lama bila ada.")
                    lama = sorted(glob.glob(os.path.join(FOLDER, "cache", "20*", f"POLA_{k}.json")))
                    if lama:
                        import shutil
                        shutil.copy(lama[-1], p)
                    r = None
                time.sleep(3)
        if r:
            g = r["meta"].get("gmtoffset", 0); q = r["indicators"]["quote"][0]
            d = [[datetime.fromtimestamp(t + g, timezone.utc).date().isoformat(), o, cc]
                 for t, o, cc in zip(r["timestamp"], q["open"], q["close"]) if cc]
            json.dump(d, open(p, "w"))
    return c


def seri(cache, nama, kolom=2):
    """{tanggal: nilai} dari POLA_*.json ([t, buka, tutup]) atau MAKRO_*.json ([t, tutup])."""
    p = os.path.join(cache, nama)
    d = json.load(open(p, encoding="utf-8"))
    return {x[0]: x[kolom if len(x) > 2 else 1] for x in d if x[-1]}


def muat_saham(cache):
    sek = {}
    with open(os.path.join(FOLDER, "daftar_emiten.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            sek[r["kode"]] = r["sektor"]
    out = {}
    for p in glob.glob(os.path.join(cache, "*_15th.json")):
        k = os.path.basename(p)[:-10]
        if k in ("IHSG",) or k not in sek:
            continue
        try:
            b = [x for x in json.load(open(p)) if x.get("c")]
        except Exception:
            continue
        if len(b) < 260:
            continue
        val, nilai = [], {}
        for i, x in enumerate(b):
            bisect.insort(val, (x.get("v") or 0) * x["c"])
            if i >= 60:
                y = b[i - 60]
                val.pop(bisect.bisect_left(val, (y.get("v") or 0) * y["c"]))
            nilai[x["t"]] = val[len(val) // 2]
        out[k] = {"t": [x["t"] for x in b], "c": [x["c"] for x in b], "o": [x.get("o") for x in b], "nilai": nilai, "sek": sek[k]}
    return out


def tstat(xs):
    """xs = [(tanggal, nilai)] -> rata-rata, t dengan galat dikelompokkan per tanggal."""
    if len(xs) < 3:
        return (sum(v for _, v in xs) / len(xs) if xs else 0), 0
    m = sum(v for _, v in xs) / len(xs)
    byt = {}
    for t, v in xs:
        byt[t] = byt.get(t, 0) + v - m
    se = math.sqrt(sum(z * z for z in byt.values())) / len(xs)
    return m, (m / se if se else 0)


def tstat_tumpang(xs, h):
    """Untuk hasil h hari yang tumpang tindih di deret IHSG: t dikoreksi kasar dengan akar h."""
    m, t = tstat(xs)
    return m, t / math.sqrt(max(h, 1)) if len(set(a for a, _ in xs)) == len(xs) else t


# ------------------------------------------------------------------ A. episode
def zigzag(C, ambang=0.10):
    """Titik balik: harga berbalik >= ambang dari ekstrem terakhir."""
    piv, tren, hi, lo = [], None, 0, 0
    for i, c in enumerate(C):
        if tren != "turun" and c > C[hi]:
            hi = i
        if tren != "naik" and c < C[lo]:
            lo = i
        if tren != "turun" and c <= C[hi] * (1 - ambang):
            if tren is None and lo < hi:
                piv.append(lo)
            piv.append(hi); tren, lo = "turun", i
        elif tren != "naik" and c >= C[lo] * (1 + ambang):
            if tren is None and hi < lo:
                piv.append(hi)
            piv.append(lo); tren, hi = "naik", i
    piv.append(hi if tren == "naik" else lo)
    return sorted(set(piv))


def bagian_a(T, C, saham, peris, mak):
    piv = zigzag(C)
    eps = []
    for a, b in zip(piv, piv[1:]):
        g = C[b] / C[a] - 1
        if g > -0.10 and g < 0.20:
            continue
        e = {"arah": "turun" if g < 0 else "naik", "awal": T[a], "akhir": T[b], "gerak": g, "hari": b - a}
        if g < 0:
            pul = next((j for j in range(b, len(C)) if C[j] >= C[a]), None)
            e["pulih"] = (pul - b) if pul else None
        lo, hi = T[max(0, a - 10)], T[min(len(T) - 1, b + 5)]
        e["peristiwa"] = [p["peristiwa"] for p in peris if lo <= p["tanggal"] <= hi]
        for k, d in mak.items():
            x0, x1 = nilai_pada(d, T[a]), nilai_pada(d, T[b])
            e[k] = (x1 / x0 - 1) if x0 and x1 else None
        per = {}
        for s in saham.values():
            try:
                i0, i1 = s["t"].index(T[a]), s["t"].index(T[b])
            except ValueError:
                continue
            if s["nilai"].get(T[a], 0) >= 1e9:
                per.setdefault(s["sek"], []).append(s["c"][i1] / s["c"][i0] - 1)
        e["sektor"] = sorted(((k, statistics.median(v), len(v)) for k, v in per.items() if len(v) >= 5), key=lambda z: -z[1])
        eps.append(e)
    return eps


def nilai_pada(d, t):
    """nilai terakhir pada atau sebelum t (d = dict tanggal->nilai, kunci terurut disimpan di d['_k'])."""
    ks = d["_k"]
    i = bisect.bisect_right(ks, t) - 1
    return d[ks[i]] if i >= 0 else None


# ------------------------------------------------------------------ B. peristiwa
def bagian_b(T, C, saham, peris):
    idx = {t: i for i, t in enumerate(T)}
    JEN = [("-20..-1", -20, -1), ("hari 0", 0, 0), ("+1..+5", 1, 5), ("+1..+20", 1, 20), ("+1..+60", 1, 60), ("+1..+250", 1, 250)]
    def gerak(i, a, b):
        if a == 0 and b == 0:
            return C[i] / C[i - 1] - 1 if i else None
        lo, hi = i + a - (1 if a < 0 else 0), i + b
        if a < 0:
            lo, hi = i + a - 1, i - 1
        else:
            lo, hi = i, i + b
        return C[hi] / C[lo] - 1 if lo >= 0 and hi < len(C) else None
    biasa = {}
    for nm, a, b in JEN:
        xs = [gerak(i, a, b) for i in range(260, len(C))]
        xs = [x for x in xs if x is not None]
        biasa[nm] = (statistics.mean(xs), statistics.median(xs), sum(x > 0 for x in xs) / len(xs))
    besar_kecil = {}
    hasil = []
    for p in peris:
        i = bisect.bisect_left(T, p["tanggal"])
        if i >= len(T) or i < 21:
            continue
        r = dict(p, hari0=T[i])
        for nm, a, b in JEN:
            r[nm] = gerak(i, a, b)
        # saham besar vs kecil sesudah peristiwa (0..+20, 0..+60), dikurangi IHSG
        if p["kategori"] in ("kejutan_global", "aturan_bursa", "msci", "ekonomi_dalam"):
            pool = [(s["nilai"].get(T[i - 1], 0), s) for s in saham.values() if T[i - 1] in s["nilai"] and s["nilai"][T[i - 1]] >= 2e8]
            pool.sort(key=lambda z: -z[0])
            if len(pool) >= 60:
                bes, kec = pool[:20], pool[-max(20, len(pool) // 5):]
                for h in (20, 60):
                    if i + h >= len(T):
                        continue
                    def med(g):
                        xs = []
                        for _, s in g:
                            try:
                                j0, j1 = s["t"].index(T[i - 1]), s["t"].index(T[i + h])
                                xs.append(s["c"][j1] / s["c"][j0] - 1)
                            except ValueError:
                                pass
                        return statistics.median(xs) if xs else None
                    mb, mk = med(bes), med(kec)
                    ih = C[i + h] / C[i - 1] - 1
                    if mb is not None and mk is not None:
                        r[f"besar{h}"], r[f"kecil{h}"] = mb - ih, mk - ih
        hasil.append(r)
    return hasil, biasa, JEN


# ------------------------------------------------------------------ C. pola yang diuji
def gabung(T, d):
    """deret d (dict) diselaraskan ke tanggal T: nilai terakhir pada atau sebelum hari itu."""
    return [nilai_pada(d, t) for t in T]


def bagian_c(T, C, saham, sr):
    out = {}
    n = len(T)
    b3 = T[-756]                      # jendela 3 tahun terakhir (uji ulang berkala: pola bisa hilang/muncul)
    per = lambda t: (["latih"] if t < LATIH else ["uji"]) + (["3th"] if t >= b3 else [])
    PER = ("latih", "uji", "3th")
    # gap & buka->tutup saham besar (median 30 terbesar)
    besar_harian = {}
    for s in saham.values():
        for j in range(61, len(s["t"])):
            t = s["t"][j]
            if s["o"][j] and s["c"][j - 1] and s["nilai"].get(s["t"][j - 1], 0) >= 5e9:
                besar_harian.setdefault(t, []).append((s["nilai"][s["t"][j - 1]], s["o"][j] / s["c"][j - 1] - 1, s["c"][j] / s["o"][j] - 1))
    gap, siang = {}, {}
    for t, xs in besar_harian.items():
        xs.sort(key=lambda z: -z[0])
        xs = [x for x in xs[:30] if abs(x[1]) < 0.25]
        if len(xs) >= 10:
            gap[t] = statistics.median(x[1] for x in xs)
            siang[t] = statistics.median(x[2] for x in xs)
    # C1 malam AS: S&P hari t (tanggal AS t) -> BEI hari bursa pertama sesudah t
    spx = sr["spx"]; ks = spx["_k"]
    c1 = {}
    for u in range(1, len(ks)):
        g = spx[ks[u]] / spx[ks[u - 1]] - 1
        j = bisect.bisect_right(T, ks[u])
        if j >= n or T[j] not in gap:
            continue
        kel = "S&P <= -2%" if g <= -0.02 else "S&P >= +2%" if g >= 0.02 else "S&P biasa"
        for p in per(T[j]):
            c1.setdefault((kel, p), []).append((T[j], gap[T[j]], siang[T[j]], g))
    out["c1"] = {}
    for (kel, p), xs in c1.items():
        mg, tg = tstat([(a, b) for a, b, _, _ in xs]); ms, ts = tstat([(a, c) for a, _, c, _ in xs])
        out["c1"][f"{kel}|{p}"] = {"n": len(xs), "gap": mg, "t_gap": tg, "siang": ms, "t_siang": ts}
    # C2 EIDO selisih asing
    ei, usd = sr["eido"], sr["usd"]
    c2 = []
    for i in range(1, n - 6):
        t0, t1 = T[i - 1], T[i]
        e0, e1 = ei.get(t0), ei.get(t1); u0, u1 = nilai_pada(usd, t0), nilai_pada(usd, t1)
        if not (e0 and e1 and u0 and u1) or T[i + 1] not in siang:
            continue
        sel = (e1 / e0 - 1) - ((C[i] / C[i - 1]) / (u1 / u0) - 1)
        c2.append((t1, sel, siang[T[i + 1]], C[i + 5] / C[i] - 1))
    out["c2"] = {}
    for p in PER:
        xs = sorted((x for x in c2 if p in per(x[0])), key=lambda z: z[1])
        q = len(xs) // 5
        bawah, atas = xs[:q], xs[-q:]
        r = {}
        for nm, k in (("besok buka->tutup", 2), ("5 hari", 3)):
            ma_, ta = tstat([(a[0], a[k]) for a in atas]); mb_, tb = tstat([(a[0], a[k]) for a in bawah])
            dif = [(a[0], a[k]) for a in atas] + [(a[0], -a[k]) for a in bawah]
            r[nm] = {"atas": ma_, "bawah": mb_, "selisih": ma_ - mb_,
                     "t": (ma_ - mb_) / math.sqrt((statistics.pvariance([a[k] for a in atas]) + statistics.pvariance([a[k] for a in bawah])) / q)
                     / (math.sqrt(5) if k == 3 else 1)}
        out["c2"][p] = r
    # deret biasa IHSG untuk C3, C4, C6
    def maju(i, h):
        return C[i + h] / C[i] - 1 if i + h < n else None
    vix = gabung(T, sr["vix"]); us = gabung(T, sr["usd"])
    def kejadian(syarat, jeda=20):
        ev, akhir = [], -999
        for i in range(260, n):
            if syarat(i) and i - akhir >= jeda:
                ev.append(i); akhir = i
        return ev
    def ringkas(ev, hs=(20, 60)):
        r = {}
        for h in hs:
            for p in PER:
                xs = [(T[i], maju(i, h)) for i in ev if p in per(T[i]) and maju(i, h) is not None]
                bi = [maju(i, h) for i in range(260, n - h) if p in per(T[i])]
                mb = statistics.mean(bi)
                if len(xs) >= 3:
                    m = statistics.mean(v for _, v in xs); sd = statistics.pstdev(bi)
                    r[f"{h}|{p}"] = {"n": len(xs), "rata": m, "biasa": mb, "naik": sum(v > 0 for _, v in xs) / len(xs),
                                     "t": (m - mb) / (sd / math.sqrt(len(xs)))}
                else:
                    r[f"{h}|{p}"] = {"n": len(xs)}
        return r
    spx_ = gabung(T, sr["spx"])
    def ma200(x, i):
        w = [v for v in x[i - 199:i + 1] if v]
        return sum(w) / len(w) if len(w) > 150 else None
    m2 = [ma200(spx_, i) if i >= 200 else None for i in range(n)]
    out["c7"] = ringkas(kejadian(lambda i: m2[i] and spx_[i] < m2[i] and vix[i] and vix[i] >= 25))
    out["c8"] = ringkas(kejadian(lambda i: m2[i] and spx_[i] > m2[i] and vix[i] and vix[i] < 15))
    out["c3"] = ringkas(kejadian(lambda i: vix[i] and vix[i - 1] and (vix[i] / vix[i - 1] - 1 >= 0.20 or (vix[i] >= 30 and vix[i - 1] < 30))))
    out["c4"] = ringkas(kejadian(lambda i: us[i] and us[i - 20] and us[i] / us[i - 20] - 1 >= 0.03))
    # C4b sektor ekspor vs dalam negeri 20 hari sesudah rupiah melemah cepat
    EKS = {"Energy", "Basic Materials"}; DOM = {"Consumer Non-Cyclicals", "Consumer Cyclicals", "Financials", "Properties & Real Estate"}
    ev4 = kejadian(lambda i: us[i] and us[i - 20] and us[i] / us[i - 20] - 1 >= 0.03)
    c4b = {}
    for i in ev4:
        if i + 20 >= n:
            continue
        g = {"e": [], "d": []}
        for s in saham.values():
            try:
                j0, j1 = s["t"].index(T[i]), s["t"].index(T[i + 20])
            except ValueError:
                continue
            if s["nilai"].get(T[i], 0) < 1e9:
                continue
            k = "e" if s["sek"] in EKS else "d" if s["sek"] in DOM else None
            if k:
                g[k].append(s["c"][j1] / s["c"][j0] - 1)
        if len(g["e"]) >= 5 and len(g["d"]) >= 5:
            for p in per(T[i]):
                c4b.setdefault(p, []).append((T[i], statistics.median(g["e"]) - statistics.median(g["d"])))
    out["c4b"] = {p: dict(zip(("rata", "t"), tstat(xs)), n=len(xs)) for p, xs in c4b.items()}
    # C5 kalender
    LEB = ["2011-08-30", "2012-08-19", "2013-08-08", "2014-07-28", "2015-07-17", "2016-07-06", "2017-06-25", "2018-06-15",
           "2019-06-05", "2020-05-24", "2021-05-13", "2022-05-02", "2023-04-22", "2024-04-10", "2025-03-31", "2026-03-20"]
    h1 = [C[i] / C[i - 1] - 1 for i in range(1, n)]
    def harian(ixs, p):
        xs = [h1[i - 1] for i in ixs if 0 < i < n and p in per(T[i])]
        bi = [h1[i - 1] for i in range(1, n) if p in per(T[i])]
        if len(xs) < 3:
            return {"n": len(xs)}
        m = statistics.mean(xs); sd = statistics.pstdev(bi)
        return {"n": len(xs), "rata_harian": m, "biasa": statistics.mean(bi), "naik": sum(x > 0 for x in xs) / len(xs),
                "t": (m - statistics.mean(bi)) / (sd / math.sqrt(len(xs)))}
    sebelum, sesudah = [], []
    for L in LEB:
        j = bisect.bisect_left(T, L)
        sebelum += list(range(j - 5, j)); sesudah += list(range(j, j + 5))
    des = [i for i in range(n) if T[i][5:7] == "12" and int(T[i][8:]) >= 15]
    out["c5"] = {nm: {p: harian(ix, p) for p in PER} for nm, ix in
                 (("5 hari sebelum Lebaran", sebelum), ("5 hari sesudah Lebaran", sesudah), ("Desember 15-akhir", des))}
    # C5d hari tinjauan MSCI: hari bursa terakhir Feb/Mei/Agu/Nov
    msci = [T[i] for i in range(n - 1) if T[i][5:7] in ("02", "05", "08", "11") and T[i + 1][5:7] != T[i][5:7]]
    c5d = {}
    for t in msci:
        i = T.index(t)
        pool = sorted(((s["nilai"].get(T[i - 1], 0), s) for s in saham.values() if t in s["nilai"]), key=lambda z: -z[0])
        pool = [z for z in pool if z[0] >= 1e9]
        if len(pool) < 60:
            continue
        def ret(g, mode):
            xs = []
            for _, s in g:
                j = s["t"].index(t)
                if j + 1 >= len(s["t"]) or not s["o"][j + 1]:
                    continue
                xs.append(s["c"][j] / s["c"][j - 1] - 1 if mode == 0 else s["c"][j + 1] / s["o"][j + 1] - 1)
            return statistics.median(xs)
        bes, kec = pool[:20], pool[-len(pool) // 5:]
        for p in per(t):
            c5d.setdefault(p, []).append((t, ret(bes, 0) - ret(kec, 0), ret(bes, 1) - ret(kec, 1)))
    out["c5d"] = {p: {"n": len(xs), "hari_itu": tstat([(a, b) for a, b, _ in xs]), "besok": tstat([(a, c) for a, _, c in xs])}
                  for p, xs in c5d.items()}
    # C6 IHSG turun >= 15% dari puncak 52 minggu (kejadian pertama tiap episode)
    ev6, aktif = [], False
    for i in range(260, n):
        pk = max(C[i - 250:i + 1])
        if C[i] <= pk * 0.85 and not aktif:
            ev6.append(i); aktif = True
        elif C[i] >= pk * 0.95:
            aktif = False
    out["c6"] = ringkas(ev6, (60, 250)); out["c6_tanggal"] = [T[i] for i in ev6]
    return out


# ------------------------------------------------------------------ status pola (uji ulang berkala)
def daftar_pola(Cc):
    """Ringkas tiap pola C: (kode, nama, {latih,uji,3th: (efek, t, n)}). Efek dalam pecahan."""
    P = []
    for kel in ("S&P <= -2%", "S&P >= +2%"):
        P.append((f"c1_siang_{kel}", f"Sesudah {kel} semalam: saham besar dari buka ke tutup (lanjut/balik)",
                  {p: (Cc["c1"][f"{kel}|{p}"]["siang"], Cc["c1"][f"{kel}|{p}"]["t_siang"], Cc["c1"][f"{kel}|{p}"]["n"])
                   for p in ("latih", "uji", "3th") if f"{kel}|{p}" in Cc["c1"]}))
    P.append(("c1_gap", "Gap pembukaan saham besar mengikuti S&P semalam (S&P <= -2%)",
              {p: (Cc["c1"][f"S&P <= -2%|{p}"]["gap"], Cc["c1"][f"S&P <= -2%|{p}"]["t_gap"], Cc["c1"][f"S&P <= -2%|{p}"]["n"])
               for p in ("latih", "uji", "3th") if f"S&P <= -2%|{p}" in Cc["c1"]}))
    for nm in ("besok buka->tutup", "5 hari"):
        P.append((f"c2_{nm}", f"Selisih asing EIDO (20% teratas - 20% terbawah) -> IHSG/saham besar {nm}",
                  {p: (v[nm]["selisih"], v[nm]["t"], None) for p, v in Cc["c2"].items()}))
    for c, nm in (("c7", "Tekanan global (S&P di bawah MA200 dan VIX >= 25)"), ("c8", "Tenang global (S&P di atas MA200 dan VIX < 15)"), ("c3", "VIX melonjak"), ("c4", "Rupiah melemah >= 3% dalam 20 hari"), ("c6", "IHSG >= 15% di bawah puncak 52 minggu")):
        for h in ((20, 60) if c != "c6" else (60, 250)):
            P.append((f"{c}_{h}", f"{nm} -> IHSG {h} hari sesudahnya (selisih vs biasa)",
                      {p: (v["rata"] - v["biasa"], v["t"], v["n"]) for p in ("latih", "uji", "3th")
                       for v in [Cc[c].get(f"{h}|{p}", {})] if "t" in v}))
    P.append(("c4b", "Rupiah melemah cepat -> sektor ekspor minus dalam negeri 20 hari",
              {p: (v["rata"], v["t"], v["n"]) for p, v in Cc["c4b"].items()}))
    for nm, v in Cc["c5"].items():
        P.append((f"c5_{nm}", f"{nm}: IHSG per hari vs biasa",
                  {p: (x["rata_harian"] - x["biasa"], x["t"], x["n"]) for p, x in v.items() if "t" in x}))
    P.append(("c5d", "Hari tinjauan MSCI: saham besar minus kecil (tutup hari itu)",
              {p: (v["hari_itu"][0], v["hari_itu"][1], v["n"]) for p, v in Cc["c5d"].items()}))
    return P


def status_pola(w, riwayat):
    """lolos/masih berlaku/melemah/berbalik/kandidat baru/tidak terbukti; kandidat baru dicatat tanggal pertama ditemukan."""
    l, u, k = (w.get(p) for p in ("latih", "uji", "3th"))
    if not (l and u):
        return "data kurang"
    searah = (l[0] > 0) == (u[0] > 0) and abs(l[1]) >= 2 and abs(u[1]) >= 2
    if searah:
        if not k or abs(k[1]) < 1 and (k[0] > 0) == (u[0] > 0):
            return "melemah"
        if (k[0] > 0) != (u[0] > 0) and abs(k[1]) >= 1:
            return "berbalik"
        return "lolos, masih berlaku"
    if k and abs(k[1]) >= 2 and (k[0] > 0) == (u[0] > 0):
        return "kandidat baru" + (f" (pertama {riwayat})" if riwayat else "")
    return "tidak terbukti"


# ------------------------------------------------------------------ ke depan
def ke_depan(T, C, A, sr, Cc, saham):
    n = len(T)
    out = {}
    pk = max(C[-250:]); dd = C[-1] / pk - 1
    out["dd"], out["ihsg"], out["tgl"], out["puncak52"] = dd, C[-1], T[-1], pk
    # semua hari dalam sejarah dengan jarak dari puncak 52 minggu serupa (+-5 poin)
    sama, ep = {h: [] for h in (60, 120, 250)}, set()
    for i in range(260, n):
        d = C[i] / max(C[i - 250:i + 1]) - 1
        if abs(d - dd) <= 0.05:
            for h in sama:
                if i + h < n:
                    sama[h].append(C[i + h] / C[i] - 1)
            ep.add(T[i][:7])
    def kuan(xs, q):
        xs = sorted(xs); return xs[min(len(xs) - 1, int(q * len(xs)))]
    out["dasar"] = f"IHSG juga {round(100*dd)}% ±5 poin dari puncak 52 minggu"
    if len(sama[60]) < 30:      # belum pernah sedalam ini: pakai semua hari terdalam (<= -30%)
        sama, ep = {h: [] for h in (60, 120, 250)}, set()
        for i in range(260, n):
            if C[i] / max(C[i - 250:i + 1]) - 1 <= -0.30:
                for h in sama:
                    if i + h < n:
                        sama[h].append(C[i + h] / C[i] - 1)
                ep.add(T[i][:7])
        out["dasar"] = "IHSG 30% atau lebih di bawah puncak 52 minggu (sedalam sekarang belum pernah terjadi dalam data 15 tahun)"
        out["terdalam"] = min(C[i] / max(C[i - 250:i + 1]) - 1 for i in range(260, n - 1))
    out["rentang"] = {h: {"n": len(v), "p10": kuan(v, .1), "p50": kuan(v, .5), "p90": kuan(v, .9), "naik": sum(x > 0 for x in v) / len(v)}
                      for h, v in sama.items() if len(v) >= 10}
    bi = {h: [C[i + h] / C[i] - 1 for i in range(260, n - h)] for h in (60, 120, 250)}
    out["biasa"] = {h: {"p50": kuan(v, .5), "naik": sum(x > 0 for x in v) / len(v)} for h, v in bi.items()}
    # jumlah episode terpisah (bulan berbeda yang tidak berurutan)
    bl = sorted(ep); grup = 0; prev = None
    for b in bl:
        y, m = int(b[:4]), int(b[5:])
        if prev is None or (y * 12 + m) - prev > 3:
            grup += 1
        prev = y * 12 + m
    out["episode_terpisah"] = grup
    # kaki zigzag terakhir
    piv = zigzag(C)
    out["kaki"] = {"dari": T[piv[-2]], "gerak": C[-1] / C[piv[-2]] - 1, "hari": n - 1 - piv[-2]} if len(piv) >= 2 else None
    turun = [e for e in A if e["arah"] == "turun" and e.get("pulih")]
    out["pulih"] = sorted((e["gerak"], e["pulih"]) for e in turun)
    # selisih asing EIDO terakhir dan kuintilnya
    ei, usd = sr["eido"], sr["usd"]
    t0, t1 = T[-2], T[-1]
    if ei.get(t0) and ei.get(t1):
        u0, u1 = nilai_pada(usd, t0), nilai_pada(usd, t1)
        sel = (ei[t1] / ei[t0] - 1) - ((C[-1] / C[-2]) / (u1 / u0) - 1)
        out["eido"] = {"tgl": t1, "selisih": sel}
    vix = sr["vix"]; out["vix"] = nilai_pada(vix, T[-1])
    glob_ = {}
    for k, nm in (("spx", "S&P 500"), ("hsi", "Hang Seng")):
        d = sr[k]; ks = d["_k"]; xs = [d[t] for t in ks[-200:]]
        glob_[nm] = d[ks[-1]] / (sum(xs) / len(xs)) - 1
    dx = sr["dxy"]; kd = dx["_k"]
    glob_["dxy60"] = dx[kd[-1]] / dx[kd[-61]] - 1
    out["global"] = glob_
    us = sr["usd"]; out["usd20"] = nilai_pada(us, T[-1]) / nilai_pada(us, T[-21]) - 1
    # kalender ke depan
    LEB = {"2027": "2027-03-10", "2028": "2028-02-27"}
    hari = date.fromisoformat(T[-1])
    out["kalender"] = []
    for y in ("2027", "2028"):
        if date.fromisoformat(LEB[y]) > hari:
            out["kalender"].append((LEB[y], f"Idul Fitri {y} (perkiraan; tanggal libur bursa ikut keputusan BEI)")); break
    for y in (hari.year, hari.year + 1):
        for m in (2, 5, 8, 11):
            akh = date(y + (m == 12), m % 12 + 1, 1)
            from datetime import timedelta
            t = akh - timedelta(days=1)
            while t.weekday() >= 5:
                t -= timedelta(days=1)
            if t > hari and len([k for k in out["kalender"] if "MSCI" in k[1]]) < 2:
                out["kalender"].append((t.isoformat(), "Hari efektif tinjauan indeks MSCI (perkiraan: hari bursa terakhir bulan itu)"))
    out["kalender"].sort()
    return out


# ------------------------------------------------------------------ K. analog k-terdekat
def analog(T, C, sr, k=50, h=60):
    n = len(T)
    usd, vix, ei = gabung(T, sr["usd"]), gabung(T, sr["vix"]), gabung(T, sr["eido"])
    lr = [0] + [math.log(C[i] / C[i - 1]) for i in range(1, n)]
    F = [None] * n
    for i in range(260, n):
        try:
            f = [C[i] / max(C[i - 250:i + 1]) - 1, C[i] / C[i - 20] - 1, C[i] / C[i - 60] - 1,
                 statistics.pstdev(lr[i - 19:i + 1]) * math.sqrt(250), usd[i] / usd[i - 20] - 1, math.log(vix[i]),
                 (ei[i] / ei[i - 20] - 1) - (C[i] / C[i - 20] - 1)]
        except (TypeError, ZeroDivisionError, ValueError):
            continue
        F[i] = f
    dasar = [F[i] for i in range(260, n) if F[i] and T[i] < "2016"]
    sk = [statistics.pstdev([f[j] for f in dasar]) or 1 for j in range(7)]
    Z = [[f[j] / sk[j] for j in range(7)] if f else None for f in F]
    maju = [C[i + h] / C[i] - 1 if i + h < n else None for i in range(n)]
    def ramal(i):
        cand = []
        for j in range(260, i - h + 1):
            if Z[j] and maju[j] is not None:
                cand.append((sum((a - b) ** 2 for a, b in zip(Z[i], Z[j])), j))
        cand.sort()
        pilih, perbulan = [], {}
        for d, j in cand:
            m = T[j][:7]
            if perbulan.get(m, 0) >= 5:
                continue
            perbulan[m] = perbulan.get(m, 0) + 1; pilih.append((d, j))
            if len(pilih) >= k:
                break
        if len(pilih) < k:
            return None
        xs = sorted(maju[j] for _, j in pilih)
        return {"p10": xs[k // 10], "p50": (xs[k // 2 - 1] + xs[k // 2]) / 2, "p90": xs[k - 1 - k // 10],
                "jarak": math.sqrt(pilih[-1][0]), "naik": sum(x > 0 for x in xs) / k, "bulan": sorted({T[j][:7] for _, j in pilih})}
    uji = {"2016-18": [], "2019-26": []}
    jarak = []
    for i in range(260, n - h, 5):
        if T[i] < "2016" or not Z[i]:
            continue
        rm = ramal(i)
        if not rm:
            continue
        jarak.append(rm["jarak"])
        uji["2016-18" if T[i] < LATIH else "2019-26"].append((rm["p50"], maju[i], rm["p10"] <= maju[i] <= rm["p90"], rm["naik"]))
    hasil = {}
    for p, xs in uji.items():
        a = [x[0] for x in xs]; b = [x[1] for x in xs]
        ma, mb = statistics.mean(a), statistics.mean(b)
        sa, sb = statistics.pstdev(a), statistics.pstdev(b)
        rr = sum((x - ma) * (y - mb) for x, y in zip(a, b)) / len(a) / (sa * sb) if sa and sb else 0
        ne = len(xs) / 12
        hasil[p] = {"n": len(xs), "r": rr, "t": rr * math.sqrt(max(ne - 2, 1)) / math.sqrt(max(1 - rr * rr, 1e-9)),
                    "cakupan": sum(x[2] for x in xs) / len(xs),
                    "arah": sum((x[3] > 0.5) == (x[1] > 0) for x in xs) / len(xs)}
    lol = all(v["r"] > 0 and v["t"] >= 2 and 0.70 <= v["cakupan"] <= 0.90 for v in hasil.values())
    kini = ramal(n - 1) if Z[n - 1] else None
    if kini:
        kini["di_luar"] = kini["jarak"] > 2 * statistics.median(jarak)
        kini["ciri"] = F[n - 1]
    return {"uji": hasil, "lolos": lol, "kini": kini}


# ------------------------------------------------------------------ G. jejak saham gorengan
def gorengan(cache):
    """Per tahun: jumlah lonjakan (>= +30% dalam 5 hari, volume >= 5x) per ukuran saham dan nasibnya sesudah itu."""
    per = {}
    for p in glob.glob(os.path.join(cache, "*_15th.json")):
        if "IHSG" in p:
            continue
        try:
            b = [x for x in json.load(open(p)) if x.get("c")]
        except Exception:
            continue
        c = [x["c"] for x in b]; v = [x.get("v") or 0 for x in b]
        nv = [x * y for x, y in zip(c, v)]
        akhir = -999
        aktif = {}
        for i in range(65, len(b)):
            y = b[i]["t"][:4]
            aktif.setdefault(y, 0)
        for y in aktif:
            per.setdefault(y, {"aktif": 0}); per[y]["aktif"] += 1
        for i in range(65, len(b) - 60):
            if i - akhir < 60 or c[i - 5] <= 50:
                continue
            if c[i] / c[i - 5] - 1 < 0.30:
                continue
            v5 = sum(v[i - 4:i + 1]) / 5; v60 = sum(v[i - 65:i - 5]) / 60
            if not v60 or v5 < 5 * v60:
                continue
            akhir = i
            med = sorted(nv[i - 65:i - 5])[30]
            uk = "baru IPO" if i < 250 and b[0]["t"] > "2012-03-01" else "kecil" if med < 1e9 else "sedang" if med < 1e10 else "besar"
            y = b[i]["t"][:4]
            d = per.setdefault(y, {"aktif": 0})
            g = d.setdefault(uk, {"n": 0, "r20": [], "r60": [], "jatuh": 0})
            g["n"] += 1
            r20, r60 = c[i + 20] / c[i] - 1, c[i + 60] / c[i] - 1
            g["r20"].append(r20); g["r60"].append(r60); g["jatuh"] += min(c[i + 1:i + 61]) <= c[i] * 0.8
    out = {}
    for y, d in sorted(per.items()):
        if y < "2012":
            continue
        out[y] = {"aktif": d["aktif"]}
        for uk in ("kecil", "sedang", "besar", "baru IPO"):
            g = d.get(uk)
            if g:
                out[y][uk] = {"n": g["n"], "r20": statistics.median(g["r20"]), "r60": statistics.median(g["r60"]),
                              "jatuh": g["jatuh"] / g["n"]}
    return out


# ------------------------------------------------------------------ halaman
def tulis_html(R):
    import html as H
    import ringkasan as RK
    e = H.escape
    def pc(x, d=1, tanda=True):
        if x is None:
            return "–"
        v = f"{100 * x:{'+' if tanda else ''}.{d}f}".replace(".", ",")
        return v.replace("-", "−") + "%"
    def kelas(x):
        return "" if x is None else "pos" if x > 0 else "neg"
    D = R["D"]
    gaya = """<style>.pl td,.pl th{padding:5px 8px;border-bottom:1px solid #30363d;text-align:right;font-size:13px}.pl .ki{text-align:left}
.pl{border-collapse:collapse;width:100%}.gulir{overflow-x:auto}.pos{color:#3fb950}.neg{color:#f85149}.lbl{display:inline-block;padding:1px 8px;
border-radius:10px;font-size:12px;border:1px solid #30363d}.l-ok{color:#3fb950;border-color:#3fb950}.l-baru{color:#d29922;border-color:#d29922}
.l-lemah{color:#d29922}.l-no{color:#8b949e}.kotak{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:14px 16px;margin:14px 0}
.kotak h3{margin:0 0 8px;font-size:17px}.redup{color:#8b949e}.besar{font-size:22px;font-weight:700}</style>"""
    o = [gaya, '<nav><a href="index.html">&#8962; beranda</a> · <a href="petunjuk.html">cara pakai</a></nav>',
         f'<h2 style="font-size:24px;margin:8px 0">Pola 15 tahun IHSG: peristiwa, instrumen lain, dan ke depan</h2>',
         f'<p class="redup">Data sampai {e(D["tgl"])}. Uji ulang otomatis tiap bulan (status pola bisa berubah: pemain besar mengganti cara). '
         'Tanggal peristiwa diisi dari ingatan dan perlu dicek ke sumber resmi (<code>peristiwa.csv</code>, boleh ditambah sendiri).</p>']
    # ---------- ke depan
    r = D["rentang"]
    o.append('<div class="kotak"><h3>Ke depan, menurut sejarah</h3>')
    o.append(f'<p>IHSG {RK.angka(D["ihsg"], 0) if hasattr(RK, "angka") else round(D["ihsg"])} · <b>{pc(D["dd"])}</b> dari puncak 52 minggu '
             f'({round(D["puncak52"]):,}).'.replace(",", ".") +
             (f' Gerak terakhir sejak titik balik {e(D["kaki"]["dari"])}: <b class="{kelas(D["kaki"]["gerak"])}">{pc(D["kaki"]["gerak"])}</b> dalam {D["kaki"]["hari"]} hari bursa.' if D.get("kaki") else "") + '</p>')
    if r:
        o.append('<div class="gulir"><table class="pl"><tr><th class="ki">Jangka</th><th>Buruk (10%)</th><th>Tengah</th><th>Baik (10%)</th>'
                 '<th>Peluang naik</th><th>Hari biasa: tengah · naik</th></tr>')
        for h, nm in (("60", "3 bulan"), ("120", "6 bulan"), ("250", "12 bulan")):
            if h in r:
                x, bi = r[h], D["biasa"][h]
                o.append(f'<tr><td class="ki">{nm}</td><td class="neg">{pc(x["p10"])}</td><td class="{kelas(x["p50"])}"><b>{pc(x["p50"])}</b></td>'
                         f'<td class="pos">{pc(x["p90"])}</td><td>{pc(x["naik"], 0, False)}</td><td class="redup">{pc(bi["p50"])} · {pc(bi["naik"], 0, False)}</td></tr>')
        o.append('</table></div>')
        o.append(f'<p class="redup"><b>Alasan:</b> diambil dari semua hari 2012–2026 ketika {e(D["dasar"])} '
                 f'({r.get("60", {}).get("n", 0)} hari, tetapi hanya ±{D["episode_terpisah"]} masa yang benar-benar terpisah, jadi rentangnya kasar). '
                 'Ini sebaran sejarah, bukan ramalan; peristiwa baru bisa membawa ke luar rentang.</p>')
    pul = D.get("pulih") or []
    if pul:
        o.append('<p><b>Berapa lama pulih?</b> Dari ' + str(len(pul)) + ' penurunan ≥ 10% yang sudah pulih: ' +
                 "; ".join(f'{pc(g, 0)} → {h} hari bursa' for g, h in pul) + '. Lama pulih tidak sebanding dengan dalamnya: '
                 'yang menentukan adalah apakah penyebabnya cepat hilang (2024–25: 82 hari) atau disusul guncangan baru (2018: 821 hari).</p>')
    an = D.get("analog")
    if an and an.get("kini"):
        k_ = an["kini"]; u_ = an["uji"]
        o.append('<p><b>Analog 50 hari termirip</b> (jarak dari puncak, gerak 20/60 hari, gejolak, rupiah, VIX, EIDO vs IHSG): 60 hari ke depan median '
                 f'<b class="{kelas(k_["p50"])}">{pc(k_["p50"])}</b>, rentang {pc(k_["p10"])} sampai {pc(k_["p90"])}, naik di {pc(k_["naik"], 0, False)} analog. '
                 'Analog terutama dari: ' + ", ".join(e(b) for b in k_["bulan"][:8]) + ('…' if len(k_["bulan"]) > 8 else '') + '. '
                 + ('<b>Keadaan sekarang di luar pengalaman</b> (analog jauh dari mirip), jadi angka ini lemah. ' if k_["di_luar"] else '')
                 + f'Uji maju (hanya data masa lalu tiap tanggal): korelasi ramalan dengan kenyataan {u_["2016-18"]["r"]:.2f} (2016–18) dan {u_["2019-26"]["r"]:.2f} (2019–26), '.replace(".", ",")
                 + f'rentang mengenai {pc(u_["2016-18"]["cakupan"], 0, False)} / {pc(u_["2019-26"]["cakupan"], 0, False)}, arah benar {pc(u_["2016-18"]["arah"], 0, False)} / {pc(u_["2019-26"]["arah"], 0, False)}. '
                 + ('<b>Lolos uji</b>.' if an["lolos"] else '<b>Tidak lolos uji</b>: tampilkan sebagai sebaran sejarah, bukan ramalan.') + '</p>')
    ei = D.get("eido")
    if ei:
        st = R["status"].get("c2_besok buka->tutup", {})
        o.append(f'<p><b>Besok (saham besar dari buka ke tutup):</b> selisih asing EIDO {e(ei["tgl"])} = <b class="{kelas(ei["selisih"])}">{pc(ei["selisih"], 2)}</b>. '
                 'Saat selisih ini termasuk 20% tertinggi, saham besar esoknya rata-rata +0,2–0,3% lebih baik daripada saat termasuk 20% terendah '
                 f'(status: {e(st.get("status", "–"))}). Ukurannya lebih kecil dari biaya transaksi ±0,4%, jadi hanya petunjuk, bukan alasan transaksi.</p>')
    gl = D.get("global", {})
    tek = gl and gl.get("S&P 500", 0) < 0 and D["vix"] >= 25
    ten = gl and gl.get("S&P 500", 0) > 0 and D["vix"] < 15
    o.append(f'<p><b>Suasana global sekarang:</b> S&amp;P 500 {pc(gl.get("S&P 500"))} dari MA200, Hang Seng {pc(gl.get("Hang Seng"))} dari MA200, '
             f'VIX {D["vix"]:.1f}, indeks dolar 60 hari {pc(gl.get("dxy60"))}, rupiah 20 hari {pc(D["usd20"])} (plus = rupiah melemah). '.replace("VIX " + f"{D['vix']:.1f}", "VIX " + f"{D['vix']:.1f}".replace(".", ","))
             + ('<b>Tekanan global</b> (S&amp;P di bawah MA200 dan VIX ≥ 25). ' if tek else '<b>Tenang global</b> (S&amp;P di atas MA200 dan VIX di bawah 15). ' if ten else 'Global netral. ')
             + f'Status uji: tekanan global → IHSG 60 hari {e(R["status"].get("c7_60", {}).get("status", "–"))}; tenang global {e(R["status"].get("c8_60", {}).get("status", "–"))}. '
             'Kejutan global satu hari (COVID, perang, tarif) dicatat di tabel peristiwa di bawah.</p>')
    nt = sum(1 for a in R["A"] if a["arah"] == "turun")
    o.append(f'<p><b>Bila turun lagi</b>, di {nt} penurunan ≥ 10% sektor Kesehatan dan Barang Konsumen Primer hampir selalu paling tahan; Properti, Energi '
             'dan Infrastruktur paling dalam. <b>Bila naik</b>, Infrastruktur, Energi, Properti dan Bahan Baku biasanya memimpin; sektor bertahan tertinggal. '
             'Ini urutan sejarah (deskriptif), bukan janji.</p>')
    if D.get("kalender"):
        o.append('<p><b>Kalender ke depan:</b> ' + " · ".join(f'{e(t)} {e(k)}' for t, k in D["kalender"]) +
                 '. Sejarah: 5 hari sesudah Lebaran IHSG cenderung sedikit lemah (−0,2%/hari, belum lolos uji); hari MSCI tidak berpola.</p>')
    o.append('</div>')
    # ---------- status pola
    o.append('<div class="kotak"><h3>Pola yang diuji: masih berlaku?</h3><p class="redup">Lolos = searah dengan |t| ≥ 2 di 2011–2018 DAN 2019–2026. '
             'Kolom 3 th = 3 tahun terakhir: pola lama yang melemah atau pola baru yang muncul. Kandidat baru baru dipercaya bila tetap bertahan di data sesudah bulan ia pertama ditemukan.</p>'
             '<div class="gulir"><table class="pl"><tr><th class="ki">Pola</th><th>2011–18</th><th>2019–26</th><th>3 th terakhir</th><th class="ki">Status</th></tr>')
    for kd, v in R["status"].items():
        st_ = v["status"]
        cl = "l-ok" if st_.startswith("lolos") else "l-baru" if st_.startswith("kandidat") else "l-lemah" if st_ in ("melemah", "berbalik") else "l-no"
        sel = ''.join(f'<td class="{kelas(v["w"][p][0]) if p in v["w"] else ""}">' + (f'{pc(v["w"][p][0], 2)} <span class="redup">t {v["w"][p][1]:.1f}</span>'.replace(".", ",") if p in v["w"] else "–") + '</td>'
                      for p in ("latih", "uji", "3th"))
        o.append(f'<tr><td class="ki">{e(v["nama"])}</td>{sel}<td class="ki"><span class="lbl {cl}">{e(st_)}</span></td></tr>')
    o.append('</table></div>')
    if len(R.get("sejarah", [])) > 1:
        o.append('<p class="redup">Riwayat status bulanan: ' + " · ".join(e(b) for b, _ in R["sejarah"]) + '</p>')
    o.append('<p class="redup">Juga diuji terpisah dan tidak lolos: Bollinger menyempit lalu tembus, MA14/20 + MA50 + MA200 berkumpul (lihat Handbook).</p></div>')
    # ---------- gorengan
    G = R["G"]
    o.append('<div class="kotak"><h3>Jejak saham gorengan dari tahun ke tahun</h3><p class="redup">Lonjakan = naik ≥ 30% dalam 5 hari dengan volume ≥ 5x biasa. '
             'Kolom: jumlah kejadian · median 60 hari sesudahnya · porsi yang jatuh ≥ 20% dalam 60 hari. Bila aturan OJK/BEI memperketat, pergeseran ke ukuran lain akan terlihat di sini.</p>'
             '<div class="gulir"><table class="pl"><tr><th class="ki">Tahun</th><th>Saham aktif</th><th>Kecil (&lt; Rp1 M/hr)</th><th>Sedang (1–10 M)</th><th>Besar (≥ 10 M)</th><th>Baru IPO</th></tr>')
    for y, d in G.items():
        sel = ""
        for uk in ("kecil", "sedang", "besar", "baru IPO"):
            g = d.get(uk)
            sel += (f'<td><b>{g["n"]}</b> · <span class="{kelas(g["r60"])}">{pc(g["r60"], 0)}</span> · {pc(g["jatuh"], 0, False)}</td>' if g else '<td class="redup">–</td>')
        o.append(f'<tr><td class="ki">{e(y)}</td><td>{d["aktif"]}</td>{sel}</tr>')
    o.append('</table></div><p class="redup">Tahun berjalan belum lengkap (kejadian 60 hari terakhir belum dihitung). Data hanya saham yang masih tercatat '
             '(saham yang sudah delisting tidak ada di Yahoo), jadi nasib terburuk gorengan lama tidak terlihat.</p></div>')
    # ---------- episode
    o.append('<div class="kotak"><h3>Episode naik/turun besar IHSG 2012–2026</h3><p class="redup">Turun ≥ 10% atau naik ≥ 20% dari titik balik. '
             'EIDO = ETF MSCI Indonesia dalam dolar (wakil uang asing); USD/IDR plus = rupiah melemah.</p>'
             '<div class="gulir"><table class="pl"><tr><th class="ki">Masa</th><th>IHSG</th><th>Hari</th><th>Pulih</th><th>EIDO</th><th>USD/IDR</th><th>S&amp;P</th><th>VIX</th><th class="ki">Sektor terbaik / terburuk</th><th class="ki">Peristiwa di sekitarnya</th></tr>')
    for a in R["A"]:
        sk = a["sektor"]
        sek = (f'<span class="pos">{e(sk[0][0])} {pc(sk[0][1], 0)}</span><br><span class="neg">{e(sk[-1][0])} {pc(sk[-1][1], 0)}</span>' if sk else "")
        pul = "" if a["arah"] == "naik" else (f'{a["pulih"]} hr' if a.get("pulih") else "belum")
        o.append(f'<tr><td class="ki">{e(a["awal"])}<br>{e(a["akhir"])}</td><td class="{kelas(a["gerak"])}"><b>{pc(a["gerak"], 0)}</b></td><td>{a["hari"]}</td><td>{pul}</td>'
                 f'<td class="{kelas(a["eido"])}">{pc(a["eido"], 0)}</td><td>{pc(a["usd"], 0)}</td><td>{pc(a["spx"], 0)}</td><td>{pc(a["vix"], 0)}</td>'
                 f'<td class="ki" style="font-size:12px">{sek}</td><td class="ki" style="font-size:12px">{"<br>".join(e(x) for x in a["peristiwa"]) or "<span class=redup>tidak ada di daftar (isi peristiwa.csv)</span>"}</td></tr>')
    o.append('</table></div><p><b>Pelajaran yang berulang:</b> di 12 dari 13 penurunan rupiah ikut melemah dan EIDO (uang asing dalam dolar) jatuh lebih dalam dari IHSG; '
             'kenaikan besar sering terjadi saat S&amp;P naik (7 dari 8). Asing merasakan kerugian dobel (harga + kurs), jadi keluar lebih cepat: '
             'rupiah melemah cepat adalah gejala, tetapi tidak meramal IHSG ke depan (uji C4 tidak lolos).</p></div>')
    # ---------- peristiwa
    J = ["-20..-1", "hari 0", "+1..+5", "+1..+20", "+1..+60", "+1..+250"]
    o.append('<div class="kotak"><h3>IHSG di sekitar peristiwa</h3><p class="redup">Hari 0 = hari bursa pertama pada/sesudah peristiwa. Besar/kecil 20 hari = 20 saham '
             'terbesar dan 20% terkecil dikurangi IHSG (siapa yang lebih terpukul). Peristiwa terlalu sedikit untuk uji statistik: ini pelajaran sejarah.</p>'
             '<div class="gulir"><table class="pl"><tr><th class="ki">Tanggal</th><th class="ki">Peristiwa</th>' + "".join(f'<th>{j}</th>' for j in J) +
             '<th>Besar 20h</th><th>Kecil 20h</th></tr>')
    bi = R["biasa"]
    o.append('<tr><td class="ki redup">biasa</td><td class="ki redup">rata-rata semua hari</td>' + "".join(f'<td class="redup">{pc(bi[j][0])}</td>' for j in J) + '<td></td><td></td></tr>')
    for p in R["B"]:
        o.append(f'<tr><td class="ki">{e(p["hari0"])}</td><td class="ki" style="font-size:12px">{e(p["peristiwa"])} <span class="redup">({e(p["kategori"].replace("_", " "))}{", dari berita" if p["keyakinan"] == "berita" else ", perlu dicek" if p["keyakinan"] != "yakin" else ""})</span></td>'
                 + "".join(f'<td class="{kelas(p[j])}">{pc(p[j])}</td>' for j in J)
                 + f'<td class="{kelas(p.get("besar20"))}">{pc(p.get("besar20"))}</td><td class="{kelas(p.get("kecil20"))}">{pc(p.get("kecil20"))}</td></tr>')
    kat = {}
    for p in R["B"]:
        kat.setdefault(p["kategori"], []).append(p)
    gk = kat.get("kejutan_global", [])
    xs = [p["+1..+250"] for p in gk if p["+1..+250"] is not None]
    o.append('</table></div>')
    if xs:
        o.append(f'<p><b>Pelajaran:</b> dari {len(gk)} kejutan global, IHSG rata-rata {pc(sum(p["hari 0"] for p in gk) / len(gk))} di hari itu, tetapi 12 bulan kemudian '
                 f'rata-rata {pc(sum(xs) / len(xs))} ({sum(x > 0 for x in xs)} dari {len(xs)} naik; hari biasa {pc(bi["+1..+250"][0])}). Kepanikan karena peristiwa luar '
                 'biasanya tidak mengubah arah jangka panjang; kebijakan dalam negeri yang menyentuh fiskal (2025) dan aturan pasar (MSCI 2026) lebih berbekas.</p>')
    o.append('</div><p class="redup">Alat belajar, bukan nasihat investasi. Saya (program ini) bukan penasihat berlisensi; angka di atas keluaran aturan dan data Yahoo.</p>')
    with open(os.path.join(FOLDER, "hasil", "pola.html"), "w", encoding="utf-8") as f:
        f.write(RK.halaman("Pola 15 tahun IHSG", "".join(o)))


def main():
    cache = cache_terbaru()
    if not cache:
        print("Data POLA_* belum ada di cache; jalankan sekali dengan internet."); return
    ih = json.load(open(os.path.join(cache, "IHSG_15th.json")))
    T, C = [x["t"] for x in ih], [x["c"] for x in ih]
    sr = {}
    for k, nm in (("spx", "POLA_spx.json"), ("vix", "POLA_vix.json"), ("dxy", "POLA_dxy.json"), ("eido", "POLA_eido.json"),
                  ("hsi", "POLA_hsi.json"), ("batubara", "POLA_batubara.json"), ("usd", "MAKRO_usd.json"), ("ust", "MAKRO_ust.json"),
                  ("minyak", "MAKRO_minyak.json")):
        d = seri(cache, nm); d["_k"] = sorted(k_ for k_ in d)
        sr[k] = d
    with open(os.path.join(FOLDER, "peristiwa.csv"), encoding="utf-8") as f:
        peris = sorted(csv.DictReader(f), key=lambda r: r["tanggal"])
    saham = muat_saham(cache)
    mak = {k: sr[k] for k in ("usd", "ust", "vix", "spx", "eido", "minyak")}
    A = bagian_a(T, C, saham, peris, mak)
    B, biasa, JEN = bagian_b(T, C, saham, peris)
    Cc = bagian_c(T, C, saham, sr)
    D = ke_depan(T, C, A, sr, Cc, saham)
    G = gorengan(cache)
    D["analog"] = analog(T, C, sr)
    # uji ulang berkala: satu berkas per bulan di arsip_pola/ (repo), tidak pernah ditimpa; kandidat baru dicatat bulan pertamanya
    ap = os.path.join(FOLDER, "arsip_pola"); os.makedirs(ap, exist_ok=True)
    lama = sorted(glob.glob(os.path.join(ap, "20*.json")))
    pertama = {}
    for p in lama:
        for kd, st_ in json.load(open(p, encoding="utf-8")).get("status", {}).items():
            if st_["status"].startswith("kandidat") and kd not in pertama:
                pertama[kd] = os.path.basename(p)[:7]
    P = daftar_pola(Cc)
    status = {kd: {"nama": nm, "w": w, "status": status_pola(w, pertama.get(kd))} for kd, nm, w in P}
    bulan = T[-1][:7]
    pb = os.path.join(ap, f"{bulan}.json")
    if not os.path.exists(pb) and os.environ.get("GITHUB_ACTIONS") == "true":
        import subprocess
        lain = {}
        for u in ("uji_squeeze.py", "uji_ma_kumpul.py"):      # uji pola lain yang tidak lolos: diulang tiap bulan, siapa tahu berubah
            try:
                lain[u] = subprocess.run([sys.executable, os.path.join(FOLDER, "alat_uji", u), cache], capture_output=True,
                                         text=True, timeout=900, cwd=FOLDER).stdout[-6000:]
            except Exception as ex:
                lain[u] = f"gagal: {ex}"
        json.dump({"tanggal_data": T[-1], "status": status, "analog": D["analog"]["uji"], "uji_lain": lain},
                  open(pb, "w", encoding="utf-8"), ensure_ascii=False, indent=0, default=str)
    sejarah = []
    for p in sorted(glob.glob(os.path.join(ap, "20*.json"))):
        x = json.load(open(p, encoding="utf-8"))
        sejarah.append((os.path.basename(p)[:7], {k: v["status"] for k, v in x["status"].items()}))
    json.dump({"A": A, "B": B, "biasa": biasa, "C": Cc, "D": D, "G": G, "status": status, "sejarah": sejarah,
               "dibuat": date.today().isoformat(), "cache": os.path.basename(cache)},
              open(os.path.join(FOLDER, "hasil", "pola.json"), "w", encoding="utf-8"), ensure_ascii=False, default=str)
    tulis_html(json.load(open(os.path.join(FOLDER, "hasil", "pola.json"), encoding="utf-8")))
    print(f"Pola: {len(A)} episode, {len(B)} peristiwa, {len(saham)} saham.")


if __name__ == "__main__":
    main()

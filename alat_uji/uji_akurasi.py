# Uji akurasi skor harian sesuai PROTOKOL_akurasi.txt. Pakai: python alat_uji/uji_akurasi.py cache/<tgl>. stdlib, paralel.
import json, glob, os, sys, math, bisect, statistics as st
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import saham_ihsg as SI
CACHE = sys.argv[1]
HS = (1, 5, 20)
CIRI = ["r1", "r5", "r20", "r60", "mom12", "dd52", "vol60", "posisi", "volx", "ma50", "ma200", "nilai", "harga"]
KOMP = ["harga>MA50", "MA20>MA50", "MACD", "RSI", "volume"]
BATAS = "2019-01-01"

def satu(a):
    p, tgl = a
    try: b = [x for x in json.load(open(p)) if x.get("c") and x.get("h") and x.get("l")]
    except Exception: return []
    n = len(b)
    if n < 300: return []
    for x in b: x["v"] = x.get("v") or 0
    SI.hitung_indikator(b)
    c = [x["c"] for x in b]; nl = [x["v"]*x["c"] for x in b]; s200 = SI.sma(c, 200)
    out = []
    for i in range(260, n-1):
        t = b[i]["t"]
        if t not in tgl or not b[i]["v"] or abs(c[i]/c[i-1]-1) >= .35: continue
        med = st.median(nl[i-59:i+1])
        if med < 1e9: continue
        r = b[i]; g = [c[j]/c[j-1]-1 for j in range(i-59, i+1)]; sg = st.pstdev(g)
        if None in (r["macd_h"], r["v20"], r["s50"]) or not sg: continue
        f = [c[i]/c[i-1]-1, c[i]/c[i-5]-1, c[i]/c[i-20]-1, c[i]/c[i-60]-1, c[i-20]/c[i-250]-1, c[i]/max(c[i-249:i+1]), sg,
             (c[i]-r["l"])/(r["h"]-r["l"]) if r["h"] > r["l"] else .5, r["v"]/r["v20"] if r["v20"] else 1, c[i]/r["s50"], c[i]/s200[i], med, c[i]]
        naik = c[i] > c[i-1]; vb = r["v"] > 1.5*r["v20"]
        k = [1 if c[i] > r["s50"] else -1, 1 if r["s20"] > r["s50"] else -1, 1 if r["macd_h"] > 0 else -1,
             1 if 50 <= r["rsi"] <= 70 else -1 if r["rsi"] > 75 else 0, (1 if naik else -1) if vb else 0]
        o = b[i+1].get("o") or 0
        y = [c[i+h]/c[i]-1 if i+h < n else None for h in HS]
        z = [c[i+h]/o-1 if o and i+h < n else None for h in HS]
        out.append((t, f, k, y, z))
    return out

def rank(xs):
    """peringkat rata-rata (seri disamakan) -0,5..0,5"""
    n = len(xs); o = sorted(range(n), key=xs.__getitem__); r = [0.0]*n; i = 0
    while i < n:
        j = i
        while j+1 < n and xs[o[j+1]] == xs[o[i]]: j += 1
        for q in range(i, j+1): r[o[q]] = (i+j)/2/(n-1) - .5
        i = j+1
    return r
def kor(a, b):
    ma, mb = st.fmean(a), st.fmean(b); sa = sum((x-ma)**2 for x in a); sb = sum((x-mb)**2 for x in b)
    return sum((x-ma)*(y-mb) for x, y in zip(a, b))/math.sqrt(sa*sb) if sa*sb else 0.0
def tt(x): return (st.fmean(x), st.fmean(x)/(st.stdev(x)/math.sqrt(len(x)))) if len(x) > 2 and st.stdev(x) else (0, 0)
def solusi(A, y):
    n = len(y); M = [A[i][:]+[y[i]] for i in range(n)]
    for i in range(n):
        p = max(range(i, n), key=lambda q: abs(M[q][i])); M[i], M[p] = M[p], M[i]
        for q in range(n):
            if q != i:
                f = M[q][i]/M[i][i]; M[q] = [u-f*v for u, v in zip(M[q], M[i])]
    return [M[i][n]/M[i][i] for i in range(n)]

def nilai(D, ts, skor, iy, h, atas=None, bawah=None):
    """skor(baris, peringkat ciri) -> daftar nilai; atas/bawah = fungsi pilih label (skor lama)"""
    ic, ha, hb, pa, pb, ea, eb, hit = [], [], [], [], [], [], [], [0, 0, 0, 0]
    for t in ts:
        d = [(x, r) for x, r in zip(*D[t]) if x[iy][HS.index(h)] is not None]
        if len(d) < 30: continue
        y = [x[iy][HS.index(h)] for x, _ in d]; m = st.median(y); s = skor(d)
        ic.append(kor(rank(s), rank(y)))
        u = sorted(s); q = len(s)//5
        A = [i for i, v in enumerate(s) if (v > 0 if atas else v >= u[-q])]; B = [i for i, v in enumerate(s) if (v < 0 if atas else v <= u[q-1])]
        if not A or not B: continue
        hit[0] += sum(y[i] > m for i in A); hit[1] += len(A); hit[2] += sum(y[i] < m for i in B); hit[3] += len(B)
        pa += [sum(v > m for v in y)/len(y)]*len(A); pb += [sum(v < m for v in y)/len(y)]*len(B)
        ea.append(st.fmean(y[i] for i in A)-st.fmean(y)); eb.append(st.fmean(y[i] for i in B)-st.fmean(y))
    a, b = tt(ic); 
    return {"tgl": len(ic), "ic": a, "t": b, "atas": hit[0]/hit[1], "atas_biasa": st.fmean(pa), "bawah": hit[2]/hit[3], "bawah_biasa": st.fmean(pb),
            "unggul_atas": tt(ea), "unggul_bawah": tt(eb)}
def cetak(nm, r):
    print(f"{nm:34s} tgl {r['tgl']:3d} IC {r['ic']:+.3f} t {r['t']:+5.1f} | atas {100*r['atas']:.1f}% vs {100*r['atas_biasa']:.1f} | bawah {100*r['bawah']:.1f}% vs {100*r['bawah_biasa']:.1f}"
          f" | selisih atas {100*r['unggul_atas'][0]:+.2f}% (t {r['unggul_atas'][1]:+.1f}) bawah {100*r['unggul_bawah'][0]:+.2f}% (t {r['unggul_bawah'][1]:+.1f})")

if __name__ == "__main__":
    ih = [x["t"] for x in json.load(open(os.path.join(CACHE, "IHSG_15th.json")))]
    tgl = [ih[i] for i in range(260, len(ih), 5)]
    fs = [f for f in glob.glob(os.path.join(CACHE, "*_15th.json")) if "IHSG" not in f]
    ts_ = set(tgl)
    with Pool(max(2, os.cpu_count()-1)) as pl: hs = pl.map(satu, [(f, ts_) for f in fs], chunksize=12)
    per = {}
    for h in hs:
        for x in h: per.setdefault(x[0], []).append(x)
    D = {}
    for t, xs in per.items():
        if len(xs) < 30: continue
        R = list(zip(*[rank([x[1][j] for x in xs]) for j in range(len(CIRI))])); D[t] = (xs, R)
    T = [t for t in tgl if t in D]; buang = ih[ih.index(next(t for t in ih if t >= BATAS))-20]
    LAT = [t for t in T if t < buang]; UJI = [t for t in T if t >= BATAS]
    print("tanggal latih", len(LAT), "uji", len(UJI), "baris", sum(len(D[t][0]) for t in T))
    par = lambda ts, h: ts if h < 20 else ts[::4]
    print("\n== A. DIAGNOSIS")
    ks = [x[2] for t in T for x in D[t][0]]
    print("korelasi antar komponen:"); 
    for i in range(5): print("  ", KOMP[i].ljust(12), " ".join(f"{kor([k[i] for k in ks],[k[j] for k in ks]):+.2f}" for j in range(5)))
    for h in HS:
        y = [x[3][HS.index(h)] for t in UJI for x in D[t][0] if x[3][HS.index(h)] is not None]
        print(f"h={h}: diam {100*sum(v==0 for v in y)/len(y):.0f}%  naik {100*sum(v>0 for v in y)/len(y):.0f}%  turun {100*sum(v<0 for v in y)/len(y):.0f}%", end="  ")
        pa = [sum(x[3][HS.index(h)] > 0 for x in D[t][0])/len(D[t][0]) for t in UJI if D[t][0][0][3][HS.index(h)] is not None and all(x[3][HS.index(h)] is not None for x in D[t][0])]
        if pa: print(f"porsi saham naik per tanggal: 10% terendah {100*sorted(pa)[len(pa)//10]:.0f}%, 10% tertinggi {100*sorted(pa)[-len(pa)//10]:.0f}%")
    for nm, P in (("latih", LAT), ("uji", UJI)):
        for h in HS:
            for j in range(5): 
                r = nilai(D, par(P, h), lambda d, j=j: [x[2][j] for x, _ in d], 3, h, 1, 1); print(f"  {nm} h={h:2d} {KOMP[j]:12s} IC {r['ic']:+.3f} t {r['t']:+.1f}")
            cetak(f"{nm} h={h} SKOR LAMA", nilai(D, par(P, h), lambda d: [sum(x[2]) for x, _ in d], 3, h, 1, 1))
    print("\n== B/C. SKOR BARU"); simpan = {}
    for h in HS:
        q = HS.index(h); p = len(CIRI); XX = [[0.0]*p for _ in range(p)]; XY = [0.0]*p; N = 0
        for t in LAT:
            d = [(x, r) for x, r in zip(*D[t]) if x[3][q] is not None]
            ry = rank([x[3][q] for x, _ in d])
            for (x, r), y in zip(d, ry):
                N += 1
                for i in range(p):
                    a = r[i]; XY[i] += a*y; w = XX[i]
                    for j in range(i, p): w[j] += a*r[j]
        for i in range(p):
            for j in range(i): XX[i][j] = XX[j][i]
            XX[i][i] += .01*N
        B = solusi(XX, XY); simpan[h] = dict(zip(CIRI, B)); print(f"bobot h={h}:", " ".join(f"{c} {v:+.3f}" for c, v in zip(CIRI, B)))
        f = lambda d: [sum(a*b for a, b in zip(B, r)) for _, r in d]
        cetak(f"latih h={h} BARU tutup->tutup", nilai(D, par(LAT, h), f, 3, h)); cetak(f"UJI   h={h} BARU tutup->tutup", nilai(D, par(UJI, h), f, 3, h))
        cetak(f"latih h={h} BARU buka->tutup", nilai(D, par(LAT, h), f, 4, h)); cetak(f"UJI   h={h} BARU buka->tutup", nilai(D, par(UJI, h), f, 4, h))
        for a, z in (("2019", "2021"), ("2021", "2023"), ("2023", "2025"), ("2025", "2027")):
            cetak(f"   {a}-{int(z)-1}", nilai(D, par([t for t in UJI if a <= t < z], h), f, 3, h))
    json.dump({str(h): v for h, v in simpan.items()}, open("bobot_skor.json", "w"), indent=1)     # bobot dari LATIH saja, dipakai skor_baru.py

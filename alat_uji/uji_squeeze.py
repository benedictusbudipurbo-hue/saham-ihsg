# Uji Bollinger squeeze sesuai PROTOKOL_squeeze.txt. Paralel per saham. stdlib saja.
import json, glob, os, sys, math, bisect, statistics
from multiprocessing import Pool
CACHE = sys.argv[1]
HS = (5, 10, 20)

def satu(p):
    try:
        b = [x for x in json.load(open(p)) if x.get("c")]
    except Exception:
        return [], []
    n = len(b); c = [x["c"] for x in b]
    if n < 400: return [], []
    s1 = s2 = 0.0; ma = [None]*n; up = [None]*n; lo = [None]*n; w = [None]*n
    for i in range(n):
        s1 += c[i]; s2 += c[i]*c[i]
        if i >= 20: s1 -= c[i-20]; s2 -= c[i-20]**2
        if i >= 19:
            m = s1/20; sd = math.sqrt(max(s2/20 - m*m, 0))
            ma[i], up[i], lo[i] = m, m+2*sd, m-2*sd; w[i] = 4*sd/m if m else None
    # kuantil 10% bergulir 120 hari
    sq = [False]*n; win = []
    for j in range(n):
        if w[j] is None: continue
        bisect.insort(win, w[j])
        if j >= 19+120: win.pop(bisect.bisect_left(win, w[j-120]))
        if len(win) >= 120: sq[j] = w[j] <= win[int(0.1*(len(win)-1))]
    val = []; nilai = []
    ev, semua = [], []
    akhir = {}
    for i in range(n):
        v = (b[i].get("v") or 0)*c[i]; bisect.insort(val, v)
        if i >= 60: val.pop(bisect.bisect_left(val, (b[i-60].get("v") or 0)*c[i-60]))
        if i < 260 or i+1 >= n or not c[i-1]: continue
        med = val[len(val)//2]
        if med < 1e9 or not b[i].get("v") or abs(c[i]/c[i-1]-1) >= .35: continue
        o = b[i+1].get("o") or 0
        if not o: continue
        fw = {h: c[i+h]/o-1 for h in HS if i+h < n}
        t = b[i]["t"]
        semua.append((t, fw))
        arah = 1 if c[i] > up[i] else -1 if c[i] < lo[i] else 0
        if not arah: continue
        jenis = ("sq" if any(sq[i-5:i]) else "biasa") + ("_atas" if arah > 0 else "_bawah")
        if i - akhir.get(jenis, -99) < 10: continue
        akhir[jenis] = i
        gagal = None
        if i+10 < n:
            gagal = any((c[k] < ma[k]) if arah > 0 else (c[k] > ma[k]) for k in range(i+1, i+11))
        ev.append((t, jenis, fw, gagal))
    return ev, semua

if __name__ == "__main__":
    fs = [f for f in glob.glob(os.path.join(CACHE, "*_15th.json")) if "IHSG" not in f]
    with Pool(max(2, os.cpu_count()-1)) as pl:
        hs = pl.map(satu, fs, chunksize=8)
    per = {}
    for _, s in hs:
        for t, fw in s:
            for h, v in fw.items(): per.setdefault((t, h), []).append(v)
    med = {k: statistics.median(v) for k, v in per.items()}
    out = {}
    for ev, _ in hs:
        for t, j, fw, g in ev:
            per_ = "latih" if t < "2019-01-01" else "uji"
            if t < "2011-01-01": continue
            d = out.setdefault((per_, j), {"g": [], **{h: [] for h in HS}})
            for h, v in fw.items(): d[h].append((t, v - med[(t, h)]))
            if g is not None: d["g"].append(g)
    def ringkas(xs):
        if len(xs) < 30: return None
        m = sum(v for _, v in xs)/len(xs)
        byt = {}
        for t, v in xs: byt.setdefault(t, []).append(v - m)
        se = math.sqrt(sum(sum(z)**2 for z in byt.values()))/len(xs)
        return m, (m/se if se else 0), statistics.median(v for _, v in xs), len(xs), sum(v > 0 for _, v in xs)/len(xs)
    hasil = {}
    for (p, j), d in sorted(out.items()):
        r = {h: ringkas(d[h]) for h in HS}; hasil[f"{p}|{j}"] = {**{str(h): r[h] for h in HS}, "gagal": sum(d["g"])/len(d["g"]) if d["g"] else None}
        print(p, j, " ".join(f"{h}h: rata {100*r[h][0]:+.2f}% t {r[h][1]:+.1f} med {100*r[h][2]:+.2f}% n {r[h][3]} naik {100*r[h][4]:.0f}%" if r[h] else f"{h}h: -" for h in HS),
              "gagal %.0f%%" % (100*hasil[f'{p}|{j}']["gagal"]) if hasil[f"{p}|{j}"]["gagal"] is not None else "")
    json.dump(hasil, open(os.path.join(os.path.dirname(__file__), "hasil_squeeze.json"), "w"))

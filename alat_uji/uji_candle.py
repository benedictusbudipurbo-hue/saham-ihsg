# Uji pola candlestick, PROTOKOL_candle.txt. python alat_uji/uji_candle.py cache/<tgl> -> uji_candle.json
import glob, json, math, os, statistics as st, sys
from multiprocessing import Pool
AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, AKAR)
import skor_baru as SB
from latihan import fraksi
HS = (1, 5, 10, 20)
BULL = ("hammer", "hammer terbalik", "engulfing", "piercing", "harami", "morning star", "doji", "tiga prajurit", "marubozu")
BEAR = ("hanging man", "shooting star", "engulfing", "dark cloud", "harami", "evening star", "doji", "tiga gagak", "marubozu")

def pola(b, i, s, d=1):
    """pola pada bar i. d=1 bullish; d=-1 = harga dicerminkan (bearish). Kembali indeks pola 0..8."""
    def L(j):
        x = b[j]; o, c = d*x["o"], d*x["c"]; h, l = (x["h"], x["l"]) if d > 0 else (-x["l"], -x["h"])
        return o, h, l, c
    o, h, l, c = L(i); R = h-l; B = abs(c-o); fr = 4*fraksi(b[i]["c"])
    if R < .5*s or R < fr: return []
    o1, h1, l1, c1 = L(i-1); B1 = abs(c1-o1); R1 = h1-l1; o2, h2, l2, c2 = L(i-2); B2 = abs(c2-o2); R2 = h2-l2
    bes = lambda B_, R_: B_ >= .6*s and B_ >= .6*R_
    turun = lambda k: L(k)[3]-L(k-5)[3] <= -.5*s*math.sqrt(5)
    at, bw = h-max(o, c), min(o, c)-l; out = []
    if turun(i-1):
        if B <= .35*R and bw >= 2*B and bw >= .55*R and at <= .15*R: out.append(0)
        if B <= .35*R and at >= 2*B and at >= .55*R and bw <= .15*R: out.append(1)
        if B <= .08*R: out.append(6)
    if turun(i-2):
        if c1 < o1 and c > o and o <= c1 and c >= o1 and B > B1 and B1 > 0 and B >= .5*R: out.append(2)
        if c1 < o1 and bes(B1, R1) and c > o and o <= c1 and (o1+c1)/2 < c < o1: out.append(3)
        if c1 < o1 and bes(B1, R1) and max(o, c) <= o1 and min(o, c) >= c1 and B <= .5*B1: out.append(4)
    if turun(i-3) and c2 < o2 and bes(B2, R2) and B1 <= .5*B2 and c > o and bes(B, R) and c > (o2+c2)/2: out.append(5)
    if c > o and c1 > o1 and c2 > o2 and bes(B, R) and bes(B1, R1) and bes(B2, R2) and c > c1 > c2: out.append(7)
    if c > o and B >= .9*R and bes(B, R): out.append(8)
    return out

def satu(p):
    b = [x for x in SB.muat([p]) if x.get("o") and x["l"] <= min(x["o"], x["c"])*1.0001 and x["h"] >= max(x["o"], x["c"])*.9999]
    n = len(b); c = [x["c"] for x in b]; v = [(x.get("v") or 0)*x["c"] for x in b]; semua, ev, akhir = [], [], {}; diam = 0
    if n < 300: return [], [], 0, 0
    import bisect
    w = []; g = [0]+[c[i]/c[i-1]-1 for i in range(1, n)]; sg = sg2 = 0.0
    for i in range(n):
        bisect.insort(w, v[i]); sg += g[i]; sg2 += g[i]**2
        if i >= 60: w.pop(bisect.bisect_left(w, v[i-60])); sg -= g[i-60]; sg2 -= g[i-60]**2
        if b[i]["t"] < "2015-01-01" or i < 260 or i+1 >= n or not v[i] or abs(g[i]) >= .35 or w[len(w)//2] < 1e9: continue
        sd = math.sqrt(max(sg2/60-(sg/60)**2, 0))
        if not sd: continue
        o = b[i+1]["o"]; fw = [c[i+h]/o-1 if i+h < n else None for h in HS]; t = b[i]["t"]; semua.append((t, fw)); diam += b[i]["o"] == c[i-1]
        s = sd*c[i]
        for d in (1, -1):
            q = pola(b, i, s, d)
            if not q: continue
            if d > 0: tepi = min(x["l"] for x in b[i-2:i+1]) <= min(x["l"] for x in b[i-59:i+1])+s
            else: tepi = max(x["h"] for x in b[i-2:i+1]) >= max(x["h"] for x in b[i-59:i+1])-s
            for z in q:
                if i-akhir.get((d, z), -9) < 5: continue
                akhir[d, z] = i; ev.append((t, d, z, tepi, fw))
    return semua, ev, diam, len(semua)

if __name__ == "__main__":
    fs = [f for f in glob.glob(os.path.join(sys.argv[1], "*_15th.json")) if "IHSG" not in f]
    with Pool(max(2, os.cpu_count()-1)) as pl: hs = pl.map(satu, fs, chunksize=10)
    per = {}
    for s, *_ in hs:
        for t, fw in s:
            for j, x in enumerate(fw):
                if x is not None: per.setdefault((t, j), []).append(x)
    rata = {k: st.fmean(v) for k, v in per.items()}; med = {k: st.median(v) for k, v in per.items()}
    print("baris", sum(h[3] for h in hs), "buka = tutup kemarin %.0f%%" % (100*sum(h[2] for h in hs)/sum(h[3] for h in hs)))
    G = {}
    for _, ev, *_ in hs:
        for t, d, z, tepi, fw in ev:
            ms = "latih" if t < "2019-01-01" else "uji"
            for tm in ("semua", "tepi") if tepi else ("semua",):
                for j, x in enumerate(fw):
                    if x is not None: G.setdefault((d, z, tm, ms, j), {}).setdefault(t, []).append((x-rata[t, j], x > med[t, j]))
    out = {}
    for k, T in G.items():
        d, z, tm, ms, j = k; N = sum(len(v) for v in T.values()); x = [a for v in T.values() for a, _ in v]; m = st.fmean(x)
        se = math.sqrt(sum(sum(a-m for a, _ in v)**2 for v in T.values()))/N      # galat baku dikelompokkan per tanggal
        if N >= 30: out["|".join(map(str, ("bull" if d > 0 else "bear", (BULL if d > 0 else BEAR)[z], tm, ms, HS[j])))] = {"n": N, "tgl": len(T), "rata": m, "t": m/se if se else 0, "menang": sum(b for v in T.values() for _, b in v)/N}
    lolos = []
    for d, nm in ((1, BULL), (-1, BEAR)):
        print("\n==", "BULLISH" if d > 0 else "BEARISH", "(selisih % vs rata-rata saham layak; t) latih 5h | uji 1h 5h 10h 20h | menang uji 5h")
        for z in nm:
            for tm in ("semua", "tepi"):
                a = lambda ms, h: out.get(f"{'bull' if d > 0 else 'bear'}|{z}|{tm}|{ms}|{h}")
                if not a("latih", 5) or not a("uji", 5): continue
                L_, U_ = a("latih", 5), a("uji", 5); ok = d*L_["rata"] > 0 and d*U_["rata"] > 0 and abs(L_["t"]) >= 2 and abs(U_["t"]) >= 3
                if ok: lolos.append((d, z, tm))
                print(f"{z:16s}{tm:6s} n{L_['n']:6d}/{U_['n']:6d} | {100*L_['rata']:+.2f} ({L_['t']:+.1f}) | "+" ".join(f"{100*a('uji', h)['rata']:+.2f} ({a('uji', h)['t']:+.1f})" for h in HS)+f" | {100*U_['menang']:.0f}%", "LOLOS" if ok else "")
    out["_lolos"] = lolos; json.dump(out, open(os.path.join(AKAR, "uji_candle.json"), "w"), indent=0); print("\nlolos:", lolos)

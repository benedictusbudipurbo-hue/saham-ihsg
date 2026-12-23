# Uji Fibonacci retracement, PROTOKOL_fibo.txt. python alat_uji/uji_fibo.py cache/<tgl> -> uji_fibo.json
import glob, json, math, os, statistics as st, sys
from multiprocessing import Pool
AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, AKAR)
import skor_baru as SB
P = [round(.01*i, 2) for i in range(15, 91)]; FIB = {.24: "23,6%", .38: "38,2%", .5: "50%", .62: "61,8%", .79: "78,6%"}
def satu(a):
    p, semua = a; b = [x for x in SB.muat([p]) if x["l"] > 0]; n = len(b); ev = []
    if n < 200: return ev
    r = [0]+[math.log(b[i]["c"]/b[i-1]["c"]) for i in range(1, n)]; s1 = [0.]; s2 = [0.]; sv = [0.]
    for i in range(n): s1.append(s1[-1]+r[i]); s2.append(s2[-1]+r[i]**2); sv.append(sv[-1]+(b[i].get("v") or 0)*b[i]["c"])
    H = [x["h"] for x in b]; L = [x["l"] for x in b]
    arah = 1; ek = 60; pv = None      # arah 1 = sedang mencari puncak
    aktif = None
    for i in range(61, n):
        v = math.sqrt(max(0, (s2[i+1]-s2[i-59])/60-((s1[i+1]-s1[i-59])/60)**2)*250); amb = max(.06, .25*v)
        lama = ek
        if arah > 0 and H[i] >= H[ek]: ek = i
        if arah < 0 and L[i] <= L[ek]: ek = i
        balik = (arah > 0 and L[i] <= H[ek]*(1-amb)) or (arah < 0 and H[i] >= L[ek]*(1+amb))
        if balik and i > ek:
            if pv is not None:
                A = L[pv] if arah > 0 else H[pv]; B = H[ek] if arah > 0 else L[ek]; S = abs(B-A)
                if S > 0:
                    d0 = max(((B-L[j]) if arah > 0 else (H[j]-B))/S for j in range(ek+1, i+1)); aktif = [arah, B, S, [q for q in P if q > d0]]
            pv = ek; arah = -arah; ek = i; continue
        if aktif:
            d, B, S, sisa = aktif
            if (d > 0 and H[i] > B) or (d < 0 and L[i] < B): aktif = None; continue
            dep = ((B-L[i]) if d > 0 else (H[i]-B))/S; kena = [q for q in sisa if q <= dep]
            if kena:
                aktif[3] = [q for q in sisa if q > dep]
                if semua or sv[i+1]-sv[i-59] >= 60e9:
                    for q in kena:
                        h = 0 if dep >= q+.1 else None
                        for j in range(i+1, min(n, i+61)):
                            if h is not None: break
                            da = ((B-L[j]) if d > 0 else (H[j]-B))/S; na = ((B-H[j]) if d > 0 else (L[j]-B))/S
                            t, m = da >= q+.1, na <= q-.1
                            if t and m: h = -1
                            elif t: h = 0
                            elif m: h = 1
                        if h in (0, 1): ev.append((b[i]["t"], d, q, h))
    return ev
def ringkas(ev, ms):
    T = {}
    for t, d, q, h in ev:
        if (t < "2019") == (ms == "latih"): T.setdefault(q, {}).setdefault(t[:7], []).append(h)
    o = {}
    for q, nm in FIB.items():
        tet = [x for x in P if .03 <= round(abs(x-q), 2) <= .06 and min(abs(x-f) for f in FIB) > .015]; X, Y = T.get(q, {}), {}
        for x in tet:
            for m, v in T.get(x, {}).items(): Y.setdefault(m, []).extend(v)
        a = [h for v in X.values() for h in v]; c = [h for v in Y.values() for h in v]
        if len(a) < 5: continue
        ma, mc = st.fmean(a), st.fmean(c); bl = set(X) | set(Y)
        se = math.sqrt(sum((sum(h-ma for h in X.get(m, []))/len(a)-sum(h-mc for h in Y.get(m, []))/len(c))**2 for m in bl))
        o[nm] = dict(n=len(a), pantul=ma, biasa=mc, t=(ma-mc)/se if se else 0)
    return o
if __name__ == "__main__":
    fs = [f for f in glob.glob(os.path.join(sys.argv[1], "*_15th.json")) if "IHSG" not in f]
    with Pool(max(2, os.cpu_count()-1)) as pl: ev = [e for x in pl.map(satu, [(f, False) for f in fs], chunksize=10) for e in x]
    an = satu((os.path.join(sys.argv[1], "ANJT_15th.json"), True)); out = {}
    for nm, E in (("SEMUA", ev), ("naik lalu koreksi", [e for e in ev if e[1] > 0]), ("turun lalu pantulan", [e for e in ev if e[1] < 0]), ("ANJT", an)):
        for ms in ("latih", "uji"):
            r = out[nm+"|"+ms] = ringkas(E, ms)
            for k, v in r.items(): print(f"{nm:20s}{ms:6s}{k:6s} n{v['n']:6d} memantul {100*v['pantul']:.1f}% vs biasa {100*v['biasa']:.1f}%  selisih {100*(v['pantul']-v['biasa']):+.1f} t {v['t']:+.1f}")
    json.dump(out, open(os.path.join(AKAR, "uji_fibo.json"), "w"), indent=0)

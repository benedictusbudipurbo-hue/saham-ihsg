# PROTOKOL_dividen_ubah.txt. python uji_dividen_ubah.py luar <divluar> <folder harga> <utama|lain1|lain2> <keluar.json> | nilai <utama.json> [lain.json ...] | indo <cache/tgl> <lama> <jkse_lama> <bei> <div> <LOLOS,...>
import bisect, glob, json, os, random, statistics as st, sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_luar import N4, ciri
W = timezone(timedelta(hours=7)); KL = ("NAIK", "SEGAR", "TURUN", "MULAI", "TANPA"); AR = dict(zip(KL, (1, 1, -1, 1, -1))); f = st.fmean; o_ = lambda s: date.fromisoformat(s).toordinal()
tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 2 else 0
def baca(p): return sorted((datetime.fromtimestamp(t, W).toordinal(), a) for t, a in json.load(open(p)) if a > 0) if os.path.exists(p) else []
def keadaan(E, x, awal):
    """E [(hari, dividen)] terurut, x hari keputusan, awal = hari harga pertama -> himpunan kelompok"""
    n = bisect.bisect_right(E, (x, 1e18)); tua = x-awal >= 1095
    if not n or x-E[n-1][0] > 765: return ("TANPA",) if tua else ()
    d = E[n-1][0]
    if x-d > 400: return ("TURUN",)
    a = b = 0
    for h, v in E[max(0, n-40):n]:
        if h > d-330: a += v
        elif h > d-695: b += v
    if not b: return ("MULAI",) if tua else ()
    return (("NAIK", "SEGAR") if x-d <= 92 else ("NAIK",)) if a >= 1.1*b else ("TURUN",) if a <= .9*b else ("TETAP",)
def bulanan(R, DV, aw, T, M, GS, a0="", mn=15):
    """tiap geseran -> [(tgl, [(kode, kelompok, dekat, imbal + dividen)])]"""
    Z = {k: [(h, v) for h, v in DV.get(k, [])] for k, _, _ in R}; o = []; oT = [o_(t) for t in T]
    for s in GS:
        G = []
        for i, j in zip(M[s], M[s][1:]):
            if T[i] < a0: continue
            q = []
            for k, F, P in R:
                if T[i] in F and T[i+1] in P and T[j+1] in P:
                    E = Z[k]; u = bisect.bisect_right(E, (oT[i+1], 1e18)); w = bisect.bisect_right(E, (oT[j+1], 1e18)); q.append((k, keadaan(E, oT[i], aw[k]), F[T[i]][15], P[T[j+1]]/P[T[i+1]]-1+sum(v for _, v in E[u:w])/DV["_p"][k](T[i+1])))
            if len(q) >= mn: G.append((T[i], q))
        o.append(G)
    return o
class Harga:
    """harga tercatat (bukan indeks imbal) terakhir s.d. tanggal, untuk dividen/harga"""
    def __init__(s, b): s.t = [x[0] for x in b]; s.c = [x[1] for x in b]
    def __call__(s, t): return s.c[max(0, bisect.bisect_right(s.t, t)-1)]
def bersih(E, H): return [(h, v) for h, v in E if v <= .3*H(date.fromordinal(h).isoformat())]
def ukur(G, kl, cara="semua"):
    o = {}; to = []; pg = set(); kn = []
    for t, q in G:
        z = [x for x in q if kl in x[1]]
        if len(z) < 5: continue
        if cara == "dekat":
            L = sorted(q, key=lambda x: (x[2], x[0])); n = len(L); g = {x[0]: 5*i//n for i, x in enumerate(L)}; r = [f(x[3] for x in L if g[x[0]] == c) for c in range(5)]; b = f(r[g[x[0]]] for x in z)
        elif cara == "bayar":
            y = [x[3] for x in q if x[1] and "TANPA" not in x[1]]
            if len(y) < 5: continue
            b = f(y)
        else: b = f(x[3] for x in q)
        o[t[:7]] = f(x[3] for x in z)-b; md = st.median(x[3] for x in q); kn += [x[3] > md for x in z]; S = {x[0] for x in z}; to.append(len(S-pg)/len(S)); pg = S
    return o, f(kn) if kn else None, f(to[1:]) if len(to) > 1 else None
def rata(D):
    Z = defaultdict(list); [Z[m].append(x) for d in D for m, x in d.items()]; return {m: f(v) for m, v in sorted(Z.items())}
def acak(G):
    """tukar kelompok antar saham (tetap per saham sepanjang masa)"""
    K = sorted({x[0] for _, q in G for x in q}); Y = K[:]; random.Random(1).shuffle(Y); m = dict(zip(K, Y)); o = []
    for t, q in G: h = {x[0]: x[1] for x in q}; o.append((t, [(x[0], h.get(m[x[0]], ()), x[2], x[3]) for x in q]))
    return o
def susun_bursa(a):
    nm, sf, X, bt, ind, D, DD = a; from uji_negara import semu
    ada = set(os.listdir(D)); X = [k for k in dict.fromkeys(X.split()) if "s_"+k+sf+".json" in ada]
    if not X: return None
    T = [t for t in sorted(semu(D, sf, " ".join(X))) if t[:7] <= bt]; n = len(T); GS = (0, 10); M = {s: [i for i in range(253, n-2) if T[i-s][:7] != T[i-s-1][:7]] for s in GS}; S = sorted({i for v in M.values() for i in v}); R = []; DV = {"_p": {}}; aw = {}
    for k in X:
        p = os.path.join(D, "s_"+k+sf+".json"); r = ciri((k, p, T, S, 0))
        if r: b = json.load(open(p)); H = Harga(b); DV["_p"][k] = H; DV[k] = bersih(baca(os.path.join(DD, "s_"+k+sf+".json")), H); aw[k] = o_(b[0][0]); R.append(r)
    G = bulanan(R, DV, aw, T, M, GS); isi = {k: f(sum(k in x[1] for x in q) for _, q in G[0]) for k in KL} if G[0] else {}
    H = {c+"|"+k: rata([ukur(g, k, c)[0] for g in G]) for c in ("semua", "dekat", "bayar") for k in KL}; H |= {"acak|"+k: rata([ukur(acak(g), k)[0] for g in G]) for k in KL}
    return nm, H, len(R), len(G[0]), isi
def cetak(L, wajib):
    LL = []
    for c in ("semua", "dekat", "bayar", "acak"):
        for k in KL:
            X = {n: h[c+"|"+k] for n, h in L.items() if len(h[c+"|"+k]) >= 24}
            if not X: continue
            d = rata(X.values()); v = list(d.values()); t = tt(v); a = AR[k]; nb = sum(a*f(x.values()) > 0 for x in X.values()); p1 = [x for m, x in d.items() if m < "2016"]; p2 = [x for m, x in d.items() if m >= "2016"]; s1, s2 = (f(p1) if p1 else 0), (f(p2) if p2 else 0); ok = c == "semua" and a*t >= 2.6 and nb >= wajib and a*s1 > 0 and a*s2 > 0
            print(f"{c:6s} {k:6s} {100*f(v):+.2f}%/bln t {t:+.1f} searah {nb}/{len(X)} | s.d.2015 {100*s1:+.2f} sejak2016 {100*s2:+.2f} | "+" ".join(f"{n[:7]} {100*f(x.values()):+.2f}" for n, x in X.items())+(" LOLOS CARI" if ok else ""))
            if ok: LL.append(k)
    print("lolos:", LL)
def main():
    md = sys.argv[1]
    if md == "luar":
        DD, D, kel, OUT = sys.argv[2:6]
        if kel == "utama": B = [(k, sf, X, bt, i, D, DD) for k, (i, sf, bt, X) in N4.items()]
        else:
            from uji_negara import NG as N1
            from uji_negara2 import NG as N2
            B = [(k, v[1], v[2], "2026-11", v[0], D, DD) for k, v in (N1 if kel == "lain1" else N2).items()]
        with Pool(2 if kel == "utama" else 1) as p: R = [r for r in p.imap_unordered(susun_bursa, B) if r]
        for r in R: print(r[0], r[2], "saham", r[3], "bulan", {k: round(v) for k, v in r[4].items()})
        json.dump({r[0]: r[1] for r in R}, open(OUT, "w"))
    elif md == "nilai":
        cetak(json.load(open(sys.argv[2])), 5)
        if len(sys.argv) > 3: print("\nTAMBAHAN (tidak menentukan)"); L = {}; [L.update(json.load(open(p))) for p in sys.argv[3:]]; cetak(L, 99)
    else:
        C, FL, J, FB, DD, LL = sys.argv[2:8]; GS = (0, 5, 10, 15); z = json.load(open(J))["chart"]["result"][0]
        T = {datetime.fromtimestamp(t, W).strftime("%Y-%m-%d") for t, x in zip(z["timestamp"], z["indicators"]["quote"][0]["close"]) if x}; ma = max(T); T |= {x["t"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c") and x["t"] > ma}; T = sorted(t for t in T if t > "1998-07"); n = len(T); B = []
        LM = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(FL, "*.json"))}; BR = {os.path.basename(p)[:-10]: p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}
        for k in sorted(set(LM) | set(BR)):
            y = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(BR[k])) if x.get("c")] if k in BR else []; l = [(x[0], x[4], x[5] or 0) for x in json.load(open(LM[k]))["b"] if x[4]] if k in LM else []; l = [x for x in l if not y or x[0] < y[0][0]]
            if y and (not l or .4 < y[0][1]/l[-1][1] < 2.5): y = l+y
            if y or l: B.append((k, y or l))
        from uji_irisan import bar_bei
        BB = [(os.path.basename(p)[:-4], [(x["t"], x["c"], x["v"], x["nl"]) for x in bar_bei(p)]) for p in sorted(glob.glob(os.path.join(FB, "*.csv")))]
        M = {s: [i for i in range(270, n-2) if T[i-s][:7] != T[i-s-1][:7] and T[i] >= "2009"] for s in GS}; S = sorted({i for v in M.values() for i in v}); D = {}; HY = {k: Harga(b) for k, b in B}
        with Pool(3) as pl:
            for nm, X, a0 in (("Y", B, ""), ("BEI", BB, "2021-02-20")):
                R = sorted((x for x in pl.imap_unordered(ciri, [(k, os.path.join(FB, k+".csv") if nm == "BEI" else b, T, S, 1e9) for k, b in X if b], chunksize=12) if x), key=lambda x: x[0]); HR = {k: Harga(b) for k, b in X if b}; DV = {k: bersih(baca(os.path.join(DD, k+".json")), HY.get(k, HR[k])) for k, _, _ in R}; DV["_p"] = {k: HY.get(k, HR[k]) for k, _, _ in R}; D[nm] = bulanan(R, DV, {k: o_(b[0][0]) if nm == "Y" else min(o_(b[0][0]), o_(HY[k].t[0]) if k in HY else 10**9) for k, b in X if b}, T, M, GS, a0, 20)
        for k in LL.split(","):
            for c in ("semua", "dekat", "bayar", "acak"):
                E = {nm: [ukur(acak(g) if c == "acak" else g, k, "semua" if c == "acak" else c) for g in D[nm]] for nm in D}; t = f(tt(list(e[0].values())) for e in E["Y"]); m = f(f(e[0].values()) for e in E["Y"]); ms = []
                for a, b in (("2009", "2015"), ("2015", "2020"), ("2020", "2100")): ms.append(f(f([x for u, x in e[0].items() if a <= u < b] or [0]) for e in E["Y"]))
                ms.append(f(f(e[0].values()) for e in E["BEI"])); to = f(e[2] for e in E["Y"]); a = AR[k]; print(f"INDO {c:6s} {k:6s} {100*m:+.2f}%/bln t {t:+.1f} | masa {' '.join(f'{100*x:+.2f}' for x in ms)} | di atas saham tengah {100*f(e[1] for e in E['Y']):.0f}% (BEI {100*f(e[1] for e in E['BEI']):.0f}%) | ganti {100*to:.0f}% bersih {100*(m-2*.0067*to):+.2f} | isi {f(sum(k in x[1] for x in q) for _, q in D['Y'][0]):.0f} saham", "LOLOS" if c == "semua" and a*t >= 2 and sum(a*x > 0 for x in ms) >= 3 else "")
if __name__ == "__main__": main()

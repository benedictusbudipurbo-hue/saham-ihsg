# PROTOKOL_jatuh.txt. python uji_jatuh.py luar <negara4> <keluar> | nilai <luar.json> | indosiap <cache/tgl> <lama> <bei> <keluar> | indo <keluar> <jkse_lama> <cache/tgl> <ciri:arah ...>
import glob, json, math, os, statistics as st, sys
from collections import defaultdict
from itertools import accumulate
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_keluar3 import siap
f = st.fmean; HZ = 120; NM = ["gejolakNaik", "jarakPuncak", "naik250", "naik20", "maks20", "turunTerdalam", "transaksi", "ramai", "umur", "pernah"]
tt = lambda d: f(d)/st.stdev(d)*len(d)**.5
def kerja(a):
    """satu potong saham -> {hari: [(kode, gejolak, ciri, jatuh, hasil 120 hari)]}"""
    nm, X, T, aw, mn = a; ti = {t: i for i, t in enumerate(T)}; n = len(T); O = []
    for k, src in X:
        z = siap(src, ti, n)
        if not z: continue
        b, L, P, Tb, ad, nl = z; r = [0.0]+[y-x for x, y in zip(L, L[1:])]; q1, q2, qn = ([0.0]+list(accumulate(v)) for v in (r, [x*x for x in r], nl)); ix = {t: i for i, t in enumerate(Tb)}
        sd = lambda e, w: math.sqrt(max((q2[e]-q2[e-w])/w-((q1[e]-q1[e-w])/w)**2, 0)); w120 = [L[i]-L[i-120] if i >= 120 else 0.0 for i in range(len(L))]
        for d in range(260, n-HZ-1, 20):
            if T[d] < aw: continue
            i = ix.get(d)
            if i is None or i < 251 or not b[i][2] or ad[i+1]-ad[i-59] < 45: continue
            tr = st.median(nl[i-59:i+1])
            if mn and tr < mn: continue
            g = sd(i+1, 250)
            if g < 1e-4: continue
            J = L[i-249:i+1]; pk = J[0]; dd = 0
            for x in J: pk = max(pk, x); dd = min(dd, x-pk)
            p0 = P[d+1]; v = qn[i+1]-qn[i-249]
            O.append((d, k, g, [sd(i+1, 60)/g, L[i]-max(J), L[i]-L[i-250], L[i]-L[i-20], max(r[i-19:i+1]), dd, tr, (qn[i+1]-qn[i-19])/v if v else 0, i, min(w120[max(120, i-749):i+1])], int(min(P[d+2:d+2+HZ]) <= .7*p0), P[d+1+HZ]/p0-1))
    return nm, T, O
def kumpul(R):
    D = defaultdict(list); T = None
    for nm, T, O in R: [D[o[0]].append(o[1:]) for o in O]
    return [(T[d], sorted(q)) for d, q in sorted(D.items()) if len(q) >= 20]
def auc(P):
    """P = [(nilai, jatuh)] -> (menang, pasangan)"""
    s = sorted(P); w = p0 = 0; i = 0; n1 = sum(x[1] for x in s); n0 = len(s)-n1
    while i < len(s):
        j = i; a1 = 0
        while j < len(s) and s[j][0] == s[i][0]: a1 += s[j][1]; j += 1
        a0 = j-i-a1; w += a1*(p0+a0/2); p0 += a0; i = j
    return w, n1*n0
def deret(G, val, kel=True):
    H = defaultdict(list)
    for t, q in G:
        m = len(q); u = sorted(q, key=lambda x: x[1]); B = [u[g*m//5:(g+1)*m//5] for g in range(5)] if kel else [q]; Z = [auc([(val(x), x[3]) for x in w]) for w in B]; w, p = (sum(z) for z in zip(*Z))
        if p >= 5: H[t[:4]+("a" if t[5:7] <= "06" else "b")].append(w/p-.5)
    return {k: f(v) for k, v in sorted(H.items())}
def rata(E):
    Z = defaultdict(list); [Z[t].append(x) for e in E for t, x in e.items()]; return {t: f(v) for t, v in sorted(Z.items())}
def skor(G, LL):
    """tiap baris ditambah K (0..1), makin besar makin berisiko"""
    o = []
    for t, q in G:
        m = len(q); pr = lambda val: {x[0]: i/(m-1) for i, x in enumerate(sorted(q, key=lambda x: (val(x), x[0])))}; g = pr(lambda x: x[1]); C = [pr(lambda x, j=j, a=a: a*x[2][j]) for j, a in LL]; o.append((t, [x+[g[x[0]], .5*g[x[0]]+.5*f(c[x[0]] for c in C)] for x in map(list, q)]))
    return o
def potong(X, n=6): return [X[i::n] for i in range(n)]
if __name__ == "__main__":
    md = sys.argv[1]
    if md == "luar":
        from uji_luar import N4
        from uji_negara import semu
        D, OUT = sys.argv[2:4]; ada = set(os.listdir(D)); TG = []
        for nm, (_, sf, bt, L) in N4.items(): K = [k for k in dict.fromkeys(L.split()) if "s_"+k+sf+".json" in ada]; T = [t for t in sorted(semu(D, sf, " ".join(K))) if t[:7] <= bt]; TG += [(nm, x, T, "", 0) for x in potong([(k, os.path.join(D, "s_"+k+sf+".json")) for k in K], 3)]
        with Pool(3) as pl: R = pl.map(kerja, TG, chunksize=1)
        H = {nm: kumpul([r for r in R if r[0] == nm]) for nm in N4}; [print(nm, len(g), "tanggal", len({x[0] for _, q in g for x in q}), "saham, jatuh", round(100*f(x[3] for _, q in g for x in q)), "%") for nm, g in H.items()]; json.dump(H, open(OUT, "w"))
    elif md == "nilai":
        H = json.load(open(sys.argv[2])); LL = []; g = {nm: deret(G, lambda x: x[1], False) for nm, G in H.items()}; d = rata(g.values()); print(f"gejolak saja: AUC {.5+f(d.values()):.3f} t {tt(list(d.values())):+.1f} |", " ".join(f"{.5+f(v.values()):.2f}" for v in g.values()))
        for j, c in enumerate(NM):
            E = {nm: deret(G, lambda x: x[2][j]) for nm, G in H.items()}; d = rata(E.values()); m = f(d.values()); t = tt(list(d.values())); sg = 1 if m > 0 else -1; nb = sum(sg*f(e.values()) > 0 for e in E.values()); p1, p2 = f(x for k, x in d.items() if k < "2016"), f(x for k, x in d.items() if k >= "2016"); ok = abs(t) >= 3 and nb >= 5 and sg*p1 > 0 and sg*p2 > 0
            print(f"{c:14s} AUC setara gejolak {.5+m:.3f} t {t:+.1f} searah {nb}/6 | {.5+p1:.3f} {.5+p2:.3f} |", " ".join(f"{.5+f(e.values()):.2f}" for e in E.values()), "LOLOS" if ok else "")
            if ok: LL.append(f"{c}:{sg}")
        print("lolos:", LL)
        if LL:
            q = [(NM.index(x.split(":")[0]), int(x.split(":")[1])) for x in LL]
            for nm, G in H.items():
                Z = skor(G, q); a, b = (f(deret(Z, lambda x, i=i: x[i], False).values())+.5 for i in (5, 6)); por = lambda s: 100*f(x[3] for _, w in Z for x in sorted(w, key=lambda x: x[6])[s]); print(f"{nm:20s} AUC G {a:.3f} K {b:.3f} | jatuh: aman {f(100*f(x[3] for x in sorted(w, key=lambda x: x[6])[:len(w)//5]) for _, w in Z):.0f}% berisiko {f(100*f(x[3] for x in sorted(w, key=lambda x: x[6])[-(len(w)//5):]) for _, w in Z):.0f}% semua {f(100*f(x[3] for x in w) for _, w in Z):.0f}%")
    elif md == "indosiap":
        C, FL, FB, OUT = sys.argv[2:6]; X = []; LM = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(FL, "*.json"))}; BR = {os.path.basename(p)[:-10]: p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}; cn = defaultdict(int)
        for k in sorted(set(LM) | set(BR)):
            y = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(BR[k])) if x.get("c")] if k in BR else []; l = [(x[0], x[4], x[5] or 0) for x in json.load(open(LM[k]))["b"] if x[4]] if k in LM else []; l = [x for x in l if not y or x[0] < y[0][0]]
            if l and (not y or .4 < y[0][1]/l[-1][1] < 2.5): X.append((k, l+y))
            else: X += [(k+e, x) for e, x in (("_lama", l), ("", y)) if x]
            for x in l+y: cn[x[0]] += x[2] > 0
        T = sorted(t for t, c in cn.items() if c >= 20 and t < "2026-12-24"); XB = [(os.path.basename(p)[:-4], p) for p in sorted(glob.glob(os.path.join(FB, "*.csv")))]
        with Pool(3) as pl: R = pl.map(kerja, [("Y", x, T, "2004", 1e9) for x in potong(X)]+[("BEI", x, [t for t in T if t >= "2017"], "2021", 1e9) for x in potong(XB)], chunksize=1)
        H = {nm: kumpul([r for r in R if r[0] == nm]) for nm in ("Y", "BEI")}; json.dump(H, open(OUT, "w")); print("Indonesia siap (belum dinilai)", {k: len(v) for k, v in H.items()})
    else:
        from datetime import datetime, timedelta, timezone
        from uji_portofolio import tegang
        H = json.load(open(sys.argv[2])); q = [(NM.index(x.split(":")[0]), int(x.split(":")[1])) for x in sys.argv[5:]]; z = json.load(open(sys.argv[3]))["chart"]["result"][0]; W = timezone(timedelta(hours=7)); I = {datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"): c for t, c in zip(z["timestamp"], z["indicators"]["quote"][0]["close"]) if c}; I.update({x["t"]: x["c"] for x in json.load(open(os.path.join(sys.argv[4], "IHSG_15th.json"))) if x.get("c")}); TT = sorted(I); g = dict(zip(TT, tegang([I[t] for t in TT])))
        MS = (("Y", "2004", "2012"), ("Y", "2012", "2019"), ("Y", "2019", "2100"), ("BEI", "2021", "2100")); Z = {nm: skor(G, q) if q else [(t, [x+[x[1], x[1]] for x in w]) for t, w in G] for nm, G in H.items()}
        E = {nm: [deret(G, lambda x, i=i: x[i], False) for i in (5, 6)] for nm, G in Z.items()}; d = {k: E["Y"][1][k]-E["Y"][0][k] for k in E["Y"][0]}; 
        print(f"Yahoo AUC G {.5+f(E['Y'][0].values()):.3f} K {.5+f(E['Y'][1].values()):.3f} beda {f(d.values()):+.3f}", f"t {tt(list(d.values())):+.2f}" if q else "", f"| BEI G {.5+f(E['BEI'][0].values()):.3f} K {.5+f(E['BEI'][1].values()):.3f}"); print("  beda per masa:", " ".join(f"{f(E[nm][1][k]-E[nm][0][k] for k in E[nm][0] if a <= k < b):+.3f}" for nm, a, b in MS))
        def tingkat(l, G, i):
            o = []
            for s in (lambda w: w[:len(w)//5], lambda w: w[-(len(w)//5):], lambda w: w): U = [s(sorted(w, key=lambda x: (x[i], x[0]))) for _, w in G]; o.append((100*f(f(x[3] for x in w) for w in U), 100*f(f(x[4] for x in w) for w in U)))
            print(f"  {l:28s} {len(G):3d} tgl | jatuh: aman {o[0][0]:.0f}% berisiko {o[1][0]:.0f}% semua {o[2][0]:.0f}% | hasil 120 hari: aman {o[0][1]:+.1f}% berisiko {o[1][1]:+.1f}% semua {o[2][1]:+.1f}%")
        for i, c in ((5, "G"), (6, "K"))[:2 if q else 1]:
            for nm, a, b in MS: tingkat(f"{c} {nm} {a}-{b}", [x for x in Z[nm] if a <= x[0] < b], i)
            for l, v in (("tegang", True), ("biasa", False)): tingkat(f"{c} Y pasar {l}", [x for x in Z["Y"] if bool(g.get(x[0])) == v], i)

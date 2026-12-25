# PROTOKOL_teman.txt. python uji_teman.py luar <negara4> <keluar> | nilai <luar.json> | indosiap <cache/tgl> <lama> <bei> <keluar> | indo <keluar> <ciri|sisi|arah ...>
import glob, json, math, os, statistics as st, sys
from collections import defaultdict
from heapq import nlargest
from itertools import accumulate
from multiprocessing import Pool
from operator import mul
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_keluar3 import siap
f = st.fmean; GS = (0, 5, 10, 15); NM = ["ikut", "ikutTurun", "sendiri", "naikSisa", "lambat", "temanNaik", "temanSusul", "temanSetahun", "diam"]
def tt(d): return f(d)/st.stdev(d)*len(d)**.5
def beta(x, y):
    mx = f(x); vx = sum(map(mul, x, x))-len(x)*mx*mx; return (sum(map(mul, x, y))-mx*sum(y))/vx if vx > 1e-12 else 0.0
def baku(x):
    m = f(x); x = [a-m for a in x]; s = math.sqrt(sum(map(mul, x, x))); return [a/s for a in x] if s > 1e-9 else None
def ciri(X, i, prm):
    """X = {kode: (harga log harian LG)}; prm = daftar kode; -> {kode: 9 ciri} memakai data s.d. hari i"""
    R = {k: [X[k][j]-X[k][j-1] for j in range(i-249, i+1)] for k in prm}; n = len(prm); M = [sum(z)/n for z in zip(*R.values())]
    LM = [0.0]+list(accumulate(M)); lg = [LM[j]-LM[j-5] for j in range(5, 250)]; bl = baku(lg); tr = [j for j, x in enumerate(M) if x < 0]; nk = [j for j, x in enumerate(M) if x > 0]; o = {}; Z = {}
    for k in prm:
        r = R[k]; b = beta(M, r); a = f(r)-b*f(M); e = [y-b*x for x, y in zip(M, r)]; s = st.pstdev(e); y = baku(r[5:])
        if s < 1e-6 or not y: continue
        o[k] = [b, beta([M[j] for j in tr], [r[j] for j in tr])-beta([M[j] for j in nk], [r[j] for j in nk]), s, sum(e[:-21])/(s*229**.5), sum(map(mul, bl, y)), None, None, None, sum(abs(x) < 1e-9 for x in r)/250]
        L = X[k]; Z[k] = baku([L[j]-L[j-3] for j in range(i, i-249, -3)])
    K = [k for k in o if Z[k]]; C = {k: [] for k in K}
    if os.environ.get("TANPA_TEMAN"):      # Indonesia: ciri teman tidak lolos cari, jadi tidak dihitung
        for k in K: o[k][5:8] = 0.0, 0.0, 0.0
        return {k: o[k] for k in K}
    for p, k in enumerate(K):
        z = Z[k]
        for q in K[p+1:]: c = sum(map(mul, z, Z[q])); C[k].append((c, q)); C[q].append((c, k))
    g20 = {k: X[k][i]-X[k][i-20] for k in K}; g1 = {k: X[k][i-21]-X[k][i-250] for k in K}
    for k in K: t = [q for _, q in nlargest(10, C[k])]; u = f(g20[q] for q in t); o[k][5:8] = u, u-g20[k], f(g1[q] for q in t)
    return {k: v for k, v in o.items() if v[5] is not None}
def muat(X, T, mn):
    ti = {t: i for i, t in enumerate(T)}; n = len(T); D = {}
    for k, src in X:
        z = siap(src, ti, n)
        if not z: continue
        b, L, P, Tb, ad, nl = z; el = {}; lp = [math.log(x) if x else 0.0 for x in P]
        for p in range(251, len(b)):
            if b[p][2] and ad[p+1]-ad[p-59] >= 45: el[Tb[p]] = p
        D[k] = (lp, el, nl, Tb[0])
    return D
def geseran(a):
    nm, X, T, aw, mn, s = a; n = len(T); D = muat(X, T, mn); LG = {k: v[0] for k, v in D.items()}; Mi = [i for i in range(253, n-2) if T[i-s][:7] != T[i-s-1][:7] and T[i] >= aw]; G = []
    for i, j in zip(Mi, Mi[1:]):
        pr = sorted(k for k, (lp, el, nl, t0) in D.items() if i in el and t0 <= i-251 and (not mn or st.median(nl[el[i]-59:el[i]+1]) >= mn))
        if len(pr) < 20: continue
        c = ciri(LG, i, pr); G.append((T[i], [(k, [round(x, 6) for x in v], round(LG[k][i]-max(LG[k][i-249:i+1]), 6), round(math.exp(LG[k][j+1]-LG[k][i+1])-1, 6), round(LG[k][i]-LG[k][i-250], 6), st.median(D[k][2][D[k][1][i]-59:D[k][1][i]+1])) for k, v in sorted(c.items())]))
    return nm, s, G
def selisih(G, j, sisi, puncak=False):
    o = {}; kn = []; to = []; pg = set(); a = -1 if sisi == "atas" else 1
    for t, q in G:
        y = [x[3] for x in q]; m = len(q)
        if puncak:
            u = sorted(q, key=lambda x: (x[2], x[0])); d = []
            for g in range(5): w = sorted(u[g*m//5:(g+1)*m//5], key=lambda x: (a*x[1][j], x[0])); z = w[:max(1, len(w)//5)]; d.append(f(x[3] for x in z)-f(x[3] for x in w))
            o[t[:7]] = f(d); continue
        z = sorted(q, key=lambda x: (a*x[1][j], x[0]))[:max(3, m//5)]; md = st.median(y); o[t[:7]] = f(x[3] for x in z)-f(y); kn += [x[3] > md for x in z]; S = {x[0] for x in z}; to.append(len(S-pg)/len(S)); pg = S
    return o, kn, to
def rata(E):
    Z = defaultdict(list); [Z[t].append(x) for e in E for t, x in e.items()]; return {t: f(v) for t, v in sorted(Z.items())}
if __name__ == "__main__":
    md = sys.argv[1]
    if md == "luar":
        from uji_luar import N4
        from uji_negara import semu
        D, OUT = sys.argv[2:4]; ada = set(os.listdir(D)); TG = []; H = defaultdict(dict)
        for nm, (_, sf, bt, L) in N4.items():
            K = [k for k in dict.fromkeys(L.split()) if "s_"+k+sf+".json" in ada]; X = [(k, os.path.join(D, "s_"+k+sf+".json")) for k in K]; T = [t for t in sorted(semu(D, sf, " ".join(K))) if t[:7] <= bt]; TG += [(nm, X, T, "", 0, s) for s in GS]
        with Pool(3) as pl:
            for nm, s, G in pl.imap_unordered(geseran, sorted(TG, key=lambda x: -len(x[1])*len(x[2]))): H[nm][s] = {f"{c}|{z}": selisih(G, j, z)[0] for j, c in enumerate(NM) for z in ("atas", "bawah")}; print(nm, s, len(G), "bln", round(f(len(q) for _, q in G)) if G else 0, "saham", flush=True)
        json.dump(H, open(OUT, "w"))
    elif md == "luarsiap":      # tanpa ciri teman, semua baris disimpan (uji_sisa.py bagian B)
        from uji_luar import N4
        from uji_negara import semu
        os.environ["TANPA_TEMAN"] = "1"; D, OUT = sys.argv[2:4]; ada = set(os.listdir(D)); TG = []; R = {nm: {} for nm in N4}
        for nm, (_, sf, bt, L) in N4.items():
            K = [k for k in dict.fromkeys(L.split()) if "s_"+k+sf+".json" in ada]; X = [(k, os.path.join(D, "s_"+k+sf+".json")) for k in K]; T = [t for t in sorted(semu(D, sf, " ".join(K))) if t[:7] <= bt]; TG += [(nm, X, T, "", 0, s) for s in GS]
        with Pool(3) as pl:
            for nm, s, G in pl.imap_unordered(geseran, sorted(TG, key=lambda x: -len(x[1])*len(x[2]))): R[nm][s] = G
        json.dump(R, open(OUT, "w")); print("luar siap")
    elif md == "nilai":
        H = json.load(open(sys.argv[2])); LL = []
        for key in (f"{c}|{z}" for c in NM for z in ("atas", "bawah")):
            B = {nm: rata([g[key] for g in h.values()]) for nm, h in H.items()}; d = rata(B.values()); t = tt(list(d.values())); m = f(d.values()); sg = 1 if m > 0 else -1; nb = sum(sg*f(b.values()) > 0 for b in B.values()); p1 = f(x for k, x in d.items() if k < "2016"); p2 = f(x for k, x in d.items() if k >= "2016"); ok = abs(t) >= 3 and nb >= 5 and sg*p1 > 0 and sg*p2 > 0
            print(f"{key:20s} {100*m:+.2f}%/bln t {t:+.1f} searah {nb}/6 | s.d.2015 {100*p1:+.2f} sejak2016 {100*p2:+.2f} | "+" ".join(f"{100*f(b.values()):+.2f}" for b in B.values()), "LOLOS CARI" if ok else "")
            if ok: LL.append(f"{key}|{sg}")
        print("bursa:", ", ".join(H)); print("lolos cari:", LL)
    elif md == "indosiap":
        C, FL, FB, OUT = sys.argv[2:6]; X = []; LM = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(FL, "*.json"))}; BR = {os.path.basename(p)[:-10]: p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}; cn = defaultdict(int)
        for k in sorted(set(LM) | set(BR)):
            y = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(BR[k])) if x.get("c")] if k in BR else []; l = [(x[0], x[4], x[5] or 0) for x in json.load(open(LM[k]))["b"] if x[4]] if k in LM else []; l = [x for x in l if not y or x[0] < y[0][0]]
            if l and (not y or .4 < y[0][1]/l[-1][1] < 2.5): X.append((k, l+y))
            else: X += [(k+e, x) for e, x in (("_lama", l), ("", y)) if x]
            for x in l+y: cn[x[0]] += x[2] > 0
        T = sorted(t for t, c in cn.items() if c >= 20 and t < "2026-12-24"); XB = [(os.path.basename(p)[:-4], p) for p in sorted(glob.glob(os.path.join(FB, "*.csv")))]; R = {"Y": {}, "BEI": {}}
        with Pool(3) as pl:
            for nm, s, G in pl.imap_unordered(geseran, [("Y", X, T, "2004", 1e9, s) for s in GS]+[("BEI", XB, [t for t in T if t >= "2017"], "2021", 1e9, s) for s in GS]): R[nm][s] = G; print(nm, s, len(G), flush=True)
        json.dump(R, open(OUT, "w")); print("Indonesia siap (belum dinilai)")
    else:
        R = json.load(open(sys.argv[2])); ms = lambda a, b, d: [x for t, x in d.items() if a <= t < b]
        for z in sys.argv[3:]:
            c, s, sg = z.split("|"); sg = int(sg); j = NM.index(c); E = {nm: [selisih(g, j, s) for g in R[nm].values()] for nm in R}; dY, dB = (rata([e[0] for e in E[nm]]) for nm in ("Y", "BEI")); t = tt(list(dY.values())); m = f(dY.values()); masa = [f(ms(*x, dY)) for x in (("2004", "2012"), ("2012", "2019"), ("2019", "2100"))]+[f(dB.values())]
            P = rata([selisih(g, j, s, True)[0] for g in R["Y"].values()]); PB = rata([selisih(g, j, s, True)[0] for g in R["BEI"].values()]); tp = tt(list(P.values())); kn, kb, to = f(f(e[1]) for e in E["Y"]), f(f(e[1]) for e in E["BEI"]), f(f(e[2]) for e in E["Y"]); a = sg*t >= 2 and sum(sg*x > 0 for x in masa) >= 3; b = sg*tp >= 1.65
            print(f"INDO {z}: {100*m:+.2f}%/bln t {t:+.2f} | masa {' '.join(f'{100*x:+.2f}' for x in masa)} (BEI t {tt(list(dB.values())):+.1f}) | setara puncak {100*f(P.values()):+.2f} t {tp:+.2f} BEI {100*f(PB.values()):+.2f} | > saham tengah {100*kn:.0f}% BEI {100*kb:.0f}% | ganti {100*to:.0f}% bersih {100*(m-2*.0067*to):+.2f} |", "LOLOS" if a and b else "PEMBANDING" if a else "TIDAK")

# PROTOKOL_keluar3.txt. python uji_keluar3.py luar <negara4> <keluar> | indo <cache/tgl> <lama> <bei> <keluar> | nilai <luar.json> | nilaiindo <indo.json> <cara>
import glob, json, math, os, statistics as st, sys
from array import array
from collections import defaultdict
from itertools import accumulate
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_irisan import bar_bei
from uji_kejadian import geser
f = st.fmean; CR = ["H20", "H60", "H120", "H250", "T20", "T30", "M50", "M200"]; MX = 250
def siap(src, ti, n):
    b = [(x["t"], x["c"], x["v"], x["nl"]) for x in bar_bei(src)] if isinstance(src, str) and src.endswith(".csv") else [(x[0], x[1], x[2], x[1]*x[2]) for x in (json.load(open(src)) if isinstance(src, str) else src)]; b = [x for x in b if x[0] in ti]; m = len(b)
    if m < 320: return None
    r = [0.0]
    for x, y in zip(b, b[1:]): z = y[1]/x[1]; r.append(math.log(z) if .6 < z < 1.6 else 0.0)
    L = list(accumulate(r)); P = array("d", bytes(8*n)); q = 0; l = 0.0; T = [ti[x[0]] for x in b]
    for i in range(n):          # harga diisi maju di kalender bursa; 0 = belum tercatat
        while q < m and T[q] <= i: l = math.exp(L[q]); q += 1
        P[i] = l
    ad = [0]+list(accumulate(1 if x[2] else 0 for x in b)); nl = [x[3] for x in b]
    return b, L, P, T, ad, nl
def keluar(P, i):
    """i = indeks beli -> {cara: indeks jual}"""
    o = {"H20": i+20, "H60": i+60, "H120": i+120, "H250": i+MX}; W = P[i-199:i+MX+1]; S = [0.0]+list(accumulate(W)); pk = P[i]; c = {}
    for d in range(1, MX):
        x = P[i+d]; pk = max(pk, x); e = 199+d+1
        for nm, y in (("T20", x <= .8*pk), ("T30", x <= .7*pk), ("M50", x < (S[e]-S[e-50])/50), ("M200", x < (S[e]-S[e-200])/200)):
            if y and nm not in c: c[nm] = i+d+1
        if len(c) == 4: break
    for nm in ("T20", "T30", "M50", "M200"): o[nm] = c.get(nm, i+MX)
    return [o[k] for k in CR]
def satu(a):
    X, ti, mn, Tg = a; n = len(ti); O = []; J = {d: array("d", bytes(8*(MX+1))) for d in Tg or ()}; C = dict.fromkeys(Tg or (), 0)
    for k, src in X:
        z = siap(src, ti, n)
        if not z: continue
        b, L, P, T, ad, nl = z; m = len(b); ok = lambda i: b[i][2] > 0 and ad[i+1]-ad[i-59] >= 45 and (not mn or st.median(nl[i-59:i+1]) >= mn)
        if Tg is None:
            H3 = geser(L, 750, "maks"); l3 = -999
            for i in range(750, m):
                if L[i] > H3[i-1]:
                    if i-l3 > 250 and T[i]+1+MX < n and ok(i): e = T[i]+1; O.append((k, T[i], [(j-e, P[j]/P[e]-1) for j in keluar(P, e)]))
                    l3 = i
        else:
            ix = {t: i for i, t in enumerate(T)}
            for d in Tg:
                i = ix.get(d)
                if i is not None and i >= 250 and ok(i):
                    p = P[d+1]; s = J[d]; C[d] += 1
                    for h, x in enumerate(P[d+1:d+2+MX]): s[h] += x/p
    return O, J, C
def dua(pl, X, T, mn, a0=""):
    ti = {t: i for i, t in enumerate(T)}; G = [X[i::12] for i in range(12)]; E = [e for o, _, _ in pl.imap_unordered(satu, [(g, ti, mn, None) for g in G]) for e in o if T[e[1]] >= a0]; Tg = sorted({e[1] for e in E}); J = {d: [0.0]*(MX+1) for d in Tg}; C = dict.fromkeys(Tg, 0)
    for _, j, c in pl.imap_unordered(satu, [(g, ti, mn, Tg) for g in G]):
        for d in Tg: J[d] = [x+y for x, y in zip(J[d], j[d])]; C[d] += c[d]
    return [(T[d], k, [(h, w, w-(J[d][h]/C[d]-1)) for h, w in v]) for k, d, v in sorted(E, key=lambda e: (e[1], e[0])) if C[d] >= 15]
def ukur(E, j, by): s = [e[2][j][2]-by for e in E]; h = [e[2][j][0] for e in E]; return f(s), 250*sum(s)/sum(h), f(h), s
if __name__ == "__main__":
    md = sys.argv[1]
    if md == "luar":
        from uji_luar import N4
        from uji_negara import semu
        D, OUT = sys.argv[2:4]; ada = set(os.listdir(D)); H = {}
        with Pool(2) as pl:
            for nm, (_, sf, bt, L) in N4.items(): K = [k for k in dict.fromkeys(L.split()) if "s_"+k+sf+".json" in ada]; T = [t for t in sorted(semu(D, sf, " ".join(K))) if t[:7] <= bt]; H[nm] = dua(pl, [(k, os.path.join(D, "s_"+k+sf+".json")) for k in K], T, 0)
        json.dump(H, open(OUT, "w"))
    elif md == "indo":
        C, FL, FB, OUT = sys.argv[2:6]; X = []; LM = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(FL, "*.json"))}; BR = {os.path.basename(p)[:-10]: p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}; cn = defaultdict(int)
        for k in sorted(set(LM) | set(BR)):
            y = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(BR[k])) if x.get("c")] if k in BR else []; l = [(x[0], x[4], x[5] or 0) for x in json.load(open(LM[k]))["b"] if x[4]] if k in LM else []; l = [x for x in l if not y or x[0] < y[0][0]]
            if l and (not y or .4 < y[0][1]/l[-1][1] < 2.5): X.append((k, l+y))
            else: X += [(k+e, x) for e, x in (("_lama", l), ("", y)) if x]
            for x in l+y: cn[x[0]] += x[2] > 0
        T = sorted(t for t, c in cn.items() if c >= 20)
        with Pool(1) as pl: H = {"Y": dua(pl, X, T, 1e9, "2004"), "BEI": dua(pl, [(os.path.basename(p)[:-4], p) for p in sorted(glob.glob(os.path.join(FB, "*.csv")))], [t for t in T if t >= "2017"], 1e9, "2021")}
        json.dump(H, open(OUT, "w")); print("data Indonesia siap")
    elif md == "nilai":
        H = json.load(open(sys.argv[2])); print({k: len(v) for k, v in H.items()}); U = {nm: [ukur(E, j, .006) for j in range(8)] for nm, E in H.items()}; pm = []
        for j, c in enumerate(CR):
            m = sum(U[x][j][1] > U[x][0][1] for x in H); pr = []
            for a, b in (("", "2016"), ("2016", "9")):
                v = [[e for e in E if a <= e[0] < b] for E in H.values()]; v = [x for x in v if len(x) >= 10]; pr.append((f(ukur(x, j, .006)[1] for x in v), f(ukur(x, 0, .006)[1] for x in v)))
            r = f(U[x][j][1] for x in H); ok = j > 0 and m >= 5 and all(a > b for a, b in pr); pm.append((ok, r, c))
            print(f"{c:5s} per tahun modal {100*r:+.1f}% | per kejadian {100*f(U[x][j][0] for x in H):+.1f}% pegang {f(U[x][j][2] for x in H):.0f} hr | kalahkan H20 {m}/6 | paruh {100*pr[0][0]:+.1f}/{100*pr[1][0]:+.1f} (H20 {100*pr[0][1]:+.1f}/{100*pr[1][1]:+.1f}) |", " ".join(f"{100*U[x][j][1]:+.0f}" for x in H), "MEMENUHI" if ok else "")
        ok = [x for x in pm if x[0]]; print("terpilih:", max(ok, key=lambda x: x[1])[2] if ok else "tidak ada")
    else:
        H = json.load(open(sys.argv[2])); c = sys.argv[3]; ms = [[e for e in H["Y"] if a <= e[0] < b] for a, b in (("2004", "2012"), ("2012", "2019"), ("2019", "9"))]+[H["BEI"]]; print("n", len(H["Y"]), "BEI", len(H["BEI"]))
        for nm in ("H20", c):
            j = CR.index(nm); g, y, h, s = ukur(H["Y"], j, .0134); Q = defaultdict(list); [Q[e[0][:4]+str((int(e[0][5:7])-1)//3)].append(x) for e, x in zip(H["Y"], s)]; q = [f(v) for v in Q.values()]; w = sorted(e[2][j][1]-.0134 for e in H["Y"])
            print(f"{nm}: per kejadian {100*g:+.1f}% t {f(q)/st.stdev(q)*len(q)**.5:+.2f} | per tahun modal {100*y:+.1f}% pegang {h:.0f} hr | masa", " ".join(f"{100*ukur(x, j, .0134)[1]:+.1f}" for x in ms), f"| selisih tengah {100*st.median(s):+.1f}% | untung bersih {100*f(x > 0 for x in w):.0f}% hasil tengah {100*st.median(w):+.1f}% 10% terburuk {100*w[len(w)//10]:.0f}% 10% terbaik {100*w[-len(w)//10]:+.0f}%")

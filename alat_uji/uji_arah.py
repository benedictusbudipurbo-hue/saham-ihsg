# PROTOKOL_arah.txt. python uji_arah.py luar <folder harga> <utama|lain1|lain2> <keluar.json> | indo <cache/tgl> <lama> <bei> <keluar.json> | nilai <a.json> <b1.json,b2.json> <indo.json>
import csv, glob, json, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
UK = {"L": ((.02, 10), (.05, 20), (.10, 20)), "C": ((.02, 10), (.05, 20), (.10, 20)), "P": ((.08, 20),)}; SM = ((.02, 10), (.05, 20), (.10, 20), (.08, 20)); f = st.fmean
tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 2 and st.stdev(d) else 0
def dulu(c, a, x, h, i0):
    """1 = turun dulu, 0 = naik dulu, None = tidak tersentuh; sejak hari i0"""
    for j in range(i0, min(len(c), a+h+1)):
        if c[j] <= (1-x)*DS[0]: return 1
        if c[j] >= (1+x)*DS[0]: return 0
DS = [0.0]
def saham(a):
    """-> [(pola, tgl, [hasil per ukuran], tambahan)]; pola B = hari biasa"""
    src, mn, mulai, akhir = a; b = src if isinstance(src, list) else [(x[0], x[1], x[2], x[1]*x[2], 0, 0, 0) for x in json.load(open(src))]; n = len(b); c = [x[1] for x in b]; v = [x[2] for x in b]; O = []; tr = {"L": -99, "C": -99, "P": -99}; kunci = -99
    if n < 90: return O
    z60 = sum(1 for x in v[:60] if x)
    for i in range(60, n-21):
        z60 += (1 if v[i] else 0)-(1 if v[i-60] else 0)
        r = c[i]/c[i-1]-1; v20 = sum(v[i-19:i+1])/20; L = .07 <= r < .36 and v[i] >= 5*v20 and v[i] > 0
        if L: kunci = i
        if not v[i] or z60 < 45 or not mulai <= b[i][0] <= akhir: continue
        ks = []
        if L: ks.append("L")
        elif .15 <= r < .36 and i-kunci > 10: ks.append("C")
        if c[i]/c[i-5]-1 <= -.15 and all(abs(c[j]/c[j-1]-1) < .36 for j in range(i-4, i+1)): ks.append("P")
        ks = [k for k in ks if i-tr[k] >= 10]
        if i % 10 == 0: ks.append("B")
        if not ks or any(not .6 < c[j]/c[j-1] < 1.6 for j in range(i+1, i+22)): continue
        if mn and st.median(x[3] for x in b[i-59:i+1]) < mn: continue
        DS[0] = c[i+1]; h = [dulu(c, i+1, x, t, i+2) for x, t in SM]; e = None
        if b[i+1][4] and abs(b[i+1][4]/c[i]-1) <= .36:
            o = b[i+1][4]; w = b[i+1:i+11]; DS[0] = o; e = [int(min(y[6] or y[1] for y in w) <= .98*o), int(max(y[5] or y[1] for y in w) >= 1.02*o), dulu(c, i, .02, 10, i+1), dulu(c, i, .05, 10, i+1)]
        for k in ks: O.append((k, b[i][0], h, e)); tr.__setitem__(k, i) if k != "B" else None
    return O
def ringkas(R): return [x for r in R for x in r]
def beibar(p):
    o = []
    for r in csv.DictReader(open(p)):
        g = lambda k: float(r.get(k) or 0)
        if g("close"): o.append([r["date"], g("close"), g("volume"), g("value"), g("open") or g("open_price"), g("high"), g("low")])
    return o
def sel(E, u, a="", z="9"):
    """{pola: (selisih per bulan, porsi turun dulu, biasa, n)}"""
    j = SM.index(u); B = defaultdict(list); [B[t[:7]].append(h[j]) for k, t, h, e in E if k == "B" and h[j] is not None]; o = {}
    for k in "LCP":
        D = defaultdict(list); [D[t[:7]].append(h[j]) for q, t, h, e in E if q == k and h[j] is not None and a <= t < z]; d = {m: f(v)-f(B[m]) for m, v in D.items() if len(B[m]) >= 5}; X = [x for m in d for x in D[m]]
        if X: o[k] = (d, 100*f(X), 100*sum(len(D[m])*f(B[m]) for m in d)/len(X), len(X))
    return o
if __name__ == "__main__":
    md = sys.argv[1]
    if md == "luar":
        D, kel, OUT = sys.argv[2:5]; ada = set(os.listdir(D)); H = {}
        if kel == "utama":
            from uji_luar import N4
            B = [(k, sf, X, bt) for k, (i, sf, bt, X) in N4.items()]
        else:
            from uji_negara import NG as N1
            from uji_negara2 import NG as N2
            B = [(k, v[1], v[2], "2026-11") for k, v in (N1 if kel == "lain1" else N2).items()]
        for nm, sf, X, bt in B:
            with Pool(2 if kel == "utama" else 1) as p: H[nm] = ringkas(p.imap_unordered(saham, [(os.path.join(D, "s_"+k+sf+".json"), 0, "2004", bt+"-99") for k in dict.fromkeys(X.split()) if "s_"+k+sf+".json" in ada], chunksize=8))
        json.dump({k: v for k, v in H.items() if v}, open(OUT, "w")); print({k: len(v) for k, v in H.items()})
    elif md == "indo":
        C, FL, FB, OUT = sys.argv[2:6]; X = []
        for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(FL, "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}):
            p = os.path.join(C, k+"_15th.json"); q = os.path.join(FL, k+".json"); y = [[x["t"], x["c"], x.get("v") or 0, (x.get("v") or 0)*x["c"], 0, 0, 0] for x in json.load(open(p)) if x.get("c")] if os.path.exists(p) else []; l = [[x[0], x[4], x[5] or 0, (x[5] or 0)*x[4], 0, 0, 0] for x in json.load(open(q))["b"] if x[4]] if os.path.exists(q) else []; l = [x for x in l if not y or x[0] < y[0][0]]
            if y and l and not .4 < y[0][1]/l[-1][1] < 2.5: X.append(l); l = []
            X.append(l+y)
        with Pool(3) as p: H = {"Y": ringkas(p.imap_unordered(saham, [(x, 1e9, "2004", "2100") for x in X], chunksize=16)), "BEI": ringkas(p.imap_unordered(saham, [(beibar(q), 1e9, "2021", "2100") for q in glob.glob(os.path.join(FB, "*.csv"))], chunksize=16))}
        json.dump(H, open(OUT, "w")); print({k: len(v) for k, v in H.items()})
    else:
        LA = json.load(open(sys.argv[2])); LB = {}; [LB.update(json.load(open(p))) for p in sys.argv[3].split(",")]; I = json.load(open(sys.argv[4]))
        for k, sg in (("L", 1), ("C", 1), ("P", -1)):
            for u in UK[k]:
                for g, L in (("tanpa short", LA), ("lain", LB)):
                    X = {n: sel(E, u).get(k) for n, E in L.items()}; X = {n: x for n, x in X.items() if x and x[3] >= 30}
                    if not X: print(k, u, g, "tidak cukup"); continue
                    Z = defaultdict(list); [Z[m].append(v) for x in X.values() for m, v in x[0].items()]; d = [f(v) for _, v in sorted(Z.items())]; s1, s2 = (f([f(v) for m, v in Z.items() if (m < "2016") == q] or [0]) for q in (True, False)); nb = sum(sg*(x[1]-x[2]) > 0 for x in X.values())
                    print(f"{k} {100*u[0]:.0f}%/{u[1]}h {g:11s} turun dulu {f(x[1] for x in X.values()):.0f}% (biasa {f(x[2] for x in X.values()):.0f}) t {tt(d):+.1f} paruh {100*s1:+.0f}/{100*s2:+.0f} searah {nb}/{len(X)} |", " ".join(f"{n[:7]} {x[1]:.0f}/{x[2]:.0f}({x[3]})" for n, x in X.items()))
                M = []
                for nm, a, z in (("Y", "2004", "2012"), ("Y", "2012", "2019"), ("Y", "2019", "9"), ("BEI", "2021", "9")): M.append(sel(I[nm], u, a, z).get(k))
                w = sel(I["Y"], u)[k]; t = tt([v for _, v in sorted(w[0].items())]); b = sel(I["BEI"], u)[k]; print(f"{k} {100*u[0]:.0f}%/{u[1]}h INDONESIA turun dulu {w[1]:.0f}% (biasa {w[2]:.0f}) n {w[3]} t {t:+.1f} | masa {' '.join(f'{x[1]:.0f}/{x[2]:.0f}' if x else '-' for x in M)} (BEI t {tt([v for _, v in sorted(b[0].items())]):+.1f}) searah {sum(bool(x) and sg*(x[1]-x[2]) > 0 for x in M)}/4\n")
        for k in "LB":
            E = [e for q, t, h, e in I["BEI"] if q == k and e]; D2 = [e[2] for e in E if e[2] is not None]; D5 = [e[3] for e in E if e[3] is not None]
            print(f"BEI dari harga buka, {k}: n {len(E)}; sempat -2% {100*f(e[0] for e in E):.0f}%; sempat +2% {100*f(e[1] for e in E):.0f}%; dua-duanya {100*f(e[0]*e[1] for e in E):.0f}%; tutup -2% dulu {100*f(D2):.0f}%; -5% dulu {100*f(D5):.0f}%")

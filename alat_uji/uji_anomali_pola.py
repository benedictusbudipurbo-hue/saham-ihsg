# PROTOKOL_anomali.txt HB HC. python uji_anomali_pola.py <folder BEI> <stocks.csv> <cache>
import csv, glob, math, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
import anomali, uji_indeks as X, uji_untung as Y
MS = X.MS
if __name__ == "__main__":
    F, SC, C = sys.argv[1:4]; T, D, A1, A2 = anomali.kalender(C); LS = {r["code"]: r["listing_date"] for r in csv.DictReader(open(SC, encoding="utf-8"))}; fs = glob.glob(os.path.join(F, "*.csv"))
    X.TJ[:] = sorted(X.TJ+[t for k in ("FTSE/S&P", "LQ45") for t in D[k] if t >= "2020"])
    with Pool(2) as pl: U = pl.map_async(Y.satu, [(p, LS) for p in fs], chunksize=15); U = U.get()
    B = defaultdict(lambda: [[0, 0.0] for _ in Y.HR])
    for r in U:
        for t, v in r[1]:
            for z, y in zip(B[t], v):
                if y is not None: z[0] += 1; z[1] += y
    E = defaultdict(list); [E[e[2]].append(e) for r in U for e in r[0]]; N = (("semua", lambda t: True), ("normal", lambda t: t not in A1 and t not in A2), ("A1 jendela indeks", lambda t: t in A1), ("A2 pasar tegang", lambda t: t in A2), ("A3 sejak 28 Jan 2026", lambda t: t >= "2026-01-28"), ("sebelum 28 Jan 2026", lambda t: t < "2026-01-28"))
    print("HB 20 hari sesudah pola: kotor (selisih vs likuid) t bulanan n")
    for nm, L in E.items():
        o = []
        for lb, f in N:
            q = [(e[3][2], B[e[0]][2][1]/B[e[0]][2][0], e[0]) for e in L if f(e[0]) and e[3][2] is not None and B[e[0]][2][0]]
            if len(q) < 30: o.append(f"{lb}: n{len(q)}"); continue
            M = defaultdict(list); [M[t[:7]].append(a-c) for a, c, t in q]; u = [st.fmean(v) for v in M.values()]; o.append(f"{lb}: {100*st.fmean(a for a, _, _ in q):+.1f} ({100*st.fmean(a-c for a, c, _ in q):+.1f}) t{st.fmean(u)/((st.stdev(u) if len(u) > 1 else 1) or 1)*len(u)**.5:+.1f} n{len(q)}")
        print(f" {nm:30s}", " | ".join(o))
    S = defaultdict(list); [S[x[2]].append(x) for r in U for x in r[2]]
    for nm, L in S.items(): print(" ", nm, "| BERSIH", " | ".join(f"{lb}: {100*st.fmean(q):+.2f} n{len(q)}" for lb, f in N if len(q := [x[3] for x in L if f(x[0])]) >= 30))
    TJ = set(X.TJ); R = [X.satu(p) for p in fs]
    G = defaultdict(lambda: [[0, 0.0] for _ in X.W])
    for r in R:
        for t, y in r[1]:
            for z, x in zip(G[t], y):
                if x is not None: z[0] += 1; z[1] += x
    print("HC jejak asing (>=2x nilai biasa, bersih >=20% volume)"); W = {"MSCI": D["MSCI"], "FTSE/S&P": D["FTSE/S&P"], "LQ45": D["LQ45"]}; al = set().union(*W.values())
    for a in ("asing jual", "asing beli"):
        for nm, H in (*W.items(), ("hari biasa", None)):
            L = [e for r in R for e in r[0] if e[2] == a and (e[0] in H if H is not None else e[0] not in al)]
            for j, w in ((0, 1), (1, 5)):
                o = []
                for m in range(3):
                    q = [e[5][j]-G[e[0]][j][1]/G[e[0]][j][0] for e in L if MS(e[0]) == m and e[5][j] is not None]
                    o.append(f"n{len(q)} {100*st.median(q):+.1f} di atas {100*sum(x > 0 for x in q)/len(q):.0f}%" if len(q) >= 10 else f"n{len(q)}")
                print(f"  {a} {nm:10s} +{w}h", " | ".join(o))

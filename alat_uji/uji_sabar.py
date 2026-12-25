# PROTOKOL_sabar.txt. python uji_sabar.py <folder prices BEI>
import csv, glob, os, statistics as st, sys
from collections import Counter, defaultdict
from multiprocessing import Pool
f = st.fmean; CR = ("SABAR 1", "SABAR 3", "BUKA")
def baca(a):
    p, T, TG = a; ti = {t: i for i, t in enumerate(T)}; B = []; k = os.path.basename(p)[:-4]
    for r in csv.DictReader(open(p)):
        c = float(r["close"] or 0)
        if c and r["date"] in ti: B.append((ti[r["date"]], c, *(float(r[x] or 0) for x in ("open", "high", "low", "previous", "bid", "offer", "value", "volume"))))
    ix = {b[0]: i for i, b in enumerate(B)}; g = [1.0]; O = {}
    for x, y in zip(B, B[1:]): g.append(g[-1]*(x[1]/y[5] if y[5] and abs(y[5]/x[1]-1) > .001 else 1))
    for d in TG:
        i = ix.get(d)
        if i is None or i < 250: continue
        dd = B[i][1]*g[i]/max(B[j][1]*g[j] for j in range(i-249, i+1)); lk = B[i][9] > 0 and st.median(b[8] for b in B[i-59:i+1]) >= 1e9; o = {}
        w = B[i:i+4]
        if len(w) == 4 and w[3][0]-d <= 3 and abs(g[i+3]/g[i]-1) < 1e-9 and all(b[9] > 0 for b in w):
            for s in ("beli", "jual"):
                bl = s == "beli"; las = lambda b: b[7] if bl else b[6]; bts = lambda b: b[6] if bl else b[7]
                if not las(w[1]): o[s] = None; continue
                def sabar(n):
                    for j in range(1, n+1):
                        q = bts(w[j-1])
                        if q and (0 < w[j][4] < q if bl else w[j][3] > q): return q, 1
                    return las(w[n]) or w[n][1], 0
                L = las(w[1]); h = lambda x: 100*((1-x/L) if bl else (x/L-1)); a1, a3 = sabar(1), sabar(3); o[s] = (h(a1[0]), h(a3[0]), h(w[1][2] or L), a1[1], a3[1], 100*(w[0][7]/w[0][6]-1) if w[0][6] and w[0][7] else None)
        O[d] = (dd, lk, o)
    return k, O
def t(X):                                     # X: [(bulan, nilai)]
    m = f(x[1] for x in X); Q = defaultdict(float); [Q.__setitem__(a, Q[a]+b-m) for a, b in X]; n = len(Q); return m, (sum(x*x for x in Q.values())*n/(n-1))**.5/len(X)
if __name__ == "__main__":
    P = sorted(glob.glob(os.path.join(sys.argv[1], "*.csv"))); C = Counter()
    for p in P[::6]: C.update(r["date"] for r in csv.DictReader(open(p)) if float(r["volume"] or 0))
    T = sorted(d for d, c in C.items() if c >= 15); n = len(T); M = {s: [i for i in range(s, n-4) if T[i-s][:7] != T[i-s-1][:7] and T[i] >= "2021-03"] for s in (0, 5, 10, 15)}; TG = sorted({i for v in M.values() for i in v})
    with Pool(3) as pl: R = dict(pl.map(baca, [(p, T, TG) for p in P], chunksize=20))
    D = {}; SM = defaultdict(list); bg = Counter()
    for d in TG:
        q = sorted(((v[d][0], k) for k, v in R.items() if d in v and v[d][1]), reverse=True); D[d] = {k for _, k in q[:len(q)//5]}
        for _, k in q:
            for s, o in R[k][d][2].items(): SM[s] += [(d, o)] if o else []
    E = defaultdict(list)
    for s, v in M.items():
        for a, b in zip(v, v[1:]):
            for sd, ks in (("beli", D[b]-D[a]), ("jual", D[a]-D[b])):
                for k in ks:
                    o = R[k].get(b, (0, 0, {}))[2].get(sd, "x"); bg[sd, "tak bisa langsung" if o is None else "dibuang" if o == "x" else "dipakai"] += 1
                    if o and o != "x": E[sd].append((T[b][:7], s, o))
    print(T[0], T[-1], dict(bg)); print("jarak antrean rata-rata", {s: round(f(x[2][5] for x in E[s] if x[2][5] is not None), 2) for s in E}, "tengah", {s: round(st.median(x[2][5] for x in E[s] if x[2][5] is not None), 2) for s in E})
    print("terisi", {s: [round(100*f(x[2][j] for x in E[s])) for j in (3, 4)] for s in E})
    for j, c in enumerate(CR):
        u = {}
        for nm, pk in (("semua", lambda x: 1), ("21-23", lambda x: x[0] < "2024"), ("24-26", lambda x: x[0] >= "2024"), *((f"g{s}", lambda x, s=s: x[1] == s) for s in M)): A = [t([(x[0], x[2][j]) for x in E[s] if pk(x)]) for s in ("beli", "jual")]; u[nm] = (A[0][0]+A[1][0], (A[0][1]**2+A[1][1]**2)**.5, A)
        m, s, A = u["semua"]; ok = m/s >= 2.4 and all(v[0] > 0 for v in u.values()); z = [t([(T[d][:7], o[j]) for d, o in SM[s]]) for s in ("beli", "jual")]
        print(f"{c}: bolak-balik {m:+.2f}% t {m/s:+.1f} | beli {A[0][0]:+.2f} (t {A[0][0]/A[0][1]:+.1f}) jual {A[1][0]:+.2f} (t {A[1][0]/A[1][1]:+.1f}) | masa {u['21-23'][0]:+.2f} {u['24-26'][0]:+.2f} | geser", " ".join(f"{u[f'g{s}'][0]:+.2f}" for s in M), f"| semua likuid beli {z[0][0]:+.2f} jual {z[1][0]:+.2f}", "LOLOS" if ok else "TIDAK")

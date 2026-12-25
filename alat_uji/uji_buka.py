# PROTOKOL_buka.txt. python uji_buka.py <cache/tgl>
import glob, json, os, statistics as st, sys
from collections import Counter, defaultdict
from multiprocessing import Pool
f = st.fmean; fr = lambda p: 1 if p < 200 else 2 if p < 500 else 5 if p < 2000 else 10 if p < 5000 else 25
def baca(a):
    p, T, TG = a; ti = {t: i for i, t in enumerate(T)}; B = [(ti[x["t"]], x["c"], x.get("o") or 0, x.get("v") or 0) for x in json.load(open(p)) if x.get("c") and x["t"] in ti]; ix = {b[0]: i for i, b in enumerate(B)}; O = {}; H = defaultdict(lambda: [0, 0.0, 0.0])
    if len(B) < 260: return p, O, {}
    md = None
    for i in range(60, len(B)-1):
        x, y = B[i], B[i+1]
        if i % 10 == 0 or md is None: md = st.median(b[1]*b[3] for b in B[i-59:i+1])
        if md >= 1e9 and x[3] and y[3] and x[2] and y[2] and y[0] == x[0]+1 and .6 < y[2]/x[1] < 1.6 and .6 < x[1]/x[2] < 1.6 and T[x[0]] >= "2015": h = H[T[x[0]][:4]]; h[0] += 1; h[1] += x[1]/x[2]-1; h[2] += y[2]/x[1]-1
    for d in TG:
        i = ix.get(d)
        if i is None or i < 250 or i+1 >= len(B): continue
        y = B[i+1]; o = (100*(y[2]/y[1]-1), 100*((y[2]-fr(y[2]))/y[1]-1)) if y[0] == d+1 and y[3] and y[2] and .6 < y[2]/y[1] < 1.6 else None
        O[d] = (B[i][1]/max(b[1] for b in B[i-249:i+1]), B[i][3] > 0 and st.median(b[1]*b[3] for b in B[i-59:i+1]) >= 1e9, o)
    return p, O, dict(H)
def t(X):
    m = f(x[1] for x in X); Q = defaultdict(float); [Q.__setitem__(a, Q[a]+b-m) for a, b in X]; n = len(Q); return m, m/((sum(x*x for x in Q.values())*n/(n-1))**.5/len(X))
if __name__ == "__main__":
    P = [p for p in sorted(glob.glob(os.path.join(sys.argv[1], "*_15th.json"))) if "IHSG" not in p]; C = Counter()
    for p in P[::6]: C.update(x["t"] for x in json.load(open(p)) if x.get("v"))
    T = sorted(d for d, c in C.items() if c >= 15 and d < "2026-12-23"); n = len(T); M = {s: [i for i in range(s+1, n-2) if T[i-s][:7] != T[i-s-1][:7] and T[i] >= "2014-12"] for s in (0, 5, 10, 15)}; TG = sorted({i for v in M.values() for i in v})
    with Pool(3) as pl: R = pl.map(baca, [(p, T, TG) for p in P], chunksize=20)
    A = {p: o for p, o, _ in R}; D = {}; E = {"jual": [], "beli": []}
    for d in TG: q = sorted(((v[d][0], k) for k, v in A.items() if d in v and v[d][1]), reverse=True); D[d] = {k for _, k in q[:len(q)//5]}
    for s, v in M.items():
        for a, b in zip(v, v[1:]):
            for sd, ks in (("beli", D[b]-D[a]), ("jual", D[a]-D[b])): E[sd] += [(T[b][:7], A[k][b][2], s) for k in ks if b in A[k] and A[k][b][2]]
    for sd in E:
        for nm, a, b in (("2015-20", "2015", "2021"), ("2021-26", "2021", "9")):
            X = [x for x in E[sd] if a <= x[0] < b]; g = lambda Y, j=0: t([(x[0], x[1][j]) for x in Y]); m, u = g(X); c = "2018" if a == "2015" else "2024"; pr = [g([x for x in X if (x[0] < c) == z])[0] for z in (True, False)]; gs = [g([x for x in X if x[2] == s])[0] for s in M]; ok = u >= 2 and min(pr+gs) > 0
            print(f"{sd} {nm} n {len(X)}: buka lawan tutup {m:+.2f}% t {u:+.1f} | paruh {pr[0]:+.2f} {pr[1]:+.2f} | geser", " ".join(f"{x:+.2f}" for x in gs), f"| ketat {g(X, 1)[0]:+.2f}%", ("LOLOS" if ok else "TIDAK") if sd == "jual" and a == "2015" else "")
    H = defaultdict(lambda: [0, 0.0, 0.0])
    for _, _, h in R:
        for y, v in h.items(): H[y] = [p+q for p, q in zip(H[y], v)]
    print("semua likuid, % per hari: buka->tutup | tutup->buka besok"); [print(y, H[y][0], f"{100*H[y][1]/H[y][0]:+.2f} | {100*H[y][2]/H[y][0]:+.2f}") for y in sorted(H)]

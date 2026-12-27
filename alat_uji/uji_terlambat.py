# PROTOKOL_terlambat.txt. python uji_terlambat.py <harga bei> <financials>
import csv, glob, os, statistics as st, sys
from bisect import bisect_left, bisect_right
from collections import defaultdict
from datetime import date, timedelta
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 2 and st.stdev(d) else 0; F = lambda x: float(x or 0); D = date.fromisoformat
P = {}
for p in glob.glob(os.path.join(sys.argv[1], "*.csv")):
    T = []; C = []; W = []; g = 1; pc = None
    for r in csv.DictReader(open(p)):
        if r["date"] < "2024-10" or not F(r["close"]): continue
        c, pv = F(r["close"]), F(r["previous"])
        if pc and pv and abs(pv/pc-1) > .001: g *= pc/pv
        pc = c; T.append(r["date"]); C.append(c*g); W.append(F(r["value"]))
    if len(T) > 90: P[os.path.basename(p)[:-4]] = (T, C, W)
K = max((x[0] for x in P.values()), key=len)
L = {}
for p in glob.glob(os.path.join(sys.argv[2], "*.csv")):
    for r in csv.DictReader(open(p)):
        if r["published"] and r["period_end"]: k = (os.path.basename(p)[:-4], r["period_end"]); L[k] = min(L.get(k, "9"), r["published"][:10])
Q = sorted({q for _, q in L}); Q = [q for q in Q if sum(x == q for _, x in L) > 300]; tenggat = lambda q: (D(q)+timedelta(days=93 if q[5:7] == "12" else 33 if q[5:7] != "06" else 34)).isoformat()
print("kuartal", {q: (sum(x == q for _, x in L), tenggat(q)) for q in Q})
def jendela(x):
    """x = indeks hari di K tempat tanda diketahui; -> {kode: (tingkat gejolak, h20, h60)}"""
    O = {}; a = x+2
    for k, (T, C, W) in P.items():
        i = bisect_right(T, K[x])-1; j = bisect_left(T, K[a]) if a < len(K) else len(T)
        if i < 60 or j >= len(T) or T[j] > K[min(a+3, len(K)-1)] or T[i] < K[x-5] or st.median(W[i-59:i+1]) < 1e9: continue
        r = [C[z]/C[z-1]-1 for z in range(i-59, i+1)]; h = []
        for n in (20, 60):
            if a+n >= len(K): h.append(None); continue
            z = bisect_right(T, K[a+n])-1; h.append(min(3, C[z]/C[j]-1))
        O[k] = [st.pstdev(r), *h]
    u = sorted(v[0] for v in O.values())
    for v in O.values(): v[0] = 0 if v[0] <= u[len(u)//3] else 1 if v[0] <= u[2*len(u)//3] else 2
    return O
J = {}
def nilai(nm, E):
    """E = {kuartal: [(kode, tanggal diketahui)]}"""
    for h, n in ((1, 20), (2, 60)):
        Y = []
        for q in sorted(E):
            a = []; b = []; m = []
            for k, t in E[q]:
                x = bisect_left(K, t)
                if x+2 >= len(K) or x < 65: continue
                if x not in J: J[x] = jendela(x)
                O = J[x]
                if k not in O or O[k][h] is None: continue
                v = O[k]; al = [z[h] for y, z in O.items() if z[h] is not None and y not in {e for e, _ in E[q]} or y == k]; kb = [z[h] for y, z in O.items() if z[h] is not None and z[0] == v[0] and (y == k or y not in {e for e, _ in E[q]})]
                a.append(100*(v[h]-f(al))); b.append(100*(v[h]-f(kb))); m.append(v[h] > st.median(al))
            if len(a) >= 5: Y.append((q, f(a), f(b), 100*f(m), len(a), st.median(a)))
        if Y: print(f"{nm} {n} hari: beda {f(y[1] for y in Y):+.1f} t {tt([y[1] for y in Y]):+.1f} | lawan kembar {f(y[2] for y in Y):+.1f} t {tt([y[2] for y in Y]):+.1f} | menang {f(y[3] for y in Y):.0f}% | "+" ".join(f"{q[2:7]}:{a:+.1f}/{b:+.1f}({n},{m:.0f}%)" for q, a, b, m, n, _ in Y))
kode = set(P); E1 = defaultdict(list); E2 = defaultdict(list); E3 = defaultdict(list); E4 = defaultdict(list)
for q in Q:
    tg = tenggat(q); lalu = f"{int(q[:4])-1}{q[4:]}"; ada = {k for k, x in L if x <= q}
    for k in kode:
        t = L.get((k, q), "9")
        if t > tg and any((k, z) in L for z in Q if z != q): E1[q].append((k, tg))
        if lalu in Q and (k, lalu) in L:
            b = (D(L[k, lalu])+timedelta(days=375 if 1 else 0)).isoformat()
            if t > b and b < "2026-12-20": E2[q].append((k, b))
    s = sorted((L[k, q], k) for k in kode if (k, q) in L and L[k, q] > q); E3[q] = [(k, t) for t, k in s[:len(s)//5]]; E4[q] = [(k, t) for t, k in s if t > tg]
nilai("L1 belum terbit saat tenggat", E1); nilai("L2 lewat tanggal tahun lalu +10", E2); nilai("L3 cepat 20% pertama", E3); nilai("(ket.) sesudah akhirnya terbit terlambat", E4)

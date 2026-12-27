# PROTOKOL_mereda.txt. python uji_mereda.py <jkse_rapi.json> <folder indeks>
import glob, math, os, statistics as st, sys
from bisect import insort, bisect_left
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_trenihsg import baca
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 5 else 0
def olah(X):
    c = [x[1] for x in X]; n = len(c); r = [0]+[c[i]/c[i-1]-1 for i in range(1, n)]; v = [None]*n; s = q = 0
    for i in range(1, n):
        s += r[i]; q += r[i]**2
        if i > 20: s -= r[i-20]; q -= r[i-20]**2
        if i >= 20: v[i] = max(1e-9, q/20-(s/20)**2)**.5
    R = [None]*n; W = []
    for i in range(20, n):
        if i >= 770: R[i] = v[i]/W[375]
        insort(W, v[i])
        if len(W) > 750: W.pop(bisect_left(W, v[i-750]))
    E = []; bawah = 0; pn = None
    for i in range(770, n):
        if R[i] >= 2:
            if bawah >= 60: E.append(("V0", i)); pn = i
            bawah = 0
        else: bawah += 1
        if pn is not None and i-pn > 250: pn = None
        if pn is not None and R[i] <= 1.25: E += [("V1", i), ("V2" if c[i] > f(c[i-49:i+1]) else "V3", i)]; pn = None
    def h(i, k): return 100*(c[i+1+k]/c[i+1]-1) if i+1+k < n else None
    def dd(i): return min(c[i+2:i+122])/c[i+1]-1 <= -.1 if i+121 < n else None
    B = {k: [z for i in range(770, n) for z in [h(i, k)] if z is not None] for k in (60, 120, 250)}; BD = [z for i in range(770, n, 5) for z in [dd(i)] if z is not None]
    return [(q, X[i][0], {k: h(i, k) for k in B}, dd(i)) for q, i in E], {k: (f(w), f(x > 0 for x in w)) for k, w in B.items()}, f(BD), R[-1], c
A = {}
for p in sorted(glob.glob(os.path.join(sys.argv[2], "*.json"))):
    Y = baca(p); k = os.path.basename(p)[:-5]
    if "J203" in k or len(Y) < 2500 or any(not .7 < b[1]/a[1] < 1.4 for a, b in zip(Y, Y[1:])): continue
    A[k] = olah(Y)
I = {"IHSG": olah(baca(sys.argv[1]))}
def cetak(nm, A, rinci=False):
    print(nm, len(A), "indeks")
    for q in ("V0", "V1", "V2", "V3"):
        for k in (60, 120, 250):
            Z = defaultdict(list); pr = defaultdict(list); U = []; D = []; BU = []
            for m, (E, B, bd, _, _) in A.items():
                for g, t, h, d in E:
                    if g == q and h[k] is not None: x = h[k]-B[k][0]; Z[t[:4]+str((int(t[5:7])-1)//3)].append(x); pr[m].append(x); U.append(h[k] > 0); BU.append(B[k][1]); D += [(d, bd)] if d is not None else []
            if not U: continue
            y = [f(v) for v in Z.values()]
            print(f"  {q} {k:3d} hr: beda {f(y):+.1f} t {tt(y):+.1f} | per kejadian {f(x for v in pr.values() for x in v):+.1f} | indeks+ {sum(f(v) > 0 for v in pr.values())}/{len(pr)} | untung {100*f(U):.0f}% (biasa {100*f(BU):.0f})"+(f" | sempat -10% {100*f(d for d, _ in D):.0f}% (biasa {100*f(b for _, b in D):.0f})" if k == 120 and D else "")+f" | n {len(U)} triwulan {len(Z)}")
cetak("LUAR", A)
if "ihsg" in sys.argv:
    cetak("IHSG", I); [print("  ", g, t, {k: None if v is None else round(v, 1) for k, v in h.items()}, "sempat -10%" if d else "") for g, t, h, d in I["IHSG"][0] if g != "V1"]; print("IHSG terakhir: R", round(I["IHSG"][3], 2))

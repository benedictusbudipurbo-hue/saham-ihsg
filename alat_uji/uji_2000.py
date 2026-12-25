# PROTOKOL_2000.txt. python uji_2000.py <folder dari ambil_2000.py>
import json, math, os, statistics as st, sys
from collections import defaultdict
from itertools import accumulate
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
f = st.fmean; GS = (0, 5, 10, 15); AKHIR = "2004-12-31"; UTAMA = ("Tiongkok", "Malaysia", "Mesir")
def tt(d): return f(d)/st.stdev(d)*len(d)**.5 if len(d) > 2 else float("nan")
def bursa(a):
    D, nm, sf, KD = a; H = {}
    for k in dict.fromkeys(KD.split()):
        p = os.path.join(D, "s_"+k+sf+".json")
        if os.path.exists(p): H[k] = {t: (c, v) for t, c, v in json.load(open(p)) if t <= AKHIR}
    hit = defaultdict(int)
    for b in H.values():
        for t, (c, v) in b.items(): hit[t] += v > 0
    T = sorted(t for t, n in hit.items() if n >= 10); n = len(T); X = {}
    for k, b in H.items():
        L = [None]*n; tr = [0]*(n+1); g = 0.0; lalu = None; aw = None
        for i, t in enumerate(T):
            x = b.get(t)
            if x:
                if lalu: z = x[0]/lalu; g += math.log(z) if .6 < z < 1.6 else 0
                lalu = x[0]; aw = i if aw is None else aw
            L[i] = g if lalu else None; tr[i+1] = tr[i]+(1 if x and x[1] > 0 else 0)
        if aw is not None: X[k] = (L, tr, aw)
    def layak(k, i): L, tr, aw = X[k]; return i-aw >= 250 and tr[i+1] > tr[i] and tr[i+1]-tr[i-59] >= 45
    oA = defaultdict(list); oB = defaultdict(list); jm = []
    for s in GS:
        M = [i for i in range(251, n-1) if T[i-s][:7] != T[i-s-1][:7]]
        for i, j in zip(M, M[1:]):
            K = [k for k in X if layak(k, i)]
            if len(K) < 20: continue
            r = {k: math.exp(X[k][0][j+1]-X[k][0][i+1])-1 for k in K}; q = max(3, len(K)//5); L = sorted(K, key=lambda k: (X[k][0][i]-max(X[k][0][i-249:i+1]), k), reverse=True)[:q]; P = sorted(L, key=lambda k: (X[k][0][i-250]-X[k][0][i], k))[:(q+1)//2]; a_ = f(r[k] for k in L); oA[T[i][:7]].append(a_-f(r.values())); oB[T[i][:7]].append(f(r[k] for k in P)-a_); jm.append(len(K))
    ev = defaultdict(list); ds = {}
    for k, (L, tr, aw) in X.items():
        l3 = -999
        for i in range(aw+750, n-21):
            if L[i] > max(L[i-749:i]):
                if i-l3 > 250 and layak(k, i):
                    if i not in ds: K = [q for q in X if layak(q, i)]; ds[i] = f(math.exp(X[q][0][i+21]-X[q][0][i+1])-1 for q in K) if len(K) >= 20 else None
                    if ds[i] is not None: ev[T[i][:7]].append(math.exp(L[i+21]-L[i+1])-1-ds[i])
                l3 = i
    r = lambda o: {m: f(v) for m, v in o.items()}
    return nm, r(oA), r(oB), r(ev), sum(map(len, ev.values())), f(jm) if jm else 0
def gab(R, ix, nama=None):
    o = defaultdict(list)
    for r in R:
        if nama is None or r[0] in nama: [o[m].append(v) for m, v in r[ix].items()]
    return [f(o[m]) for m in sorted(o)], sorted(o)
if __name__ == "__main__":
    from ambil_2000 import B
    with Pool(3) as p: R = p.map(bursa, [(sys.argv[1], k, *v) for k, v in B.items()], chunksize=1)
    for ix, nm in ((1, "A dekat puncak"), (2, "B naik setahun terbesar (dalam daftar A)"), (3, "C tertinggi 3 tahun, 20 hari")):
        print("==", nm); ps = n = 0
        for r in R:
            d = list(r[ix].values())
            if len(d) >= 3: n += 1; ps += f(d) > 0; print(f"  {r[0]:15s} {100*f(d):+.2f}% t {tt(d):+.1f} | {len(d)} bulan {min(r[ix])}..{max(r[ix])}"+(f" | {r[4]} kejadian" if ix == 3 else f" | rata-rata {r[5]:.0f} saham"))
        u, bu = gab(R, ix, UTAMA); w, bw = gab(R, ix); x, _ = gab(R, ix, {r[0] for r in R}-set(UTAMA)); tw, tu = tt(w), tt(u)
        print(f"  UTAMA tanpa short {100*f(u):+.2f}% t {tu:+.1f} ({len(u)} bln) | 10 lain {100*f(x):+.2f}% t {tt(x):+.1f} | GABUNGAN {100*f(w):+.2f}% t {tw:+.1f} ({len(w)} bln, {bw[0]}..{bw[-1]}) | positif {ps}/{n}")
        print("  per tahun:", " ".join(f"{y} {100*f(v for v, m in zip(w, bw) if m[:4] == y):+.2f}" for y in sorted({m[:4] for m in bw})))
        print("  PUTUSAN:", "DIKUATKAN" if f(u) > 0 and f(w) > 0 and tw >= 1.65 and ps >= 8 else "DILEMAHKAN" if tw <= -1.65 or tu <= -1.65 else "TIDAK MEMUTUSKAN")

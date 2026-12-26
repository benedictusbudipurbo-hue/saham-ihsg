# PROTOKOL_ciri3.txt. python uji_ciri3.py luar <negara4> <divluar> | indo <cache/tgl> <lama> <div>
import glob, json, os, statistics as st, sys, time
from bisect import bisect_left
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_nasib import f, gabung
AKHIR = {"SS": "2010-03-31", "SR": "2017-06", "QA": "2024"}; H = 3; NM = ["K1 dividen 12 bln", "K2 dividen 3 th", "K3 tenang", "K4 naik 12 bln", "K5 dekat puncak", "K6 jatuh 3 th"]
def saham(a):
    md, k, x, y, z = a[:5]; B = a[5] if len(a) > 5 else "01"
    if md == "indo": b = gabung(k, x, y); p = os.path.join(z, k+".json"); m = "ID"
    else: b = [q for q in json.load(open(os.path.join(x, "s_"+k+".json"))) if q[1]]; p = os.path.join(y, "s_"+k+".json"); m = k.rsplit(".", 1)[-1]
    n = len(b); O = []
    if n < 600: return O
    T = [q[0] for q in b]; c = [q[1] for q in b]; v = [q[2] or 0 for q in b]; D = [(time.strftime("%Y-%m-%d", time.gmtime(t+25200)), u) for t, u in json.load(open(p))] if os.path.exists(p) else []
    R = [1.0]*n; dd = defaultdict(float); bk = set()
    for t, u in D:
        j = bisect_left(T, t)
        if 0 < j < n and 0 < u < c[j-1]*.6: dd[j] += u
    for j in range(1, n):
        g = c[j]/c[j-1]; R[j] = R[j-1]*(c[j]+dd.get(j, 0))/c[j-1]
        if g > 5 or g < .1: bk.add(j)
    for y0 in range(2003, 2024):
        i = bisect_left(T, f"{y0}-{B}-01"); j = bisect_left(T, f"{y0+H}-{B}-01"); j = min(j, n-1)
        if i < 251 or i >= n or T[i][:7] != f"{y0}-{B}" or (T[j] < f"{y0+H-1}-12-15" if B == "01" else T[j] < f"{y0+H}-{int(B)-1:02d}-15") or T[j] > AKHIR.get(m, "9") or any(i-250 < q <= j for q in bk): continue
        w = [c[q]/c[q-1]-1 for q in range(i-249, i+1)]; i3 = bisect_left(T, f"{y0-3}-01-01"); lama = T[0] <= f"{y0-3}-01-15" and i3 < i
        by = lambda a1: any(f"{y0-a1}-{B}-01" <= t < f"{y0-a1+1}-{B}-01" for t, _ in D)
        O.append((m, y0, st.median(c[q]*v[q] for q in range(i-60, i)), R[j]/R[i], by(1), (by(1) and by(2) and by(3)) if lama else None, -st.pstdev(w), R[i]/R[i-250]-1, c[i]/max(c[i-250:i+1]), -(R[i]/R[i3]) if lama else None))
    return O
if __name__ == "__main__":
    md = sys.argv[1]
    if md == "luar": A = [(md, os.path.basename(p)[2:-5], sys.argv[2], sys.argv[3], "") for p in glob.glob(os.path.join(sys.argv[2], "s_*.json")) if not os.path.basename(p).startswith("s__")]
    else: C, FL, DV = sys.argv[2:5]; A = [(md, k, C, FL, DV) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(FL, "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p})]
    with Pool(3) as p: E = [x for r in p.imap_unordered(saham, A, chunksize=8) for x in r]
    G = defaultdict(list); [G[x[0], x[1]].append(x) for x in E if x[2] > 0]
    for q, v in list(G.items()):
        b = 1e9 if md == "indo" else st.median(x[2] for x in v); v = [x for x in v if x[2] >= b]; G[q] = v
        if len(v) < 30: del G[q]
    print({m: f"{sum(q[0] == m for q in G)} tahun, {f(len(v) for q, v in G.items() if q[0] == m):.0f} saham, bayar dividen {100*f(x[4] for q, v in G.items() if q[0] == m for x in v):.0f}%" for m in sorted({q[0] for q in G})})
    for k, nm in enumerate(NM):
        Y = defaultdict(list); M = defaultdict(list); P = [[], []]
        for (m, y), v in G.items():
            u = [x for x in v if x[4+k] is not None]; med = st.median(x[3] for x in v)
            if len(u) < 30 or k < 2 and f(x[4] for x in v) < .2: continue
            if k < 2: a, b = [x for x in u if x[4+k]], [x for x in u if not x[4+k]]
            else: s = sorted(u, key=lambda x: x[4+k]); t = len(s)//3; b, a = s[:t], s[-t:]
            if min(len(a), len(b)) < 8: continue
            d = f(x[3] > med for x in a)-f(x[3] > med for x in b); Y[y].append(d); M[m].append(d)
            for q, w in zip(P, (a, b)): q.append((f(x[3] > med for x in w), f(x[3] <= .5 for x in w), f(x[3] for x in w), st.median(x[3] for x in w)))
        if len(Y) < 4: print(nm, "tidak cukup"); continue
        s = [f(w) for _, w in sorted(Y.items())]; t = f(s)/st.stdev(s)*len(s)**.5/3**.5; sg = 1 if f(s) > 0 else -1; MM = {m: f(w) for m, w in M.items() if len(w) >= 4}; h = [f(s[:len(s)//2]), f(s[len(s)//2:])]; e = lambda j: "/".join(f"{100*f(x[j] for x in q)-(100 if j > 1 else 0):.0f}" for q in P)
        ok = abs(t) >= 2.4 and sum(sg*q > 0 for q in MM.values()) >= 4 if md == "luar" else abs(t) >= 2 and all(sg*q > 0 for q in h)
        print(f"{nm:18s} menang {e(0)}% beda {100*f(s):+.0f} poin t {t:+.1f} | rugi >=50% {e(1)}% | tengah 3 th {e(3)}% rata {e(2)}% | paruh {100*h[0]:+.0f}/{100*h[1]:+.0f} | tahun searah {sum(sg*q > 0 for q in s)}/{len(s)} |", " ".join(f"{m} {100*q:+.0f}" for m, q in sorted(MM.items())), "-> LOLOS" if ok else "-> tidak lolos")

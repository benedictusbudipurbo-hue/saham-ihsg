# PROTOKOL_menyusul.txt. python uji_menyusul.py luar <negara4> <merata> | indo <cache> <lama> | bei <harga bei>
import glob, os, statistics as st, sys
from bisect import bisect_right
from collections import Counter, defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, AKHIR
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 4 else 0
KL = ("K1 kecil-besar 5", "K2 kecil-besar 20", "K3 kecil 5", "K4 kecil 20", "K5 belum gerak 5", "K6 belum gerak 20")
def tgl(a): m, b = baca(a); ak = AKHIR.get(m, "9"); return m, [q[0] for q in b if q[2] > 0 and q[0] <= ak]
def saham(z):
    """indeks tanda -> (nilai tengah 60, naik 5, hasil 5, hasil 20)"""
    a, KK = z; m, b = baca(a); K = KK.get(m, []); ak = AKHIR.get(m, "9"); b = [q for q in b if q[0] <= ak]; n = len(b); O = {}
    if n < 100: return m, O
    T = [q[0] for q in b]; c = [q[1] for q in b]; w = [q[1]*q[2] for q in b]; ad = [0]*(n+1); bk = [0]*(n+1)
    for i in range(n): ad[i+1] = ad[i]+(w[i] > 0); bk[i+1] = bk[i]+(i > 0 and not .5 <= c[i]/c[i-1] <= 2)
    for t in range(60, len(K)-21, 5):
        P = [bisect_right(T, K[x])-1 for x in (t-5, t, t+1, t+6, t+21)]; i = P[1]
        if P[0] < 60 or T[i] != K[t] or P[4] <= P[2] or ad[i+1]-ad[i-59] < 45 or bk[P[4]+1] != bk[i-59]: continue
        nl = st.median(w[i-59:i+1])
        if m == "ID" and nl < 1e9: continue
        p = [c[x] for x in P]; O[t] = (nl, p[1]/p[0]-1, min(1, p[3]/p[2]-1), min(2, p[4]/p[2]-1))
    return m, O
def bursa(L, K):
    B = defaultdict(list); [B[t].append(v) for O in L for t, v in O.items()]; R = []; ln = []
    for t in sorted(B):
        w = sorted(B[t]); n = len(w)
        if n < 40: continue
        kc, bs = w[:2*n//5], w[-(n//5):]; g = [f(x[h] for x in bs) for h in (1, 2, 3)]; k = [f(x[h] for x in kc) for h in (1, 2, 3)]; cl = g[0]-k[0]; dm = [x for x in kc if x[1] <= 0]
        td = len(ln) >= 50 and g[0] > 0 and cl > sorted(ln[-50:])[39]; ln.append(cl)
        R.append((K[t], td, k[1]-g[1], k[2]-g[2], k[1], k[2], f(x[2] for x in dm)-k[1] if len(dm) > 2 else None, f(x[3] for x in dm)-k[2] if len(dm) > 2 else None))
    if not R: return []
    ds = [f(r[j] for r in R) if j < 6 else 0 for j in range(2, 8)]
    return [(r[0], [None if r[j+2] is None else 100*(r[j+2]-ds[j]) for j in range(6)]) for r in R if r[1]]
def cetak(nm, D, ms):
    for j, k in enumerate(KL):
        M = defaultdict(list); pr = {}; U = []
        for m in ms:
            v = [(t, x[j]) for t, x in D[m] if x[j] is not None]; U += [x for _, x in v]; [M[t[:7]].append(x) for t, x in v]
            if v: pr[m] = f(x for _, x in v)
        y = [f(M[t]) for t in sorted(M)]; q = len(y)//2
        if len(y) < 10: print(nm, k, "sedikit", len(y)); continue
        print(f"{nm:5s} {k:18s} {f(y):+.2f}% t {tt(y)/(1.2**.5 if j % 2 else 1):+.1f} paruh {f(y[:q]):+.2f}/{f(y[q:]):+.2f} | bursa+ {sum(v > 0 for v in pr.values())}/{len(pr)} {' '.join(f'{m}{v:+.1f}' for m, v in pr.items())} | positif {100*f(x > 0 for x in U):.0f}% bulan {len(y)} n {len(U)}")
if __name__ == "__main__":
    md, *a = sys.argv[1:]
    if md == "luar": A = [(md, os.path.basename(p)[2:-5], x, "") for x in a for p in glob.glob(os.path.join(x, "s_*.json")) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": A = [(md, k, a[0], a[1]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[:-4], a[0], "") for p in glob.glob(os.path.join(a[0], "*.csv"))]
    with Pool(3) as p:
        C = defaultdict(Counter); N = Counter()
        for m, t in p.imap_unordered(tgl, A, 8): C[m].update(t); N[m] += 1
        K = {m: sorted(t for t, x in c.items() if x >= max(5, .05*N[m])) for m, c in C.items()}; G = defaultdict(list)
        for m, O in p.imap_unordered(saham, [(x, K) for x in A], 8): G[m].append(O)
    D = {m: bursa(G[m], K[m]) for m in G}
    if md == "luar": cetak("semua", D, sorted(D)); cetak("long", D, [m for m in ("CA", "CM", "QA", "SR", "SS", "VN") if m in D])
    else: cetak(md, D, ["ID"])

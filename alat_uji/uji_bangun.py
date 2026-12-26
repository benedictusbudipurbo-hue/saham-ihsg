# PROTOKOL_kering.txt P2. python uji_bangun.py luar <negara4> | indo <cache/tgl> <lama> | bei <harga bei>
import glob, os, sys, statistics as st
from bisect import bisect_left, bisect_right
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, tgl, tt, f, AKHIR
HZ = (5, 20, 60)
def saham(a):
    m, b = baca(a[0]); K = a[1].get(m, []); ak = AKHIR.get(m, "9"); n = len(b); O = []; bei = a[0][0] == "bei"
    if n < 330 or len(K) < 330: return O
    T = [q[0] for q in b]; c = [q[1] for q in b]; w = [q[1]*q[2] for q in b]; L = [0]*(n+1); bk = [0]*(n+1); W = [0.0]*(n+1); pos = lambda t: bisect_right(T, t)-1
    for i in range(n): L[i+1] = L[i]+(w[i] > 0); W[i+1] = W[i]+w[i]; bk[i+1] = bk[i]+(i > 0 and not .4 <= c[i]/c[i-1] <= 2.5)
    def hasil(t):
        if t+1 >= len(K): return None
        j = pos(K[t+1]); H = []
        for h in HZ:
            if t+1+h >= len(K) or K[t+1+h] > ak: H.append(None); continue
            q = pos(K[t+1+h]); H.append(c[q]/c[j]-1 if (bei or T[-1] >= K[t+1+h]) and bk[q+1] == bk[j+1] else None)
        z = c[j+1:pos(K[t+61])+1] if H[2] is not None else None
        return (H, (max(z)/c[j] >= 1.2, min(z)/c[j] <= .8) if z else None) if H[0] is not None else None
    sah = lambda i: i >= 270 and L[i+1]-L[i-59] >= 45 and bk[i+1] == bk[i-269] and (m != "ID" or st.median(w[i-59:i+1]) >= 1e9)
    for t in range(271, len(K)-7, 20):
        i = pos(K[t])
        if i >= 270 and T[i] >= K[t-3] and sah(i) and (h := hasil(t)): O.append(("G", m, t, K[t], *h))
    lalu = -99
    for i in range(271, n):
        if not 1.03 <= c[i]/c[i-1] <= 1.15 or i-lalu < 20 or not w[i]: continue
        if w[i] < 3*(W[i]-W[i-250])/250*.2: continue          # saringan cepat
        lm = st.median(w[i-270:i-20])
        if lm <= 0 or w[i] < 5*lm or not sah(i-1): continue
        rm = (W[i]-W[i-20])/20/lm; k = 0 if rm <= .5 and abs(c[i-1]/c[i-21]-1) <= .05 else 1 if .67 <= rm <= 2 else 2
        if k == 2: continue
        t = bisect_left(K, T[i])
        if t < len(K) and K[t] == T[i] and (h := hasil(t)): O.append((k, m, t, T[i], *h)); lalu = i
    return O
if __name__ == "__main__":
    md, X = sys.argv[1:3]
    if md == "indo": A = [(md, k, X, sys.argv[3]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(sys.argv[3], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(X, "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[2:-5] if md == "luar" else os.path.basename(p)[:-4], X, "") for p in glob.glob(os.path.join(X, "s_*.json" if md == "luar" else "*.csv")) if not os.path.basename(p).startswith("s__")]
    with Pool(3) as p:
        C = defaultdict(lambda: defaultdict(int)); [C[m].__setitem__(t, C[m][t]+1) for m, d in p.imap_unordered(tgl, A, chunksize=8) for t in d]
        KL = {m: sorted(t for t, q in d.items() if q >= (8 if md == "indo" else max(3, .15*max(d.values())))) for m, d in C.items()}
        E = [x for r in p.imap_unordered(saham, [(a, KL) for a in A], chunksize=8) for x in r]
    G = defaultdict(list); [G[x[1], x[2]].append(x) for x in E if x[0] == "G"]; RT = {q: [f(y) if (y := [x[4][h] for x in w if x[4][h] is not None]) else None for h in range(3)] for q, w in G.items() if len(w) >= 20}
    MS = {"indo": ("2012", "2019"), "luar": ("2016",), "bei": ("2023",)}[md]; hy = lambda t: t[:4]+("a" if t[5:7] < "07" else "b")
    def kisi(x): q = 271+round((x[2]-271)/20)*20; return next((z for z in ((x[1], q), (x[1], q-20)) if z in RT), None)
    V = {k: [(x, q) for x in E if x[0] == k and (q := kisi(x))] for k in (0, 1)}
    print({nm: {m: sum(x[1] == m for x, _ in V[k]) for m in sorted({x[1] for x, _ in V[k]})} for k, nm in ((0, "BANGUN"), (1, "pengendali"))})
    for h in range(3):
        S = [[(x, x[4][h]-RT[q][h]) for x, q in V[k] if x[4][h] is not None and RT[q][h] is not None] for k in (0, 1)]; PC = defaultdict(list); [PC[x[1], hy(x[3])].append(d) for x, d in S[1]]
        for nm, D in (("BANGUN kurang pasar", S[0]), ("pengendali kurang pasar", S[1]), ("BANGUN kurang pengendali", [(x, d-f(PC[x[1], hy(x[3])])) for x, d in S[0] if len(PC[x[1], hy(x[3])]) >= 3])):
            Z = defaultdict(list); M = defaultdict(list); [(Z[hy(x[3])].append(d), M[x[1]].append(d)) for x, d in D]; Z = {b: f(w) for b, w in sorted(Z.items()) if len(w) >= 5}
            if len(Z) < 4: print(f"  {HZ[h]} hari {nm} kurang kejadian {len(D)}"); continue
            T = tt(list(Z.values())); sg = 1 if T > 0 else -1; B = {m: f(w) for m, w in M.items() if len(w) >= 30}; mm = [[z for b, z in Z.items() if sum(b >= y for y in MS) == g] for g in range(len(MS)+1)]
            print(f"  {HZ[h]:2d} hari {nm:26s} {100*f(Z.values()):+.1f}% t {T:+.1f} ({len(Z)}) n {len(D)} | tengah {100*st.median(d for _, d in D):+.1f} menang {100*f(d > 0 for _, d in D):.0f}% | masa", " ".join(f"{100*f(w):+.1f}" if w else "-" for w in mm), f"| searah {sum(sg*z > 0 for z in B.values())}/{len(B)}", " ".join(f"{m} {100*z:+.1f}" for m, z in sorted(B.items())))
    for nm, Q in (("BANGUN", [x for x, _ in V[0]]), ("pengendali", [x for x, _ in V[1]]), ("semua saham", [x for q in RT for x in G[q]])): u = [x[5] for x in Q if x[5]]; print(f"  {nm:12s} 60 hari sempat +20% {100*f(z[0] for z in u):.0f}% | sempat -20% {100*f(z[1] for z in u):.0f}% | rugi {100*f(x[4][2] < 0 for x in Q if x[4][2] is not None):.0f}%")

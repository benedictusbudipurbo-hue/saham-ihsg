# PROTOKOL_puncakteman.txt. python uji_puncakteman.py luar <negara4> <merata> | indo <cache> <lama> | bei <harga bei>
import glob, os, statistics as st, sys
from bisect import bisect_right
from collections import defaultdict
from heapq import nlargest
from multiprocessing import Pool
from operator import mul
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, AKHIR
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 4 and st.stdev(d) else 0
KL = ("E1 teman dekat", "E2 bersama-D", "E3 terkendali", "E4 tertinggal", "D dekat puncak")
def teman(R, n=10):
    """R {kode: deret imbal 5-harian} -> {kode: [teman]}; korelasi sesudah dikurangi rata-rata pasar"""
    k = list(R); q = len(R[k[0]]); mk = [f(R[x][j] for x in k) for j in range(q)]; Z = {}
    for x in k:
        y = [a-b for a, b in zip(R[x], mk)]; m = f(y); y = [a-m for a in y]; s = sum(a*a for a in y)**.5
        if s > 0: Z[x] = [a/s for a in y]
    k = list(Z); C = {x: [] for x in k}
    for i, x in enumerate(k):
        zx = Z[x]
        for y in k[:i]: r = sum(map(mul, zx, Z[y])); C[x].append((r, y)); C[y].append((r, x))
    return {x: [y for _, y in nlargest(n, C[x])] for x in k}
def bursa(a):
    """satu bursa -> (bursa, {bulan: [(PT, kenaikan 250, jarak puncak, hasil 20, hasil 60)]})"""
    m, A = a; B = {}; H = defaultdict(int); ak = AKHIR.get(m, "9")
    for x in A:
        b = [q for q in baca(x)[1] if q[0] <= ak]
        if len(b) >= 330:
            B[x[1]] = b
            for q in b: H[q[0]] += q[2] > 0
    K = sorted(t for t, n in H.items() if n >= 10); nk = len(K); D = {}
    for x, b in B.items():
        T = [q[0] for q in b]; c = []; w = []; ad = [0]; bk = [0]; j = -1
        for i, t in enumerate(K):
            while j+1 < len(b) and T[j+1] <= t: j += 1
            c.append(b[j][1] if j >= 0 else None); v = b[j][1]*b[j][2] if j >= 0 and T[j] == t else 0; w.append(v); ad.append(ad[-1]+(v > 0))
            bk.append(bk[-1]+(i > 0 and c[i-1] is not None and not .4 <= c[i]/c[i-1] <= 2.5))
        D[x] = (c, w, ad, bk, T[0], T[-1])
    O = defaultdict(list); tm = {}; kw = None
    for e in range(256, nk-60):
        if K[e][:7] == K[e+1][:7]: continue
        i = e-1; L = [x for x, d in D.items() if d[0][i-255] is not None and d[2][i+1]-d[2][i-59] >= 45 and d[3][i+1] == d[3][i-254]]
        if len(L) < 25: continue
        q = (K[e][:4], (int(K[e][5:7])-1)//3)
        if q != kw: kw = q; tm = teman({x: [D[x][0][j]/D[x][0][j-5]-1 for j in range(i, i-250, -5)] for x in L})
        P = {x: D[x][0][i]/max(D[x][0][i-249:i+1]) for x in L}
        for x in L:
            c, w, ad, bk, _, t1 = D[x]; g = [P[y] for y in tm.get(x, ()) if y in P]
            if len(g) < 5 or t1 < K[e+60] or bk[e+61] != bk[i-254] or (m == "ID" and st.median(w[i-59:i+1]) < 1e9): continue
            O[K[e][:7]].append((f(g), c[i]/c[i-250]-1, P[x], min(3, c[e+20]/c[e]-1), min(3, c[e+60]/c[e]-1)))
    return m, dict(O)
def pilih(w):
    n = len(w)//5; at = lambda g, h, q: sorted(g, key=lambda x: -w[x][h])[:q]; R = range(len(w)); d = at(R, 2, n); K = set()
    U = sorted(R, key=lambda x: w[x][1])
    for a in range(3):
        V = sorted(U[len(U)*a//3:len(U)*(a+1)//3], key=lambda x: w[x][2])
        for b in range(3): q = V[len(V)*b//3:len(V)*(b+1)//3]; K |= set(at(q, 0, len(q)//3))
    j = sorted(R, key=lambda x: w[x][2])[:len(w)*2//5]
    return at(R, 0, n), at(d, 0, len(d)//2), K, at(j, 0, len(j)//3), d
def nilai(nm, G, ms):
    X = {(k, h): defaultdict(dict) for k in KL for h in (3, 4)}; KJ = defaultdict(list)
    for m in ms:
        for t, w in G[m].items():
            if len(w) < 25: continue
            g5 = pilih(w)
            for h in (3, 4):
                u = f(x[h] for x in w); ud = f(w[x][h] for x in g5[4]); md = st.median(x[h] for x in w)
                for k, g in zip(KL, g5):
                    if len(g) < 2: continue
                    r = ud if k[:2] == "E2" else u; X[k, h][t][m] = 100*(f(w[x][h] for x in g)-r); KJ[k, h] += [(100*(w[x][h]-r), w[x][h] > md, w[x][h] > 0) for x in g]
    for h in (3, 4):
        bg = 3**.5 if h == 4 else 1; R = {k: {t: f(v.values()) for t, v in sorted(X[k, h].items())} for k in KL}
        for k in KL:
            y = list(R[k].values()); q = len(y)//2
            if len(y) < 10: print(nm, k, "sedikit", len(y)); continue
            pr = {m: f([v[m] for v in X[k, h].values() if m in v] or [0]) for m in ms}; z = [v-R[KL[4]][t] for t, v in R[k].items() if t in R[KL[4]]]; u = sorted(x[0] for x in KJ[k, h]); q5 = len(u)//20
            print(f"{nm:5s} {20 if h == 3 else 60} hr {k:14s} {f(y):+.2f}% t {tt(y)/bg:+.1f} paruh {f(y[:q]):+.2f}/{f(y[q:]):+.2f} | lawan D t {tt(z)/bg if k[0] == 'E' and k[:2] != 'E2' else 0:+.1f} | bursa+ {sum(v > 0 for v in pr.values())}/{len(pr)} "+(" ".join(f"{m}{v:+.1f}" for m, v in pr.items()) if len(pr) > 1 else "")+f" | menang {100*f(x[1] for x in KJ[k, h]):.0f} untung {100*f(x[2] for x in KJ[k, h]):.0f} tengah {st.median(u):+.1f} tanpa 5% terbaik {f(u[:-q5]):+.2f} bulan {len(y)} n {len(u)}")
if __name__ == "__main__":
    md, *a = sys.argv[1:]
    if md == "luar": A = [(md, os.path.basename(p)[2:-5], x, "") for x in a for p in sorted(glob.glob(os.path.join(x, "s_*.json"))) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": A = [(md, k, a[0], a[1]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[:-4], a[0], "") for p in sorted(glob.glob(os.path.join(a[0], "*.csv")))]
    G = defaultdict(list); [G[x[1].rsplit(".", 1)[-1] if md == "luar" else "ID"].append(x) for x in A]
    with Pool(3) as p: H = dict(p.imap_unordered(bursa, sorted(G.items(), key=lambda z: -len(z[1]))))
    if md == "luar": nilai("semua", H, sorted(H)); nilai("long", H, [m for m in ("CA", "CM", "QA", "SR", "SS", "VN") if m in H])
    else: nilai(md, H, ["ID"])

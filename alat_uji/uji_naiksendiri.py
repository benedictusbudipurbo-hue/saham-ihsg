# PROTOKOL_naiksendiri.txt. python uji_naiksendiri.py luar <negara4> <merata> | indo <cache> <lama> | bei <harga bei>
import glob, math, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, AKHIR
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 4 else 0
KL = ("N1 sendiri", "N2 +puncak", "N3 terkendali", "N4 terbawah", "M naik 12-1", "D dekat puncak")
def saham(a):
    """bulan -> (12 kenaikan 21 hari lama->baru, naik 12-1, dekat puncak, hasil 20, hasil 60)"""
    m, b = baca(a); ak = AKHIR.get(m, "9"); b = [q for q in b if q[0] <= ak]; n = len(b); O = {}
    if n < 330: return m, a[1], O
    T = [q[0] for q in b]; c = [q[1] for q in b]; w = [q[1]*q[2] for q in b]; ad = [0]*(n+1); bk = [0]*(n+1)
    for i in range(n): ad[i+1] = ad[i]+(w[i] > 0); bk[i+1] = bk[i]+(i > 0 and not .4 <= c[i]/c[i-1] <= 2.5)
    for e in range(256, n-60):
        if T[e][:7] == T[e+1][:7]: continue
        i = e-1
        if ad[i+1]-ad[i-59] < 45 or bk[e+61] != bk[i-251]: continue
        if m == "ID" and st.median(w[i-59:i+1]) < 1e9: continue
        O[T[e][:7]] = ([min(2, c[i-21*k]/c[i-21*k-21]-1) for k in range(11, -1, -1)], c[i-21]/c[i-252]-1, c[i]/max(c[i-249:i+1]), min(3, c[e+20]/c[e]-1), min(3, c[e+60]/c[e]-1))
    return m, a[1], O
def sendiri(w):
    """nilai SENDIRI tiap saham pada satu bursa-bulan"""
    P = [f(x[0][j] for x in w) for j in range(12)]; pm = f(P); vr = sum((p-pm)**2 for p in P); H = []
    for x in w:
        r = x[0]; rm = f(r); be = sum((a-rm)*(p-pm) for a, p in zip(r, P))/vr if vr else 0; e = [a-be*p for a, p in zip(r, P)][:11]; sd = st.pstdev(e); H.append(sum(e)/sd if sd > 1e-9 else 0)
    return H
def pilih(w):
    N = sendiri(w); n = len(w)//5; p = len(w)//3; R = range(len(w)); at = lambda v, q: set(sorted(R, key=lambda x: -v[x])[:q]); G = [x[1] for x in w]; D = [x[2] for x in w]; K = set(); U = sorted(R, key=lambda x: G[x])
    for a in range(3):
        V = sorted(U[len(U)*a//3:len(U)*(a+1)//3], key=lambda x: D[x])
        for b in range(3): q = sorted(V[len(V)*b//3:len(V)*(b+1)//3], key=lambda x: -N[x]); K |= set(q[:len(q)//3])
    return at(N, n), at(N, p) & at(D, p), K, at([-x for x in N], n), at(G, n), at(D, n)
def nilai(nm, G, ms):
    X = {(k, h): defaultdict(dict) for k in KL for h in (3, 4)}; KJ = defaultdict(list)
    for m in ms:
        B = defaultdict(list); [B[t].append(v) for _, O in G[m] for t, v in O.items()]
        for t, w in B.items():
            if len(w) < 25: continue
            for k, g in zip(KL, pilih(w)):
                if len(g) < 3: continue
                for h in (3, 4): u = f(x[h] for x in w); md = st.median(x[h] for x in w); X[k, h][t][m] = 100*(f(w[x][h] for x in g)-u); KJ[k, h] += [(100*(w[x][h]-u), w[x][h] > md, w[x][h] > 0) for x in g]
    for h in (3, 4):
        bg = 3**.5 if h == 4 else 1; R = {k: {t: f(v.values()) for t, v in sorted(X[k, h].items())} for k in KL}
        for k in KL:
            y = list(R[k].values()); q = len(y)//2
            if len(y) < 10: print(nm, k, "sedikit", len(y)); continue
            pr = {m: f([v[m] for v in X[k, h].values() if m in v] or [0]) for m in ms}; bd = [tt([v-R[z][t] for t, v in R[k].items() if t in R[z]])/bg if z != k else 0 for z in KL[4:]]; u = sorted(x[0] for x in KJ[k, h]); q5 = len(u)//20
            print(f"{nm:5s} {20 if h == 3 else 60} hr {k:14s} {f(y):+.2f}% t {tt(y)/bg:+.1f} paruh {f(y[:q]):+.2f}/{f(y[q:]):+.2f} | lawan M t {bd[0]:+.1f} D t {bd[1]:+.1f} | bursa+ {sum(v > 0 for v in pr.values())}/{len(pr)} "+(" ".join(f"{m}{v:+.1f}" for m, v in pr.items()) if len(pr) > 1 else "")+f" | menang {100*f(x[1] for x in KJ[k, h]):.0f} untung {100*f(x[2] for x in KJ[k, h]):.0f} tengah {st.median(u):+.1f} tanpa 5% terbaik {f(u[:-q5]):+.2f} bulan {len(y)} n {len(u)}")
if __name__ == "__main__":
    md, *a = sys.argv[1:]
    if md == "luar": A = [(md, os.path.basename(p)[2:-5], x, "") for x in a for p in glob.glob(os.path.join(x, "s_*.json")) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": A = [(md, k, a[0], a[1]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[:-4], a[0], "") for p in glob.glob(os.path.join(a[0], "*.csv"))]
    G = defaultdict(list)
    with Pool(3) as p: [G[m].append((k, O)) for m, k, O in p.imap_unordered(saham, A, 8) if O]
    if md == "luar": nilai("semua", G, sorted(G)); nilai("long", G, [m for m in ("CA", "CM", "QA", "SR", "SS", "VN") if m in G])
    else: nilai(md, G, ["ID"])

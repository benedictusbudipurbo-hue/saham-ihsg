# uji tekan putaran 129 (PROTOKOL_pencari.txt). python uji_jauhpuncak.py indo <cache> <lama> | bei <harga bei>
import glob, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_pencari import saham, f, tt
AT = {"X1": ((5, 0), (21, 0)), "X2": ((5, 0), (19, 1)), "X3": ((20, 0), (21, 0)), "J jauh saja": ((5, 0),)}
def kerja(a): return a[1], saham(a)[1]
def nilai(B, NK, at, bagi=3, batas=0, tanpa=(), kel=44):
    """-> {bulan: selisih %}, [(saham, selisih, hasil)]"""
    X = {}; R = []
    for t, w in B.items():
        if NK.get(t) != kel: continue
        w = [q for q in w if q[1][19] >= batas and q[0] not in tanpa]; n = len(w)
        if n < 15: continue
        u = f(min(3, q[2]) for q in w); S = set(range(n))
        for j, tg in at: o = sorted(range(n), key=lambda q: (w[q][1][j], q)); k = max(1, int(n/bagi)); S &= set(o[n-k:] if tg else o[:k])
        if len(S) < 3: continue
        g = [(w[q][0], 100*max(-1, min(1, w[q][2]-u)), 100*w[q][2]) for q in S]; X[t] = f(x[1] for x in g); R += [(*x, t) for x in g]
    return X, R
if __name__ == "__main__":
    md, *a = sys.argv[1:]
    A = [(md, k, a[0], a[1]) for k in sorted({os.path.basename(q)[:-5] for q in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(q)[:-10] for q in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in q})] if md == "indo" else [(md, os.path.basename(q)[:-4], a[0], "") for q in sorted(glob.glob(os.path.join(a[0], "*.csv")))]
    M = defaultdict(list)
    with Pool(3) as p:
        for k, O in p.imap(kerja, A, 8): [M[t].append((k, x, h)) for t, x, h in O]
    v = 1.0; lv = {}; bl = sorted(M); NK = {}; B = {}
    for t in bl: v *= f(min(3, q[1][1]) for q in M[t]); lv[t] = v
    for z, t in enumerate(bl):
        w = sorted(M[t], key=lambda q: q[1][19])[len(M[t])//3:]
        if z >= 10 and len(w) >= 25: B[t] = w; NK[t] = 44 if lv[t] >= f(lv[s] for s in bl[z-9:z+1]) else 45
    tl = lambda nm, X: print(f"   {nm:26s} {f(X.values()):+.2f}% t {tt([X[t] for t in sorted(X)])/3**.5:+.1f} bulan {len(X)}") if len(X) >= 5 else print("   ", nm, "sedikit", len(X))
    print(md, "bulan pasar naik", sum(q == 44 for q in NK.values()), "turun", sum(q == 45 for q in NK.values()))
    AL = [100*q[2] for t, w in B.items() if NK[t] == 44 for q in w]; print(f"semua saham saat pasar naik: untung {100*f(x > 0 for x in AL):.0f}, turun >=20% {100*f(x <= -20 for x in AL):.0f}, naik >=20% {100*f(x >= 20 for x in AL):.0f}, tengah {st.median(AL):+.1f}")
    for nm, at in AT.items():
        X, R = nilai(B, NK, at); h = [x[2] for x in R]; print(f"{nm}: untung {100*f(x > 0 for x in h):.0f}, turun >=20% {100*f(x <= -20 for x in h):.0f}, naik >=20% {100*f(x >= 20 for x in h):.0f}, tengah {st.median(h):+.1f}, saham {len({x[0] for x in R})}, n {len(R)}"); tl("semua (S1)", X)
        tl(">= Rp5 M (S2)", nilai(B, NK, at, batas=5e9)[0]); P = defaultdict(float)
        for x in R: P[x[0]] += x[1]
        tl("tanpa 20 penyumbang (S3)", nilai(B, NK, at, tanpa=set(sorted(P, key=P.get)[:20]))[0]); tl("seperlima (S4)", nilai(B, NK, at, 5)[0]); tl("separuh (S4)", nilai(B, NK, at, 2)[0])
        for p, q in (("2000", "2011"), ("2011", "2016"), ("2016", "2021"), ("2021", "2027")): tl(f"{p}-{int(q)-1} (S5)", {t: y for t, y in X.items() if p <= t < q})
        if md == "bei": Y = defaultdict(list); [Y[t[:4]].append(y) for t, y in X.items()]; print("    per tahun", {t: (round(f(y), 1), len(y)) for t, y in sorted(Y.items())})
        tl("PASAR TURUN (keterangan)", nilai(B, NK, at, kel=45)[0])

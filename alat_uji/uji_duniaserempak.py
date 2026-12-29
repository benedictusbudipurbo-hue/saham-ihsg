# PROTOKOL_duniaserempak.txt. python uji_duniaserempak.py <folder indeks> | periksa
import glob, json, os, random, statistics as st, sys
from collections import defaultdict
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 4 and st.stdev(d) else 0
def bulanan(b):
    M = defaultdict(list)
    for q in b:
        if q[1]: M[q[0][:7]].append(q[1])
    bl = [t for t in sorted(M) if len(M[t]) >= 5]; O = {}
    for z in range(9, len(bl)-2):
        w = bl[z-9:z+1]
        if (int(w[-1][:4])-int(w[0][:4]))*12+int(w[-1][5:])-int(w[0][5:]) != 9: continue
        r = 100*(M[bl[z+2]][1]/M[bl[z+1]][1]-1)
        if abs(r) <= 60: O[bl[z]] = (M[bl[z]][-1] > f(M[t][-1] for t in w), r)
    return O
def hitung(X, geser=0, bl=None, D0=None):
    """X {indeks: {bulan: (naik, hasil)}} -> G1, G2 (beda), rinci"""
    A = {True: [], False: []}; B = {(s, d): [] for s in (0, 1) for d in (0, 1)}; n = len(bl)
    for z, t in enumerate(bl):
        d = D0[bl[(z+geser) % n]]
        for k in X:
            q = X[k].get(t)
            if q:
                e = d if geser else (sum(X[j][t][0] for j in X if j != k and t in X[j]))/max(1, sum(j != k and t in X[j] for j in X)); u = e >= .5
                A[u].append((t, k, q[1])); B[(q[0], int(u))].append((t, q[1]))
    def rb(v):
        m = defaultdict(list); [m[q[0]].append(q[-1]) for q in v]; return f(f(x) for x in m.values()) if m else 0
    g2 = [rb(B[(s, 1)])-rb(B[(s, 0)]) for s in (1, 0)]; return rb(A[True])-rb(A[False]), f(g2), g2, A, B, rb
def lapor(X):
    J = defaultdict(int)
    for k in X:
        for t in X[k]: J[t] += 1
    bl = [t for t in sorted(J) if J[t] >= 11]; D0 = {t: f(X[k][t][0] for k in X if t in X[k]) for t in bl}
    g1, g2, r2, A, B, rb = hitung(X, 0, bl, D0); R = random.Random(5); G = [hitung(X, R.randrange(12, len(bl)-12), bl, D0)[:2] for _ in range(300)]
    pi = lambda x, j: 100*f(x > g[j] for g in G); pr = lambda v, a, b: [q for q in v if a <= q[0] < b]
    print(f"indeks {len(X)} bulan {len(bl)} {bl[0]}..{bl[-1]}, dunia naik {100*f(v >= .5 for v in D0.values()):.0f}% bulan")
    print(f"G1 dunia naik {rb(A[True]):+.2f} turun {rb(A[False]):+.2f} beda {g1:+.2f}%/bln di atas {pi(g1, 0):.0f}% geseran | paruh "+"/".join(f"{rb(pr(A[True], *p))-rb(pr(A[False], *p)):+.2f}" for p in (("0", "2008"), ("2008", "9"))), end=" ")
    pk = [f(q[2] for q in A[True] if q[1] == k)-f(q[2] for q in A[False] if q[1] == k) for k in X if sum(q[1] == k for q in A[False]) > 12 and sum(q[1] == k for q in A[True]) > 12]; print(f"| indeks+ {sum(v > 0 for v in pk)}/{len(pk)}")
    print(f"G2 sendiri naik {r2[0]:+.2f} sendiri turun {r2[1]:+.2f} rata {g2:+.2f} di atas {pi(g2, 1):.0f}% geseran | paruh "+"/".join(f"{f(rb(pr(B[(s, 1)], *p))-rb(pr(B[(s, 0)], *p)) for s in (0, 1)):+.2f}" for p in (("0", "2008"), ("2008", "9")))+" | hasil "+" ".join(f"{'naik' if s else 'turun'}/dunia{'naik' if d else 'turun'} {rb(v):+.2f}" for (s, d), v in B.items()))
    for nm, sf in (("a sendiri turun, dunia >=70%", lambda s, d: not s and d >= .7), ("b sendiri naik, dunia <=30%", lambda s, d: s and d <= .3)):
        Y = {}
        for t in bl:
            m = f(X[k][t][1] for k in X if t in X[k]); w = [X[k][t][1]-m for k in X if t in X[k] and sf(X[k][t][0], (D0[t]*J[t]-X[k][t][0])/(J[t]-1))]
            if w: Y[t] = f(w)
        y = list(Y.values()); print(f"G3{nm}: {f(y):+.2f}%/bln t {tt(y):+.1f} bulan {len(y)} paruh "+"/".join(f"{f([v for t, v in Y.items() if a <= t < b] or [0]):+.2f}" for a, b in (("0", "2008"), ("2008", "9"))))
    H = defaultdict(list)
    for k in X:
        for nm, sg in (("tahan", lambda t: True), ("dunia", lambda t: D0[t] >= .5), ("sendiri", lambda t: X[k][t][0])):
            v = p = 1.0; dd = 0; l = True; n = 0
            for t in bl:
                if t in X[k]:
                    s = sg(t); v *= (1+X[k][t][1]/100 if s else 1.0025)*(.997 if s != l else 1); l = s; p = max(p, v); dd = min(dd, v/p-1); n += 1
            if n > 120: H[nm].append((100*(v**(12/n)-1), 100*dd))
    print("KETERANGAN per tahun / terdalam (tengah antar indeks): "+" | ".join(f"{k} {st.median(q[0] for q in v):+.1f} / {st.median(q[1] for q in v):.0f}" for k, v in H.items()))
if __name__ == "__main__":
    if sys.argv[1] == "periksa":
        for ada in (1, 0):
            R = random.Random(3); X = {k: [] for k in range(25)}; p = {k: 100 for k in X}; w = 0
            for z in range(400):
                w = .9*w+R.gauss(0, 1)*(1 if ada else 0); g = R.gauss(0, 3)
                for k in X:
                    e = R.gauss(0, 4)
                    for h in range(6): p[k] *= 1+(w+g+e)/600; X[k].append((f"{1990+z//12}-{z%12+1:02d}-{h+1:02d}", p[k]))
            print("BUATAN", "ada gelombang dunia" if ada else "tanpa pola"); lapor({k: bulanan(v) for k, v in X.items()})
    else: lapor({os.path.basename(p)[:-5]: bulanan(json.load(open(p))) for p in glob.glob(os.path.join(sys.argv[1], "*.json"))})

# PROTOKOL_pengikut.txt. python uji_pengikut.py <harga bei>
import csv, glob, os, random, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 4 and st.stdev(d) else 0
def baca(p):
    b = {}; g = 1.0; pc = None; F = lambda x: float(x or 0)
    for r in csv.DictReader(open(p)):
        c, pv = F(r["close"]), F(r["previous"])
        if not c: continue
        if pc and pv and abs(pv/pc-1) > .001: g *= pc/pv
        pc = c; b[r["date"]] = (c*g, F(r["open"])*g, F(r["bid"])*g, F(r["value"]))
    return os.path.basename(p)[:-4], b
def siap(D):
    """-> K, naik[k][i] kelebihan hari i, J[h][k][i] = (kelebihan, nyata) beli di buka hari i+1"""
    K = sorted({t for b in D.values() for t in b}); C = defaultdict(int)
    for b in D.values():
        for t, q in b.items(): C[t] += q[3] > 0
    K = [t for t in K if C[t] > 200 or len(D) < 200]; n = len(K); N = {}; J = {1: {}, 5: {}}
    for k, b in D.items():
        q = [b.get(t) for t in K]; w = [x[3] if x else 0 for x in q]; L = [False]*n; m = None
        for i in range(59, n):
            if m is None or i % 5 == 0: m = st.median(w[i-59:i+1])
            L[i] = m >= 1e9 and w[i] > 0
        if not any(L): continue
        N[k] = [q[i][0]/q[i-1][0]-1 if L[i] and q[i-1] else None for i in range(n)]
        for h in (1, 5): J[h][k] = [(q[i+h][0]/q[i+1][1]-1, (q[i+h][2] or q[i+h][0]*.9)/q[i+1][1]-1-.004) if i+h < n and L[i] and q[i+1] and q[i+1][1] and q[i+h] else None for i in range(n)]
    def kurang(X, dua=False):
        for i in range(n):
            g = [x[i][0] if dua else x[i] for x in X.values() if x[i] is not None]
            if len(g) < 30 and len(D) >= 200 or not g:
                for x in X.values(): x[i] = None
                continue
            u = f(g)
            for x in X.values():
                if x[i] is not None: x[i] = (x[i][0]-u, x[i][1]-u) if dua else x[i]-u
    kurang(N); kurang(J[1], True); kurang(J[5], True); return K, N, J
def jalan(a):
    K, N, J, benih = a; n = len(K); R = random.Random(benih); ia = [i for i in range(n) if "2020-07" <= K[i] <= "2023-03-31"]; ib = [i for i in range(n) if K[i] >= "2023-07"]; Q = {}
    for k, x in N.items():
        A, B = [i for i in ia if x[i] is not None and x[i] >= .05], [i for i in ib if x[i] is not None and x[i] >= .05]
        if benih:
            g, h = R.randrange(len(ia)), R.randrange(len(ib)); A = [ia[(i-ia[0]+g) % len(ia)] for i in A]; B = [ib[(i-ib[0]+h) % len(ib)] for i in B]
        Q[k] = (A, B)
    O = {}
    for h in (1, 5):
        P = []; dicoba = 0
        for a, (A, _) in Q.items():
            if len(A) < 15: continue
            for b, y in J[h].items():
                if a == b: continue
                z = N[b]; g = [y[i][0] for i in A if y[i] is not None and z[i] is not None and z[i] < .03]
                if len(g) < 15: continue
                dicoba += 1
                if f(g) >= .01 and tt(g) >= 3: P.append((a, b, len(g), f(g)))
        X = defaultdict(list); Y = defaultdict(list)
        for a, b, _, _ in P:
            y, z = J[h][b], N[b]
            for i in Q[a][1]:
                if y[i] is not None and z[i] is not None and z[i] < .03: X[K[i][:7]].append(100*y[i][0]); Y[K[i][:7]].append(100*y[i][1])
        m = [f(X[t]) for t in sorted(X)]; u = [x for v in X.values() for x in v]; r = [x for v in Y.values() for x in v]; q = len(m)//2
        O[h] = dict(dicoba=dicoba, pilih=len(P), cari=100*f(x[3] for x in P) if P else 0, n=len(u), rata=f(u) if u else 0, bln=f(m) if m else 0, t=tt(m), p1=f(m[:q]) if q else 0, p2=f(m[q:]) if m else 0, nyata=f(r) if r else 0, menang=100*f(x > 0 for x in u) if u else 0, P=P)
    return benih, O
def tulis(o): return f"pasangan dicoba {o['dicoba']} terpilih {o['pilih']} (rata pencari {o['cari']:+.2f}%) | penguji n {o['n']} rata {o['rata']:+.2f} per bulan {o['bln']:+.2f} t {o['t']:+.1f} paruh {o['p1']:+.2f}/{o['p2']:+.2f} menang {o['menang']:.0f} NYATA {o['nyata']:+.2f}"
if __name__ == "__main__":
    with Pool(3) as p: D = dict(p.imap(baca, sorted(glob.glob(os.path.join(sys.argv[1], "*.csv"))), 16))
    K, N, J = siap(D); print("saham", len(N), "hari", len(K))
    with Pool(3) as p:
        for b, O in p.imap(jalan, [(K, N, J, b) for b in range(6)], 1):
            for h in (1, 5): print("NYATA " if not b else f"GESER{b}", f"J{h}", tulis(O[h]))
            if not b:
                for h in (1, 5): print("   contoh:", ", ".join(f"{a}>{c} {100*r:+.1f}% ({m})" for a, c, m, r in sorted(O[h]["P"], key=lambda z: -z[3])[:8]))

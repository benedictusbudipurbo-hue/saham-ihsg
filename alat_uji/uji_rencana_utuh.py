# PROTOKOL_rencana_utuh.txt. python uji_rencana_utuh.py <tm_indo.json dari uji_teman.py indosiap>
import json, math, os, statistics as st, sys
f = st.fmean; W = .59/100; KS = .04
def ukur(r):
    v = pk = 1.0; dd = 0; V = [1.0]
    for x in r: v *= 1+x; V.append(v); pk = max(pk, v); dd = min(dd, v/pk-1)
    m = lambda n, b=0: f(V[i+n]/V[i] < (1+b)**(n/12) for i in range(len(V)-n)) if len(V) > n else float("nan")
    return [100*(v**(12/len(r))-1), 100*dd, 100*m(12), 100*m(36), 100*m(60), 100*m(60, KS)]
def deret(G, puncak, p, wajar):
    """imbal bulanan bersih porsi p"""
    Z = []
    for t, q in G: L = sorted(q, key=lambda x: (-x[2], x[0]))[:max(3, len(q)//5)] if puncak else q; Z.append(({x[0]: x[3] for x in L}, f(x[3] for x in q)))
    g = f(f(R.values())-m for R, m in Z) if puncak else 0; ko = W-g if wajar and puncak else 0; o = []; w = {}
    for R, m in Z:
        b = {k: p/len(R) for k in R}; gt = sum(abs(b.get(k, 0)-w.get(k, 0)) for k in set(b) | set(w)); v = {k: x*(1+R[k]+ko) for k, x in b.items()}; s = sum(v.values())+(1-p)*(1+KS/12); o.append(s*(1-.0067*gt)-1); w = {k: x/s for k, x in v.items()}
    return o, g
def cetak(l, U): print(f"{l:34s} {U[0]:+.1f}%/th terdalam {U[1]:.0f}% | rugi sesudah 1/3/5 th {U[2]:.0f}/{U[3]:.0f}/{U[4]:.0f}% | 5 th kalah dari simpanan {U[5]:.0f}%")
if __name__ == "__main__":
    H = json.load(open(sys.argv[1]))
    for nm in ("Y", "BEI"):
        G = list(H[nm].values()); print("==", nm, G[0][0][0], G[0][-1][0], "keunggulan kotor/bulan", f"{100*f(deret(g, True, 1, False)[1] for g in G):+.2f}%"); r = lambda *a: [f(z) for z in zip(*(ukur(deret(g, *a)[0]) for g in G))]
        for p in (.25, .5, .75, 1):
            U = r(True, p, False); V = r(True, p, True); X = r(False, p, False); cetak(f"{100*p:.0f}% dekat puncak UJI", U); cetak(f"{100*p:.0f}% dekat puncak WAJAR", V); cetak(f"{100*p:.0f}% semua saham likuid", X)
            if p == .5: print("   -> porsi 50% wajar:", "memenuhi" if V[0] > 4 and V[1] >= -35 else "TIDAK memenuhi")

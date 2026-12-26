# PROTOKOL_portobaik.txt. python uji_portobaik.py <pkl dari uji_masukbaik> [ihsg.json ...]
import json, math, os, pickle, sys, statistics as st
from bisect import bisect_right
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import tt, f
from uji_masukbaik import tanda
B = float(os.environ.get("BIAYA", .003)); RAMAI = os.environ.get("RAMAI"); MAKS = .2
def jalan(G, N, m, cara):
    """[(tanggal, hasil 20 hari bersih, perputaran, jumlah saham)]"""
    pegang = {}; o = []; T = sorted(t for q, t in N if q == m); lalu = None
    for t in T:
        w = {x[3]: x for x in G[m, t]}; n = N[m, t]
        if RAMAI: md = st.median(x[9] for x in w.values()); w = {k: x for k, x in w.items() if x[9] >= md}
        if lalu is not None and t-lalu != 20: pegang = {}
        lalu = t
        if cara == "A": S = set(w)
        elif cara == "P": S = {x[3] for x in sorted(w.values(), key=lambda x: -x[5])[:max(1, len(w)//5)]}
        else: ms = 4 if cara == "S" else 3; S = {k for k in w if n[k] >= ms or k in pegang and n[k] >= 2}
        b = min(MAKS, 1/len(S)) if S else 0; baru = {k: b for k in S}; put = sum(abs(baru.get(k, 0)-pegang.get(k, 0)) for k in set(baru) | set(pegang)); H = {k: w[k][4][0] for k in S}
        if all(x[4][0] is None for x in w.values()): break
        g = sum(b*(h or 0) for h in H.values()); o.append((w[next(iter(w))][2], (1-B*put)*(1+g)-1, put, len(S), 1-b*len(S))); pegang = {k: b*(1+(h or 0))/(1+g) for k, h in H.items()}
    return o
def ringkas(o):
    v = 1; pk = 1; dd = 0; r = [math.log(1+x[1]) for x in o]
    for x in r: v *= math.exp(x); pk = max(pk, v); dd = min(dd, v/pk-1)
    th = len(o)*20/244; return math.exp(sum(r)/th)-1, st.stdev(r)*(244/20)**.5, dd, sum(x[2] for x in o)/th/2, f(x[3] for x in o), f(x[4] for x in o), v
def main():
    G = pickle.load(open(sys.argv[1], "rb")); N = tanda(G); I = {}
    for p in sys.argv[2:]:
        d = json.load(open(p)); [I.__setitem__(x["t"], x["c"]) if isinstance(x, dict) else I.__setitem__(x[0], x[1]) for x in d if (x.get("c") if isinstance(x, dict) else x[1])]
    IT = sorted(I); ix = lambda t: bisect_right(IT, t); Y = {c: defaultdict(list) for c in ("S", "S3", "P")}; YI = defaultdict(list); M = {c: {} for c in Y}
    for m in sorted({q for q, _ in N}):
        O = {c: jalan(G, N, m, c) for c in ("S", "S3", "P", "A")}
        if len(O["S"]) < 24: continue
        A = {x[0]: x[1] for x in O["A"]}; print(f"{m} {O['A'][0][0][:7]}..{O['A'][-1][0][:7]}", end=" ")
        for c in ("S", "S3", "P", "A"):
            a, g, d, p, n, tn, v = ringkas(O[c]); print(f"| {c} {100*a:+.1f}%/th gejolak {100*g:.0f} jatuh {100*d:.0f} putar {100*p:.0f}% n {n:.0f} tunai {100*tn:.0f}%", end=" ")
            if c != "A":
                z = [(t, math.log(1+r)-math.log(1+A[t])) for t, r, *_ in O[c]]; M[c][m] = f(x for _, x in z)*12.2; yy = defaultdict(list); [yy[t[:4]].append(x) for t, x in z]; [Y[c][k].append(f(v)*12.2) for k, v in yy.items() if len(v) >= 6]
        print()
        if I:
            for c in ("S", "S3", "P", "A"):
                z = []; o = O[c]
                for q in range(len(o)):
                    i = ix(o[q][0]); j = i+20
                    if j < len(IT): z.append((o[q][0], math.log(1+o[q][1]), math.log(I[IT[j]]/I[IT[i]])+.02*20/244))
                yy = defaultdict(list); [yy[t[:4]].append(a-b) for t, a, b in z]; w = [12.2*f(v) for k, v in sorted(yy.items()) if len(v) >= 6]; h = len(w)//2
                print(f"   {c} lawan IHSG+dividen {100*(f(a-b for _, a, b in z))*12.2:+.1f}%/th t {tt(w):+.1f} menang {sum(v > 0 for v in w)}/{len(w)} tahun paruh {100*f(w[:h]):+.1f}/{100*f(w[h:]):+.1f}"+(" | "+" ".join(f"{k} {100*sum(v):+.0f}" for k, v in sorted(yy.items())) if c == "S" else ""))
            v = pk = 1; dd = 0
            for _, _, b in z: v *= math.exp(b); pk = max(pk, v); dd = min(dd, v/pk-1)
            print(f"   IHSG+dividen {100*(v**(1/(len(z)*20/244))-1):+.1f}%/th jatuh {100*dd:.0f}")
    for c in Y:
        y = [f(v) for _, v in sorted(Y[c].items())]; h = len(y)//2
        if len(y) > 3: print(f"{c} - A: {100*f(y):+.1f}%/th t {tt(y):+.1f} tahun + {sum(v > 0 for v in y)}/{len(y)} paruh {100*f(y[:h]):+.1f}/{100*f(y[h:]):+.1f} | bursa + {sum(v > 0 for v in M[c].values())}/{len(M[c])}: "+" ".join(f"{m} {100*v:+.1f}" for m, v in M[c].items()))
if __name__ == "__main__": main()

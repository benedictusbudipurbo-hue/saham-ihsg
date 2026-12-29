# PROTOKOL_dividenmurah.txt. python uji_dividenmurah.py <BURSA,..> <div,div> <folder...> | periksa
import bisect, glob, json, os, random, statistics as st, sys
from collections import defaultdict
from datetime import date
from multiprocessing import Pool
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5/2 if len(d) > 4 and st.stdev(d) else 0
E0 = date(1970, 1, 1).toordinal(); od = lambda s: date(int(s[:4]), int(s[5:7]), int(s[8:10])).toordinal()
def saham(b, dv):
    """[(kuartal, imbal, peringkat sejarah, dividen tak dipotong, hasil 250 hari %)]"""
    n = len(b); H = [od(q[0]) for q in b]; D = []; O = []
    for t, x in sorted(dv):
        h = int(t//86400)+E0; i = bisect.bisect_left(H, h)
        if x > 0 and 0 < i < n and x <= .3*b[i-1][1]: D.append((H[i], x))
    if len(D) < 4: return O
    T = [q[0] for q in D]; C = [0]
    for q in D: C.append(C[-1]+q[1])
    J = lambda a, z: C[bisect.bisect_right(T, z)]-C[bisect.bisect_right(T, a)]; V = [0]; L = [0]
    for i, q in enumerate(b): V.append(V[-1]+(q[2] > 0)); L.append(L[-1]+(i > 0 and not .4 <= q[1]/b[i-1][1] <= 2.5))
    Y = []
    for i in range(1, n-1):
        if b[i][0][:7] == b[i+1][0][:7]: continue
        y = J(H[i]-365, H[i])/b[i][1]; s = Y[-120:]; Y.append(y)
        if H[i]-H[0] < 365: Y[-1] = None; continue
        s = [q for q in s if q is not None]
        if int(b[i][0][5:7]) % 3 or len(s) < 60 or y < .01 or sum(q > 0 for q in s) < .8*len(s) or i+251 >= n or V[i+1]-V[max(0, i-59)] < 45 or not b[i+1][2] or L[i+252] != L[max(0, i-250)]: continue
        O.append((b[i][0][:7], y, sum(q < y for q in s)/len(s), J(H[i]-365, H[i]) >= .95*J(H[i]-730, H[i]-365), 100*((b[i+251][1]+.9*J(H[i+1], H[i+251]))/b[i+1][1]-1)))
    return O
def bursa(a):
    k, DV, F = a; K = defaultdict(list); n = 0
    for d in F:
        for p in glob.glob(os.path.join(d, "s_*."+k+".json")):
            g = [os.path.join(x, os.path.basename(p)) for x in DV if os.path.exists(os.path.join(x, os.path.basename(p)))]
            if not g: continue
            b = [(q[0], q[1], q[2] or 0) for q in json.load(open(p)) if q[1]]
            if len(b) > 1500: n += 1; [K[o[0]].append(o[1:]) for o in saham(b, json.load(open(g[0])))]
    return k, ukur(K)
def ukur(K):
    R = {}
    for t, v in K.items():
        if len(v) < 15: continue
        w = sorted(v, key=lambda q: q[0]); n = len(w); g = {id(q): 3*i//n for i, q in enumerate(w)}; G = [f(q[3] for q in w if g[id(q)] == j) for j in range(3)]; a = f(q[3] for q in v)
        M = [q for q in v if q[1] >= .8 and q[2]]; X = [q[3] for q in v if q[1] <= .2]
        if len(M) >= 3: h = f(q[3] for q in M); R[t] = (h-a, f(q[3]-G[g[id(q)]] for q in M), h-f(X) if len(X) >= 3 else None, h, a, [q[3]-a for q in M])
    return R
def lapor(R):
    R = {k: v for k, v in R.items() if len(v) >= 8}; print("kuartal per bursa:", " ".join(f"{k}{len(v)}" for k, v in R.items()))
    for j, nm in enumerate(("M1 murah - semua layak", "M2 murah - seimbal", "M3 murah - mahal")):
        M = defaultdict(list); [M[t].append(v[t][j]) for v in R.values() for t in v if v[t][j] is not None]; y = [f(M[t]) for t in sorted(M)]; h = len(y)//2; pr = {k: f([q[j] for q in v.values() if q[j] is not None] or [0]) for k, v in R.items()}
        print(f"{nm:23s} {f(y):+.2f}%/th t {tt(y):+.1f} kuartal {len(y)} paruh {f(y[:h]):+.2f}/{f(y[h:]):+.2f} bursa+ {sum(v > 0 for v in pr.values())}/{len(pr)} "+" ".join(f"{k}{v:+.1f}" for k, v in pr.items()))
    e = [x for v in R.values() for q in v.values() for x in q[5]]; m = [q for v in R.values() for q in v.values()]; print(f"kejadian {len(e)} tengah {st.median(e):+.1f} unggul {100*f(x > 0 for x in e):.0f}% tanpa 5% terbaik {f(sorted(e)[:-max(1, len(e)//20)]):+.2f} | mutlak murah {f(q[3] for q in m):+.1f}%/th, semua layak {f(q[4] for q in m):+.1f}")
def buat(ada):
    R = random.Random(9); K = defaultdict(list)
    for k in range(60):
        b = []; dv = []; x = 0; nl = 100
        for i in range(5200):
            t = date(2000, 1, 1).toordinal()+i*7//5; x = (.997*x if ada else x)+R.gauss(0, .015); b.append((date.fromordinal(t).isoformat(), 100*2.718281828**x, 1))
            if i % 250 == 100: dv.append(((t-E0)*86400, 4))
        [K[o[0]].append(o[1:]) for o in saham(b, dv)]
    return {"X": ukur(K)}
if __name__ == "__main__":
    if sys.argv[1] == "periksa":
        for a in (1, 0): print("BUATAN", "harga kembali ke nilai" if a else "acak"); lapor(buat(a))
    else:
        with Pool(3) as p: lapor(dict(p.map(bursa, [(k, sys.argv[2].split(","), sys.argv[3:]) for k in sys.argv[1].split(",")], 1)))

# PROTOKOL_miringpasar.txt. python uji_miringpasar.py <BURSA,..> <folder...> | periksa
import glob, json, os, random, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 4 and st.stdev(d) else 0
def beta(x, y):
    if len(x) < 40: return None
    a, b = f(x), f(y); v = sum((p-a)**2 for p in x); return sum((p-a)*(q-b) for p, q in zip(x, y))/v if v else None
def hitung(B):
    G = defaultdict(list)
    for b in B:
        for p, q in zip(b, b[1:]):
            if q[2] > 0 and p[2] > 0 and p[1] > 0: G[q[0]].append(max(-.15, min(.15, q[1]/p[1]-1)))
    P = {t: f(v) for t, v in G.items() if len(v) >= 15}; hr = sorted(P); K = defaultdict(list); tl = hr[260::60]
    for b in B:
        ix = {q[0]: i for i, q in enumerate(b)}; r = [0]+[q[1]/p[1]-1 for p, q in zip(b, b[1:])]
        for t in tl:
            i = ix.get(t)
            if i is None or i < 251 or i+61 >= len(b) or sum(q[2] > 0 for q in b[i-59:i+1]) < 45 or not b[i+1][2] or any(not -.6 <= z <= 1.5 for z in r[i-249:i+62]): continue
            w = [(P[b[j][0]], max(-.15, min(.15, r[j]))) for j in range(i-249, i+1) if b[j][0] in P]
            if len(w) < 200: continue
            n = [q for q in w if q[0] > 0]; d = [q for q in w if q[0] < 0]; bn = beta(*zip(*n)) if n else None; bd = beta(*zip(*d)) if d else None
            if bn is None or bd is None: continue
            x, y = zip(*w); bb = beta(x, y); a, c = f(x), f(y); e = [q-c-bb*(p-a) for p, q in w]; se = f(z*z for z in e)**.5; vm = f((p-a)**2 for p in x)
            if se: K[t].append((bn-bd, -bd, f(z*(p-a)**2 for z, p in zip(e, x))/se/vm, 100*(b[i+61][1]/b[i+1][1]-1)))
    O = {}
    for t, v in K.items():
        if len(v) >= 25: m = f(q[3] for q in v); O[t[:7]] = [f(q[3] for q in sorted(v, key=lambda q: -q[j])[:len(v)//5])-m for j in range(3)]+[f(q[3] for q in sorted(v, key=lambda q: q[j])[:len(v)//5])-m for j in range(3)]
    return O
def bursa(a):
    k, D = a; B = [[(q[0], q[1], q[2] or 0) for q in json.load(open(p)) if q[1]] for d in D for p in sorted(glob.glob(os.path.join(d, "s_*."+k+".json")))]; return k, hitung([b for b in B if len(b) > 400])
def lapor(R):
    T = sorted({t for v in R.values() for t in v}); Q = lambda t: f"{t[:4]}-{(int(t[5:])-1)//3}"
    for j, nm in enumerate(("A1 MIRING tinggi", "A2 tahan jatuh", "A3 KOSKEW tinggi", "(kebalikan A1)", "(kebalikan A2)", "(kebalikan A3)")):
        M = defaultdict(list); [M[Q(t)].append(v[t][j]) for v in R.values() for t in v]; y = [f(M[t]) for t in sorted(M)]; h = len(y)//2; pr = {k: f(q[j] for q in v.values()) for k, v in R.items() if v}
        print(f"{nm:18s} {f(y):+.2f}% per 60 hari t {tt(y):+.1f} masa {len(y)} paruh {f(y[:h]):+.2f}/{f(y[h:]):+.2f} bursa+ {sum(v > 0 for v in pr.values())}/{len(pr)} "+" ".join(f"{k}{v:+.1f}" for k, v in pr.items()))
if __name__ == "__main__":
    if sys.argv[1] == "periksa":
        for ada in (1, 0):
            R = random.Random(4); m = [R.gauss(.0003, .01) for _ in range(4000)]; B = []
            for k in range(60):
                s = R.uniform(-.5, .5); p = 100; b = []
                for i, g in enumerate(m): p *= 1+g*(1+(s if g > 0 else -s))-.008*s+(.0004*s if ada else 0)+R.gauss(0, .015); b.append((f"{2005+i//252}-{1+i%252//21:02d}-{1+i%21:02d}", p, 1))
                B.append(b)
            print("BUATAN", "miring diberi untung" if ada else "miring tanpa untung"); lapor({"X": hitung(B)})
    else:
        with Pool(3) as p: lapor(dict(p.map(bursa, [(k, sys.argv[2:]) for k in sys.argv[1].split(",")], 1)))

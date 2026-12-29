# PROTOKOL_lamajatuhkuat.txt. python uji_lamajatuhkuat.py <BURSA,..> <folder...> | periksa
import glob, json, os, random, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5/3**.5 if len(d) > 4 and st.stdev(d) else 0
def hitung(B):
    C = defaultdict(int)
    for b in B:
        for q in b: C[q[0]] += q[2] > 0
    hr = [t for t in sorted(C) if C[t] >= 15]; K = defaultdict(list); tl = hr[1250::21]
    for b in B:
        n = len(b); c = [q[1] for q in b]; ix = {q[0]: i for i, q in enumerate(b)}; V = [0]; L = [0]
        for i, q in enumerate(b): V.append(V[-1]+(q[2] > 0)); L.append(L[-1]+(i > 0 and not .4 <= c[i]/c[i-1] <= 2.5))
        for t in tl:
            i = ix.get(t)
            if i is None or i < 1251 or i+61 >= n or V[i+1]-V[i-59] < 45 or not b[i+1][2] or L[i+62] != L[i-1249]: continue
            K[t].append((-c[i-250]/c[i-1250], c[i-20]/c[i-250], c[i]/max(c[i-249:i+1]), 100*(min(3, c[i+61]/c[i+1])-1)))
    O = {}
    for t, v in K.items():
        n = len(v)
        if n < 25: continue
        r = [[0]*n for _ in range(3)]
        for j in range(3):
            for z, q in enumerate(sorted(range(n), key=lambda q: v[q][j])): r[j][q] = z/n
        m = f(q[3] for q in v); a = lambda s: [v[q][3]-m for q in sorted(range(n), key=s, reverse=True)[:max(5, n//5)]]
        O[t[:7]] = [f(x) for x in (a(lambda q: r[0][q]+r[1][q]), a(lambda q: r[1][q]), a(lambda q: r[0][q]), a(lambda q: r[2][q]))]+[a(lambda q: r[0][q]+r[1][q])]
    return O
def bursa(a):
    k, D = a; B = [[(q[0], q[1], q[2] or 0) for q in json.load(open(p)) if q[1]] for d in D for p in sorted(glob.glob(os.path.join(d, "s_*."+k+".json")))]; return k, hitung([b for b in B if len(b) > 1320])
def lapor(R):
    R = {k: v for k, v in R.items() if len(v) >= 12}; print("bulan per bursa:", " ".join(f"{k}{len(v)}" for k, v in R.items()))
    for nm, g in (("VM gabungan", lambda q: q[0]), ("M menguat saja", lambda q: q[1]), ("V tertinggal saja", lambda q: q[2]), ("dekat puncak saja", lambda q: q[3]), ("VM - M", lambda q: q[0]-q[1]), ("VM - dekat puncak", lambda q: q[0]-q[3])):
        M = defaultdict(list); [M[t].append(g(v[t])) for v in R.values() for t in v]; y = [f(M[t]) for t in sorted(M)]; h = len(y)//2; pr = {k: f(g(q) for q in v.values()) for k, v in R.items()}
        print(f"{nm:18s} {f(y):+.2f}% per 60 hari t {tt(y):+.1f} bulan {len(y)} paruh {f(y[:h]):+.2f}/{f(y[h:]):+.2f} bursa+ {sum(v > 0 for v in pr.values())}/{len(pr)} "+" ".join(f"{k}{v:+.1f}" for k, v in pr.items()))
    e = [x for v in R.values() for q in v.values() for x in q[4]]; print(f"VM kejadian {len(e)} tengah {st.median(e):+.2f} unggul {100*f(x > 0 for x in e):.0f}% tanpa 5% terbaik {f(sorted(e)[:-len(e)//20]):+.2f}")
if __name__ == "__main__":
    if sys.argv[1] == "periksa":
        for ada in (1, 0):
            R = random.Random(6); B = []
            for k in range(60):
                c = [100]; b = []
                for i in range(4000):
                    g = 0
                    if ada and i > 1250: g = .0006*((c[i-250] < c[i-1250])+(c[i-20] > c[i-250])-1)
                    c.append(c[-1]*(1+R.gauss(g, .02))); b.append((f"{2005+i//252}-{1+i%252//21:02d}-{1+i%21:02d}", c[-1], 1))
                B.append(b)
            print("BUATAN", "ada pola" if ada else "tanpa pola"); lapor({"X": hitung(B)})
    else:
        with Pool(3) as p: lapor(dict(p.map(bursa, [(k, sys.argv[2:]) for k in sys.argv[1].split(",")], 1)))

# PROTOKOL_rekorabadi.txt. python uji_rekorabadi.py <BURSA,..> <folder...> | periksa
import glob, json, os, random, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
f = st.fmean; HH = (20, 60, 120)
def tt(d, b): return f(d)/st.stdev(d)*len(d)**.5/b if len(d) > 4 and st.stdev(d) else 0
def hitung(B):
    G = defaultdict(list)
    for b in B:
        for p, q in zip(b, b[1:]):
            if q[2] > 0 and p[2] > 0: G[q[0]].append(max(-.15, min(.15, q[1]/p[1]-1)))
    I = {}; v = 1.0
    for t in sorted({q[0] for b in B for q in b}):
        if len(G[t]) >= 5: v *= 1+f(G[t])
        I[t] = v
    O = {"R": [], "B": []}
    for b in B:
        n = len(b); c = [q[1] for q in b]; V = [0]; L = [0]
        for i, q in enumerate(b): V.append(V[-1]+(q[2] > 0)); L.append(L[-1]+(i > 0 and not .4 <= c[i]/c[i-1] <= 2.5))
        mx = 0; ir = -1; q3 = []; it = -999   # q3 = jendela turun untuk tertinggi 750 hari
        for i in range(n):
            while q3 and q3[0] < i-749: q3.pop(0)
            t3 = not q3 or c[i] > c[q3[0]]; rk = c[i] > mx; lama = i-ir
            ok = i >= 1250 and i+21 < n and V[i+1]-V[i-59] >= 45 and b[i+1][2] > 0 and L[i+2] == L[i-249]
            if ok and (rk and lama >= 250 or t3 and not rk and i-it >= 250):
                h = [100*(c[i+1+k]/c[i+1]-I[b[i+1+k][0]]/I[b[i+1][0]]) if i+1+k < n and L[i+2+k] == L[i+2] else None for k in HH]; O["R" if rk else "B"].append((b[i+1][0][:7], h))
            if rk: mx = c[i]; ir = i
            if t3: it = i
            while q3 and c[q3[-1]] <= c[i]: q3.pop()
            q3.append(i)
    return O
def bursa(a):
    k, D = a; B = [[(q[0], q[1], q[2] or 0) for q in json.load(open(p)) if q[1]] for d in D for p in sorted(glob.glob(os.path.join(d, "s_*."+k+".json")))]; return k, hitung([b for b in B if len(b) > 300])
def lapor(R):
    for j, H in enumerate(HH):
        M = {z: defaultdict(lambda: defaultdict(list)) for z in "RB"}
        for k, o in R.items():
            for z in "RB":
                for t, h in o[z]:
                    if h[j] is not None: M[z][t][k].append(h[j])
        bg = (H/20)**.5; s = {z: {t: f(f(v) for v in m.values()) for t, m in M[z].items()} for z in "RB"}; d = {t: s["R"][t]-s["B"][t] for t in s["R"] if t in s["B"]}
        for nm, y, w in (("R rekor", s["R"], "R"), ("B 3 tahun", s["B"], "B"), ("R - B", d, "")):
            x = [y[t] for t in sorted(y)]; h = len(x)//2
            if w: e = [q[1][j] for o in R.values() for q in o[w] if q[1][j] is not None]; pr = {k: f([q[1][j] for q in o[w] if q[1][j] is not None] or [0]) for k, o in R.items()}; ek = f"bursa+ {sum(v > 0 for v in pr.values())}/{len(pr)} "+" ".join(f"{k}{v:+.1f}" for k, v in pr.items())+f" | n {len(e)} rata {f(e):+.2f} tengah {st.median(e):+.2f} unggul {100*f(q > 0 for q in e):.0f}% tanpa 5% terbaik {f(sorted(e)[:-max(1, len(e)//20)]):+.2f}"
            else: ek = ""
            print(f"{H:3d} hari {nm:10s} {f(x):+.2f}% t {tt(x, bg):+.1f} bulan {len(x)} paruh {f(x[:h]):+.2f}/{f(x[h:]):+.2f} {ek}")
if __name__ == "__main__":
    if sys.argv[1] == "periksa":
        for ada in (1, 0):
            R = random.Random(2); B = []
            for k in range(80):
                p = 100; b = []; mx = 0; la = 0; do = 0
                for i in range(5000):
                    if p > mx:
                        if i-la >= 250 and i > 1250: do = 60
                        mx = p; la = i
                    do -= 1; p *= 1+R.gauss(.0002, .02)+(.0015 if ada and do > 0 else 0); b.append((f"{2005+i//252}-{1+i%252//21:02d}-{1+i%21:02d}", p, 1))
                B.append(b)
            print("BUATAN", "rekor diberi untung 9%" if ada else "tanpa pola"); lapor({"X": hitung(B)})
    else:
        with Pool(3) as p: lapor(dict(p.map(bursa, [(k, sys.argv[2:]) for k in sys.argv[1].split(",")], 1)))

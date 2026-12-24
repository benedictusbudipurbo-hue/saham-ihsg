# PROTOKOL_niche7.txt AD, AF. python uji_dividen_libur.py <cache> <folder global>
import bisect, glob, json, math, os, random, statistics as st, sys
from multiprocessing import Pool
MS = lambda t: 0 if t < "2020" else 1 if t < "2023" else 2
def satu(a):
    p, ih = a; k = os.path.basename(p)[:-9]
    try: b = [(x["t"], x["c"], (x.get("v") or 0)*x["c"]) for x in json.load(open(p.replace("_div", "_15th"))) if x.get("c")]; dv = json.load(open(p))
    except Exception: return []
    X = [x[0] for x in b]; T = [x[0] for x in ih]; o = []; c = [x[1] for x in b]; I = lambda t: ih[bisect.bisect_right(T, t)-1][1]
    def z(i, w): return c[i+w]/c[i]/(I(X[i+w])/I(X[i]))-1 if i+w < len(b) else None
    for t, d in dv:
        i = bisect.bisect_left(X, t)
        if not 61 <= i < len(b)-5 or X[i] > "2026-12-10" or st.median(x[2] for x in b[i-60:i]) < 1e9 or not d: continue
        y = float(d)/c[i-1]
        if y > .5: continue
        ex = c[i]/c[i-1]-1-(I(X[i])/I(X[i-1])-1); random.seed(k+t); r = [random.randrange(61, len(b)-61) for _ in range(6)] if len(b) > 200 else []
        o.append((t, k, y, ex+y, [z(i, w) for w in (5, 20, 60)], [[z(j, w) for w in (5, 20, 60)] for j in r]))
    return o
if __name__ == "__main__":
    C, G = sys.argv[1:3]; ih = [(x["t"], x["c"]) for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")]
    with Pool(1) as pl: V = [y for r in pl.map(satu, [(f, ih) for f in glob.glob(os.path.join(C, "*_div.json"))], chunksize=20) for y in r]
    print("AD. dividen", len(V))
    for a in (.03, .05, .08):
        M = [[v for v in V if v[2] >= a and MS(v[0]) == m] for m in range(3)]; s = [f"hari ex turun melebihi dividen {'/'.join(f'{100*sum(v[3] < 0 for v in m)/len(m):.0f}' for m in M)}% tengah {'/'.join(f'{100*st.median(v[3] for v in m):+.1f}' for m in M)}"]
        for j, w in enumerate((5, 20, 60)):
            s.append(f"+{w}: kalah {'/'.join(f'{100*sum(v[4][j] < 0 for v in m if v[4][j] is not None)/max(1, sum(v[4][j] is not None for v in m)):.0f}' for m in M)}% (biasa {'/'.join(f'{100*st.fmean(q[j] < 0 for v in m for q in v[5] if q[j] is not None):.0f}' for m in M)}) tengah {'/'.join(f'{100*st.median(v[4][j] for v in m if v[4][j] is not None):+.1f}' for m in M)}")
        print(f"   hasil >={100*a:.0f}% n {'/'.join(str(len(m)) for m in M)} |", " | ".join(s))
    T = [x[0] for x in ih]; from datetime import date; print("AF. libur panjang")
    for s in ("EEM", "SPY", "EIDO"):
        g = json.load(open(os.path.join(G, s+".json"))); gt = [x[0] for x in g]; gc = [x[3] for x in g]; r = [0]+[gc[i]/gc[i-1]-1 for i in range(1, len(gc))]; E = []
        for i in range(1, len(ih)):
            a, b = bisect.bisect_left(gt, T[i-1])-1, bisect.bisect_left(gt, T[i])-1
            if b-a >= 4 and a > 60: E.append((T[i], (gc[b]/gc[a]-1)/st.pstdev(r[a-60:a])/math.sqrt(b-a), ih[i][1]/ih[i-1][1]-1))
        for th in (0, .5, 1):
            for ar in (1, -1):
                q = [e for e in E if e[1]*ar >= th and e[1]*ar > 0]
                if len(q) >= 5: h = [e for e in q if e[0] < "2020"]; w = [e for e in q if e[0] >= "2020"]; f = lambda L: f"{100*sum(e[2]*ar > 0 for e in L)/max(1, len(L)):.0f}% (n {len(L)})"; print(f"   {s} {'naik' if ar > 0 else 'turun'} |z|>={th}: IHSG searah {f(q)} rata {100*st.fmean(e[2] for e in q):+.1f}% | s.d.2019 {f(h)} | 2020+ {f(w)}")

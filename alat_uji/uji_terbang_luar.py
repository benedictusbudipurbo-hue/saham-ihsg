# PROTOKOL_terbang.txt bagian C. python uji_terbang_luar.py <folder negara4> [folder lain ...]
import glob, json, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 2 and st.stdev(d) else 0; AKHIR = {"SS": "2010-03-31", "SR": "2017-06", "QA": "2024"}
def saham(a):
    p, lo = a; nm = os.path.basename(p)[2:-5]; k = nm.rsplit(".", 1)[-1] if "." in nm else "AS"; b = [x for x in json.load(open(p)) if x[1]]; n = len(b); O = []; tr = -99; z = AKHIR.get(k, "9") if lo else "9"; c = [x[1] for x in b]; v = [x[2] or 0 for x in b]
    for i in range(251, n-21):
        t = b[i][0]
        if t > z or t < "2004" or not v[i] or not v[i+1]: continue
        r = c[i]/c[i-1]-1; L = .07 <= r < .36 and v[i] >= 5*sum(v[i-19:i+1])/20 and i-tr >= 10
        if not L and i % 3: continue
        g = c[i+21]/c[i+1]-1
        if not -.95 < g < 9 or max(abs(c[j]/c[j-1]-1) for j in range(i+1, i+22)) > .5: continue
        if L: tr = i
        O.append((k, t, L, st.median(v[j]*c[j] for j in range(i-59, i+1)), g, c[i] >= max(c[i-249:i+1]), c[i-1]/c[i-61]-1 <= -.2))
    return O
if __name__ == "__main__":
    for u, D in enumerate(sys.argv[1:]):
        with Pool(3) as p: E = [x for r in p.imap_unordered(saham, [(q, u == 0) for q in glob.glob(os.path.join(D, "s_*.json")) if not os.path.basename(q).startswith("s__")], chunksize=8) for x in r]
        N = defaultdict(list); [N[x[0], x[1][:4]].append(x[3]) for x in E if not x[2]]; MD = {q: st.median(w) for q, w in N.items()}; E = [x for x in E if (x[0], x[1][:4]) in MD and x[3] >= MD[x[0], x[1][:4]] and x[3] > 0]
        R = defaultdict(list); [R[x[0], x[1][:7]].append(x[4]) for x in E if not x[2]]; R = {q: f(w) for q, w in R.items() if len(w) >= 20}
        print(os.path.basename(D), "lonjakan", sum(x[2] for x in E))
        for j, nm, sg in ((5, "tertinggi 250 hari", 1), (6, "turun 20% sebelumnya", -1)):
            Z = defaultdict(lambda: ([], [])); nb = nj = 0; s = ""
            for k in sorted({x[0] for x in E}):
                G = [(x[1][:7], x[j], x[4]-R[k, x[1][:7]], x[4] >= .2) for x in E if x[0] == k and x[2] and (k, x[1][:7]) in R]; P, T = [g for g in G if g[1]], [g for g in G if not g[1]]
                if min(len(P), len(T)) < 15: s += f" {k} -({len(P)}/{len(T)})"; continue
                d = f(g[2] for g in P)-f(g[2] for g in T); nj += 1; nb += sg*d > 0; s += f" {k} {100*f(g[2] for g in P):+.1f}/{100*f(g[2] for g in T):+.1f}({len(P)}/{len(T)}; terbang {100*f(g[3] for g in P):.0f}/{100*f(g[3] for g in T):.0f})"
                for g in G: Z[k, g[0]][not g[1]].append(g[2])
            M = defaultdict(list); [M[m].append(f(a)-f(b)) for (k, m), (a, b) in Z.items() if a and b]; d = [f(w) for _, w in sorted(M.items())]; t = tt(d)
            print(f"  {nm}: searah {nb}/{nj}, beda {100*f(d):+.1f}% t {t:+.1f} |{s}", ("-> LOLOS" if nj >= 4 and nb >= nj-1 and sg*t >= 2.2 else "-> tidak lolos") if not u else "(keterangan)")

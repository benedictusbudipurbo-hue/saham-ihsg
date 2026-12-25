# uji tekan PROTOKOL_pilihdaftar.txt. python uji_pilih250.py siap <cache/tgl> <lama> <bei> <keluar> | nilai <keluar>
import glob, json, math, os, random, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_keluar3 import siap
f = st.fmean; GS = (0, 5, 10, 15); BI = .0067
def kerja(a):
    nm, X, T, aw = a; ti = {t: i for i, t in enumerate(T)}; n = len(T); M = {s: [i for i in range(253, n-2) if T[i-s][:7] != T[i-s-1][:7] and T[i] >= aw] for s in GS}; H = {}; [H.__setitem__((s, i), j) for s, v in M.items() for i, j in zip(v, v[1:])]; G = defaultdict(list)
    for k, src in X:
        z = siap(src, ti, n)
        if not z: continue
        b, L, P, Tb, ad, nl = z; ix = {t: i for i, t in enumerate(Tb)}
        for (s, d), e in H.items():
            i = ix.get(d)
            if i is None or i < 256 or not b[i][2] or ad[i+1]-ad[i-59] < 45: continue
            m = st.median(nl[i-59:i+1])
            if m >= 1e9: G[s, d].append((L[i]-max(L[i-249:i+1]), k, P[e+1]/P[d+1]-1, L[i]-L[i-250], L[i-5]-L[i-255], st.pstdev(L[j]-L[j-1] for j in range(i-59, i+1)), m))
    return nm, [[(T[d], [x[1:] for x in sorted(q, reverse=True)[:max(6, len(q)//5)]]) for (s, d), q in sorted(G.items()) if s == g and len(q) >= 30] for g in GS]
def beda(q, j=2, pt=9): r = sorted(q, key=lambda x: (x[j], x[0])); h = len(r)//2; g = lambda v: f(min(pt, x[1]) for x in v); return g(r[-h:])-g(r[:h])
def z(Y, fn):
    B = defaultdict(list); [B[t[:7]].append(fn(q)) for g in Y for t, q in g]; x = [f(v) for v in B.values()]; return f"{100*f(x):+.2f}%/bln t {f(x)/(st.stdev(x)/len(x)**.5):+.2f}"
def jalan(g, pilih):
    v = pk = 1.0; dd = 0; pg = []
    for t, q in g:
        R = {x[0]: x for x in q}; br = pilih(pg, R); gt = len(set(br)-set(pg))/len(br)+(len(set(pg)-set(br))/len(pg) if pg else 0); v *= (1+f(R[k][1] for k in br))*(1-BI*gt); pk = max(pk, v); dd = min(dd, v/pk-1); pg = br
    return 100*(v**(12/len(g))-1), 100*dd
def orang(a):
    Y, sd, n = a; o = []
    for i, g in enumerate(Y):
        rd = random.Random(9000+sd*4+i)
        def p(pg, R): br = [k for k in pg if k in R]; c = sorted(k for k in R if k not in br); return br+rd.sample(c, min(n-len(br), len(c)))
        o.append(jalan(g, p))
    return [f(x) for x in zip(*o)]
if __name__ == "__main__":
    if sys.argv[1] == "siap":
        C, FL, FB, OUT = sys.argv[2:6]; X = []; LM = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(FL, "*.json"))}; BR = {os.path.basename(p)[:-10]: p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}; cn = defaultdict(int)
        for k in sorted(set(LM) | set(BR)):
            y = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(BR[k])) if x.get("c")] if k in BR else []; l = [(x[0], x[4], x[5] or 0) for x in json.load(open(LM[k]))["b"] if x[4]] if k in LM else []; l = [x for x in l if not y or x[0] < y[0][0]]
            if l and (not y or .4 < y[0][1]/l[-1][1] < 2.5): X.append((k, l+y))
            else: X += [(k+e, x) for e, x in (("_lama", l), ("", y)) if x]
            for x in l+y: cn[x[0]] += x[2] > 0
        T = sorted(t for t, c in cn.items() if c >= 20 and t < "2026-12-23"); json.dump({"Y": kerja(("Y", X, T, "2004"))[1], "BEI": kerja(("B", [(os.path.basename(p)[:-4], p) for p in sorted(glob.glob(os.path.join(FB, "*.csv")))], [t for t in T if t >= "2017"], "2021"))[1]}, open(OUT, "w"))
    else:
        R = json.load(open(sys.argv[2]))
        with Pool(3) as pl:
            for nm, Y in R.items():
                print("==", nm, Y[0][0][0], Y[0][-1][0], len(Y[0]), "bulan, isi daftar tengah", st.median(len(q) for g in Y for _, q in g)); sm = [f(x) for x in zip(*(jalan(g, lambda pg, R: list(R)) for g in Y))]; print(f"T1 seluruh daftar {sm[0]:+.1f}%/th {sm[1]:.0f}%")
                for n in (10, 5): u = [f(x) for x in zip(*(jalan(g, lambda pg, R: sorted(R, key=lambda k: (-R[k][2], k))[:n]) for g in Y))]; Z = pl.map(orang, [(Y, i, n) for i in range(200)], chunksize=10); print(f"T1 {n} saham: naik setahun terbesar {u[0]:+.1f}%/th {u[1]:.0f}% | acak tengah {st.median(x[0] for x in Z):+.1f}% {st.median(x[1] for x in Z):.0f}% | mengalahkan {100*f(x[0] < u[0] for x in Z):.0f}% acak, lebih dangkal dari {100*f(x[1] < u[1] for x in Z):.0f}%")
                bs = lambda q: sorted(q, key=lambda x: -x[5])[:len(q)//2]; vv = lambda q: (lambda r: (beda(r[:len(r)//2])+beda(r[len(r)//2:]))/2)(sorted(q, key=lambda x: x[4]))
                print("dasar", z(Y, beda), "| T2 terlambat", z(Y, lambda q: beda(q, 3)), "| T3 dipotong", z(Y, lambda q: beda(q, 2, .5)), "| T4 besar", z(Y, lambda q: beda(bs(q))), "| T5 gejolak setara", z(Y, vv))

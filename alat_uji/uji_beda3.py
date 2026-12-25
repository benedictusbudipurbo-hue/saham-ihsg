# PROTOKOL_beda3.txt. python uji_beda3.py luar <negara4> <k3_luar.json> <keluar> | indo <cache/tgl> <lama> <bei> <k3_indo.json> <keluar> | nilai <luar> | nilaiindo <indo> <tanda...>
import glob, json, math, os, statistics as st, sys
from collections import defaultdict
from itertools import accumulate
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_irisan import bar_bei
from uji_kejadian import geser
f = st.fmean; TD = ["pasar", "volume", "gejolak", "naik20", "lompat", "lama", "ramai", "jarak", "besar"]
def kerja(a):
    nm, X, T, E = a; ti = {t: i for i, t in enumerate(T)}; n = len(T); S = [0.0]*n; C = [0]*n; B = [0]*n; D = defaultdict(dict); O = []
    for t, k, v in E: D[k][t] = v[0][2]
    for k, src in X:
        b = [(x["t"], x["c"], x["v"], x["nl"]) for x in bar_bei(src)] if isinstance(src, str) and src.endswith(".csv") else [(x[0], x[1], x[2], x[1]*x[2]) for x in (json.load(open(src)) if isinstance(src, str) else src)]; b = [x for x in b if x[0] in ti]; m = len(b)
        if m < 320: continue
        r = [0.0]
        for x, y in zip(b, b[1:]): z = y[1]/x[1]; r.append(math.log(z) if .6 < z < 1.6 else 0.0)
        L = list(accumulate(r)); H1 = geser(L, 250, "maks"); H3 = geser(L, 750, "maks") if k in D else None; l3 = None; ak = -99
        for i, x in enumerate(b):
            q = ti[x[0]]; S[q] += math.exp(r[i])-1; C[q] += 1
            if i >= 250 and L[i] > H1[i-1]: ak = i
            B[q] += i-ak < 20
            if H3 and i >= 750 and L[i] > H3[i-1]:
                if x[0] in D[k]:
                    v = [y[2] for y in b[i-59:i+1]]; O.append([q, D[k][x[0]], [0, x[2]/(st.median(v) or 1), st.pstdev(r[i-59:i+1]), L[i]-L[i-20], r[i], min(1500, i-l3 if l3 is not None else 1500), 0, L[i]-math.log(f(math.exp(y) for y in L[i-199:i+1])), st.median(y[3] for y in b[i-59:i+1])]])
                l3 = i
    M = list(accumulate(math.log(1+s/c) if c else 0.0 for s, c in zip(S, C))); O.sort(key=lambda x: x[0]); th = defaultdict(list); [th[T[o[0]][:4]].append(o[2][8]) for o in O]
    for o in O: q = o[0]; o[2][0] = math.exp(M[q])/f(math.exp(y) for y in M[max(0, q-199):q+1]); o[2][6] = B[q]/max(1, C[q]); w = th[T[q][:4]]; o[2][8] = f((y < o[2][8])+.5*(y == o[2][8]) for y in w); o[0] = T[q]
    return nm, O
def beda(O, j, bt=None):
    v = [max(-.5, min(.5, o[1])) for o in O]; m = 1 if j == 0 else st.median(o[2][j] for o in O) if bt is None else bt; g = [o[2][j] > m for o in O]; a = [x for x, y in zip(v, g) if y]; b = [x for x, y in zip(v, g) if not y]
    if min(len(a), len(b)) < 15: return None
    p, q = f(a), f(b); Q = defaultdict(float)
    for o, x, y in zip(O, v, g): Q[o[0][:4]+str((int(o[0][5:7])-1)//3)] += (x-p)/len(a) if y else -(x-q)/len(b)
    k = len(Q); s = math.sqrt(sum(x*x for x in Q.values())*k/(k-1)); return p-q, (p-q)/s, p, q, len(a), len(b)
if __name__ == "__main__":
    md = sys.argv[1]
    if md == "luar":
        from uji_luar import N4
        from uji_negara import semu
        D, KJ, OUT = sys.argv[2:5]; ada = set(os.listdir(D)); H = json.load(open(KJ)); TG = []
        for nm, (_, sf, bt, L) in N4.items(): K = [k for k in dict.fromkeys(L.split()) if "s_"+k+sf+".json" in ada]; TG.append((nm, [(k, os.path.join(D, "s_"+k+sf+".json")) for k in K], [t for t in sorted(semu(D, sf, " ".join(K))) if t[:7] <= bt], H[nm]))
        with Pool(2) as pl: R = dict(pl.imap_unordered(kerja, sorted(TG, key=lambda x: -len(x[1])*len(x[2]))))
        json.dump({k: R[k] for k in N4}, open(OUT, "w")); print({k: (len(R[k]), len(H[k])) for k in N4})
    elif md == "indo":
        C, FL, FB, KJ, OUT = sys.argv[2:7]; X = []; LM = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(FL, "*.json"))}; BR = {os.path.basename(p)[:-10]: p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}; cn = defaultdict(int); H = json.load(open(KJ))
        for k in sorted(set(LM) | set(BR)):
            y = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(BR[k])) if x.get("c")] if k in BR else []; l = [(x[0], x[4], x[5] or 0) for x in json.load(open(LM[k]))["b"] if x[4]] if k in LM else []; l = [x for x in l if not y or x[0] < y[0][0]]
            if l and (not y or .4 < y[0][1]/l[-1][1] < 2.5): X.append((k, l+y))
            else: X += [(k+e, x) for e, x in (("_lama", l), ("", y)) if x]
            for x in l+y: cn[x[0]] += x[2] > 0
        T = sorted(t for t, c in cn.items() if c >= 20); R = {"Y": kerja(("Y", X, T, H["Y"]))[1], "BEI": kerja(("BEI", [(os.path.basename(p)[:-4], p) for p in sorted(glob.glob(os.path.join(FB, "*.csv")))], [t for t in T if t >= "2017"], H["BEI"]))[1]}
        json.dump(R, open(OUT, "w")); print("Indonesia siap (belum dinilai)", {k: (len(R[k]), len(H[k])) for k in R})
    elif md == "nilai":
        R = json.load(open(sys.argv[2])); ok = []
        for j, c in enumerate(TD):
            U = [beda(O, j) for O in R.values()]; V = [u for u in U if u]; z = sum(u[1] for u in V)/len(V)**.5; s = sum((u[0] > 0) == (z > 0) for u in V); y = s >= 5 and abs(z) >= 2.77; ok += [c]*y
            print(f"{c:8s} z {z:+.2f} searah {s}/{len(V)} | atas {100*f(u[2] for u in V):+.1f}% bawah {100*f(u[3] for u in V):+.1f}% |", " ".join(f"{100*u[0]:+.1f}" if u else "-" for u in U), "LOLOS" if y else "")
        print("lolos:", ok or "tidak ada")
    else:
        R = json.load(open(sys.argv[2])); Y = R["Y"]
        for c in sys.argv[3:]:
            j = TD.index(c); u = beda(Y, j); m = None if j == 0 else st.median(o[2][j] for o in Y); P = [beda([o for o in Y if a <= o[0] < b], j, m) for a, b in (("2004", "2012"), ("2012", "2019"), ("2019", "9"))]+[beda(R["BEI"], j)]
            print(c, f"beda {100*u[0]:+.2f}% t {u[1]:+.2f} | atas {100*u[2]:+.1f}% (n {u[4]}) bawah {100*u[3]:+.1f}% (n {u[5]}) | masa", " ".join(f"{100*p[0]:+.1f}" if p else "-" for p in P))

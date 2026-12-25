# PROTOKOL_kejadian.txt. python uji_kejadian.py luar <negara4> <keluar> | indo <cache/tgl> <lama> <bei> <keluar> | nilai <luar.json> <indo.json|->
import glob, json, math, os, statistics as st, sys
from array import array
from collections import defaultdict
from itertools import accumulate
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_irisan import bar_bei
KJ = ["putusNaik", "putusTurun", "puncakSepi", "puncakRamai", "dasarRamai", "dasarSepi", "lonjakan", "anjlok", "puncak3th", "alasTenang", "gagalTembus", "bangkit"]
HZ = (20, 60); f = st.fmean
def geser(L, n, fn):
    """maks/min bergulir n hari s.d. hari itu"""
    from collections import deque
    d = deque(); o = []
    for i, x in enumerate(L):
        while d and (L[d[-1]] <= x if fn == "maks" else L[d[-1]] >= x): d.pop()
        d.append(i)
        if d[0] <= i-n: d.popleft()
        o.append(L[d[0]])
    return o
def kejadian(L, r, v, V60):
    m = len(L); H, D = geser(L, 250, "maks"), geser(L, 250, "min"); H60, D60 = geser(L, 60, "maks"), geser(L, 60, "min"); H750 = geser(L, 750, "maks"); u5, u7, t7, t5 = math.log(1.05), math.log(1.07), math.log(.93), math.log(.95); E = [[] for _ in KJ]; ln = [-99]*12; lp = ld = -999; l3 = -999; nk = tr = 0; gr = -99
    pc = None
    for i in range(1, m):
        a = r[i]; pk = i >= 250 and L[i] > H[i-1]; ds = i >= 250 and L[i] < D[i-1]; vv = v[i]/V60[i-1] if i >= 60 and V60[i-1] else 0; k = []
        if nk >= 3 and a < u5: k.append(0)
        if tr >= 3 and a > 0: k.append(1)
        nk = nk+1 if a >= u5 else 0
        tr = tr+1 if a <= t5 else (0 if a > 0 else tr*0)
        if pk and i-lp > 20:
            if 0 < vv < .7: k.append(2)
            if vv >= 3: k.append(3)
        if ds and i-ld > 20:
            if vv >= 3: k.append(4)
            if 0 < vv < .7: k.append(5)
        if a >= u7 and vv >= 5 and i-gr > 20: k.append(6)
        if a <= t7 and vv >= 5: k.append(7)
        if i >= 750 and L[i] > H750[i-1]:
            if i-l3 > 250: k.append(8)
            l3 = i
        if i >= 61 and H60[i-1]-D60[i-1] <= math.log(1.15) and L[i] > H60[i-1]: k.append(9)
        if pc and i-pc[0] <= 10 and L[i] <= pc[1]+math.log(.9): k.append(10); pc = None
        if i >= 250 and i-ld <= 60 and L[i] >= D60[i]+math.log(1.5) and L[i-1] < D60[i-1]+math.log(1.5): k.append(11)
        if pk: lp = i; pc = (i, L[i])
        if ds: ld = i
        if abs(a) >= u5: gr = i
        for j in k:
            if i-ln[j] >= 20: ln[j] = i; E[j].append(i)
    return E
def satu(a):
    """kumpulan saham -> jumlah/cacah/naik per tanggal per jangka, dan kejadian"""
    X, ti, mn = a; n = len(ti); S = [array("d", bytes(8*n)) for _ in HZ]; C = [array("d", bytes(8*n)) for _ in HZ]; U = [array("d", bytes(8*n)) for _ in HZ]; O = []
    for k, src in X:
        if isinstance(src, str): b = [(x["t"], x["c"], x["v"], x["nl"]) for x in bar_bei(src)] if src.endswith(".csv") else [(x[0], x[1], x[2], x[1]*x[2]) for x in json.load(open(src))]
        else: b = [(x[0], x[1], x[2], x[1]*x[2]) for x in src]
        b = [x for x in b if x[0] in ti]; m = len(b)
        if m < 320: continue
        r = [0.0]
        for x, y in zip(b, b[1:]): z = y[1]/x[1]; r.append(math.log(z) if .6 < z < 1.6 else 0.0)
        L = list(accumulate(r)); v = [x[2] for x in b]; q = [0.0]+list(accumulate(v)); V60 = [(q[i+1]-q[i-59])/60 if i >= 59 else 0 for i in range(m)]; ad = [0]+list(accumulate(1 if x else 0 for x in v)); ok = [i >= 250 and v[i] > 0 and ad[i+1]-ad[i-59] >= 45 for i in range(m)]
        if mn:
            nl = [x[3] for x in b]
            for i in range(250, m, 5):   # nilai transaksi diperiksa tiap 5 hari
                if st.median(nl[i-59:i+1]) < mn:
                    for j in range(i, min(i+5, m)): ok[j] = False
        T = [ti[x[0]] for x in b]
        for h, hz in enumerate(HZ):
            s, c, u = S[h], C[h], U[h]
            for i in range(250, m-1-hz):
                if ok[i]: w = math.exp(L[i+1+hz]-L[i+1])-1; t = T[i]; s[t] += w; c[t] += 1; u[t] += w > 0
        for j, e in enumerate(kejadian(L, r, v, V60)):
            for i in e:
                if ok[i]: O.append((j, T[i], *(math.exp(L[i+1+hz]-L[i+1])-1 if i+1+hz < m else None for hz in HZ)))
    return S, C, U, O
def jalan(pl, X, T, mn):
    ti = {t: i for i, t in enumerate(T)}; n = len(T); S, C, U = ([[0.0]*n for _ in HZ] for _ in range(3)); O = []
    for s, c, u, o in pl.imap_unordered(satu, [(X[i::12], ti, mn) for i in range(12)]):
        O += o
        for h in range(len(HZ)):
            for Z, z in ((S, s), (C, c), (U, u)): Z[h] = [x+y for x, y in zip(Z[h], z[h])]
    H = {k: [] for k in KJ}
    for j, t, *w in sorted(O, key=lambda x: (x[0], x[1], x[2] or 0)):
        if C[0][t] < 15: continue
        H[KJ[j]].append([T[t]]+[[x-S[h][t]/C[h][t], x > 0, U[h][t]/C[h][t]] if x is not None and C[h][t] >= 15 else None for h, x in enumerate(w)])
    return H
def bulanan(X, h):
    B = defaultdict(list); [B[e[0][:7]].append(e[1+h][0]) for e in X if e[1+h]]; return {k: f(v) for k, v in B.items()}
tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 5 else 0
if __name__ == "__main__":
    md = sys.argv[1]
    if md == "luar":
        from uji_negara import semu
        from uji_luar import N4
        D, OUT = sys.argv[2:4]; ada = set(os.listdir(D)); H = {}
        with Pool(int(os.environ.get("KERJA", 2))) as pl:
            for nm, (_, sf, bt, L) in N4.items():
                K = [k for k in dict.fromkeys(L.split()) if "s_"+k+sf+".json" in ada]; T = [t for t in sorted(semu(D, sf, " ".join(K))) if t[:7] <= bt]; H[nm] = jalan(pl, [(k, os.path.join(D, "s_"+k+sf+".json")) for k in K], T, 0); print(nm, len(T), {k: len(v) for k, v in H[nm].items()}, flush=True)
        json.dump(H, open(OUT, "w"))
    elif md == "indo":
        C, FL, FB, OUT = sys.argv[2:6]; B = []; LM = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(FL, "*.json"))}; BR = {os.path.basename(p)[:-10]: p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}; cn = defaultdict(int)
        for k in sorted(set(LM) | set(BR)):
            y = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(BR[k])) if x.get("c")] if k in BR else []; l = [(x[0], x[4], x[5] or 0) for x in json.load(open(LM[k]))["b"] if x[4]] if k in LM else []; l = [x for x in l if not y or x[0] < y[0][0]]
            if l and (not y or .4 < y[0][1]/l[-1][1] < 2.5): B.append((k, l+y))
            else: B += [(k+e, x) for e, x in (("_lama", l), ("", y)) if x]
            for x in l+y: cn[x[0]] += x[2] > 0
        T = sorted(t for t, c in cn.items() if c >= 20)
        with Pool(int(os.environ.get("KERJA", 1))) as pl: H = {"Y": jalan(pl, B, T, 1e9), "BEI": jalan(pl, [(os.path.basename(p)[:-4], p) for p in sorted(glob.glob(os.path.join(FB, "*.csv")))], [t for t in T if t >= "2019"], 1e9)}
        json.dump(H, open(OUT, "w")); print("data Indonesia siap", len(T))
    else:
        H = json.load(open(sys.argv[2])); LL = []
        for k in KJ:
            o = []
            for h in (0, 1):
                Z = defaultdict(list); [Z[t].append(x) for v in H.values() for t, x in bulanan(v[k], h).items()]; d = {t: f(v) for t, v in sorted(Z.items())}; o.append(d)
            m = f(o[0].values()); t = tt(list(o[0].values())); sg = 1 if m > 0 else -1; nb = [f(bulanan(v[k], 0).values())*sg > 0 if len(v[k]) >= 20 else False for v in H.values()]; a = [x for b, x in o[0].items() if b < "2016"]; b = [x for c, x in o[0].items() if c >= "2016"]; e = [x[1] for v in H.values() for x in v[k] if x[1]]
            ok = abs(t) >= 3 and sum(nb) >= 5 and sg*f(a) > 0 and sg*f(b) > 0
            print(f"{k:12s} n={len(e):5d} 20 hr {100*m:+.2f}% t {t:+.2f} searah {sum(nb)}/6 | s.d.2015 {100*f(a):+.2f} sejak2016 {100*f(b):+.2f} | naik {100*f(x[1] for x in e):.0f}% biasa {100*f(x[2] for x in e):.0f}% | 60 hr {100*f(o[1].values()):+.2f}% {'LOLOS CARI' if ok else ''}")
            if ok: LL.append((k, sg))
        print("lolos cari:", LL)
        if sys.argv[3] != "-":
            I = json.load(open(sys.argv[3]))
            for k, sg in LL:
                d = bulanan(I["Y"][k], 0); d = {t: x for t, x in d.items() if t >= "2004"}; db = {t: x for t, x in bulanan(I["BEI"][k], 0).items() if t >= "2021"}; ms = [[x for t, x in d.items() if a <= t < b] for a, b in (("2004", "2012"), ("2012", "2019"), ("2019", "2100"))]+[list(db.values())]; t = tt([d[x] for x in sorted(d)])
                e, eb = ([x[1] for x in I[z][k] if x[1] and x[0] >= mn] for z, mn in (("Y", "2004"), ("BEI", "2021"))); ok = sg*t >= 2 and sum(sg*f(x) > 0 for x in ms if x) >= 3
                print(f"INDO {k:12s} n={len(e)} 20 hr {100*f(d.values()):+.2f}% t {t:+.2f} | masa", " ".join(f"{100*f(x):+.2f}" if x else "-" for x in ms), f"| naik {100*f(x[1] for x in e):.0f}% biasa {100*f(x[2] for x in e):.0f}% (BEI {100*f(x[1] for x in eb):.0f}/{100*f(x[2] for x in eb):.0f}) | 60 hr {100*f(bulanan(I['Y'][k], 1).values()):+.2f}% {'LOLOS' if ok else 'tidak'}")

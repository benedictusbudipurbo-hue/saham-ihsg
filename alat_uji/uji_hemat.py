# PROTOKOL_hemat.txt. python uji_hemat.py <cache> <folder lama> <jkse_lama.json> <folder negara> <folder harga bei>
import csv, glob, json, math, os, statistics as st, sys
from collections import deque
from datetime import datetime, timedelta, timezone
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_portofolio import tegang
from uji_negara import NG, semu
from uji_irisan import bar_bei
GS = (0, 5, 10, 15); VS = ("V0", "V1", "V2", "V3"); ST = {"V1": 2, "V3": 2}
def negara(a):
    nm, B, I, likuid, awal = a; T = sorted(I); ci = [I[t] for t in T]; n = len(T); z = tegang(ci); ix = {t: i for i, t in enumerate(T)}; BO = {}
    M = {s: [i for i in range(270, n-2) if T[i-s][:7] != T[i-s-1][:7] and T[i] >= awal] for s in GS}; S = sorted({i for L in M.values() for i in L}); hs = set(S) | {i+1 for i in S}
    if nm == "BEI": B = [(os.path.basename(p)[:-4], p) for p in sorted(glob.glob(os.path.join(B, "*.csv")))]
    PR = {}; NE = {i: {} for i in S}
    for k, b in B:
        if nm == "BEI": p = b; b = [(x["t"], x["c"], x["v"], x["nl"]) for x in bar_bei(p)]; BO[k] = {ix[r["date"]]: (float(r["bid"] or 0), float(r["offer"] or 0), float(r["close"] or 0)) for r in csv.DictReader(open(p)) if r["date"] in ix and ix[r["date"]] in hs}
        if len(b) < 270: continue
        g = 1.0; lalu = None; P = [None]*n; j = 0; dq = deque(); m = len(b); nl = [x[3] if len(x) > 3 else x[1]*x[2] for x in b]; peta = {x[0]: q for q, x in enumerate(b)}; c = [1.0]
        for x, y in zip(b, b[1:]): r = y[1]/x[1]; c.append(c[-1]*(r if .6 < r < 1.6 else 1))
        mx = [0]*m
        for q in range(m):
            while dq and c[dq[-1]] <= c[q]: dq.pop()
            dq.append(q)
            if dq[0] <= q-250: dq.popleft()
            mx[q] = c[dq[0]]
        for i, t in enumerate(T):
            q = peta.get(t)
            if q is not None: lalu = c[q]
            P[i] = lalu
        PR[k] = P
        for i in S:
            q = peta.get(T[i])
            if q is not None and q >= 250 and b[q][2] and (not likuid or st.median(nl[q-59:q+1]) >= 1e9): NE[i][k] = c[q]/mx[q]
    U = {i: sorted(v, key=lambda k: (-v[k], k)) for i, v in NE.items() if len(v) >= 20}
    def biaya(lama, baru, d):
        """porsi biaya bila daftar lama -> baru pada hari d"""
        L, N = set(lama), set(baru)
        if nm != "BEI": return .003*((len(N-L)/len(N) if N else 0)+(len(L-N)/len(L) if L else 0))
        o = 0
        for k in N-L: x = BO[k][d]; o += (x[1]/x[2]-1+.0015)/len(N)
        for k in L-N: x = BO[k].get(d); o += (.1 if not x or not x[0] else 1-x[0]/x[2]+.0025)/len(L)
        return o
    bisa = lambda k, d: nm != "BEI" or (BO[k].get(d) or (0, 0, 0))[1] > 0
    def jalan(s, v, fase=0):
        pg = []; o = []; gt = []
        for u, (i, b) in enumerate(zip(M[s], M[s][1:])):
            if i not in U: continue
            K = [k for k in U[i] if PR[k][i+1]]; q = max(3, len(K)//5); susun = not (v == "V2" and u % 3 != fase and pg) and not (v == "V3" and z[i] and pg)
            if susun:
                br = [k for k in pg if k in set(K[:q*ST.get(v, 1)])][:q] if v != "V2" else [k for k in pg if k in set(K[:q])]
                br += [k for k in K if k not in set(br) and (k in set(pg) or bisa(k, i+1))][:q-len(br)]
            else: br = pg
            bi = biaya(pg, br, i+1); gt.append(len(set(br)-set(pg))/len(br) if pg else 0); g = st.fmean(PR[k][b+1]/PR[k][i+1] for k in br); m = st.fmean(PR[k][b+1]/PR[k][i+1] for k in K); o.append((T[i], math.log(g*(1-bi)), math.log(m), math.log(ci[b+1]/ci[i+1]), math.log(g), bool(z[i]))); pg = br
        return o, st.fmean(gt)
    R = {}
    for v in VS:
        R[v] = []
        for s in GS:
            if v != "V2": R[v].append(jalan(s, v)); continue
            F = [jalan(s, v, f) for f in range(3)]; R[v].append(([(x[0][0], st.fmean(y[1] for y in x), x[0][2], x[0][3], st.fmean(y[4] for y in x), x[0][5]) for x in zip(*[f[0] for f in F])], st.fmean(f[1] for f in F)))
    return nm, R
if __name__ == "__main__":
    C, FL, J, FN, FB = sys.argv[1:6]; W = timezone(timedelta(hours=7)); q = json.load(open(J))["chart"]["result"][0]
    I = {datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"): x for t, x in zip(q["timestamp"], q["indicators"]["quote"][0]["close"]) if x}; I = {t: x for t, x in I.items() if t > "1998-07"}; ma = max(I); I.update({x["t"]: x["c"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c") and x["t"] > ma}); B = []
    LM = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(FL, "*.json"))}; BR = {os.path.basename(p)[:-10]: p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}
    for k in sorted(set(LM) | set(BR)):
        y = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(BR[k])) if x.get("c")] if k in BR else []; l = [(x[0], x[4], x[5] or 0) for x in json.load(open(LM[k]))["b"] if x[4]] if k in LM else []; l = [x for x in l if not y or x[0] < y[0][0]]
        if l and (not y or .4 < y[0][1]/l[-1][1] < 2.5): B.append((k, l+y))
        else: B += [(k+e, x) for e, x in (("_lama", l), ("", y)) if x]
    TG = [("Indonesia", B, I, True, "2004"), ("BEI", FB, I, True, "2021-02-20")]
    for nm, (ind, sf, L) in NG.items():
        if nm != "Filipina": p = os.path.join(FN, "s_"+ind.replace("^", "_")+".json"); TG.append((nm, [(k, json.load(open(f))) for k in dict.fromkeys(L.split()) if os.path.exists(f := os.path.join(FN, "s_"+k+sf+".json"))], {x[0]: x[1] for x in json.load(open(p))} if os.path.exists(p) else semu(FN, sf, L), False, "2005"))
    with Pool(3) as pl: R = dict(pl.imap_unordered(negara, TG, chunksize=1))
    NN = [x[0] for x in TG if x[0] != "BEI"]; tt = lambda d: st.fmean(d)/st.stdev(d)*len(d)**.5; X = {}
    for nm in NN:
        print("==", nm, "bulan", len(R[nm]["V0"][0][0]), "mulai", R[nm]["V0"][0][0][0][0])
        for v in VS:
            d = [[x[1]-x[2] for x in o] for o, _ in R[nm][v]]; k = 100*st.fmean(st.fmean(x[4]-x[2] for x in o) for o, _ in R[nm][v]); X[nm, v] = 100*st.fmean(map(st.fmean, d)); a, b = [100*st.fmean(x[1]-x[2] for o, _ in R[nm][v] for x in o if (x[0] < "2015") == y) for y in (True, False)]
            print(f"  {v} kotor {k:+.2f} BERSIH {X[nm, v]:+.2f}%/bulan t {st.fmean(map(tt, d)):+.1f} | s.d. 2014 {a:+.2f} sejak 2015 {b:+.2f} | ganti isi {100*st.fmean(g for _, g in R[nm][v]):.0f}%/bulan")
    for v in VS:
        o = []
        for g in range(4):
            H = {}
            for nm in NN: [H.setdefault(x[0][:7], []).append(x[1]-x[2]) for x in R[nm][v][g][0]]
            o.append(tt([st.fmean(y) for y in H.values()]))
        print(f"GABUNGAN {v}: bersih {st.fmean(X[nm, v] for nm in NN):+.2f}%/bulan t {[f'{x:+.1f}' for x in o]} rata {st.fmean(o):+.1f} | di atas V0 di {sum(X[nm, v] > X[nm, 'V0'] for nm in NN)}/5")
    print("== BEI biaya nyata, total"); tot = lambda o, j: 100*(math.exp(sum(x[j] for x in o))-1); ih = [tot(o, 3) for o, _ in R["BEI"]["V0"]]; lk = [tot(o, 2) for o, _ in R["BEI"]["V0"]]; v0 = [tot(o, 1) for o, _ in R["BEI"]["V0"]]; print("  IHSG", [f"{x:+.0f}" for x in ih], "likuid", [f"{x:+.0f}" for x in lk])
    for v in VS:
        t1 = [tot(o, 1) for o, _ in R["BEI"][v]]; dd = []
        for o, _ in R["BEI"][v]:
            g = pk = 0; m = 0
            for x in o: g += x[1]; pk = max(pk, g); m = min(m, g-pk)
            dd.append(100*(math.exp(m)-1))
        print(f"  {v} bersih {st.fmean(t1):+.0f}", [f"{x:+.0f}" for x in t1], f"kotor {st.fmean(tot(o, 4) for o, _ in R['BEI'][v]):+.0f} dd {st.fmean(dd):.0f} ganti isi {100*st.fmean(g for _, g in R['BEI'][v]):.0f}% | >V0 {sum(a > b for a, b in zip(t1, v0))}/4 >IHSG {sum(a > b for a, b in zip(t1, ih))}/4 >likuid {sum(a > b for a, b in zip(t1, lk))}/4 | t bersih lawan likuid {st.fmean(tt([x[1]-x[2] for x in o]) for o, _ in R['BEI'][v]):+.1f}")

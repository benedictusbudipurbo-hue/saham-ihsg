# PROTOKOL_keluar5.txt. python uji_keluar5.py <cache> <folder lama> <jkse_lama.json> <folder negara>
import bisect, glob, json, math, os, statistics as st, sys
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_portofolio import tegang
from uji_negara import NG, semu
KJ = ("K1", "K2", "K3", "K4", "M1", "M2"); HS = (20, 60)
def satu(a):
    """b = [(t, c, v)] -> kejadian + imbal per tanggal untuk rata-rata daftar"""
    b, likuid, awal = a; n = len(b)
    if n < 330: return [], []
    c = [1.0]
    for x, y in zip(b, b[1:]): r = y[1]/x[1]; c.append(c[-1]*(r if .6 < r < 1.6 else 1))
    s = [0.0]; [s.append(s[-1]+x) for x in c]; a2 = [i >= 199 and c[i] > (s[i+1]-s[i-199])/200 for i in range(n)]; a5 = [i >= 49 and c[i] > (s[i+1]-s[i-49])/50 for i in range(n)]
    mx = [0]*n; dq = deque()
    for i in range(n):
        while dq and c[dq[-1]] <= c[i]: dq.pop()
        dq.append(i)
        if dq[0] <= i-250: dq.popleft()
        mx[i] = c[dq[0]]
    S2 = [0]; [S2.append(S2[-1]+x) for x in a2]; S5 = [0]; [S5.append(S5[-1]+x) for x in a5]; dl = [c[i]/mx[i]-1 <= -.2 for i in range(n)]; SD = [0]; [SD.append(SD[-1]+x) for x in dl]; pk = [i >= 249 and c[i] >= mx[i] for i in range(n)]; SP = [0]; [SP.append(SP[-1]+x) for x in pk]
    ev = []; im = []; akhir = dict.fromkeys(KJ, -99); nl = [x[1]*x[2] for x in b]
    for i in range(320, n-1):
        if b[i][0] < awal or not b[i][2] or (likuid and st.median(nl[i-59:i+1]) < 1e9): continue
        r = tuple(c[i+1+h]/c[i+1]-1 if i+1+h < n else None for h in HS); im.append((b[i][0], r)); f = []
        if not a2[i] and a2[i-1] and S2[i]-S2[i-60] >= 54: f.append("K1")
        if dl[i] and SD[i]-SD[i-60] == 0: f.append("K2")
        if c[i]/c[i-5]-1 <= -.1: f.append("K3")
        if not a5[i] and a5[i-1] and S5[i]-S5[i-40] >= 36: f.append("K4")
        if pk[i] and SP[i]-SP[i-60] == 0: f.append("M1")
        if a2[i] and not a2[i-1] and S2[i]-S2[i-60] <= 6: f.append("M2")
        for k in f:
            if i-akhir[k] >= 60: akhir[k] = i; ev.append((k, b[i][0], r))
    return ev, im
def negara(a):
    nm, B, I = a; T = sorted(I); ci = [I[t] for t in T]; z = dict(zip(T, tegang(ci))); EV = []; SU = defaultdict(lambda: [0.0, 0, 0.0, 0])
    for x in B:
        ev, im = satu(x); EV += ev
        for t, r in im:
            u = SU[t]
            if r[0] is not None: u[0] += r[0]; u[1] += 1
            if r[1] is not None: u[2] += r[1]; u[3] += 1
    o = []
    for k, t, r in EV:
        u = SU[t]
        if z.get(t) is None: continue
        o.append((k, t, bool(z[t]), tuple(r[j]-u[2*j]/u[2*j+1] if r[j] is not None and u[2*j+1] >= 20 else None for j in (0, 1)), r))
    return nm, o
def ringkas(L, j):
    """rata per bulan -> (rata, t, n)"""
    G = defaultdict(list); [G[x[1][:7]].append(x[3][j]) for x in L if x[3][j] is not None]; v = [st.fmean(y) for y in G.values()]; n = sum(map(len, G.values())); al = [y for z in G.values() for y in z]
    return (st.fmean(al), st.fmean(v)/st.stdev(v)*len(v)**.5/(1 if j == 0 else 3**.5), n) if len(v) > 5 else (0, 0, n)
if __name__ == "__main__":
    C, FL, J, FN = sys.argv[1:5]; W = timezone(timedelta(hours=7)); TG = []
    q = json.load(open(J))["chart"]["result"][0]; I = {datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"): x for t, x in zip(q["timestamp"], q["indicators"]["quote"][0]["close"]) if x}; I = {t: x for t, x in I.items() if t > "1998-07"}; ma = max(I); I.update({x["t"]: x["c"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c") and x["t"] > ma})
    # Indonesia: sambung harga lama (s.d. 2011) dengan cache Yahoo menurut imbal, supaya tidak ada dobel
    B = []
    LM = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(FL, "*.json"))}; BR = {os.path.basename(p)[:-10]: p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}
    for k in sorted(set(LM) | set(BR)):
        y = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(BR[k])) if x.get("c")] if k in BR else []; l = [(x[0], x[4], x[5] or 0) for x in json.load(open(LM[k]))["b"] if x[4]] if k in LM else []
        l = [x for x in l if not y or x[0] < y[0][0]]
        if l and (not y or .4 < y[0][1]/l[-1][1] < 2.5): B.append((l+y, True, "2004"))
        else: B += [(z, True, "2004") for z in (l, y) if z]
    TG.append(("Indonesia", B, I))
    for nm, (ind, sf, L) in NG.items():
        if nm == "Filipina": continue
        p = os.path.join(FN, "s_"+ind.replace("^", "_")+".json"); In = {x[0]: x[1] for x in json.load(open(p))} if os.path.exists(p) else semu(FN, sf, L)
        TG.append((nm, [(json.load(open(f)), False, "2005") for k in dict.fromkeys(L.split()) if os.path.exists(f := os.path.join(FN, "s_"+k+sf+".json"))], In))
    with Pool(3) as pl: R = dict(pl.imap_unordered(negara, TG, chunksize=1))
    NN = [x[0] for x in TG]
    for y in (False, True):
        print("== PASAR", "TEGANG" if y else "BIASA")
        for k in KJ:
            for j, h in enumerate(HS):
                X = {nm: [x for x in R[nm] if x[0] == k and x[2] == y] for nm in NN}; r = {nm: ringkas(X[nm], j) for nm in NN}; ar = -1 if k[0] == "K" else 1; G = defaultdict(list)
                for nm in NN:
                    g = defaultdict(list); [g[x[1][:7]].append(x[3][j]) for x in X[nm] if x[3][j] is not None]; [G[t].append(st.fmean(v)) for t, v in g.items()]
                v = [st.fmean(x) for x in G.values()]; tg = st.fmean(v)/st.stdev(v)*len(v)**.5/(1 if j == 0 else 3**.5); ID = X["Indonesia"]; m1, m2 = ringkas([x for x in ID if x[1] < "2015"], j)[0], ringkas([x for x in ID if x[1] >= "2015"], j)[0]
                be = lambda L: 100*st.fmean(x[3][j]*ar > 0 for x in L if x[3][j] is not None) if any(x[3][j] is not None for x in L) else 0; ab = [x[4][j] for x in ID if x[4][j] is not None]; ok = sum(r[nm][0]*ar > 0 for nm in NN)
                print(f"{k} {h}h", " ".join(f"{nm[:3]} {100*r[nm][0]:+.1f}(t{r[nm][1]:+.1f} n{r[nm][2]} b{be(X[nm]):.0f})" for nm in NN), f"| gabungan t {tg:+.1f} | Indonesia 04-14 {100*m1:+.1f} 15-26 {100*m2:+.1f} mutlak tengah {100*st.median(ab):+.1f}", "<<< LOLOS" if not y and ok >= 4 and r["Indonesia"][0]*ar > 0 and m1*ar > 0 and m2*ar > 0 and tg*ar >= 3 else "")

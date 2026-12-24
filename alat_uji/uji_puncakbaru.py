# PROTOKOL_keluar5.txt RA. python uji_puncakbaru.py <cache> <folder lama> <jkse_lama.json> <folder negara> <folder harga bei>
import bisect, csv, glob, json, math, os, random, statistics as st, sys
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_portofolio import tegang
from uji_negara import NG, semu
from uji_irisan import bar_bei
H = 20
def satu(a):
    b, likuid, awal, bo = a; n = len(b)
    if n < 330: return [], []
    c = [1.0]; lr = [0.0]
    for x, y in zip(b, b[1:]): r = y[1]/x[1]; r = r if .6 < r < 1.6 else 1; c.append(c[-1]*r); lr.append(r-1)
    s = [0.0]; [s.append(s[-1]+x) for x in c]; q2 = [0.0]; [q2.append(q2[-1]+x*x) for x in lr]; a2 = [i >= 199 and c[i] > (s[i+1]-s[i-199])/200 for i in range(n)]; S2 = [0]; [S2.append(S2[-1]+x) for x in a2]
    mx = [0]*n; dq = deque()
    for i in range(n):
        while dq and c[dq[-1]] <= c[i]: dq.pop()
        dq.append(i)
        if dq[0] <= i-250: dq.popleft()
        mx[i] = c[dq[0]]
    pk = [i >= 249 and c[i] >= mx[i] for i in range(n)]; SP = [0]; [SP.append(SP[-1]+x) for x in pk]; ev = []; im = []; ak = {"M1": -99, "K1": -99}; nl = [x[3] if len(x) > 3 else x[1]*x[2] for x in b]
    for i in range(320, n-1-H):
        if b[i][0] < awal or not b[i][2] or (likuid and st.median(nl[i-59:i+1]) < 1e9): continue
        r = c[i+1+H]/c[i+1]-1; g = math.sqrt((q2[i+1]-q2[i-59])/60); im.append((b[i][0], g, r))
        for k, ya in (("M1", pk[i] and SP[i]-SP[i-60] == 0), ("K1", not a2[i] and a2[i-1] and S2[i]-S2[i-60] >= 54)):
            if ya and i-ak[k] >= 60:
                ak[k] = i; nt = None
                if bo: o, bd = bo.get(b[i+1][0], (0, 0, 0)), bo.get(b[i+1+H][0], (0, 0, 0)); nt = None if not o[1] else (1+r)*((bd[0]/bd[2]) if bd[0] and bd[2] else .9)/(o[1]/o[2])*(1-.004)-1
                ev.append((k, b[i][0], g, r, lr[i], nt))
    return ev, im
def negara(a):
    nm, B, I = a; T = sorted(I); z = dict(zip(T, tegang([I[t] for t in T]))); EV = []; SU = defaultdict(list)
    if B == "bei":
        B = []
        for p in sorted(glob.glob(os.path.join(sys.argv[5], "*.csv"))): B.append(([(x["t"], x["c"], x["v"], x["nl"]) for x in bar_bei(p)], True, "2021", {r["date"]: (float(r["bid"] or 0), float(r["offer"] or 0), float(r["close"] or 0)) for r in csv.DictReader(open(p))}))
    for x in B:
        ev, im = satu(x); EV += ev; [SU[t].append((g, r)) for t, g, r in im]
    [v.sort() for v in SU.values()]; MU = {t: st.fmean(r for _, r in v) for t, v in SU.items() if len(v) >= 20}; o = []
    for k, t, g, r, l, nt in EV:
        if t not in MU or z.get(t) is None or z[t]: continue
        v = SU[t]; p = bisect.bisect_left(v, (g, -9)); cd = sorted(v[max(0, p-11):p+12], key=lambda x: abs(x[0]-g))[1:11]
        o.append((k, t, r-MU[t], [x[1]-MU[t] for x in cd], l, r, None if nt is None else nt-MU[t]))
    return nm, o
if __name__ == "__main__":
    C, FL, J, FN, FB = sys.argv[1:6]; W = timezone(timedelta(hours=7)); TG = []; q = json.load(open(J))["chart"]["result"][0]
    I = {datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"): x for t, x in zip(q["timestamp"], q["indicators"]["quote"][0]["close"]) if x}; I = {t: x for t, x in I.items() if t > "1998-07"}; ma = max(I); I.update({x["t"]: x["c"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c") and x["t"] > ma}); B = []
    LM = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(FL, "*.json"))}; BR = {os.path.basename(p)[:-10]: p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}
    for k in sorted(set(LM) | set(BR)):
        y = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(BR[k])) if x.get("c")] if k in BR else []; l = [(x[0], x[4], x[5] or 0) for x in json.load(open(LM[k]))["b"] if x[4]] if k in LM else []; l = [x for x in l if not y or x[0] < y[0][0]]
        if l and (not y or .4 < y[0][1]/l[-1][1] < 2.5): B.append((l+y, True, "2004", None))
        else: B += [(z, True, "2004", None) for z in (l, y) if z]
    TG = [("Indonesia", B, I), ("BEI", "bei", I)]
    for nm, (ind, sf, L) in NG.items():
        if nm != "Filipina": p = os.path.join(FN, "s_"+ind.replace("^", "_")+".json"); TG.append((nm, [(json.load(open(f)), False, "2005", None) for k in dict.fromkeys(L.split()) if os.path.exists(f := os.path.join(FN, "s_"+k+sf+".json"))], {x[0]: x[1] for x in json.load(open(p))} if os.path.exists(p) else semu(FN, sf, L)))
    with Pool(3) as pl: R = dict(pl.imap_unordered(negara, TG, chunksize=1))
    rd = random.Random(26); f = lambda v: f"{100*v:+.2f}"
    def pot(v, p): v = sorted(v); m = int(len(v)*p); return st.fmean(v[m:len(v)-m] if m else v)
    def tb(L, j=2): G = defaultdict(list); [G[x[1][:7]].append(x[j]) for x in L if x[j] is not None]; v = [st.fmean(y) for y in G.values()]; return st.fmean(v)/st.stdev(v)*len(v)**.5
    LN = [x for nm in R if nm not in ("Indonesia", "BEI") for x in R[nm]]
    for k, ar in (("M1", 1), ("K1", -1)):
        ID = [x for x in R["Indonesia"] if x[0] == k]; print("==", k)
        for lb, L in (("Indonesia 2004-14", [x for x in ID if x[1] < "2015"]), ("Indonesia 2015-26", [x for x in ID if x[1] >= "2015"]), ("Indonesia semua", ID), ("4 negara lain", [x for x in LN if x[0] == k])):
            v = [x[2] for x in L]; AC = [[rd.choice(x[3]) for x in L if x[3]] for _ in range(300)]
            print(f"  {lb:18s} n{len(L)} rata {f(st.fmean(v))} t {tb(L):+.1f} tengah {f(st.median(v))} benar {100*st.fmean(x*ar > 0 for x in v):.0f}% |", " | ".join(f"buang {int(100*p)}%: {f(pot(v, p))} setara {f(st.median(pot(a, p) for a in AC))} kalahkan {100*st.fmean(pot(a, p)*ar < pot(v, p)*ar for a in AC):.0f}%" for p in (0, .01, .05)))
        NA = [x for x in ID if abs(x[4]) < .15]; print("  (4) tanpa gerak >=15% hari t:", f(st.fmean(x[2] for x in NA)), f"t {tb(NA):+.1f} n{len(NA)}", "| (5)", " ".join(f"{a}-{b}: {f(st.fmean(x[2] for x in ID if a <= x[1] < b))}" for a, b in (("2004", "2009"), ("2009", "2015"), ("2015", "2019"), ("2019", "2023"), ("2023", "2027"))))
        BE = [x for x in R["BEI"] if x[0] == k]; nt = [x for x in BE if x[6] is not None]; print(f"  (3) BEI 2021-26 n{len(BE)} kotor {f(st.fmean(x[2] for x in BE))} t {tb(BE):+.1f}" + (f" | terbeli {len(nt)} BERSIH lawan likuid {f(st.fmean(x[6] for x in nt))} t {tb(nt, 6):+.1f} tengah {f(st.median(x[6] for x in nt))}" if k == "M1" else ""))

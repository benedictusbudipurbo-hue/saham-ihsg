# PROTOKOL_lantai50.txt. python uji_lantai50.py <harga bei>   (env MIN=nilai minimum)
import csv, glob, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 5 and st.stdev(d) else 0; F = lambda x: float(x or 0); MIN = float(os.environ.get("MIN", 2e8)); JB = float(os.environ.get("JB", .7)); HT = float(os.environ.get("HT", .5))   # JB/HT = nilai saat tanpa bid / data berhenti
GL = ((51, 60, "51-60"), (61, 75, "61-75"), (76, 100, "76-100"), (101, 150, "101-150")); MS = (("2020", "2022-01"), ("2022-01", "2023-07"), ("2023-07", "2025-01"), ("2025-01", "9"))
def saham(a):
    p, K = a; R = [(r["date"], F(r["close"]), F(r["bid"]), F(r["offer"]), F(r["value"]), F(r["volume"]), F(r["previous"])) for r in csv.DictReader(open(p)) if F(r["close"])]; n = len(R); O = []; k = os.path.basename(p)[:-4]
    if n < 60: return O
    g = [1.0]*n; pos = {x[0]: i for i, x in enumerate(R)}
    for i in range(1, n): g[i] = g[i-1]*(R[i-1][1]/R[i][6] if R[i][6] and abs(R[i][6]/R[i-1][1]-1) > .001 else 1)
    kal = {t: i for i, t in enumerate(K)}
    def hasil(i, h):
        if i+1 >= n: return None
        x = kal[R[i][0]]
        if x+1+h >= len(K): return None
        b = R[i+1]
        if not b[3] or not b[5]: return None
        t = K[x+1+h]; j = pos.get(t)
        if j is None:
            j = max((q for q in range(i+1, n) if R[q][0] <= t), default=None)
            if j is None: return None
            v, tr = HT*R[j][1], 1
        elif R[j][2]: v, tr = R[j][2], 0
        else: v, tr = JB*R[j][1], 1
        return v*g[j]/(b[3]*g[i+1])*.9975/1.0015-1, tr
    diam = 0
    for i in range(20, n-1):
        c = R[i][1]; d0 = diam; diam = diam+1 if c == 50 else 0
        if d0 >= 20 and c >= 52 and R[i][4] >= 2e8 and g[i] == g[i-1]: [O.append(("BANGUN", h, R[i][0], *y, k)) for h in (5, 20, 60) for y in [hasil(i, h)] if y]
        if kal[R[i][0]] % 5: continue
        q = next((z for lo, hi, z in GL if lo <= c <= hi), None)
        if not q or not R[i][3] or not R[i][2] or st.median(x[4] for x in R[i-19:i+1]) < MIN: continue
        for h in (20, 60, 120):
            y = hasil(i, h)
            if y: O.append((q, h, R[i][0], *y, k))
    return O
if __name__ == "__main__":
    P = glob.glob(os.path.join(sys.argv[1], "*.csv")); H = defaultdict(int)
    for p in P[::9]:
        for r in csv.DictReader(open(p)): H[r["date"]] += 1
    K = sorted(H)
    with Pool(3) as p: O = [o for r in p.imap_unordered(saham, [(x, K) for x in P], 8) for o in r]
    for h in (5, 20, 60, 120):
        W = defaultdict(list); [W[o[2][:7]].append(o[3]) for o in O if o[0] == "101-150" and o[1] == h]
        for q in ("51-60", "61-75", "76-100", "101-150", "BANGUN"):
            X = [o for o in O if o[0] == q and o[1] == h]
            if len(X) < 20: continue
            u = sorted(100*o[3] for o in X); Z = defaultdict(list); [Z[o[2][:7]].append(o[3]) for o in X]; d = [100*(f(v)-f(W[t])) for t, v in Z.items() if len(W[t]) >= 5] if W else []; k5 = max(1, len(u)//20)
            print(f"{h:3d}hr {q:7s} bersih {f(u):+.1f}% tengah {st.median(u):+.1f} untung {100*sum(x > 0 for x in u)/len(u):.0f}% rugi>=20 {100*sum(x <= -20 for x in u)/len(u):.0f}% naik>=30 {100*sum(x >= 30 for x in u)/len(u):.0f}% terjebak {100*f(o[4] for o in X):.0f}% tanpa 5% terbaik {f(u[:-k5]):+.1f}"+(f" | kurang pembanding {f(d):+.1f} t {tt(d)/max(1, h/20)**.5:+.1f}" if d else "")+" | masa "+" ".join(f"{100*f([o[3] for o in X if a <= o[2] < b] or [0]):+.1f}({sum(a <= o[2] < b for o in X)})" for a, b in MS)+f" | saham {len({o[5] for o in X})}")

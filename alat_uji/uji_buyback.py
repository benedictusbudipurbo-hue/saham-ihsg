# PROTOKOL_buyback.txt. python uji_buyback.py <harga bei>
import csv, glob, os, sys, statistics as st, datetime as dt
from bisect import bisect_right, bisect_left
from collections import defaultdict
P = sys.argv[1]; f = st.fmean; tt = lambda s: f(s)/st.stdev(s)*len(s)**.5 if len(s) > 2 else 0
X = {}
for p in glob.glob(os.path.join(P, "*.csv")):
    T, c, v, s = [], [], [], []; g = 1.0; pc = None
    for r in csv.DictReader(open(p)):
        x, pv = float(r["close"] or 0), float(r["previous"] or 0)
        if not x: continue
        if pc and pv and abs(pv/pc-1) > .001: g *= pc/pv
        pc = x; T.append(r["date"]); c.append(x*g); v.append(float(r["value"] or 0)); s.append(x*float(r["listed_shares"] or 0))
    X[os.path.basename(p)[:-4]] = (T, c, v, s)
K = X["BBCA"][0]
def ciri(k, t):
    T, c, v, s = X[k]; i = bisect_right(T, t)-1
    W = min(60, i-1)
    if W < 45 or T[i] < K[max(0, bisect_right(K, t)-4)] or st.median(v[i-W:i]) < 1e9: return None
    r = [c[q]/c[q-1]-1 for q in range(i-W+1, i+1)]; H = {}
    for h in (20, 60):
        if i+h < len(T): H[h] = c[i+h]/c[i]-1
    if 60 in H: H["dip"] = min(c[i+1:i+61])/c[i]-1 <= -.1
    return i, st.pstdev(r), c[i]/c[i-W]-1, H, s[i]
akhir = {}; O = []; buang = []; sem = defaultdict(set)
E = sorted((e["mulai"], e["kode"], float(e["nilai_miliar"] or 0)) for e in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "buyback.csv"))))
for m, k, _ in E: sem[m[:7]].add(k)
C = {}
for m, k, nl in E:
    d = bisect_right(K, m)
    if k in akhir and d-akhir[k] < 80: buang.append(k); continue
    akhir[k] = d
    if k not in X or d >= len(K): buang.append(k); continue
    t = K[d]
    if t not in C: C[t] = {q: z for q in X if (z := ciri(q, t))}
    A = C[t]
    if k not in A: buang.append(k+" sepi"); continue
    vo = sorted(z[1] for z in A.values()); mo = sorted(z[2] for z in A.values()); n = len(vo); kl = lambda z: (min(2, 3*bisect_left(vo, z[1])//n), min(2, 3*bisect_left(mo, z[2])//n)); a = A[k]
    kb = [z for q, z in A.items() if q not in sem[m[:7]] and kl(z) == kl(a)]
    if len(kb) < 5: buang.append(k+" kembaran"); continue
    w = dt.date.fromisoformat(m); mg = w.isocalendar()[:2]; r = {}
    for h in (20, 60):
        y = [z[3][h] for z in kb if h in z[3]]
        if h in a[3] and len(y) >= 5: r[h] = (a[3][h]-f(max(-1, min(1, x)) for x in y), a[3][h] > st.median(y), a[3][h])
    if "dip" in a[3]: r["dip"] = (a[3]["dip"]-f(z[3]["dip"] for z in kb if "dip" in z[3]), a[3]["dip"], 0)
    O.append((m, k, mg, r, nl*1e9/a[4] if a[4] else 0, a[2]))
print("kejadian", len(O), "dibuang", buang)
def tampil(nm, L):
    for h in (20, 60, "dip"):
        Q = [x for x in L if h in x[3]]
        if len(Q) < 5: continue
        G = defaultdict(list); [G[x[2]].append(x[3][h][0]) for x in Q]; y = [f(v) for v in G.values()]
        print(f"{nm:14s}{h!s:>4s}: selisih {100*f(x[3][h][0] for x in Q):+.1f} tengah {100*st.median(x[3][h][0] for x in Q):+.1f} per minggu {100*f(y):+.1f} t {tt(y):+.1f} (k {len(y)}) " + (f"menang {100*f(x[3][h][1] for x in Q):.0f}% mutlak {100*f(x[3][h][2] for x in Q):+.1f}" if h != "dip" else f"sempat -10% {100*f(x[3][h][1] for x in Q):.0f}%") + f" n {len(Q)}")
tampil("SEMUA", O)
for a, b, n in (("2020", "2021", "2020"), ("2021", "2025", "2021-24"), ("2025", "2026", "2025"), ("2026", "2027", "2026")): tampil(n, [x for x in O if a <= x[0] < b])
tampil("nilai >=2%", [x for x in O if x[4] >= .02]); tampil("nilai <2%", [x for x in O if 0 < x[4] < .02]); tampil("sesudah -20%", [x for x in O if x[5] <= -.2])

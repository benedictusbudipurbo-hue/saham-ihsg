# PROTOKOL_jauh.txt. python uji_jauh.py DA <cache> <folder lama>  |  DB <folder prices BEI> <stocks.csv> <jkse_lama.json>
import bisect, csv, glob, json, math, os, random, statistics as st, sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from multiprocessing import Pool
def da(p):
    try: d = json.load(open(p))
    except Exception: return []
    k = os.path.basename(p).split(".")[0].replace("_15th", "")
    b = [(x["t"], x.get("h"), x.get("l"), x["c"], x.get("v") or 0) for x in d if x.get("c")] if isinstance(d, list) else [(t, h, l, c, v or 0) for t, o, h, l, c, v in d["b"]]
    n = len(b); c = [x[3] for x in b]; s = [0.0, 0.0]; bad = [0]; o = []
    for i in range(1, n): s.append(s[-1]+min(.36, abs(math.log(max(b[i][1] or 0, c[i], c[i-1])/min(b[i][2] or 9e9, c[i], c[i-1]))))**2); bad.append(bad[-1]+(not .6 < c[i]/c[i-1] < 1.5))
    for i in range(201, n-120):
        if b[i][0][:7] == b[i-1][0][:7]: continue
        w = min(250, i)
        if st.median(x[4]*x[3] for x in b[i-60:i]) < 1e9: continue
        r = []
        for h in (120, 250):
            if i+h >= n or bad[i+h] != bad[i]: r.append(None); continue
            lo = min(min(x[2] or x[3], x[3]) for x in b[i+1:i+h+1])/c[i]-1; hi = max(max(x[1] or 0, x[3]) for x in b[i+1:i+h+1])/c[i]-1; r.append((lo <= -.3, lo <= -.5, hi >= .5, lo > -.3, c[i+h]/c[i]-1))
        o.append((b[i][0], k, math.sqrt((s[i+1]-s[i+1-w])/w), r))
    return o
def DA(C, F):
    with Pool(2) as pl: X = [x for r in pl.imap_unordered(da, [p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p], chunksize=20) for x in r if x[0] >= "2012"]; X += [x for r in pl.imap_unordered(da, glob.glob(os.path.join(F, "*.json")), chunksize=20) for x in r if x[0] < "2010-12"]
    MA = (("2012-17", "2012", "2018"), ("2018-21", "2018", "2022"), ("2022-25", "2022", "2026"), ("2001-10", "2000", "2011")); q = sorted(x[2] for x in X if "2012" <= x[0] < "2018"); T = [q[int(len(q)*z)] for z in (.2, .4, .6, .8)]; print("DA baris", len(X), "batas lima bagian gejolak harian", [f"{100*z:.1f}%" for z in T]); pr = lambda L, h, j: 100*sum(x[3][h][j] for x in L)/len(L)
    N = ("sempat -30%", "sempat -50%", "sempat +50%", "tidak pernah -30%")
    for h, w in ((0, 120), (1, 250)):
        for j in range(3):
            print(f"  {w} hari {N[j]:12s}", " | ".join(nm+" "+"/".join(f"{pr(L, h, j):.0f}" for g in range(5) if (L := [x for x in X if a <= x[0] < z and x[3][h] and bisect.bisect_right(T, x[2]) == g])) for nm, a, z in MA))
        for j, th, ar in ((0, 80, 1), (3, 90, -1), (1, 70, 1), (2, 70, 1)):
            best = None
            for v in [q[int(len(q)*z/50)] for z in range(1, 50)]:
                L = [x for x in X if MA[0][1] <= x[0] < MA[0][2] and x[3][h] and (x[2] >= v if ar > 0 else x[2] <= v)]
                if len(L) >= 100 and pr(L, h, j) >= th and (best is None or len(L) > best[0]): best = (len(L), v)
            if best:
                o = []
                for nm, a, z in MA:
                    L = [x for x in X if a <= x[0] < z and x[3][h] and (x[2] >= best[1] if ar > 0 else x[2] <= best[1])]; B = [x for x in X if a <= x[0] < z and x[3][h]]; o.append(f"{nm} n{len(L)} {pr(L, h, j):.0f}% (biasa {pr(B, h, j):.0f})" if L else nm+" n0")
                print(f"     AMBANG {w} hari {N[j]} G {'>=' if ar > 0 else '<='} {100*best[1]:.1f}%:", " | ".join(o)); y = defaultdict(list); [y[x[0][:4]].append(x[3][h][j]) for x in X if x[3][h] and (x[2] >= best[1] if ar > 0 else x[2] <= best[1])]; print("        per tahun mulai", " ".join(f"{a}:{100*st.fmean(v):.0f}" for a, v in sorted(y.items())))
            else: print(f"     {w} hari {N[j]}: tidak ada ambang")
def db(a):
    p, LS = a; k = os.path.basename(p)[:-4]; b = []
    for r in csv.DictReader(open(p, encoding="utf-8")):
        try: b.append((r["date"], *[float(r[q] or 0) for q in ("high", "low", "close", "previous", "volume", "value", "bid", "offer", "listed_shares")]))
        except ValueError: pass
    b = [x for x in b if x[0] <= "2026-12-21" and x[3] > 0 and x[4] > 0]; n = len(b); g = [x[3]/x[4]-1 for x in b]; K = [1.0]; [K.append(K[-1]*(1+x)) for x in g[1:]]; s = [0.0, 0.0]; E = []; D = []; la = {}; md = 0
    for i in range(1, n): s.append(s[-1]+math.log(max(b[i][1], b[i][3], b[i][4])/min(b[i][2] or 9e9, b[i][3], b[i][4]))**2)
    A = [x[5] > 0 and x[3] == x[1] and x[8] == 0 and x[7] > 0 and g[i] >= .095 for i, x in enumerate(b)]; Z = [x[5] > 0 and x[3] <= (x[2] or x[3]) and x[7] == 0 and x[8] > 0 and g[i] <= -.045 for i, x in enumerate(b)]; f = lambda i: tuple((b[i+w][0], K[i+w]/K[i]-1) if i+w < n else None for w in (60, 120, 250))
    def cat(nm, i):
        if i-la.get(nm, -99) >= 60: la[nm] = i; E.append((b[i][0], k, nm, f(i)))
    if n and LS.get(k, "0") >= "2020-01-02" and b[0][0][:7] == LS[k][:7]:
        i = next((i for i in range(1, min(60, n)) if b[i][5] and A[i-1] and not A[i]), None)
        if i: cat("IPO lepas ARA", i)
    for i in range(61, n):
        if i % 5 == 1 or not md: md = st.median(x[6] for x in b[i-60:i])
        if md < 1e9 or not b[i][5]: continue
        if i % 10 == 0: D.append((b[i][0], f(i)))
        v20 = sum(x[5] for x in b[i-19:i+1])/20; sg = math.sqrt(.3*(s[i+1]-s[i-4])/5+.4*(s[i+1]-s[i-19])/20+.3*(s[i+1]-s[i-59])/60)
        if .07 <= g[i] and b[i][5] >= 5*v20: cat("lonjakan", i)
        if .15 <= g[i] and b[i][5] < 5*v20: cat("naik >=15%, volume <5x", i)
        if A[i]: cat("terkunci ARA", i)
        if Z[i]: cat("terkunci ARB", i)
        if .4 <= b[i][4]/b[i-1][3] <= .97 and b[i][9] < 1.9*max(1, b[i-1][9]): cat("ex rights", i)
        if sg >= .09 and s[i+1]-s[i] >= .04: cat("radar gerak besar", i)
        if g[i-1] is not None and K[i]/K[i-60] >= 2: cat("sudah naik 2x dalam 60 hari", i)
    return E, D
def DB(F, SC, J):
    LS = {r["code"]: r["listing_date"] for r in csv.DictReader(open(SC, encoding="utf-8"))}; W = timezone(timedelta(hours=7)); r = json.load(open(J))["chart"]["result"][0]; ih = [(datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"), c) for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c]; T = [x[0] for x in ih]; I = lambda t: ih[bisect.bisect_right(T, t)-1][1]; MS = lambda t: 0 if t < "2022" else 1 if t < "2024" else 2
    with Pool(1) as pl: R = pl.map(db, [(p, LS) for p in glob.glob(os.path.join(F, "*.csv"))], chunksize=20)
    lw = lambda t, y: (1+y[1])/(I(y[0])/I(t))-1; B = defaultdict(list); [B[j, x[0][:7]].append(lw(x[0], x[1][j])) for r in R for x in r[1] for j in range(3) if x[1][j]]; A = defaultdict(list); [A[e[2]].append(e) for r in R for e in r[0]]; print("DB")
    for nm, L in A.items():
        for j, w in enumerate((60, 120, 250)):
            o = []; al = []
            for m in range(3):
                q = [(lw(e[0], e[3][j]), e) for e in L if MS(e[0]) == m and e[3][j]]
                if len(q) < 5: o.append(f"n{len(q)}"); continue
                bb = 100*st.fmean(sum(v < 0 for v in B[j, e[0][:7]])/len(B[j, e[0][:7]]) for _, e in q if B[j, e[0][:7]]); o.append(f"n{len(q)} kalah {100*sum(x < 0 for x, _ in q)/len(q):.0f}% ({bb:.0f}) tengah {100*st.median(x for x, _ in q):+.0f}% | sendiri turun {100*sum(e[3][j][1] < 0 for _, e in q)/len(q):.0f}%"); al.append((100*sum(x < 0 for x, _ in q)/len(q), bb, len(q)))
            print("  ", "LOLOS" if len(al) == 3 and all(a >= 75 and a-u >= 12 and c >= 30 for a, u, c in al) else "     ", f"{nm:28s} {w:3d} hari", " || ".join(o))
if __name__ == "__main__": DA(*sys.argv[2:4]) if sys.argv[1] == "DA" else DB(*sys.argv[2:5])

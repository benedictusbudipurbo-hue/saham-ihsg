# PROTOKOL_niche2.txt I. python uji_broker_lq45.py <idx_raw_data.zip>  (Figshare 28771079, lokal saja)
import csv, io, math, statistics as st, sys, zipfile
from collections import defaultdict
z = zipfile.ZipFile(sys.argv[1]); N = defaultdict(lambda: defaultdict(dict)); P = defaultdict(list)
for x in z.namelist():
    if "/broker_summary/csv/" in x and x.endswith(".csv"):
        for r in csv.DictReader(io.StringIO(z.read(x).decode())):
            d = N[r["Ticker"]][r["Date"]]; d[r["BrokerCode"]] = d.get(r["BrokerCode"], 0)+float(r["BuySellLot"])*100
for r in csv.DictReader(io.StringIO(z.read([x for x in z.namelist() if "/historical/" in x and x.endswith(".csv")][0]).decode())): P[r["Ticker"]].append((r["Date"], float(r["Open"]), float(r["High"]), float(r["Low"]), float(r["Close"]), float(r["Volume"])))
ASING = set("AK BK KZ RX ZP YU CG DP MS ML CS GW".split()); RITEL = set("YP PD XL CC NI KK XC".split())
hari = sorted({x[0] for v in P.values() for x in v}); ih = {t: i for i, t in enumerate(hari)}; print(len(P), "saham", len(hari), "hari; broker tampil", sum(len(d) for k in N for d in N[k].values())//sum(len(N[k]) for k in N))
X = defaultdict(list)                     # (ciri, hasil) -> (tanggal, saham, nilai ciri, hasil)
for k, b in P.items():
    b.sort(); T = [x[0] for x in b]
    for i in range(20, len(b)-1):
        o = b[i+1][1]
        if not o: continue
        F = {"harga": b[i][4]/b[i-5][4]-1}
        for w in (1, 5, 10, 20):
            s = defaultdict(float); v = sum(x[5] for x in b[i-w+1:i+1])
            for x in b[i-w+1:i+1]:
                for q, n in N[k].get(x[0], {}).items(): s[q] += n
            if not v or not s: continue
            u = sorted(s.values()); bl, jl = [n for n in u if n > 0], [-n for n in u if n < 0]
            F["asing", w] = sum(n for q, n in s.items() if q in ASING)/v; F["ritel", w] = sum(n for q, n in s.items() if q in RITEL)/v
            F["besar1", w] = ((bl[-1] if bl else 0)-(jl[0] if jl else 0))/v; F["besar3", w] = (sum(bl[-3:])-sum(sorted(jl)[-3:]))/v; F["jumlah", w] = (len(bl)-len(jl))/len(u)
        for h in (1, 5, 10, 20):
            if i+h < len(b):
                for c, a in F.items(): X[c, h].append((T[i], k, a, b[i+h][4]/o-1))
def t_ic(L, h):
    g = defaultdict(list); [g[x[0]].append(x) for x in L]; I = defaultdict(list)
    for t, v in g.items():
        if len(v) < 20: continue
        rk = lambda y: {q: n for n, q in enumerate(sorted(range(len(v)), key=lambda q: y(v[q])))}
        a, b = rk(lambda q: q[2]), rk(lambda q: q[3]); m = (len(v)-1)/2; I[ih[t]//max(5, h)].append(sum((a[q]-m)*(b[q]-m) for q in range(len(v)))/sum((q-m)**2 for q in range(len(v))))
    w = [st.fmean(q) for q in I.values()]; return (st.fmean(w), st.fmean(w)/(st.stdev(w)/math.sqrt(len(w))), len(w)) if len(w) > 2 else (0, 0, 0)
def ujung(L):
    g = defaultdict(list); [g[x[0]].append(x) for x in L]; U, D = [], []
    for t, v in g.items():
        v.sort(key=lambda x: x[2]); m = st.fmean(x[3] for x in v); D += [x[3]-m for x in v[:5]]; U += [x[3]-m for x in v[-5:]]
    return f"5 terbawah {100*st.fmean(D):+.2f}% ({100*sum(x > 0 for x in D)/len(D):.0f}% menang) 5 teratas {100*st.fmean(U):+.2f}% ({100*sum(x > 0 for x in U)/len(U):.0f}%)"
for c in sorted({q[0] for q in X}, key=str):
    for h in (1, 5, 10, 20):
        L = X[c, h]; A, B = [x for x in L if x[0] < "2024-04"], [x for x in L if x[0] >= "2024-04"]; a, b = t_ic(A, h), t_ic(B, h)
        ok = a[1]*b[1] > 0 and abs(a[1]) >= 2.5 and abs(b[1]) >= 2
        print(f"{'OK' if ok else '--'} {str(c):16s} {h:2d} hr | CARI IC {a[0]:+.3f} t {a[1]:+.1f} | BUKTI IC {b[0]:+.3f} t {b[1]:+.1f} | {ujung(A)} | BUKTI {ujung(B)}")

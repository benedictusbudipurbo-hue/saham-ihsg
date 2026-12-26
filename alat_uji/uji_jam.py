# PROTOKOL_jam.txt. python uji_jam.py bei <harga bei> <cache/tgl> | luar <folder bukaluar>
import csv, glob, json, os, statistics as st, sys
from bisect import bisect_right
from collections import defaultdict
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_jualbuka import muat, fr
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 2 and st.stdev(d) else 0
BT = [-.10, -.05, -.02, -1e-6, 1e-6, .02, .05, .10, .20]; NM = ["turun >=10%", "turun 5-10%", "turun 2-5%", "turun <2%", "tetap", "naik <2%", "naik 2-5%", "naik 5-10%", "naik 10-20%", "naik >=20%"]; AKHIR = {"SS": "2010-03-31", "SR": "2017-06", "QA": "2024"}
def kel(r): return bisect_right(BT, r) if r > 0 else sum(r > b+1e-9 for b in BT)
def saham(a):
    b = muat(a); n = len(b); O = defaultdict(lambda: [0]*7); D = []
    X = {r["date"]: float(r["value"] or 0)/float(r["volume"]) for r in csv.DictReader(open(a[0])) if float(r["volume"] or 0)} if a[0] else {}
    if n < 90: return D
    C = [x[4]*x[7] for x in b]
    for i in range(61, n-1):
        x, y = b[i], b[i+1]
        if not x[5] or not y[5] or not y[1] or y[2] == y[3]: continue
        r = C[i]/C[i-1]-1
        if not -.36 < r < .36 or st.median(z[6] for z in b[i-59:i+1]) < 1e9: continue
        L = r >= .07 and x[5] >= 5*sum(z[5] for z in b[i-19:i+1])/20; o, c = y[1], y[4]; w = X.get(y[0], 0); of = y[8] if y[8] >= c else c+fr(c)
        D.append((y[0], 10 if L else kel(r), c/o-1, o/of-1 if a[0] else None, (o-fr(o))/c-1, w/c-1 if y[3]*.999 <= w <= y[2]*1.001 else None, C[i+3]/(o*y[7])-1 if i+3 < n else None, C[i+5]/(o*y[7])-1 if i+5 < n else None))
    return D
def luar(p):
    k = os.path.basename(p)[:-5].rsplit(".", 1)[-1]; b = json.load(open(p)); O = []; z = AKHIR.get(k, "9")
    for i in range(61, len(b)-1):
        t, o, h, l, c, v = b[i+1]
        if t < "2005" or t > z or not v or not b[i][5]: continue
        ps = b[i][4]; r = ps/b[i-1][4]-1; O.append((k, t, kel(r) if -.36 < r < .36 else None, o == ps or o == c or not l*.999 <= o <= h*1.001, c/o-1))
    return O
def bulan(G, j=1):
    D = defaultdict(list); [D[g[0][:7]].append(g[j]) for g in G]; return [f(v) for _, v in sorted(D.items()) if len(v) >= 3]
if __name__ == "__main__":
    if sys.argv[1] == "bei":
        FB, C = sys.argv[2:4]
        with Pool(3) as p:
            E = [x for r in p.imap_unordered(saham, [(q, os.path.join(C, os.path.basename(q)[:-4]+"_15th.json")) for q in glob.glob(os.path.join(FB, "*.csv"))], chunksize=12) for x in r]
            E += [x for r in p.imap_unordered(saham, [("", q) for q in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in q], chunksize=12) for x in r if "2015" <= x[0] < "2020"]
        MS = (("2015", "2020"), ("2020", "2022"), ("2022", "2024"), ("2024", "9")); K = defaultdict(list); [K[x[1]].append(x) for x in E]
        for k in range(11):
            X = K[k]; m = [[x for x in X if a <= x[0] < z] for a, z in MS]; p = [100*f(x[2] for x in v) for v in m]; t = tt(bulan([(x[0], x[2]) for x in X])); md = 100*st.median(x[2] for x in X); s = -1 if t < 0 else 1
            B = [x for x in X if x[0] >= "2020"]; kb = [100*f(x[3] for x in v) for v in m[1:]]; kj = [100*f(x[4] for x in v) for v in m[1:]]
            beli = s < 0 and min(kb) > 0; jual = s < 0 and min(kj) > 0; ok = abs(t) >= 4 and all(s*q > 0 for q in p) and s*md > 0 and (beli or jual); w = [x[5] for x in B if x[5] is not None]
            print(f"{(NM+['(lonjakan)'])[k]:12s} n {len(X):6d} | buka->tutup {100*f(x[2] for x in X):+.2f}% tengah {md:+.2f} t {t:+.1f} turun {100*f(x[2] < 0 for x in X):.0f}/naik {100*f(x[2] > 0 for x in X):.0f}% masa {' '.join(f'{q:+.2f}' for q in p)} | hemat pembeli ketat {' '.join(f'{q:+.2f}' for q in kb)} | penjual ketat {' '.join(f'{q:+.2f}' for q in kj)} | rata transaksi/tutup {100*f(w):+.2f} | buka->hari 3 {100*f(x[6] for x in X if x[6] is not None):+.2f} hari 5 {100*f(x[7] for x in X if x[7] is not None):+.2f}", f"-> NYATA ({'pembeli ' if beli else ''}{'penjual' if jual else ''})" if ok else "")
    else:
        with Pool(3) as p: E = [x for r in p.imap_unordered(luar, glob.glob(os.path.join(sys.argv[2], "*.json")), chunksize=8) for x in r]
        J = defaultdict(lambda: [0, 0])
        for k, t, g, bu, r in E: J[k, t[:4]][0] += bu; J[k, t[:4]][1] += 1
        ok = {q for q, (a, b) in J.items() if a <= .4*b}
        for k in sorted({q[0] for q in ok}):
            Z = defaultdict(list); [Z[g].append((t, r)) for q, t, g, bu, r in E if q == k and g is not None and not bu and (q, t[:4]) in ok and abs(r) < .5]
            print(k, sum(q[0] == k for q in ok), "tahun |", " | ".join(f"{NM[g]} {100*f(x[1] for x in Z[g]):+.2f} (t {tt(bulan(Z[g])):+.1f}, {len(Z[g])})" for g in (0, 1, 2, 6, 7, 8, 9) if len(Z[g]) >= 100))

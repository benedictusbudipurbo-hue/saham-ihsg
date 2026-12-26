# PROTOKOL_jualbuka.txt. python uji_jualbuka.py <folder harga bei> <cache/tgl>
import csv, glob, json, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
f = st.fmean; HR = (1, 5, 10, 20, 60); fr = lambda p: 1 if p < 200 else 2 if p < 500 else 5 if p < 2000 else 10 if p < 5000 else 25
tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 2 and st.stdev(d) else 0
def muat(a):
    p, q = a; Y = [(x["t"], x.get("o") or 0, x.get("h") or x["c"], x.get("l") or x["c"], x["c"], x.get("v") or 0) for x in json.load(open(q)) if x.get("c")] if os.path.exists(q) else []
    b = []; g = 1.0; U = {x[0]: x[1]/x[4] for x in Y}
    if p:
        for r in csv.DictReader(open(p)):
            z = lambda k: float(r[k] or 0); c = z("close")
            if not c: continue
            if b and z("previous") and abs(z("previous")/b[-1][4]-1) > .001: g *= b[-1][4]/z("previous")
            v = z("volume"); o = z("open"); h, l = (z("high") or c, z("low") or c) if v else (c, c)
            if not o and v: u = U.get(r["date"], 0)*c; o = u if u and l*.999 <= u <= h*1.001 else 0
            b.append((r["date"], o, h, l, c, v/g, z("value"), g, z("offer")))
    else: b = [(t, o if l*.999 <= o <= h*1.001 else 0, h, l, c, v, v*c, 1.0, 0) for t, o, h, l, c, v in Y if "2014-06" <= t < "2020-04"]
    return b
def saham(a):
    b = muat(a); n = len(b); O = []; tr = -99
    if n < 90: return O
    C = [x[4]*x[7] for x in b]                       # harga tersambung
    for i in range(61, n-1):
        x, y = b[i], b[i+1]
        if not x[5] or not y[5] or not y[1]: continue
        r = C[i]/C[i-1]-1; L = .07 <= r < .36 and x[5] >= 5*sum(z[5] for z in b[i-19:i+1])/20
        if st.median(z[6] for z in b[i-59:i+1]) < 1e9: continue
        o = y[1]*y[7]; m = [C[i+h]/o-1 if i+h < n else None for h in HR]
        if any(v is not None and not -.95 < v < 9 for v in m): continue
        O.append(("H", y[0], m))
        for nm, k in (("L", i), ("P", i+40)):
            if nm == "L":
                if not L or i-tr < 10: continue
                tr = i
            else:
                if k >= n or not (.07 <= C[k]/C[k-1]-1 < .36 and b[k][5] >= 5*sum(z[5] for z in b[k-19:k+1])/20): continue
            j = [None if i+h >= n else -(C[i+h]/o-1) for h in HR]; bi = [None if i+h >= n else fr(y[1])/y[1]+.0025+.0015+((b[i+h][8] or b[i+h][4]+fr(b[i+h][4]))/b[i+h][4]-1)*(C[i+h]/o) for h in HR]
            O.append((nm, y[0], m, j, bi, y[2] == y[3], fr(y[1])/y[1], st.median(z[6] for z in b[i-59:i+1])))
    return O
if __name__ == "__main__":
    FB, C = sys.argv[1:3]; MS = (("2020", "2022"), ("2022", "2024"), ("2024", "9"))
    with Pool(3) as p:
        E = [x for r in p.imap_unordered(saham, [(q, os.path.join(C, os.path.basename(q)[:-4]+"_15th.json")) for q in glob.glob(os.path.join(FB, "*.csv"))], chunksize=12) for x in r]
        E0 = [x for r in p.imap_unordered(saham, [("", q) for q in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in q], chunksize=12) for x in r if x[1] < "2020"]
    for nm0, X in (("BEI 2020-26", E), ("Yahoo 2015-19, kotor", E0)):
        R = [defaultdict(list) for _ in HR]
        for x in X:
            if x[0] == "H": [R[k][x[1]].append(v) for k, v in enumerate(x[2]) if v is not None]
        R = [{t: f(v) for t, v in r.items() if len(v) >= 20} for r in R]
        for jn, lb in (("L", "LONJAKAN"), ("P", "palsu")):
            Z = [x for x in X if x[0] == jn]; print(f"\n{nm0} {lb}: {len(Z)} kejadian, terkunci satu harga {100*f(x[5] for x in Z):.0f}%")
            for k, h in enumerate(HR):
                G = [(x[1], x[2][k], x[2][k]-R[k][x[1]], *((0, 0) if x[5] else (x[3][k]-x[4][k], -(x[2][k]-R[k][x[1]])-x[6]-.009))) for x in Z if x[2][k] is not None and x[1] in R[k]]
                s = f"  {h:2d} hari: gerak {100*f(g[1] for g in G):+.1f}% tengah {100*st.median(g[1] for g in G):+.1f} turun {100*f(g[1] < 0 for g in G):.0f}% | lawan rata-rata {100*f(g[2] for g in G):+.1f} tengah {100*st.median(g[2] for g in G):+.1f}"
                if nm0[0] == "B":
                    for j, cr in ((3, "J1 beli lagi"), (4, "J2 pindah")):
                        D = defaultdict(list); [D[g[0][:7]].append(g[j]) for g in G]; t = tt([f(v) for _, v in sorted(D.items())]); v = sorted(g[j] for g in G); ms = [100*f([g[j] for g in G if a <= g[0] < z] or [0]) for a, z in MS]; tr = 100*f(v[:-max(1, len(v)//100)]); ok = f(v) > 0 and t >= 2.6 and min(ms) > 0 and st.median(v) > 0 and tr > 0
                        s += f" || {cr} bersih {100*f(v):+.2f} t {t:+.1f} tengah {100*st.median(v):+.2f} masa {' '.join(f'{q:+.1f}' for q in ms)} tanpa 1% {tr:+.2f} untung {100*sum(q > 0 for q in v)/len(v):.0f}%"+(" LAYAK" if ok else "")
                print(s)

# PROTOKOL_niche4.txt S dan T. python uji_batas.py cache/<tgl>
import glob, json, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from latihan import fraksi
def batas(p, t, atas):
    d = .35 if p <= 200 else .25 if p <= 5000 else .20
    if not atas: d = .10 if "2020-03-10" <= t < "2020-03-13" else .07 if "2020-03-13" <= t < "2023-06-05" else .15 if "2023-06-05" <= t < "2023-09-04" or t >= "2025-04-08" else d
    return d
def satu(p):
    try: b = [(x["t"], x["h"], x["l"], x["c"], x.get("v") or 0) for x in json.load(open(p)) if x.get("c") and x.get("h") and x.get("l") and "2014-06" <= x["t"] <= "2026-12-21"]
    except Exception: return [], []
    k = os.path.basename(p)[:-10]; o = []; lb = []; ra = rb = 0; c = [x[3] for x in b]
    for i in range(1, len(b)):
        t, h, l, cl, v = b[i]; r = cl/c[i-1]-1
        A = v > 0 and cl >= h*.9999 and r > .09 and (cl+fraksi(cl))/c[i-1]-1 > batas(c[i-1], t, 1)+1e-9 and r < .36
        B = v > 0 and cl <= l*1.0001 and r < -.04 and (cl-fraksi(cl*.999))/c[i-1]-1 < -batas(c[i-1], t, 0)-1e-9 and r > -.36
        ra = ra+1 if A else 0; rb = rb+1 if B else 0
        if i < 61 or t < "2015" or not v: continue
        nl = st.median(x[3]*x[4] for x in b[i-60:i])
        if nl < 1e9: continue
        lb.append((t, r > 0, r < 0, cl > sum(c[i-19:i+1])/20, cl > sum(c[i-49:i+1])/50))
        if i+2 >= len(b) or not b[i+1][4] or abs(b[i+1][3]/cl-1) > .36: continue
        w = [c[j]/c[j-1]-1 for j in range(i-59, i)]; sg = st.pstdev(w); y = b[i+1]; vr = v/(sum(x[4] for x in b[i-20:i])/20 or 1)
        o.append((t, 0 if sg < .02 else 1 if sg < .03 else 2 if sg < .05 else 3, ra, rb, vr, max(y[1], y[3])/cl-1, min(y[2], y[3])/cl-1, y[3]/cl-1, b[i+2][3]/y[3]-1, k))
    return o, lb
if __name__ == "__main__":
    C = sys.argv[1]
    with Pool(3) as pl: R = pl.map(satu, [f for f in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in f], chunksize=10)
    X = [y for r in R for y in r[0]]; L = defaultdict(lambda: [0]*5)
    for r in R:
        for t, *q in r[1]:
            z = L[t]; z[0] += 1
            for j, u in enumerate(q): z[j+1] += u
    ms = lambda t: 0 if t < "2020" else 1 if t < "2023" else 2
    F = (("sentuh +2%", lambda x: x[5] >= .02), ("sentuh -2%", lambda x: x[6] <= -.02), ("tutup naik", lambda x: x[7] > 0), ("tutup turun", lambda x: x[7] < 0)); D = defaultdict(lambda: [0]*5)
    for x in X:
        z = D[x[0], x[1]]; z[0] += 1
        for j, (_, f) in enumerate(F): z[j+1] += f(x)
    print("S. baris", len(X), "ARA", sum(x[2] > 0 for x in X), "ARB", sum(x[3] > 0 for x in X))
    V = (("semua", 0, 1e9), ("vol<1x", 0, 1), ("vol1-5x", 1, 5), ("vol>=5x", 5, 1e9))
    for nm, q in (("ARA", 2), ("ARB", 3)):
        for hr, a, z in (("1+", 1, 99), ("1", 1, 1), ("2", 2, 2), ("3+", 3, 99)):
            for vn, va, vz in V:
                M = [[x for x in X if a <= x[q] <= z and va <= x[4] < vz and ms(x[0]) == m] for m in range(3)]
                if any(len(m) < n for m, n in zip(M, (40, 25, 30))): continue
                s = []; ok = []
                for j, (fn, f) in enumerate(F):
                    P = [(100*sum(map(f, m))/len(m), 100*sum(D[x[0], x[1]][j+1]/D[x[0], x[1]][0] for x in m)/len(m)) for m in M]; s.append(fn+" "+"/".join(f"{u:.0f}" for u, _ in P)+" ("+"/".join(f"{w:.0f}" for _, w in P)+")")
                    if all(u >= (80 if j < 2 else 70) and u-w >= 10 for u, w in P): ok.append(fn)
                print(("LOLOS "+",".join(ok)+" " if ok else "      ")+f"{nm} hari {hr} {vn} n {'/'.join(str(len(m)) for m in M)} | "+" | ".join(s)+" | sesudah t+1 rata "+"/".join(f"{100*st.fmean(x[8] for x in m):+.1f}" for m in M))
    ih = [(x["t"], x["c"]) for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c") and "2014-06" <= x["t"] <= "2026-12-21"]; T = [t for t, _ in ih]; c = [v for _, v in ih]
    U = {"% saham naik": lambda i: L[T[i]][1]/L[T[i]][0], "% saham turun": lambda i: L[T[i]][2]/L[T[i]][0], "% di atas MA20": lambda i: L[T[i]][3]/L[T[i]][0], "% di atas MA50": lambda i: L[T[i]][4]/L[T[i]][0], "IHSG 1 hari": lambda i: c[i]/c[i-1]-1, "IHSG 5 hari": lambda i: c[i]/c[i-5]-1}
    I = [i for i in range(100, len(T)) if T[i] >= "2015" and L[T[i]][0] >= 50]; print("T. hari", len(I)); nl = 0
    for nm, f in U.items():
        W = {i: f(i) for i in I}; s = sorted(W[i] for i in I if T[i] < "2020")
        for q in (.02, .05, .1, .9, .95, .98):
            th = s[int(q*len(s))]; J = [i for i in I if (W[i] <= th if q < .5 else W[i] >= th)]
            for h in (1, 5, 10, 20, 60):
                P = []; B = []
                for m in range(3):
                    e = []; last = -999
                    for i in J:
                        if ms(T[i]) == m and i+h < len(T) and i-last >= h: e.append(c[i+h]/c[i]-1); last = i
                    P.append(e); B.append(100*st.fmean(c[i+h] > c[i] for i in I if ms(T[i]) == m and i+h < len(T)))
                if any(len(e) < n for e, n in zip(P, (15, 8, 8))): continue
                a = [100*sum(x > 0 for x in e)/len(e) for e in P]; nl += 1; up = all(u >= 75 and u-w >= 12 for u, w in zip(a, B)); dn = all(100-u >= 75 and w-u >= 12 for u, w in zip(a, B))
                if up or dn or min(u-w for u, w in zip(a, B)) >= 10 or min(w-u for u, w in zip(a, B)) >= 10: print(("LOLOS " if up or dn else "      ")+f"{nm} {'<=' if q < .5 else '>='} {th:.3f} -> IHSG {h} hari naik {'/'.join(f'{u:.0f}' for u in a)} (biasa {'/'.join(f'{u:.0f}' for u in B)}) n {'/'.join(str(len(e)) for e in P)} rata {'/'.join(f'{100*st.fmean(e):+.1f}' for e in P)}")
    print("aturan T diuji", nl)

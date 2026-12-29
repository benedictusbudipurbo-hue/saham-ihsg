# PROTOKOL_sebabcmry.txt. python uji_sebab.py <harga bei> <folder cache> [KODE] [SEJENIS,..]
import csv, glob, json, math, os, random, statistics as st, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca
f = st.fmean
def r2(a, b):
    try: return st.correlation(a, b)**2
    except st.StatisticsError: return 0
def regresi(X, y):
    X = [[1]+list(r) for r in X]; k = len(X[0]); A = [[sum(r[i]*r[j] for r in X) for j in range(k)]+[sum(r[i]*v for r, v in zip(X, y))] for i in range(k)]
    for i in range(k):
        p = max(range(i, k), key=lambda q: abs(A[q][i])); A[i], A[p] = A[p], A[i]
        for q in range(k):
            if q != i: z = A[q][i]/A[i][i]; A[q] = [u-z*w for u, w in zip(A[q], A[i])]
    b = [A[i][k]/A[i][i] for i in range(k)]; m = f(y); return 1-sum((v-sum(p*q for p, q in zip(b, r)))**2 for r, v in zip(X, y))/sum((v-m)**2 for v in y), b[1:]
def geser(a):
    x, y, n = a; R = random.Random(n); g = R.randrange(60, len(x)-60); return r2(x[g:]+x[:g], y)
def muat(a):
    b = [q for q in baca(a)[1] if q[2] > 0]; return a[1], b
if __name__ == "__main__":
    H, C = sys.argv[1:3]; K = sys.argv[3] if len(sys.argv) > 3 else "CMRY"; J = (sys.argv[4] if len(sys.argv) > 4 else "ICBP,INDF,MYOR,ULTJ").split(",")
    with Pool(3) as p:
        A = dict(p.map(muat, [("bei", os.path.basename(q)[:-4], H, "") for q in sorted(glob.glob(os.path.join(H, "*.csv")))], 8))
        T = [q[0] for q in A[K]]; P = {k: {q[0]: q[1] for q in b} for k, b in A.items() if len(b) > 250}; L20 = {t: T[i-20] for i, t in enumerate(T) if i >= 20}
        ram = [k for k, b in A.items() if len(b) > 250 and st.median(q[1]*q[2] for q in b) >= 1e9 and k != K]; F = {r["date"]: r for r in csv.DictReader(open(os.path.join(H, K+".csv")))}; ff = lambda t, k: float(F[t][k] or 0)
        kurs = json.load(open(os.path.join(C, "MAKRO_usd.json"))); U = {}; j = 0; w = None
        for t in T:
            while j < len(kurs) and kurs[j][0] <= t: w = kurs[j][1] or w; j += 1
            U[t] = w
        ge = lambda k, t: P[k][t]/P[k][L20[t]]-1 if t in P[k] and L20[t] in P[k] else None
        X = {"PASAR": [], "SEJENIS": [], "ASING": [], "RUPIAH": []}; y = []; tg = T[20:]
        for i, t in enumerate(T):
            if i < 20: continue
            y.append(ge(K, t)); X["PASAR"].append(st.median(v for v in (ge(k, t) for k in ram) if v is not None)); s = [v for v in (ge(k, t) for k in J) if v is not None]; X["SEJENIS"].append(f(s)); X["RUPIAH"].append(U[t]/U[L20[t]]-1)
            X["ASING"].append(sum(ff(u, "foreign_buy")-ff(u, "foreign_sell") for u in T[i-19:i+1])/sum(ff(u, "volume") for u in T[i-19:i+1]))
        x = [random.Random(1).gauss(0, 1) for _ in y]; print("periksa: diri sendiri", round(r2(y, y), 2), "acak", round(r2(x, y), 3))
        for nm, g in (("A. pada 20 hari yang SAMA", 0), ("B. 20 hari BERIKUTNYA", 20)):
            print(nm); yy = y[g:]
            for k, v in X.items():
                v = v[:len(yy)]; u = r2(v, yy); z = p.map(geser, [(v, yy, n) for n in range(1000)], 50); print(f"  {k:8s} menjelaskan {100*u:5.1f}% (arah {'+' if st.correlation(v, yy) > 0 else '-'}) | kebetulan tengah {100*st.median(z):.1f}%, di atas {100*f(q < u for q in z):.1f}% geseran")
            u, b = regresi(list(zip(*[v[:len(yy)] for v in X.values()])), yy); print(f"  BERSAMA {100*u:.1f}% | "+" ".join(f"{k} {q:+.2f}" for k, q in zip(X, b)))
        print("  tiap tahun, PASAR/SEJENIS/ASING:", " | ".join(f"{q}: "+"/".join(f"{100*r2([v for v, t in zip(X[k], tg) if t[:4] == q], [v for v, t in zip(y, tg) if t[:4] == q]):.0f}" for k in ("PASAR", "SEJENIS", "ASING")) for q in ("2022", "2023", "2024", "2025", "2026")))
    lap = lambda k: json.load(open(os.path.join(C, k+"_fund.json"))).get("lap") or {}
    print("C. harga dan laba"); l = lap(K); q = json.load(open(os.path.join(C, K+"_kuartal2.json"))); ls = 7934683000.0 if K == "CMRY" else None
    for t in sorted(l):
        if l[t].get("NetIncome") and l[t].get("OrdinarySharesNumber"):
            h = [d for d in T if d[:4] == t]
            if h: e = l[t]["NetIncome"]/l[t]["OrdinarySharesNumber"]; print(f"  {h[-1]} harga {P[K][h[-1]]:.0f} laba/lembar {e:.0f} kelipatan {P[K][h[-1]]/e:.1f}")
    print("D. laba naik, harga diam")
    for th in (2024, 2025, 2026):
        G = {"diam": [], "naik": [], "semua": []}; N = []
        for k, b in A.items():
            i = next((i for i, v in enumerate(b) if v[0] >= f"{th}-05-01"), None)
            if i is None or i < 240 or b[i][0] > f"{th}-05-20" or st.median(v[1]*v[2] for v in b[i-60:i]) < 1e9 or i+20 >= len(b): continue
            h = [b[min(len(b)-1, i+n)][1]/b[i][1]-1 for n in (120, 240)]; G["semua"].append(h)
            try: a = lap(k)
            except OSError: continue
            u, v = (a.get(str(z), {}).get("NetIncome") or 0 for z in (th-2, th-1)); d = b[i][1]/b[i-240][1]-1
            if u > 0 and v >= 1.2*u:
                if -.2 <= d <= .05: G["diam"].append(h); N.append(k)
                elif d > .05: G["naik"].append(h)
        print(f"  Mei {th}: "+" | ".join(f"{k} n {len(v)} 120h {100*f(z[0] for z in v):+.1f} (tengah {100*st.median(z[0] for z in v):+.1f}) 240h {100*f(z[1] for z in v):+.1f} ({100*st.median(z[1] for z in v):+.1f})" for k, v in G.items() if v), "| CMRY termasuk" if "CMRY" in N else "")

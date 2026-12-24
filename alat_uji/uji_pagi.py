# PROTOKOL_niche3.txt Q. python uji_pagi.py cache/<tgl> <folder global> [geser hari]
import bisect, glob, json, math, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from latihan import fraksi
SR = "SPY EIDO EEM TLK FCX GDX VALE BTU XLE USO".split(); NF = len(SR)+2; LAM = 30.0
def muat_g(G, geser):
    o = []
    for s in SR:
        g = json.load(open(os.path.join(G, s+".json"))); T = [x[0] for x in g]; c = [x[3] for x in g]; r = [0]+[c[i]/c[i-1]-1 for i in range(1, len(c))]; sg = [None]*len(c); s1 = s2 = 0
        for i in range(len(c)):
            s1 += r[i]; s2 += r[i]**2
            if i >= 60: s1 -= r[i-60]; s2 -= r[i-60]**2; sg[i] = math.sqrt(max(1e-12, s2/60-(s1/60)**2))
        o.append((T, c, sg))
    return o
def semalam(GL, t0, t1, geser=0):
    f = []
    for T, c, sg in GL:
        a, z = bisect.bisect_left(T, t0)-1, bisect.bisect_left(T, t1)-1; a -= geser; z -= geser
        f.append(max(-5, min(5, (c[z]/c[a]-1)/sg[a]/math.sqrt(z-a))) if a >= 61 and z > a and sg[a] else 0.0)
    return f
def solusi(A, b):
    n = len(b); M = [A[i][:]+[b[i]] for i in range(n)]
    for i in range(n):
        p = M[i][i]
        for j in range(i+1, n):
            q = M[j][i]/p
            if q:
                for k in range(i, n+1): M[j][k] -= q*M[i][k]
    x = [0]*n
    for i in range(n-1, -1, -1): x[i] = (M[i][n]-sum(M[i][k]*x[k] for k in range(i+1, n)))/M[i][i]
    return x
def satu(a):
    p, G, geser = a; k = os.path.basename(p)[:-10]; GL = muat_g(G, geser)
    if k == "IHSG": b = [(x[0], x[1], x[2], 1e12) for x in json.load(open(os.path.join(G, "JKSE.json")))]
    else:
        try: b = [(x["t"], x["o"], x["c"], (x.get("v") or 0)*x["c"]) for x in json.load(open(p)) if x.get("c") and x.get("o")]
        except Exception: return []
    b = [x for x in b if "2013" <= x[0] <= "2026-12-21"]
    if len(b) < 700 or st.quantiles([x[3] for x in b], n=20)[14] < 1e10: return []
    r = [0]+[b[i][2]/b[i-1][2]-1 for i in range(1, len(b))]; R = []
    for i in range(61, len(b)):
        if not b[i][3] or abs(r[i]) > .36: continue
        sg = st.pstdev(r[i-60:i])
        if sg < .004 and k != "IHSG" or sg <= 0: continue
        R.append((i, semalam(GL, b[i-1][0], b[i][0], geser)+[max(-4, min(4, r[i-1]/sg)), 1.0], max(-4, min(4, r[i]/sg)), sg))
    out = []; w = None; BL = []                      # blok 60 baris berisi jumlah kuadrat
    for s in range(0, len(R), 60):
        ch = R[s:s+60]
        if len(BL) >= 9:
            A = [[sum(q[0][i][j] for q in BL[-13:])+(LAM if i == j and i < NF-1 else 0) for j in range(NF)] for i in range(NF)]; w = solusi(A, [sum(q[1][i] for q in BL[-13:]) for i in range(NF)])
            for i, f, y, sg in ch:
                if b[i][0] >= "2016" and st.median(x[3] for x in b[i-60:i]) >= 1e10:
                    o = b[i][1]; m = fraksi(o)/o if k != "IHSG" else 0
                    out.append((b[i][0], k, sum(u*v for u, v in zip(w, f)), r[i], b[i][2]/o-1, m, o/b[i-1][2]-1))
        X = [[0.0]*NF for _ in range(NF)]; Y = [0.0]*NF
        for _, f, y, _ in ch:
            for i, u in enumerate(f):
                if u:
                    Y[i] += u*y; q = X[i]
                    for j, v in enumerate(f): q[j] += u*v
        BL.append((X, Y))
    return out
if __name__ == "__main__":
    C, G = sys.argv[1:3]; geser = int(sys.argv[3]) if len(sys.argv) > 3 else 0; fs = [(f, G, geser) for f in glob.glob(os.path.join(C, "*_15th.json"))]
    with Pool(3 if len(sys.argv) < 4 else 2) as pl: X = [y for r in pl.imap_unordered(satu, fs, chunksize=6) for y in r]
    MS = (("2016", "2020"), ("2020", "2023"), ("2023", "2027")); print("geser", geser, "baris", len(X), "saham", len({x[1] for x in X}))
    def baris(L, ar):
        if len(L) < 5: return f"n {len(L)}"
        g = [x for x in L if x[3]]; n = [ar*x[4]-.004-(x[5] if ar > 0 else 0) for x in L]
        return f"n {len(L):5d} {len({x[0] for x in L}):3d} tgl {len({x[1] for x in L}):3d} sh tepat {100*sum(ar*x[3] > 0 for x in g)/max(1, len(g)):.0f}% (ketat {100*sum(ar*x[3] > 0 for x in L)/len(L):.0f}) rata {100*st.fmean(x[3] for x in L):+.1f}% | buka {100*st.fmean(x[6] for x in L):+.1f}%, dari buka searah {100*sum(ar*x[4] > 0 for x in L)/len(L):.0f}% bersih {100*st.fmean(n):+.2f}%"
    for nm, o in (("SAHAM", lambda x: x[1] != "IHSG"), ("IHSG", lambda x: x[1] == "IHSG")):
        for ar in (1, -1):
            pilih = None
            for th in (.2, .3, .4, .5, .6, .8, 1.0):
                M = [[x for x in X if o(x) and a <= x[0] < z and ar*x[2] >= th] for a, z in MS]; g = [x for x in M[0] if x[3]]
                if pilih is None and len(M[0]) >= 100 and sum(ar*x[3] > 0 for x in g)/len(g) >= .75: pilih = th
                if not geser or pilih == th: print(f"{'>>' if pilih == th else '  '} {nm} {'NAIK ' if ar > 0 else 'TURUN'} >= {th}: "+" || ".join(baris(m, ar) for m in M))
    if not geser: json.dump(X, open(os.path.join(G, "pagi.json"), "w"))

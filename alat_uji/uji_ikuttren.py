# PROTOKOL_ikuttren.txt. panel sama seperti uji_duamesin.py: python uji_ikuttren.py panel <pkl> luar <div,div> <folder...> ; python uji_ikuttren.py uji <pkl...>
# env: SAHAM=20 DEKAT=.98 MA=200 BIAYA=.005 UNDI=3 TANPA=0
import glob, json, math, os, pickle, random, statistics as st, sys, time
from bisect import bisect_left
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import uji_duamesin as D
from uji_modalpemegang import baca, AKHIR
f = st.fmean; tt = D.tt; NS = int(os.environ.get("SAHAM", 20)); DK = float(os.environ.get("DEKAT", .98)); MA = os.environ.get("MA", "200"); JM = {"150": 1, "200": 2, "250": 3}[MA]; B = D.B; UNDI = int(os.environ.get("UNDI", 3)); TANPA = int(os.environ.get("TANPA", 0)); KAS = .002
def saham(z):
    """{bulan: (ciri/None, hasil bulan berikutnya)}; ciri = (tutup/tertinggi 250, /MA150, /MA200, /MA250, transaksi)"""
    a, dv = z; m, b = baca(a); ak = AKHIR.get(m, "9"); b = [q for q in b if q[0] <= ak]; n = len(b); O = {}
    if n < 300: return m, a[1], O
    T = [q[0] for q in b]; c = [q[1] for q in b]; w = [q[1]*q[2] for q in b]; X = [1.0]*n; dd = defaultdict(float); C = [0.0]
    for x in c: C.append(C[-1]+x)
    for t, u in dv:
        j = bisect_left(T, time.strftime("%Y-%m-%d", time.gmtime(t+25200)))
        if 0 < j < n and 0 < u < c[j-1]*.6: dd[j] += u
    r = [0.0]+[c[i]/c[i-1]-1 for i in range(1, n)]
    for i in range(1, n): X[i] = X[i-1]*(1+dd.get(i, 0)/c[i])
    E = [i for i in range(n-1) if T[i][:7] != T[i+1][:7]]+[n-1]
    for q in range(len(E)-1):
        e, g = E[q], E[q+1]; i = e-1; h = c[g]/c[e]*X[g]/X[e]-1 if all(-.6 <= x <= 1.5 for x in r[e+1:g+1]) else 0.0; F = None
        if e >= 251:
            ly = sum(x > 0 for x in w[i-59:i+1]) >= 45 and all(-.6 <= x <= 1.5 for x in r[i-248:i+1]); tr = st.median(w[i-59:i+1]) if ly and (m != "ID" or st.median(w[i-59:i+1]) >= 1e9) else 0
            F = (c[i]/max(c[i-249:i+1]),)+tuple(c[i]*k/(C[i+1]-C[i+1-k]) for k in (150, 200, 250))+(tr,)
        O[T[e][:7]] = (F, h)
    return m, a[1], O
def siap(P, benih=0):
    """[(bulan, {semua saham: ciri}, {boleh dibeli}, {hasil})]"""
    K = sorted(P); g = K[:]
    if benih: random.Random(benih).shuffle(g)
    M = dict(zip(K, g)); L = []
    for t in sorted({t for x in P.values() for t in x}):
        w = {k: P[M[k]][t][0] for k in K if t in P[k] and P[k][t][0] and t in P[M[k]] and P[M[k]][t][0]}; o = sorted((k for k in w if P[k][t][0][4] > 0), key=lambda k: (P[k][t][0][4], k)); o = o[len(o)//3:]
        if len(o) < 17: continue
        L.append((t, w, {k: P[k][t][0][4] for k in o}, {k: x[t][1] for k, x in P.items() if t in x}))
    return L
def tren(L, buang=(), jasa=None):
    v = {}; kas = 1.0; o = {}; info = []
    for t, w, bl, h in L:
        awal = kas+sum(v.values())
        for k in list(v):
            if k in w and w[k][JM] < 1: kas += v.pop(k)*(1-B)
        for k in sorted((k for k in bl if w[k][0] >= DK and w[k][JM] >= 1 and k not in v and k not in buang), key=lambda k: (-bl[k], k)):
            if len(v) >= NS or kas <= 1e-9: break
            x = min(kas, awal/NS); v[k] = x*(1-B); kas -= x
        info.append((len(v), kas/awal))
        for k in v:
            if jasa is not None: jasa[k] += v[k]/awal*h.get(k, 0)
            v[k] *= 1+h.get(k, 0)
        kas *= 1+KAS; o[t] = (kas+sum(v.values()))/awal-1
    return o, info
def satu(a):
    p, m, b = a; L = siap(pickle.load(open(p, "rb"))[m], b)
    if len(L) < 48: return m, b, None, None
    bg = ()
    if TANPA: js = defaultdict(float); tren(L, (), js); bg = set(sorted(js, key=lambda k: -js[k])[:TANPA])
    T, inf = tren(L, bg); A = D.jalan([(t, {k: 0 for k in bl}, h) for t, w, bl, h in L], "A", L[0][0]); p1 = 1-f(x[1] for x in inf)
    return m, b, {"T": T, "A": A, "K": {t: p1*x+(1-p1)*KAS for t, x in A.items()}}, (f(x[0] for x in inf), f(x[1] for x in inf))
if __name__ == "__main__":
    if sys.argv[1] == "panel":
        p, jn, dv, *a = sys.argv[2:]
        def div(k):
            for d in dv.split(","):
                q = os.path.join(d, ("s_" if jn == "luar" else "")+k+".json")
                if os.path.exists(q): return json.load(open(q)) or []
            return []
        if jn == "luar": A = [(jn, os.path.basename(q)[2:-5], x, "") for x in a for q in glob.glob(os.path.join(x, "s_*.json")) if not os.path.basename(q).startswith("s__")]
        elif jn == "indo": A = [(jn, k, a[0], a[1]) for k in sorted({os.path.basename(q)[:-5] for q in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(q)[:-10] for q in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in q})]
        else: A = [(jn, os.path.basename(q)[:-4], a[0], "") for q in sorted(glob.glob(os.path.join(a[0], "*.csv")))]
        G = defaultdict(dict)
        with Pool(3) as q: [G[m].__setitem__(k, O) for m, k, O in q.imap_unordered(saham, [(x, div(x[1])) for x in A], 8) if O]
        pickle.dump(dict(G), open(p, "wb")); print({m: len(x) for m, x in G.items()})
    else:
        BR = ("NS", "BK", "SI", "KS", "JO", "WA", "IS", "SA"); A = [(p, m, b) for p in sys.argv[2:] for m in pickle.load(open(p, "rb")) if "baru" not in p or m in BR for b in range(UNDI+1)]
        with Pool(3) as q: H = q.map(satu, A, 1)
        R = {m: r for m, b, r, _ in H if b == 0 and r}; I = {m: i for m, b, r, i in H if b == 0 and r}; U = {}
        for m, r in sorted(R.items()): U[m] = {c: D.ukur(r[c]) for c in "TKA"}; print(f"{m} {min(r['A'])}..{max(r['A'])} saham {I[m][0]:.0f} kas {100*I[m][1]:.0f}% "+" | ".join(f"{c} {100*u['th']:+.1f}%/th dalam {100*u['dd']:.0f} tahun rugi {u['rugi']}/{u['nth']} 3th rugi {100*u['j3']:.0f}% 3th>4% {100*u['dep']:.0f}%" for c, u in U[m].items()))
        n = len(U)
        for c in "AK": y, M = D.beda(R, "T", c); h = len(y)//2; print(f"T-{c} {100*f(y):+.1f}%/th t {tt(y):+.2f} tahun+ {sum(x > 0 for x in y)}/{len(y)} paruh {100*f(y[:h]):+.1f}/{100*f(y[h:]):+.1f} bursa+ {sum(x > 0 for x in M.values())}/{n} "+" ".join(f"{m}{100*x:+.1f}" for m, x in M.items()))
        for c in "AK": print(f"lawan {c}: terdalam lebih dangkal {sum(u['T']['dd'] > u[c]['dd'] for u in U.values())}/{n} | 3th rugi <= {sum(u['T']['j3'] <= u[c]['j3'] for u in U.values())}/{n} | rata terdalam T {100*f(u['T']['dd'] for u in U.values()):.0f} {c} {100*f(u[c]['dd'] for u in U.values()):.0f}")
        if UNDI: print("undian T-A:", " ".join(f"{100*f(D.beda({m: r for m, q, r, _ in H if q == b and r}, 'T', 'A')[0]):+.1f}" for b in range(1, UNDI+1)))
        if n == 1: print("per tahun T|A:", " ".join(f"{y} {100*(x-1):+.0f}|{100*(u['A']['tahun'][y]-1):+.0f}" for u in U.values() for y, x in u["T"]["tahun"].items()))

# PROTOKOL_duamesin.txt
# python uji_duamesin.py panel <pkl> luar <div,div> <folder...> | indo <div> <cache> <lama> | bei <div> <harga bei>
# python uji_duamesin.py uji <pkl...>   (BIAYA=0.005 RAMAI=1 TANPA=10 PORSI=.5 UNDI=5)
import glob, json, math, os, pickle, random, statistics as st, sys, time
from bisect import bisect_left
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, AKHIR
f = st.fmean; B = float(os.environ.get("BIAYA", .005)); W = float(os.environ.get("PORSI", .5)); RAMAI = os.environ.get("RAMAI"); TANPA = int(os.environ.get("TANPA", 0)); UNDI = int(os.environ.get("UNDI", 5))
tt = lambda s: f(s)/st.stdev(s)*len(s)**.5 if len(s) > 2 and st.stdev(s) else 0
def saham(z):
    """{bulan: (ciri atau None, hasil sampai akhir bulan berikutnya)}; ciri = (dekat puncak, imbal, rajin 3 th, gejolak, transaksi)"""
    a, dv = z; m, b = baca(a); ak = AKHIR.get(m, "9"); b = [q for q in b if q[0] <= ak]; n = len(b); O = {}
    if n < 300: return m, a[1], O
    T = [q[0] for q in b]; c = [q[1] for q in b]; w = [q[1]*q[2] for q in b]; X = [1.0]*n; dd = defaultdict(float)
    for t, u in dv:
        j = bisect_left(T, time.strftime("%Y-%m-%d", time.gmtime(t+25200)))
        if 0 < j < n and 0 < u < c[j-1]*.6: dd[j] += u
    r = [0.0]+[c[i]/c[i-1]-1 for i in range(1, n)]
    for i in range(1, n): X[i] = X[i-1]*(1+dd.get(i, 0)/c[i])
    E = [i for i in range(n-1) if T[i][:7] != T[i+1][:7]]+[n-1]; dt = lambda i, k: sum(u for j, u in dd.items() if i-k < j <= i)
    for q in range(len(E)-1):
        e, g = E[q], E[q+1]; i = e-1; s = r[e+1:g+1]; h = c[g]/c[e]*X[g]/X[e]-1 if all(-.6 <= x <= 1.5 for x in s) else 0.0; F = None
        if e >= 250 and sum(x > 0 for x in w[i-59:i+1]) >= 45 and all(-.6 <= x <= 1.5 for x in r[i-248:i+1]):
            tr = st.median(w[i-59:i+1])
            if m != "ID" or tr >= 1e9: d1 = dt(i, 250); F = (c[i]/max(c[i-249:i+1]), d1/c[i], i >= 749 and d1 > 0 and dt(i-250, 250) > 0 and dt(i-500, 250) > 0, st.pstdev(r[i-248:i+1]), tr)
        O[T[e][:7]] = (F, h)
    return m, a[1], O
def pilih(w, cara, pg):
    """w {saham: ciri}; pg = yang sedang dipegang -> himpunan yang dipegang"""
    if cara == "A": return set(w)
    n = len(w)
    if cara == "P": o = sorted(w, key=lambda k: (-w[k][0], k)); m, t = set(o[:n//5]), set(o[:2*n//5])
    else:
        liar = set(sorted(w, key=lambda k: (-w[k][3], k))[:n//3]); o = sorted((k for k in w if w[k][2] and k not in liar and w[k][1] <= .2), key=lambda k: (-w[k][1], k)); m = set(o[:len(o)//3]); im = sorted(w[k][1] for k in o); bt = im[len(im)//2] if im else 9; t = {k for k in w if k not in liar and w[k][1] >= bt}
    return m | (t & pg)
def jalan(L, cara, mulai, buang=(), jasa=None):
    """L [(bulan, {k: ciri}, {k: hasil})] -> {bulan: hasil bersih}"""
    v = {}; o = {}; kas = 1.0
    for t, w, h in L:
        if t < mulai: continue
        w = {k: x for k, x in w.items() if k not in buang}; S = pilih(w, cara, set(v)); S = S if len(S) >= 5 else set(); tot = kas+sum(v.values()); awal = tot
        if not S: baru = {}
        elif t[5:] == "01" or not v: baru = {k: tot/len(S) for k in S}
        else:
            lama = {k: x for k, x in v.items() if k in S}; masuk = S-set(lama); bl = tot/len(S)*len(masuk); sl = sum(lama.values()); q = (tot-bl)/sl if sl else 0; baru = {k: x*q for k, x in lama.items()}; [baru.__setitem__(k, tot/len(S)) for k in masuk]
        ong = B*sum(abs(baru.get(k, 0)-v.get(k, 0)) for k in set(baru) | set(v)); sk = 1-ong/tot; v = {}
        for k, x in baru.items():
            v[k] = x*sk*(1+h.get(k, 0))
            if jasa is not None: jasa[k] += x/tot*h.get(k, 0)
        kas = 0 if S else tot*sk; o[t] = (kas+sum(v.values()))/awal-1
    return o
def gabung(P, D):
    a, b = W, 1-W; o = {}
    for t in sorted(P):
        g = 0
        if t[5:] == "01": s = a+b; g = B*2*abs(a-W*s)/s; a, b = W*s, (1-W)*s
        s = a+b; a *= 1+P[t]; b *= 1+D[t]; o[t] = (a+b)/s*(1-g)-1
    return o
def ukur(o):
    T = sorted(o); v = pk = 1; dd = 0; V = [1]
    for t in T: v *= 1+o[t]; pk = max(pk, v); dd = min(dd, v/pk-1); V.append(v)
    th = {}; [th.__setitem__(t[:4], th.get(t[:4], 1)*(1+o[t])) for t in T]; j3 = [V[i+36]/V[i] for i in range(len(V)-36)]
    return dict(th=v**(12/len(T))-1, dd=dd, rugi=sum(x < 1 for x in th.values()), nth=len(th), j3=f(x < 1 for x in j3) if j3 else 0, dep=f(x > 1.04**3 for x in j3) if j3 else 0, tahun=th, n=len(T))
def siap(P, benih=0):
    """{saham: {bulan: (ciri, hasil)}} -> L"""
    K = sorted(P); g = K[:]
    if benih: random.Random(benih).shuffle(g)
    M = dict(zip(K, g)); bl = sorted({t for x in P.values() for t in x}); L = []
    for t in bl:
        w = {k: P[M[k]][t][0] for k in K if t in P[k] and P[k][t][0] and t in P[M[k]] and P[M[k]][t][0]}
        if len(w) < 25: continue
        o = sorted(w, key=lambda k: (P[k][t][0][4], k)); o = o[len(o)//(2 if RAMAI else 3):]; L.append((t, {k: w[k] for k in o}, {k: x[t][1] for k, x in P.items() if t in x}))
    return L
def satu(a):
    p, m, benih = a; P = pickle.load(open(p, "rb"))[m]; L = siap(P, benih); mulai = next((t for t, w, _ in L if len(pilih(w, "P", set())) >= 5 and len(pilih(w, "D", set())) >= 5), None)
    if not mulai or sum(t >= mulai for t, _, _ in L) < 48: return m, benih, None
    bg = ()
    if TANPA: js = defaultdict(float); jalan(L, "P", mulai, (), js); jalan(L, "D", mulai, (), js); bg = set(sorted(js, key=lambda k: -js[k])[:TANPA])
    R = {c: jalan(L, c, mulai, bg) for c in "PDA"}; R["G"] = gabung(R["P"], R["D"]); return m, benih, R
def beda(R, c="G", d="A"):
    """selisih log tahunan per bursa per tahun kalender (>= 6 bulan)"""
    Y = defaultdict(list); M = {}
    for m, r in R.items():
        z = {t: math.log(1+r[c][t])-math.log(1+r[d][t]) for t in r[d]}; M[m] = 12*f(z.values()); q = defaultdict(list); [q[t[:4]].append(x) for t, x in z.items()]; [Y[y].append(12*f(x)) for y, x in q.items() if len(x) >= 6]
    return [f(Y[y]) for y in sorted(Y)], M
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
        A = [(p, m, b) for p in sys.argv[2:] for m in pickle.load(open(p, "rb")) for b in range(UNDI+1)]
        with Pool(3) as q: H = q.map(satu, A, 1)
        R = {m: r for m, b, r in H if b == 0 and r}; U = {}
        for m, r in sorted(R.items()):
            U[m] = {c: ukur(r[c]) for c in "GPDA"}; print(f"{m} {min(r['A'])}..{max(r['A'])} "+" | ".join(f"{c} {100*u['th']:+.1f}%/th dalam {100*u['dd']:.0f} tahun rugi {u['rugi']}/{u['nth']} 3th rugi {100*u['j3']:.0f}% 3th>4% {100*u['dep']:.0f}%" for c, u in U[m].items()))
        for c in "GPD": y, M = beda(R, c); h = len(y)//2; print(f"{c}-A {100*f(y):+.1f}%/th t {tt(y):+.1f} tahun+ {sum(x > 0 for x in y)}/{len(y)} paruh {100*f(y[:h]):+.1f}/{100*f(y[h:]):+.1f} bursa+ {sum(x > 0 for x in M.values())}/{len(M)} "+" ".join(f"{m}{100*x:+.1f}" for m, x in M.items()))
        rs = lambda u: u["th"]/-u["dd"] if u["dd"] else 0; n = len(U); print(f"terdalam lebih dangkal {sum(u['G']['dd'] > u['A']['dd'] for u in U.values())}/{n} | 3th rugi <= A {sum(u['G']['j3'] <= u['A']['j3'] for u in U.values())}/{n} | hasil/terdalam > rata P,D {sum(rs(u['G']) > (rs(u['P'])+rs(u['D']))/2 for u in U.values())}/{n}")
        if UNDI: print("undian G-A:", " ".join(f"{100*f(beda({m: r for m, q, r in H if q == b and r})[0]):+.1f}" for b in range(1, UNDI+1)))
        if n == 1: print("per tahun G|A:", " ".join(f"{y} {100*(x-1):+.0f}|{100*(r['A']['tahun'][y]-1):+.0f}" for r in U.values() for y, x in r["G"]["tahun"].items()))

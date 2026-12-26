# PROTOKOL_murahsendiri.txt. python uji_murahsendiri.py luar <negara4,divluar> <merata,divmerata> | indo <cache/tgl> <lama> <div> | bei <harga bei> <div>
import glob, json, os, sys, time, statistics as st
from bisect import bisect_left, bisect_right
from datetime import date, timedelta
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, tt, f, AKHIR
TH = int(os.environ.get("TAHAN", 250)); MODE = os.environ.get("MODE", "")
def geser(t, h): return (date.fromisoformat(t)-timedelta(days=h)).isoformat()
def saham(a):
    dv = a[4]; m, b = baca(a[:4]); ak = AKHIR.get(m, "9"); n = len(b); O = []; p = os.path.join(dv, ("s_" if a[0] == "luar" else "")+a[1]+".json")
    if n < 330: return O
    T = [q[0] for q in b]; c = [q[1] for q in b]; w = [q[1]*q[2] for q in b]; bk = [0]*(n+1); L = [0]*(n+1); D = []
    if os.path.exists(p):
        for t, u in json.load(open(p)):
            t = time.strftime("%Y-%m-%d", time.gmtime(t+25200)) if not isinstance(t, str) else t; j = bisect_left(T, t)
            if u and 0 < j < n and u <= .3*c[j-1]: D.append((t, u, j))
    D.sort(); DT = [d[0] for d in D]; cum = [0]
    for d in D: cum.append(cum[-1]+d[1])
    R = [1.0]*n; pd = defaultdict(float); [pd.__setitem__(j, pd[j]+u) for _, u, j in D]
    for i in range(n):
        bk[i+1] = bk[i]+(i > 0 and not .4 <= c[i]/c[i-1] <= 2.5); L[i+1] = L[i]+(w[i] > 0)
        if i: R[i] = R[i-1]*(c[i]+pd.get(i, 0))/c[i-1]
    jml = lambda x, y: cum[bisect_right(DT, y)]-cum[bisect_right(DT, x)]      # (x, y]
    def H(t):
        i = bisect_right(T, t)-1
        return jml(geser(t, 365), t)/c[i] if i >= 0 and T[i] >= geser(t, 30) else None
    for y in range(int(T[0][:4]), int(T[-1][:4])+1):
        for q in range(4):
            t0 = f"{y}-{3*q+1:02d}-01"; i = bisect_left(T, t0)
            if i < 251 or i+1 >= n or T[i][:7] != t0[:7]: continue
            if L[i+1]-L[i-59] < 45 or bk[i+1] != bk[i-249] or (m == "ID" and st.median(w[i-59:i+1]) < 1e9): continue
            j = i+1+TH
            if j >= n or T[j] > ak or bk[j+1] != bk[i+2]: continue
            t = T[i]; g = [t]+[geser(t, 365*k) for k in range(1, 6)]; rajin = T[0] <= g[5] and all(jml(g[k+1], g[k]) > 0 for k in range(5)); mr = utuh = None
            if rajin:
                h = [v for k in range(1, 21) if (v := H(geser(t, 91*k))) is not None]; h0 = H(t); utuh = jml(g[1], t) >= .9*jml(g[2], g[1])
                if len(h) >= 16 and st.median(h) > 0: mr = h0/st.median(h)
            O.append((m, f"{y}-{q+1}", R[j]/R[i+1]-1, rajin, mr, utuh, st.median(w[i-59:i+1]), st.pstdev(c[z]/c[z-1]-1 for z in range(i-248, i+1)), c[i]/max(c[i-249:i+1]), a[1]))
    return O
def kel(w, P):
    """(A, B) untuk P1/P2/P3"""
    r = [x for x in w if x[3] and x[4] is not None]
    if P == 1:
        u = sorted((x for x in r if x[5]), key=lambda x: x[4]); n = len(u)//3; return u[-n:] if n else [], u[:n]
    if P == 2: return [x for x in r if not x[5]], [x for x in r if x[5]]
    return [x for x in r if x[5] and x[4] >= 1.5], w
if __name__ == "__main__":
    md, args = sys.argv[1], sys.argv[2:]
    if md == "luar": A = [(md, os.path.basename(p)[2:-5], *(s.split(",")[0], ""), s.split(",")[1]) for s in args for p in glob.glob(os.path.join(s.split(",")[0], "s_*.json")) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": A = [(md, k, args[0], args[1], args[2]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(args[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(args[0], "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[:-4], args[0], "", args[1]) for p in glob.glob(os.path.join(args[0], "*.csv"))]
    G = defaultdict(list)
    with Pool(3) as p: [G[x[0], x[1]].append(x) for r in p.imap_unordered(saham, A, chunksize=8) for x in r]
    if MODE == "ramai": G = {q: (lambda s: [x for x in w if x[6] >= s])(st.median(x[6] for x in w)) for q, w in G.items()}
    G = {q: w for q, w in G.items() if len(w) >= 15}
    for P, nm in ((1, "P1 MURAH-MAHAL sendiri, utuh"), (2, "P2 DIPOTONG-UTUH"), (3, "P3 jauh lebih murah - SEMUA")):
        Q = defaultdict(list); M = defaultdict(list); S = [[], []]
        for (m, q), w in G.items():
            a, b = kel(w, P)
            if min(len(a), len(b)) < 5: continue
            u = f(x[2] for x in w); d = (st.median if MODE == "tengah" else f)(x[2] for x in a)-(st.median if MODE == "tengah" else f)(x[2] for x in b)
            Q[q].append(d); M[m].append((q[:4], d)); [s.extend((x[2], x[2] > u) for x in g) for s, g in zip(S, (a, b))]
        Y = defaultdict(list); [Y[q[:4]].append(f(v)) for q, v in Q.items()]; y = [f(v) for _, v in sorted(Y.items())]
        if len(y) < 4: print(nm, "kurang data", len(y)); continue
        t = tt(y)/1.2; sg = 1 if f(y) > 0 else -1; h = len(y)//2; MM = {m: (f(v for _, v in x), len({z for z, _ in x})) for m, x in sorted(M.items())}; gr = [[v for m, (v, n) in MM.items() if (m in ("HK", "KL", "SZ", "TW")) == g] for g in (0, 1)]
        e = lambda F: "/".join(f"{F(s):.0f}" for s in S)
        print(f"{nm:30s} {100*f(y):+.1f}% t {t:+.1f} tahun {sum(sg*v > 0 for v in y)}/{len(y)} paruh {100*f(y[:h]):+.1f}/{100*f(y[h:]):+.1f} | tanpa short {100*f(gr[0] or [0]):+.1f} merata {100*f(gr[1] or [0]):+.1f} | n {len(S[0])}/{len(S[1])} untung {e(lambda s: 100*f(x[0] > 0 for x in s))}% rugi>=30 {e(lambda s: 100*f(x[0] <= -.3 for x in s))}% tengah {e(lambda s: 100*st.median(x[0] for x in s))}% rata {e(lambda s: 100*f(x[0] for x in s))}% menang {e(lambda s: 100*f(x[1] for x in s))}%\n     "+" ".join(f"{m} {100*v:+.0f}({n})" for m, (v, n) in MM.items()) + ("" if md == "luar" else " | "+" ".join(f"{k} {100*f(v):+.0f}" for k, v in sorted(Y.items()))))

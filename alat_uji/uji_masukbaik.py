# PROTOKOL_masukbaik.txt. python uji_masukbaik.py <simpanan.pkl> luar <negara4,divluar> <merata,divmerata> | indo <cache/tgl> <lama> <div> | bei <harga bei> <div>
import glob, json, os, pickle, sys, time, statistics as st
from bisect import bisect_left, bisect_right
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, tgl, tt, f, AKHIR
HZ = (20, 60, 120)
def saham(a):
    KK = a[1]; a = a[0]; dv = a[4]; m, b = baca(a[:4]); K = KK.get(m, []); ak = AKHIR.get(m, "9"); n = len(b); O = []; p = os.path.join(dv, ("s_" if a[0] == "luar" else "")+a[1]+".json")
    if n < 330 or len(K) < 330: return O
    T = [q[0] for q in b]; c = [q[1] for q in b]; w = [q[1]*q[2] for q in b]; bk = [0]*(n+1); L = [0]*(n+1); pd = {}; DT = []
    if os.path.exists(p):
        for t, u in json.load(open(p)):
            t = time.strftime("%Y-%m-%d", time.gmtime(t+25200)) if not isinstance(t, str) else t; j = bisect_left(T, t)
            if u and 0 < j < n and u <= .3*c[j-1]: pd[j] = pd.get(j, 0)+u; DT.append(t)
    DT.sort(); R = [1.0]*n
    for i in range(n):
        bk[i+1] = bk[i]+(i > 0 and not .4 <= c[i]/c[i-1] <= 2.5); L[i+1] = L[i]+(w[i] > 0)
        if i: R[i] = R[i-1]*(c[i]+pd.get(i, 0))/c[i-1]
    pos = lambda t: bisect_right(T, t)-1
    for t in range(271, len(K)-22, 20):
        i = pos(K[t])
        if i < 270 or T[i] < K[t-3] or L[i+1]-L[i-59] < 45 or bk[i+1] != bk[i-269]: continue
        md = st.median(w[i-59:i+1])
        if m == "ID" and md < 1e9: continue
        j = pos(K[t+1]); H = []
        for h in HZ:
            if t+1+h >= len(K) or K[t+1+h] > ak or T[-1] < K[t+1+h] and a[0] != "bei": H.append(None); continue
            e = pos(K[t+1+h]); H.append(R[e]/R[j]-1 if bk[e+1] == bk[j+1] else None)
        lm = st.median(w[i-269:i-19]); th = f"{int(K[t][:4])-1}{K[t][4:]}"
        O.append((m, t, K[t], a[1], H, c[i]/max(c[i-249:i+1]), -st.pstdev(c[q]/c[q-1]-1 for q in range(i-248, i+1)), bisect_right(DT, K[t]) > bisect_right(DT, th), bool(lm) and f(w[i-19:i+1]) >= lm, md, c[i]/c[i-5]-1, c[i]/c[i-20]-1))
    return O
def muat(md, args):
    if md == "luar": A = [(md, os.path.basename(p)[2:-5], s.split(",")[0], "", s.split(",")[1]) for s in args for p in glob.glob(os.path.join(s.split(",")[0], "s_*.json")) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": A = [(md, k, args[0], args[1], args[2]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(args[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(args[0], "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[:-4], args[0], "", args[1]) for p in glob.glob(os.path.join(args[0], "*.csv"))]
    G = defaultdict(list)
    with Pool(3) as p:
        C = defaultdict(lambda: defaultdict(int)); [C[m].__setitem__(t, C[m][t]+1) for m, d in p.imap_unordered(tgl, [a[:4] for a in A], chunksize=8) for t in d]
        KL = {m: sorted(t for t, q in d.items() if q >= (8 if md == "indo" else max(3, .15*max(d.values())))) for m, d in C.items()}
        [G[x[0], x[1]].append(x) for r in p.imap_unordered(saham, [(a, KL) for a in A], chunksize=8) for x in r]
    return dict(G)
def tanda(G):
    N = {}
    for q, w in G.items():
        if len(w) < 30: continue
        n = len(w)//3; a = sorted(x[5] for x in w)[-n]; b = sorted(x[6] for x in w)[-n]; N[q] = {x[3]: (x[5] >= a)+(x[6] >= b)+x[7]+x[8] for x in w}
    return N
def uji(G, N, nm, pilih, h, ramai=False, rinci=False):
    Y = defaultdict(list); YW = defaultdict(list); M = defaultdict(list); S = [[], []]
    for (m, t), n in N.items():
        w = [x for x in G[m, t] if x[4][h] is not None]
        if len(w) < 30: continue
        u = f(x[4][h] for x in w); md = st.median(x[9] for x in w); A, B = pilih(w if not ramai else [x for x in w if x[9] >= md], n, N.get((m, t-60)))
        if min(len(A), len(B)) < 4: continue
        y = w[0][2][:4]; a, b = [x[4][h] for x in A], [x[4][h] for x in B]; d = f(a)-f(b); g = f(v > u for v in a)-f(v > u for v in b); Y[y].append(d); YW[y].append(g); M[m].append(d); [s.extend((v > 0, v > u, v-u) for v in z) for s, z in zip(S, (a, b))]
    y, z = [f(v) for _, v in sorted(Y.items())], [f(v) for _, v in sorted(YW.items())]
    if len(y) < 4: return print(f"  {nm}: kurang data")
    bg = 1 if h == 0 else 1.2; sg = 1 if f(y) > 0 else -1; MM = {m: f(v) for m, v in M.items() if len(v) >= 10}; gr = [[v for m, v in MM.items() if (m in ("HK", "KL", "SZ", "TW")) == g] for g in (0, 1)]
    print(f"  {nm:34s}{HZ[h]:4d}h R {100*f(y):+.2f}% t {tt(y)/bg:+.1f} ({sum(sg*v > 0 for v in y)}/{len(y)} th) | W {100*f(z):+.1f} t {tt(z)/bg:+.1f} | bursa {sum(sg*v > 0 for v in MM.values())}/{len(MM)} tanpa short {100*f(gr[0] or [0]):+.2f} merata {100*f(gr[1] or [0]):+.2f} | untung {100*f(x[0] for x in S[0]):.0f}/{100*f(x[0] for x in S[1]):.0f} menang {100*f(x[1] for x in S[0]):.0f}/{100*f(x[1] for x in S[1]):.0f} lawan pasar {100*f(x[2] for x in S[0]):+.2f}/{100*f(x[2] for x in S[1]):+.2f} n {len(S[0])}/{len(S[1])}"+(" | "+" ".join(f"{k} {100*f(v):+.1f}" for k, v in sorted(Y.items())) if rinci else ""))
def tiga(k, mn=3):
    def g(w, n, l): s = sorted((x for x in w if n.get(x[3], 0) >= mn), key=lambda x: x[k]); q = len(s)//3; return (s[:q], s[-q:]) if q else ([], [])
    return g
D3 = lambda w, n, l: ([x for x in w if l and n.get(x[3], 0) >= 3 and l.get(x[3], 9) <= 1], [x for x in w if l and n.get(x[3], 0) >= 3 and l.get(x[3], 0) >= 3])
D4 = lambda w, n, l: ([x for x in w if l and n.get(x[3], 9) <= 1 and l.get(x[3], 0) >= 3], [x for x in w if l and n.get(x[3], 0) >= 3 and l.get(x[3], 0) >= 3])
if __name__ == "__main__":
    pk = sys.argv[1]
    if os.path.exists(pk): G = pickle.load(open(pk, "rb"))
    else: G = muat(sys.argv[2], sys.argv[3:]); pickle.dump(G, open(pk, "wb"))
    N = tanda(G); r = sys.argv[2] != "luar" if len(sys.argv) > 2 else False
    for ra in (False, True):
        print("== separuh paling ramai" if ra else "== semua")
        for h in (0, 1, 2): uji(G, N, "D1 turun 5 hari - naik 5 hari", tiga(10), h, ra, r and h == 0)
        for h in (0, 1, 2): uji(G, N, "D2 turun 20 hari - naik 20 hari", tiga(11), h, ra, r and h == 0)
        for h in (0, 1, 2): uji(G, N, "D3 baru jadi baik - sudah lama", D3, h, ra)
        for h in (0, 1, 2): uji(G, N, "D4 tanda hilang - tetap baik", D4, h, ra, r and h == 1)

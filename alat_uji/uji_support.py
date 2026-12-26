# PROTOKOL_support.txt. python uji_support.py luar <negara4> | indo <cache/tgl> <lama> | bei <harga bei>
import glob, os, sys, statistics as st
from bisect import bisect_left, bisect_right
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, tgl, tt, f, AKHIR
HZ = (20, 60); TJ = int(os.environ.get("TJ", 3)); ZN = float(os.environ.get("ZN", .02)); JH = float(os.environ.get("JH", .05)); NM = ["D1 di support", "D2 jebol support", "D3 di resistance", "D4 tembus resistance"]
def saham(a):
    m, b = baca(a[0]); K = a[1].get(m, []); ak = AKHIR.get(m, "9"); n = len(b); O = []; bei = a[0][0] == "bei"
    if n < 330 or len(K) < 330: return O
    T = [q[0] for q in b]; c = [q[1] for q in b]; w = [q[1]*q[2] for q in b]; L = [0]*(n+1); bk = [0]*(n+1); pos = lambda t: bisect_right(T, t)-1
    for i in range(n): L[i+1] = L[i]+(w[i] > 0); bk[i+1] = bk[i]+(i > 0 and not .4 <= c[i]/c[i-1] <= 2.5)
    def hasil(t):
        if t+1 >= len(K): return None
        j = pos(K[t+1]); H = []
        for h in HZ:
            if t+1+h >= len(K) or K[t+1+h] > ak: H.append(None); continue
            q = pos(K[t+1+h]); H.append(c[q]/c[j]-1 if (bei or T[-1] >= K[t+1+h]) and bk[q+1] == bk[j+1] else None)
        if H[0] is None: return None
        d = 0
        for q in range(j+1, pos(K[t+21])+1):
            if c[q] >= 1.05*c[j]: d = 1; break
            if c[q] <= .95*c[j]: d = -1; break
        return H, d
    sah = lambda i: i >= 250 and L[i+1]-L[i-59] >= 45 and bk[i+1] == bk[i-249] and (m != "ID" or st.median(w[i-59:i+1]) >= 1e9)
    for t in range(250, len(K)-22, 20):
        i = pos(K[t])
        if i >= 250 and T[i] >= K[t-3] and sah(i) and (h := hasil(t)): O.append(("G", m, t, K[t], *h))
    lalu = [-99]*4
    def sentuh(v, B, at):
        k = 0; jauh = True
        for x in v:
            z = x/B-1 if not at else 1-x/B
            if z <= ZN and jauh: k += 1; jauh = False
            elif z >= JH: jauh = True
        return k
    for i in range(251, n):
        if not w[i]: continue
        v = c[i-120:i-9]; S, R = min(v), max(v)
        for e, B, at in ((0, S, 0), (1, S, 0), (2, R, 1), (3, R, 1)):
            if i-lalu[e] < 20: continue
            z = c[i]/B-1 if not at else 1-c[i]/B; y = c[i-1]/B-1 if not at else 1-c[i-1]/B
            if e in (0, 2):
                if not 0 <= z <= ZN or y <= ZN: continue
                q = i-1; ok = False
                while q > i-120:
                    x = c[q]/B-1 if not at else 1-c[q]/B
                    if x >= JH: ok = True; break
                    if x <= ZN: break
                    q -= 1
                if not ok: continue
            elif not (z < -ZN and y >= -ZN and min((c[q]/B-1 if not at else 1-c[q]/B) for q in range(i-9, i)) >= -ZN): continue
            k = sentuh(v, B, at); g = 1 if k >= TJ else 0 if k == 1 else None
            if g is None or not sah(i): continue
            t = bisect_left(K, T[i])
            if t < len(K) and K[t] == T[i] and (h := hasil(t)): O.append((e*2+g, m, t, T[i], *h)); lalu[e] = i
    return O
if __name__ == "__main__":
    md, X = sys.argv[1:3]
    if md == "indo": A = [(md, k, X, sys.argv[3]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(sys.argv[3], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(X, "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[2:-5] if md == "luar" else os.path.basename(p)[:-4], X, "") for p in glob.glob(os.path.join(X, "s_*.json" if md == "luar" else "*.csv")) if not os.path.basename(p).startswith("s__")]
    with Pool(3) as p:
        C = defaultdict(lambda: defaultdict(int)); [C[m].__setitem__(t, C[m][t]+1) for m, d in p.imap_unordered(tgl, A, chunksize=8) for t in d]
        KL = {m: sorted(t for t, q in d.items() if q >= (8 if md == "indo" else max(3, .15*max(d.values())))) for m, d in C.items()}
        E = [x for r in p.imap_unordered(saham, [(a, KL) for a in A], chunksize=8) for x in r]
    G = defaultdict(list); [G[x[1], x[2]].append(x) for x in E if x[0] == "G"]; RT = {q: [f(y) if (y := [x[4][h] for x in w if x[4][h] is not None]) else None for h in range(2)] for q, w in G.items() if len(w) >= 20}
    MS = {"indo": ("2012", "2019"), "luar": ("2016",), "bei": ("2023",)}[md]; hy = lambda t: t[:4]+("a" if t[5:7] < "07" else "b")
    def kisi(x): q = 250+round((x[2]-250)/20)*20; return next((z for z in ((x[1], q), (x[1], q-20)) if z in RT), None)
    ar = lambda Q: "/".join(f"{100*f(x[5] == s for x in Q):.0f}" for s in (1, -1)); print("+5% dulu / -5% dulu, semua saham:", ar([x for x in E if x[0] == "G"]))
    for e, nm in enumerate(NM):
        V = {g: [(x, q) for x in E if x[0] == e*2+g and (q := kisi(x))] for g in (0, 1)}
        for h in (0, 1):
            S = [[(x, x[4][h]-RT[q][h]) for x, q in V[g] if x[4][h] is not None and RT[q][h] is not None] for g in (0, 1)]; PC = defaultdict(list); [PC[x[1], hy(x[3])].append(d) for x, d in S[0]]
            for lb, D in (("TERUJI kurang pasar", S[1]), ("biasa kurang pasar", S[0]), ("TERUJI kurang biasa", [(x, d-f(PC[x[1], hy(x[3])])) for x, d in S[1] if len(PC[x[1], hy(x[3])]) >= 3])):
                if h and lb[0] == "b": continue
                Z = defaultdict(list); M = defaultdict(list); [(Z[hy(x[3])].append(d), M[x[1]].append(d)) for x, d in D]; Z = {b: f(w) for b, w in sorted(Z.items()) if len(w) >= 5}
                if len(Z) < 4: print(f"{nm:20s} {HZ[h]} {lb} kurang kejadian {len(D)}"); continue
                T = tt(list(Z.values())); sg = 1 if T > 0 else -1; B = {m: f(w) for m, w in M.items() if len(w) >= 30}; mm = [[z for b, z in Z.items() if sum(b >= y for y in MS) == g] for g in range(len(MS)+1)]
                print(f"{'*' if not h and lb == 'TERUJI kurang pasar' else ' '}{nm:20s} {HZ[h]}h {lb:20s} {100*f(Z.values()):+.2f}% t {T:+.1f} n {len(D)} | tengah {100*st.median(d for _, d in D):+.1f} menang {100*f(d > 0 for _, d in D):.0f}% | masa", " ".join(f"{100*f(w):+.1f}" if w else "-" for w in mm), f"| searah {sum(sg*z > 0 for z in B.values())}/{len(B)}", " ".join(f"{m} {100*z:+.1f}" for m, z in sorted(B.items())))
        if os.environ.get("EKOR"):
            for g in (1, 0): d = sorted((x[4][0]-RT[q][0] for x, q in V[g] if RT[q][0] is not None), reverse=True); k = max(1, round(.05*len(d))); print(f"   {nm} {'teruji' if g else 'biasa '} rata {100*f(d):+.1f} | tanpa {k} terbaik (5%) {100*f(d[k:]):+.1f} | tanpa 5% terbaik & terburuk {100*f(d[k:-k]):+.1f}")
        print(f"   {nm} +5% dulu / -5% dulu: teruji {ar([x for x, _ in V[1]]) if V[1] else '-'} | biasa {ar([x for x, _ in V[0]]) if V[0] else '-'}")

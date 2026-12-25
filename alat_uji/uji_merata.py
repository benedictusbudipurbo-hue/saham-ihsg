# PROTOKOL_merata.txt. python uji_merata.py ambil <folder> | nilai <folder> <negara> <negara2>
import json, math, os, statistics as st, sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_negara import NG as N1, ambil
from uji_negara2 import NG as N2
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5; r4 = lambda a, b, s: [f"{k:04d}" for k in range(a, b, s)]
KD = {"Malaysia": (".KL", r4(5001, 5330, 2)+r4(7001, 7260, 2)), "Taiwan": (".TW", r4(1201, 3000, 4)), "Hong Kong": (".HK", r4(1, 1398, 4)), "Shenzhen": (".SZ", [f"{k:06d}" for k in [*range(1, 1000, 3), *range(2001, 2299, 3)]])}
def dekat(a):
    """-> {bulan: selisih dekat puncak}, rata-rata saham layak"""
    D, sf, K, aw, ak = a; H = {}
    for k in K:
        p = os.path.join(D, "s_"+k+sf+".json")
        if os.path.exists(p):
            b = [x for x in json.load(open(p)) if x[0] < ak]
            if len(b) > 300: H[k] = {t: (c, v) for t, c, v in b}
    hit = defaultdict(int)
    for b in H.values():
        for t, (c, v) in b.items(): hit[t] += v > 0
    T = sorted(t for t, n in hit.items() if n >= 10); n = len(T); X = {}
    for k, b in H.items():
        L = [None]*n; tr = [0]*(n+1); g = 0.0; lalu = w = None
        for i, t in enumerate(T):
            x = b.get(t)
            if x:
                if lalu: z = x[0]/lalu; g += math.log(z) if .6 < z < 1.6 else 0
                lalu = x[0]; w = i if w is None else w
            L[i] = g if lalu else None; tr[i+1] = tr[i]+(1 if x and x[1] > 0 else 0)
        if w is not None: X[k] = (L, tr, w)
    o = defaultdict(list); jm = []
    for s in (0, 5, 10, 15):
        M = [i for i in range(251, n-1) if T[i-s][:7] != T[i-s-1][:7] and T[i] >= aw]
        for i, j in zip(M, M[1:]):
            Q = [k for k, (L, tr, w) in X.items() if i-w >= 250 and tr[i+1] > tr[i] and tr[i+1]-tr[i-59] >= 45]
            if len(Q) < 20: continue
            r = {k: math.exp(X[k][0][j+1]-X[k][0][i+1])-1 for k in Q}; P = sorted(Q, key=lambda k: (X[k][0][i]-max(X[k][0][i-249:i+1]), k), reverse=True)[:max(3, len(Q)//5)]; o[T[i][:7]].append(100*(f(r[k] for k in P)-f(r.values()))); jm.append(len(Q))
    return {m: f(v) for m, v in o.items()}, f(jm) if jm else 0
if __name__ == "__main__":
    D = sys.argv[2]
    if sys.argv[1] == "ambil":
        os.makedirs(D, exist_ok=True)
        with ThreadPoolExecutor(8) as ex:
            for nm, (sf, K) in KD.items(): list(ex.map(ambil, [(D, k+sf) for k in K])); print(nm, "diminta", len(K), "ada", sum(os.path.exists(os.path.join(D, f"s_{k}{sf}.json")) for k in K), flush=True)
        sys.exit()
    J = []
    for nm, F, N in (("Malaysia", sys.argv[3], N1), ("Taiwan", sys.argv[4], N2), ("Hong Kong", sys.argv[4], N2)): sf, K = KD[nm]; J += [(D, sf, K, "2005", "2027"), (F, sf, list(dict.fromkeys(N[nm][2].split())), "2005", "2027")]
    J.append((D, *KD["Shenzhen"], "2005", "2010-03"))
    with Pool(3) as p: R = p.map(dekat, J, chunksize=1)
    B = []
    for q, nm in enumerate(("Malaysia", "Taiwan", "Hong Kong")):
        (a, ja), (b, jb) = R[2*q], R[2*q+1]; m = sorted(a.keys() & b.keys()); d = [a[x]-b[x] for x in m]; B.append(f(d)); u = [a[x] for x in m]; v = [b[x] for x in m]; h = len(set(KD[nm][1]) & set((N1 if nm == "Malaysia" else N2)[nm][2].split())); print(f"{nm}: merata {f(u):+.2f} (t {tt(u):+.1f}, {ja:.0f} saham) | nama dikenal {f(v):+.2f} (t {tt(v):+.1f}, {jb:.0f}) | selisih {f(d):+.2f} (t {tt(d):+.1f}) | {len(m)} bulan, {h} kode sama")
    print(f"B1 rata-rata selisih {f(B):+.2f}, minus {sum(x < 0 for x in B)}/3 ->", "BIAS ADA" if f(B) <= -.15 and sum(x < 0 for x in B) >= 2 else "BIAS TIDAK ADA")
    z = R[6][0]; w = [z[m] for m in sorted(z)]; print(f"B2 Shenzhen {f(w):+.2f} t {tt(w):+.1f} galat {f(w)/tt(w):.3f} | {len(w)} bulan {min(z)}..{max(z)} | {R[6][1]:.0f} saham")

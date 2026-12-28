# PROTOKOL_buangburuk.txt. python uji_buangburuk.py luar <div,div> <folder...> | indo <div> <cache> <lama> | bei <div> <harga bei>
import glob, json, os, statistics as st, sys
os.environ["TAHAN"] = "60"
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import uji_pencaritahun as T
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 4 and st.stdev(d) else 0
NM = ("K1 tanpa X1", "K2 tanpa bendera", "K3 tanpa keduanya")
def bursa(G):
    """[O saham] -> {bulan: [hasil bersih K0..K3, kotor K0..K3, porsi dibuang K1..K3]}"""
    B = defaultdict(list); [B[t].append((x, h)) for O in G for t, x, h in O]; bl = sorted(B); v = 1.0; L = []; lalu = {}; O = {}
    for z, t in enumerate(bl):
        w = B[t]; v *= f(min(3, q[0][1]) for q in w); L.append(v)
        w = sorted(w, key=lambda q: q[0][19])[len(w)//3:]; n = len(w); s = n//3
        if n < 25 or z < 10: continue
        naik = v >= f(L[-10:]); rk = lambda j, tinggi=False: set(sorted(range(n), key=lambda q: (w[q][0][j], q), reverse=tinggi)[:s]); X = rk(5) & rk(21) if naik else set(); g = rk(11, True)
        F = {q for q in range(n) if (w[q][0][5] <= .5)+(q in g)+(w[q][0][0] <= 0) >= 2}; S = [set(range(n)), set(range(n))-X, set(range(n))-F, set(range(n))-X-F]; r = []; k = []
        for a in S:
            kd = {w[q][0][22] for q in a}; h = 100*f(min(3, w[q][1]) for q in a) if a else 0; p = lalu.get((bl[z-3], len(r))) if z >= 3 else None; ganti = len(kd-p)/len(kd) if p and kd else None; k.append(h); r.append(h-ganti if ganti is not None else None); lalu[t, len(r)-1] = kd
        if None not in r: O[t] = (r, k, [1-len(a)/n for a in S[1:]])
    return O
def lapor(nm, M, ms):
    bl = sorted({t for m in ms for t in M[m]}); K0 = [f(M[m][t][0][0] for m in ms if t in M[m]) for t in bl]; q = max(1, len(bl)//10)
    print(f"{nm} K0: bersih {f(K0):+.2f}% per 60 hari, 10% masa terburuk {f(sorted(K0)[:q]):+.1f}, bulan {len(bl)}")
    for j in (1, 2, 3):
        d = [f(M[m][t][0][j]-M[m][t][0][0] for m in ms if t in M[m]) for t in bl]; g = [f(M[m][t][1][j]-M[m][t][1][0] for m in ms if t in M[m]) for t in bl]; h = len(d)//2; pr = {m: f(v[0][j]-v[0][0] for v in M[m].values()) for m in ms if M[m]}; kj = sorted(f(M[m][t][0][j] for m in ms if t in M[m]) for t in bl)
        print(f"   {NM[j-1]:18s} kurang K0: kotor {f(g):+.2f} BERSIH {f(d):+.2f}% t {tt(d)/3**.5:+.1f} paruh {f(d[:h]):+.2f}/{f(d[h:]):+.2f} | bursa+ {sum(v > 0 for v in pr.values())}/{len(pr)} "+" ".join(f"{m}{v:+.2f}" for m, v in pr.items())+f" | terburuk {f(kj[:q]):+.1f} | dibuang {100*f(v[2][j-1] for m in ms for v in M[m].values()):.0f}%")
if __name__ == "__main__":
    jn, dv, *a = sys.argv[1:]
    def div(k):
        for d in dv.split(","):
            q = os.path.join(d, ("s_" if jn == "luar" else "")+k+".json")
            if os.path.exists(q): return json.load(open(q)) or []
        return []
    if jn == "luar": A = [(jn, os.path.basename(q)[2:-5], x, "") for x in a for q in glob.glob(os.path.join(x, "s_*.json")) if not os.path.basename(q).startswith("s__")]
    elif jn == "indo": A = [(jn, k, a[0], a[1]) for k in sorted({os.path.basename(q)[:-5] for q in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(q)[:-10] for q in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in q})]
    else: A = [(jn, os.path.basename(q)[:-4], a[0], "") for q in sorted(glob.glob(os.path.join(a[0], "*.csv")))]
    G = defaultdict(list)
    with Pool(3) as p: [G[m].append(O) for m, O in p.imap(T.saham, [(x, div(x[1])) for x in A], 8) if O]
    M = {m: bursa(v) for m, v in sorted(G.items())}; M = {m: v for m, v in M.items() if len(v) >= 12}; lapor("semua" if jn == "luar" else jn, M, list(M))
    if jn == "luar": lapor("tanpa short", M, [m for m in ("CA", "CM", "QA", "SR", "SS", "VN") if m in M])

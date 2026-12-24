# PROTOKOL_niche3.txt M. python uji_buka.py cache/<tgl>
import glob, json, os, random, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from latihan import fraksi
LG = ("<=-5", "-5..-2", "-2..-0,5", "0,5..2", "2..5", ">=5"); KM = ("turun>=7", "turun3-7", "biasa", "naik3-7", "naik>=7")
def satu(p):
    try: b = [(x["t"], x["o"], x["c"], x.get("v") or 0) for x in json.load(open(p)) if x.get("c") and x.get("o") and "2014-06" <= x["t"] <= "2026-12-21"]
    except Exception: return []
    k = os.path.basename(p)[:-10]; o = []; r = [0]+[b[i][2]/b[i-1][2]-1 for i in range(1, len(b))]
    for i in range(61, len(b)):
        t, op, c, v = b[i]
        if t < "2015" or not v or not b[i-1][3] or abs(op/b[i-1][2]-1) > .36 or abs(r[i-1]) > .36 or st.median(x[2]*x[3] for x in b[i-60:i]) < 1e9: continue
        g = op/b[i-1][2]-1; sg = st.pstdev(r[i-60:i]); v20 = sum(x[3] for x in b[i-20:i])/20
        L = 0 if g <= -.05 else 1 if g <= -.02 else 2 if g <= -.005 else -1 if g < .005 else 3 if g < .02 else 4 if g < .05 else 5; q = r[i-1]
        o.append((t, 0 if sg < .02 else 1 if sg < .03 else 2 if sg < .05 else 3, L, 0 if q <= -.07 else 1 if q <= -.03 else 2 if q < .03 else 3 if q < .07 else 4, b[i-1][3] >= 2*v20, c/op-1, fraksi(op)/op, k))
    return o
if __name__ == "__main__":
    with Pool(2) as pl: X = [y for r in pl.imap_unordered(satu, [f for f in glob.glob(os.path.join(sys.argv[1], "*_15th.json")) if "IHSG" not in f], chunksize=12) for y in r]
    G = defaultdict(list); [G[x[0], x[1]].append(i) for i, x in enumerate(X)]; up = [x[5]-x[6]-.004 > 0 for x in X]; dn = [x[5] < -.004 for x in X]; B = {k: (sum(up[i] for i in v)/len(v), sum(dn[i] for i in v)/len(v)) for k, v in G.items()}
    MS = ("2015", "2020", "2023", "2027"); mm = [0 if x[0] < "2020" else 1 if x[0] < "2023" else 2 for x in X]; print("baris", len(X))
    def jalan(kel, cetak):
        S = defaultdict(lambda: [[0, 0, 0, 0., 0., 0.] for _ in range(3)])
        for i, x in enumerate(X):
            L, K, V = kel[i]
            if L < 0: continue
            b = B[x[0], x[1]]
            for kk in ((L, K, V), (L, K, None), (L, None, None)):
                q = S[kk][mm[i]]; q[0] += 1; q[1] += up[i]; q[2] += dn[i]; q[3] += b[0]; q[4] += b[1]; q[5] += x[5]-x[6]-.004
        n = [0, 0]
        for kk, M in sorted(S.items(), key=str):
            c = all(M[z][0] >= (60, 25, 30)[z] for z in range(3))
            u = c and all(m[1] >= .6*m[0] and m[1]-m[3] >= .1*m[0] and m[5] > 0 for m in M); d = c and all(m[2] >= .65*m[0] and m[2]-m[4] >= .1*m[0] for m in M); n[0] += u; n[1] += d
            if cetak and c and (u or d or min(m[2]/m[0]-m[4]/m[0] for m in M) >= .07 or min(m[1]/m[0]-m[3]/m[0] for m in M) >= .05): print(("LOLOS " if u or d else "      ")+f"buka {LG[kk[0]]:9s} kemarin {KM[kk[1]] if kk[1] is not None else '-':9s} volume {'-' if kk[2] is None else '>=2x' if kk[2] else '<2x':5s} | "+" | ".join(f"n {m[0]:5d} naik {100*m[1]/m[0]:.0f} ({100*m[3]/m[0]:.0f}) turun {100*m[2]/m[0]:.0f} ({100*m[4]/m[0]:.0f}) bersih {100*m[5]/m[0]:+.1f}%" for m in M))
        return n
    print("lolos NAIK/TURUN", jalan([(x[2], x[3], x[4]) for x in X], True))
    for s in range(5):
        random.seed(s); K = [None]*len(X)
        for v in G.values():
            w = v[:]; random.shuffle(w)
            for i, j in zip(v, w): K[i] = X[j][2:5]
        print("acak", s, jalan(K, False))

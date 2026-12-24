# Kekokohan VWAP (PROTOKOL_niche6.txt): apakah masih ada sesudah ARA dan lonjakan dibuang? python uji_vwap.py <folder prices BEI>
import csv, glob, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
def satu(p):
    k = os.path.basename(p)[:-4]; b = []; o = []; D = []
    for r in csv.DictReader(open(p, encoding="utf-8")):
        try: b.append((r["date"], *[float(r[q] or 0) for q in ("high", "low", "close", "previous", "volume", "value", "bid", "offer")]))
        except ValueError: pass
    b = [x for x in b if x[0] <= "2026-12-21" and x[3] > 0 and x[4] > 0]
    for i in range(61, len(b)-1):
        t, h, l, c, pr, v, nl, bd, of = b[i]; y = b[i+1]
        if not v or not y[5] or st.median(x[6] for x in b[i-60:i]) < 1e9: continue
        m = y[3]/y[4]; hi = max(y[1], y[3])/y[4]; lo = (min(y[2], y[3]) if y[2] > 0 else y[3])/y[4]; r = c/pr-1; v20 = sum(x[5] for x in b[i-20:i])/20; tk = min(3, int(st.pstdev(x[3]/x[4] for x in b[i-60:i])/.0167)); D.append((t, tk, hi >= 1.02, lo <= .98))
        if c*v/nl-1 >= .03: o.append((t, tk, hi >= 1.02, lo <= .98, m-1, c*v/nl-1, v >= 3*v20, c == h and of == 0 and bd > 0 and r >= .095, r >= .07 and v >= 5*v20, c == h, k))
    return o, D
if __name__ == "__main__":
    with Pool(1) as pl: R = pl.map(satu, glob.glob(os.path.join(sys.argv[1], "*.csv")), chunksize=20)
    G = defaultdict(lambda: [0, 0, 0]); X = [y for a, _ in R for y in a]
    for _, D in R:
        for t, tk, a, z in D: q = G[t, tk]; q[0] += 1; q[1] += a; q[2] += z
    for nm, f in (("tutup >=+6% rata, vol>=3x", lambda x: x[5] >= .06 and x[6]), ("  yang ARA", lambda x: x[5] >= .06 and x[6] and x[7]), ("  BUKAN ARA", lambda x: x[5] >= .06 and x[6] and not x[7]), ("  bukan ARA, tutup=tertinggi", lambda x: x[5] >= .06 and x[6] and not x[7] and x[9]), ("  bukan ARA, bukan lonjakan", lambda x: x[5] >= .06 and x[6] and not x[7] and not x[8]), (">=+10% rata, bukan ARA", lambda x: x[5] >= .1 and not x[7])):
        s = []
        for a, z in (("2020", "2022"), ("2022", "2024"), ("2024", "2027")):
            L = [x for x in X if a <= x[0] < z and f(x)]
            if L: s.append(f"n {len(L)} +2% {100*sum(x[2] for x in L)/len(L):.0f} ({100*st.fmean(G[x[0], x[1]][1]/G[x[0], x[1]][0] for x in L):.0f}) -2% {100*sum(x[3] for x in L)/len(L):.0f} ({100*st.fmean(G[x[0], x[1]][2]/G[x[0], x[1]][0] for x in L):.0f}) tutup {100*st.fmean(x[4] for x in L):+.1f}%")
        print(nm, "|", " | ".join(s))

# Kekokohan RIGHTS (PROTOKOL_niche6.txt). python uji_rights.py <folder prices BEI> <cache>
import bisect, csv, glob, json, os, random, statistics as st, sys
from multiprocessing import Pool
def satu(p):
    k = os.path.basename(p)[:-4]; b = []
    for r in csv.DictReader(open(p, encoding="utf-8")):
        try: b.append((r["date"], *[float(r[q] or 0) for q in ("high", "low", "close", "previous", "volume", "value", "listed_shares")]))
        except ValueError: pass
    b = [x for x in b if x[0] <= "2026-12-21" and x[3] > 0 and x[4] > 0]; n = len(b); g = [x[3]/x[4]-1 for x in b]; K = [1.0]; [K.append(K[-1]*(1+q)) for q in g[1:]]; o = []
    for i in range(61, n-5):
        a = b[i][4]/b[i-1][3]
        if .4 <= a <= .97 and b[i][7] < 1.9*max(1, b[i-1][7]) and st.median(x[6] for x in b[i-60:i]) >= 1e9:
            ls = b[i-1][7]; j = min(n-1, i+60); tb = b[j][7]/ls-1 if ls else 0
            o.append((b[i][0], k, a, tb, i, K, [x[0] for x in b], [x[1]/x[3] for x in b], [x[2]/x[3] for x in b]))
    return o
if __name__ == "__main__":
    with Pool(2) as pl: V = [y for r in pl.imap_unordered(satu, glob.glob(os.path.join(sys.argv[1], "*.csv")), chunksize=20) for y in r]
    ih = [(x["t"], x["c"]) for x in json.load(open(os.path.join(sys.argv[2], "IHSG_15th.json"))) if x.get("c")]; T = [x[0] for x in ih]; I = [x[1] for x in ih]; pI = lambda t: I[bisect.bisect_right(T, t)-1]
    def r(v, i, a, w, ihsg=True):
        K, X = v[5], v[6]
        return None if i+w >= len(K) or i+a-1 < 0 else K[i+w]/K[i+a-1]-1-(pI(X[i+w])/pI(X[i+a-1])-1 if ihsg else 0)
    f = lambda q: f"n {len(q):2d} turun {100*sum(x < 0 for x in q)/len(q):.0f}% tengah {100*st.median(q):+.1f}%" if q else "n 0"
    A = lambda L, a, w, ih=True: [x for x in (r(v, v[4], a, w, ih) for v in L) if x is not None]
    print("kejadian", len(V)); RI = [v for v in V if v[3] >= .03]; BO = [v for v in V if v[3] < .03]
    for nm, L in (("SEMUA", V), ("saham bertambah >=3% dalam 60 hari (rights/bonus terlaksana)", RI), ("tidak bertambah", BO), ("2020-21", [v for v in V if v[0] < "2022"]), ("2022-23", [v for v in V if "2022" <= v[0] < "2024"]), ("2024-26", [v for v in V if v[0] >= "2024"]), ("penyesuaian 3-10%", [v for v in V if v[2] > .9]), ("penyesuaian >10%", [v for v in V if v[2] <= .9]), ("naik >10% 20 hari sebelumnya", [v for v in V if (r(v, v[4], -20, -1) or 0) > .1]), ("tidak naik", [v for v in V if (r(v, v[4], -20, -1) or 0) <= .1])):
        print(f"{nm[:62]:62s} lawan IHSG: sebelum20 {f(A(L, -20, -1))} | hari ex {f(A(L, 0, 0))} | +5 {f(A(L, 1, 5))} | +10 {f(A(L, 1, 10))} | +20 {f(A(L, 1, 20))}")
    print("tanpa dikurangi IHSG +5:", f(A(V, 1, 5, False)), "| +10:", f(A(V, 1, 10, False)))
    se = [min(v[5][j]*v[8][j] for j in range(v[4]+1, v[4]+6))/v[5][v[4]]-1 for v in V]; print("dalam 5 hari sempat -2%:", f"{100*sum(x <= -.02 for x in se)/len(se):.0f}%", "-5%:", f"{100*sum(x <= -.05 for x in se)/len(se):.0f}%")
    for w in (5, 10, 20):
        o = sum(x < 0 for x in A(V, 1, w))/len(A(V, 1, w)); q = []
        for z in range(500):
            random.seed(z); y = [x for x in (r(v, random.randrange(25, max(26, len(v[5])-w-1)), 1, w) for v in V) if x is not None]; q.append(sum(x < 0 for x in y)/len(y))
        print(f"+{w}: nyata {100*o:.0f}% turun, tanggal acak rata {100*st.fmean(q):.0f}%, acak seekstrem ini {100*sum(x >= o for x in q)/500:.1f}%")
    for v in sorted(V, reverse=True)[:14]: print("   ", v[0], v[1], f"penyesuaian {100*(v[2]-1):+.0f}% saham tambah {100*v[3]:+.0f}% | +5 {100*(r(v, v[4], 1, 5) or 0):+.1f}%")

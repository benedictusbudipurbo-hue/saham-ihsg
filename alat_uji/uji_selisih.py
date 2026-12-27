# PROTOKOL_selisih.txt. python uji_selisih.py <harga bei>   (<60 dtk)
import csv, glob, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 2 else 0; F = lambda x: float(x or 0)
fr = lambda p: 1 if p < 200 else 2 if p < 500 else 5 if p < 2000 else 10 if p < 5000 else 25
DM = int(os.environ.get("DIAM", 4)); HR = int(os.environ.get("HARI", 10))
def saham(p):
    R = [(r["date"], F(r["high"]), F(r["low"]), F(r["close"]), F(r["bid"]), F(r["value"]), F(r["volume"]), F(r["previous"])) for r in csv.DictReader(open(p)) if F(r["close"])]; n = len(R); O = []; k = os.path.basename(p)[:-4]
    aksi = [i > 0 and R[i][7] and R[i][7] != R[i-1][3] for i in range(n)]; md = {}
    layak = []
    for i in range(60, n-1):
        c, b = R[i][3], R[i][4]
        if not b or b <= 55 or fr(b)/b < .01 or not R[i][6]: continue
        q = i//5
        if q not in md: md[q] = st.median(x[5] for x in R[q*5-59 if q*5 >= 59 else 0:q*5+1])
        if md[q] < 1e9: continue
        w = [x[3] for x in R[i-19:i+1]]
        if any(aksi[i-18:i+1]): continue
        layak.append((i, b, max(w)-min(w) <= DM*fr(b)))
    for kt in (1, 0):
        for K in (1, 2):
            bebas = {1: -1, 0: -1}
            for i, b, dm in layak:
                if i < bebas[dm] or aksi[i+1] or not R[i+1][6]: continue
                if not (R[i+1][2] < b if kt else R[i+1][2] <= b): continue
                tg = b+K*fr(b); h = None
                for j in range(i+2, min(n, i+2+HR)):
                    if aksi[j]: h = "x"; break
                    if R[j][6] and (R[j][1] > tg if kt else R[j][1] >= tg): h = tg; break
                else:
                    if i+1+HR >= n: break
                    j = i+1+HR; h = R[j][4] or R[j][3]*.93
                bebas[dm] = j
                if h != "x": O.append((kt, K, dm, R[i][0], h*.9975/(b*1.0015)-1, h == tg, j-i-1, k, R[i+1][5]))
    return O
def ring(nm, X):
    if len(X) < 30: print(nm, "sedikit", len(X)); return
    B = defaultdict(list); [B[x[3][:7]].append(100*x[4]) for x in X]; u = sorted(100*x[4] for x in X); ms = [f([100*x[4] for x in X if a <= x[3] < b] or [0]) for a, b in (("2020", "2022"), ("2022", "2024"), ("2024", "2027"))]
    print(f"{nm:26s} bersih {f(u):+.2f}% t {tt([f(v) for v in B.values()]):+.1f} tengah {st.median(u):+.2f} | laku {100*sum(x[5] for x in X)/len(X):.0f}% untung {100*sum(z > 0 for z in u)/len(u):.0f}% 5% terburuk {u[len(u)//20]:+.1f} | masa {' '.join(f'{m:+.2f}' for m in ms)} | hari {f(x[6] for x in X):.1f} n {len(X)} saham {len({x[7] for x in X})}")
if __name__ == "__main__":
    with Pool(3) as p: O = [o for r in p.imap_unordered(saham, glob.glob(os.path.join(sys.argv[1], "*.csv")), 16) for o in r]
    for kt in (1, 0):
        for K in (1, 2):
            for dm in (True, False): ring(f"{'KETAT' if kt else 'LONGGAR'} k{K} {'DIAM' if dm else 'tidak diam'}", [o for o in O if o[:3] == (kt, K, dm)])

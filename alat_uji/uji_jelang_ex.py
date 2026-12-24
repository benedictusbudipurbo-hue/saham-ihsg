# Harga menjelang & sesudah ex dividen (PROTOKOL_niche2.txt J). python uji_jelang_ex.py cache/<tgl>
import bisect, glob, json, math, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
def satu(p):
    try: b = [x for x in json.load(open(p)) if x.get("c") and x.get("l") and x.get("o") and "2014-06" <= x["t"] <= "2026-12-21"]; dv = json.load(open(p.replace("_15th", "_div")))
    except Exception: return []
    k = os.path.basename(p)[:-10]; T = [x["t"] for x in b]; out = []
    for t, d in dv:
        e = bisect.bisect_left(T, t)
        if e < 80 or e+21 > len(b) or t < "2015" or T[e] != t: continue
        c = b[e-1]["c"]; y = d/c
        if not 0 < y < .4 or st.median((x.get("v") or 0)*x["c"] for x in b[e-60:e]) < 1e9 or any(abs(b[j]["c"]/b[j-1]["c"]-1) > .36 for j in range(e-10, e+20)): continue
        o10 = b[e-10]["o"]; L = lambda a, z, dd: min(min(x["l"], x["c"]) for x in b[a:z])+dd
        out.append((t, k, y, b[e]["o"]/c-1, b[e]["c"]/c-1, (min(L(e-10, e, 0), L(e, e+10, 0)))/o10-1, min(L(e-10, e, 0), L(e, e+10, d))/o10-1, b[e+9]["c"]/c-1, (b[e+9]["c"]+d)/c-1, (b[e+19]["c"]+d)/c-1, c/b[e-10]["o"]-1, L(e, e+10, 0)/c-1, (b[e+19]["c"])/b[e]["o"]-1))
    return out
if __name__ == "__main__":
    with Pool(3) as pl: X = [y for r in pl.imap_unordered(satu, [f for f in glob.glob(os.path.join(sys.argv[1], "*_15th.json")) if "IHSG" not in f], chunksize=12) for y in r]
    P = lambda L, f: f"{100*sum(map(f, L))/len(L):.0f}%"; M = lambda L, j: f"{100*st.median(x[j] for x in L):+.1f}%"
    def cetak(nm, L):
        if len(L) < 12: return print(nm, len(L))
        print(f"{nm:14s} n {len(L):4d} {len({x[1] for x in L}):3d} sh | beli 10 hr sebelum ex: sempat -3% {P(L, lambda x: x[5] <= -.03)} (dividen ditambahkan {P(L, lambda x: x[6] <= -.03)}) | naik 10 hr jelang ex tengah {M(L, 10)} | hari ex: tutup vs kemarin {M(L, 4)}, turun >= dividen {P(L, lambda x: x[4] <= -x[2])} | 10 hr sesudah ex: harga {M(L, 7)}, termasuk dividen {M(L, 8)} rugi {P(L, lambda x: x[8] < 0)}, 20 hr {M(L, 9)} rugi {P(L, lambda x: x[9] < 0)} | dalam 10 hr harga >= dividen di bawah harga sebelum ex {P(L, lambda x: x[11] <= -x[2])} | beli buka hari ex, 20 hr {M(L, 12)}")
    for a, z in ((0, .01), (.01, .02), (.02, .04), (.04, .07), (.07, .4)): cetak(f"hasil {100*a:.0f}-{100*z:.0f}%", [x for x in X if a <= x[2] < z])
    for y in range(2015, 2027): cetak(f"{y} >=4%", [x for x in X if x[2] >= .04 and x[0][:4] == str(y)])

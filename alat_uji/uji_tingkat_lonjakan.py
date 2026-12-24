# PROTOKOL_niche2.txt K. python uji_tingkat_lonjakan.py cache/<tgl>
import glob, json, os, statistics as st, sys, itertools
from multiprocessing import Pool
def satu(p):
    try: b = [x for x in json.load(open(p)) if x.get("c") and x.get("h") and x.get("l") and x.get("o") and "2013-10" <= x["t"] <= "2026-12-21"]
    except Exception: return []
    k = os.path.basename(p)[:-10]; c = [x["c"] for x in b]; v = [x.get("v") or 0 for x in b]; n = len(b); out = []; r = lambda i, w: sum(c[i-w+1:i+1])/w
    for i in range(200, n-10):
        if b[i]["t"] < "2015" or not .07 <= c[i]/c[i-1]-1 < .36 or not v[i] or v[i] < 5*sum(v[i-19:i+1])/20 or not v[i+1]: continue
        med = st.median(v[j]*c[j] for j in range(i-59, i+1)); o = b[i+1]["o"]
        if med < 1e9 or abs(o/c[i]-1) > .36 or any(abs(c[j]/c[j-1]-1) > .36 for j in range(i+1, i+11)): continue
        g = [c[j]/c[j-1]-1 for j in range(i-59, i)]; lo = min(min(x["l"], x["c"]) for x in b[i+1:i+11] if x.get("v"))/o-1; m20, m50, m200 = r(i, 20), r(i, 50), r(i, 200)
        out.append((b[i]["t"], k, lo, b[i+10]["c"]/o-1, {"tren turun": m20 < m50 < m200, "di bawah MA200": c[i] < m200, "naik >=15% 5 hari": c[i]/c[i-5]-1 >= .15, "gejolak >=4%": st.pstdev(g) >= .04, "harga <=100": c[i] <= 100, "transaksi <Rp3 M": med < 3e9, "sering diam": sum(q == 0 for q in g) >= 18, "IHSG di bawah MA200": None}))
    return out
if __name__ == "__main__":
    I = [x for x in json.load(open(os.path.join(sys.argv[1], "IHSG_15th.json"))) if x.get("c")]; ih = {I[i]["t"]: I[i]["c"] < sum(x["c"] for x in I[i-199:i+1])/200 for i in range(200, len(I))}
    with Pool(3) as pl: X = [y for r in pl.imap_unordered(satu, [f for f in glob.glob(os.path.join(sys.argv[1], "*_15th.json")) if "IHSG" not in f], chunksize=12) for y in r]
    for x in X: x[4]["IHSG di bawah MA200"] = ih.get(x[0], False)
    MS = (("2015", "2020"), ("2020", "2023"), ("2023", "2027")); f = lambda L, t: 100*sum(x[2] <= -t for x in L)/max(1, len(L))
    def uji(nm, o):
        s, lolos = "", True
        for a, z in MS:
            A = [x for x in X if a <= x[0] < z and o(x[4])]; B = [x for x in X if a <= x[0] < z and not o(x[4])]; lolos &= len(A) >= 40 and f(A, .05)-f(B, .05) >= 5 and f(A, .02) >= 94
            s += f" | n {len(A):3d}: -2% {f(A, .02):.0f} -5% {f(A, .05):.0f} ({f(B, .05):.0f}) -10% {f(A, .1):.0f} ({f(B, .1):.0f}) tengah {100*st.median([x[3] for x in A] or [0]):+.0f}% ({100*st.median([x[3] for x in B] or [0]):+.0f})"
        print(("LOLOS " if lolos else "      ")+f"{nm:40s}"+s); return lolos
    N = list(X[0][4]); print(len(X), "lonjakan;   (dalam kurung = lonjakan lain)"); L = [n for n in N if uji(n, lambda d: d[n])]
    print("gabungan dua:"); [uji(f"{a} + {b}", lambda d: d[a] and d[b]) for a, b in itertools.combinations(L or N[:4], 2)]

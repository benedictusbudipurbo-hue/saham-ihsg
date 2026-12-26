# PROTOKOL_terbang.txt. python uji_terbang.py <harga bei> <cache/tgl>
import csv, glob, json, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from pembanding import kunci
from uji_jualbuka import muat, fr
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 2 and st.stdev(d) else 0
CI = ["tutup di tertinggi", "terkunci ARA", "tertinggi 250 hari", "harga < 200", "asing beli >=10%", "nilai >= 10 M", "turun 20% sebelumnya", "naik >= 15%"]
def saham(a):
    b = muat(a); n = len(b); O = []; tr = -99; X = {}
    if n < 90: return O
    if a[0]: X = {r["date"]: (float(r["value"] or 0)/float(r["volume"]), (float(r["foreign_buy"] or 0)-float(r["foreign_sell"] or 0))/float(r["volume"])) for r in csv.DictReader(open(a[0])) if float(r["volume"] or 0)}
    C = [x[4]*x[7] for x in b]; K = [{"t": x[0], "h": x[2], "l": x[3], "c": x[4], "v": x[5]} for x in b]
    for i in range(61, n-1):
        x, y = b[i], b[i+1]
        if not x[5] or not y[5] or not y[1]: continue
        nl = st.median(z[6] for z in b[i-59:i+1])
        if nl < 1e9: continue
        r = C[i]/C[i-1]-1; L = .07 <= r < .36 and x[5] >= 5*sum(z[5] for z in b[i-19:i+1])/20 and i-tr >= 10; g = C[i+20]/(y[1]*y[7])-1 if i+20 < n else None
        if g is not None and not -.95 < g < 9: g = None
        w = X.get(y[0], (0, 0))[0]; w = w if y[3]*.999 <= w <= y[2]*1.001 else None; ci = None
        if L: tr = i; ci = (x[4] >= x[2]*.9999, kunci(K, i) == 1, C[i] >= max(C[max(0, i-249):i+1]), x[4] < 200, X[x[0]][1] >= .1 if x[0] in X else None, nl >= 1e10, C[i-1]/C[i-61]-1 <= -.2 if i > 61 else False, r >= .15)
        O.append((y[0], L, y[1]/y[4]-1, (y[1]-fr(y[1]))/y[4]-1, None if w is None else w/y[4]-1, g, ci))
    return O
if __name__ == "__main__":
    FB, C = sys.argv[1:3]; MS = (("semua", "2020", "9"), ("20-21", "2020", "2022"), ("22-23", "2022", "2024"), ("24-26", "2024", "9"))
    with Pool(3) as p:
        E = [x for r in p.imap_unordered(saham, [(q, os.path.join(C, os.path.basename(q)[:-4]+"_15th.json")) for q in glob.glob(os.path.join(FB, "*.csv"))], chunksize=12) for x in r]
        Y = [x for r in p.imap_unordered(saham, [("", q) for q in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in q], chunksize=12) for x in r if x[0] < "2020"]
    def rata(X, j):
        R = defaultdict(list); [R[x[0]].append(x[j]) for x in X if x[j] is not None]; return {t: f(v) for t, v in R.items() if len(v) >= 20}
    print("A. dibanding harga tutup hari itu (di atas saham lain)")
    for nm, j in (("harga buka", 2), ("buka - 1 fraksi", 3), ("rata-rata transaksi", 4)):
        R = rata(E, j); s = f"  {nm:20s}"
        for m, a, z in MS:
            G = [(x[0], x[j], x[j]-R[x[0]]) for x in E if x[1] and x[j] is not None and x[0] in R and a <= x[0] < z]; D = defaultdict(list); [D[g[0][:7]].append(g[2]) for g in G]
            s += f" | {m} n {len(G)} {100*f(g[1] for g in G):+.2f}% (lebih {100*f(g[2] for g in G):+.2f}, t {tt([f(v) for _, v in sorted(D.items())]):+.1f}) di atas tutup {100*f(g[1] > 0 for g in G):.0f}%"
        print(s)
    RE, RY = rata(E, 5), rata(Y, 5); print("\nB. dari buka sampai hari ke-20, di atas saham lain; beda ada ciri - tanpa")
    for k, nm in enumerate(CI):
        s = f"  {nm:21s}"; H = []
        for m, X, R, a, z in (("CARI 20-23", E, RE, "2020", "2024"), ("PERIKSA 24-26", E, RE, "2024", "9"), ("Yahoo 15-19", Y, RY, "2015", "2020")):
            G = [(x[0][:7], x[6][k], x[5]-R[x[0]], x[5] >= .2) for x in X if x[1] and x[5] is not None and x[0] in R and a <= x[0] < z and x[6][k] is not None]; P, T = [g for g in G if g[1]], [g for g in G if not g[1]]
            if len(P) < 15 or len(T) < 15: H.append(None); s += f" | {m} tidak cukup ({len(P)})"; continue
            D = [f(g[2] for g in P if g[0] == b)-f(g[2] for g in T if g[0] == b) for b in sorted({g[0] for g in P} & {g[0] for g in T})]; t = tt(D); H.append((f(D), t))
            s += f" | {m} n {len(P)}/{len(T)} {100*f(g[2] for g in P):+.1f}/{100*f(g[2] for g in T):+.1f} tengah {100*st.median(g[2] for g in P):+.1f} t {t:+.1f} terbang {100*f(g[3] for g in P):.0f}/{100*f(g[3] for g in T):.0f}%"
        c, p2, y = H; ar = c and p2 and c[0]*p2[0] > 0 and (y is None or c[0]*y[0] > 0)
        print(s, "->", "gugur di cari" if not c or abs(c[1]) < 2 else "CALON KUAT" if ar and abs(p2[1]) >= 2 else "PEMBANDING" if ar else "gugur")

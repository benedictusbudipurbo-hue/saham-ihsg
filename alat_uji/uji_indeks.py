# PROTOKOL_gabungan.txt GB. python uji_indeks.py <folder prices BEI> <jkse_lama.json>
import bisect, csv, glob, json, os, statistics as st, sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from multiprocessing import Pool
TJ = "2020-02-28 2020-05-29 2020-08-31 2020-11-30 2021-02-26 2021-05-27 2021-08-31 2021-11-30 2022-02-25 2022-05-31 2022-08-31 2022-11-30 2023-02-28 2023-05-31 2023-08-31 2023-11-30 2024-02-29 2024-05-31 2024-08-30 2024-11-25 2025-02-28 2025-05-28 2025-08-26 2025-11-24 2026-02-27 2026-05-29 2026-08-31 2026-11-30".split()
MS = lambda t: 0 if t < "2022" else 1 if t < "2024" else 2; W = (1, 5, 20, 60)
def baca(p):
    b = []
    for r in csv.DictReader(open(p, encoding="utf-8")):
        try: b.append((r["date"], float(r["close"] or 0), float(r["previous"] or 0), float(r["volume"] or 0), float(r["value"] or 0), float(r["foreign_buy"] or 0), float(r["foreign_sell"] or 0)))
        except ValueError: pass
    b = [x for x in b if x[0] <= "2026-12-21" and x[1] > 0 and x[2] > 0]; K = [1.0]; [K.append(K[-1]*x[1]/x[2]) for x in b[1:]]; return b, K
def satu(p):
    k = os.path.basename(p)[:-4]; b, K = baca(p); n = len(b); E = []; D = []; md = 0; T = set(TJ)
    for i in range(61, n-1):
        if i % 5 == 1 or not md: md = st.median(x[4] for x in b[i-60:i])
        if md < 1e9 or not b[i][3]: continue
        r = tuple(K[i+w]/K[i]-1 if i+w < n else None for w in W); D.append((b[i][0], r)); z = (b[i][5]-b[i][6])/b[i][3]
        if b[i][4] >= 2*md and abs(z) >= .2: E.append((b[i][0], k, "asing jual" if z < 0 else "asing beli", b[i][0] in T, b[i][1]/b[i][2]-1, r))
    return E, D
if __name__ == "__main__":
    F, J = sys.argv[1:3]; w7 = timezone(timedelta(hours=7)); r = json.load(open(J))["chart"]["result"][0]; ih = [(datetime.fromtimestamp(t, w7).strftime("%Y-%m-%d"), c) for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c]; TI = [x[0] for x in ih]; I = lambda t: ih[bisect.bisect_right(TI, t)-1][1]
    print("GB1 daftar berita, selisih vs IHSG: rata [tengah] %kalah"); A = defaultdict(list); rinci = []
    for r in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "indeks_msci.csv"), encoding="utf-8")):
        p = os.path.join(F, r["kode"]+".csv")
        if not os.path.exists(p): print("tanpa data", r["kode"]); continue
        b, K = baca(p); T = [x[0] for x in b]; u = bisect.bisect_left(T, r["umum"]); e = bisect.bisect_right(T, r["efektif"])-1
        def s(i, j): return K[j]/K[i]/(I(T[j])/I(T[i]))-1 if 0 <= i < len(K) and j < len(K) else None
        v = (s(u-20, u-1), s(u-1, u), s(u, e), s(e-1, e), s(e, e+5), s(e, e+20), s(e, e+60)); A["masuk" if r["arah"] == "masuk" else "keluar/turun"].append((r["efektif"], v)); rinci.append((r["efektif"], r["kode"], r["arah"], [None if x is None else round(100*x) for x in v]))
    N = ("20h sebelum umum", "hari umum", "umum->efektif", "hari efektif", "+5", "+20", "+60")
    for a, L in A.items():
        for lb, f in (("semua", lambda t: True), ("2024-25", lambda t: t < "2026"), ("2026", lambda t: t >= "2026")):
            print(" ", a, lb, " | ".join(f"{nm} {100*st.fmean(q):+.1f} [{100*st.median(q):+.1f}] {100*sum(x < 0 for x in q)/len(q):.0f}% n{len(q)}" for j, nm in enumerate(N) if len(q := [v[j] for t, v in L if f(t) and v[j] is not None]) >= 3))
    print([x for x in rinci if x[0] >= "2026-11"])
    with Pool(1) as pl: R = pl.map(satu, glob.glob(os.path.join(F, "*.csv")), chunksize=20)
    G = defaultdict(lambda: [[0, 0.0] for _ in W])
    for r in R:
        for t, y in r[1]:
            for z, x in zip(G[t], y):
                if x is not None: z[0] += 1; z[1] += x
    print("GB2 jejak asing pada hari efektif, sesudahnya dibanding saham likuid tanggal sama: rata [tengah] %menang")
    for a in ("asing jual", "asing beli"):
        for tj in (True, False):
            L = [e for r in R for e in r[0] if e[2] == a and e[3] == tj]
            for j, w in enumerate(W):
                o = []
                for m in range(3):
                    q = [e[5][j]-G[e[0]][j][1]/G[e[0]][j][0] for e in L if MS(e[0]) == m and e[5][j] is not None]
                    if len(q) >= 10: o.append(f"n{len(q)} {100*st.fmean(q):+.1f} [{100*st.median(q):+.1f}] {100*sum(x > 0 for x in q)/len(q):.0f}%")
                print(f"  {a} {'TINJAUAN' if tj else 'hari lain'} +{w}h", " | ".join(o))

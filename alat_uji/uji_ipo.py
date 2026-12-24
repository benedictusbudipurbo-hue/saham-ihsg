# PROTOKOL_niche3.txt O & P. python uji_ipo.py cache/<tgl> <stocks.csv> <folder prices BEI>
import bisect, csv, glob, json, math, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
def muat(p):
    try: b = [(x["t"], x["o"], x["c"], (x.get("v") or 0)*x["c"]) for x in json.load(open(p)) if x.get("c") and x.get("o") and "2012" <= x["t"] <= "2026-12-21"]
    except Exception: b = []
    return os.path.basename(p)[:-10], b
def beredar(p):
    R = [r for r in csv.DictReader(open(p, encoding="utf-8")) if r["close"] and r["listed_shares"]]; o = []
    for a, z in zip(R, R[1:]):
        s0, s1, c0, c1 = float(a["listed_shares"]), float(z["listed_shares"]), float(a["close"]), float(z["close"])
        if s0 > 0 and c0 > 0 and c1 > 0 and 1.05 <= s1/s0 <= 20 and s1*c1/(s0*c0) >= 1+.5*(s1/s0-1): o.append((os.path.basename(p)[:-4], z["date"], s1/s0-1))
    return o
if __name__ == "__main__":
    fs = [f for f in glob.glob(os.path.join(sys.argv[1], "*_15th.json")) if "IHSG" not in f]
    with Pool(3) as pl: H = dict(pl.map(muat, fs, chunksize=20)); N = [x for r in pl.map(beredar, glob.glob(os.path.join(sys.argv[3], "*.csv")), chunksize=20) for x in r]
    D = {k: defaultdict(list) for k in (5, 20, 60)}; IX = {k: {x[0]: i for i, x in enumerate(b)} for k, b in H.items()}
    def ret(k, i, h):
        b = H[k]
        if i+h-1 >= len(b) or not b[i][3] or any(abs(b[j][2]/b[j-1][2]-1) > .36 for j in range(i+1, i+h)): return None
        return b[i+h-1][2]/b[i][1]-1
    for k, b in H.items():                                  # dasar tanggal sama (saham >= Rp1 M dalam 20 hari)
        for i in range(260, len(b), 1):
            if b[i][0] >= "2014" and i % 3 == 0 and sum(x[3] for x in b[i-20:i])/20 >= 1e9:
                for h in D:
                    if (r := ret(k, i, h)) is not None: D[h][b[i][0]].append(r)
    B = {h: {t: (st.fmean(v), sum(x > .004 for x in v)/len(v), sum(x < -.004 for x in v)/len(v)) for t, v in d.items() if len(v) >= 15} for h, d in D.items()}
    def cetak(nm, L, h, MS):
        s = []; ok = {1: True, -1: True}
        for a, z in MS:
            M = [(t, r) for t, r in L if a <= t < z and t in B[h]]
            if len(M) < 10: s.append(f"n {len(M)}"); ok = {1: False, -1: False}; continue
            n = 100*sum(r > .004 for t, r in M)/len(M); d = 100*sum(r < -.004 for t, r in M)/len(M); bn, bd = 100*st.fmean(B[h][t][1] for t, r in M), 100*st.fmean(B[h][t][2] for t, r in M)
            for q, v, w in ((1, n, bn), (-1, d, bd)): ok[q] &= len(M) >= 30 and v >= 65 and v-w >= 10
            s.append(f"n {len(M):3d} naik {n:.0f} ({bn:.0f}) turun {d:.0f} ({bd:.0f}) rata {100*st.fmean(r for t, r in M):+.1f} lebih {100*st.fmean(r-B[h][t][0] for t, r in M):+.1f} tengah {100*st.median(r for t, r in M):+.1f}")
        print(("LOLOS " if ok[1] or ok[-1] else "      ")+f"{nm:30s} {h:2d} hr | "+" | ".join(s))
    L = {r["code"]: r["listing_date"] for r in csv.DictReader(open(sys.argv[2], encoding="utf-8"))}; ipo = [k for k, b in H.items() if len(b) > 30 and "2013" <= L.get(k, "") <= "2026-12" and 0 <= (int(b[0][0][:4])*372+int(b[0][0][5:7])*31+int(b[0][0][8:]))-(int(L[k][:4])*372+int(L[k][5:7])*31+int(L[k][8:])) <= 6]; print("IPO", len(ipo), "| saham bertambah", len(N))
    for m in (1, 5, 10, 20, 60, 120, 160, 180, 250, 375, 500):
        for h in (5, 20, 60): cetak(f"IPO hari ke-{m+1}", [(H[k][m][0], r) for k in ipo if m < len(H[k]) and (r := ret(k, m, h)) is not None], h, (("2013", "2020"), ("2020", "2023"), ("2023", "2027")))
    for a, z in ((.05, .25), (.25, 1), (1, 20), (.05, 20)):
        for h in (5, 20, 60): cetak(f"saham +{100*a:.0f}..{100*z:.0f}%", [(H[k][IX[k][t]+1][0], r) for k, t, g in N if a <= g < z and k in H and t in IX[k] and IX[k][t]+1 < len(H[k]) and (r := ret(k, IX[k][t]+1, h)) is not None], h, (("2020", "2023"), ("2023", "2027")))

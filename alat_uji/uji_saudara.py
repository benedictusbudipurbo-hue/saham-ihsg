# PROTOKOL_niche2.txt L. python uji_saudara.py cache/<tgl>
import glob, json, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from latihan import fraksi
A = {"volume 3-5x, naik >=7%": lambda d: d["g"] >= .07 and 3 <= d["v"] < 5, "volume 3-5x, naik >=15%": lambda d: d["g"] >= .15 and 3 <= d["v"] < 5, "volume 2-3x, naik >=15%": lambda d: d["g"] >= .15 and 2 <= d["v"] < 3,
 "volume >=5x, naik 3-7%": lambda d: .03 <= d["g"] < .07 and d["v"] >= 5, "volume >=5x, naik <3%": lambda d: -.03 < d["g"] < .03 and d["v"] >= 5, "naik >=15% apa pun volumenya": lambda d: d["g"] >= .15, "tutup di batas atas (ARA)": lambda d: d["ara"],
 "ARA + volume <1,5x": lambda d: d["ara"] and d["v"] < 1.5, "naik >=30% 5 hari": lambda d: d["r5"] >= .3, "naik >=50% 5 hari": lambda d: d["r5"] >= .5, "naik >=50% 20 hari": lambda d: d["r20"] >= .5, "buka loncat >=5% lalu tutup di bawah buka": lambda d: d["gap"] >= .05 and d["cb"] < 0,
 "naik >=7%, ekor atas panjang": lambda d: d["g"] >= .07 and d["ekor"] >= .5, "RSI2>95 + naik >=15% 5 hari": lambda d: d["r2"] > 95 and d["r5"] >= .15}
def satu(p):
    try: b = [x for x in json.load(open(p)) if x.get("c") and x.get("h") and x.get("l") and x.get("o") and "2014-06" <= x["t"] <= "2026-12-21"]
    except Exception: return []
    k = os.path.basename(p)[:-10]; c = [x["c"] for x in b]; v = [x.get("v") or 0 for x in b]; n = len(b); g = [0]+[c[i]/c[i-1]-1 for i in range(1, n)]; out = []; u = d = 0; R = [50]*n; kunci = -99
    for i in range(1, n): q = c[i]-c[i-1]; u = (u+max(q, 0))/2; d = (d+max(-q, 0))/2; R[i] = 100*u/(u+d) if u+d else 50
    for i in range(61, n-10):
        v20 = sum(v[i-19:i+1])/20
        if g[i] >= .07 and v20 and v[i] >= 5*v20: kunci = i
        if b[i]["t"] < "2015" or not v[i] or not v[i+1] or abs(g[i]) > .36 or i-kunci <= 10 or any(abs(g[j]) > .36 for j in range(i+1, i+11)): continue
        o = b[i+1]["o"]; x = b[i]
        if abs(o/c[i]-1) > .36 or st.median(v[j]*c[j] for j in range(i-59, i+1)) < 1e9: continue
        sg = st.pstdev(g[i-59:i+1]); lo = min(min(y["l"], y["c"]) for y in b[i+1:i+11] if y.get("v"))/o-1; pr = c[i-1]; lim = .35 if pr <= 200 else .25 if pr <= 5000 else .2; H = x["h"]-x["l"]
        D = {"g": g[i], "v": v[i]/v20, "ara": x["c"] == x["h"] and g[i] >= lim-1.3*fraksi(pr)/pr, "r5": c[i]/c[i-5]-1, "r20": c[i]/c[i-20]-1, "gap": x["o"]/pr-1, "cb": x["c"]/x["o"]-1, "ekor": (x["h"]-max(x["o"], x["c"]))/H if H else 0, "r2": R[i]}
        out.append((x["t"], k, 0 if sg < .02 else 1 if sg < .03 else 2 if sg < .05 else 3, lo, b[i+10]["c"]/o-1, sum(1 << z for z, f in enumerate(A.values()) if f(D))))
    return out
if __name__ == "__main__":
    with Pool(3) as pl: X = [y for r in pl.imap_unordered(satu, [f for f in glob.glob(os.path.join(sys.argv[1], "*_15th.json")) if "IHSG" not in f], chunksize=12) for y in r]
    g = defaultdict(lambda: [0, 0])
    for x in X: q = g[x[0], x[2]]; q[0] += 1; q[1] += x[3] <= -.02
    P = lambda L: 100*sum(x[3] <= -.02 for x in L)/max(1, len(L)); W = lambda L: 100*sum(g[x[0], x[2]][1]/g[x[0], x[2]][0] for x in L)/max(1, len(L)); print(len(X), f"baris; semua {P(X):.0f}%")
    for z, nm in enumerate(A):
        L = [x for x in X if x[5] >> z & 1]; M = [[x for x in L if a <= x[0] < b] for a, b in (("2015", "2020"), ("2020", "2023"), ("2023", "2027"))]; Y = [P([x for x in L if x[0][:4] == str(y)]) for y in range(2015, 2027)]
        ok = all(len(m) >= 100 and P(m) >= 90 and P(m)-W(m) >= 8 for m in M) and sum(y >= 88 for y in Y) >= 10
        print(("LOLOS " if ok else "      ")+f"{nm:42s} "+" | ".join(f"n {len(m):4d} {P(m):.0f} (biasa {W(m):.0f})" for m in M)+f" | -5% {100*sum(x[3] <= -.05 for x in L)/max(1, len(L)):.0f} tengah 10 hr {100*st.median(x[4] for x in L):+.1f}% | tahun {min(Y):.0f}-{max(Y):.0f}, >=88: {sum(y >= 88 for y in Y)}/12")

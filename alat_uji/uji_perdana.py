# PROTOKOL_perdana.txt. python uji_perdana.py <harga bei> <jkse_rapi.json>   (<20 dtk)
import csv, glob, json, os, statistics as st, sys
from bisect import bisect_right
from collections import defaultdict
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 2 else 0
J = json.load(open(sys.argv[2])); JT = [x[0] for x in J]; F = lambda x: float(x or 0)
def ambil(p):
    R = list(csv.DictReader(open(p)))
    if not R or R[0]["date"] <= "2020-01-06": return None
    a = R[0]; h = F(a["previous"])
    if not h or not F(a["volume"]) or not F(a["close"]): return "buang"
    g = 1.0; B = []; pc = h   # g = faktor aksi korporasi
    for r in R[:260]:
        c, pv = F(r["close"]), F(r["previous"])
        if not c: continue
        if B and pv and abs(pv/pc-1) > .001: g *= pc/pv
        pc = c; B.append((c*g, F(r["bid"])*g, F(r["offer"]), c >= F(r["high"]) and c > pv, F(r["value"]), F(r["volume"]) > 0))
    def jual(i):
        while i < len(B) and not B[i][1]: i += 1
        return (B[i][1]/h*.9975-1, i) if i < len(B) else (B[-1][0]/h*.8-1, i)   # tak pernah ada bid: dianggap rugi 20% dari harga terakhir
    kunci = lambda i: B[i][3] and not B[i][2]
    i2 = 0
    while i2 < len(B)-1 and kunci(i2): i2 += 1
    ih = bisect_right(JT, a["date"])-2; o = {"t": a["date"], "k": os.path.basename(p)[:-4], "h": h, "ramai": kunci(0), "nilai": F(a["tradable_shares"])*h, "pasar": J[ih][1]/J[ih-60][1]-1, "hari": i2, "arb": not B[0][1], "trx": B[0][4]}
    for n, i in (("S1", 0), ("S2", i2), ("S3", 4), ("S4", 19), ("S5", 119)): o[n] = jual(i)[0] if i < len(B) else None
    o["lama"] = jual(0)[1]; return o
if __name__ == "__main__":
    X = [ambil(p) for p in glob.glob(os.path.join(sys.argv[1], "*.csv"))]; print("dibuang", X.count("buang")); X = sorted((x for x in X if isinstance(x, dict)), key=lambda x: x["t"]); n = len(X)
    def ring(nm, X, s):
        v = [100*x[s] for x in X if x[s] is not None]
        if len(v) < 8: return
        B = defaultdict(list); [B[x["t"][:7]].append(100*x[s]) for x in X if x[s] is not None]; u = sorted(v)
        print(f"{nm:26s} {s} n {len(v):3d} rata {f(v):+.1f} t bulan {tt([f(b) for b in B.values()]):+.1f} tengah {st.median(v):+.1f} untung {100*sum(x > 0 for x in v)/len(v):.0f}% 10% terburuk {u[len(u)//10]:+.1f} terburuk {u[0]:+.0f}")
    print(f"IPO {n}, terkunci batas atas hari pertama {sum(x['ramai'] for x in X)}, hari pertama tanpa pembeli {sum(x['arb'] for x in X)}, hari terkunci rata {f(x['hari'] for x in X if x['ramai']):.1f}")
    for s in ("S1", "S2", "S3", "S4", "S5"): ring("semua", X, s)
    for y in range(2020, 2027): Y = [x for x in X if x["t"][:4] == str(y)]; print(y, f"ramai {100*f(x['ramai'] for x in Y):.0f}%", end=" "); ring("", Y, "S1"); ring("", Y, "S2")
    for i, x in enumerate(X): x["lalu"] = f(q["S1"] for q in X[i-5:i]) if i >= 5 else None
    md = st.median(x["nilai"] for x in X); ml = st.median(x["lalu"] for x in X if x["lalu"] is not None)
    for nm, c in (("ramai", lambda x: x["ramai"]), ("tidak ramai", lambda x: not x["ramai"]), ("penawaran kecil", lambda x: x["nilai"] < md), ("penawaran besar", lambda x: x["nilai"] >= md), ("IHSG 60 hari naik", lambda x: x["pasar"] > 0), ("IHSG 60 hari turun", lambda x: x["pasar"] <= 0), ("5 IPO lalu bagus", lambda x: x["lalu"] is not None and x["lalu"] >= ml), ("5 IPO lalu jelek", lambda x: x["lalu"] is not None and x["lalu"] < ml)):
        Y = [x for x in X if c(x)]; print(f"ramai {100*f(x['ramai'] for x in Y):3.0f}%", end=" "); ring(nm, Y, "S1"); ring(nm, Y, "S2")
    print("PENJATAHAN, pesanan sama besar; hasil per rupiah yang benar-benar menjadi saham | per rupiah dipesan")
    for s in ("S1", "S2"):
        for a in (1, .2, .1, .05, .02, .01, 0):
            w = [a if x["ramai"] else 1 for x in X]; u = sum(p*x[s] for p, x in zip(w, X)); Y = defaultdict(float); [Y.__setitem__(x["t"][:4], Y[x["t"][:4]]+p*x[s]) for p, x in zip(w, X)]
            print(f"  {s} ramai diterima {100*a:3.0f}%: {100*u/sum(w):+.2f}% | {100*u/n:+.2f}% | tahun untung {sum(v > 0 for v in Y.values())}/7")
        r = sum(x[s] for x in X if x["ramai"]); q = sum(x[s] for x in X if not x["ramai"]); print(f"  {s} impas bila yang ramai diterima {100*-q/r:.1f}%" if q < 0 else f"  {s} yang tidak ramai pun untung")
    json.dump(X, open(os.path.join(os.path.dirname(sys.argv[2]), "perdana.json"), "w"))

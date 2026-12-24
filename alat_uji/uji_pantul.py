# Kekokohan J: pantulan sesudah jatuh & turun menjelang ex dividen. python uji_pantul.py cache/<tgl>
import bisect, glob, json, math, os, pickle, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from latihan import fraksi
def satu(p):
    try: b = [x for x in json.load(open(p)) if x.get("c") and x.get("h") and x.get("l") and x.get("o") and "2013-06" <= x["t"] <= "2026-12-21"]
    except Exception: return []
    k = os.path.basename(p)[:-10]; n = len(b); c = [x["c"] for x in b]; v = [x.get("v") or 0 for x in b]; g = [0]+[c[i]/c[i-1]-1 for i in range(1, n)]; out = []
    try: dv = sorted((x["t"], x["d"]) for x in json.load(open(p.replace("_15th", "_div"))) if x.get("d"))
    except Exception: dv = []
    u = d = 0; R = [50]*n
    for i in range(1, n): q = c[i]-c[i-1]; u = (u*13+max(q, 0))/14; d = (d*13+max(-q, 0))/14; R[i] = 100*u/(u+d) if u+d else 50
    for i in range(61, n-20):
        if b[i]["t"] < "2015" or not v[i] or not v[i+1] or abs(g[i]) > .36: continue
        if st.median(v[j]*c[j] for j in range(i-59, i+1)) < 1e9 or any(abs(g[j]) > .36 for j in range(i+1, i+21)): continue
        o = b[i+1]["o"]
        if abs(o/c[i]-1) > .36: continue
        m = o+fraksi(o); sg = st.pstdev(g[i-59:i+1]); H = [x["h"] for x in b[i+1:i+21]]; kena = {}
        for t in (.05, .08): kena[t] = next((z for z, h in enumerate(H) if h >= m*(1+t)+fraksi(m)*0), None)
        j = bisect.bisect_right(dv, (b[i]["t"], 9e18)); ex = None
        if j < len(dv) and dv[j][0] <= b[i+20]["t"]: ex = dv[j][1]
        lo = min(min(x["l"], x["c"]) for x in b[i+1:i+21])/o-1
        lod = min((min(x["l"], x["c"])+(ex if ex and x["t"] >= dv[j][0] else 0)) for x in b[i+1:i+21])/o-1
        out.append((b[i]["t"], k, 0 if sg < .02 else 1 if sg < .03 else 2 if sg < .05 else 3, c[i], c[i]/c[i-5]-1, R[i], c[i] < min(c[i-60:i]), kena[.05] is not None, kena[.08] is not None, c[i+20]/m-1, min(c[i+1:i+21])/m-1, lo, lod, (ex or 0)/c[i], ex is not None, c[i] > sum(c[i-49:i+1])/50, v[i]/(sum(v[i-19:i+1])/20)))
    return out
if __name__ == "__main__":
    with Pool(3) as pl: X = [y for r in pl.imap_unordered(satu, [f for f in glob.glob(os.path.join(sys.argv[1], "*_15th.json")) if "IHSG" not in f], chunksize=12) for y in r]
    U = lambda x, t=.08, by=.004: (t if x[8 if t == .08 else 7] else x[9])-by
    g = defaultdict(list); [g[x[0], x[2]].append(x) for x in X]; B = {k: (st.fmean(U(x) for x in v), sum(x[8] for x in v)/len(v), st.fmean(x[9]-.004 for x in v)) for k, v in g.items()}
    print("baris", len(X))
    def cetak(nm, L, by=.004):
        if len(L) < 15: return print(f"{nm:46s} n {len(L)}")
        s = defaultdict(list); [s[x[0][:7]].append(U(x)-B[x[0], x[2]][0]) for x in L]; m = st.fmean(q for w in s.values() for q in w); se = math.sqrt(sum(sum(q-m for q in w)**2 for w in s.values()))/len(L); r = [x for x in L if not x[8]]
        print(f"{nm:46s} n {len(L):5d} {len({x[1] for x in L}):3d} sh {len(s):3d} bln | +8% {100*sum(x[8] for x in L)/len(L):.0f}% (biasa {100*st.fmean(B[x[0], x[2]][1] for x in L):.0f}) rata {100*st.fmean(U(x, by=by) for x in L):+.1f}% di atas biasa {100*m:+.1f}% (t bln {m/se if se else 0:+.1f}) | gagal rata {100*st.fmean([U(x) for x in r] or [0]):+.0f}% | pegang 20 hr {100*st.fmean(x[9]-.004 for x in L):+.1f}% (biasa {100*st.fmean(B[x[0], x[2]][2] for x in L):+.1f}) | sempat rugi>15% {100*sum(x[10] <= -.15 for x in L)/len(L):.0f}%")
    A = lambda r, rs, ds, lo=0, hi=9e9: [x for x in X if x[4] <= -r and x[5] < rs and (x[6] or not ds) and lo < x[3] <= hi]
    for r in (.10, .15, .20, .25, .30): cetak(f"jatuh >={100*r:.0f}% 5 hr", A(r, 101, 0)); cetak(f"  + tembus dasar 60 hr", A(r, 101, 1)); cetak(f"  + RSI14<30", A(r, 30, 0)); cetak(f"  + RSI14<20", A(r, 20, 0))
    for lo, hi in ((0, 60), (60, 100), (100, 200), (200, 500), (500, 2000), (2000, 9e9)): cetak(f"jatuh >=15%, tembus dasar, harga {lo}-{hi:.0f}", A(.15, 101, 1, lo, hi))
    for y in range(2015, 2027): cetak(f"{y} jatuh >=15% + tembus dasar 60", [x for x in A(.15, 101, 1) if x[0][:4] == str(y)])
    for y in range(2015, 2027): cetak(f"{y} sama, harga <=100", [x for x in A(.15, 101, 1, 0, 100) if x[0][:4] == str(y)])
    cetak("biaya 1%: jatuh >=15% + dasar", A(.15, 101, 1), .01); cetak("biaya 2%: sama, harga <=100", A(.15, 101, 1, 0, 100), .02)
    print("TURUN menjelang ex dividen (ex dalam 20 hari ke depan), 3% di bawah harga buka")
    f = lambda L, j: f"{100*sum(x[j] <= -.03 for x in L)/max(1, len(L)):.0f}%"
    for a, z in ((0, .01), (.01, .02), (.02, .04), (.04, .07), (.07, .5)):
        for nm, o in (("semua", lambda x: True), ("di atas MA50", lambda x: x[15])):
            L = [x for x in X if x[14] and a <= x[13] < z and o(x)]; print(f"  hasil dividen {100*a:.0f}-{100*z:.0f}% {nm:12s} n {len(L):5d} harga {f(L, 11)} | sesudah dividen ditambahkan {f(L, 12)}")
    L = [x for x in X if not x[14]]; print("  tanpa ex dividen:", f(L, 11))

# Bedah pola "sesudah lonjakan": naik >= 7% & volume >= 5x rata-rata 20 hari, saham likuid. Deskriptif SESUDAH pola lolos brankas (PROTOKOL_niche.txt).
import glob, json, os, statistics as st, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from latihan import fraksi
def satu(p):
    try: b = [x for x in json.load(open(p)) if x.get("c") and x.get("h") and x.get("l") and x.get("o") and "2014-06" <= x["t"] <= "2026-12-21"]
    except Exception: return []
    out = []; k = os.path.basename(p)[:-10]; n = len(b)
    for i in range(60, n-5):
        a, z, y = b[i-1], b[i], b[i+1]; g = z["c"]/a["c"]-1; v = z.get("v") or 0
        if z["t"] < "2015" or not .03 <= g < .36 or not v or not (y.get("v") or 0): continue
        v20 = sum(q.get("v") or 0 for q in b[i-19:i+1])/20; med = st.median((q.get("v") or 0)*q["c"] for q in b[i-59:i+1])
        if med < 1e9 or abs(y["o"]/z["c"]-1) > .36 or abs(b[i+5]["c"]/y["o"]-1) > .8: continue
        out.append((z["t"], k, g, v/v20, y["o"]/z["c"]-1, y["c"]/y["o"]-1, y["c"]/z["c"]-1, y["h"]/y["o"]-1, y["l"]/y["o"]-1, b[i+3]["c"]/y["o"]-1, b[i+5]["c"]/y["o"]-1, z["c"] == z["h"], fraksi(z["c"])/z["c"], b[i+5]["c"]/z["c"]-1, (z["c"]-z["l"])/(z["h"]-z["l"]) if z["h"] > z["l"] else 1))
    return out
P = lambda v: f"{100*v:.0f}%"; Q = lambda v: f"{100*v:+.2f}%"
def cetak(nm, x):
    if len(x) < 20: print(f"{nm:34s} n {len(x)}"); return
    print(f"{nm:34s} n {len(x):5d} {len({q[1] for q in x}):4d} sh | buka vs tutup {Q(st.median(q[4] for q in x))} | tutup<buka(>0,4%) {P(sum(q[5]<-.004 for q in x)/len(x))} rata {Q(st.fmean(q[5] for q in x))} tengah {Q(st.median(q[5] for q in x))} | tutup-tutup turun {P(sum(q[6]<0 for q in x)/len(x))} rata {Q(st.fmean(q[6] for q in x))} | 5 hr dari buka turun {P(sum(q[10]<-.004 for q in x)/len(x))} rata {Q(st.fmean(q[10] for q in x))} | sempat naik>=3% dari buka {P(sum(q[7]>=.03 for q in x)/len(x))}")
if __name__ == "__main__":
    with Pool(3) as pl: X = [y for r in pl.imap_unordered(satu, [f for f in glob.glob(os.path.join(sys.argv[1], "*_15th.json")) if "IHSG" not in f], chunksize=12) for y in r]
    L = [x for x in X if x[2] >= .07 and x[3] >= 5]
    cetak("SEMUA naik>=7% & vol>=5x", L)
    for y in range(2015, 2027): cetak(f"  {y}", [x for x in L if x[0][:4] == str(y)])
    cetak("naik 3-7% & vol>=5x", [x for x in X if x[2] < .07 and x[3] >= 5]); cetak("naik>=7% & vol 2-5x", [x for x in X if x[2] >= .07 and 2 <= x[3] < 5]); cetak("naik>=7% & vol <2x", [x for x in X if x[2] >= .07 and x[3] < 2])
    for a, z in ((-.5, -.005), (-.005, .005), (.005, .02), (.02, .05), (.05, .5)): cetak(f"  buka besok {100*a:+.1f}..{100*z:+.1f}%", [x for x in L if a <= x[4] < z])
    for a, z in ((.07, .1), (.1, .15), (.15, .2), (.2, .36)): cetak(f"  naik {100*a:.0f}-{100*z:.0f}%", [x for x in L if a <= x[2] < z])
    cetak("  tutup di tertinggi", [x for x in L if x[11]]); cetak("  tutup di bawah tengah rentang", [x for x in L if x[14] < .5]); cetak("  fraksi < 1% harga", [x for x in L if x[12] < .01]); cetak("  fraksi >= 1% harga", [x for x in L if x[12] >= .01])
    json.dump([[*x[:2], *[round(float(v), 4) for v in x[2:]]] for x in L], open(sys.argv[2], "w"))

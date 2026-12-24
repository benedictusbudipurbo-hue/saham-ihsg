# Periksa M dengan harga resmi BEI. python uji_buka_bei.py cache/<tgl> <folder prices BEI>
import csv, glob, json, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from latihan import fraksi
def satu(a):
    p, C = a; k = os.path.basename(p)[:-4]; Y = {}
    try: Y = {x["t"]: x for x in json.load(open(os.path.join(C, k+"_15th.json"))) if x.get("c") and x.get("o")}
    except Exception: pass
    b = []
    for r in csv.DictReader(open(p, encoding="utf-8")):
        try: b.append((r["date"], *[float(r[q] or 0) for q in ("open", "high", "low", "close", "volume", "value", "previous", "frequency")]))
        except ValueError: pass
    o = []
    for i in range(61, len(b)):
        t, op, h, l, c, v, nl, pr, fq = b[i]
        if t > "2026-12-21" or c <= 0 or pr <= 0 or not v or st.median(x[6] for x in b[i-60:i]) < 1e9: continue
        kem = b[i-1][4]/b[i-1][7]-1 if b[i-1][7] > 0 else 0; v20 = sum(x[5] for x in b[i-20:i])/20; y = Y.get(t); yo = y["o"] if y else 0; yp = None
        o.append((t, k, op/pr-1 if op > 0 else None, c/op-1 if op > 0 else None, fraksi(op)/op if op > 0 else 0, kem, b[i-1][5] >= 2*v20, yo/pr-1 if yo else None, c/yo-1 if yo else None, op, yo, l, h, pr, c))
    return o
if __name__ == "__main__":
    with Pool(3) as pl: X = [y for r in pl.imap_unordered(satu, [(f, sys.argv[1]) for f in glob.glob(os.path.join(sys.argv[2], "*.csv"))], chunksize=12) for y in r]
    ada = [x for x in X if x[2] is not None]; print("baris", len(X), "dengan harga buka BEI", len(ada), min(x[0] for x in ada))
    P = lambda L, f: f"{100*sum(map(f, L))/max(1, len(L)):.0f}%"
    U = [x for x in X if x[7] is not None and -.36 < x[7] <= -.05 and abs(x[5]) < .03]; V = [x for x in U if x[2] is not None]
    print(f"Yahoo bilang buka <=-5% sesudah hari biasa: {len(U)}; ada harga buka BEI {len(V)}; BEI setuju (selisih <=1%) {sum(abs(x[9]/x[10]-1) <= .01 for x in V)}; BEI juga <=-5%: {sum(x[2] <= -.05 for x in V)}; harga buka Yahoo di luar rentang terendah-tertinggi BEI: {sum(not x[11]*.999 <= x[10] <= x[12]*1.001 for x in U)}")
    [print("   ", x[0], x[1], "kemarin", x[13], "buka BEI", x[9], "buka Yahoo", x[10], "rendah", x[11], "tutup", x[14]) for x in V[::max(1, len(V)//10)][:10]]
    g = defaultdict(list); [g[x[0]].append(x) for x in ada]; BU = {t: (sum(x[3]-x[4]-.004 > 0 for x in v)/len(v), sum(x[3] < -.004 for x in v)/len(v)) for t, v in g.items()}
    print("POLA DIULANG DENGAN HARGA BUKA BEI")
    for nm, o in (("buka <=-5%", lambda q: q <= -.05), ("buka -5..-2%", lambda q: -.05 < q <= -.02), ("buka -2..-0,5%", lambda q: -.02 < q <= -.005), ("buka 0,5..2%", lambda q: .005 <= q < .02), ("buka 2..5%", lambda q: .02 <= q < .05), ("buka >=5%", lambda q: .05 <= q < .36)):
        for km, w in (("biasa", lambda q: abs(q) < .03), ("naik 3-7", lambda q: .03 <= q < .07), ("naik >=7", lambda q: q >= .07), ("turun <=-3", lambda q: q <= -.03)):
            L = [x for x in ada if o(x[2]) and w(x[5])]
            if len(L) >= 15: print(f"  {nm:15s} kemarin {km:10s} n {len(L):5d} {len({x[0] for x in L}):3d} tgl | naik {P(L, lambda x: x[3]-x[4]-.004 > 0)} (biasa {100*st.fmean(BU[x[0]][0] for x in L):.0f}) turun {P(L, lambda x: x[3] < -.004)} (biasa {100*st.fmean(BU[x[0]][1] for x in L):.0f}) bersih beli {100*st.fmean(x[3]-x[4]-.004 for x in L):+.2f}% tengah {100*st.median(x[3] for x in L):+.1f}%")

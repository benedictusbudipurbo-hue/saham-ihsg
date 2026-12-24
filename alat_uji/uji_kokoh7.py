# Kekokohan putaran 7: IPO lepas ARA, ARB kering / hari ke-3+. python uji_kokoh7.py <folder prices BEI> <stocks.csv>
import csv, glob, os, random, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
from uji_putaran7 import satu, MS
if __name__ == "__main__":
    LS = {r["code"]: r["listing_date"] for r in csv.DictReader(open(sys.argv[2], encoding="utf-8"))}
    fl = sorted(glob.glob(os.path.join(sys.argv[1], "*.csv")))
    with Pool(3) as pl: R = pl.map(satu, [(f, LS) for f in fl], chunksize=12)
    p = lambda L: f"{100*sum(L)/len(L):.0f}% (n {len(L)})" if L else "-"
    print("IPO: hanya PELEPASAN PERTAMA tiap saham (satu saham satu suara)")
    for nm, f in (("lepas pertama", lambda x: 1), ("lepas pertama & tutup turun", lambda x: x[10] < 0), ("lepas pertama & tutup naik", lambda x: x[10] >= 0)):
        o = []; k2 = []; bs = []; r5 = []
        for r in R:
            for x in r[0]:
                if not x[2] and x[3] >= 1:
                    if f(x): o.append(x); bs.append([y for y in r[0] if y[1] > x[1]+5] or [x])
                    break
        for m in range(3):
            q = [x for x in o if MS(x[0]) == m]; k2.append(f"-5% {p([x[5] for x in q])} +5% {p([x[9] for x in q])} tutup turun {p([x[6] for x in q])} tengah {100*st.median(x[8] for x in q):+.1f}%")
        ac = []; random.seed(3)
        for _ in range(500): ac.append(sum(random.choice(b)[5] for b in bs)/len(bs))
        ny = sum(x[5] for x in o)/len(o); print("  ", nm, "|", " | ".join(k2), f"| semua {100*ny:.0f}% vs hari lain saham sama {100*st.fmean(ac):.0f}%, acak>=nyata {100*sum(a >= ny for a in ac)/500:.1f}%")
    print("ARB: -5% / -2% besok"); L = [x for r in R for x in r[1] if x[1] < 0]
    for nm, f in (("semua", lambda x: 1), ("volume <=0,3x", lambda x: x[5] <= .3), ("volume <=0,3x & harga >=100", lambda x: x[5] <= .3 and x[8] >= 100), ("hari ke-3+", lambda x: x[4] >= 3), ("hari ke-3+ & harga >=100", lambda x: x[4] >= 3 and x[8] >= 100), ("volume >1x", lambda x: x[5] > 1), ("hari ke-1", lambda x: x[4] == 1)):
        q = [x for x in L if f(x)]; g = defaultdict(list); d = defaultdict(list)
        for x in q: g[x[11]].append(x[3]); d[x[0]].append(x[3])
        kini = [x for x in q if x[0] >= "2026-10-19"]; b15 = [x for x in q if "2025-04-08" <= x[0] < "2026-10-19"]; b20 = [x for x in q if "2023-09-04" <= x[0] < "2025-04-08"]
        print("  ", nm, "| per masa -5%", "/".join(p([x[3] for x in q if MS(x[0]) == m]) for m in range(3)), f"| satu saham satu suara {100*st.fmean(st.fmean(v) for v in g.values()):.0f}% ({len(g)}) | satu tanggal satu suara {100*st.fmean(st.fmean(v) for v in d.values()):.0f}% ({len(d)}) | batas 20-35%: {p([x[3] for x in b20])} | 15%: {p([x[3] for x in b15])} | 7% kini: -5% {p([x[3] for x in kini])} -2% {p([x[2] for x in kini])}")
    q = [x for x in L if x[8] >= 124 and (x[5] <= .3 or x[4] >= 3)]; g = defaultdict(list); [g[x[11]].append(x[3]) for x in q]; w = [x for x in L if not (x[8] >= 124 and (x[5] <= .3 or x[4] >= 3))]
    print("DIPASANG: ARB, harga >=124, volume <=0,3x ATAU hari ke-3+ :", "/".join(p([x[3] for x in q if MS(x[0]) == m]) for m in range(3)), "| semua", p([x[3] for x in q]), f"| satu saham satu suara {100*st.fmean(st.fmean(v) for v in g.values()):.0f}%", "| 7% kini", p([x[3] for x in q if x[0] >= "2026-10-19"]), "| ARB lain", "/".join(p([x[3] for x in w if MS(x[0]) == m]) for m in range(3)))

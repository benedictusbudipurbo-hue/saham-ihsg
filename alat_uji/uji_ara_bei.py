# Cocokkan pola ARA/ARB dengan harga resmi BEI (terkunci = tidak ada penawaran jual / beli saat tutup). python uji_ara_bei.py <folder prices BEI>
import csv, glob, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
def satu(p):
    b = []; k = os.path.basename(p)[:-4]
    for r in csv.DictReader(open(p, encoding="utf-8")):
        try: b.append((r["date"], *[float(r[q] or 0) for q in ("open", "high", "low", "close", "previous", "volume", "value", "bid", "offer")]))
        except ValueError: pass
    o = []; ra = rb = 0
    for i in range(61, len(b)-1):
        t, op, h, l, c, pr, v, nl, bd, of = b[i]
        if t > "2026-12-21" or c <= 0 or pr <= 0: continue
        r = c/pr-1; A = v > 0 and c == h and of == 0 and bd > 0 and r >= .095; B = v > 0 and c == l and bd == 0 and of > 0 and r <= -.045; ra = ra+1 if A else 0; rb = rb+1 if B else 0; y = b[i+1]
        if not v or st.median(x[7] for x in b[i-60:i]) < 1e9 or not y[6] or y[4] <= 0 or abs(y[5]/c-1) > .02: continue
        o.append((t, k, ra, rb, max(y[2], y[4])/c-1, min(y[3] or y[4], y[4])/c-1, y[4]/c-1, y[1]/c-1 if y[1] > 0 else None, c, y[4]/y[1]-1 if y[1] > 0 else None))
    return o
if __name__ == "__main__":
    with Pool(1) as pl: X = [y for r in pl.imap_unordered(satu, glob.glob(os.path.join(sys.argv[1], "*.csv")), chunksize=20) for y in r]
    P = lambda L, f: 100*sum(map(f, L))/len(L) if L else 0; g = defaultdict(list); [g[x[0]].append(x) for x in X]
    for nm, q, s in (("ARA (tidak ada penjual)", 2, 1), ("ARB (tidak ada pembeli)", 3, -1)):
        print(nm); f2 = (lambda x: x[4] >= .02) if s > 0 else (lambda x: x[5] <= -.02); f5 = (lambda x: x[4] >= .05) if s > 0 else (lambda x: x[5] <= -.05); fc = (lambda x: x[6] > 0) if s > 0 else (lambda x: x[6] < 0)
        BU = {t: P(v, f2) for t, v in g.items()}
        for lb, w in [("semua", lambda x: True), ("hari ke-1", lambda x: x[q] == 1), ("hari ke-2", lambda x: x[q] == 2), ("hari ke-3+", lambda x: x[q] >= 3), ("harga<=100", lambda x: x[8] <= 100), ("harga>100", lambda x: x[8] > 100)]+[(str(y), lambda x, y=y: x[0][:4] == str(y)) for y in range(2020, 2027)]:
            L = [x for x in X if x[q] and w(x)]
            if len(L) >= 15: b = [x for x in L if x[7] is not None]; print(f"  {lb:11s} n {len(L):4d} {len({x[0] for x in L}):3d}tgl | sentuh 2% {P(L, f2):.0f} (biasa {st.fmean(BU[x[0]] for x in L):.0f}) 5% {P(L, f5):.0f} | tutup searah {P(L, fc):.0f} rata {100*st.fmean(x[6] for x in L):+.1f}%"+(f" | buka searah {P(b, lambda x: s*x[7] > 0):.0f} rata buka {100*st.fmean(x[7] for x in b):+.1f}%, tutup vs buka {100*st.fmean(x[9] for x in b):+.1f}% turun {P(b, lambda x: x[9] < 0):.0f}" if len(b) >= 15 else ""))

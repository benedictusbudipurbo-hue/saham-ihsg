# Pola "sesudah lonjakan" diulang HANYA dengan data resmi BEI (bukan Yahoo) + jenjang akurasi. python uji_lonjakan_bei.py <folder prices>
import csv, glob, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
def satu(p):
    k = os.path.basename(p)[:-4]; b = []
    for r in csv.DictReader(open(p, encoding="utf-8")):
        try: b.append((r["date"], *[float(r.get(q) or 0) for q in ("open", "high", "low", "close", "volume", "value", "frequency", "previous")]))
        except ValueError: pass
    b = [x for x in b if x[5] > 0 and x[4] > 0]; out = []
    for i in range(61, len(b)-1):
        z, y = b[i], b[i+1]; a = z[8] or b[i-1][4]
        if y[1] <= 0 or st.median(x[6] for x in b[i-59:i+1]) < 1e9: continue
        v20 = st.fmean(x[5] for x in b[i-19:i+1]); f20 = st.fmean(x[7] for x in b[i-20:i]) or 1
        out.append((z[0], k, z[4]/a-1, z[5]/v20, z[7]/f20, y[1]/z[4]-1, y[4]/y[1]-1, y[3]/y[1]-1, y[2]/y[1]-1, z[4]))
    return out
def cetak(nm, L, B):
    if len(L) < 15: return print(f"{nm:52s} n {len(L)}")
    n = len(L); f = lambda g: 100*sum(map(g, L))/n
    print(f"{nm:52s} n {n:5d} {len({x[1] for x in L}):3d} sh | tutup<buka {f(lambda x: x[6] < -.004):.0f}% (biasa {100*st.fmean(B[x[0]] for x in L):.0f}) tengah {100*st.median(x[6] for x in L):+.1f}% | sempat di bawah buka >=1% {f(lambda x: x[7] <= -.01):.0f}% >=2% {f(lambda x: x[7] <= -.02):.0f}% >=3% {f(lambda x: x[7] <= -.03):.0f}% | sempat naik >=2% {f(lambda x: x[8] >= .02):.0f}% | tidak naik lagi >=2% saat tutup {f(lambda x: x[6] < .02):.0f}%")
if __name__ == "__main__":
    with Pool(3) as pl: X = [y for r in pl.imap_unordered(satu, glob.glob(os.path.join(sys.argv[1], "*.csv")), chunksize=12) for y in r]
    g = defaultdict(list); [g[x[0]].append(x[6] < -.004) for x in X]; B = {t: st.fmean(v) for t, v in g.items()}; print("baris BEI", len(X), min(g), max(g))
    cetak("semua hari", X, B); L = [x for x in X if x[2] >= .07 and x[3] >= 5]; cetak("naik>=7% & volume>=5x", L, B)
    for y in range(2020, 2027): cetak(f"  {y}", [x for x in L if x[0][:4] == str(y)], B)
    for a, z in ((2020, 2023), (2023, 2027)):
        M = [x for x in X if str(a) <= x[0][:4] < str(z)]; print(f"JENJANG {a}-{z-1}")
        for f in (5, 8, 12, 20): cetak(f"  naik>=10% frekuensi>={f}x", [x for x in M if x[2] >= .1 and x[4] >= f], B)
        for f in (5, 8, 12): cetak(f"  + buka -0,5..+3%, frekuensi>={f}x", [x for x in M if x[2] >= .1 and x[4] >= f and -.005 <= x[5] < .03], B)
        cetak("  + harga>=100, buka -0,5..+3%, frek>=8x", [x for x in M if x[2] >= .1 and x[4] >= 8 and x[9] >= 100 and -.005 <= x[5] < .03], B)

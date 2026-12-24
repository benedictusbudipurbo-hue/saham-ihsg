# Periksa ulang lonjakan.py terhadap harga buka yang salah catat. python uji_lonjakan_ulang.py cache/<tgl> <folder prices BEI>
import csv, glob, json, os, statistics as st, sys
from multiprocessing import Pool
def satu(a):
    p, D = a; k = os.path.basename(p)[:-10]; E = {}; out = []
    try:
        for r in csv.DictReader(open(os.path.join(D, k+".csv"), encoding="utf-8")): E[r["date"]] = tuple(float(r[q] or 0) for q in ("open", "high", "low", "close", "volume", "value"))
    except Exception: pass
    try: b = [(x["t"], x["o"], x["h"], x["l"], x["c"], x.get("v") or 0) for x in json.load(open(p)) if x.get("c") and x.get("h") and x.get("l") and x.get("o") and "2014-06" <= x["t"] <= "2026-12-21"]
    except Exception: b = []
    B = [(t, *v[:5]) for t, v in sorted(E.items()) if v[3] > 0 and v[4] > 0 and t <= "2026-12-21"]
    for sumber, s in (("Y", b), ("B", B)):
        for i in range(61, len(s)-10):
            t, o, h, l, c, v = s[i]
            if t < "2015" or not v or not .07 <= c/s[i-1][4]-1 < .36 or v < 5*sum(x[5] for x in s[i-19:i+1])/20 or st.median(x[5]*x[4] for x in s[i-59:i+1]) < 1e9: continue
            y = s[i+1]
            if y[1] <= 0 or not y[5] or abs(y[1]/c-1) > .36 or any(abs(s[j][4]/s[j-1][4]-1) > .36 for j in range(i+1, i+11)): continue
            lo = [min(min(x[3], x[4]) for x in s[i+1:i+1+n] if x[5])/y[1]-1 for n in (1, 5, 10)]; sah = y[3]*.999 <= y[1] <= y[2]*1.001
            e = E.get(y[0]); beda = None if sumber == "B" or not e else (e[2]*.999 <= y[1] <= e[1]*1.001)
            out.append((sumber, t, lo, y[4]/y[1]-1, sah, beda, y[1]/c-1, k))
    return out
if __name__ == "__main__":
    with Pool(3) as pl: X = [y for r in pl.imap_unordered(satu, [(f, sys.argv[2]) for f in glob.glob(os.path.join(sys.argv[1], "*_15th.json")) if "IHSG" not in f], chunksize=12) for y in r]
    def cetak(nm, L):
        n = max(1, len(L)); print(f"{nm:52s} n {len(L):4d} | -2% dalam 1/5/10 hr "+"/".join(f"{100*sum(x[2][j] <= -.02 for x in L)/n:.0f}" for j in range(3))+f" | -5% 10 hr {100*sum(x[2][2] <= -.05 for x in L)/n:.0f} | besok tutup<buka {100*sum(x[3] < -.004 for x in L)/n:.0f} | rata tutup vs buka {100*sum(x[3] for x in L)/n:+.1f}%")
    Y = [x for x in X if x[0] == "Y"]; cetak("Yahoo semua", Y); cetak("Yahoo, buka di dalam rentang Yahoo", [x for x in Y if x[4]]); cetak("Yahoo, buka DI LUAR rentang Yahoo", [x for x in Y if not x[4]])
    for a, z in (("2015", "2020"), ("2020", "2023"), ("2023", "2027")): cetak(f"  sah {a}-{int(z)-1}", [x for x in Y if x[4] and x[5] is not False and a <= x[1] < z])
    cetak("Yahoo 2020+, di luar rentang resmi BEI", [x for x in Y if x[5] is False]); cetak("DATA RESMI BEI (buka tersedia)", [x for x in X if x[0] == "B"])
    for y in range(2015, 2027): cetak(f"  {y} sah", [x for x in Y if x[4] and x[5] is not False and x[1][:4] == str(y)])

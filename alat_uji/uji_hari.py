# PROTOKOL_hari.txt. python uji_hari.py <folder indeks> <jkse_rapi.json> <harga bei>   (<30 dtk)
import csv, glob, json, os, statistics as st, sys
from collections import defaultdict
from datetime import date
from multiprocessing import Pool
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 5 else 0
def minggu(R):
    """[(tgl, gerak)] -> [[...]] dipisah jeda >= 2 hari tanpa bursa"""
    M, k, s = [], [], None
    for t, r in R:
        o = date.fromisoformat(t).toordinal()
        if s and o-s >= 3: M.append(k); k = []
        k.append((t, r)); s = o
    return M[1:]
def ukur(R):
    """-> {pola: {minggu ISO: selisih}}"""
    o = defaultdict(dict); M = minggu(R); lalu = None
    for w in M:
        if 3 <= len(w) <= 6:
            r = [x for _, x in w]; k = "%d-%02d" % date.fromisoformat(w[1][0]).isocalendar()[:2]; a = r[0]-f(r[1:])
            o["H1"][k] = a; o["H2"][k] = r[-1]-f(r[:-1])
            if lalu and lalu[-1] < 0: o["H3"][k] = a
            if lalu and sum(lalu[-5:]) <= -.03: o["H4"][k] = a
            for i, n in ((0, "awal"), (-1, "akhir")): o[n][k] = r[i]
            for i, n in ((1, "ke-2"), (2, "ke-3")): o[n][k] = r[i]
            if len(r) == 5: o["ke-4"][k] = r[3]
        lalu = [x for _, x in w]
    return o
def baca(b): return [(y[0], max(-.1, min(.1, y[1]/x[1]-1))) for x, y in zip(b, b[1:]) if x[1] and y[1] and y[1] != x[1]]
def saham(p):
    R = list(csv.DictReader(open(p))); z = []; o = []
    for r in R:
        c, q, v = float(r["close"] or 0), float(r["previous"] or 0), float(r["value"] or 0); z.append(v)
        if c and q and v > 0 and len(z) > 60 and st.median(z[-61:-1]) >= 1e9 and abs(c/q-1) < .4: o.append((r["date"], c/q-1))
    return o
if __name__ == "__main__":
    I = {}
    for p in glob.glob(os.path.join(sys.argv[1], "*.json")):
        b = json.load(open(p)); b = [(x[0], x[1]) for x in (b if isinstance(b, list) else list(b.values())[0])]
        wk = sum(date.fromisoformat(x[0]).weekday() > 4 for x in b)/len(b)
        if len(b) > 1000: I[os.path.basename(p)[:-5]] = ukur(baca(b)); print(os.path.basename(p)[:-5], b[0][0], len(b), "akhir pekan %.0f%%" % (100*wk), end="; ")
    print(); ar = {"H1": -1, "H2": 1, "H3": -1, "H4": -1}
    for h, s in ar.items():
        W = defaultdict(list); [W[k].append(x) for o in I.values() for k, x in o[h].items()]; d = [100*f(v) for k, v in sorted(W.items())]; b = [100*f(v) for k, v in sorted(W.items()) if k >= "2012"]; n = [f(o[h].values()) for o in I.values() if len(o[h]) > 30]
        print(f"LUAR {h}: {f(d):+.3f}% t {tt(d):+.1f} | sejak 2012 {f(b):+.3f} t {tt(b):+.1f} | bursa searah {sum(x*s > 0 for x in n)}/{len(n)} minggu {len(d)}")
    print("LUAR tiap hari:", "  ".join(f"{n} {100*f([x for o in I.values() for x in o[n].values()]):+.3f}" for n in ("awal", "ke-2", "ke-3", "ke-4", "akhir")))
    def tampil(nm, o, ms):
        for h in ar: print(f"{nm} {h}:", " | ".join(f"{a}-{b} {100*f(v):+.3f} t {tt(v):+.1f} n{len(v)}" for a, b in ms for v in [[x for k, x in o[h].items() if a <= k[:4] <= b]] if len(v) > 5))
        print(nm, "tiap hari:", "  ".join(f"{n} {100*f(v):+.3f} naik {100*sum(x > 0 for x in v)/len(v):.0f}%" for n in ("awal", "ke-2", "ke-3", "ke-4", "akhir") for v in [list(o[n].values())]), "| sejak 2014", "  ".join(f"{n} {100*f(v):+.3f}" for n in ("awal", "ke-2", "ke-3", "ke-4", "akhir") for v in [[x for k, x in o[n].items() if k >= "2014"]]))
    tampil("IHSG", ukur(baca(json.load(open(sys.argv[2])))), (("1990", "2026"), ("1990", "2001"), ("2002", "2013"), ("2014", "2026")))
    T = defaultdict(list)
    with Pool(3) as p:
        for o in p.imap_unordered(saham, glob.glob(os.path.join(sys.argv[3], "*.csv")), 16): [T[t].append(x) for t, x in o]
    T = {t: v for t, v in T.items() if len(v) >= 50}
    for nm, g in (("SAHAM rata", f), ("SAHAM tengah", st.median)): tampil(nm, ukur([(t, g(v)) for t, v in sorted(T.items())]), (("2020", "2026"), ("2020", "2022"), ("2023", "2026")))

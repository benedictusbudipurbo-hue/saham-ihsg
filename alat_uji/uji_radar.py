# Kekokohan radar gerak (PROTOKOL_kreatif.txt CD). python uji_radar.py <bei|yahoo|lama> <folder>
import csv, glob, json, math, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
def baca(p, j):
    if j == "bei":
        b = []
        for r in csv.DictReader(open(p, encoding="utf-8")):
            try: b.append((r["date"], *[float(r[q] or 0) for q in ("high", "low", "close", "previous", "value", "volume")]))
            except ValueError: pass
        return [(t, max(h, c), min(l, c) if l > 0 else c, c, c/p0, n, v) for t, h, l, c, p0, n, v in b if c > 0 and p0 > 0 and t <= "2026-12-21"]
    if j == "yahoo": b = [(x["t"], x.get("h"), x.get("l"), x["c"], x.get("v") or 0) for x in json.load(open(p)) if x.get("c")][:-1]
    else: b = [(t, h, l, c, v or 0) for t, o, h, l, c, v in json.load(open(p))["b"] if t <= "2010-12-31"]
    return [(t, max(h or c, c), min(l or c, c), c, c/b[i-1][3] if i else 1, v*c, v) for i, (t, h, l, c, v) in enumerate(b)]
def satu(a):
    p, j = a
    try: b = baca(p, j)
    except Exception: return []
    n = len(b); k = os.path.basename(p).split(".")[0].replace("_15th", ""); s = [0.0, 0.0]; o = []; md = 0
    for i in range(1, n): q = b[i][3]/b[i][4]; s.append(s[-1]+math.log(max(b[i][1], q)/min(b[i][2], q))**2)
    for i in range(61, n-1):
        if i % 5 == 1 or not md: md = st.median(x[5] for x in b[i-60:i])
        y = b[i+1]; q = y[3]/y[4]
        if md < 1e9 or not b[i][6] or not y[6] or abs(y[4]-1) > .36: continue
        sg = math.sqrt(.3*(s[i+1]-s[i-4])/5+.4*(s[i+1]-s[i-19])/20+.3*(s[i+1]-s[i-59])/60); rg = math.sqrt(s[i+1]-s[i]); up = y[1]/q-1; dn = 1-y[2]/q
        z = 1 if sg >= .09 and rg >= .2 else -1 if sg <= .02 and rg <= .02 else 0
        g = b[i][4]-1; o.append((b[i][0], k, z, up >= .05, dn >= .05, up < .03 and dn < .03, b[i][3] == b[i][1] and g > .09 or b[i][3] == b[i][2] and g < -.06, y[4] > 1, max(up, dn), md))
    return o
if __name__ == "__main__":
    j, F = sys.argv[1:3]
    with Pool(1 if j != "yahoo" else 2) as pl: X = [x for r in pl.imap_unordered(satu, [(p, j) for p in glob.glob(os.path.join(F, "*.csv" if j == "bei" else "*_15th.json" if j == "yahoo" else "*.json")) if "IHSG" not in p], chunksize=20) for x in r]
    B = [x for x in X if x[2] == 1]; T = [x for x in X if x[2] == -1]; p = lambda L, f: f"{100*sum(map(f, L))/max(1, len(L)):.0f}%"; be = lambda x: x[3] or x[4]; Y = sorted({x[0][:4] for x in X})
    print(j, "BESAR", len(B), p(B, be), "biasa", p(X, be), "| naik>=5%", p(B, lambda x: x[3]), "turun>=5%", p(B, lambda x: x[4]), "dua-duanya", p(B, lambda x: x[3] and x[4]), "tutup naik", p(B, lambda x: x[7]), "| tanpa tutup di ujung (ARA/ARB)", len([x for x in B if not x[6]]), p([x for x in B if not x[6]], be), f"| gerak tengah {100*st.median([x[8] for x in B] or [0]):.0f}%")
    print("   per tahun", " ".join(f"{y}:{p(q, be)}n{len(q)}" for y in Y if (q := [x for x in B if x[0][:4] == y]))); g = defaultdict(list); [g[x[1]].append(be(x)) for x in B]; print("   satu saham satu suara", f"{100*st.fmean(st.fmean(v) for v in g.values()):.0f}% ({len(g)})", "| Rp10 M+", p([x for x in B if x[9] >= 1e10], be))
    print(j, "TENANG", len(T), p(T, lambda x: x[5]), "biasa", p(X, lambda x: x[5]), "| per tahun", " ".join(f"{y}:{p(q, lambda x: x[5])}n{len(q)}" for y in Y if (q := [x for x in T if x[0][:4] == y]))); g = defaultdict(list); [g[x[1]].append(x[5]) for x in T]; print("   satu saham satu suara", f"{100*st.fmean(st.fmean(v) for v in g.values()):.0f}% ({len(g)}) terbanyak", sorted(((len(v), k) for k, v in g.items()), reverse=True)[:8]) if g else 0

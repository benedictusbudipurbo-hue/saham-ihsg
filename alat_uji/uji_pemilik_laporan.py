# PROTOKOL_niche2.txt G (jenis pemilik) & H (kejutan laporan). python uji_pemilik_laporan.py cache/<tgl> <folder data repositori>
import bisect, csv, glob, json, math, os, statistics as st, sys
from collections import defaultdict
C, D = sys.argv[1:3]
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None
H = {}
for p in glob.glob(os.path.join(C, "*_15th.json")):
    k = os.path.basename(p)[:-10]
    b = [x for x in json.load(open(p)) if x.get("c") and "2024-12" <= x["t"] <= "2026-12-21"]
    if k == "IHSG": KAL = [x["t"] for x in b]; continue
    if len(b) > 70: H[k] = (b, [x["t"] for x in b])
def hasil(k, t, hs):
    """masuk di buka hari t; None bila tidak likuid / celah tak wajar"""
    if k not in H: return None
    b, T = H[k]; i = bisect.bisect_left(T, t)
    if i < 60 or i >= len(b) or T[i] != t or not b[i].get("v") or not b[i].get("o"): return None
    if st.median((x.get("v") or 0)*x["c"] for x in b[i-60:i]) < 1e9: return None
    o = b[i]["o"]; r = {}
    for h in hs: r[h] = b[i+h-1]["c"]/o-1 if i+h-1 < len(b) and all(abs(b[j]["c"]/b[j-1]["c"]-1) < .36 for j in range(max(i, 1), i+h)) else None
    return r
CB = {}
def dasar(t, hs):
    if (t, hs) not in CB:
        a = [y for k in H if (y := hasil(k, t, hs))]; CB[t, hs] = {h: st.fmean([y[h] for y in a if y[h] is not None] or [0]) for h in hs}
    return CB[t, hs]
def ring(L):                              # L: (tanggal, lebih, mentah)
    if len(L) < 5: return f"n {len(L):4d} -"
    g = defaultdict(list); [g[x[0][:7]].append(x[1]) for x in L]; m = st.fmean(x[1] for x in L); se = math.sqrt(sum(sum(v-m for v in w)**2 for w in g.values()))/len(L)
    return f"n {len(L):4d} menang vs rata {100*sum(x[1] > 0 for x in L)/len(L):3.0f}% naik {100*sum(x[2] > .004 for x in L)/len(L):3.0f}% lebih {100*m:+5.1f}% tengah {100*st.median(x[1] for x in L):+5.1f}% (t bln {m/se if se else 0:+.1f}, bulan + {sum(st.fmean(w) > 0 for w in g.values())}/{len(g)})"
print("=== G. JENIS PEMILIK")
K = {}
for p in glob.glob(os.path.join(D, "shareholders", "investor-types", "*.csv")):
    R = [r for r in csv.DictReader(open(p, encoding="utf-8")) if f(r["local_total"]) is not None]; K[os.path.basename(p)[:-4]] = {r["date"][:7]: {a: f(v) or 0 for a, v in r.items() if a not in ("date", "source")} for r in R}
CIRI = {"asing": lambda r: r["foreign_total"], "reksa dana": lambda r: r["local_mf"]+r["foreign_mf"], "dana pensiun": lambda r: r["local_pf"]+r["foreign_pf"], "asuransi": lambda r: r["local_is"]+r["foreign_is"], "perorangan lokal": lambda r: r["local_id"], "perusahaan lokal": lambda r: r["local_cp"]}
BL = [f"2026-{m:02d}" for m in range(1, 12)]
for nm, fn in CIRI.items():
    for lag in (1, 3):
        X = []
        for j in range(lag, 11):
            y = f"2026-{j+2:02d}-11"; i = bisect.bisect_left(KAL, y)
            if i >= len(KAL): continue
            t = KAL[i]; q = []
            for k, r in K.items():
                a, b = r.get(BL[j]), r.get(BL[j-lag])
                if not a or not b: continue
                ta, tb = a["local_total"]+a["foreign_total"], b["local_total"]+b["foreign_total"]
                if ta <= 0 or tb <= 0 or abs(ta/tb-1) > .05: continue          # aksi korporasi: jangan dibandingkan
                h = hasil(k, t, (20, 60))
                if h: q.append((fn(a)/ta-fn(b)/tb, k, h))
            q.sort(key=lambda z: z[0]); n = len(q); d = dasar(t, (20, 60))
            for z, (v, k, h) in enumerate(q): X.append((t, 5*z//n, h, d))
        for h in (20, 60):
            for kel, lb in ((0, "paling berkurang"), (4, "paling bertambah")):
                s = [(t, r[h]-d[h], r[h]) for t, g, r, d in X if g == kel and r[h] is not None]
                a, b = [x for x in s if x[0] < "2026-08"], [x for x in s if x[0] >= "2026-08"]
                print(f"{nm:16s} {lag} bln {lb:16s} {h:2d} hr | {ring(a)} | BUKTI {ring(b)}")
print("=== H. KEJUTAN LAPORAN")
E = []
for p in glob.glob(os.path.join(D, "financials", "*.csv")):
    k = os.path.basename(p)[:-4]; R = {r["period_end"]: r for r in csv.DictReader(open(p, encoding="utf-8"))}
    def q(kol, e):                        # nilai satu kuartal dari kumulatif
        y, m = e[:4], e[5:7]; v = f(R.get(e, {}).get(kol)); s = {"06": "-03-31", "09": "-06-30", "12": "-09-30"}.get(m)
        if m == "03" or v is None: return v
        w = f(R.get(y+s, {}).get(kol)) if s else None; return v-w if w is not None else None
    for e in ("2026-03-31", "2026-06-30", "2026-09-30"):
        if e not in R or not R[e]["published"]: continue
        l = f"2025{e[4:]}"
        if l not in R or R[l]["currency"] != R[e]["currency"]: continue
        a, b, ra, rb = q("net_profit", e), q("net_profit", l), q("revenue", e), q("revenue", l)
        if None in (a, b) or k not in H: continue
        prev = {"03": ("2025-12-31", None), "06": ("2026-03-31", "2025-03-31"), "09": ("2026-06-30", "2025-06-30")}[e[5:7]]; pa, pb = q("net_profit", prev[0]), q("net_profit", prev[1]) if prev[1] else None
        T = H[k][1]; i = bisect.bisect_right(T, R[e]["published"])
        if i+1 >= len(T) or i < 1: continue
        t = T[i+1]; h = hasil(k, t, (5, 20, 60)); d = dasar(t, (5, 20, 60))
        if not h: continue
        rx = H[k][0][i]["c"]/H[k][0][i-1]["c"]-1
        E.append((t, k, h, d, {"laba": a, "tahun lalu": b, "g": a/b-1 if b > 0 else None, "gr": ra/rb-1 if ra and rb and rb > 0 else None, "gp": pa/pb-1 if pa and pb and pb > 0 else None, "rx": rx}))
print("laporan dinilai", len(E))
G = lambda v, o: v is not None and o(v)
AT = {"laba YoY >= +50%": lambda x: G(x["g"], lambda v: v >= .5), "laba YoY +20..+50%": lambda x: G(x["g"], lambda v: .2 <= v < .5), "laba YoY -20..+20%": lambda x: G(x["g"], lambda v: abs(v) < .2), "laba YoY <= -50% (masih laba/rugi)": lambda x: G(x["g"], lambda v: v <= -.5),
 "rugi -> laba": lambda x: x["tahun lalu"] <= 0 < x["laba"], "laba -> rugi": lambda x: x["laba"] <= 0 < x["tahun lalu"], "laba >=50% & pendapatan >=20%": lambda x: G(x["g"], lambda v: v >= .5) and G(x["gr"], lambda v: v >= .2),
 "percepatan >=50 poin & laba tumbuh": lambda x: G(x["g"], lambda v: v > 0) and x["gp"] is not None and x["g"]-x["gp"] >= .5, "reaksi harga >= +4%": lambda x: x["rx"] >= .04, "reaksi harga <= -4%": lambda x: x["rx"] <= -.04,
 "laba >=50% & reaksi >= +2%": lambda x: G(x["g"], lambda v: v >= .5) and x["rx"] >= .02, "laba >=50% & reaksi <= 0": lambda x: G(x["g"], lambda v: v >= .5) and x["rx"] <= 0, "laba turun >=20% & reaksi <= -2%": lambda x: G(x["g"], lambda v: v <= -.2) and x["rx"] <= -.02}
for nm, o in AT.items():
    for h in (5, 20, 60):
        s = [(t, r[h]-d[h], r[h]) for t, k, r, d, x in E if r[h] is not None and o(x)]; a, b = [x for x in s if x[0] < "2026-09"], [x for x in s if x[0] >= "2026-09"]
        print(f"{nm:36s} {h:2d} hr | {ring(a)} | BUKTI {ring(b)}")

# PROTOKOL_niche10.txt. python uji_variatif.py <cache> <jkse_lama.json> <BA|BB>
import bisect, csv, glob, itertools, json, os, random, statistics as st, sys
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from multiprocessing import Pool
C = sys.argv[1] if len(sys.argv) > 1 else ""
def ihsg(): return [(x["t"], x["c"]) for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")]
def satu(a):
    p, ih = a; T = [x[0] for x in ih]; I = [x[1] for x in ih]; k = os.path.basename(p)[:-10]
    try: b = [x for x in json.load(open(p)) if x.get("c")]
    except Exception: return []
    X = [x["t"] for x in b]; c = [x["c"] for x in b]; v = [(x.get("v") or 0)*x["c"] for x in b]; n = len(b); o = []; r = [0]+[c[i]/c[i-1]-1 for i in range(1, n)]; bad = [0]
    for x in r: bad.append(bad[-1]+(abs(x) > .4))
    for i in range(251, n):
        if X[i][:7] == X[i-1][:7]: continue
        md = st.median(v[i-60:i])
        if md < 1e9 or bad[i+1]-bad[i-250]: continue
        j = bisect.bisect_right(T, X[i])-1; h = []
        for w in (120, 250): h.append(None if i+w >= n or j+w >= len(T) or bad[i+w+1]-bad[i+1] else c[i+w]/c[i]/(I[j+w]/I[j])-1)
        o.append((X[i][:7], k, (c[i]/c[i-250], c[i]/c[i-120], c[i]/c[i-20], st.pstdev(r[i-59:i+1]), max(r[i-19:i+1]), c[i]/st.fmean(c[i-199:i+1]), c[i]/max(c[i-249:i+1]), c[i]/min(c[i-249:i+1]), md, st.fmean(v[i-19:i+1])/(st.fmean(v[i-249:i+1]) or 1)), h))
    return o
def BA(f):
    r = json.load(open(f))["chart"]["result"][0]; W = timezone(timedelta(hours=7)); d = [(datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"), c) for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c]; T = [x[0] for x in d]; c = [x[1] for x in d]; n = len(c)
    print("data", n, T[0], T[-1], "lompatan >15%:", [(T[i], round(c[i]/c[i-1]-1, 2)) for i in range(1, n) if abs(c[i]/c[i-1]-1) > .15][:5]); M = [i for i in range(1, n) if T[i][:7] != T[i-1][:7]]; f2 = lambda q: f"{100*sum(x > 0 for x in q)/len(q):.0f}% (n{len(q)}, tengah {100*st.median(q):+.0f}%, terburuk {100*min(q):.0f}%)" if q else "-"
    print("BA1 lama memegang"); B = {}
    for b in (1, 3, 6, 12, 24, 36, 60, 120):
        q = [(T[M[i]], c[M[i+b]]/c[M[i]]-1) for i in range(len(M)-b)]; B[b] = 100*sum(x > 0 for _, x in q)/len(q); print("  ", b, "bulan", f2([x for _, x in q]), "| 1990-2007", f2([x for t, x in q if t < "2008"]), "| 2008+", f2([x for t, x in q if t >= "2008"]))
    print("BA2 jatuh dari puncak")
    for th in (.2, .3, .4):
        pk = 0; kena = False; E = []
        for i in range(n):
            if c[i] >= pk: pk = c[i]; kena = False
            elif not kena and c[i] <= pk*(1-th): kena = True; E.append(i)
        print("  ", f"-{100*th:.0f}%", " | ".join(f"{b} bln "+f2([c[i+w]/c[i]-1 for i in E if i+w < n]) for b, w in ((3, 62), (6, 124), (12, 246), (24, 490))), [f"{T[i]}:{100*(c[i+246]/c[i]-1):+.0f}" if i+246 < n else T[i] for i in E])
    print("BA3 window dressing"); Y = range(1990, 2027)
    def jd(y, m, a, z): ix = [i for i in range(n) if T[i][:7] == f"{y}-{m:02d}"]; return None if len(ix) < 12 else (c[ix[z]]/c[ix[a]-1]-1 if ix[a] > 0 else None)
    for nm, m, a, z in (("5 hari terakhir", 12, -5, -1), ("10 hari terakhir", 12, -10, -1), ("bulan penuh", 12, 0, -1), ("3 hari terakhir", 12, -3, -1), ("5 hari pertama Jan", 1, 0, 4), ("Januari penuh", 1, 0, -1)):
        q = [(y, x) for y in Y if (x := jd(y, m, a, z)) is not None and not (y == 2026 and m == 12)]; o = [x for y in Y for mm in range(1, 13) if mm != m and (x := jd(y, mm, a, z)) is not None]; print("  ", nm, f2([x for _, x in q]), "| s.d.2007", f2([x for y, x in q if y < 2008]), "| 2008+", f2([x for y, x in q if y >= 2008]), "| bulan lain", f2(o), "| 10 th terakhir", [f"{y}:{100*x:+.1f}" for y, x in q][-10:])
    print("BA4 kembali di atas MA200"); s = [0]; [s.append(s[-1]+x) for x in c]; bl = 0; E = []
    for i in range(200, n):
        if c[i] > (s[i+1]-s[i-199])/200:
            if bl >= 120: E.append(i)
            bl = 0
        else: bl += 1
    print("  ", " | ".join(f"{b} bln "+f2([c[i+w]/c[i]-1 for i in E if i+w < n]) for b, w in ((3, 62), (6, 124), (12, 246))), [T[i] for i in E], "| hari di bawah MA200 kini", bl)
def BB():
    ih = ihsg(); fl = [f for f in glob.glob(os.path.join(C, "*_15th.json")) if not f.endswith("IHSG_15th.json")]
    with Pool(3) as pl: D = [x for r in pl.imap_unordered(satu, [(f, ih) for f in fl], chunksize=20) for x in r]
    N = ("naik 250h", "naik 120h", "naik 20h", "gejolak", "lonjakan 20h", "thd MA200", "thd puncak", "thd dasar", "nilai", "transaksi naik"); bm = defaultdict(list); [bm[x[0]].append(x) for x in D]; MS = lambda t: 0 if t < "2017" else 1 if t < "2021" else 2; R = []
    for t, v in bm.items():
        if len(v) < 60: continue
        rk = []
        for j in range(10):
            o = sorted(range(len(v)), key=lambda i: v[i][2][j]); z = [0]*len(v)
            for a, i in enumerate(o): z[i] = min(4, a*5//len(v))
            rk.append(z)
        R += [(t, x[1], [rk[j][i] for j in range(10)], x[3]) for i, x in enumerate(v)]
    print("BB baris", len(R), "bulan", len({x[0] for x in R})); bl = sorted({x[0] for x in R})
    for h, w in ((0, 120), (1, 250)):
        Q = [x for x in R if x[3][h] is not None]; bs = [100*sum(x[3][h] < 0 for x in Q if MS(x[0]) == m)/max(1, sum(MS(x[0]) == m for x in Q)) for m in range(3)]; print("  ", w, "hari: biasa kalah dari IHSG", [f"{b:.0f}" for b in bs])
        def cari(y, cetak):
            S = [(j, g) for j in range(10) for g in (0, 4)]; ix = {s: {i for i, x in enumerate(Q) if x[2][s[0]] == s[1]} for s in S}; out = []
            for r in (1, 2):
                for ks in itertools.combinations(S, r):
                    if r == 2 and ks[0][0] == ks[1][0]: continue
                    I = ix[ks[0]] & ix[ks[-1]]; c = [[0, 0] for _ in range(3)]; pb = defaultdict(lambda: [0, 0])
                    for i in I: z = c[MS(Q[i][0])]; z[0] += 1; z[1] += y[i]; u = pb[Q[i][0]]; u[0] += 1; u[1] += y[i]
                    if min(z[0] for z in c) < 150: continue
                    p = [100*z[1]/z[0] for z in c]
                    for ar, pp, bb in ((1, p, bs), (-1, [100-a for a in p], [100-b for b in bs])):
                        kons = sum((u[1] > u[0]/2) if ar > 0 else (u[1] < u[0]/2) for u in pb.values())/len(pb); out.append((min(pp) >= 75 and min(a-b for a, b in zip(pp, bb)) >= 12 and kons >= .85, min(pp), "KALAH" if ar > 0 else "MENANG", " & ".join(N[a]+(" terendah" if g == 0 else " tertinggi") for a, g in ks), [f"{a:.0f} n{z[0]}" for a, z in zip(pp, c)], f"bulan searah {100*kons:.0f}%"))
            if cetak:
                print("     lolos", sum(o[0] for o in out), "dari", len(out)); [print("      ", "LOLOS" if o[0] else "     ", *o[2:]) for ar in ("KALAH", "MENANG") for o in sorted((o for o in out if o[2] == ar), key=lambda o: (-o[0], -o[1]))[:8]]
            return sum(o[0] for o in out), max(o[1] for o in out)
        y = [x[3][h] < 0 for x in Q]; cari(y, True); random.seed(2); g = defaultdict(list); [g[x[0]].append(i) for i, x in enumerate(Q)]; y2 = y[:]
        for v in g.values():
            u = v[:]; random.shuffle(u)
            for a, b in zip(v, u): y2[a] = y[b]
        print("     acak: lolos, tertinggi", cari(y2, False))
    print("BC sektor"); sk = {r["kode"]: r["sektor"] for r in csv.DictReader(open("daftar_emiten.csv", encoding="utf-8"))}; P = defaultdict(lambda: defaultdict(list))
    for x in D: [P[x[0]][sk.get(x[1])].append((x[2][2]-1, x[1]))]
    r1 = {t: {s: st.fmean(min(1, a) for a, _ in v) for s, v in q.items() if s and len(v) >= 3} for t, q in P.items()}; bl = sorted(r1)
    for a in (3, 6, 12):
        for z in (1, 3):
            o = [[[], []] for _ in range(3)]
            for i in range(a, len(bl)-z):
                sc = {s: sum(r1[bl[m]].get(s, 0) for m in range(i-a+1, i+1)) for s in r1[bl[i]]}; ft = {s: sum(r1[bl[m]].get(s, 0) for m in range(i+1, i+z+1)) for s in sc}
                if len(sc) < 6: continue
                rt = st.fmean(ft.values()); u = sorted(sc, key=sc.get); o[MS(bl[i])][0].append(ft[u[-1]] > rt); o[MS(bl[i])][1].append(ft[u[0]] < rt)
            print("  ", f"{a} bln -> {z} bln", "terkuat menang", "/".join(f"{100*st.fmean(m[0]):.0f}" for m in o), "terlemah kalah", "/".join(f"{100*st.fmean(m[1]):.0f}" for m in o))
if __name__ == "__main__": BA(sys.argv[2]) if sys.argv[3] == "BA" else BB()

# Kekokohan window dressing (PROTOKOL_niche10.txt BA3). python uji_desember.py <cache> <jkse_lama.json>
import glob, json, os, random, statistics as st, sys
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from multiprocessing import Pool
def satu(p):
    try: b = [x for x in json.load(open(p)) if x.get("c")]
    except Exception: return []
    k = os.path.basename(p)[:-10]; g = defaultdict(list); o = []
    for i, x in enumerate(b): g[x["t"][:7]].append(i)
    for m, ix in g.items():
        if len(ix) < 12 or ix[-6] < 61 or m == "2026-12": continue
        a = ix[-6]; md = st.median((x.get("v") or 0)*x["c"] for x in b[a-60:a])
        if md >= 1e9 and all(abs(b[j]["c"]/b[j-1]["c"]-1) < .36 for j in range(a+1, ix[-1]+1)): o.append((m, k, md, b[ix[-1]]["c"]/b[a]["c"]-1, max(max(b[j].get("h") or 0, b[j]["c"]) for j in range(a+1, ix[-1]+1))/b[a]["c"]-1, b[ix[-1]]["c"]/b[ix[-4]]["c"]-1))
    return o
if __name__ == "__main__":
    r = json.load(open(sys.argv[2]))["chart"]["result"][0]; W = timezone(timedelta(hours=7)); d = [(datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"), c) for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c]; T = [x[0] for x in d]; c = [x[1] for x in d]; G = defaultdict(list); [G[t[:7]].append(i) for i, t in enumerate(T)]
    f = lambda q: f"{sum(x > 0 for x in q)}/{len(q)} = {100*sum(x > 0 for x in q)/len(q):.0f}% tengah {100*st.median(q):+.1f}%"
    print("per bulan kalender, 5 hari bursa terakhir:", {m: f"{100*sum(x > 0 for x in q)/len(q):.0f}" for m in range(1, 13) if (q := [c[v[-1]]/c[v[-6]]-1 for k, v in G.items() if int(k[5:]) == m and len(v) >= 12 and k != "2026-12"])})
    D = {int(k[:4]): v for k, v in G.items() if k[5:] == "12" and len(v) >= 12 and k != "2026-12"}; L = {y: c[v[-1]]/c[v[-6]]-1 for y, v in D.items()}; print("tahun turun:", {y: f"{100*x:.1f}" for y, x in L.items() if x <= 0}); print("tahun hari < 15 di Des:", [y for y, v in D.items() if len(v) < 15])
    for z in (3, 4, 5, 6, 7, 8): print("  ", z, "hari terakhir", f([c[v[-1]]/c[v[-1-z]]-1 for v in D.values()]))
    pasar = lambda y: c[D[y][-6]]/c[max(0, D[y][-6]-240)]-1
    print("tahun pasar turun (12 bln < 0):", f([L[y] for y in L if y > 1990 and pasar(y) < 0]), "| turun >20%:", f([L[y] for y in L if y > 1990 and pasar(y) < -.2]), [y for y in L if y > 1990 and pasar(y) < -.2], "| naik:", f([L[y] for y in L if y > 1990 and pasar(y) >= 0]))
    s3 = [(c[v[-4]]/c[v[-6]]-1, c[v[-1]]/c[v[-4]]-1, y) for y, v in D.items()]; print("3 hari terakhir bila 2 hari pertama naik:", f([b for a, b, _ in s3 if a > 0]), "| turun:", f([b for a, b, _ in s3 if a <= 0])); v = G["2026-12"]; print("2026:", [(T[i], round(c[i], 0)) for i in v[-4:]])
    random.seed(1); K = [v for k, v in G.items() if len(v) >= 12]; ac = []
    for _ in range(20000): ac.append(sum(c[v[-1]]/c[v[-6]]-1 > 0 for v in random.sample(K, 36)))
    print("36 bulan acak >=33 naik:", sum(a >= 33 for a in ac)/200, "%")
    with Pool(3) as pl: X = [x for r in pl.imap_unordered(satu, glob.glob(os.path.join(sys.argv[1], "*_15th.json")), chunksize=20) for x in r if x[1] != "IHSG"]
    for nm, a, z in (("semua likuid", 0, 9e99), ("Rp1-10 M", 0, 1e10), ("Rp10-50 M", 1e10, 5e10), (">= Rp50 M", 5e10, 9e99)):
        de = defaultdict(list); la = []
        for m, k, md, x, h, x3 in X:
            if a <= md < z: (de[m[:4]] if m[5:] == "12" else la).append((x, h, x3))
        A = [x for v in de.values() for x in v]; p = lambda q, j, t: 100*sum(x[j] > t for x in q)/len(q)
        print(nm, "n", len(A), f"naik {p(A, 0, 0):.0f}% (bulan lain {p(la, 0, 0):.0f}) | sempat +2% {p(A, 1, .02):.0f} ({p(la, 1, .02):.0f}) | tengah {100*st.median(x[0] for x in A):+.1f} ({100*st.median(x[0] for x in la):+.1f}) | 3 hari terakhir naik {p(A, 2, 0):.0f} ({p(la, 2, 0):.0f}) | per tahun", " ".join(f"{y[2:]}:{p(v, 0, 0):.0f}" for y, v in sorted(de.items())))
    big = defaultdict(list); [big[k].append(x) for m, k, md, x, h, _ in X if m[5:] == "12" and md >= 2e10]; print("saham >=10 tahun, paling sering naik (hati-hati, dipilih dari banyak):", sorted(((sum(a > 0 for a in v), len(v), k) for k, v in big.items() if len(v) >= 10), key=lambda q: -q[0]/q[1])[:10])

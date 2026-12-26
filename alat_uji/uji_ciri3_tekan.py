# PROTOKOL_ciri3.txt uji tekan. python uji_ciri3_tekan.py <cache/tgl> <lama> <div> <harga bei> <jkse_lama>
import csv, glob, json, os, statistics as st, sys, time
from collections import defaultdict
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A)
import uji_ciri3 as U
f = U.f; SEK = {r["kode"]: r["sektor"] for r in csv.DictReader(open(os.path.join(A, "..", "daftar_emiten.csv"), encoding="utf-8"))}
def satu(a): return [(a[1], a[5], *x) for x in U.saham(a)]
def bei(a):
    p, DV = a; k = os.path.basename(p)[:-4]; b = []; g = 1.0; pc = None; O = []; q = os.path.join(DV, k+".json"); D = [(time.strftime("%Y-%m-%d", time.gmtime(t+25200)), u) for t, u in json.load(open(q))] if os.path.exists(q) else []
    for r in csv.DictReader(open(p)):
        c, pv = float(r["close"] or 0), float(r["previous"] or 0)
        if not c: continue
        if pc and pv and abs(pv/pc-1) > .001: g *= pc/pv
        pc = c; b.append((r["date"], c*g, float(r["value"] or 0)))
    T = [x[0] for x in b]
    for y in (2021, 2022, 2023, 2024):
        i = next((n for n, t in enumerate(T) if t >= f"{y}-01-01"), None)
        if i is None or i < 235 or T[i][:7] != f"{y}-01" or st.median(x[2] for x in b[i-60:i]) < 1e9: continue
        z = min(f"{y+3}-01-01", "2026-12-20"); j = max(n for n, t in enumerate(T) if t <= z or n == i); mati = T[j] < f"{int(z[:4])-(z[5:7] == '01')}-{'12' if z[5:7] == '01' else '11'}-20"
        w = [b[n][1]/b[n-1][1]-1 for n in range(max(1, i-249), i+1)]; O.append((k, "bei", "ID", y, 1e9, 0 if mati else b[j][1]/b[i][1], any(f"{y-1}-01-01" <= t < f"{y}-01-01" for t, _ in D), None, -st.pstdev(w), None, None, None))
    return O
def nilai(E, nm, acu=None):
    G = defaultdict(list); [G[x[1], x[3]].append(x) for x in E]; o = []
    for j, lb in ((6, "dividen"), (8, "tenang")):
        d, P = [], [[], []]; N = [defaultdict(list), defaultdict(list)]
        for (_, y), v in sorted(G.items()):
            if len(v) < 24: continue
            m = acu[y] if acu else st.median(x[5] for x in v); s = sorted(v, key=lambda x: x[8]); t = len(s)//3; a, b = ([x for x in v if x[6]], [x for x in v if not x[6]]) if j == 6 else (s[-t:], s[:t])
            if min(len(a), len(b)) < 8: continue
            d.append((y, f(x[5] > m for x in a)-f(x[5] > m for x in b)))
            for q, n, w in zip(P, N, (a, b)): q += [(x[5] > m, x[5] <= .5) for x in w]; [n[x[0]].append(x[5] > m) for x in w]
        e = lambda i: "/".join(f"{100*f(x[i] for x in q):.0f}" for q in P); nn = [f(f(v) for v in n.values()) for n in N]
        o.append(f"{lb}: menang {e(0)} beda {100*f(q for _, q in d):+.0f} ({sum(q > 0 for _, q in d)}/{len(d)} thn) rugi>=50 {e(1)} per nama {100*nn[0]:.0f}/{100*nn[1]:.0f} ({len(N[0])}/{len(N[1])} nama)")
    print(f"{nm:22s}", " || ".join(o))
if __name__ == "__main__":
    C, FL, DV, FB, JL = sys.argv[1:6]; K = sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(FL, "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p})
    with Pool(3) as p: E = [x for r in p.imap_unordered(satu, [("indo", k, C, FL, DV, m) for m in ("01", "04", "07", "10") for k in K], chunksize=16) for x in r if x[4] >= 1e9]; B = [x for r in p.imap_unordered(bei, [(q, DV) for q in glob.glob(os.path.join(FB, "*.csv"))], chunksize=16) for x in r]
    J = [x for x in E if x[1] == "01"]; r = json.load(open(JL))["chart"]["result"][0]; I = {time.strftime("%Y-%m-%d", time.gmtime(t+25200)): c for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c}; I.update({x["t"]: x["c"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")}); T = sorted(I); g = lambda y: I[next((t for t in T if t >= f"{y}-01-01"), T[-1])]
    nilai(J, "acuan Januari (T2)"); nilai([x for x in J if x[4] >= 1e10], "T3 >= Rp10 M"); nilai(B, "T4 harga resmi BEI")
    for m in ("04", "07", "10"): nilai([x for x in E if x[1] == m], "T5 beli bulan "+m)
    nilai(J, "T6 lawan IHSG+div", {y: g(y+3)/g(y)*1.02**3 for y in range(2004, 2024)}); print(sorted(set(SEK.values())))
    nilai([x for x in J if not any(w in SEK.get(x[0], "").lower() for w in ("keuangan", "financ", "primer", "non-cyc", "non cyc"))], "T7 tanpa bank & konsumsi")
    G = defaultdict(list); [G[x[3]].append(x) for x in J]; Q = defaultdict(list)
    for y, v in G.items():
        if len(v) >= 30:
            m = st.median(x[5] for x in v); h = st.median(x[8] for x in v); [Q[bool(x[6]), x[8] >= h].append((x[5] > m, x[5] <= .5, x[5] < 1, x[5])) for x in v]
    print("T1 gabungan, 3 tahun:")
    for k in ((True, True), (False, True), (True, False), (False, False)): v = Q[k]; print(f"  {'dividen' if k[0] else 'tanpa dividen':14s} {'tenang' if k[1] else 'liar':7s} n {len(v)} menang {100*f(x[0] for x in v):.0f}% rugi {100*f(x[2] for x in v):.0f}% rugi>=50 {100*f(x[1] for x in v):.0f}% tengah {100*(st.median(x[3] for x in v)-1):+.0f}% rata {100*(f(x[3] for x in v)-1):+.0f}%")

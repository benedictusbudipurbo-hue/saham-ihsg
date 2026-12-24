# PROTOKOL_niche6.txt. python uji_alternatif.py <folder prices BEI> <stocks.csv> [geser]
import csv, glob, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
MS = lambda t: 0 if t < "2022" else 1 if t < "2024" else 2
GR = {"Prajogo": "BRPT TPIA BREN CUAN PTRO CDIA", "Bakrie": "BUMI BRMS DEWA ENRG BNBR VKTR UNSP ELTY", "Hapsoro": "RAJA RATU BUVA PSKT MINA", "Adaro": "ADRO ADMR AADI", "MNC": "BHIT BMTR MNCN MSIN IPTV KPIG BCAP BABP IATA", "Lippo": "LPKR LPCK MLPL MPPA LPPF SILO MLPT", "Merdeka": "MDKA MBMA EMAS", "Aguan": "PANI CBDK", "Sinarmas": "DSSA INKP TKIM SMAR BSDE DUTI SMMA", "Haji Isam": "JARR PGUN TEBE PACK"}
AG = {k: g for g, v in GR.items() for k in v.split()}; F = ("besok +2%", "besok -2%", "5h sentuh +5%", "5h sentuh -5%", "5h tutup naik", "5h tutup turun", "20h tutup naik", "20h tutup turun")
def satu(a):
    p, LS, geser = a; k = os.path.basename(p)[:-4]; b = []
    for r in csv.DictReader(open(p, encoding="utf-8")):
        try: b.append((r["date"], *[float(r[q] or 0) for q in ("high", "low", "close", "previous", "volume", "value", "frequency", "non_regular_volume", "non_regular_value", "listed_shares")]))
        except ValueError: pass
    b = [x for x in b if x[0] <= "2026-12-21" and x[3] > 0 and x[4] > 0]; n = len(b)
    if n < 90: return [], [], [], []
    g = [x[3]/x[4]-1 for x in b]; K = [1.0]; [K.append(K[-1]*(1+q)) for q in g[1:]]; c = [x[3] for x in b]; H = [K[i]*max(b[i][1], c[i])/c[i] for i in range(n)]; Lw = [K[i]*(min(b[i][2], c[i]) if b[i][2] > 0 else c[i])/c[i] for i in range(n)]
    s1 = [0.0]; s2 = [0.0]
    for q in g: s1.append(s1[-1]+q); s2.append(s2[-1]+q*q)
    E = []; D = []; J = []; kj = []; g50 = 0; md = 0; fr = 1; lc = LS.get(k)
    def hsl(i):
        if i+5 >= n or not b[i+1][5]: return None
        y = K[i]; r5 = K[i+5]/y-1; r20 = K[i+20]/y-1 if i+20 < n else None
        return (H[i+1] >= y*1.02, Lw[i+1] <= y*.98, max(H[i+1:i+6]) >= y*1.05, min(Lw[i+1:i+6]) <= y*.95, r5 > .004, r5 < -.004, None if r20 is None else r20 > .004, None if r20 is None else r20 < -.004), r5, r20
    for i in range(1, n):
        t, h, l, cl, pr, v, nl, fq, nv, nn, ls = b[i]; w50 = g50; g50 = g50+1 if cl <= 50 else 0
        if i < 61: continue
        if i % 5 == 0 or not md: md = st.median(x[6] for x in b[i-60:i]); fr = st.median(x[7] for x in b[i-60:i]) or 1
        if not v: continue
        x = hsl(i); lik = md >= 1e9; sg = (max(0, (s2[i]-s2[i-60])/60-((s1[i]-s1[i-60])/60)**2))**.5; tk = 0 if sg < .02 else 1 if sg < .03 else 2 if sg < .05 else 3; e = []
        if lik and x: D.append((t, tk, x[0]))
        if lik:
            if nv > 0 and nv >= .05*v:
                q = nn/nv/cl-1
                if q <= -.05 or q >= .05: e.append("nego "+("<=-20%" if q <= -.2 else "-20..-5%" if q < 0 else "+5..+20%" if q < .2 else ">=+20%"))
            vw = nl/v; q = cl/vw-1; v20 = sum(z[5] for z in b[i-20:i])/20
            for lb, o in (("tutup >=+3% dari rata harian", q >= .03), ("tutup >=+6% dari rata harian", q >= .06), ("tutup <=-3% dari rata harian", q <= -.03), ("tutup <=-6% dari rata harian", q <= -.06)):
                if o: e.append(lb); e += [lb+" & volume >=3x"] if v >= 3*v20 else []
            for z in (100, 200, 500, 1000, 2000, 5000):
                if cl >= z > pr and max(c[i-60:i]) < z: e.append("menembus angka bulat")
                if cl < z <= pr and min(c[i-60:i]) >= z: e.append("jatuh dari angka bulat")
            if fq >= 10*fr and abs(g[i]) < .03: e.append("transaksi >=10x, harga diam")
            if k in AG: J.append((t, AG[k], k, g[i], tk, x))
        if nl >= 1e8:
            if cl > 50 and w50 >= 20: e.append("bangun dari Rp50")
            if cl <= 50 and not w50 and min(c[i-60:i]) > 50: e.append("jatuh ke Rp50")
        if e:
            for q in e: E.append((t, tk, q, k, i))
        if lik and .4 <= pr/c[i-1] <= .97 and ls < 1.9*max(1, b[i-1][10]):
            z = lambda a, w: K[i+w]/K[i+a-1]-1 if 0 <= i+a-1 and i+w < n else None
            kj.append(("rights/penyesuaian", t, k, [z(-20, -1), z(0, 0), z(1, 5), z(1, 20)]))
    out = []
    for t, tk, q, kk, i in E:
        j = i+geser
        if j < n:
            x = hsl(j)
            if x: out.append((b[j][0], tk, q, kk, x))
    if lc and lc >= "2019-06":
        y, m = int(lc[:4]), int(lc[5:7])+8; y += (m-1)//12; m = (m-1) % 12+1; tt = f"{y}-{m:02d}-{lc[8:]}"; i = next((j for j in range(n) if b[j][0] >= tt), None)
        if i and st.median(x[6] for x in b[max(0, i-40):i] or [b[0]]) >= 1e9:
            z = lambda a, w: K[i+w]/K[i+a-1]-1 if 0 <= i+a-1 and i+w < n else None; kj.append(("8 bulan sesudah IPO", tt, k, [z(-10, -1), z(0, 0), z(1, 10), z(1, 20)]))
    return out, D, J, kj
if __name__ == "__main__":
    LS = {r["code"]: r["listing_date"] for r in csv.DictReader(open(sys.argv[2], encoding="utf-8"))}; gs = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    with Pool(3) as pl: X = pl.map(satu, [(f, LS, gs) for f in glob.glob(os.path.join(sys.argv[1], "*.csv"))], chunksize=12)
    G = defaultdict(lambda: [[0, 0] for _ in F])
    for x in X:
        for t, tk, y in x[1]:
            for z, q in zip(G[t, tk], y):
                if q is not None: z[0] += 1; z[1] += q
    A = defaultdict(list)
    for x in X:
        for t, tk, q, k, y in x[0]: A[q].append((t, tk, k, y))
    if not gs:
        hr = defaultdict(list); [hr[t, gr].append((k, r, tk, y)) for x in X for t, gr, k, r, tk, y in x[2]]
        for (t, gr), v in hr.items():
            mx = max(q[1] for q in v); mn = min(q[1] for q in v)
            for k, r, tk, y in v:
                if y and abs(r) < .03:
                    if mx >= .10: A["satu grup: saudara naik >=10%"].append((t, tk, k, y))
                    if mx >= .19: A["satu grup: saudara naik >=19%"].append((t, tk, k, y))
                    if mn <= -.07: A["satu grup: saudara turun >=7%"].append((t, tk, k, y))
    ll = 0
    for q, L in sorted(A.items()):
        M = [[e for e in L if MS(e[0]) == m] for m in range(3)]
        if min(map(len, M)) < 30: print("      ", q, "n", [len(m) for m in M], "terlalu sedikit"); continue
        s = []; ok = []; ca = []
        for j, f in enumerate(F):
            P = []
            for m in M:
                w = [(e[3][0][j], G[e[0], e[1]][j]) for e in m if e[3][0][j] is not None and G[e[0], e[1]][j][0]]; P.append((100*sum(a for a, _ in w)/len(w), 100*st.fmean(z[1]/z[0] for _, z in w)) if w else (0, 0))
            th = 80 if j < 4 else 70
            if all(a >= th and a-u >= 10 for a, u in P): ok.append(f)
            elif all(a >= th-5 and a-u >= 15 for a, u in P): ca.append(f)
            if ok[-1:] == [f] or ca[-1:] == [f] or min(a-u for a, u in P) >= 8: s.append(f+" "+"/".join(f"{a:.0f}" for a, _ in P)+" ("+"/".join(f"{u:.0f}" for _, u in P)+")")
        ll += bool(ok)
        if not gs or ok or ca: print("LOLOS  " if ok else "CALON  " if ca else "       ", q, "n", "/".join(str(len(m)) for m in M), "|", " | ".join(s) or "biasa saja", "| rata 5h", "/".join(f"{100*st.fmean(e[3][1] for e in m):+.1f}" for m in M))
    print("geser", gs, "lolos", ll, "dari", len(A))
    if not gs:
        for nm in ("rights/penyesuaian", "8 bulan sesudah IPO"):
            V = [y for x in X for y in x[3] if y[0] == nm]; print(nm, "kejadian", len(V))
            for j, w in enumerate(("sebelum (20/10 hari)", "hari itu", "+5 / +10", "+20")):
                for nn, f in (("semua", lambda t: 1), ("s.d. 2022", lambda t: t < "2023"), ("2023+", lambda t: t >= "2023")):
                    q = [y[3][j] for y in V if y[3][j] is not None and f(y[1])]
                    if len(q) > 5: print(f"      {w:20s} {nn:9s} n {len(q)} naik {100*sum(a > .004 for a in q)/len(q):.0f}% turun {100*sum(a < -.004 for a in q)/len(q):.0f}% tengah {100*st.median(q):+.1f}%")

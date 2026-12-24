# PROTOKOL_niche7.txt AC, AE, AG. python uji_putaran7.py <folder prices BEI> <stocks.csv> <cache>
import bisect, csv, glob, itertools, json, os, random, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
MS = lambda t: 0 if t < "2022" else 1 if t < "2024" else 2
def satu(a):
    p, LS = a; k = os.path.basename(p)[:-4]; b = []
    for r in csv.DictReader(open(p, encoding="utf-8")):
        try: b.append((r["date"], *[float(r[q] or 0) for q in ("high", "low", "close", "previous", "volume", "value", "bid", "offer", "frequency")]))
        except ValueError: pass
    b = [x for x in b if x[0] <= "2026-12-21" and x[3] > 0 and x[4] > 0]; n = len(b); g = [x[3]/x[4]-1 for x in b]; K = [1.0]; [K.append(K[-1]*(1+q)) for q in g[1:]]
    H = [K[i]*max(b[i][1], b[i][3])/b[i][3] for i in range(n)]; Lw = [K[i]*(min(b[i][2], b[i][3]) if b[i][2] > 0 else b[i][3])/b[i][3] for i in range(n)]
    ipo = []; kunci = []; hit = []; ra = rb = 0; lc = LS.get(k, "0")
    baru = lc >= "2020-01-02" and n and b[0][0] >= lc[:8]+"00" and b[0][0][:7] == lc[:7]
    for i in range(n):
        t, h, l, c, pr, v, nl, bd, of, fq = b[i]; A = v > 0 and c == h and of == 0 and bd > 0 and g[i] >= .095; B = v > 0 and c == l and bd == 0 and of > 0 and g[i] <= -.045; pa, pb = ra, rb
        if v > 0: ra = ra+1 if A else 0; rb = rb+1 if B else 0; hit.append((t, A, B))
        if baru and i < 60 and v and i+5 < n and b[i+1][5]:
            y = K[i]; ipo.append((t, i, A, pa, max(H[i+1:i+2])/y >= 1.02, min(Lw[i+1:i+6])/y <= .95, K[i+5]/y < .996, (K[i+20]/y < .996) if i+20 < n else None, K[i+5]/y-1, max(H[i+1:i+6])/y >= 1.05, g[i]))
        if (A or B) and i >= 61 and i+1 < n and b[i+1][5] and st.median(x[6] for x in b[i-60:i]) >= 1e9:
            s = 1 if A else -1; v20 = sum(x[5] for x in b[i-20:i])/20 or 1; y = K[i]; mv = max(H[i+1], K[i+1])/y-1 if A else 1-Lw[i+1]/y
            kunci.append((t, s, mv >= .02, mv >= .05, ra if A else rb, v/v20, nl, fq, c, abs(g[i]), K[i]/K[i-20]-1, k))
    return ipo, kunci, hit
if __name__ == "__main__":
    LS = {r["code"]: r["listing_date"] for r in csv.DictReader(open(sys.argv[2], encoding="utf-8"))}
    with Pool(3) as pl: R = pl.map(satu, [(f, LS) for f in glob.glob(os.path.join(sys.argv[1], "*.csv"))], chunksize=12)
    X = [y for r in R for y in r[0]]; P = lambda L, j: 100*sum(bool(x[j]) for x in L if x[j] is not None)/max(1, sum(x[j] is not None for x in L)); print("AC. IPO baru", sum(x[1] == 0 for x in X)); N = {4: "besok +2%", 9: "5h +5%", 5: "5h -5%", 6: "5h tutup turun", 7: "20h tutup turun"}
    BI = [[P([x for x in X if MS(x[0]) == m], j) for j in N] for m in range(3)]
    for nm, f in (("hari-1 terkunci ARA", lambda x: x[1] == 0 and x[2]), ("terkunci ARA (semua hari)", lambda x: x[2]), ("terkunci ARA hari ke-3+", lambda x: x[2] and x[3] >= 2), ("lepas sesudah >=1 ARA", lambda x: not x[2] and x[3] >= 1), ("lepas sesudah >=1 ARA & tutup turun", lambda x: not x[2] and x[3] >= 1 and x[10] < 0), ("lepas sesudah >=3 ARA", lambda x: not x[2] and x[3] >= 3), ("hari-1 tidak ARA, tutup naik", lambda x: x[1] == 0 and not x[2] and x[10] > 0), ("hari-1 tutup turun", lambda x: x[1] == 0 and x[10] < 0), ("hari ke-2 tutup turun", lambda x: x[1] == 1 and x[10] < 0)):
        M = [[x for x in X if MS(x[0]) == m and f(x)] for m in range(3)]
        print("  ", nm, "n", "/".join(str(len(m)) for m in M), "|", " | ".join(f"{q} "+"/".join(f"{P(m, j):.0f}" for m in M)+" ("+"/".join(f"{BI[z][w]:.0f}" for z in range(3))+")" for w, (j, q) in enumerate(N.items())), "| rata 5h", "/".join(f"{100*st.fmean(x[8] for x in m):+.1f}" if m else "-" for m in M))
    G = defaultdict(lambda: [0, 0, 0])
    for r in R:
        for t, A, B in r[2]: z = G[t]; z[0] += 1; z[1] += A; z[2] += B
    ih = [(x["t"], x["c"]) for x in json.load(open(os.path.join(sys.argv[3], "IHSG_15th.json"))) if x.get("c") and "2020" <= x["t"] <= "2026-12-21"]; T = [x[0] for x in ih]; c = [x[1] for x in ih]; print("AE. porsi terkunci")
    for nm, j in (("ARA", 1), ("ARB", 2)):
        s = {t: G[t][j]/G[t][0] for t in T if G[t][0] > 200}; q = sorted(v for t, v in s.items() if t < "2022"); th = q[int(.95*len(q))]
        for h in (1, 5, 20):
            o = []
            for m in range(3):
                e = []; la = -99
                for i, t in enumerate(T):
                    if MS(t) == m and s.get(t, 0) >= th and i+h < len(T) and i-la >= h: e.append(c[i+h]/c[i]-1); la = i
                bi = [c[i+h] > c[i] for i, t in enumerate(T) if MS(t) == m and i+h < len(T)]; o.append(f"n {len(e)} naik {100*sum(x > 0 for x in e)/max(1, len(e)):.0f} ({100*sum(bi)/len(bi):.0f})")
            print("  ", nm, f">={100*th:.1f}% saham -> IHSG {h} hari", " | ".join(o))
    print("AG. pertajam"); iR = {T[i]: c[i]/c[i-1]-1 for i in range(1, len(T))}; ALL = [y for r in R for y in r[1]]
    for s in (1, -1):
        L = [x for x in ALL if x[1] == s]; C = {}
        def q(j, z): v = sorted(x[j] for x in L if x[0] < "2024"); return v[int(z*len(v))]
        for hr in (2, 3, 4): C[f"hari ke-{hr}+"] = lambda x, hr=hr: x[4] >= hr
        for j, n in ((5, "volume/20h"), (6, "nilai"), (7, "jml transaksi"), (8, "harga"), (10, "gerak 20 hari")):
            for z in (.2, .5, .8): v = q(j, z); C[f"{n} <= {v:.3g}"] = lambda x, j=j, v=v: x[j] <= v; C[f"{n} >= {v:.3g}"] = lambda x, j=j, v=v: x[j] >= v
        C["batas <=7,5%"] = lambda x: x[9] <= .075; C["batas 7,5-16%"] = lambda x: .075 < x[9] <= .16; C["batas >16%"] = lambda x: x[9] > .16; C["IHSG <=-1%"] = lambda x: iR.get(x[0], 0) <= -.01; C["IHSG >=0"] = lambda x: iR.get(x[0], 0) >= 0
        nn = list(C); B = {n: [C[n](x) for x in L] for n in nn}; mm = [MS(x[0]) for x in L]; print("  ", "ARA" if s > 0 else "ARB", len(L), "dasar 2%/5%", [f"{P([x for x in L if MS(x[0]) == m], 2):.0f}/{P([x for x in L if MS(x[0]) == m], 3):.0f}" for m in range(3)])
        def cari(hs, cetak):
            jl = 0; out = []
            for r in (1, 2):
                for ks in itertools.combinations(nn, r):
                    c0 = [[0, 0, 0] for _ in range(3)]; b1 = B[ks[0]]; b2 = B[ks[-1]]
                    for i, u in enumerate(b1):
                        if u and b2[i]: z = c0[mm[i]]; z[0] += 1; z[1] += hs[i][0]; z[2] += hs[i][1]
                    if min(z[0] for z in c0) < 60: continue
                    for j, th in ((1, .98), (2, .93)):
                        if all(z[j] >= th*z[0] for z in c0[:2]): ok = c0[2][j] >= th*c0[2][0]; jl += ok; out.append((ok, j, c0[2][0], " & ".join(ks), [f"{100*z[j]/z[0]:.0f} n{z[0]}" for z in c0]))
            if cetak:
                print("     lolos cari", len(out), "terbukti", jl)
                for j in (1, 2): [print("      ", "TERBUKTI" if o[0] else "gagal   ", "2%" if j == 1 else "5%", o[3], o[4]) for o in sorted((o for o in out if o[1] == j), key=lambda o: (-o[0], -o[2]))[:7]]
            return len(out), jl
        hs = [(x[2], x[3]) for x in L]; cari(hs, True); random.seed(1); ac = [[i for i in range(len(L)) if mm[i] == m] for m in range(3)]; h2 = hs[:]
        for v in ac:
            w = v[:]; random.shuffle(w)
            for i, j in zip(v, w): h2[i] = hs[j]
        print("     acak:", cari(h2, False))

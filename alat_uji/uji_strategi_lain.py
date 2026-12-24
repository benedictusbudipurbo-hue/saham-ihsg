# PROTOKOL_niche5.txt AB (harga resmi BEI). python uji_strategi_lain.py <folder prices BEI>
import csv, glob, math, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from latihan import fraksi
MS = lambda t: 0 if t < "2022" else 1 if t < "2024" else 2
def satu(p):
    b = []; k = os.path.basename(p)[:-4]
    for r in csv.DictReader(open(p, encoding="utf-8")):
        try: b.append((r["date"], *[float(r[q] or 0) for q in ("high", "low", "close", "previous", "volume", "value", "bid", "offer", "listed_shares")]))
        except ValueError: pass
    b = [x for x in b if x[0] <= "2026-12-21" and x[3] > 0]; n = len(b); K = [1.0]*n; H = [1.0]*n; Lw = [1.0]*n; g = [0.0]*n; B1 = []; B2 = []; B3 = []; B4 = []; D = []; ra = rb = kos = 0
    for i in range(n):
        t, h, l, c, pr, v, nl, bd, of, ls = b[i]
        if i: g[i] = c/pr-1 if pr > 0 else 0; K[i] = K[i-1]*(1+g[i])
        H[i] = K[i]*max(h, c)/c; Lw[i] = K[i]*(min(l, c) if l > 0 else c)/c
    nv = [x[6] for x in b]
    for i in range(1, n):
        t, h, l, c, pr, v, nl, bd, of, ls = b[i]; A = v > 0 and c == h and of == 0 and bd > 0 and g[i] >= .095; R = v > 0 and c == l and bd == 0 and of > 0 and g[i] <= -.045; pa, pb, pk = ra, rb, kos
        ra = ra+1 if A else 0 if v > 0 else ra; rb = rb+1 if R else 0 if v > 0 else rb; kos = 0 if v > 0 else kos+1
        if i < 61 or not v: continue
        q = sorted(nv[i-60:i]); lik = q[30] >= 1e9 or pk >= 3 and sum(x > 0 for x in nv[i-60-min(pk, i-60):i-pk]) > 40 and st.median(nv[max(0, i-60-pk):i-pk] or [0]) >= 1e9
        if not lik: continue
        sh = [None]*4
        if i+5 < n: sh = [max(H[i+1:i+6])/K[i] >= 1.05, min(Lw[i+1:i+6])/K[i] <= .95, K[i+5]/K[i] > 1.004, K[i+5]/K[i] < .996]; D.append((t, *sh))
        if i+5 < n:
            e = (t, sh, K[i+5]/K[i]-1, k)
            if pb and not R: B1.append(("ARB", pb, g[i] > 0, e))
            if pa and not A: B1.append(("ARA", pa, g[i] > 0, e))
            if pk >= 3: B3.append((K[i-pk]/K[max(0, i-pk-20)]-1, e))
        if i+5 < n and pk == 0:
            sg = st.pstdev(g[i-20:i])
            if sg > 0:
                for m in (1, 2, 3):
                    L = pr*(1-m*sg); f = fraksi(L); L = math.floor(L/f)*f
                    if L >= 50 and l > 0 and l <= L-f and L >= pr*.80:
                        kb = K[i-1]*L/pr; tut = K[i]/kb-1-.004; tg = next((.03-.004 for j in range(i+1, i+6) if H[j] >= kb*1.03), None); B2.append((t, m, q[30] >= 5e10, tut, (K[i+5]/kb-1-.004) if tg is None else tg, k))
        if b[i-1][9] > 0 and ls/b[i-1][9] >= 1.9 and b[i-1][3]/pr >= 1.8:
            z = lambda a, w: K[i+w]/K[i+a-1]-1 if i+w < n and i+a-1 >= 0 else None
            B4.append((t, k, [z(-20, -1), z(1, 5), z(1, 20), z(1, 60)]))
    return B1, B2, B3, B4, D
if __name__ == "__main__":
    with Pool(3) as pl: X = pl.map(satu, glob.glob(os.path.join(sys.argv[1], "*.csv")), chunksize=12)
    G = defaultdict(lambda: [0]*5)
    for x in X:
        for t, *s in x[4]:
            z = G[t]; z[0] += 1
            for j in range(4): z[j+1] += s[j]
    F = ("sentuh +5%", "sentuh -5%", "tutup naik", "tutup turun")
    def lap(nm, E):
        M = [[e for e in E if MS(e[0]) == m] for m in range(3)]
        if min(len(m) for m in M) < 30: print("     ", nm, "n", [len(m) for m in M], "terlalu sedikit"); return
        s = []; ok = []
        for j, f in enumerate(F):
            P = [(100*sum(e[1][j] for e in m)/len(m), 100*st.fmean(G[e[0]][j+1]/G[e[0]][0] for e in m)) for m in M]; s.append(f+" "+"/".join(f"{a:.0f}" for a, _ in P)+" ("+"/".join(f"{a:.0f}" for _, a in P)+")")
            if all(a >= (80 if j < 2 else 70) and a-w >= 10 for a, w in P): ok.append(f)
        print("LOLOS" if ok else "     ", nm, "n", "/".join(str(len(m)) for m in M), "|", " | ".join(s), "| rata", "/".join(f"{100*st.fmean(e[2] for e in m):+.1f}" for m in M))
    B1 = [y for x in X for y in x[0]]
    for nm in ("ARB", "ARA"):
        for r in (1, 2, 3):
            for ar in (None, True, False): lap(f"lepas {nm} sesudah >={r} hari, hari itu {'naik' if ar else 'turun' if ar is False else 'apa saja'}", [e for a, q, u, e in B1 if a == nm and q >= r and (ar is None or u == ar)])
    B3 = [y for x in X for y in x[2]]; lap("buka suspensi", [e for _, e in B3]); lap("buka suspensi, 20 hari sebelumnya naik >=20%", [e for r, e in B3 if r >= .2]); lap("buka suspensi, sebelumnya turun", [e for r, e in B3 if r < 0])
    B2 = [y for x in X for y in x[1]]
    for m in (1, 2, 3):
        for bs in (False, True):
            M = [[e for e in B2 if e[1] == m and (e[2] or not bs) and MS(e[0]) == z] for z in range(3)]
            if min(map(len, M)) >= 30: print(f"      antre {m}x gejolak{' saham besar' if bs else ''} n {'/'.join(str(len(q)) for q in M)} | jual tutup hari itu: untung {'/'.join(f'{100*sum(e[3] > 0 for e in q)/len(q):.0f}' for q in M)}% rata {'/'.join(f'{100*st.fmean(e[3] for e in q):+.2f}' for q in M)}% | target +3% 5 hari: kena/untung {'/'.join(f'{100*sum(e[4] > 0 for e in q)/len(q):.0f}' for q in M)}% rata {'/'.join(f'{100*st.fmean(e[4] for e in q):+.2f}' for q in M)}%")
    B4 = [y for x in X for y in x[3]]; print("pemecahan saham", len(B4))
    for j, n in enumerate(("-20..-1", "+1..+5", "+1..+20", "+1..+60")):
        q = [y[2][j] for y in B4 if y[2][j] is not None]
        if q: print(f"      {n} n {len(q)} naik {100*sum(v > 0 for v in q)/len(q):.0f}% tengah {100*st.median(q):+.1f}% rata {100*st.fmean(q):+.1f}%")

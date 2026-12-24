# PROTOKOL_niche8.txt AH AI AJ. python uji_putaran8.py <folder prices BEI>
import csv, glob, itertools, math, os, random, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
MS = lambda t: 0 if t < "2022" else 1 if t < "2024" else 2
NB = 1000; LB = .02; HS = (1, 5, 20)
def satu(p):
    k = os.path.basename(p)[:-4]; b = []
    for r in csv.DictReader(open(p, encoding="utf-8")):
        try: b.append((r["date"], *[float(r[q] or 0) for q in ("high", "low", "close", "previous", "volume", "value", "bid", "offer", "listed_shares", "foreign_buy", "foreign_sell", "frequency")]))
        except ValueError: pass
    b = [x for x in b if x[0] <= "2026-12-21" and x[3] > 0 and x[4] > 0]; n = len(b)
    if n < 90: return {}, [], [], {}
    K = [1.0]; [K.append(K[-1]*x[3]/x[4]) for x in b[1:]]; H = [K[i]*max(b[i][1], b[i][3])/b[i][3] for i in range(n)]; L = [K[i]*(min(b[i][2], b[i][3]) if b[i][2] > 0 else b[i][3])/b[i][3] for i in range(n)]
    tr = [0]+[math.log(max(H[i], K[i-1])/min(L[i], K[i-1]))**2 for i in range(1, n)]; s = [0.0]; [s.append(s[-1]+x) for x in tr]
    Z = {}; F = []; J = []; mk = defaultdict(list); md = 0
    for i in range(61, n):
        if i % 5 == 1 or not md: md = st.median(x[6] for x in b[i-60:i])
        t, h, l, c, pr, v, nl, bd, of, ls, fb, fs, fq = b[i]
        if md < 1e9 or not v: continue
        g = c/pr-1
        if i+5 < n: mk[t].append(tuple(K[i+w]/K[i]-1 if i+w < n else None for w in (5, 20, 60)))
        sg = math.sqrt(.6*(s[i+1]-s[i-19])/20+.4*(s[i+1]-s[i-59])/60)
        if sg > 0:
            tk = 0 if sg < .03 else 1 if sg < .045 else 2 if sg < .07 else 3; z = Z.get((t[:7], tk))
            if z is None: z = Z[t[:7], tk] = [[defaultdict(int), defaultdict(int)] for _ in HS]+[[]]
            z[3].append(round(sg, 4))
            for j, w in enumerate(HS):
                if i+w < n:
                    z[j][0][min(NB, max(0, int(math.log(max(H[i+1:i+w+1])/K[i])/sg/LB)+1))] += 1; z[j][1][min(NB, max(0, int(math.log(K[i]/min(L[i+1:i+w+1]))/sg/LB)+1))] += 1
        l0 = b[i-1][9]
        if l0 > 0 and ls/l0-1 >= .01 and abs(pr/b[i-1][3]-1) < .002 and i+5 < n: F.append((t, k, ls/l0-1, tuple(K[i+w]/K[i]-1 if i+w < n else None for w in (5, 20, 60)), K[i]/K[i-20]-1))
        v20 = sum(x[5] for x in b[i-20:i])/20 or 1
        if g >= .07 and v >= 5*v20 and not (c == h and of == 0) and i+10 < n:
            lo = min(L[i+1:i+11])/K[i]-1; J.append((t, k, lo <= -.05, lo <= -.1, lo <= -.15, g, v/v20, nl/md, c/h-1, K[i]/K[i-20]-1, K[i]/K[i-60]-1, sg, c, (fb-fs)/v, md, fq, K[i]/max(H[i-60:i])-1))
    return Z, F, J, dict(mk)
if __name__ == "__main__":
    with Pool(3) as pl: R = pl.map(satu, glob.glob(os.path.join(sys.argv[1], "*.csv")), chunksize=12)
    G = {}
    for Z, _, _, _ in R:
        for key, z in Z.items():
            y = G.setdefault(key, [[[0]*(NB+1), [0]*(NB+1)] for _ in HS]+[[]]); y[3] += z[3]
            for j in range(3):
                for a in (0, 1):
                    for q, m in z[j][a].items(): y[j][a][q] += m
    bl = sorted({k[0] for k in G}); print("AH. batas 95%"); QK = {}
    for j, w in enumerate(HS):
        jd = 1 if w < 20 else 2; T = defaultdict(lambda: [0, 0]); lb = defaultdict(list); W = [defaultdict(lambda: [0, 0]) for _ in (0, 1)]
        for mi in range(12, len(bl)):
            for tk in range(4):
                if (bl[mi], tk) not in G: continue
                for a in (0, 1):
                    h = [0]*(NB+1)
                    for m in bl[max(0, mi-jd-11):mi-jd+1]:
                        if (m, tk) in G: h = [x+y for x, y in zip(h, G[m, tk][j][a])]
                    tot = sum(h)
                    if tot < 300: continue
                    c = 0; q = 0
                    while c+h[q] < .95*tot: c += h[q]; q += 1
                    now = G[bl[mi], tk][j][a]; ok = sum(now[:q+1]); al = sum(now); y = bl[mi][:4]; QK[w, tk, a] = q*LB
                    for kk in ((a, y), (a, f"tk{tk}")): T[kk][0] += ok; T[kk][1] += al
                    W[a][bl[mi]][0] += ok; W[a][bl[mi]][1] += al; lb[a, tk].append(math.exp((1 if a == 0 else -1)*q*LB*st.median(G[bl[mi], tk][3]))-1)
        for a in (0, 1):
            wr = sorted((v[0]/v[1], m) for m, v in W[a].items() if v[1]); print(f"  {w} hari", "batas ATAS " if a == 0 else "batas BAWAH", " ".join(f"{kk[1]}:{100*v[0]/v[1]:.1f}" for kk, v in sorted(T.items()) if kk[0] == a and v[1]), "| lebar tengah per tingkat", " ".join(f"{100*st.median(lb[a, tk]):+.0f}%" for tk in range(4)), "| terburuk", [(m, f"{100*x:.0f}") for x, m in wr[:4]])
    print("   q terakhir", {f"{k}": round(v, 2) for k, v in QK.items()})
    MK = defaultdict(list)
    for _, _, _, m in R:
        for t, v in m.items(): MK[t] += v
    print("AI. saham bertambah"); ALL = [x for r in R for x in r[1]]; cm = {}
    def pas(t):
        if t not in cm: cm[t] = [(st.fmean(q), sum(x < st.fmean(q) for x in q)/len(q)) if (q := [y[j] for y in MK[t] if y[j] is not None]) else None for j in range(3)]
        return cm[t]
    for nm, a, z in (("1-5%", .01, .05), ("5-20%", .05, .2), (">=20%", .2, 99), ("semua >=5%", .05, 99)):
        s = []
        for m in range(3):
            q = [x for x in ALL if a <= x[2] < z and MS(x[0]) == m]; s.append(f"n {len(q)}: "+" ".join(f"+{w} {100*sum(e[0] < e[1][0] for e in y)/len(y):.0f}% ({100*st.fmean(e[1][1] for e in y):.0f}) {100*st.median(e[0]-e[1][0] for e in y):+.1f}" for j, w in enumerate((5, 20, 60)) if (y := [(x[3][j], pas(x[0])[j]) for x in q if x[3][j] is not None and pas(x[0])[j]])))
        print("  ", nm, " | ".join(s))
    LJ = [x for r in R for x in r[2]]; mm = [MS(x[0]) for x in LJ]; TG = ((2, .93, "-5%"), (3, .85, "-10%"), (4, .75, "-15%"))
    print("AJ. lonjakan", len(LJ), "dasar", [f"{100*sum(x[j] for x in LJ if MS(x[0]) == m)/mm.count(m):.0f}" for j, _, _ in TG for m in range(3)]); C = {}
    for j, n in ((5, "naik"), (6, "vol/20h"), (7, "nilai/60h"), (8, "tutup thd tertinggi"), (9, "20 hari"), (10, "60 hari"), (11, "gejolak"), (12, "harga"), (13, "asing neto/vol"), (14, "nilai biasa"), (15, "jml transaksi"), (16, "thd puncak 60h")):
        o = sorted(x[j] for x in LJ if x[0] < "2024")
        for z in (.2, .35, .5, .65, .8): v = o[int(z*len(o))]; C[f"{n} <= {v:.3g}"] = [x[j] <= v for x in LJ]; C[f"{n} >= {v:.3g}"] = [x[j] >= v for x in LJ]
    def cari(hs, cetak):
        bit = {n: [sum(1 << i for i, u in enumerate(v) if u and mm[i] == m) for m in range(3)] for n, v in C.items()}; hb = [sum(1 << i for i, x in enumerate(hs) if x[j]) for j in range(3)]; out = []
        for r in (1, 2):
            for ks in itertools.combinations(C, r):
                b = [bit[ks[0]][m] & bit[ks[-1]][m] for m in range(3)]; nn = [bin(x).count("1") for x in b]
                if min(nn) < 60: continue
                for j, (_, th, nm) in enumerate(TG):
                    p = [bin(b[m] & hb[j]).count("1")/nn[m] for m in range(3)]
                    if min(p[:2]) >= th: out.append((p[2] >= th, nm, min(p), " & ".join(ks), [f"{100*q:.0f} n{z}" for q, z in zip(p, nn)]))
        if cetak:
            for nm in ("-5%", "-10%", "-15%"):
                q = [o for o in out if o[1] == nm]; print("    ", nm, "lolos cari", len(q), "terbukti", sum(o[0] for o in q)); [print("       ", o[3], o[4]) for o in sorted((o for o in q if o[0]), key=lambda o: -o[2])[:6]]
        return len(out), sum(o[0] for o in out)
    hs = [x[2:5] for x in LJ]; cari(hs, True); random.seed(5)
    for _ in range(2):
        h2 = hs[:]
        for m in range(3):
            v = [i for i in range(len(LJ)) if mm[i] == m]; w = v[:]; random.shuffle(w)
            for i, j in zip(v, w): h2[i] = hs[j]
        print("     acak", cari(h2, False))

# PROTOKOL_siklus.txt. python uji_siklus.py luar <negara4,divluar> <merata,divmerata> | indo <cache/tgl> <lama> <div> | bei <harga bei> <div>; MODE=harga|a..f1
import glob, json, os, sys, time, statistics as st
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, tt, f, AKHIR
def saham(a):
    dv = a[4]; a = a[:4]; m, b = baca(a); ak = AKHIR.get(m, "9"); n = len(b)
    if n < 330: return m, a[1], {}, {}, []
    pt = os.path.join(dv, ("s_" if a[0] == "luar" else "")+a[1]+".json") if dv else ""; DV = defaultdict(float)
    if pt and os.path.exists(pt): [DV.__setitem__(d[:7], DV[d[:7]]+u) for d, u in ((time.strftime("%Y-%m-%d", time.gmtime(t+25200)), u) for t, u in json.load(open(pt)) if u)]
    MODE = os.environ.get("MODE", "a")
    c = [q[1] for q in b]; w = [q[1]*q[2] for q in b]; r = [0]+[c[i]/c[i-1]-1 for i in range(1, n)]; bk = [0]*(n+1); L = [0]*(n+1)
    for i in range(n): bk[i+1] = bk[i]+(i > 0 and not .4 <= 1+r[i] <= 2.5); L[i+1] = L[i]+(w[i] > 0)
    e = [i for i in range(n-1) if b[i][0][:7] != b[i+1][0][:7]]; R = {}; Z = {}
    for p, i in enumerate(e):
        bl = b[i][0][:7]
        if p and i-e[p-1] >= 12 and bk[i+1] == bk[e[p-1]+1] and L[i+1]-L[e[p-1]+1] >= .6*(i-e[p-1]): R[bl] = c[i]/c[e[p-1]]-1+(min(.3, DV[bl]/c[e[p-1]]) if MODE != 'harga' and bl in DV else 0)      # gerak bulan bl
        if i < 270 or L[i+1]-L[i-59] < 45 or bk[i+1] != bk[i-249] or (m == "ID" and st.median(w[i-59:i+1]) < 1e9): continue
        j = i+61; h = c[j]/c[i+1]-1 if j < n and b[j][0] <= ak and bk[j+1] == bk[i+2] else None
        d = r[i-249:i-19]; Z[bl] = (c[i-20]/c[i-250]-1, (sum(x > 0 for x in d)-sum(x < 0 for x in d))/len(d), h, st.median(w[i-59:i+1]))
    return m, a[1], {q: v for q, v in R.items() if q+"-28" <= ak}, Z, sorted({(int(q[:4]), int(q[5:])) for q in DV})
def lanjut(q): y, m = int(q[:4]), int(q[5:]); return f"{y+m//12}-{m%12+1:02d}"
if __name__ == "__main__":
    md, args = sys.argv[1], sys.argv[2:]
    if md == "luar": A = [(md, os.path.basename(p)[2:-5], s.split(",")[0], "", s.split(",")[1]) for s in args for p in glob.glob(os.path.join(s.split(",")[0], "s_*.json")) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": A = [(md, k, args[0], args[1], args[2]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(args[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(args[0], "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[:-4], args[0], "", args[1]) for p in glob.glob(os.path.join(args[0], "*.csv"))]
    G = defaultdict(list)
    with Pool(3) as p: [G[m].append((k, R, Z, D)) for m, k, R, Z, D in p.imap_unordered(saham, A, chunksize=8) if R]
    MODE = os.environ.get("MODE", "a"); MIN = 6 if MODE == "d" else 4; M1 = {g: defaultdict(dict) for g in range(12)}; TP = defaultdict(dict); MN = []; MB = []; M2 = defaultdict(dict); H2 = []
    for m, S in G.items():
        P = defaultdict(list); [P[q].append(v) for _, R, _, _ in S for q, v in R.items()]; P = {q: f(v) for q, v in P.items() if len(v) >= 10}
        X = [(k, {q: v-P[q] for q, v in R.items() if q in P}, Z, D) for k, R, Z, D in S]; MDN = defaultdict(list); [MDN[q].append(z[3]) for _, _, Z, _ in X for q, z in Z.items()]; MDN = {q: st.median(v) for q, v in MDN.items()}; W = {g: defaultdict(list) for g in range(12)}
        for k, E, Z, D in X:
            for q in Z:
                t = lanjut(q)
                if t not in E: continue
                y = int(t[:4]); bk = int(t[5:])
                if MODE == "b" and any(q2 == bk and y-10 <= y2 <= y for y2, q2 in D) or MODE == "c" and Z[q][3] < MDN[q] or MODE == "e" and bk < 3: continue
                L = defaultdict(list); [L[int(u[5:])].append(v) for u, v in E.items() if y-10 <= int(u[:4]) < y and not (MODE == "f0" and int(u[:4]) % 2 or MODE == "f1" and not int(u[:4]) % 2)]; al = [v for w in L.values() for v in w]; s = sum(al)
                for g in range(12):
                    w = L.get((int(t[5:])-1+g) % 12+1, [])
                    if len(w) >= MIN and len(al)-len(w) >= 11*MIN//2: W[g][t].append((f(w)-(s-sum(w))/(len(al)-len(w)), E[t]))
        for g in range(12):
            for t, w in W[g].items():
                if len(w) < 18: continue
                w.sort(); n = len(w)//3; M1[g][t][m] = f(x[1] for x in w[-n:])-f(x[1] for x in w[:n])
                if g == 0: TP[t][m] = f(x[1] for x in w[-n:])-f(x[1] for x in w); u = f(x[1] for x in w); MN += [x[1] > u for x in w[-n:]]; MB += [x[1] > u for x in w[:n]]
        B = defaultdict(list); [B[q].append(z) for _, _, Z, _ in X for q, z in Z.items() if z[2] is not None]
        for q, w in B.items():
            if len(w) < 24: continue
            u = f(z[2] for z in w); w.sort(); w = sorted(w[-(len(w)//3):], key=lambda z: z[1]); n = len(w)//2; M2[q][m] = f(z[2] for z in w[-n:])-f(z[2] for z in w[:n]); H2.append((f(z[2] for z in w[-n:])-u, f(z[2] for z in w[:n])-u))
    def cetak(nm, D, bagi=1, rinci=True):
        y = [f(v.values()) for q, v in sorted(D.items())]
        if len(y) < 6: return print(nm, "kurang data")
        t = tt(y)/bagi; h = len(y)//2
        if not rinci: return print(f"   {nm} {100*f(y):+.2f}% t {t:+.1f}", end=";")
        C = defaultdict(list); [C[m].append(x) for v in D.values() for m, x in v.items()]; gr = [[f(v.values()) for v in ({m: x for m, x in d.items() if (m in ("HK", "KL", "SZ", "TW")) == g} for d in D.values()) if v] for g in (0, 1)]
        print(f"{nm} {100*f(y):+.2f}% t {t:+.1f} ({len(y)} bulan) paruh {100*f(y[:h]):+.2f}/{100*f(y[h:]):+.2f} | tanpa short {100*f(gr[0] or [0]):+.2f} merata {100*f(gr[1] or [0]):+.2f} | " + " ".join(f"{m} {100*f(v):+.2f}({len(v)})" for m, v in sorted(C.items())))
    cetak("M1 BULAN BAIK, atas-bawah", M1[0]); cetak("   atas lawan pasar", TP); print(f"   mengalahkan rata-rata: atas {100*f(MN):.1f}% bawah {100*f(MB):.1f}%" if MN else ""); [cetak(f"geser +{g}", M1[g], 1, False) for g in range(1, 12)]; print()
    cetak("M2 NAIK MERATA - LOMPATAN 60 hari", M2, 3**.5); print(f"   lawan semua saham: merata {100*f(x[0] for x in H2):+.1f}%, lompatan {100*f(x[1] for x in H2):+.1f}%" if H2 else "")

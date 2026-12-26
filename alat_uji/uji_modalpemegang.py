# PROTOKOL_modalpemegang.txt. python uji_modalpemegang.py luar <negara4> | indo <cache/tgl> <lama> | bei <harga bei>
import csv, glob, os, json, statistics as st, sys
from bisect import bisect_left, bisect_right
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_nasib import f, gabung
AKHIR = {"SS": "2010-03-31", "SR": "2017-03-31", "QA": "2023-07-31", "CM": "2023-10-31", "CA": "2026-11-30"}
KJ = ["A4 lewat modal ke atas", "A5 lewat modal ke bawah", "B1 pendinginan", "B2 berhenti lama", "B3 lama, buka naik", "B4 lama, buka turun"]
def baca(a):
    md, k, x, y = a
    if md == "luar": return k.rsplit(".", 1)[-1], [(q[0], q[1], (q[2] or 0)) for q in json.load(open(os.path.join(x, "s_"+k+".json"))) if q[1]]
    if md == "indo": return "ID", [(q[0], q[1], q[2] or 0) for q in gabung(k, x, y)]
    b = []; g = 1.0; pc = None
    for r in csv.DictReader(open(os.path.join(x, k+".csv"))):
        c, pv = float(r["close"] or 0), float(r["previous"] or 0)
        if not c: continue
        if pc and pv and abs(pv/pc-1) > .001: g *= pc/pv
        pc = c; b.append((r["date"], c*g, float(r["value"] or 0)/(c*g)))
    return "ID", b
def tgl(a): m, b = baca(a); return m, [q[0] for q in b if q[2] > 0]
def saham(a):
    m, b = baca(a[0]); K = a[1].get(m, []); ak = AKHIR.get(m, "9"); n = len(b)
    if n < 330 or len(K) < 330: return []
    T = [q[0] for q in b]; c = [q[1] for q in b]; v = [q[2] for q in b]; O = []
    bk = [0]*(n+1); P = [0.0]*(n+1); Q = [0.0]*(n+1); L = [0]*(n+1)
    for i in range(n): P[i+1] = P[i]+v[i]; Q[i+1] = Q[i]+v[i]*c[i]; L[i+1] = L[i]+(v[i] > 0); bk[i+1] = bk[i]+(i > 0 and not .4 <= c[i]/c[i-1] <= 2.5)
    pos = lambda t: bisect_right(T, t)-1
    H = lambda t: K[t] if 0 <= t < len(K) else None
    def maju(t, h):
        """imbal dari tutup kalender t+1 sampai t+1+h"""
        x, y = H(t+1), H(t+1+h)
        if not y or y > ak: return None
        i, j = pos(x), pos(y)
        return c[j]/c[i]-1 if i >= 0 and bk[j+1] == bk[i+1] and T[-1] >= y else None
    modal = lambda i: (Q[i+1]-Q[i-249])/(P[i+1]-P[i-249]) if P[i+1] > P[i-249] else None
    sah = lambda i: i >= 250 and L[i+1]-L[i-59] >= 45 and bk[i+1] == bk[i-249] and (m != "ID" or st.median(c[q]*v[q] for q in range(i-59, i+1)) >= 1e9)
    for t in range(250, len(K)-22, 20):
        i = pos(K[t])
        if i < 250 or T[i] < K[t-3] or not sah(i): continue
        r = maju(t, 20); r6 = maju(t, 60); r5 = maju(t, 5)
        if r is None: continue
        M = modal(i)
        if not M: continue
        V = P[i+1]-P[i-249]; ci = c[i]; ny = sum(v[q] for q in range(i-249, i+1) if c[q] > ci*1.05)/V; pd = sum(v[q] for q in range(i-249, i+1) if ci/1.05 <= c[q] <= ci*1.05)/V
        O.append(("G", m, t, K[t], r, r6, r5, ci/max(c[i-249:i+1]), ci/c[i-250], ci/M, ny, pd, ci/c[i-5]-1, ci/c[i-20]-1))
    # kejadian A4/A5
    at = []; 
    for i in range(250, n): M = modal(i); at.append((c[i] > M) if M else None)
    lalu = -99
    for j in range(131, len(at)):
        i = j+250
        if at[j] is None or at[j] == at[j-1] or i-lalu < 60: continue
        w = [x for x in at[j-130:j] if x is not None]
        if len(w) < 130: continue
        if at[j] and sum(w) <= 10: e = 0
        elif not at[j] and sum(w) >= 120: e = 1
        else: continue
        if not sah(i): continue
        t = bisect_left(K, T[i]); lalu = i
        if t < len(K) and K[t] == T[i]: O.append(("K", m, t, T[i], maju(t, 20), maju(t, 60), maju(t, 5), e, c[i]/c[i-5]-1, c[i]/c[i-20]-1))
    # kejadian B: selang hari bursa antara dua hari yang ada transaksinya
    ada = [i for i in range(n) if v[i] > 0]
    for a1, a2 in zip(ada, ada[1:]):
        x, y = bisect_left(K, T[a1]), bisect_left(K, T[a2])
        if y >= len(K) or K[y] != T[a2] or x < 60 or a1 < 60: continue
        g = y-x-1
        if g < 1 or g > 250: continue
        i60 = bisect_left(T, K[x-59])
        if L[a1+1]-L[i60] < 55 or (m == "ID" and st.median(c[q]*v[q] for q in range(a1-59, a1+1)) < 1e9): continue
        r1 = c[a2]/c[a1]-1; R = (maju(y, 20), maju(y, 60), maju(y, 5))
        if g <= 4:
            if c[a1]/c[a1-20] >= 1.3: O.append(("K", m, y, T[a2], *R, 2))
        else: O.append(("K", m, y, T[a2], *R, 3)); (r1 >= .05 or r1 <= -.05) and O.append(("K", m, y, T[a2], *R, 4 if r1 > 0 else 5))
    return O
def tt(s): return f(s)/st.stdev(s)*len(s)**.5 if len(s) > 2 and st.stdev(s) else 0
if __name__ == "__main__":
    md = sys.argv[1]
    if md == "luar": A = [(md, os.path.basename(p)[2:-5], sys.argv[2], "") for p in glob.glob(os.path.join(sys.argv[2], "s_*.json")) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": A = [(md, k, sys.argv[2], sys.argv[3]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(sys.argv[3], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(sys.argv[2], "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[:-4], sys.argv[2], "") for p in glob.glob(os.path.join(sys.argv[2], "*.csv"))]
    with Pool(3) as p:
        C = defaultdict(lambda: defaultdict(int)); N = defaultdict(int)
        for m, d in p.imap_unordered(tgl, A, chunksize=8): N[m] += 1; [C[m].__setitem__(t, C[m][t]+1) for t in d]
        KL = {m: sorted(t for t, q in d.items() if q >= max(3, .15*max(d.values()) if md != "indo" else 8)) for m, d in C.items()}
        E = [x for r in p.imap_unordered(saham, [(a, KL) for a in A], chunksize=8) for x in r]
    G = defaultdict(list); [G[x[1], x[2]].append(x) for x in E if x[0] == "G"]; G = {q: w for q, w in G.items() if len(w) >= 30}
    print({m: f"{N[m]} saham, {sum(q[0] == m for q in G)} tanggal, {KL[m][0]}..{KL[m][-1]}" for m in sorted(N)})
    MS = [("2004-11", "0", "2012"), ("2012-18", "2012", "2019"), ("2019-26", "2019", "9")] if md == "indo" else [("s.d. 2015", "0", "2016"), ("sejak 2016", "2016", "9")] if md == "luar" else [("2020-22", "0", "2023"), ("2023-26", "2023", "9")]
    for k, nm in ((9, "A1 untung"), (10, "A2 nyangkut"), (11, "A3 padat")):
        for sd in (1, 0):
            for vr in ("mentah", "TERKENDALI"):
                Z = defaultdict(list); MM = defaultdict(list)
                for (m, t), w in G.items():
                    if vr == "mentah": kot = [w]
                    else:
                        kot = []; s = sorted(w, key=lambda x: x[7]); n3 = len(s)//3
                        for a in (s[:n3], s[n3:-n3], s[-n3:]): u = sorted(a, key=lambda x: x[8]); q = len(u)//3; kot += [u[:q], u[q:-q], u[-q:]]
                    d = []
                    for u in kot:
                        z = sorted(u, key=lambda x: x[k]); q = max(1, round(len(z)*.2)); r = f(x[4] for x in z); d += [x[4]-r for x in (z[-q:] if sd else z[:q])]
                    Z[w[0][3][:7]].append(f(d)); MM[m].append(f(d))
                s = [(b, f(x)) for b, x in sorted(Z.items())]; q = [x for _, x in s]; T = tt(q); sg = 1 if T > 0 else -1; ms = [(a, f([x for b, x in s if l <= b < h] or [0])) for a, l, h in MS]
                print(f"{nm:12s} {'atas ' if sd else 'bawah'} {vr:10s} {100*f(q):+.2f}%/20h t {T:+.1f} | masa {' '.join(f'{100*x:+.2f}' for _, x in ms)} | searah {sum(sg*f(x) > 0 for x in MM.values())}/{len(MM)} |", " ".join(f"{m} {100*f(x):+.2f}" for m, x in sorted(MM.items())))
    rt = {(m, t): [f([x[j] for x in w if x[j] is not None] or [0]) for j in (4, 5, 6)] for (m, t), w in G.items()}; ks = defaultdict(list); [ks[m].append(t) for m, t in sorted(rt)]
    def biasa(m, t, j):
        w = ks.get(m)
        if not w: return None
        i = min(range(max(0, bisect_left(w, t)-1), min(len(w), bisect_left(w, t)+1)), key=lambda q: abs(w[q]-t)); return rt[m, w[i]][j] if abs(w[i]-t) <= 20 else None
    def kembar(x, j):
        w = ks.get(x[1])
        if not w or len(x) < 10: return None
        t = x[2]; i = min(range(max(0, bisect_left(w, t)-1), min(len(w), bisect_left(w, t)+1)), key=lambda q: abs(w[q]-t))
        if abs(w[i]-t) > 20: return None
        u = sorted((abs(y[12]-x[8])+abs(y[13]-x[9])*.5, y[4+j]) for y in G[x[1], w[i]] if y[4+j] is not None)[:5]; return f(q for _, q in u) if u else None
    print("\nKEJADIAN (kurang rata-rata bursa pada tanggal kisi terdekat)")
    for e, nm, kb in [(e, nm, 0) for e, nm in enumerate(KJ)]+[(0, "A4 lawan KEMBAR", 1), (1, "A5 lawan KEMBAR", 1)]:
        if md != "luar" and e == 1: continue          # A5 tidak lolos cari: tidak dibuka
        for j, h in ((2, 5), (0, 20), (1, 60)):
            Z = defaultdict(list); MM = defaultdict(list); al = []; mt = []
            for x in E:
                if x[0] != "K" or x[7] != e or x[4+j] is None: continue
                b = kembar(x, j) if kb else biasa(x[1], x[2], j)
                if b is None: continue
                d = x[4+j]-b; Z[x[3][:4]+("a" if x[3][5:7] < "07" else "b")].append(d); MM[x[1]].append(d); al.append(d); mt.append(x[4+j])
            s = [(b, f(x)) for b, x in sorted(Z.items()) if len(x) >= 5]; q = [x for _, x in s]
            if len(q) < 4: print(f"{nm:24s} {h:2d}h n {len(al)} kurang kejadian", {m: len(x) for m, x in MM.items()}); continue
            T = tt(q); sg = 1 if T > 0 else -1; BM = {m: x for m, x in MM.items() if len(x) >= 30}; ms = [f([x for b, x in s if l <= b < u] or [0]) for _, l, u in MS]
            print(f"{nm:24s} {h:2d}h n {len(al):5d} {100*f(q):+.1f}% t {T:+.1f} | tengah {100*st.median(al):+.1f} kalah {100*f(d < 0 for d in al):.0f}% rugi {100*f(d < 0 for d in mt):.0f}% | masa {' '.join(f'{100*x:+.1f}' for x in ms)} | searah {sum(sg*f(x) > 0 for x in BM.values())}/{len(BM)} |", " ".join(f"{m} {100*f(x):+.1f}({len(x)})" for m, x in sorted(MM.items())))

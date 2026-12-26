# PROTOKOL_berlipat.txt. python uji_berlipat.py luar <negara4> | indo <cache/tgl> <lama> | bei <harga bei>
import glob, os, sys, statistics as st
from bisect import bisect_left, bisect_right
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, tgl, tt, f, AKHIR
HZ = (20, 60, 120, 250); LIPAT = float(os.environ.get("LIPAT", 2)); JD = int(os.environ.get("JD", 60)); LAYU = float(os.environ.get("LAYU", .8)); BTS = float(os.environ.get("BTS", 1e9))
def saham(a):
    m, b = baca(a[0]); K = a[1].get(m, []); ak = AKHIR.get(m, "9"); n = len(b); O = []; bei = a[0][0] == "bei"
    if n < 330 or len(K) < 330: return O
    T = [q[0] for q in b]; c = [q[1] for q in b]; v = [q[2] for q in b]; pos = lambda t: bisect_right(T, t)-1
    L = [0]*(n+1); bk = [0]*(n+1); r = [0.0]*n
    for i in range(n): L[i+1] = L[i]+(v[i] > 0); r[i] = c[i]/c[i-1]-1 if i else 0; bk[i+1] = bk[i]+(i > 0 and not .4 <= c[i]/c[i-1] <= 2.5)
    sah = lambda i: i >= 250 and L[i+1]-L[i-59] >= 45 and bk[i+1] == bk[i-249] and (m != "ID" or st.median(c[q]*v[q] for q in range(i-59, i+1)) >= BTS)
    def hasil(t):
        if t+1 >= len(K): return None
        i = pos(K[t+1]); H = []
        for h in HZ:
            if t+1+h >= len(K) or K[t+1+h] > ak: H.append(None); continue
            j = pos(K[t+1+h]); H.append(c[j]/c[i]-1 if (T[-1] >= K[t+1+h] or bei) and bk[j+1] == bk[i+1] else None)
        J = None
        if H[3] is not None: J = min(c[i:pos(K[t+251])+1]) <= .5*c[i]
        return H, J
    sd = lambda i: st.pstdev(r[i-59:i+1])
    for t in range(250, len(K)-22, 20):
        i = pos(K[t])
        if i >= 250 and T[i] >= K[t-3] and sah(i) and (h := hasil(t)): O.append(("G", m, t, K[t], *h, sd(i)))
    lalu = -999
    for i in range(250, n):
        if c[i] < LIPAT*c[i-JD] or i-lalu < 250: continue
        lalu0, lalu = lalu, i
        if not sah(i): continue
        t = bisect_left(K, T[i])
        if t >= len(K) or K[t] != T[i] or not (h := hasil(t)): continue
        as_ = c[i-JD]*1.1; kb = [None if t+q >= len(K) or not (T[-1] >= K[min(len(K)-1, t+q)] or bei) else min(c[i:pos(K[t+q])+1]) <= as_ for q in (250, 500)]
        O.append(("E1", m, t, T[i], *h, sd(i), kb, a[0][1])); mx = c[i]
        for j in range(i+1, min(n, i+121)):
            mx = max(mx, c[j])
            if c[j] <= LAYU*mx:
                t = bisect_left(K, T[j])
                if t < len(K) and K[t] == T[j] and bk[j+1] == bk[i+1] and (h := hasil(t)): O.append(("E2", m, t, T[j], *h, sd(j), None, a[0][1]))
                break
    return O
if __name__ == "__main__":
    md, X = sys.argv[1:3]
    if md == "indo": A = [(md, k, X, sys.argv[3]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(sys.argv[3], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(X, "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[2:-5] if md == "luar" else os.path.basename(p)[:-4], X, "") for p in glob.glob(os.path.join(X, "s_*.json" if md == "luar" else "*.csv")) if not os.path.basename(p).startswith("s__")]
    with Pool(3) as p:
        C = defaultdict(lambda: defaultdict(int)); [C[m].__setitem__(t, C[m][t]+1) for m, d in p.imap_unordered(tgl, A, chunksize=8) for t in d]
        KL = {m: sorted(t for t, q in d.items() if q >= (8 if md == "indo" else max(3, .15*max(d.values())))) for m, d in C.items()}
        E = [x for r in p.imap_unordered(saham, [(a, KL) for a in A], chunksize=8) for x in r]
    G = defaultdict(list); [G[x[1], x[2]].append(x) for x in E if x[0] == "G"]; G = {q: w for q, w in G.items() if len(w) >= 20}
    RT = {q: [f(y) if (y := [x[4][h] for x in w if x[4][h] is not None]) else None for h in range(4)] for q, w in G.items()}
    RG = {q: [f(z < 0 for z in y) if (y := [x[4][h] for x in w if x[4][h] is not None]) else None for h in range(4)] for q, w in G.items()}
    def kisi(x): q = (x[1], round((x[2]-250)/20)*20+250); return q if q in G else (q[0], q[1]-20) if (q[0], q[1]-20) in G else None
    MS = {"indo": ("2012", "2019"), "luar": ("2016",), "bei": ("2023",)}[md]; ms = lambda b: sum(b >= y for y in MS)
    for e in ("E1", "E2"):
        V = [(x, q) for x in E if x[0] == e and (q := kisi(x))]; print(f"\n{e}: {len(V)} kejadian", {m: sum(x[1] == m for x, _ in V) for m in sorted({x[1] for x, _ in V})})
        def cetak(nm, D, bagi=1, dinilai=False):
            Z = defaultdict(list); M = defaultdict(list)
            for x, d in D: Z[x[3][:4]+("a" if x[3][5:7] < "07" else "b")].append(d); M[x[1]].append(d)
            Z = {b: f(w) for b, w in sorted(Z.items()) if len(w) >= 5}
            if len(Z) < 4: return print(f"  {nm} kurang kejadian ({len(D)})")
            T = tt(list(Z.values()))/bagi; sg = 1 if T > 0 else -1; B = {m: f(w) for m, w in M.items() if len(w) >= 30}; mm = [[z for b, z in Z.items() if ms(b) == k] for k in range(len(MS)+1)]
            print(f"  {'*' if dinilai else ' '}{nm:30s} {100*f(Z.values()):+6.1f} t {T:+.1f} ({len(Z)}) | tengah {100*st.median(d for _, d in D):+.1f} | masa", " ".join(f"{100*f(w):+.1f}" if w else "-" for w in mm), f"| searah {sum(sg*z > 0 for z in B.values())}/{len(B)}", " ".join(f"{m} {100*z:+.0f}" for m, z in sorted(B.items())))
        for h in (0, 1, 2, 3): cetak(f"{HZ[h]} hari kurang pasar", [(x, x[4][h]-RT[q][h]) for x, q in V if x[4][h] is not None and RT[q][h] is not None], dinilai=h == 2, bagi=2**.5 if h == 3 else 1)
        kem = lambda x, q: sorted((w for w in G[q] if w[5] is not None), key=lambda w: abs(w[6]-x[6]))[:5]
        D = [(x, x[5]-f(w[5] for w in k)) for x, q in V if x[5] is not None and len(k := kem(x, q)) == 5]; cetak("bahaya -50% kurang kembar", D, 2**.5, True)
        H = [(x, x[4][2]-f(w[4][2] for w in k)) for x, q in V if x[4][2] is not None and len(k := [w for w in kem(x, q) if w[4][2] is not None]) >= 4]; cetak("120 hari kurang kembar", H)
        u = [x for x, q in V if x[5] is not None]
        if u: print(f"   pernah -50% dalam 250 hari {100*f(x[5] for x in u):.0f}% | kembar {100*f(w[5] for x, q in V if x[5] is not None for w in kem(x, q)):.0f}% | semua saham {100*f(w[5] for q in G for w in G[q] if w[5] is not None):.0f}%")
        for h in range(4): z = [(x[4][h], q) for x, q in V if x[4][h] is not None and RT[q][h] is not None]; z and print(f"   {HZ[h]:3d} hari: rugi {100*f(y < 0 for y, _ in z):.0f}% (biasa {100*f(RG[q][h] for _, q in z):.0f}) kalah pasar {100*f(y < RT[q][h] for y, q in z):.0f}% tengah {100*st.median(y for y, _ in z):+.0f}% rata {100*f(y for y, _ in z):+.0f}% naik >=100% {100*f(y >= 1 for y, _ in z):.0f}%")
        if os.environ.get("BEDAH"):
            import random; random.seed(7); d = sorted((x[4][2]-RT[q][2] for x, q in V if x[4][2] is not None and RT[q][2] is not None), reverse=True); k = max(1, round(.05*len(d)))
            print(f"   BEDAH 120 hari kurang pasar: rata {100*f(d):+.1f} | tanpa {k} terbaik (5%) {100*f(d[k:]):+.1f} | tanpa 5% terbaik DAN terburuk {100*f(d[k:-k]):+.1f} | peluang menang:", " ".join(f"{n} saham {100*f(f(random.choices(d, k=n)) > 0 for _ in range(4000)):.0f}%" for n in (1, 5, 10, 20)), f"| 5% terbaik rata {100*f(d[:k]):+.0f}")
        if e == "E1":
            for k, q in ((0, 250), (1, 500)): w = [x[7][k] for x, _ in V if x[7][k] is not None]; w and print(f"   kembali ke harga asal dalam {q} hari {100*f(w):.0f}% ({len(w)})")

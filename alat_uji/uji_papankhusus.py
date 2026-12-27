# PROTOKOL_papankhusus.txt. python uji_papankhusus.py <harga bei>
import csv, glob, os, statistics as st, sys
from bisect import bisect_right
from collections import defaultdict
from multiprocessing import Pool
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 4 and st.stdev(d) else 0
AWAL = "2025-01-02"
def baca(p):
    """tanggal, tutup disesuaikan, nilai, buka kosong, bid, offer (disesuaikan), ada transaksi"""
    b = []; g = 1.0; pc = None
    for r in csv.DictReader(open(p)):
        if r["date"] < "2024-10-01": continue
        c, pv, v = float(r["close"] or 0), float(r["previous"] or 0), float(r["value"] or 0)
        if not c: continue
        if pc and pv and abs(pv/pc-1) > .001: g *= pc/pv
        pc = c; b.append((r["date"], c*g, v, float(r["open"] or 0) == 0, float(r["bid"] or 0)*g, float(r["offer"] or 0)*g, float(r["volume"] or 0) > 0))
    return b
def tanggal(p): return [q[0] for q in baca(p) if q[6]]
def kejadian(b, K):
    """deret papan: (indeks transaksi mulai, lama, indeks keluar atau None) dari hari-hari bertransaksi"""
    s = [q for q in b if q[6]]; R = []; i = 0
    while i < len(s):
        j = i
        while j < len(s) and s[j][3] == s[i][3]: j += 1
        if s[i][3] and j-i >= 5 and s[i][0] >= AWAL and i >= 20: R.append((i, j-i, j if j < len(s) else None))
        i = j
    return s, R
def saham(a):
    p, K = a; b = baca(p); O = []; k = os.path.basename(p)[:-4]
    if len(b) < 40: return k, O, {}
    ix = {t: i for i, t in enumerate(K)}; s, R = kejadian(b, K); T = [q[0] for q in b]; akhir = {}
    ramai = lambda z: st.median(q[2] for q in s[max(0, z-19):z+1]) >= 5e8
    di = lambda n: b[bisect_right(T, K[n])-1]
    def catat(nm, z, h=None, n2=None):
        n = ix[s[z][0]]; m = n+h if n2 is None else n2
        if m >= len(K) or not ramai(z) or n-akhir.get(nm, -99) < 10: return
        akhir[nm] = n; q, r = s[z], di(m)
        nyata = None if not q[5] else (r[4] or r[1]*.9)/q[5]-1-.004
        O.append((nm, k, n, m, r[1]/q[1]-1, nyata))
    for i, l, j in R:
        d = ix[s[i][0]]; e = ix[s[i-1][0]]
        if s[i+4][3]:
            catat("F4 di papan 5 hr", i+4, 5); catat("F4 di papan 20 hr", i+4, 20)
            if d-e >= 2 and not s[i-1][3]:
                n = ix[s[i+4][0]]; lim = n+10; m = ix[s[j][0]] if j is not None and ix[s[j][0]] <= lim else lim
                catat("F1 menjelang keluar", i+4, n2=m)
        if j is not None:
            nm = "F2 keluar singkat" if 6 <= l <= 8 else "F3 keluar lama" if l >= 20 else None
            if nm: catat(nm+" 5 hr", j, 5); catat(nm+" 20 hr", j, 20)
    P = {}  # untuk rata-rata pasar: (n -> tutup) dan likuid
    y = 0; w = []
    for n, t in enumerate(K):
        while y < len(b) and b[y][0] <= t: w.append(b[y][2]); y += 1
        if y: P[n] = (b[y-1][1], len(w) >= 20 and st.median(w[-20:]) >= 1e9)
    return k, O, P
def lapor(nm, D, K):
    B = defaultdict(list); [B[K[x[2]][:7]].append(100*x[4]) for x in D]; u = sorted(100*x[4] for x in D); q = max(1, len(u)//20)
    N = [x for x in D if x[5] is not None]; BN = defaultdict(list); [BN[K[x[2]][:7]].append(100*x[5]) for x in N]
    th = {y: [100*x[4] for x in D if K[x[2]][:4] == y] for y in ("2025", "2026")}
    print(f"{nm:22s} n {len(D):3d} bulan {len(B)} | rata {f(u):+.2f}% t {tt([f(v) for v in B.values()]):+.1f} (rata bulan {f([f(v) for v in B.values()]):+.2f}) tengah {st.median(u):+.2f} menang {100*f(x > 0 for x in u):.0f} | 2025 {f(th['2025'] or [0]):+.2f} ({len(th['2025'])}) 2026 {f(th['2026'] or [0]):+.2f} ({len(th['2026'])}) | tanpa 5% terbaik {f(u[:-q]):+.2f} | nyata {f(x for v in BN.values() for x in v) if N else 0:+.2f} t {tt([f(v) for v in BN.values()]):+.1f} n {len(N)} | mentah untung {100*f(x[6] > 0 for x in D):.0f} tengah {100*st.median(x[6] for x in D):+.1f}")
if __name__ == "__main__":
    A = sorted(glob.glob(os.path.join(sys.argv[1], "*.csv"))); E = defaultdict(list)
    with Pool(3) as p:
        C = defaultdict(int)
        for d in p.imap_unordered(tanggal, A, 16):
            for t in d: C[t] += 1
        K = sorted(t for t, n in C.items() if n > 200); G = p.map(saham, [(a, K) for a in A], 16)
    PS = {k: P for k, _, P in G}; ms = {}
    def pasar(n, m):
        if (n, m) not in ms: ms[n, m] = f(min(3, P[m][0]/P[n][0]-1) for P in PS.values() if n in P and P[n][1])
        return ms[n, m]
    for _, O, _ in G:
        for nm, k, n, m, r, ny in O: u = pasar(n, m); E[nm].append((nm, k, n, m, r-u, None if ny is None else ny-u, r))
    print("hari bursa", len(K), K[0], K[-1]); [lapor(nm, E[nm], K) for nm in sorted(E)]
    if len(sys.argv) > 2: [print(x[1], K[x[2]], K[x[3]], f"{100*x[6]:+.1f} {100*x[4]:+.1f}") for x in E[sys.argv[2]]]
    print("sebab (dihitung SESUDAH hasil terlihat):")
    for nm in ("F1 menjelang keluar", "F4 di papan 5 hr", "F2 keluar singkat 5 hr"):
        D = E[nm]; B = [x for x in D if x[5] is not None]; Z = [x for x in D if x[5] is None]; v = [x[6] for x in D]; r = lambda q: f"{100*f(x[4] for x in q):+.2f}/{100*st.median(x[4] for x in q):+.2f}" if q else "-"
        print(f"{nm:22s} ada penjual {len(B)}: {r(B)} | tanpa penjual (tidak bisa dibeli) {len(Z)}: {r(Z)} | mentah >=+20% {100*f(x >= .2 for x in v):.0f} <=-20% {100*f(x <= -.2 for x in v):.0f} | t rinci {tt([f(q) for q in [[x[4] for x in D if K[x[2]][:7] == b] for b in sorted({K[x[2]][:7] for x in D})]]):.2f}")

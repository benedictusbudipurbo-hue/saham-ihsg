# PROTOKOL_pencaribei.txt. python uji_pencaribei.py panel <keluar.pkl> <harga bei> <hari> | cari <panel.pkl> naik|turun
import csv, glob, json, os, pickle, random, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import uji_pencari as U
f = st.fmean; tt = U.tt
CIRI = ("asing5", "naik20", "asing20", "asing60", "porsiasing", "puncak120", "hariasing20", "asing20-60", "nilai/trx 20/60", "jumlahtrx 20/60", "nilai/trx", "tutup vs rata2 hari", "letak tutup", "gerak malam", "gerak siang", "rentang 20/60", "jarak bid-offer", "transaksi 20/60", "nego", "besar transaksi", "perputaran", "naik60")
U.CIRI = CIRI; BIT = 12
def saham(a):
    """-> kode, [(bulan, 22 ciri, hasil, hasil harga nyata / None)]"""
    p, H = a; F = lambda x: float(x or 0); B = []; g = 1.0; pc = None
    for r in csv.DictReader(open(p)):
        c, pv = F(r["close"]), F(r["previous"])
        if not c: continue
        if pc and pv and abs(pv/pc-1) > .001: g *= pc/pv
        pc = c; vo, va, hi, lo, op = F(r["volume"]), F(r["value"]), F(r["high"]) or c, F(r["low"]) or c, F(r["open"]) or 0; bd, of = F(r["bid"]), F(r["offer"]); nb, ns = F(r["foreign_buy"]), F(r["foreign_sell"])
        # 0 tgl 1 tutup* 2 nilai 3 volume 4 frek 5 beli asing 6 jual asing 7 tutup/rata2 8 letak 9 malam 10 siang 11 rentang 12 jarak 13 nego 14 tercatat 15 bid* 16 offer*
        B.append((r["date"], c*g, va, vo, F(r["frequency"]), nb, ns, c/(va/vo)-1 if vo and va else 0, (c-lo)/(hi-lo) if hi > lo else .5, op/pv-1 if op and pv else 0, c/op-1 if op else 0, hi/lo-1 if lo else 0, (of-bd)/c if of and bd else .1, F(r["non_regular_value"]), F(r["listed_shares"]), bd*g, of*g))
    n = len(B); O = []; k = os.path.basename(p)[:-4]
    if n < 150: return k, O
    s = lambda j, i, q: sum(B[z][j] for z in range(i-q+1, i+1)); d = lambda a, b: a/b if b else 0
    for e in range(122, n-H):
        if B[e][0][:7] == B[e+1][0][:7] or B[e][3] <= 0: continue
        i = e-1; w = [B[z][2] for z in range(i-59, i+1)]
        if st.median(w) < 1e9 or sum(x > 0 for x in w) < 45: continue
        c = [B[z][1] for z in range(i-119, e+H+1)]
        if any(not .4 <= c[z]/c[z-1] <= 2.5 for z in range(1, len(c))): continue
        v5, v20, v60 = s(3, i, 5), s(3, i, 20), s(3, i, 60); n5, n20, n60 = (d(s(5, i, q)-s(6, i, q), v) for q, v in ((5, v5), (20, v20), (60, v60))); a20, a60, f20, f60 = s(2, i, 20), s(2, i, 60), s(4, i, 20), s(4, i, 60); x = B[i][1]
        C = (n5, x/B[i-20][1], n20, n60, d(s(5, i, 20)+s(6, i, 20), 2*v20), x/max(c[:120]), sum(B[z][5] > B[z][6] for z in range(i-19, i+1)), n20-n60, d(d(a20, f20), d(a60, f60)), d(3*f20, f60), d(a60, f60), s(7, i, 20), s(8, i, 20), s(9, i, 20), s(10, i, 20), d(3*s(11, i, 20), s(11, i, 60)), s(12, i, 20), d(3*a20, a60), d(s(13, i, 60), a60), a60, d(v60, B[i][14]), x/B[i-60][1])
        z = B[e+H]; ny = (z[15] or z[1]*.9)/B[e][16]-1-.004 if B[e][16] else None
        O.append((B[e][0][:7], C, z[1]/B[e][1]-1, ny))
    return k, O
def susun(M):
    """M = {bulan: [(kode, ciri, hasil, nyata)]} -> panel seperti uji_pencari; bursa = AWAL / AKHIR / LAIN"""
    L = []; Y = []; N = []; KD = []; Z = [[] for _ in range(46)]; DP = []; n0 = 0; v = 1.0; lv = []
    for t in sorted(M):
        w = M[t]; n = len(w)
        if n < 40: continue
        v *= f(min(3, q[1][1]) for q in w); lv.append(v)
        if len(lv) < 3: continue
        u = f(min(3, q[2]) for q in w); Y += [max(-1, min(1.5, q[2]-u)) for q in w]; N += [None if q[3] is None else max(-1, min(1.5, q[3]-u)) for q in w]; KD += [q[0] for q in w]
        for j in range(22):
            o = sorted(range(n), key=lambda q: (w[q][1][j], w[q][0])); k = n//3; Z[2*j] += [n0+q for q in o[n-k:]]; Z[2*j+1] += [n0+q for q in o[:k]]
            if j == 5: DP += [n0+q for q in o[n-n//5:]]
        Z[44 if v >= f(lv[-6:]) else 45] += range(n0, n0+n); L.append(("AWAL" if "2020-07" <= t <= "2023-03" else "AKHIR" if t >= "2023-07" else "LAIN", t, n0, n0+n)); n0 += n
    def bit(I):
        a = bytearray(n0//8+1)
        for q in I: a[q >> 3] |= 1 << (q & 7)
        return int.from_bytes(a, "little")
    return dict(L=L, Y=Y, N=N, KD=KD, Z=[bit(z) for z in Z], DP=bit(DP), n=n0)
def rinci(P, x, ms, TB, arah=1, Y=None):
    Y = Y or P["Y"]; X = {}; D = []; A = []; NY = {}
    for m, t, i, j in P["L"]:
        if m != ms: continue
        s = (x >> i) & ((1 << (j-i))-1)
        if s.bit_count() < 3: continue
        I = [i+q for q in range(j-i) if s >> q & 1]; g = [100*arah*Y[q] for q in I]; dd = ((P["DP"] if arah > 0 else P["Z"][11]) >> i) & ((1 << (j-i))-1); X[t] = f(g); D.append(f(100*arah*Y[i+q] for q in range(j-i) if dd >> q & 1)); A += g; ny = [100*P["N"][q] for q in I if P["N"][q] is not None]
        if ny: NY[t] = f(ny)
    if len(X) < 24: return None
    y = [X[t] for t in sorted(X)]; h = len(y)//2; A.sort(); q = [NY[t] for t in sorted(NY)]
    return dict(rata=f(y), t=tt(y)/TB, p1=f(y[:h]), p2=f(y[h:]), dp=f(D), bulan=len(y), n=len(A), menang=100*f(v > 0 for v in A), tengah=st.median(A), tanpa5=f(A[:-max(1, len(A)//20)]), nyata=f(q) if q else -99, tny=tt(q)/TB if q else 0)
def cari(P, arah, TB):
    rg = sum((1 << j)-(1 << i) for m, t, i, j in P["L"] if m == "AWAL"); S = []; q = [int(1000*(arah*y+1.5)) for y in P["Y"]]
    for b in range(BIT):
        a = bytearray(P["n"]//8+1)
        for i, v in enumerate(q):
            if v >> b & 1: a[i >> 3] |= 1 << (i & 7)
        S.append(int.from_bytes(a, "little"))
    L = []
    for a in U.aturan():
        x = U.topeng(P, a) & rg; n = x.bit_count()
        if n < 72 or sum((x & s).bit_count() << b for b, s in enumerate(S))/n/10-150 < 1: continue
        r = rinci(P, x, "AWAL", TB, arah)
        if r and r["rata"] >= 2 and r["t"] >= 2.5 and min(r["p1"], r["p2"]) > 0: L.append((r["t"], a, r, x))
    L.sort(key=lambda z: -z[0]); K = []
    for t, a, r, x in L:
        if all((x & y).bit_count() <= .5*(x | y).bit_count() for _, _, y in K): K.append((a, r, x))
        if len(K) == 20: break
    return len(L), [(a, r, rinci(P, U.topeng(P, a), "AKHIR", TB, arah)) for a, r, _ in K]
def lolos(u, arah): return bool(u) and u["rata"] >= 1 and u["t"] >= 2.5 and min(u["p1"], u["p2"]) > 0 and u["rata"] > u["dp"] and (arah < 0 or u["nyata"] > 0)
def tulis(r): return f"{r['rata']:+.2f}% t {r['t']:+.1f} paruh {r['p1']:+.1f}/{r['p2']:+.1f} pembanding {r['dp']:+.2f} menang {r['menang']:.0f} tengah {r['tengah']:+.1f} tanpa 5% terbaik {r['tanpa5']:+.1f} | nyata {r['nyata']:+.2f} t {r['tny']:+.1f} | n {r['n']} bulan {r['bulan']}" if r else "kurang data"
def putar(a):
    p, arah, H, benih = a; P = pickle.load(open(p, "rb")); TB = max(1, H/20)**.5
    if benih:
        R = random.Random(benih)
        for m, t, i, j in P["L"]:
            z = list(zip(P["Y"][i:j], P["N"][i:j])); R.shuffle(z); P["Y"][i:j] = [q[0] for q in z]; P["N"][i:j] = [q[1] for q in z]
    nL, K = cari(P, arah, TB); return benih, nL, K
if __name__ == "__main__":
    md, p, *a = sys.argv[1:]
    if md == "panel":
        M = defaultdict(list)
        with Pool(3) as q:
            for k, O in q.imap(saham, [(x, int(a[1])) for x in sorted(glob.glob(os.path.join(a[0], "*.csv")))], 8): [M[t].append((k, C, h, ny)) for t, C, h, ny in O]
        P = susun(M); P["H"] = int(a[1]); pickle.dump(P, open(p, "wb")); print("panel", P["n"], "baris", {m: sum(x[0] == m for x in P["L"]) for m in ("AWAL", "LAIN", "AKHIR")}, P["L"][0][1], P["L"][-1][1])
    else:
        ar = 1 if a[0] == "naik" else -1; H = pickle.load(open(p, "rb"))["H"]
        with Pool(3) as q: R = q.map(putar, [(p, ar, H, b) for b in range(11)], 1)
        print(a[0].upper(), H, "hari | kocokan: lolos pencari", [x[1] for x in R[1:]], "lolos penguji", [sum(lolos(u, ar) for _, _, u in x[2]) for x in R[1:]]); _, nL, K = R[0]; print("NYATA lolos pencari", nL, "daftar pendek", len(K), "lolos penguji", sum(lolos(u, ar) for _, _, u in K))
        for k, r, u in K: print(("LOLOS " if lolos(u, ar) else "      ")+" + ".join(U.nama(q) for q in k)); print("    cari", tulis(r)); print("    uji ", tulis(u))

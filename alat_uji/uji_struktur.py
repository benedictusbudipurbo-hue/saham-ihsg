# PROTOKOL_struktur.txt (putaran 123-125). python uji_struktur.py <harga bei> <perdana.json>
import csv, glob, json, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 4 and st.stdev(d) else 0
HZ = (20, 60, 120); BAGI = {20: 1, 60: 1.7, 120: 2.4}; NM = {"B1": "blok premi", "B2": "blok setara", "B3": "blok diskon", "R1": "rights +5 hr", "R2": "rights +30 hr", "I1": "kembali perdana", "I2": "jebol perdana"}
AK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "rights.csv")
def baca(p):
    """tanggal -> (tutup disesuaikan, nilai, bid, offer, g, nego %saham, nego harga/tutup-1, nego nilai)"""
    b = {}; g = 1.0; pc = None; F = lambda x: float(x or 0)
    for r in csv.DictReader(open(p)):
        c, pv = F(r["close"]), F(r["previous"])
        if not c: continue
        if pc and pv and abs(pv/pc-1) > .001: g *= pc/pv
        pc = c; nv, nw, ls = F(r["non_regular_volume"]), F(r["non_regular_value"]), F(r["listed_shares"])
        b[r["date"]] = (c*g, F(r["value"]), F(r["bid"])*g, F(r["offer"])*g, g, nv/ls if ls else 0, nw/nv/c-1 if nv else 0, nw)
    return b
def aktif(p): return [t for t, q in baca(p).items() if q[1] > 0]
def saham(a):
    p, K, rt, pd = a; k = os.path.basename(p)[:-4]; b = baca(p); n = len(K); c = [None]*n; w = [0]*n; Q = [None]*n
    for i, t in enumerate(K):
        q = b.get(t); Q[i] = q; c[i] = q[0] if q else (c[i-1] if i else None); w[i] = q[1] if q else 0
    if not b or sum(x > 0 for x in w) < 80: return k, [], {}
    ix = {t: i for i, t in enumerate(K)}; md = {}
    def med(i):
        if i not in md: md[i] = st.median(w[i-59:i+1]) if i >= 59 and c[i-59] is not None else 0
        return md[i]
    E = []; akhir = {}
    def catat(q, i):
        if i+1 >= n or not Q[i+1] or w[i+1] <= 0 or med(i) < 5e8 or i-akhir.get(q, -99) < 60: return
        akhir[q] = i; e = i+1
        for h in HZ:
            if e+h >= n: continue
            r = c[e+h]/c[e]-1; o, z = Q[e][3], Q[e+h]; bid = z[2] if z and z[2] else c[e+h]*.9
            E.append((q, k, e, h, r, bid/o-1-.004 if o else None))
    for i in range(n):
        q = Q[i]
        if q and q[5] >= .01 and q[7] >= 5e9: d = q[6]; z = "B1" if d >= .1 else "B2" if abs(d) <= .03 else "B3" if d <= -.1 else None; z and catat(z, i)
    for t in rt:
        i = ix.get(t)
        if i is not None:
            if i+5 < n: catat("R1", i+4)     # beli tutup hari ke-5 sesudah ex
            if i+30 < n: catat("R2", i+29)
    if pd:
        t0, h0 = pd; i0 = ix.get(t0)
        if i0 is not None:
            bw = at = 0
            for i in range(i0, n):
                if w[i] <= 0: continue
                if c[i] > h0:
                    if bw >= 120: catat("I1", i)
                    at += 1; bw = 0
                elif c[i] < h0:
                    if at >= 20: catat("I2", i)
                    bw += 1; at = 0
    P = {i: (c[i], med(i) >= 1e9) for i in range(59, n) if c[i]}
    return k, E, P
def lapor(D, K, q, h):
    if len(D) < 5: print(f"{NM[q]:16s} {h:3d} hr n {len(D)} terlalu sedikit"); return
    B = defaultdict(list); N = defaultdict(list); [B[K[x[2]][:7]].append(100*x[4]) for x in D]; [N[K[x[2]][:7]].append(100*x[5]) for x in D if x[5] is not None]; u = sorted(100*x[4] for x in D); z = max(1, len(u)//20)
    a, b = ([100*x[4] for x in D if (K[x[2]] < "2023") == y] for y in (True, False)); nn = [x for v in N.values() for x in v]
    print(f"{NM[q]:16s} {h:3d} hr n {len(D):3d} bulan {len(B):2d} | rata {f(u):+6.2f} (per bulan {f(f(v) for v in B.values()):+.2f}) t {tt([f(v) for v in B.values()])/BAGI[h]:+.1f} tengah {st.median(u):+.1f} menang {100*f(x > 0 for x in u):.0f} | 20-22 {f(a) if a else 0:+.1f} ({len(a)}) 23-26 {f(b) if b else 0:+.1f} ({len(b)}) | tanpa 5% terbaik {f(u[:-z]):+.2f} | nyata {f(nn) if nn else 0:+.2f} t {tt([f(v) for v in N.values()])/BAGI[h] if len(N) > 4 else 0:+.1f} n {len(nn)} | untung {100*f(x[6] > 0 for x in D):.0f}")
if __name__ == "__main__":
    A = sorted(glob.glob(os.path.join(sys.argv[1], "*.csv"))); PD = {x["k"]: (x["t"], x["h"]) for x in json.load(open(sys.argv[2]))}; RT = defaultdict(list)
    for r in csv.DictReader(open(AK, encoding="utf-8")):
        if r["status"] == "terjadi": RT[r["kode"]].append(r["tanggal_ex"])
    with Pool(3) as p:
        C = defaultdict(int)
        for d in p.imap_unordered(aktif, A, 16):
            for t in d: C[t] += 1
        K = sorted(t for t, m in C.items() if m > 200); G = p.map(saham, [(a, K, RT.get(os.path.basename(a)[:-4], []), PD.get(os.path.basename(a)[:-4])) for a in A], 8)
    PS = [P for _, _, P in G if P]; ms = {}
    def pasar(e, h):
        if (e, h) not in ms: ms[e, h] = f(min(3, P[e+h][0]/P[e][0]-1) for P in PS if e in P and P[e][1] and e+h in P)
        return ms[e, h]
    E = defaultdict(list)
    for _, X, _ in G:
        for q, k, e, h, r, ny in X: u = pasar(e, h); E[q, h].append((q, k, e, h, r-u, None if ny is None else ny-u, r))
    print("hari bursa", len(K), K[0], K[-1])
    for q in NM:
        for h in HZ: lapor(E[q, h], K, q, h)
    if len(sys.argv) > 3:
        for x in sorted(E[sys.argv[3], int(sys.argv[4])], key=lambda x: x[2]): print(x[1], K[x[2]], f"{100*x[6]:+.0f}% selisih {100*x[4]:+.0f}")

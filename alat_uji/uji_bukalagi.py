# PROTOKOL_modalpemegang.txt, uji tekan B4. python uji_bukalagi.py luar <negara4> | bei <harga bei>
import csv, os, sys, glob, statistics as st
from bisect import bisect_left, bisect_right
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, tgl, tt, f, AKHIR
def saham(a):
    m, b = baca(a[0]); K = a[1].get(m, []); ak = AKHIR.get(m, "9"); n = len(b); O = []
    if n < 90 or len(K) < 330: return O
    T = [q[0] for q in b]; c = [q[1] for q in b]; v = [q[2] for q in b]; ada = [i for i in range(n) if v[i] > 0]
    def imbal(t):
        if t+21 >= len(K) or K[t+21] > ak: return None
        i, j = bisect_right(T, K[t+1])-1, bisect_right(T, K[t+21])-1
        return c[j]/c[i]-1 if i >= 0 and T[-1] >= K[t+21] and all(.4 <= c[q]/c[q-1] <= 2.5 for q in range(i+1, j+1)) else None
    lik = lambda i: m != "ID" or st.median(c[q]*v[q] for q in range(i-59, i+1)) >= 1e9
    for t in range(60, len(K)-22, 10):
        i = bisect_right(T, K[t])-1
        if i >= 60 and T[i] >= K[t-3] and sum(v[q] > 0 for q in range(i-59, i+1)) >= 45 and lik(i) and (r := imbal(t)) is not None: O.append(("G", m, t, r, c[i]/c[i-5]-1, c[i]/c[i-20]-1))
    for a1, a2 in zip(ada, ada[1:]):
        if a1 < 60: continue
        x, y = bisect_left(K, T[a1]), bisect_left(K, T[a2])
        if y >= len(K) or K[y] != T[a2] or x < 60 or not 3 <= y-x-1 <= 250: continue
        if sum(v[q] > 0 for q in range(bisect_left(T, K[x-59]), a1+1)) < 55 or not lik(a1): continue
        r = imbal(y)
        if r is not None: O.append(("K", m, y, r, c[a2]/c[max(0, a2-5)]-1, c[a2]/c[max(0, a2-20)]-1, y-x-1, c[a2]/c[a1]-1, T[a2], a[0][1], K[y+1]))
    return O
if __name__ == "__main__":
    md, X = sys.argv[1:3]; A = [(md, os.path.basename(p)[2:-5] if md == "luar" else os.path.basename(p)[:-4], X, "") for p in glob.glob(os.path.join(X, "s_*.json" if md == "luar" else "*.csv")) if not os.path.basename(p).startswith("s__")]
    with Pool(3) as p:
        C = defaultdict(lambda: defaultdict(int)); [C[m].__setitem__(t, C[m][t]+1) for m, d in p.imap_unordered(tgl, A, chunksize=8) for t in d]; KL = {m: sorted(t for t, q in d.items() if q >= max(3, .15*max(d.values()))) for m, d in C.items()}
        E = [x for r in p.imap_unordered(saham, [(a, KL) for a in A], chunksize=8) for x in r]
    G = defaultdict(list); [G[x[1], x[2]].append(x) for x in E if x[0] == "G"]
    def banding(x):
        t = x[2]//10*10; w = G.get((x[1], t)) or []
        if len(w) < 15: return None
        return f(q[3] for q in w), f(q[3] for q in sorted(w, key=lambda q: abs(q[4]-x[4])+.5*abs(q[5]-x[5]))[:5]), f(q[3] < 0 for q in w)
    EV = [(x, banding(x)) for x in E if x[0] == "K"]; EV = [(x, b) for x, b in EV if b]
    def cetak(nm, S, k=0, per=lambda t: t[:4]+("a" if t[5:7] < "07" else "b"), mn=1):
        if sum(1 for _ in S) < 5: return print(f"  {nm:34s} n {len(S)}, kurang")
        Z = defaultdict(list); [Z[per(x[8])].append(x[3]-b[k]) for x, b in S]; q = [f(w) for w in Z.values() if len(w) >= mn] or [f(w) for w in Z.values()]; d = [x[3]-b[k] for x, b in S]
        print(f"  {nm:34s} n {len(d):4d} {100*f(q):+.1f}% t {tt(q):+.1f} ({len(q)} masa) | tengah {100*st.median(d):+.1f} kalah {100*f(y < 0 for y in d):.0f}% | rugi {100*f(x[3] < 0 for x, _ in S):.0f}% lawan biasa {100*f(b[2] for _, b in S):.0f}% | turun >=10% lagi {100*f(x[3] <= -.1 for x, _ in S):.0f}%")
    P = lambda g, u, lo=-1: [z for z in EV if z[0][6] >= g and lo <= z[0][7] <= u]
    B = P(5, -.05); cetak("B4 acuan, lawan rata-rata", B, mn=5); cetak("(a) lawan kembar", B, 1, mn=5); s = {}; [s.setdefault((z[0][1], z[0][9]), z) for z in sorted(B, key=lambda z: z[0][8])]; cetak("(b) satu per saham", list(s.values()), mn=5); cetak("(c) per bulan", B, per=lambda t: t[:7])
    for nm, g, u in (("(e) ambang -2%", 5, -.02), ("(e) ambang -10%", 5, -.1), ("(e) berhenti >=3 hari", 3, -.05), ("(e) berhenti >=10 hari", 10, -.05), ("semua yang dibuka lagi", 5, 9)): cetak(nm, P(g, u), mn=5)
    cetak("dibuka lagi, TIDAK turun 5%", P(5, 9, -.05), mn=5); print("  per bursa", {m: (len(w := [x[3]-b[0] for x, b in B if x[1] == m]), round(100*f(w), 1)) for m in sorted({x[1] for x, _ in B})})
    if md == "bei":
        k1 = k2 = nn = bk = 0; Th = defaultdict(list)
        for x, b in B:
            R = {r["date"]: r for r in csv.DictReader(open(os.path.join(X, x[9]+".csv")))}; r = R.get(x[10]); r0 = R.get(x[8]); Th[x[8][:4]].append(x[3]-b[0])
            if r: nn += 1; k1 += not float(r["bid"] or 0); k2 += float(r["close"]) <= float(r["low"] or 0) and float(r["change"] or 0) < 0
            bk += bool(r0 and not float(r0["bid"] or 0))
        print(f"  (f) hari sesudahnya tanpa antrean beli {k1}/{nn}, tutup di harga terendah sambil turun {k2}/{nn}; hari pertama tanpa antrean beli {bk}/{len(B)}"); print("  per tahun", {t: (len(w), round(100*f(w), 1)) for t, w in sorted(Th.items())})
        print("  terbaru", [(x[9], x[8], x[6], round(100*x[7]), round(100*x[3])) for x, _ in sorted(B, key=lambda z: z[0][8])[-10:]])

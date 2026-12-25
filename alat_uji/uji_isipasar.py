# PROTOKOL_isipasar.txt. python uji_isipasar.py luar <folder> <utama|lain1|lain2> <keluar.json> | nilai <utama.json> [lain.json ...]
import json, math, os, statistics as st, sys
from collections import defaultdict
from itertools import accumulate
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
TD = ("LUAS", "SEMPIT", "KOMPAK", "DASAR", "BANGKIT"); AR = dict(zip(TD, (1, -1, -1, 1, 1))); f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 2 and st.stdev(d) else 0
def hitung(X, T):
    """X {kode: [(tgl, tutup)]}, T tanggal bursa -> [(tgl, {tanda: 0/1}, naik60, terdalam60, pasar di atas rata-rata 10 bulan, angka)]"""
    n = len(T); ix = {t: i for i, t in enumerate(T)}; nA = [0]*n; aA = [0]*n; aB = [0]*n; dA = [0]*n; r_ = [0.0]*n; m_ = [0]*n; v2 = [0.0]*n; vn = [0]*n; LL = []
    for k, b in X.items():
        b = [(ix[t], c) for t, c in b if t in ix and c > 0]
        if len(b) < 270: continue
        a = b[0][0]; e = b[-1][0]; L = [None]*n; r = [0.0]*n; q = 0; l = 0.0; pc = b[0][1]; j = 0
        for i in range(a, e+1):
            if j < len(b) and b[j][0] == i:
                z = b[j][1]/pc; r[i] = math.log(z) if .6 < z < 1.6 else 0.0; pc = b[j][1]; j += 1
            l += r[i]; L[i] = l
        LL.append((a, e, L)); q1 = [0.0]+list(accumulate(L[i] or 0.0 for i in range(n))); s2 = [0.0]+list(accumulate(x*x for x in r)); s1 = [0.0]+list(accumulate(r))
        from collections import deque
        d = deque(); td = -99
        for i in range(a, e+1):
            while d and L[d[-1]] >= L[i]: d.pop()
            d.append(i)
            if d[0] <= i-250: d.popleft()
            if d[0] == i and r[i] < 0 and i-a >= 250: td = i
            if i-a < 250: continue
            nA[i] += 1; aA[i] += L[i] > (q1[i+1]-q1[i-199])/200; aB[i] += L[i] > (q1[i+1]-q1[i-49])/50; dA[i] += i-td < 5; r_[i] += r[i]; m_[i] += 1; v2[i] += (s2[i+1]-s2[i-59])/60-((s1[i+1]-s1[i-59])/60)**2
    g = [r_[i]/m_[i] if m_[i] else 0.0 for i in range(n)]; G = list(accumulate(g)); g2 = [0.0]+list(accumulate(x*x for x in g)); g1 = [0.0]+list(accumulate(g)); gg = [0.0]+list(accumulate(G)); O = []; Rh = []
    for i in range(1, n-62):
        if T[i][:7] == T[i-1][:7] or nA[i] < 20 or i < 460 or nA[i-200] < 15: continue
        A2 = aA[i]/nA[i]; B50 = [aB[x]/nA[x] for x in range(i-60, i+1) if nA[x] >= 15]; pk = max(G[i-249:i+1]); vm = (g2[i+1]-g2[i-59])/60-((g1[i+1]-g1[i-59])/60)**2; k = vm/(v2[i]/nA[i]) if v2[i] else 0
        ko = len(Rh) >= 24 and k >= sorted(Rh)[int(.8*len(Rh))]; Rh.append(k); s = {"LUAS": A2 >= .6, "SEMPIT": G[i] >= pk+math.log(.95) and A2 < .5, "KOMPAK": ko, "DASAR": dA[i]/nA[i] >= .3, "BANGKIT": min(B50) <= .2 and B50[-1] >= .6}
        H = [L for a, e, L in LL if a <= i-250 and e >= i+1]; J = []
        for h in range(2, 62): J.append(f(math.exp((L[i+h] if L[i+h] is not None else L[max(x for x in range(i+1, i+h) if L[x] is not None)])-L[i+1]) if L[i+h] is not None or h > 1 else 1 for L in H)-1) if h in (61,) or h % 5 == 0 else None
        O.append((T[i], {a: int(b) for a, b in s.items()}, J[-1], min(J), int(G[i] > (gg[i+1]-gg[i-209])/210), [round(A2, 3), round(dA[i]/nA[i], 3), round(k, 3)]))
    return O
def bursa(a):
    nm, sf, X, bt, D = a; from uji_negara import semu
    ada = set(os.listdir(D)); X = [k for k in dict.fromkeys(X.split()) if "s_"+k+sf+".json" in ada]
    if not X: return None
    T = [t for t in sorted(semu(D, sf, " ".join(X))) if t[:7] <= bt]; return nm, hitung({k: [(x[0], x[1]) for x in json.load(open(os.path.join(D, "s_"+k+sf+".json")))] for k in X}, T)
def selisih(O, td, cara="semua"):
    """{bulan: selisih} saat tanda menyala"""
    if cara == "geser": O = [(o[0], O[i-12][1], *o[2:]) for i, o in enumerate(O) if i >= 12]
    if cara == "arah": b = {u: f([o[2] for o in O if o[4] == u] or [0]) for u in (0, 1)}; return {o[0][:7]: o[2]-b[o[4]] for o in O if o[1][td]}
    m = f(o[2] for o in O); return {o[0][:7]: o[2]-m for o in O if o[1][td]}
def kuartal(d): Q = defaultdict(list); [Q[(m[:4], (int(m[5:7])-1)//3)].append(x) for m, x in d.items()]; return [f(v) for _, v in sorted(Q.items())]
def cetak(L, utama):
    for c in ("semua", "arah", "geser"):
        for k in TD:
            X = {n: selisih(O, k, c) for n, O in L.items()}; X = {n: d for n, d in X.items() if len(d) >= 8}
            if not X: print(c, k, "tidak ada bursa terhitung"); continue
            Z = defaultdict(list); [Z[m].append(x) for d in X.values() for m, x in d.items()]; d = {m: f(v) for m, v in Z.items()}; t = tt(kuartal(d)); a = AR[k]; nb = sum(a*f(x.values()) > 0 for x in X.values()); s1, s2 = (f([x for m, x in d.items() if (m < "2016") == b] or [0]) for b in (True, False)); w = max(4, len(X)-1); ok = utama and c == "semua" and len(X) >= 4 and a*t >= 2.6 and nb >= w and a*s1 > 0 and a*s2 > 0
            print(f"{c:6s} {k:8s} {100*f(d.values()):+.1f}%/60 hari t {t:+.1f} searah {nb}/{len(X)} | s.d.2015 {100*s1:+.1f} sejak2016 {100*s2:+.1f} | "+" ".join(f"{n[:7]} {100*f(x.values()):+.1f}({len(x)})" for n, x in X.items())+(" LOLOS CARI" if ok else ""))
    P = lambda F: [f(100*f(fn(o) for o in O if F(o)) for O in L.values() if sum(map(F, O)) >= 8) for fn in (lambda o: o[2] > 0, lambda o: o[3] <= -.1)]
    print("biasa   : pasar naik %.0f%%, pernah turun >=10%% %.0f%%" % tuple(P(lambda o: True)))
    for k in TD:
        if any(sum(o[1][k] for o in O) >= 8 for O in L.values()): M = [O for O in L.values() if sum(o[1][k] for o in O) >= 8]; b = [f(100*f(fn(o) for o in O) for O in M) for fn in (lambda o: o[2] > 0, lambda o: o[3] <= -.1)]; print("%-8s: pasar naik %.0f%%, pernah turun >=10%% %.0f%%" % (k, *P(lambda o: o[1][k])), "(biasa di bursa yang sama %.0f/%.0f)" % tuple(b))
if __name__ == "__main__":
    if sys.argv[1] == "luar":
        from uji_luar import N4
        D, kel, OUT = sys.argv[2:5]
        if kel == "utama": B = [(k, sf, X, bt, D) for k, (i, sf, bt, X) in N4.items()]
        else:
            from uji_negara import NG as N1
            from uji_negara2 import NG as N2
            B = [(k, v[1], v[2], "2026-11", D) for k, v in (N1 if kel == "lain1" else N2).items()]
        with Pool(int(os.environ.get("KERJA", 1))) as p: R = [r for r in p.imap_unordered(bursa, B) if r]
        for nm, O in R: print(nm, len(O), "bulan", {k: sum(o[1][k] for o in O) for k in TD})
        json.dump(dict(R), open(OUT, "w"))
    else:
        cetak(json.load(open(sys.argv[2])), True)
        if len(sys.argv) > 3: print("\nTAMBAHAN"); L = {}; [L.update(json.load(open(p))) for p in sys.argv[3:]]; cetak(L, False)

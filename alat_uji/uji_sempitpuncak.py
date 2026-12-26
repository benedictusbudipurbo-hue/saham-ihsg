# PROTOKOL_sempitpuncak.txt. python uji_sempitpuncak.py luar <harga> [<harga>] | indo <cache> <lama> | bei <harga bei>
import glob, os, statistics as st, sys
from bisect import bisect_left, bisect_right
from collections import defaultdict, deque
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, AKHIR
f = st.fmean; HZ = (5, 20, 60); KL = ("V1", "V2", "V3", "P"); tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 5 else 0
def muat(a):
    """-> bursa, kode, T, c, ad, bk, layak likuid, kejadian [(i, kelompok)]"""
    m, b = baca(a); ak = AKHIR.get(m, "9"); b = [q for q in b if q[0] <= ak]; n = len(b)
    if n < 330: return None
    T = [q[0] for q in b]; c = [q[1] for q in b]; v = [q[2] for q in b]; ad = [0]*(n+1); bk = [0]*(n+1); s1 = [0.0]*(n+1); s2 = [0.0]*(n+1); V = [0.0]*(n+1); E = []; Q = deque(); lk = None
    for i in range(n):
        r = c[i]/c[i-1]-1 if i else 0; ad[i+1] = ad[i]+(v[i] > 0); bk[i+1] = bk[i]+(i > 0 and not .4 <= 1+r <= 2.5); s1[i+1] = s1[i]+r; s2[i+1] = s2[i]+r*r; V[i+1] = V[i]+v[i]
    if m == "ID": lk = [i < 60 or i % 5 and None or st.median(c[q]*v[q] for q in range(i-59, i+1)) >= 1e9 for i in range(n)]; lk = [lk[i-i % 5] for i in range(n)]
    sd = lambda i, k: max(0, (s2[i]-s2[i-k])/k-((s1[i]-s1[i-k])/k)**2)**.5   # k hari berakhir di i-1
    pk = -99; akhir = dict.fromkeys(KL, -99)
    for i in range(n):
        while Q and c[Q[-1]] < c[i]: Q.pop()
        Q.append(i)
        while Q[0] <= i-250: Q.popleft()
        if Q[0] == i:   # tertinggi 250 hari
            lama = pk; pk = i
            if i < 255 or i-lama <= 10 or v[i] <= 0 or ad[i+1]-ad[i-59] < 45 or bk[i+1] != bk[i-249] or (lk and not lk[i]): continue
            w = c[i-20:i]; s = max(w)/min(w) <= 1.1 and sd(i, 20) <= .7*sd(i, 120) and sd(i, 20) > 0
            g = []
            if s:
                g.append("V1")
                if v[i] >= 1.5*(V[i]-V[i-50])/50:
                    g.append("V2")
                    if c[i] >= 1.25*min(c[i-249:i+1]): g.append("V3")
            else: g.append("P")
            for k in g:
                if i-akhir[k] > 20: akhir[k] = i; E.append((i, k))
    return m, a[1], T, c, ad, bk, lk, E
def bursa(a):
    m, S = a; H = defaultdict(int)
    for s in S:
        for i, t in enumerate(s[2]): H[t] += s[4][i+1] > s[4][i]
    K = sorted(t for t, n in H.items() if n >= 10); nk = len(K); PS = []
    for s in S:
        T = s[2]; n = len(T); j = -1; ps = []
        for t in K:
            while j+1 < n and T[j+1] <= t: j += 1
            ps.append(j)
        PS.append(ps)
    def imbal(s, ps, x, h):
        """layak pada x, masuk x+1, keluar x+1+h"""
        _, _, T, c, ad, bk, lk, _ = s; i, a0, j = ps[x], ps[x+1], ps[x+1+h]
        if i < 250 or T[i] < K[x-3] or T[-1] < K[x+1+h] or ad[i+1]-ad[i-59] < 45 or bk[j+1] != bk[i-249] or (lk and not lk[i]): return None
        return min(3, c[j]/c[a0]-1)
    MB = {}; O = []
    def banding(x, h):
        if (x, h) not in MB: r = [z for s, ps in zip(S, PS) for z in [imbal(s, ps, x, h)] if z is not None]; MB[x, h] = (f(r), st.median(r), sum(z > 0 for z in r)/len(r)) if len(r) >= 10 else None
        return MB[x, h]
    for s, ps in zip(S, PS):
        T, c = s[2], s[3]
        for i, k in s[7]:
            x = bisect_left(K, T[i])
            if x >= nk or K[x] != T[i]: continue
            for h in HZ:
                if x+1+h >= nk: continue
                r = imbal(s, ps, x, h); b = banding(x, h) if r is not None else None
                if b:
                    d = 0
                    if h == 60:
                        a0 = c[ps[x+1]]
                        for q in range(x+2, x+62):
                            z = c[ps[q]]/a0-1
                            if abs(z) >= .07: d = 1 if z > 0 else -1; break
                    O.append((k, h, K[x][:7], m, r-b[0], r > b[1], r > 0, b[2], d, s[1]))
    return O
def cetak(nm, O):
    for h in HZ:
        for k in KL:
            X = [o for o in O if o[0] == k and o[1] == h]; B = defaultdict(lambda: defaultdict(list)); [B[o[3]][o[2]].append(o[4]) for o in X]; Z = defaultdict(list); [Z[t].append(f(v)) for q in B.values() for t, v in q.items()]
            if len(Z) < 12: print(nm, k, h, "terlalu sedikit", len(X)); continue
            d = [100*f(v) for _, v in sorted(Z.items())]; g = lambda a, b: 100*f([f(v) for t, v in Z.items() if a <= t < b] or [0]); pr = {q: 100*f(o[4] for o in X if o[3] == q) for q in B}; dd = [o[8] for o in X]
            print(f"{nm:5s} {h:2d}hr {k:2s} {f(d):+.2f}% t {tt(d)/(1.7 if h == 60 else 1):+.1f} positif {sum(x > 0 for x in pr.values())}/{len(pr)} | s.d.2015 {g('0', '2016'):+.2f} 16-20 {g('2016', '2021'):+.2f} 21-26 {g('2021', '9'):+.2f} | kejadian {100*f(o[4] for o in X):+.2f} tengah {100*st.median(o[4] for o in X):+.2f} menang {100*f(o[5] for o in X):.0f} untung {100*f(o[6] for o in X):.0f} (biasa {100*f(o[7] for o in X):.0f}) n {len(X)}"+(f" | -7% dulu {100*dd.count(-1)/len(dd):.0f} +7% dulu {100*dd.count(1)/len(dd):.0f}" if h == 60 else "")+(" | "+" ".join(f"{q} {x:+.1f}" for q, x in sorted(pr.items())) if len(pr) > 1 and h == 20 else ""))
if __name__ == "__main__":
    md, *a = sys.argv[1:]
    if md == "luar": A = [(md, os.path.basename(p)[2:-5], x, "") for x in a for p in glob.glob(os.path.join(x, "s_*.json")) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": A = [(md, k, a[0], a[1]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[:-4], a[0], "") for p in glob.glob(os.path.join(a[0], "*.csv"))]
    with Pool(3) as p:
        G = defaultdict(list); [G[s[0]].append(s) for s in p.imap_unordered(muat, A, 8) if s]; cetak(md, [o for r in p.imap_unordered(bursa, sorted(G.items(), key=lambda z: -len(z[1]))) for o in r])

# PROTOKOL_musimdividen.txt. python uji_musimdividen.py luar <harga> <div> [<harga> <div>] | indo <cache> <lama> <div> | bei <harga bei> <div> <cache> <lama>
import glob, json, os, statistics as st, sys
from bisect import bisect_left, bisect_right
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, AKHIR
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5/1.2 if len(d) > 5 else 0; W = timezone(timedelta(hours=7))
JD = {"A": (-40, -15), "B": (-30, 10), "C": (10, 35)}
def muat(a):
    (md, k, x, y), pd, yh = a; m, b = baca((md, k, x, y)); ak = AKHIR.get(m, "9"); b = [q for q in b if q[0] <= ak]
    if len(b) < 330: return None
    T = [q[0] for q in b]; c = [q[1] for q in b]; v = [q[2] for q in b]; TT, cc = T, c
    if yh:
        h = baca(("indo", k)+yh)[1]
        if not h: return None
        TT = [q[0] for q in h]; cc = [q[1] for q in h]
    D = []
    if os.path.exists(pd):
        for t, z in json.load(open(pd)):
            t = datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"); i = bisect_left(TT, t)-1
            if z > 0 and i >= 0 and z <= .3*cc[i]: D.append((t, z/cc[i]))
    return m, k, T, c, v, sorted(D)
def bursa(a):
    m, S, geser = a; H = defaultdict(int); [H.__setitem__(t, H[t]+1) for s in S for t, x in zip(s[2], s[4]) if x > 0]; K = sorted(t for t, n in H.items() if n >= 10); nk = len(K); A = []
    for _, k, T, c, v, D in S:
        n = len(T); ad = [0]*(n+1); bk = [0]*(n+1)
        for i in range(n): ad[i+1] = ad[i]+(v[i] > 0); bk[i+1] = bk[i]+(i > 0 and not .4 <= c[i]/c[i-1] <= 2.5)
        ps = []; j = -1
        for t in K:
            while j+1 < n and T[j+1] <= t: j += 1
            ps.append(j)
        dv = [0.0]*(nk+1); bes = []
        for t, y in D:
            q = bisect_left(K, t)
            if q < nk: dv[q] += y
            if y >= .01: bes.append(t)
        for i in range(nk): dv[i+1 if i+1 <= nk else nk] += 0
        ku = [0.0]*(nk+1)
        for i in range(nk): ku[i+1] = ku[i]+dv[i]
        A.append((k, T, c, v, ad, bk, ps, ku, bes))
    def imbal(s, x, y):
        k, T, c, v, ad, bk, ps, ku, bes = s; i, j = ps[x], ps[y]
        if i < 60 or T[i] < K[x-3] or T[-1] < K[y] or bk[j+1] != bk[i+1] or ad[i+1]-ad[i-59] < 45: return None
        if m == "ID" and st.median(c[q]*v[q] for q in range(i-59, i+1)) < 1e9: return None
        return max(-.9, min(1.5, c[j]/c[i]-1+ku[y+1]-ku[x+1]))
    MB = {}; O = []
    def banding(x, y):
        if (x, y) not in MB:
            d0 = date.fromisoformat(K[x]); lo = (d0-timedelta(days=400)).isoformat(); r = []
            for s in A:
                b = s[8]; q = bisect_right(b, K[x])
                if q and b[q-1] >= lo:
                    z = imbal(s, x, y)
                    if z is not None: r.append(z)
            MB[x, y] = (f(r), st.median(r)) if len(r) >= 10 else None
        return MB[x, y]
    for s in A:
        for t in s[8]:
            P = bisect_left(K, (date.fromisoformat(t)+timedelta(days=364+geser)).isoformat())
            for w, (a0, a1) in JD.items():
                x, y = P+a0, P+a1
                if x < 60 or y >= nk or K[x] <= t: continue
                r = imbal(s, x, y); b = banding(x, y) if r is not None else None
                if b: O.append((w, K[x][:7], m, r-b[0], r > b[1], r, s[0]))
    return O
def cetak(nm, O):
    for w in JD:
        X = [o for o in O if o[0] == w]; B = defaultdict(lambda: defaultdict(list)); [B[o[2]][o[1]].append(o[3]) for o in X]; Z = defaultdict(list); [Z[b].append(f(v)) for q in B.values() for b, v in q.items()]
        if len(Z) < 12: continue
        d = [100*f(v) for _, v in sorted(Z.items())]; pr = {q: 100*f(f(v) for v in z.values()) for q, z in B.items()}; g = lambda a, b: 100*f([f(v) for t, v in Z.items() if a <= t < b] or [0])
        print(f"{nm:14s} {w} {f(d):+.2f}% t {tt(d):+.1f} | searah {sum((x > 0) == (w != 'C') for x in pr.values())}/{len(pr)} | s.d.2014 {g('0', '2015'):+.2f} 15-20 {g('2015', '2021'):+.2f} 21-26 {g('2021', '9'):+.2f} | per kejadian {100*f(o[3] for o in X):+.2f} di atas tengah {100*f(o[4] for o in X):.0f}% untung {100*f(o[5] > 0 for o in X):.0f}% rata {100*f(o[5] for o in X):+.1f} n {len(X)} | "+" ".join(f"{q} {x:+.1f}" for q, x in sorted(pr.items())))
if __name__ == "__main__":
    md, *a = sys.argv[1:]
    if md == "luar": A = [((md, os.path.basename(p)[2:-5], x, ""), os.path.join(y, os.path.basename(p)), None) for x, y in zip(a[::2], a[1::2]) for p in glob.glob(os.path.join(x, "s_*.json")) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": A = [((md, k, a[0], a[1]), os.path.join(a[2], k+".json"), None) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in p})]
    else: A = [((md, os.path.basename(p)[:-4], a[0], ""), os.path.join(a[1], os.path.basename(p)[:-4]+".json"), (a[2], a[3])) for p in glob.glob(os.path.join(a[0], "*.csv"))]
    with Pool(3) as p:
        G = defaultdict(list); [G[s[0]].append(s) for s in p.imap_unordered(muat, A, 8) if s]; print({m: (len(v), sum(bool(s[5]) for s in v)) for m, v in G.items()}, flush=True)
        for nm, g in ((md, 0), (md+" PALSU", 182)): cetak(nm, [o for r in p.imap_unordered(bursa, [(m, S, g) for m, S in sorted(G.items(), key=lambda z: -len(z[1]))]) for o in r])

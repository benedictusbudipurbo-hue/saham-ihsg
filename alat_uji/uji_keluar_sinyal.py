# PROTOKOL_untung.txt EF. python uji_keluar_sinyal.py <folder prices BEI>
import csv, glob, math, os, random, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
MS = lambda t: 0 if t < "2022" else 1 if t < "2024" else 2; HP = 60
def satu(p):
    k = os.path.basename(p)[:-4]; b = []
    for r in csv.DictReader(open(p, encoding="utf-8")):
        try: b.append((r["date"], *[float(r[q] or 0) for q in ("high", "low", "close", "previous", "volume", "value", "bid", "offer", "listed_shares")]))
        except ValueError: pass
    b = [x for x in b if x[0] <= "2026-12-21" and x[3] > 0 and x[4] > 0]; n = len(b)
    if n < 130: return [], []
    g = [x[3]/x[4]-1 for x in b]; K = [1.0]; [K.append(K[-1]*(1+x)) for x in g[1:]]; V = [K[i]*b[i][6]/b[i][5]/b[i][3] if b[i][5] else 0 for i in range(n)]; V = [v if v and .5 < v/K[i] < 1.6 else 0 for i, v in enumerate(V)]
    H = [K[i]*max(b[i][1], b[i][3])/b[i][3] for i in range(n)]; L = [K[i]*(min(b[i][2], b[i][3]) if b[i][2] > 0 else b[i][3])/b[i][3] for i in range(n)]; s = [0.0, 0.0]; [s.append(s[-1]+math.log(max(H[i], K[i-1])/min(L[i], K[i-1]))**2) for i in range(1, n)]
    vk = [0.0]; [vk.append(vk[-1]+x[5]) for x in b]
    Z = [x[5] > 0 and x[3] <= (x[2] or x[3]) and x[7] == 0 and x[8] > 0 and g[i] <= -.045 for i, x in enumerate(b)]; A = [x[5] > 0 and x[3] == x[1] and x[8] == 0 and x[7] > 0 and g[i] >= .095 for i, x in enumerate(b)]; S = defaultdict(list)
    for i in range(61, n):
        v = b[i][5]
        if not v: continue
        v20 = (vk[i]-vk[i-20])/20 or 1; sj = .07 <= g[i] and v >= 5*(vk[i+1]-vk[i-19])/20; sg = math.sqrt(.3*(s[i+1]-s[i-4])/5+.4*(s[i+1]-s[i-19])/20+.3*(s[i+1]-s[i-59])/60)
        for nm, u in (("ARB", Z[i]), ("ARB lanjutan", Z[i] and b[i][3] >= 124 and (v <= .3*v20 or Z[i-1] and Z[i-2])), ("jatuh >=15% 5 hari", K[i]/K[i-5] <= .85), ("lonjakan", sj), ("naik >=15%, volume <5x", g[i] >= .15 and not sj), ("ex rights", .4 <= b[i][4]/b[i-1][3] <= .97 and b[i][9] < 1.9*max(1, b[i-1][9])), ("tutup >=6% di atas rata harian", b[i][3]*v/b[i][6] >= 1.06 and v >= 3*v20 and not A[i]), ("radar", sg >= .09 and s[i+1]-s[i] >= .04)):
            if u: S[nm].append(i)
    X = []; rd = random.Random(k)
    for i in range(61, n-1):
        if b[i][0][:7] == b[i-1][0][:7] or not V[i] or st.median(x[6] for x in b[i-60:i]) < 1e9: continue
        z = min(n-1, i+HP)
        if z-i < 30: continue
        def keluar(j):      # j = hari sinyal; jual di hari berikutnya yang ada pembeli
            for q in range(j+1, z):
                if V[q] and not Z[q]: return q
            return None
        sig = {nm: next((j for j in v if i < j < z-1), None) for nm, v in S.items()}
        for th in (.1, .2): sig[f"stop-loss tutup -{100*th:.0f}%"] = next((j for j in range(i, z-1) if K[j]/V[i] <= 1-th), None)
        sig["hari acak"] = rd.randrange(i+1, z-1)
        for nm, j in sig.items():
            if j is None: continue
            q = keluar(j)
            X.append((b[i][0], k, nm, None if q is None else b[q][0], None if q is None else tuple(K[q+w]/V[q]-1 if q+w < n else None for w in (20, 60)), 0 if q is None else q-j, j))
    u = {}      # satu sinyal per saham per hari, walau dipegang dari beberapa bulan pembelian
    for x in X: u.setdefault((x[2], x[6]) if x[2] != "hari acak" and "stop" not in x[2] else (x[2], x[0]), x)
    D = []; md = 0
    for i in range(61, n-20):
        if i % 5 == 1 or not md: md = st.median(x[6] for x in b[i-60:i])
        if md >= 1e9 and V[i]: D.append((b[i][0], tuple(K[i+w]/V[i]-1 if i+w < n else None for w in (20, 60))))
    return list(u.values()), D
if __name__ == "__main__":
    with Pool(2) as pl: R = pl.map(satu, glob.glob(os.path.join(sys.argv[1], "*.csv")), chunksize=15)
    G = defaultdict(lambda: [[0, 0.0], [0, 0.0]])
    for r in R:
        for t, y in r[1]:
            for z, v in zip(G[t], y):
                if v is not None: z[0] += 1; z[1] += v
    A = defaultdict(list); [A[x[2]].append(x) for r in R for x in r[0]]; print("sesudah keluar: rata-rata [tengah] saham itu | biasa = beli-lalu-simpan saham likuid lain | % yang turun | 5% terburuk")
    for nm, L in sorted(A.items()):
        for h, w in enumerate((20, 60)):
            o = []; M = defaultdict(list); al = []
            for m in range(3):
                q = [(x[4][h], G[x[3]][h][1]/G[x[3]][h][0], x[3]) for x in L if x[3] and MS(x[3]) == m and x[4][h] is not None and G[x[3]][h][0]]
                if len(q) < 15: o.append(f"n{len(q)}"); al.append(False); continue
                [M[t[:7]].append(a-c) for a, c, t in q]; a, c = st.fmean(x[0] for x in q), st.fmean(x[1] for x in q); al.append(a < 0 and a-c < -.006); s = sorted(x[0] for x in q); o.append(f"n{len(q)} {100*a:+.1f} [{100*st.median(s):+.1f}] biasa {100*c:+.1f} turun {100*sum(v < 0 for v in s)/len(s):.0f}% buruk {100*s[len(s)//20]:.0f}")
            u = [st.fmean(v) for v in M.values()]; t = st.fmean(u)/(st.stdev(u)/len(u)**.5) if len(u) > 5 else 0
            print("BERGUNA" if all(al) and t <= -2 else "       ", f"{nm:31s} {w}h", " | ".join(o), f"| t {t:+.1f} tunggu>1hari {100*sum(x[5] > 1 for x in L)/len(L):.0f}%")

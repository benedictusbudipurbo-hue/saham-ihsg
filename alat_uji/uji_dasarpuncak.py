# PROTOKOL_dasarpuncak.txt. python uji_dasarpuncak.py luar <harga>... | indo <cache> <lama> | bei <harga bei>
import glob, os, statistics as st, sys
from collections import defaultdict, deque
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, AKHIR
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 5 else 0
DS = [f"D{i}" for i in range(1, 9)]; PS = [f"P{i}" for i in range(1, 9)]
def gulir(c, n, mx):
    Q = deque(); O = []
    for i, x in enumerate(c):
        while Q and (c[Q[-1]] <= x if mx else c[Q[-1]] >= x): Q.pop()
        Q.append(i)
        while Q[0] <= i-n: Q.popleft()
        O.append(Q[0])
    return O
def saham(a):
    m, b = baca(a); ak = AKHIR.get(m, "9"); b = [q for q in b if q[0] <= ak]; n = len(b)
    if n < 330: return m, a[1], [], []
    T = [q[0] for q in b]; c = [q[1] for q in b]; v = [q[2] for q in b]; ad = [0]*(n+1); bk = [0]*(n+1); C = [0.0]*(n+1); V = [0.0]*(n+1); s1 = [0.0]*(n+1); s2 = [0.0]*(n+1); rs = [50.0]*n; u = d = 0.0
    for i in range(n):
        r = c[i]/c[i-1]-1 if i else 0; ad[i+1] = ad[i]+(v[i] > 0); bk[i+1] = bk[i]+(i > 0 and not .4 <= 1+r <= 2.5); C[i+1] = C[i]+c[i]; V[i+1] = V[i]+v[i]; s1[i+1] = s1[i]+r; s2[i+1] = s2[i]+r*r
        u = (u*13+max(r, 0))/14; d = (d*13+max(-r, 0))/14; rs[i] = 100*u/(u+d) if u+d else 50
    ma = lambda i, k: (C[i+1]-C[i+1-k])/k; sd = lambda i, k: max(0, (s2[i+1]-s2[i+1-k])/k-((s1[i+1]-s1[i+1-k])/k)**2)**.5
    H7, H2, L2 = gulir(c, 750, 1), gulir(c, 250, 1), gulir(c, 250, 0); lk = {}
    def ok(i):
        if i < 255 or not v[i] or ad[i+1]-ad[i-59] < 45 or bk[i+1] != bk[i-249]: return False
        if m != "ID": return True
        q = i-i % 5
        if q not in lk: lk[q] = st.median(c[z]*v[z] for z in range(q-59, q+1)) >= 1e9
        return lk[q]
    A = []; dl = {.5: -1, .3: -1, .2: -1}
    for i in range(255, n):
        p = H7[i]
        for x in dl:
            if c[i] <= x*c[p] and dl[x] != p:
                dl[x] = p
                if min(c[p:i]) <= x*c[p] or not ok(i) or bk[i+1] != bk[p+1]: continue
                pk = c[p]; e = dict(x=x, t=T[i], n=n-1-i)
                for h in (250, 500, 750):
                    if i+h < n and bk[i+h+1] == bk[i+1]: w = c[i+1:i+h+1]; mx = max(w); e[h] = (mx >= pk, (mx-c[i])/(pk-c[i]) >= .5, min(w)/c[i]-1, mx/c[i]-1, c[i+h]/c[i]-1)
                if i+1000 < n and bk[i+1001] == bk[i+1]:
                    j = min(range(i, i+501), key=lambda z: c[z]); lo = c[j]; e["d"] = (lo/pk, j-i, *[g for h in (250, 500) for g in ((max(c[j:j+h+1])/lo-1), (max(c[j:j+h+1])-lo)/(pk-lo))])
                A.append(e)
    def dulu(i, naik, turun):
        a0 = c[i+1]
        for j in range(i+2, min(n, i+122)):
            z = c[j]/a0
            if z >= naik: return 1
            if z <= turun: return -1
        return 0
    B = []; akh = {}; ba = bd = 0; dc = -999
    for i in range(255, n-122):
        m50 = ma(i, 50); atas = c[i] > m50; ba0, bd0 = ba, bd; ba, bd = (ba+1, 0) if atas else (0, bd+1); umL = i-L2[i]
        if umL == 60: dc = i
        dasar = c[i] <= .5*c[H7[i]]; puncak = c[i] >= 2*c[L2[i]]
        if not (dasar or puncak): continue
        if not ok(i) or bk[i+122] != bk[i+1]: continue
        r = c[i]/c[i-1]-1; vr = v[i]/((V[i]-V[i-50])/50 or 1e18); m20 = ma(i, 20); k0 = ma(i-1, 20)-ma(i-1, 50); g = []
        if dasar:
            if i % 5 == 0: g.append("D0")
            g += [q for q, y in zip(DS, (rs[i] < 30, atas and bd0 >= 60, umL == 60, vr >= 3 and r >= .03, m20 > m50 and k0 <= 0, 0 < sd(i, 20) <= .6*sd(i, 120), c[i] <= .8*c[i-10], i-dc <= 60 and c[i] > ma(i, 200))) if y]
        if puncak:
            if i % 5 == 0: g.append("P0")
            g += [q for q, y in zip(PS, (rs[i] > 80, not atas and ba0 >= 60, c[i] <= .8*c[H2[i]] and c[i-1] > .8*c[H2[i-1]], vr >= 3 and r <= -.03, c[i] >= 1.5*c[i-20], i-H2[i] == 40, c[i] >= 2*ma(i, 200), m20 < m50 and k0 >= 0)) if y]
        g = [q for q in g if q[1] == "0" or i-akh.get(q, -99) > 20]
        if g:
            y = {"D": dulu(i, 1.3, .9), "P": -dulu(i, 1.1, .7)}; h = min(3, c[i+121]/c[i+1]-1)
            for q in g: akh[q] = i; B.append((q, T[i][:7], y[q[0]], h))
    return m, a[1], A, B
def pulih(nm, A):
    q = lambda v, p: sorted(v)[min(len(v)-1, int(p*len(v)))]
    for x in (.5, .3, .2):
        E = [e for e in A if e["x"] == x]; s = f"{nm} jatuh {100-100*x:.0f}% n {len(E)}"
        for h in (250, 500, 750):
            w = [e[h] for e in E if h in e]
            if len(w) > 15: s += f"\n   {h} hr (n {len(w)}): kembali ke puncak {100*f(z[0] for z in w):.0f}%, separuh jarak {100*f(z[1] for z in w):.0f}%, sempat turun lagi tengah {100*st.median(z[2] for z in w):+.0f}% (25% terburuk {100*q([z[2] for z in w], .25):+.0f}), naik tertinggi tengah {100*st.median(z[3] for z in w):+.0f}%, akhir tengah {100*st.median(z[4] for z in w):+.0f}% untung {100*f(z[4] > 0 for z in w):.0f}%"
        w = [e["d"] for e in E if "d" in e]
        if len(w) > 15: s += f"\n   DASAR SEBENARNYA (n {len(w)}): di {100*st.median(z[0] for z in w):.0f}% dari puncak, {st.median(z[1] for z in w):.0f} hari kemudian; naik tertinggi 250 hr 25/50/75% = {100*q([z[2] for z in w], .25):+.0f}/{100*st.median(z[2] for z in w):+.0f}/{100*q([z[2] for z in w], .75):+.0f}%, kerugian pulih tengah {100*st.median(z[3] for z in w):.0f}%; 500 hr {100*q([z[4] for z in w], .25):+.0f}/{100*st.median(z[4] for z in w):+.0f}/{100*q([z[4] for z in w], .75):+.0f}%, pulih tengah {100*st.median(z[5] for z in w):.0f}%, pulih penuh {100*f(z[5] >= 1 for z in w):.0f}%"
        print(s)
def tanda(nm, G, ms):
    for K0, KK in (("D0", DS), ("P0", PS)):
        W = {m: defaultdict(list) for m in ms}; [W[m][x[1]].append(x) for m in ms for x in G[m] if x[0] == K0]; al = [x for m in ms for x in G[m] if x[0] == K0]
        if not al: continue
        print(f"{nm} semua calon {'DASAR' if K0 == 'D0' else 'PUNCAK'}: berhasil {100*f(x[2] == 1 for x in al):.0f}% gagal dulu {100*f(x[2] == -1 for x in al):.0f}% n {len(al)} | 120 hari tengah {100*st.median(x[3] for x in al):+.1f}%")
        for k in KK:
            Z = defaultdict(list); Y = defaultdict(list); pr = defaultdict(list); X = []
            for m in ms:
                R = defaultdict(list); [R[x[1]].append(x) for x in G[m] if x[0] == k]
                for t, w in R.items():
                    if len(W[m][t]) < 5: continue
                    z = 100*(f(x[2] == 1 for x in w)-f(x[2] == 1 for x in W[m][t])); Z[t].append(z); pr[m].append(z); Y[t].append(100*(f(x[3] for x in w)-f(x[3] for x in W[m][t]))); X += w
            if len(Z) < 12: print("  ", k, "sedikit", len(X)); continue
            d = [f(z) for z in Z.values()]; y = [f(z) for z in Y.values()]; g = lambda a, b: f([f(z) for t, z in Z.items() if a <= t < b] or [0])
            print(f"   {k} berhasil {100*f(x[2] == 1 for x in X):.0f}% gagal dulu {100*f(x[2] == -1 for x in X):.0f}% | beda {f(d):+.1f} poin t {tt(d)/2:+.1f} | masa {g('0', '2016'):+.0f} {g('2016', '2021'):+.0f} {g('2021', '9'):+.0f} | bursa+ {sum(f(z) > 0 for z in pr.values())}/{len(pr)} | hasil 120 hr beda {f(y):+.1f}% t {tt(y)/2:+.1f} | n {len(X)}")
if __name__ == "__main__":
    md, *a = sys.argv[1:]
    if md == "luar": L = [(md, os.path.basename(p)[2:-5], x, "") for x in a for p in glob.glob(os.path.join(x, "s_*.json")) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": L = [(md, k, a[0], a[1]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in p})]
    else: L = [(md, os.path.basename(p)[:-4], a[0], "") for p in glob.glob(os.path.join(a[0], "*.csv"))]
    A = []; G = defaultdict(list)
    with Pool(3) as p:
        for m, k, x, y in p.imap_unordered(saham, L, 8): A += x; G[m] += y
    pulih(md, A); tanda(md, G, sorted(G))

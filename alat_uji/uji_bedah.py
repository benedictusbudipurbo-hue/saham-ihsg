# PROTOKOL_bedah.txt. python uji_bedah.py ambil <cache> <lama> <jkse_lama> <bei> <keluaran.json>   lalu   python uji_bedah.py <keluaran.json>
import glob, json, math, os, random, statistics as st, sys
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_irisan import bar_bei
GS = (0, 5, 10, 15)
def kerja(a):
    k, src, T, S = a
    b = [(x["t"], x["c"], x["v"], x["nl"]) for x in bar_bei(src)] if isinstance(src, str) else [(x[0], x[1], x[2], x[1]*x[2]) for x in src]; m = len(b)
    if m < 270: return None
    c = [1.0]; rt = [0.0]
    for x, y in zip(b, b[1:]): r = y[1]/x[1]; r = r if .6 < r < 1.6 else 1; c.append(c[-1]*r); rt.append(r-1)
    pt = {T[i] for i in S}; hs = sorted({T[i+1] for i in S if i+1 < len(T)}); dq = deque(); F = {}; nl = [x[3] for x in b]
    for q in range(m):
        while dq and c[dq[-1]] <= c[q]: dq.pop()
        dq.append(q)
        if dq[0] <= q-250: dq.popleft()
        t = b[q][0]
        if t in pt and q >= 250 and b[q][2]:
            u = st.median(nl[q-59:q+1])
            if u >= 1e9: F[t] = (c[q]/c[dq[0]], st.pstdev(rt[q-59:q+1]), u)
    if not F: return None
    P = {}; q = 0; l = None
    for t in hs:
        while q < m and b[q][0] <= t: l = c[q]; q += 1
        if l: P[t] = l
    return k, F, P
if __name__ == "__main__":
    if sys.argv[1] == "ambil":
        C, FL, J, FB, OUT = sys.argv[2:7]; W = timezone(timedelta(hours=7)); z = json.load(open(J))["chart"]["result"][0]
        T = {datetime.fromtimestamp(t, W).strftime("%Y-%m-%d") for t, x in zip(z["timestamp"], z["indicators"]["quote"][0]["close"]) if x}; T = {t for t in T if t > "1998-07"}; ma = max(T); T |= {x["t"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c") and x["t"] > ma}; T = sorted(T); B = []; n = len(T)
        LM = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(FL, "*.json"))}; BR = {os.path.basename(p)[:-10]: p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}
        for k in sorted(set(LM) | set(BR)):
            y = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(BR[k])) if x.get("c")] if k in BR else []; l = [(x[0], x[4], x[5] or 0) for x in json.load(open(LM[k]))["b"] if x[4]] if k in LM else []; l = [x for x in l if not y or x[0] < y[0][0]]
            if l and (not y or .4 < y[0][1]/l[-1][1] < 2.5): B.append((k, l+y))
            else: B += [(k+e, x) for e, x in (("_lama", l), ("", y)) if x]
        M = {s: [i for i in range(270, n-2) if T[i-s][:7] != T[i-s-1][:7] and T[i] >= "2004"] for s in GS}; S = sorted({i for L in M.values() for i in L}); D = {}
        with Pool(3) as pl:
            for nm, X in (("Y", B), ("BEI", [(os.path.basename(p)[:-4], p) for p in sorted(glob.glob(os.path.join(FB, "*.csv")))])):
                R = [x for x in pl.imap_unordered(kerja, [(k, b, T, S) for k, b in X], chunksize=12) if x]; R.sort(key=lambda x: x[0]); D[nm] = []
                for s in GS:
                    G = []
                    for i, j in zip(M[s], M[s][1:]):
                        if nm == "BEI" and T[i] < "2021-02-20": continue
                        q = [(k, *F[T[i]], P[T[j+1]]/P[T[i+1]]-1) for k, F, P in R if T[i] in F and T[i+1] in P]
                        if len(q) >= 20: G.append((T[i], q))
                    D[nm].append(G)
        json.dump(D, open(OUT, "w")); print({k: [len(x) for x in v] for k, v in D.items()}); sys.exit()
    D = json.load(open(sys.argv[1])); rd = random.Random(33); f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5
    MS = [("2004-11", "Y", "2004", "2012"), ("2012-18", "Y", "2012", "2019"), ("2019-26", "Y", "2019", "2100"), ("BEI 21-26", "BEI", "2021", "2100")]; top = lambda q: sorted(q, key=lambda x: (-x[1], x[0]))[:max(3, len(q)//5)]
    for nm, dt, a, b in MS:
        G = [[(t, q) for t, q in g if a <= t < b] for g in D[dt]]; print("==", nm, "bulan", len(G[0]), "saham/bulan", round(f(len(q) for _, q in G[0])))
        naik = defaultdict(float)
        for g in G:
            for t, q in g:
                for x in q: naik[x[0]] += math.log(1+x[4])/4
        U = sorted(naik, key=lambda k: -naik[k])
        for bn in (0, 5, 10, 20):
            bg = set(U[:bn]); e = []; tv = []; ac = [0.0]*300; nb = 0
            for g in G:
                d = []
                for t, q in g:
                    q = [x for x in q if x[0] not in bg]; m = f(x[4] for x in q); L = top(q); d.append(f(x[4] for x in L)-m); r = [x[4]-m for x in q]; nb += 1
                    if bn in (0, 20):
                        for z in range(300): ac[z] += sum(rd.sample(r, len(L)))/len(L)
                e += d; tv.append(tt(d))
            print(f"  UA buang {bn:2d} saham paling naik: unggul {100*f(e):+.2f}%/bulan t {f(tv):+.1f}" + (f" | di atas acak {100*f(f(e) > x/nb for x in ac):.0f}%" if bn in (0, 20) else "") + (f" | dibuang: {' '.join(U[:20])}" if bn == 20 else ""))
        sb = defaultdict(float); IN, OT = [], []; ct = []; um = defaultdict(list); kl = defaultdict(list)
        for g in G:
            usia = {}
            for t, q in g:
                m = f(x[4] for x in q); L = top(q); S = {x[0] for x in L}; md = f(max(-.2, min(.3, x[4])) for x in q); ct.append(f(max(-.2, min(.3, x[4])) for x in L)-md); usia = {k: usia.get(k, 0)+1 for k in S}
                for x in q:
                    (IN if x[0] in S else OT).append((x[4], x[4]-m))
                    if x[0] in S: sb[x[0]] += (x[4]-m)/len(L); u = usia[x[0]]; um["1" if u == 1 else "2-3" if u < 4 else "4+"].append(x[4]-m)
                for j, jn in ((2, "gejolak"), (3, "nilai")):
                    o = sorted(q, key=lambda x: x[j]); n = len(o)
                    for z, lb in enumerate(("rendah", "tengah", "tinggi")):
                        w = o[n*z//3:n*(z+1)//3]; kl[jn, lb].append(f(x[4] for x in top(w))-f(x[4] for x in w))
        tot = sum(sb.values()); s = sorted(sb.values(), reverse=True); c = 0; h = 0
        while c < tot/2: c += s[h]; h += 1
        print(f"  UA separuh keunggulan dari {h} saham dari {len(s)} yang pernah masuk; menyumbang positif {100*f(x > 0 for x in s):.0f}% | 8 terbesar:", " ".join(f"{k} {100*v/tot:.0f}%" for k, v in sorted(sb.items(), key=lambda x: -x[1])[:8]))
        w = lambda V, c: 100*f(c(x[0]) for x in V)
        print(f"  UB naik>=30%: daftar {w(IN, lambda r: r >= .3):.1f}% luar {w(OT, lambda r: r >= .3):.1f}% | turun>=20%: daftar {w(IN, lambda r: r <= -.2):.1f}% luar {w(OT, lambda r: r <= -.2):.1f}% | dibatasi {100*f(ct):+.2f}% | di atas rata-rata {100*f(x[1] > 0 for x in IN):.0f}% (luar {100*f(x[1] > 0 for x in OT):.0f}%) tengah {100*st.median(x[1] for x in IN):+.1f}% (luar {100*st.median(x[1] for x in OT):+.1f}%)")
        print("  UC umur:", " | ".join(f"bulan {k} {100*f(um[k]):+.2f}% n={len(um[k])}" for k in ("1", "2-3", "4+"))); print("  UD", " | ".join(f"{a} {b} {100*f(v):+.2f}%" for (a, b), v in kl.items()))

# PROTOKOL_jumlah.txt. python uji_jumlah.py <cache> <jkse_lama.json> yahoo|lama|ihsg <folder harga>
import bisect, glob, json, math, os, random, statistics as st, sys
from datetime import datetime, timedelta, timezone
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
import skor_baru as SB
from uji_portofolio import tegang as TG
from uji_irisan import satu
BS = .003; GS = (0, 5, 10, 15)
def tegang(c, p=.8, d=.15):
    n = len(c); ps = [0.0, 0.0]; [ps.append(ps[-1]+math.log(c[i]/c[i-1])**2) for i in range(1, n)]; g = [None]*20+[math.sqrt(max(0, ps[i+1]-ps[i-19])/20) for i in range(20, n)]; z = [None]*n; L = []
    for i in range(20, n):
        if i >= 270: z[i] = g[i] >= (L[int(p*len(L))] if p < 1 else 9) or c[i]/max(c[i-249:i+1])-1 <= -d
        bisect.insort(L, g[i])
        if len(L) > 750: L.pop(bisect.bisect_left(L, g[i-750]))
    return z
def dd(v):
    pk = 1; o = 0
    for x in v: pk = max(pk, x); o = min(o, x/pk-1)
    return 100*o
if __name__ == "__main__":
    C, J, md, FL = sys.argv[1:5]; W = timezone(timedelta(hours=7)); q = json.load(open(J))["chart"]["result"][0]
    D = {datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"): x for t, x in zip(q["timestamp"], q["indicators"]["quote"][0]["close"]) if x}
    if md == "lama": D = {t: x for t, x in D.items() if "1998-07" < t < "2012"}
    elif md == "ihsg": D = {t: x for t, x in D.items() if t < "2004"}
    else: D = {x["t"]: x["c"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")}
    T = sorted(D); ci = [D[t] for t in T]; n = len(T); z = tegang(ci); assert z == TG(ci); rd = random.Random(22); aw = {"lama": "2004-11", "yahoo": "2018-12-28", "ihsg": "1991"}[md]
    M = {s: [i for i in range(270, n-2) if T[i-s][:7] != T[i-s-1][:7] and T[i] >= aw] for s in GS}; I = {s: [ci[b+1]/ci[a+1] for a, b in zip(M[s], M[s][1:])] for s in GS}; pr = lambda v: math.prod(v)
    if md == "ihsg":
        def nil(s, tun):
            v = []; dalam = False
            for r, t_ in zip(I[s], tun): v.append((r if not t_ else 1)*(1-BS if t_ == dalam else 1)); dalam = not t_
            return v
        hs = {s: nil(s, [z[i] for i in M[s][:-1]]) for s in GS}; g = st.fmean(math.log(pr(v)) for v in hs.values()); ac = []
        for _ in range(2000):
            u = []
            for s in GS: t_ = [bool(z[i]) for i in M[s][:-1]]; rd.shuffle(t_); u.append(math.log(pr(nil(s, t_))))
            ac.append(st.fmean(u))
        kum = lambda v: [pr(v[:i+1]) for i in range(len(v))]
        print("MC IHSG", T[M[0][0]], T[M[0][-1]], "bulan", len(I[0]), "tegang", [sum(bool(z[i]) for i in M[s]) for s in GS]); print("  dipegang", [f"{100*(pr(I[s])-1):+.0f} (dd {dd(kum(I[s])):.0f})" for s in GS]); print("  hanya tidak tegang", [f"{100*(pr(hs[s])-1):+.0f} (dd {dd(kum(hs[s])):.0f})" for s in GS], f"mengalahkan {100*sum(x < g for x in ac)/2000:.0f}% acak (acak tengah {100*(math.exp(st.median(ac))-1):+.0f})")
        for a, b in (("1991", "1997-07"), ("1997-07", "2000"), ("2000", "2004")):
            print("  ", a, b, [f"{100*(pr(r for i, r in zip(M[s], I[s]) if a <= T[i] < b)-1):+.0f} / {100*(pr(r for i, r in zip(M[s], hs[s]) if a <= T[i] < b)-1):+.0f}" for s in GS], "(dipegang / aturan)")
        sys.exit()
    semua = sorted({T[i] for L in M.values() for i in L}); pp = [p for p in sorted(glob.glob(os.path.join(FL, "*.json" if md == "lama" else "*_15th.json"))) if "IHSG" not in p]
    with Pool(3) as pl: R = sorted((x for x in pl.imap_unordered(satu, [(p, T, semua, md) for p in pp], chunksize=15) if x), key=lambda x: x[0])
    w = list(json.load(open(os.path.join(A, "..", "bobot_biasa.json")))["20"].values()); PR = {x[0]: x[2] for x in R}; U = {}
    for t in semua:
        q = [(x[0], x[1][t]) for x in R if t in x[1]]
        if len(q) < (25 if md == "lama" else 50): continue
        rk = list(zip(*[SB.rank([f[j] for _, f in q]) for j in range(13)])); s = [sum(a*b for a, b in zip(w, r)) for r in rk]; U[t] = [q[i][0] for i in sorted(range(len(q)), key=lambda i: -s[i])]
    K = {}      # K[s] = [(tegang, atas, semua, {k: imbal bulan}, imbal ihsg, i)]
    for s in GS: K[s] = [(i, U.get(T[i]), {k: PR[k][b+1]/PR[k][i+1] for k in U.get(T[i], ()) if PR[k][i+1]}, r) for i, b, r in zip(M[s], M[s][1:], I[s])]
    lewat = {s: sum(x[1] is None for x in K[s]) for s in GS}; print(md, "saham", len(R), T[M[0][0]], T[M[0][-1]], "bulan", {s: len(K[s]) for s in GS}, "tanpa sinyal", lewat)
    def penuh(s, tun):
        """P4 bulanan, sama rata"""
        v = []; pg = set()
        for (i, L, r, _), t_ in zip(K[s], tun):
            q = set() if t_ or not L else {k for k in L[:len(L)//5] if k in r}; g = st.fmean(r[k] for k in q) if q else 1
            pt = len(q-pg)/len(q) if q and pg else 1 if q or pg else 0; v.append(g*(1-pt*BS*(2 if q and pg else 1))); pg = q
        return v
    ih = st.fmean(math.log(pr(I[s])) for s in GS); L_ = lambda zz: [penuh(s, [bool(zz[i]) for i, *_ in K[s]]) for s in GS]; e = lambda V: 100*(st.fmean(pr(v) for v in V)-1); kum = lambda v: [pr(v[:i+1]) for i in range(len(v))]
    print(f"IHSG {100*(st.fmean(pr(I[s]) for s in GS)-1):+.0f}% dd {st.fmean(dd(kum(I[s])) for s in GS):.0f}")
    print("MB", " | ".join(f"g{int(100*p) if p < 1 else '-'} j{int(100*d) if d < 1 else '-'}: {e(V):+.0f} (dd {st.fmean(dd(kum(v)) for v in V):.0f}, tegang {100*st.fmean(bool(zz[i]) for i, *_ in K[0]):.0f}%, menang {sum(pr(v) > pr(I[s]) for s, v in zip(GS, V))}/4)" for p, d in [(p, d) for p in (.7, .8, .9) for d in (.1, .15, .2)]+[(.8, 1), (1, .15)] for zz in [tegang(ci, p, d)] for V in [L_(zz)]))
    if os.environ.get("MD"):
        MS = (("2004-07", "2004", "2008"), ("2008-11", "2008", "2012")) if md == "lama" else (("2019-21", "2018", "2022"), ("2022-23", "2022", "2024"), ("2024-26", "2024", "2027"))
        for nm, V in (("skor tanpa keluar", L_([False]*n)), ("skor, tunai saat tegang", L_(z)), ("IHSG", [I[s] for s in GS])): print(f"MD {nm}: {e(V):+.0f} tiap geser", [f"{100*(pr(v)-1):+.0f} (dd {dd(kum(v)):.0f})" for v in V], "|", " ".join(f"{lb} {100*(st.fmean(pr(r for (i, *_), r in zip(K[s], v) if a <= T[i] < b) for s, v in zip(GS, V))-1):+.0f}" for lb, a, b in MS))
        sys.exit()
    b0 = st.fmean(math.log(pr(v)) for v in L_(z)); ac = []
    for _ in range(500):
        u = []
        for s in GS: t_ = [bool(z[i]) for i, *_ in K[s]]; rd.shuffle(t_); u.append(math.log(pr(penuh(s, t_))))
        ac.append(st.fmean(u))
    print(f"MB waktu keluar: aturan {100*(math.exp(b0)-1):+.0f}% (geometrik), acak tengah {100*(math.exp(st.median(ac))-1):+.0f}, mengalahkan {100*sum(x < b0 for x in ac)/500:.0f}% | tanpa keluar {e(L_([False]*n)):+.0f}")
    for nm in ("skor teratas", "acak likuid"):
        for N in (1, 3, 5, 10, 20):
            tot = []; m12 = []; bl = []
            for o in range(1000):
                s = GS[o % 4]; pg = []; v = []
                for i, L, r, _ in K[s]:
                    if z[i] or not L: q = []
                    else: km = [k for k in (L[:len(L)//5] if nm[0] == "s" else L) if k in r]; sk = set(km); q = [k for k in pg if k in sk]; ss = [k for k in km if k not in q]; q += rd.sample(ss, min(N-len(q), len(ss)))
                    g = st.fmean(r[k] for k in q) if q else 1; bw = len(set(q)-set(pg))/len(q) if q else 0; jl = len(set(pg)-set(q))/len(pg) if pg else 0; v.append(g*(1-BS*(bw+jl))); pg = q
                tot.append((pr(v), pr(v) > pr(I[s]))); m12.append(st.fmean(pr(v[a:a+12]) > pr(I[s][a:a+12]) for a in range(0, len(v)-11)))
            x = sorted(a for a, _ in tot); print(f"MA {nm} N{N:2d}: seluruh masa kalahkan IHSG {100*st.fmean(b for _, b in tot):.0f}% | 12 bulan {100*st.fmean(m12):.0f}% | rugi {100*st.fmean(a < 1 for a in x):.0f}% | 10% terburuk {100*(x[100]-1):+.0f} tengah {100*(x[500]-1):+.0f} 10% terbaik {100*(x[900]-1):+.0f}")

# PROTOKOL_puncak.txt. python uji_puncak.py <cache> <jkse_lama.json> lama|2013|2019 <folder harga> [keluaran bulanan json]
import csv, glob, json, math, os, random, statistics as st, sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_portofolio import tegang
from uji_irisan import satu
from uji_jumlah import dd
GS = (0, 5, 10, 15); pr = math.prod; BS = float(os.environ.get("BIAYA", .003))
if __name__ == "__main__":
    C, J, ms, FL = sys.argv[1:5]; md = "lama" if ms == "lama" else "yahoo"; W = timezone(timedelta(hours=7)); q = json.load(open(J))["chart"]["result"][0]
    D = {datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"): x for t, x in zip(q["timestamp"], q["indicators"]["quote"][0]["close"]) if x}
    D = {t: x for t, x in D.items() if "1998-07" < t < "2012"} if md == "lama" else {x["t"]: x["c"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")}
    T = sorted(D); ci = [D[t] for t in T]; n = len(T); z = tegang(ci); rd = random.Random(24); aw, ak = {"lama": ("2004-11", "2100"), "2013": ("2013-02", "2019-01-04"), "2019": ("2018-12-28", "2100")}[ms]
    M = {s: [i for i in range(270, n-2) if T[i-s][:7] != T[i-s-1][:7] and aw <= T[i] < ak] for s in GS}; semua = sorted({T[i] for L in M.values() for i in L}); ix = {t: i for i, t in enumerate(T)}
    pp = [p for p in sorted(glob.glob(os.path.join(FL, "*.json" if md == "lama" else "*_15th.json"))) if "IHSG" not in p]
    with Pool(2) as pl: R = sorted((x for x in pl.imap_unordered(satu, [(p, T, semua, md) for p in pp], chunksize=15) if x), key=lambda x: x[0])
    PR = {x[0]: x[2] for x in R}; SK = {r["kode"] if "kode" in r else list(r.values())[0]: r.get("sektor", "") for r in csv.DictReader(open(os.path.join(A, "..", "daftar_emiten.csv"), encoding="utf-8-sig"))}; F = {}
    for t in semua:
        q = {x[0]: x[1][t] for x in R if t in x[1]}
        if len(q) >= (25 if md == "lama" else 50): F[t] = q
    def urut(t, L):
        i = ix[t]; o = {}
        for k in F[t]:
            v = [x for x in PR[k][max(0, i-L+1):i+1] if x]; o[k] = F[t][k][5] if L == 250 else v[-1]/max(v)
        return sorted(o, key=lambda k: (-o[k], k))
    U = {L: {t: urut(t, L) for t in F} for L in (120, 250, 500)}
    ST = {s: [(i, b, {k: PR[k][b+1]/PR[k][i+1] for k in F.get(T[i], ()) if PR[k][i+1]}) for i, b in zip(M[s], M[s][1:])] for s in GS}; I = {s: [ci[b+1]/ci[i+1] for i, b, _ in ST[s]] for s in GS}
    def imb(k, i, b): return PR[k][b+1]/PR[k][i+1] if PR[k][i+1] else 1
    def jalan(s, P, m=1):
        """P[t] -> daftar; dipegang m bulan, rata-rata m fase; bobot dibiarkan berjalan di antara penyusunan"""
        TOT = []
        for fs in range(m):
            pos = {}; v = []
            for a, (i, b, _) in enumerate(ST[s]):
                t = T[i]; bi = 0
                if (a % m == fs or a == 0) and t in P:
                    q = [k for k in P[t] if PR[k][i+1]]; tj = {k: 1/len(q) for k in q}; bi = BS*sum(abs(tj.get(k, 0)-pos.get(k, 0)) for k in set(tj) | set(pos)); pos = tj
                if not pos: v.append(1); continue
                pos = {k: u*imb(k, i, b) for k, u in pos.items()}; g = sum(pos.values()); v.append(g*(1-bi)); pos = {k: u/g for k, u in pos.items()}
            TOT.append(v)
        if m == 1: return TOT[0]
        kum = [[pr(v[:a+1]) for a in range(len(v))] for v in TOT]; g = [st.fmean(x) for x in zip(*kum)]; return [g[0]]+[y/x for x, y in zip(g, g[1:])]
    kum = lambda v: [pr(v[:i+1]) for i in range(len(v))]; rt = lambda V: 100*(st.fmean(pr(v) for v in V)-1); lg = lambda V: st.fmean(math.log(pr(v)) for v in V); IH = [I[s] for s in GS]; SM = [jalan(s, {t: list(F[t]) for t in F}) for s in GS]
    print("==", ms, "saham", len(R), T[M[0][0]], T[M[0][-1]], "bulan", len(I[0]), f"IHSG {rt(IH):+.0f} likuid {rt(SM):+.0f}"); mi = ml = 0; HO = {}
    for L in (120, 250, 500):
        for p in (.1, .2, .3):
            for m in (1, 3, 6): V = [jalan(s, {t: x[:max(3, int(len(x)*p))] for t, x in U[L].items()}, m) for s in GS]; HO[f"{L}/{int(100*p)}/{m}"] = (rt(V), rt(V) > rt(IH), rt(V) > rt(SM)); mi += rt(V) > rt(IH); ml += rt(V) > rt(SM)
    print(f"OA mengalahkan IHSG {mi}/27, likuid {ml}/27 |", " ".join(f"{k}:{v[0]:+.0f}{'' if v[1] else '(!I)'}{'' if v[2] else '(!L)'}" for k, v in HO.items()))
    PT = {t: x[:len(x)//5] for t, x in U[250].items()}; V = [jalan(s, PT) for s in GS]; ac = {"gejolak setara": [], "sektor setara": []}; dk = {}
    for t, x in PT.items():
        vo = sorted(F[t], key=lambda k: F[t][k][6]); ps = {k: i for i, k in enumerate(vo)}; sek = defaultdict(list); [sek[SK.get(k, "?")].append(k) for k in F[t]]
        dk[t] = [(sorted((y for y in vo[max(0, ps[k]-10):ps[k]+11] if y != k), key=lambda y: abs(ps[y]-ps[k]))[:10], sek[SK.get(k, "?")]) for k in x]
    for u, nm in enumerate(ac):
        for _ in range(200):
            s = GS[_ % 4]; ac[nm].append(math.log(pr(jalan(s, {t: list({rd.choice(d[u]) for d in x}) for t, x in dk.items()})))-math.log(pr(V[_ % 4])))
        print(f"OB {nm}: acak tengah {100*(math.exp(st.median(ac[nm])+lg(V))-1):+.0f}, aturan {100*(math.exp(lg(V))-1):+.0f} mengalahkan {100*sum(x < 0 for x in ac[nm])/200:.0f}%")
    bl = lambda v, u: [math.log(a/b) for a, b in zip(v, u)]; tt = lambda d: st.fmean(d)/st.stdev(d)*len(d)**.5 if len(d) > 3 else 0; SEL = {}
    for nm, X in (("likuid", SM), ("IHSG", IH)):
        d = [bl(v, x) for v, x in zip(V, X)]; tg = [[bool(z[i]) for i, *_ in ST[s]] for s in GS]; SEL[nm] = d
        print(f"OC lawan {nm}: t", [f"{tt(x):+.1f}" for x in d], f"rata {100*st.fmean(x for y in d for x in y):+.2f}%/bulan, menang {100*st.fmean(x > 0 for y in d for x in y):.0f}% | biasa {100*st.fmean(x for y, g in zip(d, tg) for x, h in zip(y, g) if not h):+.2f} t {st.fmean(tt([x for x, h in zip(y, g) if not h]) for y, g in zip(d, tg)):+.1f} | tegang {100*st.fmean(x for y, g in zip(d, tg) for x, h in zip(y, g) if h):+.2f} t {st.fmean(tt([x for x, h in zip(y, g) if h]) for y, g in zip(d, tg)):+.1f}")
    print("   terdalam", f"{st.fmean(dd(kum(v)) for v in V):.0f} IHSG {st.fmean(dd(kum(v)) for v in IH):.0f} likuid {st.fmean(dd(kum(v)) for v in SM):.0f}")
    if len(sys.argv) > 5: json.dump(SEL, open(sys.argv[5], "w"))
    for N in (1, 3, 5, 10, 20):
        tot = []; m12 = []
        for o in range(500):
            s = GS[o % 4]; pg = []; v = []
            for i, b, r in ST[s]:
                km = [k for k in PT.get(T[i], ()) if k in r]; sk = set(km); q = [k for k in pg if k in sk]; ss = [k for k in km if k not in q]; q += rd.sample(ss, min(N-len(q), len(ss))); g = st.fmean(r[k] for k in q) if q else 1
                v.append(g*(1-BS*((len(set(q)-set(pg))/len(q) if q else 0)+(len(set(pg)-set(q))/len(pg) if pg else 0)))); pg = q
            tot.append((pr(v), pr(v) > pr(I[s]))); m12.append(st.fmean(pr(v[a:a+12]) > pr(I[s][a:a+12]) for a in range(0, len(v)-11, 3)))
        x = sorted(a for a, _ in tot); print(f"OD N{N:2d}: kalahkan IHSG {100*st.fmean(b for _, b in tot):.0f}% | 12 bulan {100*st.fmean(m12):.0f}% | rugi {100*st.fmean(a < 1 for a in x):.0f}% | 10% terburuk {100*(x[50]-1):+.0f} tengah {100*(x[250]-1):+.0f}")

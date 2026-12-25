# PROTOKOL_nyangkut.txt; UNTUNG=1 -> PROTOKOL_untung50.txt (sudah untung 50%; kolom 'balik modal' = untung habis). python uji_nyangkut.py luar <negara4> <keluar> | nilai <luar.json> | indosiap <cache/tgl> <lama> <bei> <keluar> | indo <keluar> [tanda:arah ...]
import glob, json, math, os, statistics as st, sys
from collections import defaultdict
from itertools import accumulate
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_keluar3 import siap
f = st.fmean; HZ = (20, 60, 120, 250); NM = ["gejolak", "bersamaPasar", "jarakMA200", "lama", "ramai", "naikSebelum", "transaksi"]
UN = bool(os.environ.get('UNTUNG'))
tt = lambda d: f(d)/st.stdev(d)*len(d)**.5
def kerja(a):
    nm, X, T, aw, mn = a; ti = {t: i for i, t in enumerate(T)}; n = len(T); E = []; B = defaultdict(lambda: [0.0, 0]); MS = [0.0]*n; MC = [0]*n
    for k, src in X:
        z = siap(src, ti, n)
        if not z: continue
        b, L, P, Tb, ad, nl = z; r = [0.0]+[y-x for x, y in zip(L, L[1:])]; q1, q2, qn, qp = ([0.0]+list(accumulate(v)) for v in (r, [x*x for x in r], nl, [math.exp(x) for x in L])); ix = {t: i for i, t in enumerate(Tb)}
        for i in range(1, len(b)): MS[Tb[i]] += r[i]; MC[Tb[i]] += 1
        ik = {}
        for d in range(260, n-1, 10):
            i = ix.get(d)
            if i is None or i < 251 or not b[i][2] or ad[i+1]-ad[i-59] < 45: continue
            tr = st.median(nl[i-59:i+1])
            if mn and tr < mn: continue
            ik[d] = i
            for h in HZ:
                if d+h < n: c = B[d, h]; c[0] += P[d+h]/P[d]-1; c[1] += 1
        C = []
        for d in ik:
            if d % 20 or T[d] < aw: continue
            for e in range(d+1, min(d+251, n)):
                if (P[e] >= 1.5*P[d] if UN else P[e] <= .7*P[d]): C.append((e, -d)); break
        akhir = -99
        for e, d in sorted(C):
            d = -d; g = e+1+(-(e+1)) % 10
            if e-akhir < 60 or g+120 >= n: continue
            j = ix.get(g)
            if j is None: j = max((ix[x] for x in range(g, g-10, -1) if x in ix), default=None)
            if j is None or ad[j+1]-ad[j-59] < 30: continue
            akhir = e; v = qn[j+1]-qn[j-249]; i = ik[d]; pb = P[d]
            E.append([k, d, g, [P[g+h]/P[g]-1 if g+h < n else None for h in HZ], [int(min(P[g:g+w+1]) <= pb if UN else max(P[g:g+w+1]) >= pb) if g+w < n else None for w in (250, 500)], [math.sqrt(max((q2[j+1]-q2[j-249])/250-((q1[j+1]-q1[j-249])/250)**2, 0)), 0.0, math.exp(L[j])/((qp[j+1]-qp[j-199])/200)-1, g-d, (qn[j+1]-qn[j-19])/20/(v/250) if v else 0, L[i]-L[i-250], st.median(nl[j-59:j+1])], P[g]/pb-1])
    return nm, T, E, {f"{d},{h}": v for (d, h), v in B.items()}, MS, MC
def kumpul(R):
    T = R[0][1]; B = defaultdict(lambda: [0.0, 0]); n = len(T); M = list(accumulate(sum(x[4][i] for x in R)/max(1, sum(x[5][i] for x in R)) for i in range(n))); o = []
    for x in R:
        for k, (s, c) in x[3].items(): B[k][0] += s; B[k][1] += c
    for x in R:
        for k, d, g, H, bm, c, ru in x[2]:
            if B[f"{g},120"][1] < 20: continue
            c[1] = M[g]-M[d]; o.append({"k": k, "t": T[g], "x": [None if h is None else h-B[f"{g},{w}"][0]/B[f"{g},{w}"][1] for h, w in zip(H, HZ)], "h": H, "bm": bm, "c": c, "ru": ru})
    return o
paruh = lambda t: t[:4]+("a" if t[5:7] <= "06" else "b")
def kel(E):
    Z = defaultdict(list); [Z[paruh(e["t"])].append(e) for e in E]; return Z
def utama(E, h=2, mn=5): return {t: f(e["x"][h] for e in v) for t, v in sorted(kel([e for e in E if e["x"][h] is not None]).items()) if len(v) >= mn}
def beda(E, j):
    o = {}
    for t, v in sorted(kel(E).items()):
        if len(v) >= 10: u = sorted(v, key=lambda e: (e["c"][j], e["k"])); m = len(u)//2; o[t] = f(e["x"][2] for e in u[-m:])-f(e["x"][2] for e in u[:m])
    return o
def rata(D):
    Z = defaultdict(list); [Z[t].append(x) for d in D for t, x in d.items()]; return {t: f(v) for t, v in sorted(Z.items())}
def luar(H, fn, sy):
    D = {nm: fn(E) for nm, E in H.items()}; d = rata(D.values()); t = tt(list(d.values())); m = f(d.values()); sg = 1 if m > 0 else -1; nb = sum(sg*f(x.values()) > 0 for x in D.values() if x); p1, p2 = f(x for k, x in d.items() if k < "2016"), f(x for k, x in d.items() if k >= "2016"); return m, t, nb, p1, p2, [100*f(x.values()) if x else 0 for x in D.values()], abs(t) >= sy and nb >= 5 and sg*p1 > 0 and sg*p2 > 0, sg
def gambaran(l, E):
    p = lambda v: 100*f(v); x = [e["x"][2] for e in E]; b = [[e["bm"][i] for e in E if e["bm"][i] is not None] for i in (0, 1)]
    print(f"  {l:20s} n {len(E):5d} rugi saat putus {p(e['ru'] for e in E):.0f}% | lawan rata-rata 20/60/120/250 hr", "/".join(f"{p([e['x'][i] for e in E if e['x'][i] is not None]):+.1f}" for i in range(4)), f"| tengah 120 {100*st.median(x):+.1f} menang {p(a > 0 for a in x):.0f}% | hasil sendiri 120 {p(e['h'][2] for e in E):+.1f} tengah {100*st.median(e['h'][2] for e in E):+.1f} | balik modal 250 hr {p(b[0]) if b[0] else 0:.0f}% 500 hr {p(b[1]) if b[1] else 0:.0f}%")
def potong(X, n): return [X[i::n] for i in range(n)]
if __name__ == "__main__":
    md = sys.argv[1]
    if md == "luar":
        from uji_luar import N4
        from uji_negara import semu
        D, OUT = sys.argv[2:4]; ada = set(os.listdir(D)); TG = []
        for nm, (_, sf, bt, L) in N4.items(): K = [k for k in dict.fromkeys(L.split()) if "s_"+k+sf+".json" in ada]; T = [t for t in sorted(semu(D, sf, " ".join(K))) if t[:7] <= bt]; TG += [(nm, x, T, "", 0) for x in potong([(k, os.path.join(D, "s_"+k+sf+".json")) for k in K], 3)]
        with Pool(3) as pl: R = pl.map(kerja, TG, chunksize=1)
        json.dump({nm: kumpul([r for r in R if r[0] == nm]) for nm in N4}, open(OUT, "w")); print("luar siap")
    elif md == "nilai":
        H = json.load(open(sys.argv[2])); [gambaran(nm, E) for nm, E in H.items()]
        for h, w in enumerate(HZ): m, t, nb, p1, p2, L, ok, _ = luar(H, lambda E: utama(E, h), 3); print(f"UTAMA {w} hari: {100*m:+.2f}% t {t:+.1f} searah {nb}/6 | {100*p1:+.1f} {100*p2:+.1f} |", " ".join(f"{x:+.1f}" for x in L), "LOLOS" if ok and w == 120 else "")
        LL = []
        for j, c in enumerate(NM):
            m, t, nb, p1, p2, L, ok, sg = luar(H, lambda E: beda(E, j), 2.7); print(f"{c:14s} atas-bawah {100*m:+.2f}% t {t:+.1f} searah {nb}/6 | {100*p1:+.1f} {100*p2:+.1f} |", " ".join(f"{x:+.1f}" for x in L), "LOLOS" if ok else ""); LL += [f"{c}:{sg}"] if ok else []
        print("lolos:", LL)
    elif md == "indosiap":
        C, FL, FB, OUT = sys.argv[2:6]; X = []; LM = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(FL, "*.json"))}; BR = {os.path.basename(p)[:-10]: p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}; cn = defaultdict(int)
        for k in sorted(set(LM) | set(BR)):
            y = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(BR[k])) if x.get("c")] if k in BR else []; l = [(x[0], x[4], x[5] or 0) for x in json.load(open(LM[k]))["b"] if x[4]] if k in LM else []; l = [x for x in l if not y or x[0] < y[0][0]]
            if l and (not y or .4 < y[0][1]/l[-1][1] < 2.5): X.append((k, l+y))
            else: X += [(k+e, x) for e, x in (("_lama", l), ("", y)) if x]
            for x in l+y: cn[x[0]] += x[2] > 0
        T = sorted(t for t, c in cn.items() if c >= 20 and t < "2026-12-24"); XB = [(os.path.basename(p)[:-4], p) for p in sorted(glob.glob(os.path.join(FB, "*.csv")))]
        with Pool(3) as pl: R = pl.map(kerja, [("Y", x, T, "2004", 1e9) for x in potong(X, 6)]+[("BEI", x, [t for t in T if t >= "2017"], "2021", 1e9) for x in potong(XB, 6)], chunksize=1)
        json.dump({nm: kumpul([r for r in R if r[0] == nm]) for nm in ("Y", "BEI")}, open(OUT, "w")); print("Indonesia siap (belum dinilai)")
    else:
        H = json.load(open(sys.argv[2])); MS = (("Y", "2004", "2012"), ("Y", "2012", "2019"), ("Y", "2019", "2100"), ("BEI", "2021", "2100")); [gambaran(f"{nm} {a}-{b}", [e for e in H[nm] if a <= e["t"] < b]) for nm, a, b in MS]; gambaran("Y semua", H["Y"])
        def nil(l, fn):
            D = {nm: fn(E) for nm, E in H.items()}; v = list(D["Y"].values()); print(f"{l}: {100*f(v):+.2f}% t {tt(v):+.2f} | masa", " ".join(f"{100*f(x for t, x in D[nm].items() if a <= t < b):+.1f}" for nm, a, b in MS), f"(BEI t {tt(list(D['BEI'].values())):+.1f})")
        for h, w in enumerate(HZ): nil(f"UTAMA {w} hari", lambda E: utama(E, h))
        for z in sys.argv[3:]: c, sg = z.split(":"); nil(z, lambda E: beda(E, NM.index(c)))

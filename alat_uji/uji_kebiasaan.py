# PROTOKOL_kebiasaan.txt. python uji_kebiasaan.py luar <negara4> <keluar> | indosiap <cache/tgl> <lama> <bei> <keluar> | nilai <luar.json> | indo <indo.json>
import glob, json, math, os, random, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_teman import muat
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5; ORG = 300; paruh = lambda t: t[:4]+("a" if t[5:7] <= "06" else "b")
def jalan(cara, ba, bb, GR, IK, HP, bs, pj, seed):
    """satu orang; HP[g] = {kode: harga pada hari pelaksanaan g}; -> imbal per langkah, jumlah jual"""
    rd = random.Random(seed); S = {}; o = []; nj = 0; v0 = 1.0; KS = 1.0
    for g in range(len(GR)):
        p, q = HP[g]
        if S:
            v = sum(x[0]*q[k] for k, x in S.items())+KS; o.append(v/v0-1); v0 = v
        J = [k for k, x in S.items() if (cara in "AC" and p[k] >= x[1]*(1+ba)) or (cara in "BC" and p[k] <= x[1]*(1-bb)) or (cara == "Z" and rd.random() < pj)] if S else []; nj += len(J)
        for k in J: KS += S.pop(k)[0]*q[k]*(1-bs)
        ku = 10-len(S); K = [k for k in IK[g] if k not in S and k not in J] if ku and KS > 1e-9 else []
        if len(K) >= ku > 0:
            u = KS/ku
            for k in rd.sample(K, ku): S[k] = (u*(1-bs)/q[k], q[k])
            KS = 0.0
    return o, nj
def kerja(a):
    nm, X, T, aw, mn, bs = a; D = muat(X, T, mn); n = len(T); GR = [d for d in range(260, n-1, 20) if T[d] >= aw]; IK = []; HP = []
    for d in GR:
        IK.append(sorted(k for k, (lp, el, nl, t0) in D.items() if d in el and (not mn or st.median(nl[el[d]-59:el[d]+1]) >= mn)))
        HP.append(({k: math.exp(v[0][d]) for k, v in D.items() if v[3] <= d}, {k: math.exp(v[0][d+1]) for k, v in D.items() if v[3] <= d}))
    w = next(i for i, k in enumerate(IK) if len(k) >= 20); GR, IK, HP = GR[w:], IK[w:], HP[w:]; o = {"t": [T[d] for d in GR[1:]]}; pj = 0; th = len(GR)*20/245
    for nc, c, ba, bb, m in (("B", "B", .3, .3, ORG), ("A", "A", .3, .3, ORG), ("H", "H", 0, 0, ORG), ("C", "C", .3, .3, ORG), ("Z", "Z", 0, 0, ORG), ("A20", "A", .2, .2, 100), ("B20", "B", .2, .2, 100), ("A50", "A", .5, .5, 100), ("B50", "B", .5, .5, 100)):
        R = [jalan(c, ba, bb, GR, IK, HP, bs, pj, s) for s in range(m)]; L = []
        if nc == "B": pj = f(x[1] for x in R)/(10*len(GR))
        for r, nj in R:
            v = pk = 1.0; dd = 0
            for x in r: v *= 1+x; pk = max(pk, v); dd = min(dd, v/pk-1)
            L.append((100*(v**(1/th)-1), 100*dd))
        o[nc] = {"r": [f(z) for z in zip(*(x[0] for x in R))], "th": st.median(x[0] for x in L), "dd": st.median(x[1] for x in L), "jual": f(x[1] for x in R)/th, "q10": sorted(x[0] for x in L)[m//10]}
    return nm, o
def beda(o, a, b):
    Z = defaultdict(list); [Z[paruh(t)].append(x-y) for t, x, y in zip(o["t"], o[a]["r"], o[b]["r"])]; return {t: f(v) for t, v in sorted(Z.items())}
def baris(nm, o): print(f"{nm:20s}", " | ".join(f"{c} {o[c]['th']:+.1f}/{o[c]['dd']:.0f} j{o[c]['jual']:.0f}" for c in ("A", "B", "H", "C", "Z")), "| 20%: A", f"{o['A20']['th']:+.1f} B {o['B20']['th']:+.1f} 50%: A {o['A50']['th']:+.1f} B {o['B50']['th']:+.1f}")
if __name__ == "__main__":
    md = sys.argv[1]
    if md == "luar":
        from uji_luar import N4
        from uji_negara import semu
        D, OUT = sys.argv[2:4]; ada = set(os.listdir(D)); TG = []
        for nm, (_, sf, bt, L) in N4.items(): K = [k for k in dict.fromkeys(L.split()) if "s_"+k+sf+".json" in ada]; TG.append((nm, [(k, os.path.join(D, "s_"+k+sf+".json")) for k in K], [t for t in sorted(semu(D, sf, " ".join(K))) if t[:7] <= bt], "", 0, .003))
        with Pool(3) as pl: H = dict(pl.map(kerja, TG, chunksize=1))
        json.dump(H, open(OUT, "w")); print("luar siap")
    elif md == "indosiap":
        C, FL, FB, OUT = sys.argv[2:6]; X = []; LM = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(FL, "*.json"))}; BR = {os.path.basename(p)[:-10]: p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}; cn = defaultdict(int)
        for k in sorted(set(LM) | set(BR)):
            y = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(BR[k])) if x.get("c")] if k in BR else []; l = [(x[0], x[4], x[5] or 0) for x in json.load(open(LM[k]))["b"] if x[4]] if k in LM else []; l = [x for x in l if not y or x[0] < y[0][0]]
            if l and (not y or .4 < y[0][1]/l[-1][1] < 2.5): X.append((k, l+y))
            else: X += [(k+e, x) for e, x in (("_lama", l), ("", y)) if x]
            for x in l+y: cn[x[0]] += x[2] > 0
        T = sorted(t for t, c in cn.items() if c >= 20 and t < "2026-12-24"); XB = [(os.path.basename(p)[:-4], p) for p in sorted(glob.glob(os.path.join(FB, "*.csv")))]
        with Pool(2) as pl: H = dict(pl.map(kerja, [("Y", X, T, "2004", 1e9, .0067), ("BEI", XB, [t for t in T if t >= "2017"], "2021", 1e9, .0067)], chunksize=1))
        json.dump(H, open(OUT, "w")); print("Indonesia siap (belum dinilai)")
    else:
        H = json.load(open(sys.argv[2])); print("%/tahun tengah / terdalam, j = jual per tahun"); [baris(nm, o) for nm, o in H.items()]
        for a, b in (("B", "A"), ("B", "Z"), ("B", "H"), ("C", "A")):
            D = {nm: beda(o, a, b) for nm, o in H.items()}
            if md == "nilai":
                Z = defaultdict(list); [Z[t].append(x) for d in D.values() for t, x in d.items()]; d = [f(v) for _, v in sorted(Z.items())]; print(f"{a}-{b}: {100*f(d)*12.25:+.2f}%/th t {tt(d):+.2f} searah {sum(f(x.values()) > 0 for x in D.values())}/6 |", " ".join(f"{1225*f(x.values()):+.1f}" for x in D.values()))
            else: v = list(D["Y"].values()); print(f"{a}-{b}: {1225*f(v):+.2f}%/th t {tt(v):+.2f} | masa", " ".join(f"{1225*f(x for t, x in D[nm].items() if p <= t < q):+.1f}" for nm, p, q in (("Y", "2004", "2012"), ("Y", "2012", "2019"), ("Y", "2019", "2100"), ("BEI", "2021", "2100"))), f"(BEI t {tt(list(D['BEI'].values())):+.1f})")

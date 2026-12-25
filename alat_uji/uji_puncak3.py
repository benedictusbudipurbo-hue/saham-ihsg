# PROTOKOL_kejadian.txt, uji tekan puncak3th. python uji_puncak3.py luar <negara4> | indo <cache/tgl> <lama> <bei>
import glob, json, math, os, statistics as st, sys
from collections import defaultdict
from itertools import accumulate
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_irisan import bar_bei
from uji_kejadian import geser, tt
f = st.fmean
def satu(a):
    """fase 1 (tgl None): kejadian A (750) dan B (250 saja); fase 2: (gejolak, hasil) pada tanggal terpilih"""
    k, src, mn, Tg = a
    b = [(x["t"], x["c"], x["v"], x["nl"]) for x in bar_bei(src)] if isinstance(src, str) and src.endswith(".csv") else [(x[0], x[1], x[2], x[1]*x[2]) for x in (json.load(open(src)) if isinstance(src, str) else src)]; m = len(b)
    if m < 320: return k, []
    r = [0.0]
    for x, y in zip(b, b[1:]): z = y[1]/x[1]; r.append(math.log(z) if .6 < z < 1.6 else 0.0)
    L = list(accumulate(r)); q1, q2 = [0.0]+list(accumulate(r)), [0.0]+list(accumulate(x*x for x in r)); ad = [0]+list(accumulate(1 if x[2] else 0 for x in b)); nl = [x[3] for x in b]
    ok = lambda i: b[i][2] > 0 and ad[i+1]-ad[i-59] >= 45 and (not mn or st.median(nl[i-59:i+1]) >= mn)
    out = lambda i: (b[i][0], math.sqrt(max((q2[i+1]-q2[i-59])/60-((q1[i+1]-q1[i-59])/60)**2, 0)), math.exp(L[i+21]-L[i+1])-1)
    if Tg: return k, [out(i) for i in range(250, m-21) if b[i][0] in Tg and ok(i)]
    H, H3 = geser(L, 250, "maks"), geser(L, 750, "maks"); o = []; l3 = l1 = -999
    for i in range(750, m-21):
        p1, p3 = L[i] > H[i-1], L[i] > H3[i-1]
        if p3 and i-l3 > 250 and ok(i): o.append(("A", *out(i)))
        elif p1 and not p3 and i-l1 > 250 and ok(i): o.append(("B", *out(i)))
        if p3: l3 = i
        if p1: l1 = i
    return k, o
def dua(pl, X, mn, a0="", a1="2100"):
    E = [(k, *e) for k, o in pl.imap_unordered(satu, [(k, s, mn, None) for k, s in X], chunksize=10) for e in o if a0 <= e[1][:7] <= a1]; Tg = {e[2] for e in E}; CS = defaultdict(list)
    for k, o in pl.imap_unordered(satu, [(k, s, mn, Tg) for k, s in X], chunksize=10): [CS[t].append((g, w, k)) for t, g, w in o]
    R = {"A": [], "B": []}
    for k, j, t, g, w in E:
        c = [x for x in CS[t] if x[2] != k]
        if len(c) >= 15: R[j].append((t, w-f(x[1] for x in c), w-f(x[1] for x in sorted(c, key=lambda x: (abs(x[0]-g), x[2]))[:10])))
    return R
def bl(X, i): B = defaultdict(list); [B[x[0][:7]].append(x[i]) for x in X]; return [f(v) for _, v in sorted(B.items())]
if __name__ == "__main__":
    with Pool(int(os.environ.get("KERJA", 1))) as pl:
        if sys.argv[1] == "luar":
            from uji_luar import N4
            D = sys.argv[2]; ada = set(os.listdir(D)); n = 0
            for nm, (_, sf, bt, L) in N4.items():
                R = dua(pl, [(k, os.path.join(D, "s_"+k+sf+".json")) for k in dict.fromkeys(L.split()) if "s_"+k+sf+".json" in ada], 0, "", bt); a, b = (f(bl(R[j], 1)) for j in "AB"); n += a > b
                print(f"{nm:20s} puncak3th {100*a:+.2f}% n={len(R['A'])} | puncak setahun saja {100*b:+.2f}% n={len(R['B'])} | gejolak mirip {100*f(bl(R['A'], 2)):+.2f}%", flush=True)
            print("S2 lebih baik di", n, "dari 6")
        else:
            C, FL, FB = sys.argv[2:5]; X = []; LM = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(FL, "*.json"))}; BR = {os.path.basename(p)[:-10]: p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}
            for k in sorted(set(LM) | set(BR)):
                y = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(BR[k])) if x.get("c")] if k in BR else []; l = [(x[0], x[4], x[5] or 0) for x in json.load(open(LM[k]))["b"] if x[4]] if k in LM else []; l = [x for x in l if not y or x[0] < y[0][0]]
                if l and (not y or .4 < y[0][1]/l[-1][1] < 2.5): X.append((k, l+y))
                else: X += [(k+e, x) for e, x in (("_lama", l), ("", y)) if x]
            R = dua(pl, X, 1e9, "2004"); Q = dua(pl, [(os.path.basename(p)[:-4], p) for p in sorted(glob.glob(os.path.join(FB, "*.csv")))], 1e9, "2021"); a = R["A"]; s = sorted((x[1] for x in a), reverse=True)
            print(f"INDO n={len(a)} dasar {100*f(bl(a, 1)):+.2f}% t {tt(bl(a, 1)):+.2f} | tengah {100*st.median(s):+.2f}%"); print(f"S1 tanpa 20 terbaik {100*f(s[20:]):+.2f}% (semua {100*f(s):+.2f}%)")
            print(f"S2 puncak setahun saja {100*f(bl(R['B'], 1)):+.2f}% t {tt(bl(R['B'], 1)):+.2f} n={len(R['B'])}")
            ms = [bl([x for x in a if u <= x[0] < v], 1) for u, v in (("2004", "2012"), ("2012", "2019"), ("2019", "2100"))]+[bl(Q["A"], 1)]; print("S3 bersih per masa", " ".join(f"{100*f(x)-1.34:+.2f}" for x in ms), "BEI n", len(Q["A"]))
            print(f"S4 gejolak mirip {100*f(bl(a, 2)):+.2f}% t {tt(bl(a, 2)):+.2f} | BEI {100*f(bl(Q['A'], 2)):+.2f}%")

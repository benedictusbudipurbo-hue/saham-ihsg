# PROTOKOL_pilihdaftar.txt. python uji_pilihdaftar.py luar <negara4> | indo <cache/tgl> <lama> <bei> <keluar> | nilaiindo <indo> <ciri...>
import glob, json, math, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_keluar3 import siap
f = st.fmean; CI = ["naik5", "naik20", "naik250", "umur", "ramai"]; GS = (0, 5, 10, 15)
def kerja(a):
    nm, X, T, mn, aw = a; ti = {t: i for i, t in enumerate(T)}; n = len(T); M = {s: [i for i in range(253, n-2) if T[i-s][:7] != T[i-s-1][:7] and T[i] >= aw] for s in GS}; H = {}; [H.__setitem__((s, i), j) for s, v in M.items() for i, j in zip(v, v[1:])]; G = defaultdict(list)
    for k, src in X:
        z = siap(src, ti, n)
        if not z: continue
        b, L, P, Tb, ad, nl = z; ix = {t: i for i, t in enumerate(Tb)}; vl = [x[2] for x in b]
        for (s, d), e in H.items():
            i = ix.get(d)
            if i is None or i < 250 or not vl[i] or ad[i+1]-ad[i-59] < 45 or (mn and st.median(nl[i-59:i+1]) < mn): continue
            w = L[i-249:i+1]; mx = max(w); G[s, d].append((L[i]-mx, k, P[e+1]/P[d+1]-1, (L[i]-L[i-5], L[i]-L[i-20], L[i]-L[i-250], 249-max(j for j, x in enumerate(w) if x == mx), sum(vl[i-19:i+1])/20/((sum(vl[i-249:i+1])/250) or 1))))
    D = [defaultdict(list) for _ in CI]
    for (s, d), q in G.items():
        q = sorted(q, reverse=True)[:len(q)//5]
        if len(q) < 6: continue
        for j in range(5): r = sorted(q, key=lambda x: (x[3][j], x[1])); h = len(r)//2; D[j][T[d][:7]].append((f(x[2] for x in r[-h:]), f(x[2] for x in r[:h])))
    return nm, [[(m, f(x[0] for x in v), f(x[1] for x in v)) for m, v in sorted(d.items())] for d in D]
def z(V): x = [a-b for _, a, b in V]; return 100*f(x), f(x)/(st.stdev(x)/len(x)**.5)
if __name__ == "__main__":
    md = sys.argv[1]
    if md == "luar":
        from uji_luar import N4
        from uji_negara import semu
        D = sys.argv[2]; ada = set(os.listdir(D)); TG = []
        for nm, (_, sf, bt, L) in N4.items(): K = [k for k in dict.fromkeys(L.split()) if "s_"+k+sf+".json" in ada]; TG.append((nm, [(k, os.path.join(D, "s_"+k+sf+".json")) for k in K], [t for t in sorted(semu(D, sf, " ".join(K))) if t[:7] <= bt], 0, ""))
        with Pool(2) as pl: R = dict(pl.imap_unordered(kerja, sorted(TG, key=lambda x: -len(x[1])*len(x[2]))))
        json.dump(R, open(sys.argv[3], "w")) if len(sys.argv) > 3 else None; ok = []; print({k: len(R[k][0]) for k in N4})
        for j, c in enumerate(CI):
            U = [z(R[k][j]) for k in N4]; g = sum(u[1] for u in U)/len(U)**.5; s = sum((u[0] > 0) == (g > 0) for u in U); y = s >= 5 and abs(g) >= 2.58; ok += [c]*y
            print(f"{c:8s} z {g:+.2f} searah {s}/{len(U)} | atas {100*f(f(x[1] for x in R[k][j]) for k in N4):+.2f}% bawah {100*f(f(x[2] for x in R[k][j]) for k in N4):+.2f}%/bln |", " ".join(f"{u[0]:+.2f}" for u in U), "LOLOS" if y else "")
        print("lolos:", ok or "tidak ada")
    elif md == "indo":
        C, FL, FB, OUT = sys.argv[2:6]; X = []; LM = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(FL, "*.json"))}; BR = {os.path.basename(p)[:-10]: p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}; cn = defaultdict(int)
        for k in sorted(set(LM) | set(BR)):
            y = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(BR[k])) if x.get("c")] if k in BR else []; l = [(x[0], x[4], x[5] or 0) for x in json.load(open(LM[k]))["b"] if x[4]] if k in LM else []; l = [x for x in l if not y or x[0] < y[0][0]]
            if l and (not y or .4 < y[0][1]/l[-1][1] < 2.5): X.append((k, l+y))
            else: X += [(k+e, x) for e, x in (("_lama", l), ("", y)) if x]
            for x in l+y: cn[x[0]] += x[2] > 0
        T = sorted(t for t, c in cn.items() if c >= 20 and t < "2026-12-23"); json.dump({"Y": kerja(("Y", X, T, 1e9, "2004"))[1], "BEI": kerja(("B", [(os.path.basename(p)[:-4], p) for p in sorted(glob.glob(os.path.join(FB, "*.csv")))], [t for t in T if t >= "2017"], 1e9, "2021"))[1]}, open(OUT, "w")); print("Indonesia siap (belum dinilai)")
    else:
        R = json.load(open(sys.argv[2]))
        for c in sys.argv[3:]:
            j = CI.index(c); V = R["Y"][j]; u = z(V); P = [z([x for x in V if a <= x[0] < b]) for a, b in (("2004", "2012"), ("2012", "2019"), ("2019", "9"))]+[z(R["BEI"][j])]; print(c, f"beda {u[0]:+.2f}%/bln t {u[1]:+.2f} | atas {100*f(x[1] for x in V):+.2f} bawah {100*f(x[2] for x in V):+.2f} | masa", " ".join(f"{p[0]:+.2f}" for p in P))

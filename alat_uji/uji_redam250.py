# PROTOKOL_redam250.txt. python uji_redam250.py luar <negara4> | indosiap <cache/tgl> <lama> <bei> <keluar> | indo <keluar> <R1 R2 R3 ...>
import glob, json, math, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_keluar3 import siap
from uji_pasar6 import pasar
f = st.fmean; GS = (0, 5, 10, 15)
def kerja(a):
    nm, X, T, aw, mn = a; ti = {t: i for i, t in enumerate(T)}; n = len(T); M = {s: [i for i in range(253, n-2) if T[i-s][:7] != T[i-s-1][:7] and T[i] >= aw] for s in GS}; H = {}; [H.__setitem__((s, i), j) for s, v in M.items() for i, j in zip(v, v[1:])]; G = defaultdict(list)
    for k, src in X:
        z = siap(src, ti, n)
        if not z: continue
        b, L, P, Tb, ad, nl = z; ix = {t: i for i, t in enumerate(Tb)}
        for (s, d), e in H.items():
            i = ix.get(d)
            if i is None or i < 251 or not b[i][2] or ad[i+1]-ad[i-59] < 45 or (mn and st.median(nl[i-59:i+1]) < mn): continue
            G[s, d].append((L[i]-max(L[i-249:i+1]), k, P[e+1]/P[d+1]-1, L[i]-L[i-250], st.pstdev(L[j]-L[j-1] for j in range(i-59, i+1))))
    return nm, [[(T[d], f(x[2] for x in q), [x[1:] for x in sorted(q, reverse=True)[:max(6, len(q)//5)]]) for (s, d), q in sorted(G.items()) if s == g and len(q) >= 20] for g in GS]
at = lambda q: sorted(q, key=lambda x: (-x[2], x[0]))[:(len(q)+1)//2]
def bobot(c, q):
    if c == "S": v = q
    elif c == "R2": v = at(sorted(q, key=lambda x: (x[3], x[0]))[:len(q)-len(q)//3])
    else: v = at(q)
    w = {x[0]: (1/max(x[3], .005) if c == "R3" else 1) for x in v}; s = sum(w.values()); return {k: x/s for k, x in w.items()}
def jalan(g, c, luar, bs, ks):
    v = pk = 1.0; dd = 0; pg = {}
    for (t, m, q), l in zip(g, luar):
        br = {} if l else bobot(c, q); R = {x[0]: x[1] for x in q}; gt = sum(abs(br.get(k, 0)-pg.get(k, 0)) for k in set(br) | set(pg)); h = sum(w*R[k] for k, w in br.items()) if br else ks; v *= (1+h)*(1-bs*gt); pk = max(pk, v); dd = min(dd, v/pk-1); s = sum(w*(1+R[k]) for k, w in br.items()) or 1; pg = {k: w*(1+R[k])/s for k, w in br.items()}
    return 100*(v**(12/len(g))-1), 100*dd
def semua(Y, bs, ks, tel=0, acak=False):
    o = defaultdict(list); ps = []
    for g in Y:
        w = pasar([x[1] for x in g]); w = [0]*tel+w[:len(w)-tel]; n = len(g); nol = [0]*n
        for c in ("S", "Z", "R2", "R3"): o[c].append(jalan(g, c, nol, bs, ks))
        u = jalan(g, "Z", w, bs, ks); o["R1"].append(u)
        if acak: ps.append(f(jalan(g, "Z", w[j:]+w[:j], bs, ks)[0] < u[0] for j in range(6, n-5, 3)))
    return {c: [f(x) for x in zip(*v)] for c, v in o.items()}, f(ps) if ps else None
def tugas(a): return a[0], semua(a[1], .003, .002, acak=True)
def cetak(nm, U): print(f"{nm:20s}", " | ".join(f"{c} {U[c][0]:+.1f}/{U[c][1]:.0f}" for c in ("S", "Z", "R1", "R2", "R3")))
if __name__ == "__main__":
    md = sys.argv[1]
    if md == "luar":
        from uji_luar import N4
        from uji_negara import semu
        D = sys.argv[2]; ada = set(os.listdir(D)); TG = []
        for nm, (_, sf, bt, L) in N4.items(): K = [k for k in dict.fromkeys(L.split()) if "s_"+k+sf+".json" in ada]; TG.append((nm, [(k, os.path.join(D, "s_"+k+sf+".json")) for k in K], [t for t in sorted(semu(D, sf, " ".join(K))) if t[:7] <= bt], "", 0))
        with Pool(3) as pl: R = dict(pl.imap_unordered(kerja, sorted(TG, key=lambda x: -len(x[1])*len(x[2])))); V = dict(pl.imap_unordered(tugas, [(k, R[k]) for k in N4]))
        [cetak(k, V[k][0]) for k in N4]; ps = f(V[k][1] for k in N4)
        for c in ("R1", "R2", "R3"):
            U = [V[k][0] for k in N4]; a = sum(u[c][1] > u["Z"][1] for u in U); s = f(1-u[c][1]/u["Z"][1] for u in U); h = sum(u[c][0] >= u["S"][0] for u in U); hz = sum(u[c][0] >= u["Z"][0] for u in U); ok = a >= 5 and s >= .25 and h >= 5 and (c != "R1" or ps >= .74)
            print(f"{c}: lebih dangkal dari Z {a}/6, menyusut {100*s:.0f}%, hasil >= S {h}/6, >= Z {hz}/6", f"lawan jeda acak {100*ps:.0f}%" if c == "R1" else "", "LOLOS" if ok else "TIDAK")
    elif md == "indosiap":
        C, FL, FB, OUT = sys.argv[2:6]; X = []; LM = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(FL, "*.json"))}; BR = {os.path.basename(p)[:-10]: p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}; cn = defaultdict(int)
        for k in sorted(set(LM) | set(BR)):
            y = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(BR[k])) if x.get("c")] if k in BR else []; l = [(x[0], x[4], x[5] or 0) for x in json.load(open(LM[k]))["b"] if x[4]] if k in LM else []; l = [x for x in l if not y or x[0] < y[0][0]]
            if l and (not y or .4 < y[0][1]/l[-1][1] < 2.5): X.append((k, l+y))
            else: X += [(k+e, x) for e, x in (("_lama", l), ("", y)) if x]
            for x in l+y: cn[x[0]] += x[2] > 0
        T = sorted(t for t, c in cn.items() if c >= 20 and t < "2026-12-23"); json.dump({"Y": kerja(("Y", X, T, "2004", 1e9))[1], "BEI": kerja(("B", [(os.path.basename(p)[:-4], p) for p in sorted(glob.glob(os.path.join(FB, "*.csv")))], [t for t in T if t >= "2017"], "2021", 1e9))[1]}, open(OUT, "w")); print("Indonesia siap (belum dinilai)")
    else:
        R = json.load(open(sys.argv[2])); pk = ("S", "Z", *sys.argv[3:]); w = lambda U: " | ".join(f"{c} {U[c][0]:+.1f}/{U[c][1]:.0f}" for c in pk)
        for nm, Y in R.items(): U, p = semua(Y, .0067, .0035, acak=True); print(nm, len(Y[0]), "bln:", w(U), f"| R1 lawan jeda acak {100*p:.0f}%"); print("   terlambat sebulan:", w(semua(Y, .0067, .0035, tel=1)[0]))
        print("   tanpa 2008-09:", w(semua([[x for x in g if not "2008" <= x[0][:4] <= "2009"] for g in R["Y"]], .0067, .0035)[0]))

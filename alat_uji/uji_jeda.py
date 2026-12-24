# PROTOKOL_jeda.txt. python uji_jeda.py <bedah.json> <folder negara2|-> <folder negara3|-> [indo|lain]  (argumen ke-4 = uji tekan)
import json, os, statistics as st, sys
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_negara import NG as N1, semu
from uji_negara2 import NG as N2
from uji_bedah import kerja
f = st.fmean; GS = (0, 5, 10, 15)
def deret(G):
    """G: [(tanggal, [(kode, dekat, imbal)])] -> [(tanggal, imbal daftar, baru+terjual, imbal semua)]"""
    o = []; pg = set()
    for t, q in G:
        z = sorted(q, key=lambda x: (-x[1], x[0]))[:max(3, len(q)//5)]; S = {x[0] for x in z}
        o.append((t, f(x[2] for x in z), len(S-pg)/len(S)+(len(pg-S)/len(pg) if pg else 0), f(x[2] for x in q))); pg = S
    return o
def saham(a):
    D, sf, k, T, S = a; p = os.path.join(D, "s_"+k+sf+".json")
    return kerja((k, [(x[0], x[1], x[2]*1e12) for x in json.load(open(p))], T, S)) if os.path.exists(p) else None
def tanda(n, L, r, m):
    """aturan A/B/C -> 1 = berhenti di bulan i, hanya memakai bulan < i; r = imbal bersih kertas"""
    o = []; k = 1.0; K = [1.0]; Mk = [1.0]
    for x, y in zip(r, m): K.append(K[-1]*(1+x)); Mk.append(Mk[-1]*(1+y))
    pk = 1.0; sisa = 0
    for i in range(n):
        if L == "A":
            if sisa:
                sisa -= 1
                if sisa: o.append(1); continue
                pk = K[i]
            pk = max(pk, K[i])
            if K[i]/pk <= .8: sisa = 6; o.append(1)
            else: o.append(0)
        elif L == "B": b = i >= 3 and all(x < 0 for x in r[i-3:i]); o.append(1 if b or (o and o[-1] and r[i-1] <= 0) else 0)
        else: o.append(1 if i >= 10 and Mk[i] < f(Mk[i-9:i+1]) else 0)
    return o
def jalan(V, w, bs, ks):
    k = pk = 1.0; dd = 0; lalu = 0
    for (t, a, tu, _), x in zip(V, w):
        if x: g = 1+ks-(0 if lalu or k == 1 else bs)
        else: g = (1+a)*(1-(bs if lalu else bs*tu))
        k *= g; lalu = x; pk = max(pk, k); dd = min(dd, k/pk-1)
    return 100*(k**(12/len(V))-1), 100*dd
def satu(a):
    nm, s, V, bs, ks = a; n = len(V); r = [(1+x[1])*(1-bs*x[2])-1 for x in V]; m = [x[3] for x in V]; o = {"0": jalan(V, [0]*n, bs, ks)}
    for L in "ABC":
        w = tanda(n, L, r, m); u = jalan(V, w, bs, ks); Z = [jalan(V, w[g:]+w[:g], bs, ks) for g in range(12, n-11)]; h = n//2
        par = [jalan(V[x], w[x], bs, ks)[0]-jalan(V[x], [0]*len(V[x]), bs, ks)[0] for x in (slice(0, h), slice(h, n))]
        d6 = lambda i: 100*(__import__("math").prod(1+x for x in r[i:i+6])-1); pm = [i for i in range(1, n-5) if w[i] and not w[i-1]]
        o[L] = (*u, f(w), f(z[0] < u[0] for z in Z), f(z[1] < u[1] for z in Z), par, [d6(i) for i in pm], f(d6(i) for i in range(n-5)))
    return nm, s, n, V[0][0], o
def tekan(a):
    nm, s, V, bs, ks = a; r = [(1+x[1])*(1-bs*x[2])-1 for x in V]; m = [x[3] for x in V]; n = len(V); o = {}
    U = [x for x in V if not "2008" <= x[0][:4] <= "2009"]; ru = [(1+x[1])*(1-bs*x[2])-1 for x in U]
    for L in "AB": w = tanda(n, L, r, m); o[L] = (jalan(V, [0]*n, bs, ks), jalan(V, [0]+w[:-1], bs, ks), jalan(U, [0]*len(U), bs, ks), jalan(U, tanda(len(U), L, ru, [x[3] for x in U]), bs, ks))
    return nm, s, o
def sepuluh(a):
    import random
    s, g, u = a; rd = random.Random(3900+100*s+u); pg = []; V = []
    for t, q in g:
        R = {x[0]: x[4] for x in sorted(q, key=lambda x: (-x[1], x[0]))[:max(3, len(q)//5)]}; br = [k for k in pg if k in R]; c = [k for k in R if k not in br]; br += rd.sample(c, min(10-len(br), len(c)))
        V.append((t, f(R[k] for k in br), len(set(br)-set(pg))/len(br)+(len(set(pg)-set(br))/len(pg) if pg else 0), 0)); pg = br
    r = [(1+x[1])*(1-.0067*x[2])-1 for x in V]; n = len(V); return [jalan(V, [0]*n, .0067, .0035)]+[jalan(V, tanda(n, L, r, [0]*n), .0067, .0035) for L in "AB"]
if __name__ == "__main__":
    TG = [("Indonesia", s, deret([(t, [(x[0], x[1], x[4]) for x in q]) for t, q in g]), .0067, .0035) for s, g in enumerate(json.load(open(sys.argv[1]))["Y"])]
    with Pool(int(os.environ.get("KERJA", 3))) as pl:
        for D, NG in ((sys.argv[2], N1), (sys.argv[3], N2)):
            for nm, (ind, sf, L) in NG.items():
                if not (os.path.isdir(D) and any(x.endswith(sf+".json") for x in os.listdir(D))): continue
                pi = os.path.join(D, "s_"+ind.replace("^", "_")+".json"); I = sorted(x[0] for x in json.load(open(pi))) if os.path.exists(pi) else []; T = I if len(I) >= 3000 else sorted(semu(D, sf, L)); n = len(T)
                M = {s: [i for i in range(270, n-2) if T[i-s][:7] != T[i-s-1][:7]] for s in GS}; S = sorted({i for v in M.values() for i in v})
                R = [x for x in pl.imap_unordered(saham, [(D, sf, k, T, S) for k in dict.fromkeys(L.split())], chunksize=8) if x]
                for s in GS:
                    G = []
                    for i, j in zip(M[s], M[s][1:]):
                        q = [(k, F[T[i]][0], P[T[j+1]]/P[T[i+1]]-1) for k, F, P in R if T[i] in F and T[i+1] in P and T[j+1] in P]
                        if len(q) >= 15: G.append((T[i], q))
                    TG.append((nm, s, deret(G), .003, .002))
        if len(sys.argv) > 4:
            Q = {}
            for nm, s, o in pl.map(tekan, TG): Q.setdefault(nm, []).append(o)
            for L in "AB":
                N = 0
                for nm, X in Q.items():
                    z = [[f(o[L][j][i] for o in X) for i in (0, 1)] for j in range(4)]; N += nm != "Indonesia" and z[3][1] > z[2][1]
                    print(f"{L} {nm}: jalan {z[0][0]:+.1f}/{z[0][1]:.0f} terlambat {z[1][0]:+.1f}/{z[1][1]:.0f} | tanpa 2008-09 jalan {z[2][0]:+.1f}/{z[2][1]:.0f} berhenti {z[3][0]:+.1f}/{z[3][1]:.0f}")
                print(L, "tanpa 2008-09 lebih dangkal di", N, "bursa lain")
            if sys.argv[4] == "indo":
                Y = json.load(open(sys.argv[1]))["Y"]; W = pl.map(sepuluh, [(s, g, u) for s, g in enumerate(Y) for u in range(25)], chunksize=5)
                for j, l in enumerate(("jalan", "A", "B")): print("10 saham", l, f"hasil tengah {st.median(x[j][0] for x in W):+.1f} terdalam tengah {st.median(x[j][1] for x in W):.0f}, 10% terburuk {sorted(x[j][1] for x in W)[9]:.0f} | lebih baik hasil {sum(x[j][0] > x[0][0] for x in W)}% dalam {sum(x[j][1] > x[0][1] for x in W)}%")
            sys.exit()
        H = {}
        for nm, s, n, t0, o in pl.imap_unordered(satu, TG): H.setdefault(nm, []).append((n, t0, o))
    B = {L: [0, 0] for L in "ABC"}
    for nm, X in H.items():
        g0, d0 = (f(o["0"][i] for _, _, o in X) for i in (0, 1)); print(f"== {nm} {X[0][1]} {X[0][0]} bln | tetap jalan {g0:+.1f}%/th terdalam {d0:.0f}%")
        for L in "ABC":
            v = [o[L] for _, _, o in X]; g, d, w, p, q = (f(x[i] for x in v) for i in range(5)); e = [y for x in v for y in x[6]]
            if nm != "Indonesia": B[L][0] += g > g0; B[L][1] += d > d0
            print(f"   {L}: {g:+.1f}%/th ({g-g0:+.1f}) terdalam {d:.0f}% | berhenti {100*w:.0f}% waktu | kalahkan acak hasil {100*p:.0f}% dalam {100*q:.0f}% | paruh {f(x[5][0] for x in v):+.1f}/{f(x[5][1] for x in v):+.1f} | 6 bln sesudah pemicu {f(e) if e else 0:+.1f}% n={len(e)} biasa {f(x[7] for x in v):+.1f}%")
    print("bursa lain:", len(H)-1, {L: f"hasil lebih baik {b[0]}, penurunan lebih dangkal {b[1]}" for L, b in B.items()})

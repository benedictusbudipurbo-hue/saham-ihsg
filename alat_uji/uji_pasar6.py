# PROTOKOL_pasar6.txt. python uji_pasar6.py luar <negara4> | tekan <bedah.json>
import json, os, random, statistics as st, sys
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_jeda import deret, saham, jalan
f = st.fmean; GS = (0, 5, 10, 15)
def pasar(m, p=10):
    K = [1.0]
    for x in m: K.append(K[-1]*(1+x))
    return [1 if i >= p and K[i] < f(K[i-p+1:i+1]) else 0 for i in range(len(m))]
def satu(a):
    nm, V, bs, ks = a; n = len(V); w = pasar([x[3] for x in V]); u, z = jalan(V, w, bs, ks), jalan(V, [0]*n, bs, ks); Z = [jalan(V, w[g:]+w[:g], bs, ks) for g in range(6, n-5)]
    return nm, n, V[0][0], u, z, f(w), f(x[0] < u[0] for x in Z), f(x[1] < u[1] for x in Z)
def acak(a):
    s, g, u = a; rd = random.Random(4300+100*s+u); pg = []; V = []
    for t, q in g:
        R = {x[0]: x[4] for x in sorted(q, key=lambda x: (-x[1], x[0]))[:max(3, len(q)//5)]}; br = [k for k in pg if k in R]; c = [k for k in R if k not in br]; br += rd.sample(c, min(10-len(br), len(c)))
        V.append((t, f(R[k] for k in br), len(set(br)-set(pg))/len(br)+(len(set(pg)-set(br))/len(pg) if pg else 0), f(x[4] for x in q))); pg = br
    return jalan(V, [0]*len(V), .0067, .0035), jalan(V, pasar([x[3] for x in V]), .0067, .0035)
if __name__ == "__main__":
    with Pool(3) as pl:
        if sys.argv[1] == "luar":
            from uji_luar import N4
            from uji_negara import semu
            D = sys.argv[2]; ada = set(os.listdir(D)); TG = []
            for nm, (_, sf, bt, L) in N4.items():
                K = [k for k in dict.fromkeys(L.split()) if "s_"+k+sf+".json" in ada]; T = [t for t in sorted(semu(D, sf, " ".join(K))) if t[:7] <= bt]; n = len(T); M = {s: [i for i in range(253, n-2) if T[i-s][:7] != T[i-s-1][:7]] for s in GS}; S = sorted({i for v in M.values() for i in v})
                R = [x for x in pl.imap_unordered(saham, [(D, sf, k, T, S) for k in K], chunksize=8) if x]
                for s in GS:
                    G = []
                    for i, j in zip(M[s], M[s][1:]):
                        q = [(k, F[T[i]][0], P[T[j+1]]/P[T[i+1]]-1) for k, F, P in R if T[i] in F and T[i+1] in P and T[j+1] in P]
                        if len(q) >= 15: G.append((T[i], q))
                    TG.append((nm, deret(G), .003, .002))
            H = {}; [H.setdefault(x[0], []).append(x) for x in pl.imap_unordered(satu, TG)]; b = [0, 0]; ps = []
            for nm in N4:
                X = H[nm]; u, z = ([f(x[i][j] for x in X) for j in (0, 1)] for i in (3, 4)); b[0] += u[0] > z[0]; b[1] += u[1] > z[1]; ps.append(f(x[6] for x in X))
                print(f"{nm:20s} {X[0][1]} bln: tetap {z[0]:+.1f}%/th {z[1]:.0f}% | aturan {u[0]:+.1f}%/th {u[1]:.0f}% | di luar {100*f(x[5] for x in X):.0f}% waktu | lawan acak hasil {100*ps[-1]:.0f}% dalam {100*f(x[7] for x in X):.0f}%")
            print("hasil lebih baik", b[0], "/6, lebih dangkal", b[1], f"/6, persentil rata-rata {100*f(ps):.0f}% ->", "LOLOS LUAR" if b[0] >= 5 and b[1] >= 5 and f(ps) >= .74 else "TIDAK LOLOS")
        else:
            Y = json.load(open(sys.argv[2]))["Y"]; VV = [deret([(t, [(x[0], x[1], x[4]) for x in q]) for t, q in g]) for g in Y]; J = lambda V, w: jalan(V, w, .0067, .0035); r2 = lambda X: f"{f(x[0] for x in X):+.1f}%/th {f(x[1] for x in X):.0f}%"
            m = lambda V: [x[3] for x in V]; print("tetap", r2([J(V, [0]*len(V)) for V in VV]), "| aturan", r2([J(V, pasar(m(V))) for V in VV])); print("T1 terlambat", r2([J(V, [0]+pasar(m(V))[:-1]) for V in VV]))
            U = [[x for x in V if not "2008" <= x[0][:4] <= "2009"] for V in VV]; print("T2 tanpa 08-09 tetap", r2([J(V, [0]*len(V)) for V in U]), "| aturan", r2([J(V, pasar(m(V))) for V in U]))
            W = pl.map(acak, [(s, g, u) for s, g in enumerate(Y) for u in range(25)], chunksize=5); print("T3 10 saham tengah", [[round(st.median(x[i][j] for x in W), 1) for j in (0, 1)] for i in (0, 1)]); print("T4", {p: r2([J(V, pasar(m(V), p)) for V in VV]) for p in (8, 12)})

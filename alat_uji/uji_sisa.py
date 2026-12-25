# PROTOKOL_teman.txt (uji tekan + bagian B). python uji_sisa.py tekan <indo.json> | B <luar.json> [indo]
import json, os, random, statistics as st, sys
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A]
from uji_teman import f, rata, tt
# baris: 0 kode, 1 ciri (3 = naikSisa, 2 = gejolak sendiri), 2 jarak puncak, 3 hasil sebulan, 4 naik 250 hari, 5 transaksi tengah
NS = lambda x: x[1][3]
def lebih(G, val=NS, hasil=lambda x: x[3], kel=None):
    o = {}
    for t, q in G:
        m = len(q)
        if kel is None: z = sorted(q, key=lambda x: (-val(x), x[0]))[:max(3, m//5)]; o[t[:7]] = f(map(hasil, z))-f(map(hasil, q)); continue
        u = sorted(q, key=lambda x: (kel(x), x[0])); d = []
        for g in range(5): w = sorted(u[g*m//5:(g+1)*m//5], key=lambda x: (-val(x), x[0])); d.append(f(map(hasil, w[:max(1, len(w)//5)]))-f(map(hasil, w)))
        o[t[:7]] = f(d)
    return o
def porto(g, pil, bs):
    """pil(daftar, pegangan lama) -> kode; bobot sama; -> %/tahun, terdalam"""
    v = pk = 1.0; dd = 0; S = []
    for t, q in g:
        N = pil(q, S); R = {x[0]: x[3] for x in q}; gt = len(set(N)-set(S))/len(N)+len(set(S)-set(N))/max(1, len(S)); v *= (1+f(R[k] for k in N))*(1-bs*gt); pk = max(pk, v); dd = min(dd, v/pk-1); S = N
    return 100*(v**(12/len(g))-1), 100*dd
def acak(a):
    G, b, bs = a; o = []
    for s in range(b, b+67):
        rd = random.Random(s)
        def p(q, S): K = [x[0] for x in q]; a = set(K); T = [k for k in S if k in a]; return T+rd.sample([k for k in K if k not in set(T)], 10-len(T))
        o.append([f(z) for z in zip(*(porto(g, p, bs) for g in G))])
    return o
if __name__ == "__main__":
    H = json.load(open(sys.argv[2]))
    if sys.argv[1] == "tekan":
        at = lambda q, S: [x[0] for x in sorted(q, key=lambda x: (-NS(x), x[0]))[:10]]; semua = lambda q, S: [x[0] for x in q]; s250 = lambda q, S: [x[0] for x in sorted(q, key=lambda x: (-x[4], x[0]))[:10]]
        with Pool(3) as pl:
            for nm in ("Y", "BEI"):
                G = list(H[nm].values()); u = [f(z) for z in zip(*(porto(g, at, .0067) for g in G))]; a = [f(z) for z in zip(*(porto(g, semua, 0) for g in G))]; m = [f(z) for z in zip(*(porto(g, s250, .0067) for g in G))]; W = sum(pl.map(acak, [(G, b, .0067) for b in (0, 67, 134)]), [])
                c = f(x[0] < u[0] for x in W); print(f"{nm} T1: 10 saham {u[0]:+.1f}%/th terdalam {u[1]:.0f}% | semua likuid tanpa biaya {a[0]:+.1f}/{a[1]:.0f} | acak tengah {st.median(x[0] for x in W):+.1f}/{st.median(x[1] for x in W):.0f}, dikalahkan {100*c:.0f}%, lebih dangkal dari {100*f(x[1] < u[1] for x in W):.0f}% | 10 saham naik 250 terbesar {m[0]:+.1f}/{m[1]:.0f}", "ok" if u[0] > a[0] and c >= (.95 if nm == "Y" else .8) else "GAGAL")
                def lap(l, E, sy=1.65): d = rata(E); v = list(d.values()); print(f"{nm} {l}: {100*f(v):+.2f}%/bln t {tt(v):+.2f}", "ok" if f(v) > 0 and tt(v) >= sy else "GAGAL")
                lap("dasar", map(lebih, G)); X = []
                for a1, b1 in (("0", "5"), ("5", "10"), ("10", "15")):
                    L = {t[:7]: {x[0]: x for x in q} for t, q in H[nm][a1]}; X.append(lebih([(t, z) for t, q in H[nm][b1] if t[:7] in L for z in [[x[:1]+[L[t[:7]][x[0]][1]]+x[2:] for x in q if x[0] in L[t[:7]]]] if len(z) >= 20]))
                lap("T2 terlambat", X); lap("T3 potong 50%", [lebih(g, hasil=lambda x: min(x[3], .5)) for g in G]); lap("T4 saham besar", [lebih([(t, sorted(q, key=lambda x: (-x[5], x[0]))[:len(q)//2]) for t, q in g]) for g in G], -9)
                lap("T5 setara gejolak", [lebih(g, kel=lambda x: x[1][2]) for g in G]); lap("T6 tanpa 2008-09", [lebih([x for x in g if not "2008" <= x[0][:4] <= "2009"]) for g in G]); lap("T7 setara naik 250", [lebih(g, kel=lambda x: x[4]) for g in G]); lap("   (kebalikan: naik 250 setara naikSisa)", [lebih(g, val=lambda x: x[4], kel=NS) for g in G])
    else:
        bs = .0067 if "indo" in sys.argv else .003; U = {}
        for nm, h in H.items():
            G = [[(t, sorted(q, key=lambda x: (-x[2], x[0]))[:max(6, len(q)//5)]) for t, q in g] for g in h.values()]; sp = lambda k: (lambda q, S: [x[0] for x in sorted(q, key=lambda x: (-k(x), x[0]))[:(len(q)+1)//2]]); r = lambda p: [f(z) for z in zip(*(porto(g, p, bs) for g in G))]; U[nm] = r(lambda q, S: [x[0] for x in q]), r(sp(lambda x: x[4])), r(sp(NS)); print(f"{nm:20s}", " | ".join(f"{c} {a:+.1f}/{b:.0f}" for c, (a, b) in zip("SZN", U[nm])))
        V = list(U.values()); n = len(V); a = sum(z[2][1] > z[1][1] for z in V); s = f(1-z[2][1]/z[1][1] for z in V); b = sum(z[2][0] >= z[0][0] for z in V); sy = 5 if n == 6 else n; print(f"N lebih dangkal dari Z {a}/{n}, menyusut {100*s:.0f}%, hasil >= S {b}/{n}, >= Z {sum(z[2][0] >= z[1][0] for z in V)}/{n}", "LOLOS" if a >= sy and s >= .25 and b >= sy else "TIDAK")

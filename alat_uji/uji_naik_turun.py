# PROTOKOL_naik_turun.txt. python alat_uji/uji_naik_turun.py cache/<tgl> -> uji_naik_turun.json
import csv, glob, json, os, statistics as st, sys
from multiprocessing import Pool
from operator import mul
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_akurasi2 import AKAR, C13, C25, bar, satu, rank, solusi, tt
def hari(a):
    t, xs, sek = a; F = [x[2] for x in xs]
    for u, z in ((1, 14), (2, 15)):
        S = {}
        for x in xs: S.setdefault(sek.get(x[1], "?"), []).append(x[2][u])
        S = {q: st.fmean(w) for q, w in S.items()}
        for x in xs: x[2][z] = x[2][u]-S[sek.get(x[1], "?")]
    K = [rank([f[j] for f in F]) for j in range(25)]; y = [x[3][2] for x in xs]
    if any(v is None for v in y):
        ok = [i for i, v in enumerate(y) if v is not None]; K = [[k[i] for i in ok] for k in K]; y = [y[i] for i in ok]
    T = [float(v <= -.1) for v in y]; N = [float(v >= .1) for v in y]; Y = {"T": T, "N": N, "S": [a-b for a, b in zip(N, T)]}
    return t, K, y, Y, [[sum(map(mul, K[i], K[j])) for j in range(i, 25)] for i in range(25)], {m: [sum(map(mul, k, v)) for k in K] for m, v in Y.items()}
def skor(K, w): 
    s = [0.0]*len(K[0])
    for a, k in zip(w, K): s = [u+a*v for u, v in zip(s, k)]
    return s
def tingkat(s):
    o = sorted(range(len(s)), key=s.__getitem__); g = [0]*len(s)
    for r, i in enumerate(o): g[i] = r*5//len(s)
    return g
if __name__ == "__main__":
    C = sys.argv[1]; T = [x["t"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")]; I = [x["c"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")]
    IH = {T[i]: I[i]/I[i-1]-1 for i in range(1, len(T))}; tgl = T[260::5]; s_ = set(tgl); sek = {r["kode"]: r["sektor"] for r in csv.DictReader(open(os.path.join(AKAR, "daftar_emiten.csv"), encoding="utf-8"))}
    fs = [f for f in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in f]; per = {}
    with Pool(3) as pl:
        for h in pl.imap_unordered(satu, [(f, s_, IH) for f in fs], chunksize=12):
            for x in h: per.setdefault(x[0], []).append(x)
        H = sorted((h for h in pl.imap_unordered(hari, [(t, sorted(xs, key=lambda x: x[1]), sek) for t, xs in per.items() if len(xs) >= 30], chunksize=8) if len(h[2]) >= 30), key=lambda h: h[0])
    ix = {t: i for i, t in enumerate(T)}; W0 = json.load(open(os.path.join(AKAR, "bobot_skor.json"))); G = {m: [] for m in ("T", "N", "S", "gT", "gN")}; KL = {}; KS = {"AAA": [], "A": [], "BBB": [], "B": []}; BW = None
    A = [[0.0]*25 for _ in range(25)]; B = {m: [0.0]*25 for m in "TNS"}; n = p = 0
    for Yr in range(2019, 2028):
        lim = next((i for i, t in enumerate(T) if t >= f"{Yr}-01-01"), len(T))
        while p < len(H) and ix[H[p][0]]+20 < lim:
            _, K, y, _, XX, XY = H[p]; p += 1; n += len(y)
            for i in range(25):
                for j, v in enumerate(XX[i]): A[i][i+j] += v
                for m in B: B[m][i] += XY[m][i]
        M = [[A[min(i, j)][max(i, j)]+(.01*n if i == j else 0) for j in range(25)] for i in range(25)]; BW = {m: solusi(M, B[m]) for m in B}
        kal = {m: [[0, 0] for _ in range(5)] for m in "TN"}                       # porsi nyata per tingkat di data latih
        for _, K, y, Y, _, _ in H[:p]:
            for m in "TN":
                for g, v in zip(tingkat(skor(K, BW[m])), Y[m]): kal[m][g][0] += v; kal[m][g][1] += 1
        for t, K, y, Y, _, _ in [h for h in H if h[0][:4] == str(Yr)][::4]:
            by = st.fmean(y); md = st.median(y)
            for m, w in (("T", BW["T"]), ("N", BW["N"]), ("S", BW["S"]), ("gT", None), ("gN", None)):
                g = tingkat(K[C25.index("vol60")] if w is None else skor(K, w)); q = m[-1]; a = [i for i, z in enumerate(g) if z == 4]; b = [i for i, z in enumerate(g) if z == 0]
                G[m].append((t[:4], st.fmean(Y[q][i] for i in a), st.fmean(Y[q]), st.fmean(Y[q][i] for i in b), st.fmean(y[i] for i in a)-by, st.fmean(y[i] for i in b)-by))
                if m in "TN":
                    for z, v in zip(g, Y[m]): r = KL.setdefault((m, z), [0, 0, 0]); r[0] += 1; r[1] += v; r[2] += kal[m][z][0]/kal[m][z][1]
            g = [tingkat(skor(K, [W0[h][c] for c in C13])) for h in ("1", "5", "20")]
            for nm, f, u in (("AAA", lambda i: all(z[i] == 4 for z in g), 1), ("A", lambda i: g[2][i] == 4, 1), ("BBB", lambda i: all(z[i] == 0 for z in g), -1), ("B", lambda i: g[2][i] == 0, -1)):
                z = [i for i in range(len(y)) if f(i)]
                if len(z) >= 3: KS[nm].append((t, len(z), st.fmean((y[i]-md)*u > 0 for i in z), st.fmean(y[i] for i in z)-by, sum((v-md)*u > 0 for v in y)/len(y)))
    out = {}
    for m, v in G.items():
        d = [x[1]-x[2] for x in v]; th = sorted(set(x[0] for x in v)); mn = sum(st.fmean(x[1]-x[2] for x in v if x[0] == q) > 0 for q in th)
        o = out[m] = dict(tgl=len(v), atas=st.fmean(x[1] for x in v), biasa=st.fmean(x[2] for x in v), bawah=st.fmean(x[3] for x in v), t=tt(d), tahun=mn, hasil_atas=st.fmean(x[4] for x in v), t_hasil=tt([x[4] for x in v]), hasil_bawah=st.fmean(x[5] for x in v))
        print(f"{m:3s} tgl {o['tgl']} kejadian: 20% atas {100*o['atas']:.1f}% biasa {100*o['biasa']:.1f}% 20% bawah {100*o['bawah']:.1f}% | kali {o['atas']/o['biasa'] if o['biasa'] else 0:.2f} t {o['t']:+.1f} tahun {mn}/{len(th)} | hasil atas {100*o['hasil_atas']:+.2f}% (t {o['t_hasil']:+.1f}) bawah {100*o['hasil_bawah']:+.2f}%")
    for (m, z), r in sorted(KL.items()): out[f"kal|{m}|{z}"] = dict(n=r[0], nyata=r[1]/r[0], kata=r[2]/r[0]); print("peluang", m, "tingkat", z+1, "n", r[0], f"tertulis {100*r[2]/r[0]:.1f}% nyata {100*r[1]/r[0]:.1f}%")
    for m, v in KS.items(): out["K|"+m] = dict(tgl=len(v), n=sum(x[1] for x in v), tepat=st.fmean(x[2] for x in v), biasa=st.fmean(x[4] for x in v), hasil=st.fmean(x[3] for x in v)); print("K", m, out["K|"+m])
    for a, b in (("AAA", "A"), ("BBB", "B")):
        q = {x[0]: x[2] for x in KS[b]}; d = [x[2]-q[x[0]] for x in KS[a] if x[0] in q]; print(a, "-", b, f"{100*st.fmean(d):+.1f} poin t {tt(d):+.1f}")
    for m in BW: print("bobot", m, sorted(((round(v, 3), c) for c, v in zip(C25, BW[m])), key=lambda x: -abs(x[0]))[:7])
    out["bobot"] = {m: dict(zip(C25, w)) for m, w in BW.items()}; json.dump(out, open(os.path.join(AKAR, "uji_naik_turun.json"), "w"), indent=0)

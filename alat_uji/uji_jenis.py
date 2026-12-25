# PROTOKOL_jenis.txt. python uji_jenis.py luar <divluar> <folder harga> <utama|lain1|lain2> <keluar.json> | nilai <utama.json> [lain.json ...] | indo <cache/tgl> <lama> <jkse_lama> <bei> <div> <LOLOS,...>
import bisect, json, os, statistics as st, sys
from itertools import accumulate
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_luar import N4, ciri
from uji_dividen_ubah import Harga, acak, baca, bersih, o_, rata, tt
KL = ("HASIL", "RAJIN", "SEPI", "PADUAN", "MANTAP", "DEKAT", "SEPIPUNCAK"); f = st.fmean
def hasil(E, x):
    """jumlah dividen 330 hari s.d. ex terakhir yang <= 400 hari lalu"""
    n = bisect.bisect_right(E, (x, 1e18))
    if not n or x-E[n-1][0] > 400: return 0
    d = E[n-1][0]; return sum(v for h, v in E[max(0, n-14):n] if h > d-330)
def rajin(E, x, awal):
    if x-awal < 1825: return False
    H = [h for h, _ in E]; return all(bisect.bisect_right(H, x-365*k) > bisect.bisect_right(H, x-365*(k+1)) for k in range(5))
def ukur(G, kl, cara="semua"):
    """G [(tgl, [(kode, kelompok, dekat, imbal, gejolak, imbal12)])]"""
    o = {}
    for t, q in G:
        z = [x for x in q if kl in x[1]]
        if len(z) < 5: continue
        if cara == "semua": b = f(x[3] for x in q)
        else:
            c = 2 if cara == "dekat" else 4; L = sorted(q, key=lambda x: (x[c], x[0])); n = len(L); g = {x[0]: 5*i//n for i, x in enumerate(L)}; r = [f(x[3] for x in L if g[x[0]] == k) for k in range(5)]; b = f(r[g[x[0]]] for x in z)
        o[t[:7]] = f(x[3] for x in z)-b
    return o
def setahun(G, kl):
    X = [x[5] for _, q in G for x in q if x[5] is not None and (kl == "SEMUA" or kl in x[1])]
    return [100*sum(x > 0 for x in X)/len(X), 100*sum(x <= -.3 for x in X)/len(X), 100*st.median(X), len(X)] if len(X) >= 100 else None
def susun(R, DV, aw, HG, T, M, GS, a0="", mn=15):
    oT = [o_(t) for t in T]; O = []
    for s in GS:
        G = []; m = M[s]
        for a, (i, j) in enumerate(zip(m, m[1:])):
            if T[i] < a0: continue
            q = []; j2 = m[a+12] if a+12 < len(m) else None; x = oT[i]
            for k, F, P, S2 in R:
                if T[i] in F and T[i+1] in P and T[j+1] in P and S2.get(T[i]):
                    E = DV[k]; H = HG[k]; p0 = P[T[i+1]]; c0 = H(T[i+1]); dv = lambda e: sum(v for _, v in E[bisect.bisect_right(E, (oT[i+1], 1e18)):bisect.bisect_right(E, (oT[e+1], 1e18))])/c0
                    q.append([k, set(), F[T[i]][15], P[T[j+1]]/p0-1+dv(j), S2[T[i]][0], P[T[j2+1]]/p0-1+dv(j2) if j2 and T[j2+1] in P else None, hasil(E, x)/H(T[i]), rajin(E, x, aw[k]), S2[T[i]][1]])
            n = len(q)
            if n < mn: continue
            y = sorted((r for r in q if r[6] > 0), key=lambda r: (-r[6], r[0])); d = sorted(q, key=lambda r: (-r[2], r[0])); v = sorted((r for r in q if r[8] > 0), key=lambda r: (r[8], r[0])); g = st.median(r[4] for r in q)
            for r in y[:n//5]: r[1].add("HASIL")
            for r in v[:n//5]: r[1].add("SEPI")
            for r in d[:max(3, n//5)]: r[1].add("DEKAT")
            u = {r[0] for r in v[:2*len(v)//5]}
            for r in d[:2*n//5]:
                if r[0] in u: r[1].add("SEPIPUNCAK")
            u = {r[0] for r in y[:2*n//5]}
            for r in d[:2*n//5]:
                if r[0] in u: r[1].add("PADUAN")
            for r in q:
                if r[7]: r[1].add("RAJIN"); r[4] <= g and r[1].add("MANTAP")
            G.append((T[i], [(*r[:6], r[8]) for r in q]))
        O.append(G)
    return O
def sisi(b, pt):
    """{tgl: (gejolak 250 hari, nilai transaksi tengah 60 hari)}"""
    import math
    r = [0.0]+[math.log(y[1]/x[1]) if .6 < y[1]/x[1] < 1.6 else 0.0 for x, y in zip(b, b[1:])]; q1 = [0.0]+list(accumulate(r)); q2 = [0.0]+list(accumulate(x*x for x in r)); o = {}
    for i in range(251, len(b)):
        if b[i][0] in pt: m = (q1[i+1]-q1[i-249])/250; o[b[i][0]] = (max(0, (q2[i+1]-q2[i-249])/250-m*m)**.5, st.median((x[3] if len(x) > 3 else x[1]*x[2]) for x in b[i-59:i+1]))
    return o
def bursa(a):
    nm, sf, X, bt, D, DD = a; from uji_negara import semu
    ada = set(os.listdir(D)); X = [k for k in dict.fromkeys(X.split()) if "s_"+k+sf+".json" in ada]
    if not X: return None
    T = [t for t in sorted(semu(D, sf, " ".join(X))) if t[:7] <= bt]; n = len(T); GS = (0, 10); M = {s: [i for i in range(253, n-2) if T[i-s][:7] != T[i-s-1][:7]] for s in GS}; S = sorted({i for v in M.values() for i in v}); pt = {T[i] for i in S}; R = []; DV = {}; aw = {}; HG = {}
    for k in X:
        p = os.path.join(D, "s_"+k+sf+".json"); b = json.load(open(p)); r = ciri((k, [tuple(x) for x in b], T, S, 0))
        if r: HG[k] = Harga(b); DV[k] = bersih(baca(os.path.join(DD, "s_"+k+sf+".json")), HG[k]); aw[k] = o_(b[0][0]); R.append((*r, sisi(b, pt)))
    G = susun(R, DV, aw, HG, T, M, GS); H = {c+"|"+k: rata([ukur(g, k, c) for g in G]) for c in ("semua", "dekat", "gejolak") for k in KL}
    H |= {"acak|"+k: rata([ukur([(t, [(*x, z[4], None) for x, z in zip(q, q0)]) for (t, q), (_, q0) in zip(acak([(t, [x[:4] for x in q]) for t, q in g]), g)], k) for g in G]) for k in KL}
    H |= {"th|"+k: setahun(G[0], k) for k in KL+("SEMUA",)}; return nm, H, len(R), {k: round(f(sum(k in x[1] for x in q) for _, q in G[0])) for k in KL}
def cetak(L, wajib):
    for c in ("semua", "dekat", "gejolak", "acak"):
        for k in KL:
            X = {n: h[c+"|"+k] for n, h in L.items() if len(h[c+"|"+k]) >= 24}
            if not X: continue
            d = rata(X.values()); v = list(d.values()); t = tt(v); nb = sum(f(x.values()) > 0 for x in X.values()); s1, s2 = (f([x for m, x in d.items() if (m < "2016") == b] or [0]) for b in (True, False)); ok = c == "semua" and k != "DEKAT" and t >= 2.6 and nb >= wajib and s1 > 0 and s2 > 0
            print(f"{c:7s} {k:6s} {100*f(v):+.2f}%/bln t {t:+.1f} + di {nb}/{len(X)} | s.d.2015 {100*s1:+.2f} sejak2016 {100*s2:+.2f} | "+" ".join(f"{n[:7]} {100*f(x.values()):+.2f}" for n, x in X.items())+(" LOLOS CARI" if ok else ""))
    Y = {n: {m: h["semua|SEPIPUNCAK"][m]-h["semua|DEKAT"][m] for m in h["semua|SEPIPUNCAK"] if m in h["semua|DEKAT"]} for n, h in L.items()}; Y = {n: y for n, y in Y.items() if len(y) >= 24}; v = list(rata(Y.values()).values()); print(f"SEPIPUNCAK - DEKAT {100*f(v):+.2f}%/bln t {tt(v):+.1f} + di {sum(f(y.values()) > 0 for y in Y.values())}/{len(Y)} |", " ".join(f"{n[:7]} {100*f(y.values()):+.2f}" for n, y in Y.items()))
    for k in ("SEMUA",)+KL:
        X = {n: h["th|"+k] for n, h in L.items() if h["th|"+k] and h["th|SEMUA"]}; print(f"12 bulan {k:6s} untung {f(x[0] for x in X.values()):.0f}% rugi>=30 {f(x[1] for x in X.values()):.0f}% tengah {f(x[2] for x in X.values()):+.1f}% |", " ".join(f"{n[:7]} {x[0]:.0f}/{x[1]:.0f}" for n, x in X.items()))
def pakai(a): k, b, T, S = a; pt = {T[i] for i in S}; r = ciri((k, b, T, S, float(os.environ.get("MIN", 1e9)))); return (*r, sisi(b, pt)) if r else None
def indo(C, FL, J, FB, DD, LL):
    import glob; from datetime import datetime, timedelta, timezone; from uji_irisan import bar_bei
    W = timezone(timedelta(hours=7)); GS = (0, 5, 10, 15); z = json.load(open(J))["chart"]["result"][0]
    T = {datetime.fromtimestamp(t, W).strftime("%Y-%m-%d") for t, x in zip(z["timestamp"], z["indicators"]["quote"][0]["close"]) if x}; ma = max(T); T |= {x["t"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c") and x["t"] > ma}; T = sorted(t for t in T if t > "1998-07"); n = len(T); B = []
    LM = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(FL, "*.json"))}; BR = {os.path.basename(p)[:-10]: p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}
    for k in sorted(set(LM) | set(BR)):
        y = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(BR[k])) if x.get("c")] if k in BR else []; l = [(x[0], x[4], x[5] or 0) for x in json.load(open(LM[k]))["b"] if x[4]] if k in LM else []; l = [x for x in l if not y or x[0] < y[0][0]]
        if y and (not l or .4 < y[0][1]/l[-1][1] < 2.5): y = l+y
        if y or l: B.append((k, y or l))
    BB = [(os.path.basename(p)[:-4], [(x["t"], x["c"], x["v"], x["nl"]) for x in bar_bei(p)]) for p in sorted(glob.glob(os.path.join(FB, "*.csv")))]
    M = {s: [i for i in range(270, n-2) if T[i-s][:7] != T[i-s-1][:7] and T[i] >= "2009"] for s in GS}; S = sorted({i for v in M.values() for i in v}); HY = {k: Harga(b) for k, b in B}; D = {}
    with Pool(3) as pl:
        for nm, X, a0 in (("Y", B, ""), ("BEI", BB, "2021-02-20")):
            X = [(k, b) for k, b in X if b]; R = sorted((x for x in pl.imap_unordered(pakai, [(k, b if nm == "Y" else [(x[0], x[1], x[2], x[3]) for x in b], T, S) for k, b in X], chunksize=12) if x), key=lambda x: x[0]); HG = {k: HY.get(k) or Harga(b) for k, b in X}; DV = {r[0]: bersih(baca(os.path.join(DD, r[0]+".json")), HG[r[0]]) for r in R}
            D[nm] = susun(R, DV, {k: o_(HG[k].t[0]) for k, _ in X}, HG, T, M, GS, a0, 20)
    json.dump({nm: [[(t, [(x[0], sorted(x[1]), *x[2:]) for x in q]) for t, q in g] for g in G] for nm, G in D.items()}, open(os.path.join(os.environ.get("KELUAR", "."), os.environ.get("NAMA", "jn_indo.json")), "w"))
    for k in LL.split(","):
        for c in ("semua", "dekat", "gejolak"):
            E = {nm: [ukur(g, k, c) for g in D[nm]] for nm in D}; t = f(tt(list(e.values())) for e in E["Y"]); m = f(f(e.values()) for e in E["Y"]); ms = [f(f([x for u, x in e.items() if a <= u < b] or [0]) for e in E["Y"]) for a, b in (("2009", "2015"), ("2015", "2020"), ("2020", "2100"))]+[f(f(e.values()) for e in E["BEI"])]; to = []
            for g in D["Y"]:
                pg = None
                for _, q in g:
                    Z = {x[0] for x in q if k in x[1]}
                    if pg: to.append(len(Z-pg)/max(1, len(Z)))
                    pg = Z
            print(f"INDO {c:7s} {k} {100*m:+.2f}%/bln t {t:+.1f} (BEI t {f(tt(list(e.values())) for e in E['BEI']):+.1f}) | masa {' '.join(f'{100*x:+.2f}' for x in ms)} | ganti {100*f(to):.0f}% bersih {100*(m-2*.0067*f(to)):+.2f}", "LOLOS" if c == "semua" and t >= 2 and sum(x > 0 for x in ms) >= 3 else "")
    for nm in D: print("12 bulan", nm, {k: [round(x, 1) for x in setahun([y for g in D[nm] for y in g], k) or []] for k in LL.split(",")+["SEMUA"]})
if __name__ == "__main__":
    if sys.argv[1] == "luar":
        DD, D, kel, OUT = sys.argv[2:6]
        if kel == "merata": B = [(k, sf, " ".join(sorted(p[2:-len(sf+".json")] for p in os.listdir(D) if p.startswith("s_") and p.endswith(sf+".json"))), bt, D, DD) for k, sf, bt in (("Malaysia", ".KL", "2026-11"), ("Taiwan", ".TW", "2026-11"), ("Hong Kong", ".HK", "2026-11"), ("Shenzhen", ".SZ", "2010-02"))]
        elif kel == "utama": B = [(k, sf, X, bt, D, DD) for k, (i, sf, bt, X) in N4.items()]
        else:
            from uji_negara import NG as N1
            from uji_negara2 import NG as N2
            B = [(k, v[1], v[2], "2026-11", D, DD) for k, v in (N1 if kel == "lain1" else N2).items()]
        with Pool(int(os.environ.get("KERJA", 1))) as p: R = [r for r in p.imap_unordered(bursa, B) if r]
        for r in R: print(r[0], r[2], "saham", r[3])
        json.dump({r[0]: r[1] for r in R}, open(OUT, "w"))
    elif sys.argv[1] == "indo": indo(*sys.argv[2:8])
    else:
        cetak(json.load(open(sys.argv[2])), 5)
        if len(sys.argv) > 3: print("\nTAMBAHAN"); L = {}; [L.update(json.load(open(p))) for p in sys.argv[3:]]; cetak(L, 99); print("\nSEMUA BURSA"); L.update(json.load(open(sys.argv[2]))); cetak(L, 99)

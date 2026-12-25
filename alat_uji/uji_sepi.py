# PROTOKOL_jenis.txt (uji tekan SEPI). python uji_sepi.py <jn_1M.json> <jn_3M.json> <jn_10M.json> <folder harga bei> <cache/tgl>
import json, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_fraksi import baca
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5
def ambil(q, a=0, b=.2): L = sorted((x for x in q if x[6] > 0), key=lambda x: (x[6], x[0])); n = len(L); return L[int(a*n+1e-9):int(b*n+1e-9)]
def masa(E):
    """E {Y: [ {bulan: x} per geseran ], BEI: ...} -> 4 masa, t"""
    ms = [f(f([x for u, x in e.items() if a <= u < b] or [0]) for e in E["Y"]) for a, b in (("2009", "2015"), ("2015", "2020"), ("2020", "2100"))]+[f(f(e.values()) for e in E["BEI"])]; return ms, f(tt(list(e.values())) for e in E["Y"])
def lap(nm, H, fn):
    ms, t = masa({k: [{b[:7]: y for b, q in g for y in [fn(q)] if y is not None} for g in G] for k, G in H.items()}); print(f"{nm:26s} masa {' '.join(f'{100*x:+.2f}' for x in ms)} t {t:+.1f}", "LOLOS" if sum(x > 0 for x in ms) >= 3 else "GAGAL"); return ms
def dasar(q, a=0, b=.2): z = ambil(q, a, b); return f(x[3] for x in z)-f(x[3] for x in q)
if __name__ == "__main__":
    H, H3, H10 = (json.load(open(p)) for p in sys.argv[1:4]); FB, C = sys.argv[4:6]; lap("dasar", H, dasar)
    for a, b in ((0, .1), (0, .3), (0, .2), (.2, .4), (.4, .6), (.6, .8), (.8, 1)): lap(f"  bagian {a:.1f}-{b:.1f}", H, lambda q: dasar(q, a, b))
    S = defaultdict(float)
    for g in H["Y"]:
        for t, q in g:
            z = ambil(q); m = f(x[3] for x in q)
            for x in z: S[x[0]] += (x[3]-m)/len(z)
    B = set(sorted(S, key=lambda k: -S[k])[:20]); print("20 penyumbang:", " ".join(sorted(B)), f"= {100*sum(S[k] for k in B)/sum(S.values()):.0f}% dari jumlah; saham pernah masuk {len(S)}, positif {100*sum(v > 0 for v in S.values())/len(S):.0f}%"); lap("S2 tanpa 20 penyumbang", H, lambda q: dasar([x for x in q if x[0] not in B]))
    lap("S3 >=Rp3 M", H3, dasar); lap("S3 >=Rp10 M", H10, dasar)
    E = {}
    for k, G in H.items():
        E[k] = []
        for i, g in enumerate(G):
            w = G[(i+1) % 4]; e = {}; im = {}; u = 0
            for t, q in g:
                while u < len(w) and w[u][0] <= t: u += 1
                if u == len(w): break
                r = {x[0]: x[3] for x in w[u][1]}; z = [r[x[0]] for x in ambil(q) if x[0] in r]
                if len(z) >= 5: e[t[:7]] = f(z)-f(r.values())
            E[k].append(e)
    ms, t = masa(E); print(f"S4 tunda 5 hari            masa {' '.join(f'{100*x:+.2f}' for x in ms)} t {t:+.1f}", "LOLOS" if sum(x > 0 for x in ms) >= 3 else "GAGAL")
    def dua(q): z = {x[0] for x in ambil(q, 0, .4)}; d = [x for x in sorted(q, key=lambda x: (-x[2], x[0]))[:2*len(q)//5] if x[0] in z]; return f(x[3] for x in d)-f(x[3] for x in q) if len(d) >= 5 else None
    lap("sepi 40% & dekat 40%", H, dua); lap("dekat puncak 20%", H, lambda q: f(x[3] for x in sorted(q, key=lambda x: (-x[2], x[0]))[:len(q)//5])-f(x[3] for x in q))
    dp = lambda q: f(x[3] for x in sorted(q, key=lambda x: (-x[2], x[0]))[:len(q)//5])-f(x[3] for x in q)
    def isi(q): z = {x[0] for x in ambil(q, 0, .4)}; return [x for x in sorted(q, key=lambda x: (-x[2], x[0]))[:2*len(q)//5] if x[0] in z]
    S = defaultdict(float)
    for g in H["Y"]:
        for t, q in g:
            z = isi(q); m = f(x[3] for x in q)
            for x in z: S[x[0]] += (x[3]-m)/len(z)
    B = set(sorted(S, key=lambda k: -S[k])[:20]); print(f"SEPIPUNCAK 20 penyumbang = {100*sum(S[k] for k in B)/sum(S.values()):.0f}%"); lap("L3 tanpa 20 penyumbang", H, lambda q: dua([x for x in q if x[0] not in B])); lap("L3 >=Rp3 M", H3, dua); lap("L3 >=Rp10 M", H10, dua); lap("L3 kurang dekat puncak", H, lambda q: dua(q)-dp(q) if dua(q) is not None else None)
    for nm, HH in ((">=3M", H3), (">=10M", H10)): lap("   dekat puncak "+nm, HH, dp)
    E = {}
    for k, G in H.items():
        E[k] = []
        for i, g in enumerate(G):
            w = G[(i+1) % 4]; e = {}; u = 0
            for t, q in g:
                while u < len(w) and w[u][0] <= t: u += 1
                if u == len(w): break
                r = {x[0]: x[3] for x in w[u][1]}; z = [r[x[0]] for x in isi(q) if x[0] in r]
                if len(z) >= 5: e[t[:7]] = f(z)-f(r.values())
            E[k].append(e)
    ms, t = masa(E); print(f"L3 tunda 5 hari            masa {' '.join(f'{100*x:+.2f}' for x in ms)} t {t:+.1f}", "LOLOS" if sum(x > 0 for x in ms) >= 3 else "GAGAL")
    print(f"SEPIPUNCAK di atas saham tengah {100*f(x[3] > md for g in H['Y'] for t, q in g for md in [st.median(y[3] for y in q)] for x in isi(q)):.0f}%")
    if os.environ.get("CEPAT"): sys.exit()
    kn = [x[3] > st.median(y[3] for y in q) for g in H["Y"] for t, q in g for x in ambil(q)]; print(f"di atas saham tengah {100*f(kn):.0f}%")
    T = [x["t"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")]; ix = {t: i for i, t in enumerate(T)}; G = [[(t, q) for t, q in g if t in ix] for g in H["BEI"]]; hs = {T[ix[t]+1] for g in G for t, _ in g}; kk = {x[0] for g in G for _, q in g for x in q}
    with Pool(3) as pl: BO = dict(pl.imap_unordered(baca, [(p, hs) for k in sorted(kk) for p in [os.path.join(FB, k+".csv")] if os.path.exists(p)], chunksize=12))
    for nm, fn in (("SEPI", lambda q: ambil(q)), ("dekat puncak", lambda q: sorted(q, key=lambda x: (-x[2], x[0]))[:len(q)//5]), ("sepi 40% & dekat 40%", lambda q: [x for z in [{x[0] for x in ambil(q, 0, .4)}] for x in sorted(q, key=lambda x: (-x[2], x[0]))[:2*len(q)//5] if x[0] in z])):
        N = []; kt = []; bb = []; gt = []; jm = []
        for g in G:
            pg = set(); n = {}
            for t, q in g:
                d = T[ix[t]+1]; L = [x for x in fn(q) if BO.get(x[0], {}).get(d, (0, 0, 0))[1]]; s = {x[0] for x in L}; bi = 0.0
                if not s: continue
                for x in s-pg: z = BO[x][d]; bi += (z[1]/z[2]-1+.0015)/len(s)
                for x in pg-s: z = BO.get(x, {}).get(d); bi += (.1 if not z or not z[0] else 1-z[0]/z[2]+.0025)/len(pg)
                e = f(x[3] for x in L)-f(x[3] for x in q); n[t[:7]] = 100*(e-bi); kt.append(100*e); bb.append(100*bi); gt.append(len(s-pg)/len(s)); jm.append(len(s)); pg = s
            N.append(n)
        t = f(tt(list(n.values())) for n in N); print(f"S1 {nm:20s} kotor {f(kt):+.2f} biaya {f(bb):.2f} BERSIH {f(f(n.values()) for n in N):+.2f}%/bln t {t:+.1f} | geseran", " ".join(f"{f(n.values()):+.2f}" for n in N), f"| {f(jm):.0f} saham ganti {100*f(gt):.0f}%", "LOLOS" if t >= 2 and all(f(n.values()) > 0 for n in N) else "GAGAL")

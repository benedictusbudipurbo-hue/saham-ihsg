# PROTOKOL_fraksi.txt. python uji_fraksi.py <tm_indo.json> <folder harga bei> <cache/tgl>
import csv, json, os, statistics as st, sys
from multiprocessing import Pool
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5
def baca(a):
    p, hs = a; return os.path.basename(p)[:-4], {r["date"]: (float(r["bid"] or 0), float(r["offer"] or 0), float(r["close"] or 0)) for r in csv.DictReader(open(p)) if r["date"] in hs}
def fr(p): return (1 if p < 200 else 2 if p < 500 else 5 if p < 2000 else 10 if p < 5000 else 25)/p
if __name__ == "__main__":
    H = json.load(open(sys.argv[1]))["BEI"]; G = [H[k] for k in sorted(H, key=int)] if isinstance(H, dict) else H; FB = sys.argv[2]; T = [x["t"] for x in json.load(open(os.path.join(sys.argv[3], "IHSG_15th.json"))) if x.get("c")]; ix = {t: i for i, t in enumerate(T)}
    hs = {d for g in G for t, _ in g for d in (t, T[ix[t]+1])}; kk = {x[0] for g in G for _, q in g for x in q}
    with Pool(3) as pl: BO = dict(pl.imap_unordered(baca, [(p, hs) for k in sorted(kk) for p in [os.path.join(FB, k+".csv")] if os.path.exists(p)], chunksize=12))
    print("saham", len(kk), "ada harga resmi", len(BO)); O = (0, 0, 0)
    def b1(x, t): z = BO.get(x[0], {}).get(t, O); return z[2] > 0 and fr(z[2]) <= .005
    def b2(x, t): z = BO.get(x[0], {}).get(t, O); return z[0] > 0 and z[1] > 0 and z[1]/z[0]-1 <= .0075
    N = {}; K = {}
    for nm, boleh, sangga in (("V0 semula", None, 0), ("F1 fraksi<=0,5%", b1, 0), ("F2 jarak<=0,75%", b2, 0), ("F3 fraksi+penyangga", b1, 1)):
        N[nm] = []; kt = []; bb = []; jm = []; gt = []; pb = []
        for g in G:
            pg = set(); n = {}
            for t, q in g:
                d = T[ix[t]+1]; w = [x for x in q if boleh is None or boleh(x, t)]; u = sorted(w, key=lambda x: (-x[2], x[0])); m = max(3, len(u)//5); pb.append(len(w)/len(q)); u = [x for x in u if x[0] in pg or BO.get(x[0], {}).get(d, O)[1]]
                L = [x for x in u[:2*m] if x[0] in pg][:m] if sangga else []; L += [x for x in u if x not in L][:m-len(L)]; s = {x[0] for x in L}; bi = 0.0
                for x in s-pg: z = BO[x][d]; bi += (z[1]/z[2]-1+.0015)/len(s)
                for x in pg-s: z = BO.get(x, {}).get(d); bi += (.1 if not z or not z[0] else 1-z[0]/z[2]+.0025)/len(pg)
                e = f(x[3] for x in L)-f(x[3] for x in q); n[t[:7]] = 100*(e-bi); kt.append(100*e); bb.append(100*bi); jm.append(len(s)); gt.append(len(s-pg)/len(s)); pg = s
            N[nm].append(n)
        print(f"{nm:20s} kotor {f(kt):+.2f} biaya {f(bb):.2f} BERSIH {f(f(n.values()) for n in N[nm]):+.2f}%/bln (geseran {' '.join(f'{f(n.values()):+.2f}' for n in N[nm])}) | {f(jm):.0f} saham, berganti {100*f(gt):.0f}%, boleh dipilih {100*f(pb):.0f}%"); K[nm] = f(bb)
        if nm[0] == "V": continue
        V = N["V0 semula"]; ds = [[a[m]-b[m] for m in a.keys() & b.keys()] for a, b in zip(N[nm], V)]; M = sorted(set().union(*V)); D = {m: f(a[m]-b[m] for a, b in zip(N[nm], V) if m in a and m in b) for m in M}; x, y = [v for m, v in D.items() if m < "2024"], [v for m, v in D.items() if m >= "2024"]; me = sum(f(z) > 0 for z in ds); t = tt(list(D.values()))
        print(f"     selisih ke V0 {f(D.values()):+.2f} t {t:+.1f} | 2021-23 {f(x):+.2f} 2024-26 {f(y):+.2f} | menang {me}/4 | hemat biaya {K['V0 semula']-K[nm]:.2f} ->", "LOLOS (CALON)" if me == 4 and f(x) > 0 and f(y) > 0 and t >= 2.1 else "HEMAT SAJA (PEMBANDING)" if K["V0 semula"]-K[nm] >= .1 else "TIDAK LOLOS")

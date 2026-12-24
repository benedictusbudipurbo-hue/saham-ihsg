# PROTOKOL_wajar.txt. python uji_wajar.py <cache> <bedah.json> <folder harga bei>
import csv, json, math, os, statistics as st, sys
from multiprocessing import Pool
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5; top = lambda q: sorted(q, key=lambda x: (-x[1], x[0]))[:max(3, len(q)//5)]
LN = {"Thailand": (.61, 3.2), "Malaysia": (.80, 4.8), "Singapura": (.33, 2.0), "India": (-.07, -.4), "Korea": (.23, 1.0), "Taiwan": (.62, 3.5), "Hong Kong": (.29, 1.4), "Turki": (.11, .5), "Brasil": (.12, .5), "Polandia": (.61, 2.5), "Afrika Selatan": (.06, .3)}
def baca(a):
    p, hs = a
    return os.path.basename(p)[:-4], {r["date"]: (float(r["bid"] or 0), float(r["offer"] or 0), float(r["close"] or 0)) for r in csv.DictReader(open(p)) if r["date"] in hs}
def besar(q): return sorted(q, key=lambda x: (-x[3], x[0]))[:80]
def kecil(q): return sorted(q, key=lambda x: (-x[3], x[0]))[80:]
if __name__ == "__main__":
    C, BJ, FB = sys.argv[1:4]; D = json.load(open(BJ)); ln = f(x[0] for x in LN.values()); print(f"rata-rata 11 bursa luar negeri {ln:+.2f}%/bulan")
    def ex(g, pil): return [100*(f(x[4] for x in top(w))-f(x[4] for x in w)) for _, q in g for w in [pil(q)] if len(w) >= 20]
    R = {}
    for nm, dt, a, b in (("2004-11", "Y", "2004", "2012"), ("2012-18", "Y", "2012", "2019"), ("2019-26", "Y", "2019", "2100"), ("BEI 21-26", "BEI", "2021", "2100"), ("2004-26", "Y", "2004", "2100")):
        G = [[(t, q) for t, q in g if a <= t < b] for g in D[dt]]; o = []
        for lb, pil in (("semua", lambda q: q), ("80 besar", besar), ("sisanya", kecil)):
            v = [ex(g, pil) for g in G]
            if min(map(len, v)) < 20: o.append(f"{lb} -"); continue
            m = f(map(f, v)); t = f(map(tt, v)); R[nm, lb] = (m, t); o.append(f"{lb} {m:+.2f} (t {t:+.1f}, n {len(v[0])})")
        print("LA", nm, "|", " | ".join(o), f"| selisih mengecil {100*(R[nm, 'semua'][0]-R[nm, '80 besar'][0])/(R[nm, 'semua'][0]-ln):.0f}%")
    for lb in ("semua", "80 besar"):
        X = {**LN, "Indonesia": R["2004-26", lb]}; y = [m for m, _ in X.values()]; v = [(m/t)**2 for m, t in X.values()]; w = [1/x for x in v]; mu = sum(a*b for a, b in zip(w, y))/sum(w); Q = sum(a*(b-mu)**2 for a, b in zip(w, y)); tau = max(0, (Q-len(y)+1)/(sum(w)-sum(a*a for a in w)/sum(w))); w = [1/(x+tau) for x in v]; mu = sum(a*b for a, b in zip(w, y))/sum(w); se = sum(w)**-.5; B = v[-1]/(v[-1]+tau); print(f"LB {lb}: gabungan 12 bursa {mu:+.2f} (galat {se:.2f}, t {mu/se:.1f}), beda antarbursa sejati {tau**.5:.2f} (Q {Q:.1f}, db {len(y)-1}) | Indonesia mentah {y[-1]:+.2f} -> wajar {B*mu+(1-B)*y[-1]:+.2f}%/bulan")
    T = [x["t"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")]; ix = {t: i for i, t in enumerate(T)}; hs = {T[ix[t]+1] for g in D["BEI"] for t, _ in g}; kk = {x[0] for g in D["BEI"] for _, q in g for x in q}
    with Pool(3) as pl: BO = dict(pl.imap_unordered(baca, [(p, hs) for k in sorted(kk) for p in [os.path.join(FB, k+".csv")] if os.path.exists(p)], chunksize=12))
    for lb, pil in (("semua", lambda q: q), ("80 besar", besar), ("sisanya", kecil)):
        K, N, S, GT = [], [], [], []
        for g in D["BEI"]:
            pg = set(); k, n = [], []
            for t, q in g:
                d = T[ix[t]+1]; w = pil(q); L = [x for x in sorted(w, key=lambda x: (-x[1], x[0])) if x[0] in pg or BO[x[0]].get(d, (0, 0, 0))[1]][:max(3, len(w)//5)]; s = {x[0] for x in L}; bi = 0
                for x in s-pg: z = BO[x][d]; bi += (z[1]/z[2]-1+.0015)/len(s)
                for x in pg-s: z = BO[x].get(d); bi += (.1 if not z or not z[0] else 1-z[0]/z[2]+.0025)/len(pg)
                S += [z[1]/z[0]-1 for x in s for z in [BO[x].get(d)] if z and z[0] and z[1]]; e = f(x[4] for x in L)-f(x[4] for x in w); k.append(100*e); n.append(100*(e-bi)); GT.append(len(s-pg)/len(s)); pg = s
            K.append(f(k)); N.append(n)
        print(f"LC {lb}: kotor {f(K):+.2f} biaya {f(K)-f(map(f, N)):.2f} BERSIH {f(map(f, N)):+.2f}%/bulan geseran {[f'{f(x):+.2f}' for x in N]} t {f(map(tt, N)):+.1f} | jarak beli-jual tengah {100*st.median(S):.2f}% | berganti {100*f(GT):.0f}%/bulan")

# PROTOKOL_kapasitas.txt. python uji_kapasitas.py <cache> <bedah.json> <folder harga bei>
import json, os, statistics as st, sys
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_wajar import baca, kecil
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5; UG = (1, 5, 10, 25, 50, 100, 250, 500, 1000)
if __name__ == "__main__":
    C, BJ, FB = sys.argv[1:4]; D = json.load(open(BJ))["BEI"]; T = [x["t"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")]; ix = {t: i for i, t in enumerate(T)}; hs = {T[ix[t]+1] for g in D for t, _ in g}; kk = {x[0] for g in D for _, q in g for x in q}
    with Pool(3) as pl: BO = dict(pl.imap_unordered(baca, [(p, hs) for k in sorted(kk) for p in [os.path.join(FB, k+".csv")] if os.path.exists(p)], chunksize=12))
    for lb, pil in (("semua", lambda q: q), ("di luar 80 terbesar", kecil)):
        X = []; N = []; nt = []      # per geseran: [(unggul kotor, hasil kotor, biaya tetap, dasar dampak)], dampak = c*akar(uang)*dasar
        for g in D:
            pg = {}; v = []
            for t, q in g:
                d = T[ix[t]+1]; w = pil(q); L = [x for x in sorted(w, key=lambda x: (-x[1], x[0])) if x[0] in pg or BO[x[0]].get(d, (0, 0, 0))[1]][:max(3, len(w)//5)]; s = {x[0]: x for x in L}; bi = da = 0
                for k in s.keys()-pg.keys(): z = BO[k][d]; bi += (z[1]/z[2]-1+.0015)/len(s); da += s[k][2]/s[k][3]**.5/len(s); nt.append(s[k][3])
                for k in pg.keys()-s.keys(): z = BO[k].get(d); bi += (.1 if not z or not z[0] else 1-z[0]/z[2]+.0025)/len(pg); da += pg[k][2]/pg[k][3]**.5/len(pg)
                r = f(x[4] for x in L); v.append((r-f(x[4] for x in w), r, bi, da)); N.append(len(s)); pg = s
            X.append(v)
        kt = f(f(x[0] for x in v) for v in X); bt = f(f(x[2] for x in v) for v in X); ds = f(f(x[3] for x in v) for v in X); print(f"== {lb}: {f(N):.0f} saham, kotor {100*kt:+.2f} biaya tetap {100*bt:.2f}%/bulan, transaksi harian tengah saham yang dibeli Rp{st.median(nt)/1e9:.1f} M (10% terkecil Rp{sorted(nt)[len(nt)//10]/1e9:.1f} M)"); kap = {}
        for c in (.5, 1, 2):
            print(f"  c={c}: uang per saham saat unggul bersih nol Rp{((kt-bt)/(c*ds))**2/1e6:,.0f} jt | bila harapan wajar (kotor 0,59) {'sudah nol/rugi sebelum dampak' if .0059 <= bt else f'Rp{((.0059-bt)/(c*ds))**2/1e6:,.1f} jt'}")
            for u in UG:
                a = (u*1e6)**.5*c; e = [[x[0]-x[2]-a*x[3] for x in v] for v in X]; m = [100*f(y) for y in e]; t = f(map(tt, e)); th = []
                for v in X:
                    k = 1.0
                    for x in v: k *= 1+x[1]-x[2]-a*x[3]
                    th.append(100*(k**(12/len(v))-1))
                if min(m) > 0 and t >= 2: kap[c] = u
                if c == 1: print(f"    Rp{u:5d} jt/saham (total Rp{u*f(N)/1000:6.1f} M; 10 saham Rp{u/100:5.1f} M): dampak {100*a*ds:.2f} bersih {f(m):+.2f}%/bulan t {t:+.1f} terendah {min(m):+.2f} | per tahun {f(th):+.1f}% | pesanan >10% transaksi sehari {100*f(u*1e6 > .1*x for x in nt):.0f}%")
        print("  KAPASITAS per saham (juta):", kap)

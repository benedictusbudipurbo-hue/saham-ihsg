# PROTOKOL_satulot.txt. python uji_satulot.py <perdana.json> <harga bei>
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from datetime import date, timedelta
import uji_modalkecil as U
f = U.f; D = U.D
def jalan(X, bg, M, N, cara, buang=(), biaya=0):
    top = {x["k"] for x in sorted(X, key=lambda x: -x["L"])[:len(X)//5]} if cara == "KEJAM" else set(); A = {}; K = {}; Y = {}; kas = M; U1 = S = 0; lw = 0; d = date(2020, 1, 1)
    for x in X:
        if x["k"] in buang: continue
        lot = x["h"]*100; dp = N if x["S1"] < 0 else 0 if x["k"] in top else 1; A.setdefault((D(x["t"])-timedelta(6)).isoformat(), []).append((N*lot, dp*lot, x["t"], x["jual"], x["L"]))
    while d <= date(2026, 12, 24):
        t = d.isoformat()
        if t[5:] == "01-01": kas -= U1; U1 = S = 0
        for a, b in K.pop(t, []): kas += a; U1 += b
        for kc, isi, tc, tj, u in A.get(t, []):
            if kas < kc: lw += 1; continue
            kas -= kc; b1 = (d+timedelta(1)).isoformat(); K.setdefault(max(tc, b1), []).append((kc-isi-biaya, -biaya)); isi and K.setdefault(max(tj, b1), []).append((isi*(1+u), isi*u))
        r = (bg(t)-.5)/100*.8/365; U1 += kas*r; S += M*r; kas += kas*r; Y[t[:4]] = (U1, S); d += timedelta(1)
    return Y, lw
def tl(nm, X, bg, M, N, cara, **k):
    Y, lw = jalan(X, bg, M, N, cara, **k); d = {y: (a-b)/1e3 for y, (a, b) in Y.items()}; ru = sum(a < 0 for a, _ in Y.values()); r = f(d.values()); ats = sum(v > 0 for v in d.values())
    print(f"{nm:34s} lebih Rp{r:+6.0f} rb/th | > simpanan {ats}/7 rugi {ru} lewat {lw} | "+" ".join(f"{y[2:]}:{v:+.0f}" for y, v in d.items())); return r, ats, ru
if __name__ == "__main__":
    X = U.ipo(*sys.argv[1:3]); bg = U.bunga()
    x = dict(X[0], S1=.1, L=.5, h=100.0, t="2020-03-10", jual="2020-03-12"); Y, _ = jalan([x], lambda t: .5, 1e7, 1, "BURUK"); print("periksa: 1 lot harga 100 untung 50% =", Y["2020"][0], "harap 5000")
    q = sorted(x["h"]*100 for x in X); print("harga 1 lot: tengah Rp", q[len(q)//2], "terbesar Rp", q[-1])
    for N in (1, 2, 3, 5, 10):
        ok = True; T = {x["k"] for x in sorted(X, key=lambda x: -(N if x["S1"] < 0 else 1)*x["h"]*x["L"])[:len(X)//20]}
        for M in (1e7, 5e7): r, a, ru = tl(f"{N} lot KEJAM modal {M/1e6:.0f} jt", X, bg, M, N, "KEJAM"); ok &= a >= 6 and ru == 0 and r >= 100
        for M in (1e7, 5e7): tl(f"{N} lot BURUK modal {M/1e6:.0f} jt", X, bg, M, N, "BURUK"); r, *_ = tl("   tanpa 5% terbaik", X, bg, M, N, "BURUK", buang=T); ok &= r > 0
        print("   ->", "LOLOS" if ok else "tidak lolos")
    print("KEPEKAAN, 1 lot, modal Rp10 juta, BURUK / KEJAM")
    for c in ("BURUK", "KEJAM"):
        for nm, Z in (("jual 3% lebih buruk", [dict(x, L=x["L"]-.03) for x in X]), ("tutup hari pertama", [dict(x, L=x["S1"]) for x in X]), ("separuh ganjil", X[::2]), ("separuh genap", X[1::2])): tl(c+" "+nm, Z, bg, 1e7, 1, c)
        tl(c+" biaya Rp5.000 per IPO", X, bg, 1e7, 1, c, biaya=5000)

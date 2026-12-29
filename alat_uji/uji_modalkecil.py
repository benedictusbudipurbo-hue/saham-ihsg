# PROTOKOL_modalkecil.txt. python uji_modalkecil.py <perdana.json> <harga bei>
import csv, json, os, statistics as st, sys
from datetime import date, timedelta
f = st.fmean; F = lambda x: float(x or 0); D = date.fromisoformat; SINI = os.path.dirname(os.path.abspath(__file__))
def ipo(p, hb):
    X = json.load(open(p))
    for x in X:
        g = 1; pc = None; x["L"] = None; R = [r for r in csv.DictReader(open(os.path.join(hb, x["k"]+".csv"))) if F(r["close"])][:120]
        for r in R:
            pv = F(r["previous"])
            if pc and pv and abs(pv/pc-1) > .001: g *= pc/pv
            pc = F(r["close"])
            if not F(r["volume"]) or F(r["high"]) == F(r["low"]) and (pc > pv or pc < pv and not F(r["bid"])): continue
            x["L"] = F(r["value"])/F(r["volume"])*g/x["h"]*.99*.9975-1; x["jual"] = r["date"]; break
        if x["L"] is None: x["L"] = pc*g/x["h"]*.8-1; x["jual"] = R[-1]["date"]
    return X
def tender(hb):
    O = []
    for e in csv.DictReader(open(os.path.join(SINI, "tender_wajib.csv"))):
        h = float(e["harga"]); fl = os.path.join(hb, e["kode"]+".csv")
        if not os.path.exists(fl): continue
        R = [(r["date"], F(r["bid"]), F(r["offer"]), F(r["value"]), F(r["close"])) for r in csv.DictReader(open(fl))]; T = [r[0] for r in R]; i = next((q for q, t in enumerate(T) if t >= e["awal"]), None); j = max((q for q, t in enumerate(T) if t <= e["akhir"]), default=0)-3
        if i is None: continue
        for q in range(i, j):
            d, b, o, v, c = R[q]
            if o and v >= 5e7 and o <= h:
                ps = (R[j][1] or R[j][4]*.93)*.9975; tn = ps <= h*.996; O.append((d, (D(e["akhir"])+timedelta(12)).isoformat() if tn else T[j], min(.02, max(ps, h*.996)/(o*1.0015)-1), e["kode"])); break
    return O
def bunga():
    r = sorted((x["tanggal"], float(x["suku_bunga"])) for x in csv.DictReader(open(os.path.join(SINI, "..", "suku_bunga.csv"), encoding="utf-8")) if x["bank"] == "BI"); return lambda t: next(b for a, b in reversed(r) if a <= t)
def jalan(X, TW, bg, M, psn=1e6, cara="BURUK", simp=1, buang=(), pakai="IT"):
    """-> {tahun: (untung rupiah, simpanan saja)}, jumlah IPO dilewati"""
    A = {}; lewat = 0
    for x in X:
        if x["k"] in buang or "I" not in pakai: continue
        lot = x["h"]*100; q = max(1, psn//lot); penuh = x["S1"] < 0 if cara == "BURUK" else not x["ramai"]; dp = q if penuh else min(q, 1 if cara == "BURUK" else 3); A.setdefault((D(x["t"])-timedelta(6)).isoformat(), []).append(("I", q*lot, dp*lot, x["t"], x["jual"], x["L"]))
    if "T" in pakai: [A.setdefault(d, []).append(("T", M*.25, M*.25, d, z, u)) for d, z, u, _ in TW]
    kas = M; K = {}; Y = {}; d = date(2020, 1, 1); U = S = 0
    while d <= date(2026, 12, 24):
        t = d.isoformat()
        if t[5:] == "01-01": kas -= U; U = S = 0
        for x in K.pop(t, []): kas += x[0]; U += x[1]
        for jn, kunci, isi, tc, tj, u in A.get(t, []):
            if kas < kunci: lewat += 1; continue
            kas -= kunci; K.setdefault(max(tc, (d+timedelta(1)).isoformat()), []).append((kunci-isi, 0)) if kunci > isi else None; K.setdefault(max(tj, (d+timedelta(1)).isoformat()), []).append((isi*(1+u), isi*u))
        r = simp*(bg(t)-.5)/100*.8/365; U += kas*r; S += M*r; kas += kas*r; Y[t[:4]] = (U, S); d += timedelta(1)
    return Y, lewat
if __name__ == "__main__":
    X = ipo(*sys.argv[1:3]); TW = tender(sys.argv[2]); bg = bunga(); top = {x["k"] for x in sorted(X, key=lambda x: -min(3, max(1, 1e6//(x["h"]*100)))*x["h"]*x["L"])[:len(X)//20]}
    print("IPO", len(X), "tender", len(TW), "rata tender %+.2f%%" % (100*f(x[2] for x in TW)))
    # periksa alat: tanpa peluang = simpanan persis
    Y, _ = jalan(X, TW, bg, 1e7, pakai=""); print("periksa: tanpa peluang", all(abs(a/b-1) < .04 for a, b in Y.values()), {y: round(a/1e5, 2) for y, (a, b) in Y.items()})
    def tl(nm, M, **k):
        Y, lw = jalan(X, TW, bg, M, **k); u = {y: 100*a/M for y, (a, b) in Y.items()}; s = {y: 100*b/M for y, (a, b) in Y.items()}
        print(f"{nm:34s} untung {f(u.values()):+6.2f}%/th simpanan {f(s.values()):+.2f} lebih {f(u[y]-s[y] for y in u):+6.2f} (Rp{f(a-b for a, b in Y.values())/1e6:+.2f} jt/th) | tahun > simpanan {sum(u[y] > s[y] for y in u)}/7 rugi {sum(v < 0 for v in u.values())} lewat {lw} | "+" ".join(f"{y[2:]}:{u[y]:+.1f}" for y in u))
    for M in (5e6, 1e7, 2.5e7, 5e7, 1e8):
        print(f"MODAL Rp{M/1e6:.0f} juta"); tl(" BURUK", M); tl(" BURUK tanpa 5% IPO terbaik", M, buang=top); tl(" SEDANG", M, cara="SEDANG")
    M = 1e7; print("KETERANGAN, modal Rp10 juta"); tl(" hanya IPO, BURUK", M, pakai="I"); tl(" hanya tender", M, pakai="T"); tl(" pesan Rp2 jt BURUK", M, psn=2e6); tl(" pesan Rp5 jt BURUK", M, psn=5e6); tl(" simpanan 0% BURUK", M, simp=0)
    print("IPO per tahun", {y: sum(x["t"][:4] == y for x in X) for y in sorted({x["t"][:4] for x in X})})

# PROTOKOL_kalender_luar.txt. python uji_kalender_luar.py jalur <folder harga> <utama|lain1|lain2> <keluar.json> | nilai <A.json> <B1.json,B2.json> <folder indeks>
import json, math, os, statistics as st, sys
from collections import defaultdict
from datetime import date
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 2 else 0
def jalur(a):
    nm, sf, X, bt, D = a; Z = defaultdict(list)
    for k in dict.fromkeys(X.split()):
        p = os.path.join(D, "s_"+k+sf+".json")
        if os.path.exists(p):
            b = json.load(open(p))
            for x, y in zip(b, b[1:]):
                if .6 < y[1]/x[1] < 1.6: Z[y[0]].append(math.log(y[1]/x[1]))
    return nm, [(t, f(v)) for t, v in sorted(Z.items()) if len(v) >= 20 and t[:7] <= bt]
def ramadan(y):
    """tahun hijriah y -> (awal, akhir) ordinal; kalender hitungan"""
    j = lambda m, d: d+math.ceil(29.5*(m-1))+(y-1)*354+(3+11*y)//30+1948439; return j(9, 1)-1721425+1, j(10, 1)-1721425
RM = [ramadan(y) for y in range(1395, 1450)]
def ukur(R):
    """R [(tgl, gerak log)] -> {pola: {tahun: selisih}}, {pola: (naik, n, naik lain, n lain)}"""
    B = defaultdict(list); [B[t[:7]].append((t, r)) for t, r in R]; ms = [m for m in sorted(B)[1:-1] if len(B[m]) >= 12]; ak = {m: sum(r for _, r in B[m][-5:]) for m in ms}; Y = defaultdict(dict); [Y[m[:4]].__setitem__(m[5:], x) for m, x in ak.items()]; o = defaultdict(dict); P = {}
    for y, d in Y.items():
        L = [x for m, x in d.items() if m not in ("12",)]; L2 = [x for m, x in d.items() if m not in ("12", "02")]
        if "12" in d and len(L) >= 8: o["K1"][y] = d["12"]-f(L)
        if "02" in d and len(L2) >= 8: o["K2"][y] = d["02"]-f(L2)
    ln = [x for m, x in ak.items() if m[5:] not in ("02", "12")]
    for k, b in (("K1", "12"), ("K2", "02")): v = [x for m, x in ak.items() if m[5:] == b]; P[k] = (sum(x > 0 for x in v), len(v), sum(x > 0 for x in ln), len(ln))
    T = defaultdict(lambda: ([], [])); H = defaultdict(lambda: ([], [])); Q = defaultdict(lambda: ([], []))
    for m in ms:
        for i, (t, r) in enumerate(B[m]): T[t[:4]][0 if i < 3 or i == len(B[m])-1 else 1].append(r); H[str(int(t[:4])+(t[5:7] >= "11"))][0 if t[5:7] >= "11" or t[5:7] <= "04" else 1].append(r); x = date.fromisoformat(t).toordinal(); Q[t[:4]][0 if any(a <= x <= b for a, b in RM) else 1].append(r)
    for k, Z, a, b, n in (("K3", T, 30, 100, 1), ("K4", H, 90, 90, 125), ("K5", Q, 12, 100, 21)):
        for y, (u, v) in Z.items():
            if len(u) >= a and len(v) >= b: o[k][y] = n*(f(u)-f(v))
    return {k: dict(v) for k, v in o.items()}, P
if __name__ == "__main__":
    if sys.argv[1] == "jalur":
        D, kel, OUT = sys.argv[2:5]
        if kel == "utama":
            from uji_luar import N4
            B = [(k, sf, X, bt, D) for k, (i, sf, bt, X) in N4.items()]
        else:
            from uji_negara import NG as N1
            from uji_negara2 import NG as N2
            B = [(k, v[1], v[2], "2026-11", D) for k, v in (N1 if kel == "lain1" else N2).items()]
        R = [jalur(b) for b in B]; json.dump({k: v for k, v in R if len(v) > 500}, open(OUT, "w")); print({k: len(v) for k, v in R})
    else:
        LA = json.load(open(sys.argv[2])); LB = {}; [LB.update(json.load(open(p))) for p in sys.argv[3].split(",")]; LC = {}; DI = sys.argv[4]; buang = ("EGX30", "CASE30", "GNRI", "TASI", "VNINDEX", "000001", "399001", "SET", "KLSE", "STI", "NSEI", "BSESN", "KS11", "TWII", "HSI", "XU100", "BVSP", "WIG20", "J203")
        for p in sorted(os.listdir(DI)):
            b = json.load(open(os.path.join(DI, p))); n = p.replace(".json", "").strip("_").split(".")[0]
            if n not in buang and isinstance(b, list) and len(b) > 2000: LC[n] = [(y[0], math.log(y[1]/x[1])) for x, y in zip(b, b[1:]) if x[1] and y[1] and .7 < y[1]/x[1] < 1.4 and y[0][:7] <= "2026-11"]
        U = {g: {k: ukur(v) for k, v in L.items()} for g, L in (("A", LA), ("B", LB), ("C", LC))}; print("indeks C:", " ".join(f"{k}({v[0][0][:4]})" for k, v in LC.items()))
        for k, a, sat in (("K1", 1, 100), ("K2", -1, 100), ("K3", 1, 1e4), ("K4", 1, 100), ("K5", 1, 100)):
            tot = {}
            for g in "ABC":
                X = {n: u[0][k] for n, u in U[g].items() if len(u[0].get(k, {})) >= 4 and (k != "K5" or n in ("Mesir", "Arab Saudi", "Qatar", "Malaysia", "Turki"))}
                if not X: continue
                tot.update({(g, n): x for n, x in X.items()}); Z = defaultdict(list); [Z[y].append(x) for d in X.values() for y, x in d.items()]; d = [f(v) for _, v in sorted(Z.items())]; pr = [U[g][n][1].get(k) for n in X] if k in ("K1", "K2") else []
                print(f"{k} {g} {sat*f(d):+.2f} t {tt(d):+.1f} searah {sum(a*f(x.values()) > 0 for x in X.values())}/{len(X)}", (f"| naik {100*sum(p[0] for p in pr)/sum(p[1] for p in pr):.0f}% dari {sum(p[1] for p in pr)} (bulan lain {100*sum(p[2] for p in pr)/sum(p[3] for p in pr):.0f}%)" if pr else ""), "|", " ".join(f"{n[:7]} {sat*f(x.values()):+.2f}" for n, x in X.items()) if g != "C" else "")
            Z = defaultdict(list); [Z[y].append(x) for d in tot.values() for y, x in d.items()]; W = sorted(Z.items()); d = [f(v) for _, v in W]; h = len(d)//2; q = [n for (g, n) in tot if g == "A"]; na = sum(a*f(tot[("A", n)].values()) > 0 for n in q); s = sum(a*f(x.values()) > 0 for x in tot.values()); t = tt(d); hv = (f(d[:h]), f(d[h:])); ok = a*t >= 2.6 and all(a*x > 0 for x in hv) and (s >= 4 if k == "K5" else na >= 5)
            print(f"{k} GABUNGAN {sat*f(d):+.2f} t {t:+.1f} ({W[0][0]}-{W[-1][0]}, {len(d)} tahun) paruh {sat*hv[0]:+.2f}/{sat*hv[1]:+.2f} searah {s}/{len(tot)}, A {na}/{len(q)} | tahun searah {100*sum(a*x > 0 for x in d)/len(d):.0f}%", "LOLOS" if ok else "tidak lolos", "\n")

# PROTOKOL_pasangan.txt. python uji_pasangan.py luar <negara4> <emas> | indo <jkse_lama> <cache/tgl> <emas>
import json, math, os, statistics as st, sys
from collections import defaultdict
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
f = st.fmean; CR = ("A", "D", "E", "U", "T")
def bulan(b, n=5):
    Z = defaultdict(list); [Z[t[:7]].append(c) for t, c in b]; return {t: st.median(v[-n:]) for t, v in Z.items()}
def ambil(D, s): return bulan(json.load(open(os.path.join(D, s+".json"))))
def ukur(r):
    v = pk = 1.0; dd = 0
    for x in r: v *= 1+x; pk = max(pk, v); dd = min(dd, v/pk-1)
    return 100*(v**(12/len(r))-1), 100*dd, 100*min(math.prod(1+x for x in r[i:i+12])-1 for i in range(len(r)-11))
def susun(R, c, ks, bs):
    """R = [(saham, emas, dolar)] per bulan"""
    W = {"A": (1, 0, 0, 0), "D": (.5, 0, 0, .5), "E": (.5, .5, 0, 0), "U": (.5, 0, .5, 0), "T": (.5, .25, 0, .25)}[c]; o = []; w = W; B = (bs, .01, .01, 0)
    for x in R: g = sum(b*abs(p-q) for b, p, q in zip(B, W, w)); r = (*x, ks/12); z = [p*(1+y) for p, y in zip(W, r)]; s = sum(z); o.append(s*(1-g)-1); w = [y/s for y in z]
    return o
def data(I, D, kurs, a0, a1="2100"):
    E = ambil(D, "GC_F"); K = ambil(D, kurs); M = [t for t in sorted(I) if t in E and t in K and a0 <= t <= a1]; return M[1:], [(I[y]/I[x]-1, E[y]*K[y]/(E[x]*K[x])-1, K[y]/K[x]-1) for x, y in zip(M, M[1:])]
def nilai(nm, R, ks, bs, cetak=True):
    U = {c: ukur(susun(R, c, ks, bs)) for c in CR}; q = sorted(R)[:max(3, len(R)//10)]; h = [(f(x[j] for x in q), f(x[j] for x in R)) for j in (1, 2)]; Z = [(x[0], x[1]-h[0][1]+ks/12, x[2]-h[1][1]+ks/12) for x in R]; N = {c: ukur(susun(Z, c, ks, bs)) for c in "EUT"}
    if cetak: print(f"{nm:20s} {len(R)} bln |", " | ".join(f"{c} {U[c][0]:+.1f}/{U[c][1]:.0f}/{U[c][2]:.0f}" for c in CR), f"| bulan saham terburuk ({100*f(x[0] for x in q):+.0f}%): emas {100*h[0][0]:+.1f} (biasa {100*h[0][1]:+.1f}) dolar {100*h[1][0]:+.1f} ({100*h[1][1]:+.1f}) | kenaikan disamakan: E {N['E'][0]:+.1f}/{N['E'][1]:.0f} U {N['U'][0]:+.1f}/{N['U'][1]:.0f} T {N['T'][0]:+.1f}/{N['T'][1]:.0f}")
    return U, h, N
if __name__ == "__main__":
    print("%/tahun / terdalam / 12 bulan terburuk")
    if sys.argv[1] == "luar":
        from uji_luar import N4
        from uji_negara import semu
        D, FE = sys.argv[2:4]; ada = set(os.listdir(D)); V = []
        for nm, (_, sf, bt, L) in N4.items(): I = semu(D, sf, " ".join(k for k in dict.fromkeys(L.split()) if "s_"+k+sf+".json" in ada)); I = {t[:7]: I[t] for t in sorted(I)}; V.append(nilai(nm, data(I, FE, {".VN": "VND_X", ".SS": "CNY_X", ".CA": "EGP_X", "-N0000.CM": "LKR_X", ".SR": "SAR_X", ".QA": "QAR_X"}[sf], "2004-01", bt)[1], 0, .003))
        for c, j, l in (("E", 0, "emas"), ("U", 1, "dolar")): a = sum(u[c][1] > u["D"][1] for u, _, _ in V); b = sum(h[j][0] > h[j][1] for _, h, _ in V); print(f"{l}: lebih dangkal dari D {a}/6, di bulan terburuk di atas biasanya {b}/6 | kenaikan disamakan lebih dangkal {sum(n[c][1] > u['D'][1] for u, _, n in V)}/6", "LOLOS" if a >= 5 and b >= 5 else "TIDAK")
    else:
        from uji_porsi import ihsg
        I = ihsg(*sys.argv[2:4]); I = {t[:7]: I[t] for t in sorted(I)}; M, R = data(I, sys.argv[4], "IDR_X", "2001-12"); print(M[0], M[-1], "kurs/emas lompatan bulanan terbesar", f"{100*max(abs(x[2]) for x in R):.0f}% {100*max(abs(x[1]) for x in R):.0f}%"); nilai("Indonesia", R, .04, .0067); [nilai(f"  {a}-{b}", [x for t, x in zip(M, R) if a <= t < b], .04, .0067) for a, b in (("2002", "2009"), ("2009", "2015"), ("2015", "2021"), ("2021", "2100"))]

# PROTOKOL_porsi.txt. python uji_porsi.py luar <negara4> | tabel <jkse_lama> <cache/tgl> [V]
import json, math, os, statistics as st, sys
from datetime import datetime, timedelta, timezone
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
f = st.fmean
def porsi(T, c):
    r = [0.0]+[math.log(y/x) for x, y in zip(c, c[1:])]; M = [i for i in range(61, len(T)-1) if T[i][:7] != T[i-1][:7]]; G = [st.pstdev(r[i-59:i+1]) for i in M]; o = []
    for n, i in enumerate(M):
        h = G[max(0, n-36):n]
        if len(h) >= 12: o.append((i, min(1, max(.25, round(4*st.median(h)/G[n])/4))))
    return o
def jalan(c, W, bs, ks, T=None):
    """W = [(i, porsi)], porsi berlaku dari tutup i+1 s.d. tutup i'+1; harian; -> deret nilai"""
    v = 1.0; V = [1.0]; sh = 0.0; J = [i for i, _ in W]+[len(c)-2]
    for n, (i, w) in enumerate(W):
        a = i+1; v *= 1-bs*abs(w-sh); s, u = v*w, v*(1-w)
        for d in range(a+1, J[n+1]+2): s *= c[d]/c[d-1]; u *= 1+ks/245; V.append(s+u)
        v = s+u; sh = s/v
    return V
def ukur(V):
    pk = 0; dd = 0
    for x in V: pk = max(pk, x); dd = min(dd, x/pk-1)
    return 100*(V[-1]**(245/len(V))-1), 100*dd
def nilai(T, c, bs, ks):
    P = porsi(T, c); m = f(w for _, w in P); a = ukur(jalan(c, P, bs, ks)); k = ukur(jalan(c, [(i, m) for i, _ in P], bs, ks)); w = [x for _, x in P]; n = len(w)
    g = [ukur(jalan(c, [(i, w[(z+s) % n]) for z, (i, _) in enumerate(P)], bs, ks))[1] for s in range(6, n-5, 5)]
    return m, a, k, 100*f(x < a[1] for x in g), P
def cetak(nm, z): m, a, k, g, _ = z; print(f"{nm:20s} porsi rata-rata {100*m:.0f}% | V {a[0]:+.1f}/{a[1]:.0f} | K tetap {k[0]:+.1f}/{k[1]:.0f} | menyusut {100*(1-a[1]/k[1]):.0f}% | lebih dangkal dari {g:.0f}% deret geser")
def ihsg(J, C):
    z = json.load(open(J))["chart"]["result"][0]; W = timezone(timedelta(hours=7)); I = {datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"): c for t, c in zip(z["timestamp"], z["indicators"]["quote"][0]["close"]) if c}; I.update({x["t"]: x["c"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")}); return I
if __name__ == "__main__":
    if sys.argv[1] == "luar":
        from uji_luar import N4
        from uji_negara import semu
        D = sys.argv[2]; ada = set(os.listdir(D)); U = []
        for nm, (_, sf, bt, L) in N4.items(): I = semu(D, sf, " ".join(k for k in dict.fromkeys(L.split()) if "s_"+k+sf+".json" in ada)); T = [t for t in sorted(I) if t[:7] <= bt]; U.append(nilai(T, [I[t] for t in T], .003, 0)); cetak(nm, U[-1])
        a = sum(u[1][1] > u[2][1] for u in U); s = f(1-u[1][1]/u[2][1] for u in U); h = sum(u[1][0] >= u[2][0]-.5 for u in U); g = f(u[3] for u in U); print(f"lebih dangkal {a}/6, menyusut {100*s:.0f}%, hasil tidak kalah {h}/6, lawan geser {g:.0f}%", "LOLOS" if a >= 5 and s >= .15 and h >= 5 and g >= 80 else "TIDAK")
    else:
        I = ihsg(*sys.argv[2:4]); T = [t for t in sorted(I)]; print("IHSG", T[0], T[-1], len(T), "lompatan terbesar", max(abs(I[b]/I[a]-1) for a, b in zip(T, T[1:]))); X = [t for t in T if t >= "1994-12"]; c = [I[t] for t in X]; M = [i for i in range(1, len(X)-1) if X[i][:7] != X[i-1][:7]]
        for w in (.25, .5, .75, 1):
            V = jalan(c, [(i, w) for i in M], .0067, .04); u = ukur(V); y = [V[i]/V[i-245]-1 for i in range(245, len(V))]; z = [V[i]/V[i-1225]-1 for i in range(1225, len(V), 20)]; print(f"{100*w:.0f}% saham: {u[0]:+.1f}%/th terdalam {u[1]:.0f}% | setahun terburuk {100*min(y):.0f}% | masa 5 tahun rugi {100*f(x < 0 for x in z):.0f}% | sejak 2012", "%+.1f/%.0f" % ukur(jalan(*(lambda c2, M2: (c2, [(i, w) for i in M2]))([I[t] for t in X if t >= "2012"], [i for i, t in enumerate([t for t in X if t >= "2012"]) if 0 < i < sum(t >= "2012" for t in X)-1 and t[:7] != [t for t in X if t >= "2012"][i-1][:7]]), .0067, .04)))
        if len(sys.argv) > 4:
            Y = [t for t in T if t >= "1991"]; z = nilai(Y, [I[t] for t in Y], .0067, .04); cetak("Indonesia 1991+", z); Y = [t for t in T if t >= "1993-10"]; cetak("Indonesia 1995-2026", nilai(Y, [I[t] for t in Y], .0067, .04))
            for a, b in (("1995", "2004"), ("2004", "2012"), ("2012", "2019"), ("2019", "2100")): t0 = str(int(a)-2)+"-10"; Y = [t for t in T if t0 <= t < b]; cetak(f"  {a}-{b}", nilai(Y, [I[t] for t in Y], .0067, .04))

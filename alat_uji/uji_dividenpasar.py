# PROTOKOL_dividenpasar.txt. python uji_dividenpasar.py <etf> <jkse_lama> <cache/tgl> <tm_indo.json>
import json, os, statistics as st, sys
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
import uji_rencana_utuh as RU
from uji_porsi import ihsg, jalan, ukur
f = st.fmean; th = lambda a, b, n: 100*((b/a)**(245/n)-1)
if __name__ == "__main__":
    E, J, C, TM = sys.argv[1:5]; ab = lambda s: json.load(open(os.path.join(E, s+".json")))["b"]; L = []
    for s in ("EIDO", "IDX"):
        b = ab(s); n = len(b); r = lambda x, y: 100*(((y[2]/x[2])/(y[1]/x[1]))**(252/(b.index(y)-b.index(x)))-1); L.append(r(b[0], b[-1])); h = n//2; print(s, b[0][0], f"dividen {L[-1]:.2f}%/th (paruh awal {r(b[0], b[h]):.2f}, akhir {r(b[h], b[-1]):.2f})")
    d = f(L)/100; print(f"d = {100*d:.2f}%/th"); I = ihsg(J, C); T = sorted(I)
    for dv in (0, d, d+.01):
        print(f"== dividen {100*dv:.2f}%")
        for a0 in ("1994-12", "2012"):
            X = [t for t in T if t >= a0]; c = [I[t]*(1+dv)**(i/245) for i, t in enumerate(X)]; M = [i for i in range(1, len(X)-1) if X[i][:7] != X[i-1][:7]]; o = []
            for w in (.25, .5, .75, 1): V = jalan(c, [(i, w) for i in M], .0067, .04); u = ukur(V); z = [V[i]/V[i-1225]-1 for i in range(1225, len(V), 20)]; o.append(f"{100*w:.0f}%: {u[0]:+.1f}/{u[1]:.0f} rugi 5th {100*f(x < 0 for x in z):.0f}%")
            print(" sejak", a0, " | ".join(o))
        H = json.load(open(TM))
        for nm in ("Y", "BEI"):
            G = [[(t, [x[:3]+[x[3]+dv/12]+x[4:] for x in q]) for t, q in g] for g in H[nm].values()]; print(f"  rencana utuh wajar {nm}:", " | ".join(f"{100*p:.0f}% {f(z[0] for z in Z):+.1f}/{f(z[1] for z in Z):.0f} kalah simpanan 5th {f(z[5] for z in Z):.0f}%" for p in (.25, .5, .75, 1) for Z in [[RU.ukur(RU.deret(g, True, p, True)[0]) for g in G]]))
    print("== ETF lokal")
    LQ = {x[0]: x[1] for x in ab("_JKLQ45")}
    for s, B, l in (("R-LQ45X.JK", LQ, "LQ45"), ("XIIT.JK", I, "IHSG")):
        b = ab(s); K = [x for x in b if x[0] in B]; n = len(K); u = st.median(x[2]/B[x[0]] for x in K[:20]); v = st.median(x[2]/B[x[0]] for x in K[-20:]); e = 100*((v/u)**(245/n)-1); print(f"{s} {K[0][0]}..{K[-1][0]} lawan {l}: {e:+.2f}%/th | hasil ETF {th(K[0][2], K[-1][2], n):+.1f}%/th indeks {th(B[K[0][0]], B[K[-1][0]], n):+.1f} | tanpa transaksi {100*f(x[3] == 0 for x in b):.0f}% hari (setahun terakhir {100*f(x[3] == 0 for x in b[-245:]):.0f}%) | nilai transaksi tengah setahun terakhir Rp{st.median(x[1]*x[3] for x in b[-245:])/1e6:.1f} jt")

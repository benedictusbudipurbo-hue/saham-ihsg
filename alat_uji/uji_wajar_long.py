# PROTOKOL_wajar_long.txt. python uji_wajar_long.py <tm_luarbaris.json> <tm_indo.json> <folder 2000> [folder merata]
import json, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_2000 import bursa
from uji_wajar import LN
import uji_rencana_utuh as RU
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5
def deret(GG):
    """daftar geseran -> {bulan: selisih 20% terdekat puncak}"""
    o = defaultdict(list)
    for g in GG:
        for t, q in g: L = sorted(q, key=lambda x: (-x[2], x[0]))[:max(3, len(q)//5)]; o[t[:7]].append(100*(f(x[3] for x in L)-f(x[3] for x in q)))
    return {m: f(v) for m, v in o.items()}
def DL(X, nm):
    y = [m for m, _ in X.values()]; v = [s*s for _, s in X.values()]; w = [1/x for x in v]; mu = sum(a*b for a, b in zip(w, y))/sum(w); Q = sum(a*(b-mu)**2 for a, b in zip(w, y)); tau = max(0, (Q-len(y)+1)/(sum(w)-sum(a*a for a in w)/sum(w))); w = [1/(x+tau) for x in v]; mu = sum(a*b for a, b in zip(w, y))/sum(w); se = sum(w)**-.5; yi, si = X["Indonesia"]; B = si*si/(si*si+tau); h = B*mu+(1-B)*yi; sh = ((1-B)*si*si+B*B*se*se)**.5
    print(f"{nm}: gabungan {mu:+.2f} (t {mu/se:+.1f}), beda antarbursa {tau**.5:.2f}, Indonesia uji {yi:+.2f} -> WAJAR {h:+.2f} (90%: {h-1.645*sh:+.2f}..{h+1.645*sh:+.2f})"); return h
if __name__ == "__main__":
    from ambil_2000 import B as DF
    L = json.load(open(sys.argv[1])); H = json.load(open(sys.argv[2]))
    with Pool(3) as p: P = {r[0]: {m: 100*x for m, x in r[1].items()} for r in p.map(bursa, [(sys.argv[3], k, *v) for k, v in DF.items()], chunksize=1)}
    ang = lambda d: (f(d.values()), f(d.values())/tt(list(d.values()))); ind = ang(deret(H["Y"].values() if isinstance(H["Y"], dict) else H["Y"])); X = {}
    for k, v in L.items():
        d = deret(v.values() if isinstance(v, dict) else v); a = "Tiongkok" if k.startswith("Tiongkok") else k; n0 = len(d)
        for m, x in P.get(a, {}).items(): d.setdefault(m, x)
        X[a] = ang(d); print(f"  {a:12s} {X[a][0]:+.2f} t {X[a][0]/X[a][1]:+.1f} | {len(d)} bulan ({len(d)-n0} sebelum 2005) {min(d)}..{max(d)}")
    if len(sys.argv) > 4:      # putaran 63: Shenzhen dari contoh merata
        import uji_merata as UM
        X["Shenzhen"] = ang(UM.dekat((sys.argv[4], *UM.KD["Shenzhen"], "2005", "2010-03"))[0]); print("  Shenzhen     %+.2f" % X["Shenzhen"][0])
    lama = {k: (m, abs(m/t)) for k, (m, t) in LN.items()}; gb = {}
    for k, (m, s) in lama.items(): m2, s2 = ang(P[k]); w, u = s**-2, s2**-2; gb[k] = ((m*w+m2*u)/(w+u), (w+u)**-.5)
    DL({**lama, "Indonesia": ind}, "S0 cara lama"); a = DL({**X, "Malaysia": ang(P["Malaysia"]), "Indonesia": ind}, "S1 tanpa short"); b = DL({**gb, **X, "Indonesia": ind}, "S2 semua"); DL({**X, "Indonesia": ind}, "   (S1 tanpa Malaysia)")
    h = round(min(a, b), 2); print("harapan wajar baru", h, "-> GANTI" if .59-h >= .10 else "-> 0,59 bertahan")
    for w in (.59, h):
        RU.W = w/100
        for nm in ("Y", "BEI"):
            G = [[(t, [x[:3]+[x[3]+.0219/12]+x[4:] for x in q]) for t, q in g] for g in H[nm].values()]; print(f" rencana wajar {w} {nm}:", " | ".join(f"{100*p:.0f}% {f(z[0] for z in Z):+.1f}/{f(z[1] for z in Z):.0f} kalah simpanan 5th {f(z[5] for z in Z):.0f}% semua saham {f(RU.ukur(RU.deret(g, False, p, False)[0])[0] for g in G):+.1f}" for p in (.25, .5, .75, 1) for Z in [[RU.ukur(RU.deret(g, True, p, True)[0]) for g in G]]))

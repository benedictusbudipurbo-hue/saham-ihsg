# PROTOKOL_pemimpin.txt uji tekan C1. python uji_pemimpin_tekan.py <simpanan.pkl> luar|indo|bei <argumen uji_pemimpin>   (data disimpan supaya ulangan cepat)
import os, pickle, sys, statistics as st
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import tt, f
import uji_pemimpin as U
def jalan(nm, G, bt=.3, h=1, sar=None, vol=False, tengah=False, arah=None, rinci=False):
    a = st.median if tengah else f; J = sorted(q for q, w in G.items() if f(x[4][0] <= .5 for x in w) >= bt); lalu = {}; E = defaultdict(list); hj = defaultdict(list); HA = []; P = defaultdict(list)
    for m, t in J:
        if m not in lalu or t-lalu[m][0] > 120: lalu[m] = [t, G[m, t][0][2][:7]]
        lalu[m][0] = t; w = [x for x in G[m, t] if x[3][h] is not None]
        if sar: s = st.median(x[4][4] for x in w) if w else 0; w = [x for x in w if x[4][4] >= s]
        if len(w) < 24: continue
        ps = f(x[3][h] for x in w)
        if arah is not None and (ps > 0) != arah: continue
        B = [w] if not vol else (lambda s, n: [s[:n], s[n:-n], s[-n:]])(sorted(w, key=lambda x: x[4][1]), len(w)//3); d = []
        for b in B:
            s = sorted(b, key=lambda x: x[4][0]); n = len(s)//3
            if n < 2: continue
            u, v = [x[3][h] for x in s[:n]], [x[3][h] for x in s[-n:]]; d.append(a(u)-a(v)); HA.append((f(y > ps for y in u), f(y > ps for y in v), a(u), a(v)))
        if d: E[m, lalu[m][1]].append(f(d)); P[m, lalu[m][1]].append(ps)
    E = {e: f(v) for e, v in E.items()}; Y = defaultdict(list); [Y[e[1][:4]].append(v) for e, v in E.items()]; y = [f(v) for _, v in sorted(Y.items())]
    if not y: return print(f"  {nm}: tidak ada")
    print(f"  {nm:44s} JATUH kurang TAHAN {100*f(y):+6.1f}% t {tt(y) if len(y) > 2 else 0:+.1f} ({len(y)} tahun) searah {sum(v > 0 for v in E.values())}/{len(E)} | mengalahkan pasar {100*f(z[0] for z in HA):.0f} vs {100*f(z[1] for z in HA):.0f}% | hasil {100*f(z[2] for z in HA):+.0f} vs {100*f(z[3] for z in HA):+.0f}%")
    if rinci: print("     " + " ".join(f"{m}{t}: {100*v:+.0f} (pasar {100*f(P[m, t]):+.0f})" for (m, t), v in sorted(E.items(), key=lambda z: z[0][1])))
if __name__ == "__main__":
    pk = sys.argv[1]
    if os.path.exists(pk): G = pickle.load(open(pk, "rb"))
    else: G = U.muat(sys.argv[2], sys.argv[3:]); pickle.dump(G, open(pk, "wb"))
    jalan("acuan 120 hari", G, rinci=True); jalan("60 hari", G, h=0); jalan("250 hari", G, h=2)
    jalan("(a) ambang 20%", G, .2); jalan("(a) ambang 40%", G, .4); jalan("(b) sesama gejolak", G, vol=True); jalan("(c) separuh paling ramai", G, sar=True); jalan("(f) nilai tengah", G, tengah=True)
    jalan("(e) pasar kemudian NAIK", G, arah=True); jalan("(e) pasar kemudian TURUN", G, arah=False)

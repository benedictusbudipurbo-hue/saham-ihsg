# PROTOKOL_pilihipo.txt bagian 2. python uji_keluaripo.py <perdana.json> <harga bei>
import csv, json, os, statistics as st, sys
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5; F = lambda x: float(x or 0); X = json.load(open(sys.argv[1]))
for x in X:
    R = [r for r in csv.DictReader(open(os.path.join(sys.argv[2], x["k"]+".csv"))) if F(r["close"])]; g = 1; pc = None; x["v0"] = x["v2"] = None
    for i, r in enumerate(R[:x["hari"]+1]):
        if pc and F(r["previous"]) and abs(F(r["previous"])/pc-1) > .001: g *= pc/F(r["previous"])
        pc = F(r["close"])
        for n, j in (("v0", 0), ("v2", x["hari"])):
            if i == j and F(r["volume"]): x[n] = F(r["value"])/F(r["volume"])*g/x["h"]*.9975-1
    x["R"] = x["v2"] if x["v2"] is not None else x["S2"]
def ring(nm, D):
    for a, b in (("2020", "2023"), ("2023", "2027"), ("2020", "2027")):
        d = [(100*(p-q), 100*p, 100*q) for t, p, q in D if a <= t < b]; print(f"{nm} {a}-{int(b)-1}: n {len(d)} rata-rata hari {f(x[1] for x in d):+.1f} tutup {f(x[2] for x in d):+.1f} beda {f(x[0] for x in d):+.2f} t {tt([x[0] for x in d]):+.1f} tengah {st.median(x[0] for x in d):+.2f} lebih baik {100*sum(x[0] > 0 for x in d)/len(d):.0f}% | rugi {100*sum(x[1] < 0 for x in d)/len(d):.0f}% lawan {100*sum(x[2] < 0 for x in d)/len(d):.0f}%")
ring("tak terkunci hari 1", [(x["t"], x["v0"], x["S1"]) for x in X if not x["ramai"] and x["v0"] is not None]); ring("hari kunci lepas   ", [(x["t"], x["v2"], x["S2"]) for x in X if x["ramai"] and x["v2"] is not None])
for P in (1e6, 5e6, 1e7, 5e7):
    for s, nm in (("S2", "jual tutup"), ("R", "jual sepanjang hari")):
        Y = {str(y): 0 for y in range(2020, 2027)}
        for x in X: lot = x["h"]*100; q = max(1, P//lot); Y[x["t"][:4]] += (min(q, 5) if x["ramai"] else q)*lot*x[s]
        print(f"pesan Rp{P/1e6:.0f} jt {nm:20s} Rp{sum(Y.values())/7e6:+.2f} jt/th | "+" ".join(f"{y[2:]}:{v/1e6:+.1f}" for y, v in Y.items()))

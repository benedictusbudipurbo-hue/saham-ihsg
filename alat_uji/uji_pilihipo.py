# PROTOKOL_pilihipo.txt. python uji_pilihipo.py <perdana.json> <jkse_rapi.json> <harga bei> <daftar_emiten.csv>
import csv, json, os, statistics as st, sys
from bisect import bisect_right
from collections import defaultdict
from datetime import date
f = st.fmean; X = json.load(open(sys.argv[1])); J = json.load(open(sys.argv[2])); JT = [x[0] for x in J]; SK = {r["kode"]: r.get("sektor") for r in csv.DictReader(open(sys.argv[4], encoding="utf-8-sig"))}
o = lambda t: date.fromisoformat(t).toordinal()
for x in X:
    a = next(csv.DictReader(open(os.path.join(sys.argv[3], x["k"]+".csv")))); i = bisect_right(JT, x["t"])-1; lalu = [q for q in X if q["t"] <= JT[i-5]][-5:]
    x["porsi"] = float(a["tradable_shares"])/float(a["listed_shares"]); s = [q for q in X if q["t"] <= JT[i-5] and SK.get(q["k"]) and SK.get(q["k"]) == SK.get(x["k"])]
    x["G1"] = sum(q["S1"] > 0 for q in lalu) >= 4 if len(lalu) == 5 else None; x["G2"] = sum(q["ramai"] for q in lalu) >= 3 if len(lalu) == 5 else None
    x["G5"] = J[i-3][1] > J[i-23][1]; x["G6"] = not any(q is not x and abs(o(q["t"])-o(x["t"])) <= 2 for q in X); x["G8"] = s[-1]["S1"] >= 0 if s else None
B = [x for x in X if x["t"] < "2023"]; T = [x for x in X if x["t"] >= "2023"]
for g, k, atas in (("G3", "nilai", 1), ("G4", "h", 1), ("G7", "porsi", 0)):
    m = st.median(x[k] for x in B)
    for x in X: x[g] = (x[k] > m) if atas else (x[k] < m)
    print(g, "batas", m)
N = dict(G1="4 dari 5 IPO lalu untung", G2="3 dari 5 IPO lalu terkunci", G3="penawaran besar", G4="harga perdana tinggi", G5="IHSG 20 hari naik", G6="tidak berbarengan", G7="porsi dilepas kecil", G8="IPO sektor sama tak rugi"); L = []
for g in N:
    ok = True; s = f"{g} {N[g]:28s}"
    for Z in (B, T):
        a = [x for x in Z if x[g]]; b = [x for x in Z if x[g] is False]; ra, rb = (100*f(x["S1"] < 0 for x in v) for v in (a, b)); ma, mb = (100*f(x["S1"] for x in v) for v in (a, b)); ok &= rb-ra >= 10 and ma > mb
        s += f" | ada n {len(a):3d} rugi {ra:3.0f}% rata {ma:+5.1f} ramai {100*f(x['ramai'] for x in a):.0f}% terburuk {100*min(x['S1'] for x in a):+.0f}; tidak n {len(b):3d} rugi {rb:3.0f}% rata {mb:+5.1f}"
    print(s, "LOLOS" if ok else ""); L += [g] if ok else []
def rupiah(nm, Z):
    for P in (1e6, 5e6, 1e7, 5e7):
        r = []
        for s in ("S1", "S2"):
            Y = {y: 0 for y in sorted({x["t"][:4] for x in T})}
            for x in Z: lot = x["h"]*100; q = max(1, P//lot); Y[x["t"][:4]] += (min(q, 5) if x["ramai"] else q)*lot*x[s]
            r.append(f"{s} Rp{sum(Y.values())/4e6:+.2f} jt/th ("+" ".join(f"{v/1e6:+.1f}" for v in Y.values())+")")
        print(f"  {nm:24s} pesan Rp{P/1e6:.0f} jt: "+" | ".join(r))
print("MASA BUKTI 2023-2026, lolos:", L); rupiah("semua IPO", T)
for g in L: rupiah(g, [x for x in T if x[g]])
if len(L) > 1: rupiah("+".join(L), [x for x in T if all(x[g] for g in L)])

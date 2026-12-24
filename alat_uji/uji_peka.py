# PROTOKOL_niche3.txt R. python uji_peka.py <pagi.json>
import json, statistics as st, sys
from collections import defaultdict
X = [x for x in json.load(open(sys.argv[1])) if x[1] != "IHSG"]; g = defaultdict(list); [g[x[1]].append(x) for x in X]
A = lambda L, ar: 100*sum(ar*x[3] > 0 for x in L if x[3])/max(1, sum(1 for x in L if x[3]))
for ar in (1, -1):
    P = {k: [x for x in v if x[0] < "2020" and ar*x[2] >= .4] for k, v in g.items()}; pil = {k for k, v in P.items() if len([x for x in v if x[3]]) >= 30 and A(v, ar) >= 70}; cukup = {k for k, v in P.items() if len([x for x in v if x[3]]) >= 30}
    print("NAIK" if ar > 0 else "TURUN", "terpilih", len(pil), "dari", len(cukup), sorted(pil))
    for nm, S in (("terpilih", pil), ("tak terpilih", cukup-pil)):
        for a, z in (("2016", "2020"), ("2020", "2023"), ("2023", "2027")):
            L = [x for k in S for x in g[k] if a <= x[0] < z and ar*x[2] >= .4]
            if L: print(f"  {nm:12s} {a}-{int(z)-1}: n {len(L):4d} {len({x[0] for x in L}):3d} tgl tepat {A(L, ar):.0f}% (ketat {100*sum(ar*x[3] > 0 for x in L)/len(L):.0f}) rata {100*st.fmean(x[3] for x in L):+.1f}% dari buka searah {100*sum(ar*x[4] > 0 for x in L)/len(L):.0f}% bersih {100*st.fmean(ar*x[4]-.004-(x[5] if ar > 0 else 0) for x in L):+.2f}%")
    for k in sorted(pil): print("    ", k, " | ".join(f"{A(L, ar):.0f}% n{len(L)}" for a, z in (("2016", "2020"), ("2020", "2023"), ("2023", "2027")) for L in [[x for x in g[k] if a <= x[0] < z and ar*x[2] >= .4]]))

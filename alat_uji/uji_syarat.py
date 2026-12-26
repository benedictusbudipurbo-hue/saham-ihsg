# tabel syarat untung jangka pendek (PROTOKOL_pendek.txt). python uji_syarat.py <harga bei> [dari=2024-01-01]
import csv, glob, os, sys, statistics as st
from collections import defaultdict
dr = sys.argv[2] if len(sys.argv) > 2 else "2024-01-01"; HZ = (1, 3, 5, 10, 20, 60); G = defaultdict(list); B = defaultdict(list); f = st.fmean
for p in glob.glob(os.path.join(sys.argv[1], "*.csv")):
    R = []; g = 1.0; pc = None
    for r in csv.DictReader(open(p)):
        c, pv = float(r["close"] or 0), float(r["previous"] or 0)
        if not c: continue
        if pc and pv and abs(pv/pc-1) > .001: g *= pc/pv
        pc = c; R.append((r["date"], c, g, float(r["value"] or 0), float(r["bid"] or 0), float(r["offer"] or 0)))
    for i in range(60, len(R)-1, 5):
        d, c, g, v, bi, of = R[i]
        if d < dr or not bi or not of or not v: continue
        m = st.median(x[3] for x in R[i-60:i])
        if m < 1e9: continue
        k = 0 if m < 5e9 else 1 if m < 2e10 else 2 if m < 1e11 else 3; B[k].append(of/bi-1+.004)
        for h in HZ:
            if i+h < len(R) and R[i+h][4]: y = R[i+h]; G[k, h].append((y[4]*y[2]/(of*g)-1.004, abs(y[1]*y[2]/(c*g)-1)))
for k, n in enumerate(("1-5 M", "5-20 M", "20-100 M", ">100 M")):
    print(n, f"biaya tengah {100*st.median(B[k]):.2f}% rata {100*f(B[k]):.2f}% n {len(B[k])}")
    for h in HZ: L = G[k, h]; a = f(x[1] for x in L); print(f"   {h:2d} hari: gerak tengah {100*st.median(x[1] for x in L):.1f} rata {100*a:.1f} | untung {100*f(x[0] > 0 for x in L):.0f}% rata bersih {100*f(x[0] for x in L):+.2f} | perlu tepat {50+50*st.median(B[k])/a:.0f}%")

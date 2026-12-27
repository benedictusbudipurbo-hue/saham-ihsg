# kartu jarak ke puncak (PROTOKOL_dasarpuncak.txt). python uji_jarakpuncak.py indo <cache> <lama> | bei <harga bei>
import glob, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca
from uji_dasarpuncak import gulir
f = st.fmean; GL = (.10, .25, .40, .55, .70, .80, 9)
def saham(a):
    m, b = baca(a); n = len(b); O = []
    if n < 330: return O
    c = [q[1] for q in b]; v = [q[2] for q in b]; ad = [0]*(n+1); bk = [0]*(n+1)
    for i in range(n): ad[i+1] = ad[i]+(v[i] > 0); bk[i+1] = bk[i]+(i > 0 and not .4 <= c[i]/c[i-1] <= 2.5)
    H = gulir(c, 750, 1)
    for i in range(255, n-250, 20):
        p = c[H[i]]
        if not v[i] or ad[i+1]-ad[i-59] < 45 or bk[i+1] != bk[min(H[i]+1, i-249)] or st.median(c[z]*v[z] for z in range(i-59, i+1)) < 1e9: continue
        t = 1-c[i]/p; g = next(q for q, x in enumerate(GL) if t < x); r = [g, a[1], b[i][0][:4]]
        for h in (250, 750):
            w = c[i+1:i+h+1]
            r.append((max(w) >= p, w[-1] > c[i], min(w)/c[i]-1) if i+h < n and bk[i+h+1] == bk[i+1] else None)
        O.append(r)
    return O
if __name__ == "__main__":
    md, *a = sys.argv[1:]
    if md == "indo": L = [(md, k, a[0], a[1]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in p})]
    else: L = [(md, os.path.basename(p)[:-4], a[0], "") for p in glob.glob(os.path.join(a[0], "*.csv"))]
    with Pool(3) as p: A = [x for r in p.imap_unordered(saham, L, 8) for x in r]
    for g in range(7):
        s = f"{md} turun {[0, 10, 25, 40, 55, 70, 80][g]}%+:"
        for j, h in ((3, 250), (4, 750)):
            w = [x for x in A if x[0] == g and x[j]]
            if len(w) < 30: s += f" | {h} sedikit {len(w)}"; continue
            P = [100*f(x[j][0] for x in w if lo <= x[2] < hi) if any(lo <= x[2] < hi for x in w) else -1 for lo, hi in (("0", "2012"), ("2012", "2019"), ("2019", "9"))]
            s += f" | {h} hr n {len(w)} saham {len({x[1] for x in w})}: kembali {100*f(x[j][0] for x in w):.0f} (masa {' '.join(f'{z:.0f}' for z in P)}) untung {100*f(x[j][1] for x in w):.0f} terendah tengah {100*st.median(x[j][2] for x in w):+.0f} sempat -50% {100*f(x[j][2] <= -.5 for x in w):.0f}"
        print(s)

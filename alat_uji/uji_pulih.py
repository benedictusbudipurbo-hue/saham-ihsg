# PROTOKOL_tegang.txt JC. python uji_pulih.py <cache> <jkse_lama.json>
import os, random, statistics as st, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")]
from uji_portofolio import tegang
from uji_tegang import ihsg
T, c = ihsg(*sys.argv[1:3]); n = len(T); z = tegang(c); K = [i for i in range(300, n) if z[i]]; ma = lambda i, w: sum(c[i-w+1:i+1])/w; rd = random.Random(2)
TD = {**{f"di atas MA{w}": [c[i] > ma(i, w) for i in K] for w in (20, 50, 100)}, "naik >=5% dari dasar 20h": [c[i]/min(c[i-19:i+1]) >= 1.05 for i in K], "di atas MA200": [c[i] > ma(i, 200) for i in K]}
print("hari tegang", len(K), "| kini", {k: v[-1] for k, v in TD.items()}, "IHSG", round(c[-1]), {w: round(ma(n-1, w)) for w in (20, 50, 100, 200)}, T[-1])
g = [rd.randrange(60, len(K)-60) for _ in range(500)]
for nm, s in TD.items():
    for h in (20, 60, 120):
        o = []
        for lb, a, b in (("1991-2007", "1991", "2008"), ("2008-2026", "2008", "2027")):
            I = [(j, c[i+h]/c[i]-1) for j, i in enumerate(K) if a <= T[i] < b and i+h < n]
            def sel(q): x = [v for j, v in I if s[(j+q) % len(K)]]; y = [v for j, v in I if not s[(j+q) % len(K)]]; return (st.fmean(x) if x else 0)-(st.fmean(y) if y else 0), x, y
            d, x, y = sel(0); ac = [sel(q)[0] for q in g]; bu = lambda L: f"{100*st.fmean(L):+.1f} naik {100*sum(v > 0 for v in L)/len(L):.0f}% buruk10 {100*sorted(L)[len(L)//10]:.0f} n{len(L)}" if L else "-"
            o.append(f"{lb} ya {bu(x)} tidak {bu(y)} kalahkan {100*sum(v < d for v in ac)/500:.0f}%")
        print(f"JC {nm} {h}h: " + " | ".join(o))

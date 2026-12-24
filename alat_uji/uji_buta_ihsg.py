# Lanjutan PROTOKOL_buta.txt: pola IHSG +1,8% dan batas gerak IHSG pada 1990-2010. python uji_buta_ihsg.py <jkse_lama.json>
import json, math, statistics as st, sys
from datetime import datetime, timedelta, timezone
W = timezone(timedelta(hours=7)); r = json.load(open(sys.argv[1]))["chart"]["result"][0]; q = r["indicators"]["quote"][0]
b = [(datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"), c, max(h or c, c), min(l or c, c)) for t, c, h, l in zip(r["timestamp"], q["close"], q["high"], q["low"]) if c]; n = len(b); c = [x[1] for x in b]; s = [0.0, 0.0]
for i in range(1, n): s.append(s[-1]+math.log(max(b[i][2], c[i-1])/min(b[i][3], c[i-1]))**2)
for a, z in (("1990", "2000"), ("2000", "2011"), ("1990", "2011"), ("2011", "2027")):
    I = [i for i in range(1, n-20) if a <= b[i][0] < z]; e = [i for i in I if c[i]/c[i-1]-1 >= .018]; f = lambda L: 100*sum(c[i+20] > c[i] for i in L)/len(L); pis = []; [pis.append(i) for i in e if not pis or i-pis[-1] >= 20]; print(a, z, f"IHSG >=+1,8%: n{len(e)} {f(e):.0f}% (biasa {f(I):.0f}) | terpisah 20 hari n{len(pis)} {f(pis):.0f}%")
sg = lambda i: math.sqrt(.6*(s[i+1]-s[i-19])/20+.4*(s[i+1]-s[i-59])/60)
for w in (1, 5):
    Z = [(b[i][0], math.log(max(x[2] for x in b[i+1:i+w+1])/c[i])/sg(i), math.log(c[i]/min(x[3] for x in b[i+1:i+w+1]))/sg(i)) for i in range(60, n-w) if sg(i) > 0]
    for j, nm in ((1, "atas"), (2, "bawah")):
        o = {}
        for y in range(1996, 2011):
            h = sorted([x[j] for x in Z if f"{y-5}" <= x[0][:4] < str(y)][:-w])
            if len(h) > 250: k = h[int(.95*len(h))]; o[y] = [x[j] <= k for x in Z if x[0][:4] == str(y)]
        A = [x for v in o.values() for x in v]; print(w, "hari", nm, f"SEMUA {100*st.fmean(A):.1f}", " ".join(f"{y}:{100*st.fmean(v):.0f}" for y, v in o.items()))

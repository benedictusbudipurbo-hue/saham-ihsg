# PROTOKOL_niche8.txt AK. python uji_ipo_lanjut.py <folder prices BEI> <stocks.csv>
import csv, glob, os, random, statistics as st, sys
MS = lambda t: 0 if t < "2022" else 1 if t < "2024" else 2
LS = {r["code"]: r["listing_date"] for r in csv.DictReader(open(sys.argv[2], encoding="utf-8"))}; O = []
for p in glob.glob(os.path.join(sys.argv[1], "*.csv")):
    k = os.path.basename(p)[:-4]
    if LS.get(k, "0") < "2020-01-02": continue
    b = []
    for r in csv.DictReader(open(p, encoding="utf-8")):
        try: b.append((r["date"], *[float(r[q] or 0) for q in ("high", "low", "close", "previous", "volume", "bid", "offer")]))
        except ValueError: pass
    b = [x for x in b if x[3] > 0 and x[4] > 0]; n = len(b)
    if not b or b[0][0][:7] != LS[k][:7]: continue
    K = [1.0]; [K.append(K[-1]*x[3]/x[4]) for x in b[1:]]; L = [K[i]*(min(b[i][2], b[i][3]) if b[i][2] > 0 else b[i][3])/b[i][3] for i in range(n)]; A = [x[5] > 0 and x[3] == x[1] and x[7] == 0 and x[6] > 0 and x[3]/x[4]-1 >= .095 for x in b]
    i = next((i for i in range(1, min(60, n)) if b[i][5] and A[i-1] and not A[i]), None)
    f = lambda i, w: None if i+w >= n else (min(L[i+1:i+w+1])/K[i]-1, K[i+w]/K[i]-1)
    if i: random.seed(k); O.append((b[i][0], [f(i, 20), f(i, 60)], [[f(j, 20), f(j, 60)] for j in ([random.randrange(60, n-61) for _ in range(20)] if n > 140 else [])], b[i][3] < b[i][4]))
for nm, g in (("semua", lambda x: 1), ("hari itu tutup turun", lambda x: x[3])):
    for j, w in enumerate((20, 60)):
        for th in (-.1, -.2, -.3):
            s = []
            for m in range(3):
                q = [x for x in O if MS(x[0]) == m and g(x) and x[1][j]]; r = [y[j][0] <= th for x in q for y in x[2] if y[j]]; s.append(f"{100*sum(x[1][j][0] <= th for x in q)/len(q):.0f}% n{len(q)} (biasa {100*sum(r)/len(r):.0f})")
            print("AK", nm, w, "hari sentuh", f"{100*th:.0f}%", " | ".join(s))
        print("     tutup turun", w, [f"{100*sum(x[1][j][1] < 0 for x in q)/len(q):.0f}% tengah {100*st.median(x[1][j][1] for x in q):+.0f}%" for m in range(3) if (q := [x for x in O if MS(x[0]) == m and g(x) and x[1][j]])])

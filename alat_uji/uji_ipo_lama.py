# PROTOKOL_jauh.txt DC. python uji_ipo_lama.py <cache> <folder lama> <stocks.csv> <jkse_lama.json>
import bisect, csv, json, os, random, statistics as st, sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); import pembanding as P
C, F, SC, J = sys.argv[1:5]; W = timezone(timedelta(hours=7)); r = json.load(open(J))["chart"]["result"][0]; ih = [(datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"), c) for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c]; T = [x[0] for x in ih]; I = lambda t: ih[bisect.bisect_right(T, t)-1][1]
O = []; A = []; g = 0
for r in csv.DictReader(open(SC, encoding="utf-8")):
    k, d = r["code"], r["listing_date"]
    if not "2003" <= d < "2026": continue
    b = []; p = os.path.join(F, k+".json"); q = os.path.join(C, k+"_15th.json")
    if os.path.exists(p): b = [{"t": t, "h": h, "l": l, "c": c, "v": v or 0} for t, o, h, l, c, v in json.load(open(p))["b"]]
    if os.path.exists(q): L = [x for x in json.load(open(q)) if x.get("c")]; b = [x for x in b if not L or x["t"] < L[0]["t"]]+L
    b = [x for x in b if x.get("v") or x is b[0]] if b else b
    if len(b) < 80 or abs((datetime.fromisoformat(b[0]["t"])-datetime.fromisoformat(d)).days) > 7: g += 1; continue
    n = len(b); c = [x["c"] for x in b]; ok = lambda i, w: i+w < n and all(.6 < c[j]/c[j-1] < 1.75 for j in range(i+1, i+w+1)); lo = lambda i, w: min(min(x["l"] or 9e9, x["c"]) for x in b[i+1:i+w+1])/c[i]-1
    i = P.ipo_lepas(b)
    if i and ok(i, 20):
        random.seed(k); R = [j for j in (random.randrange(60, n-21) for _ in range(12)) if ok(j, 20)] if n > 100 else []; O.append((d, lo(i, 5) <= -.05, lo(i, 20) <= -.1, [lo(j, 5) <= -.05 for j in R], [lo(j, 20) <= -.1 for j in R]))
    for h in (0, 19):
        for w in (250, 500):
            if ok(h, w): A.append((d, h, w, c[h+w]/c[h]/(I(b[h+w]["t"])/I(b[h]["t"]))-1, c[h+w]/c[h]-1))
print("dilewati (data tidak mulai dari hari catat)", g); MA = (("2003-10", "2003", "2011"), ("2011-15", "2011", "2016"), ("2016-19", "2016", "2020"), ("2011-19", "2011", "2020"), ("2020-25", "2020", "2026")); p = lambda v: f"{100*sum(v)/max(1, len(v)):.0f}%"
for nm, a, z in MA:
    q = [x for x in O if a <= x[0] < z]; print(nm, "lepas ARA n", len(q), "| 5h -5%", p([x[1] for x in q]), "biasa", p([y for x in q for y in x[3]]), "| 20h -10%", p([x[2] for x in q]), "biasa", p([y for x in q for y in x[4]]))
for h in (0, 19):
    for w in (250, 500):
        print(f"semua IPO, dari tutup hari ke-{h+1}, {w} hari:", " | ".join(f"{nm} n{len(q)} kalah {p([x[3] < 0 for x in q])} tengah {100*st.median(x[3] for x in q):+.0f}% rata {100*st.fmean(x[3] for x in q):+.0f}% sendiri turun {p([x[4] < 0 for x in q])} jatuh>50% {p([x[4] < -.5 for x in q])}" for nm, a, z in MA if (q := [x for x in A if a <= x[0] < z and x[1] == h and x[2] == w])))

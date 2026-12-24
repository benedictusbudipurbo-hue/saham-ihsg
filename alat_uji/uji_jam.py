# PROTOKOL_untung.txt EB: gerak per jam. python uji_jam.py <folder jam>
import csv, glob, json, os, statistics as st, sys
from collections import defaultdict, Counter
from datetime import datetime, timedelta, timezone
W = timezone(timedelta(hours=7)); D = []
for p in glob.glob(os.path.join(sys.argv[1], "*.json")):
    k = os.path.basename(p)[:-5]; g = defaultdict(list)
    for t, o, h, l, c, v in json.load(open(p)):
        w = datetime.fromtimestamp(t, W); g[w.strftime("%Y-%m-%d")].append((w.hour, o or c, max(h or c, c), min(l or c, c), c, v or 0))
    pt = None; q = os.path.join(sys.argv[2], k+".csv"); RS = {z["date"]: (float(z["close"] or 0), float(z["previous"] or 0)) for z in csv.DictReader(open(q, encoding="utf-8"))} if os.path.exists(q) else {}
    for d in sorted(g):
        b = sorted(g[d]); jam = {x[0]: x for x in b}
        if len(b) >= 5 and 9 in jam and b[-1][0] >= 15 and max(x[2] for x in b) > min(x[3] for x in b) and pt and d in RS and RS[d][0] and abs(b[-1][4]/RS[d][0]-1) < .012 and abs(pt/RS[d][1]-1) < .012: D.append((d, k, b, pt))
        pt = b[-1][4]
print("hari-saham", len(D), "saham", len({x[1] for x in D}), "masa", min(x[0] for x in D), max(x[0] for x in D), "jumlah batang per hari", Counter(len(x[2]) for x in D).most_common(4)); MS = lambda t: 0 if t < "2026" else 1
for nm, f in (("terendah", lambda b: (z := [x[0] for x in b if x[3] == min(y[3] for y in b)])[len(z)//2]), ("tertinggi", lambda b: (z := [x[0] for x in b if x[2] == max(y[2] for y in b)])[len(z)//2])):
    for ar, g in (("semua", lambda x: 1), ("hari tutup naik", lambda x: x[2][-1][4] > x[3]), ("hari tutup turun", lambda x: x[2][-1][4] < x[3])):
        o = []
        for m in (0, 1): c = Counter(f(x[2]) for x in D if MS(x[0]) == m and g(x)); n = sum(c.values()); o.append(" ".join(f"{h}:{100*c[h]/n:.0f}" for h in sorted(c)))
        print("jam", nm, ar, "| 2024-25", o[0], "| 2026", o[1])
def r(x, h): return next((b[4] for b in x[2] if b[0] == h), None)
print("sisa hari (dari tutup jam itu sampai tutup): naik / turun >0,4%, rata-rata")
for nm, h in (("jam pertama (s.d. 10.00)", 9), ("s.d. istirahat", 11)):
    Q = [(MS(x[0]), a/x[3]-1, x[2][-1][4]/a-1, x[0], a/x[2][0][1]-1, min(b[3] for b in x[2] if b[0] > h)/a-1, max(b[2] for b in x[2] if b[0] > h)/a-1) for x in D if (a := r(x, h)) and any(b[0] > h for b in x[2])]
    bs = [[q for q in Q if q[0] == m] for m in (0, 1)]; pp = lambda L: f"n{len(L)} naik {100*sum(q[2] > .004 for q in L)/len(L):.0f} turun {100*sum(q[2] < -.004 for q in L)/len(L):.0f} rata {100*st.fmean(q[2] for q in L):+.2f}% sempat -1% {100*sum(q[5] <= -.01 for q in L)/len(L):.0f} -2% {100*sum(q[5] <= -.02 for q in L)/len(L):.0f} +1% {100*sum(q[6] >= .01 for q in L)/len(L):.0f}" if len(L) >= 30 else f"n{len(L)}"
    print(" ", nm, "BIASA", pp(bs[0]), "||", pp(bs[1]))
    for lb, f in ((">=+10%", lambda q: q[1] >= .1), ("+5..+10%", lambda q: .05 <= q[1] < .1), ("+3..+5%", lambda q: .03 <= q[1] < .05), ("+1..+3%", lambda q: .01 <= q[1] < .03), ("-1..-3%", lambda q: -.03 < q[1] <= -.01), ("-3..-5%", lambda q: -.05 < q[1] <= -.03), ("<=-5%", lambda q: q[1] <= -.05), ("buka naik >=2% lalu jam itu merah", lambda q: (1+q[1])/(1+q[4])-1 >= .02 and q[4] < -.005), ("buka turun <=-2% lalu jam itu hijau", lambda q: (1+q[1])/(1+q[4])-1 <= -.02 and q[4] > .005)):
        print("    ", lb, " || ".join(pp([q for q in b if f(q)]) for b in bs))
# kapan membeli: harga tutup tiap jam dibanding rata-rata hari itu
for m in (0, 1):
    c = defaultdict(list)
    for x in D:
        if MS(x[0]) == m:
            z = st.fmean(b[4] for b in x[2]); [c[b[0]].append(b[4]/z-1) for b in x[2]]
    print("harga tiap akhir jam vs rata hari itu (%)", "2024-25" if m == 0 else "2026", {h: round(100*st.fmean(v), 2) for h, v in sorted(c.items()) if len(v) > 500})

# uji tekan PROTOKOL_perdana.txt. python uji_perdana_rupiah.py <perdana.json>
import json, sys
from collections import defaultdict
X = json.load(open(sys.argv[1])); TH = 7
print("untung bersih rupiah per tahun (rata 2020-2026, 319 IPO) | tahun untung | tanpa 5% IPO terbaik | terburuk setahun")
for s in ("S1", "S2"):
    for P in (1e6, 5e6, 1e7, 5e7):
        for L in (1, 3, 5, 10):
            v = []; Y = defaultdict(float)
            for x in X:
                lot = x["h"]*100; psn = max(1, P//lot); d = min(psn, L) if x["ramai"] else psn; u = d*lot*x[s]; v.append(u); Y[x["t"][:4]] += u
            w = sorted(v, reverse=True)[len(v)//20:]
            print(f"{s} pesan Rp{P/1e6:.0f} jt, ramai dapat {L:2d} lot: Rp{sum(v)/TH/1000:+8.0f} ribu | {sum(z > 0 for z in Y.values())}/7 | Rp{sum(w)/TH/1000:+8.0f} rb | Rp{min(Y.values())/1000:+.0f} rb")
r = [x for x in X if x["ramai"]]; q = sorted(x["h"]*100 for x in X); print("harga 1 lot tengah Rp", q[len(q)//2], "| tahun 2024-26 per IPO S2 L5 pesan 1 jt:", round(sum((min(max(1, 1e6//(x["h"]*100)), 5) if x["ramai"] else max(1, 1e6//(x["h"]*100)))*x["h"]*100*x["S2"] for x in X if x["t"] >= "2024")/sum(x["t"] >= "2024" for x in X)))
for a in ("2020", "2021", "2022", "2023", "2024", "2025", "2026"):
    z = sorted((x for x in X if x["t"][:4] == a), key=lambda x: x["t"]); print(a, len(z), "tidak ramai rata S1 %+.1f%%" % (100*sum(x["S1"] for x in z if not x["ramai"])/max(1, sum(not x["ramai"] for x in z))), "lama terkunci tak bisa jual maks", max(x["lama"] for x in z), "hari")

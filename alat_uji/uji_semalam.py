# PROTOKOL_niche3.txt N. python uji_semalam.py cache/<tgl> <folder seri global>
import bisect, json, math, os, statistics as st, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from latihan import fraksi
C, G = sys.argv[1:3]; GESER = int(sys.argv[3]) if len(sys.argv) > 3 else 0      # geser = pembanding kebetulan
def seri(s): return json.load(open(os.path.join(G, s+".json")))
PS = {"IHSG": "SPY EIDO EEM TLK FCX GDX VALE BTU XLE USO UUP", "TLKM": "TLK EIDO", "BBCA": "EIDO EEM", "BBRI": "EIDO EEM", "BMRI": "EIDO EEM", "BBNI": "EIDO EEM", "ASII": "EIDO EEM", "ANTM": "GDX FCX", "MDKA": "GDX FCX", "BRMS": "GDX", "PSAB": "GDX", "INCO": "VALE FCX", "AMMN": "FCX",
      "ADRO": "BTU", "PTBA": "BTU", "ITMG": "BTU", "BUMI": "BTU", "HRUM": "BTU", "INDY": "BTU", "MEDC": "XLE USO", "ENRG": "XLE USO", "ELSA": "XLE USO", "PGAS": "XLE USO"}
MS = (("2015", "2020"), ("2020", "2023"), ("2023", "2027")); hasil = []
for k, ss in PS.items():
    if k == "IHSG": b = [(x[0], x[1], x[2]) for x in seri("JKSE")]
    else: b = [(x["t"], x["o"], x["c"]) for x in json.load(open(os.path.join(C, k+"_15th.json"))) if x.get("c") and x.get("o") and x.get("v")]
    b = [x for x in b if "2014-06" <= x[0] <= "2026-12-22"]
    for s in ss.split():
        g = seri(s); T = [x[0] for x in g]; c = [x[3] for x in g]; r = [0]+[c[i]/c[i-1]-1 for i in range(1, len(c))]; X = []
        for i in range(1, len(b)):
            a, z = bisect.bisect_left(T, b[i-1][0])-1, bisect.bisect_left(T, b[i][0])-1
            a -= GESER; z -= GESER
            if a < 61 or z <= a or b[i][0] < "2015" or abs(b[i][2]/b[i-1][2]-1) > .36: continue
            sg = st.pstdev(r[a-59:a+1]); X.append((b[i][0], (c[z]/c[a]-1)/sg/math.sqrt(z-a) if sg else 0, b[i][2]/b[i-1][2]-1, b[i][2]/b[i][1]-1, b[i][1]/b[i-1][2]-1, fraksi(b[i][1])/b[i][1] if k != "IHSG" else 0))
        for th in (1, 1.5, 2, 3):
            for ar in (1, -1):
                q = []
                for a, z in MS:
                    L = [x for x in X if a <= x[0] < z and x[1]*ar >= th]; g1 = [x for x in L if x[2]]; m = [x for x in X if a <= x[0] < z and x[2]]
                    if not g1: q.append(None); continue
                    n = [ar*x[3]-.004-(x[5] if ar > 0 else 0) for x in L]
                    q.append((len(g1), 100*sum(x[2]*ar > 0 for x in g1)/len(g1), 100*sum(x[2]*ar > 0 for x in m)/len(m), 100*sum(v > 0 for v in n)/len(n), 100*st.fmean(n), 100*st.fmean(x[2] for x in g1), 100*sum(x[3]*ar > 0 for x in L)/len(L), 100*st.median(x[4] for x in L)))
                if any(v is None for v in q): continue
                hasil.append((k, s, th, "NAIK" if ar > 0 else "TURUN", q, all(v[0] >= 30 and v[1] >= 70 for v in q), all(v[0] >= 30 and v[3] >= 60 and v[4] > 0 for v in q)))
print(len(hasil), "aturan; lolos RAMALAN", sum(x[5] for x in hasil), "lolos DIPAKAI", sum(x[6] for x in hasil))
if GESER: sys.exit()
f = lambda v: f"n {v[0]:3d} tepat {v[1]:.0f} (biasa {v[2]:.0f}) rata {v[5]:+.1f}% | buka {v[7]:+.1f}% dari buka searah {v[6]:.0f} bersih {v[4]:+.2f}%"
for x in sorted((x for x in hasil if min(v[0] for v in x[4]) >= 15), key=lambda x: -min(v[1] for v in x[4]))[:34]: print(("RAMALAN " if x[5] else "        ")+("DIPAKAI " if x[6] else "")+f"{x[0]:5s} {x[1]:4s} {x[2]}x {x[3]:5s} || "+" || ".join(f(v) for v in x[4]))

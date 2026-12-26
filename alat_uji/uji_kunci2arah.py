# PROTOKOL_kunci2arah.txt. python uji_kunci2arah.py <folder harga bei> <cache/tgl> [resmi]
import csv, glob, json, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from pembanding import arb_dalam, ipo_lepas, kunci
f = st.fmean; PL = {"ARA": (1, 1, .02), "ARB": (-1, 1, .02), "ARB_DALAM": (-1, 1, .05), "LEPAS": (-1, 5, .05), "IPO": (-1, 5, .05), "LONJAKAN": (-1, 10, .02)}
tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 2 and st.stdev(d) else 0
def saham(a):
    p, q, resmi = a; Y = {x["t"]: (x.get("o") or 0)/x["c"] for x in json.load(open(q)) if x.get("c")} if os.path.exists(q) else {}
    b = []; aksi = []
    for r in csv.DictReader(open(p)):
        g = lambda k: float(r[k] or 0); c = g("close")
        if not c: continue
        aksi.append(bool(b) and g("previous") and abs(g("previous")/b[-1]["c"]-1) > .001); v = g("volume"); b.append({"t": r["date"], "c": c, "o": g("open"), "h": (g("high") or c) if v else c, "l": (g("low") or c) if v else c, "v": v, "nl": g("value")})
        z = b[-1]; z["R"] = z["o"] > 0
        if not z["o"] and v and not resmi: u = Y.get(z["t"], 0)*c; z["o"] = u if u and z["l"]*.999 <= u <= z["h"]*1.001 else 0
    n = len(b); O = []
    if n < 30: return O
    K = [0]+[kunci(b, i) for i in range(1, n)]; ip = ipo_lepas(b[:70]) if b[0]["t"] > "2020-02" else None
    for i in range(5, n-1):
        x = b[i]
        if not x["v"]: continue
        ks = []
        if i == ip: ks.append("IPO")
        if i >= 61 and (K[i] or K[i-1] == 1 or i % 10 == 0 or x["c"] >= 1.07*b[i-1]["c"]) and st.median(y["nl"] for y in b[i-59:i+1]) >= 1e9:
            if K[i] == 1: ks.append("ARA")
            if K[i] == -1: ks.append("ARB"); arb_dalam(b, i) and ks.append("ARB_DALAM")
            if K[i] != 1 and K[i-1] == 1 and x["c"] < b[i-1]["c"]: ks.append("LEPAS")
            if .07 <= x["c"]/b[i-1]["c"]-1 < .36 and not aksi[i] and x["v"] >= 5*sum(z["v"] for z in b[i-19:i+1])/20: ks.append("LONJAKAN")
            if i % 10 == 0: ks.append("B")
        y = b[i+1]
        if not ks or i+11 > n or not y["v"] or any(aksi[i+1:i+11]): continue
        if not y["o"]: O += [("X_"+k, x["t"]) for k in ks]; continue
        o = y["o"]; w = b[i+1:i+11]; d, d2 = (next((1 if z["c"] <= (1-a)*o else 0 for z in w if z["c"] <= (1-a)*o or z["c"] >= (1+a)*o), None) for a in (.05, .02))
        for k in ks:
            for q in (PL if k == "B" else (k,)):
                s, h, u = PL[q]; w2 = b[i+1:i+1+h]; tu = min(z["l"] for z in w2) <= (1-u)*x["c"]; tn = max(z["h"] for z in w2) >= (1+u)*x["c"]
                O.append((k if k != "B" else "B_"+q, x["t"], tn if s > 0 else tu, tu if s > 0 else tn, None if y["c"] == o else int((y["c"] < o) == (s < 0)), None if d is None else int(d == (s < 0)), o/x["c"]-1, y["c"]/o-1, None if d2 is None else int(d2 == (s < 0)), min(z["l"] for z in b[i+1:i+11]) <= .98*o, max(z["h"] for z in b[i+1:i+11]) >= 1.02*o))
    return O
if __name__ == "__main__":
    with Pool(3) as p: E = [x for r in p.imap_unordered(saham, [(q, os.path.join(sys.argv[2], os.path.basename(q)[:-4]+"_15th.json"), len(sys.argv) > 3) for q in glob.glob(os.path.join(sys.argv[1], "*.csv"))], chunksize=12) for x in r]
    pc = lambda v: 100*f(v) if v else float("nan")
    for k in PL:
        X = [x for x in E if x[0] == k]; Y = [x for x in E if x[0] == "B_"+k]; print(f"\n{k}: {len(X)} kejadian (terbuang tanpa harga buka {sum(x[0] == 'X_'+k for x in E)}), biasa {len(Y)} (terbuang {sum(x[0] == 'X_B' for x in E)})")
        print(f"  U1 dari tutup: sempat searah {pc([x[2] for x in X]):.0f}% (biasa {pc([x[2] for x in Y]):.0f}); sempat berlawanan {pc([x[3] for x in X]):.0f}% (biasa {pc([x[3] for x in Y]):.0f})")
        print(f"  U4 celah buka tengah {100*st.median(x[6] for x in X):+.1f}% (rata {pc([x[6] for x in X]):+.1f}); buka->tutup tengah {100*st.median(x[7] for x in X):+.1f}% rata {pc([x[7] for x in X]):+.1f}")
        print(f"  dari buka, 10 hari: sempat -2% {pc([x[9] for x in X]):.0f}% (biasa {pc([x[9] for x in Y]):.0f}); sempat +2% {pc([x[10] for x in X]):.0f}% (biasa {pc([x[10] for x in Y]):.0f})")
        for nm, j in (("U2 tutup hari itu searah", 4), ("U3 5% searah lebih dulu", 5), ("U3b 2% searah lebih dulu", 8)):
            B = defaultdict(list); D = defaultdict(list); [B[x[1][:7]].append(x[j]) for x in Y if x[j] is not None]; [D[x[1][:7]].append(x[j]) for x in X if x[j] is not None]; d = {m: f(v)-f(B[m]) for m, v in D.items() if len(B[m]) >= 5}; ms = []
            for a, z in (("2020", "2022"), ("2022", "2024"), ("2024", "9")): u = [q for m in d if a <= m < z for q in D[m]]; w = [f(B[m]) for m in d if a <= m < z for _ in D[m]]; ms.append((pc(u), pc(w)))
            u = [q for m in d for q in D[m]]; w = [f(B[m]) for m in d for _ in D[m]]; t = tt([d[m] for m in sorted(d)]); print(f"  {nm}: {pc(u):.0f}% (biasa {pc(w):.0f}) n {len(u)} t {t:+.1f} | masa {' '.join(f'{a:.0f}/{b:.0f}' for a, b in ms)}", ("ARAH NYATA" if t >= 2.6 and all(a > b for a, b in ms) else "tidak nyata") if j == 5 else "")

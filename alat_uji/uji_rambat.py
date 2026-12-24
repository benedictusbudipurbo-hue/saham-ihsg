# PROTOKOL_niche4.txt U. python uji_rambat.py cache/<tgl> <folder global>
import bisect, glob, json, math, os, statistics as st, sys
from multiprocessing import Pool
SR = "FCX GDX VALE BTU XLE USO UUP EEM".split()
def satu(a):
    p, G, GS = a; k = os.path.basename(p)[:-10]
    try: b = [(x["t"], x["c"], (x.get("v") or 0)*x["c"]) for x in json.load(open(p)) if x.get("c") and "2014-06" <= x["t"] <= "2026-12-21"]
    except Exception: return []
    if k != "IHSG" and (len(b) < 800 or st.quantiles([x[2] for x in b], n=20)[14] < 1e10): return []
    o = []; T = [x[0] for x in b]; c = [x[1] for x in b]; ms = [0 if t < "2020" else 1 if t < "2023" else 2 for t in T]
    liq = [k == "IHSG" or i >= 60 and st.median(x[2] for x in b[i-60:i]) >= 1e10 for i in range(len(b))]
    HS = {}                                    # hasil per jangka dihitung sekali saja
    for h in (5, 10, 20):
        y = [None]*len(b)
        for i in range(60, len(b)-h-1):
            if liq[i] and T[i] >= "2015":
                q = c[i+1+h]/c[i+1]-1
                if abs(q) < 1: y[i] = q
        n = [[0, 0, 0] for _ in range(3)]
        for i, q in enumerate(y):
            if q is not None: m = n[ms[i]]; m[0] += 1; m[1] += q > .004; m[2] += q < -.004
        HS[h] = y, [m[1]/m[0] if m[0] else 0 for m in n], [m[2]/m[0] if m[0] else 0 for m in n]
    for s in SR:
        g = json.load(open(os.path.join(G, s+".json"))); gt = [x[0] for x in g]; gc = [x[3] for x in g]; r = [0]+[gc[i]/gc[i-1]-1 for i in range(1, len(gc))]
        s1 = [0]; s2 = [0]
        for q in r: s1.append(s1[-1]+q); s2.append(s2[-1]+q*q)
        sd = [0]*len(r)
        for j in range(250, len(r)): sd[j] = math.sqrt(max(1e-12, (s2[j]-s2[j-250])/250-((s1[j]-s1[j-250])/250)**2))
        ix = [bisect.bisect_left(gt, t)-1 for t in T]
        for w in (5, 20, 60):
            zz = [(gc[j]/gc[j-w]-1)/sd[j]/math.sqrt(w) if j >= 320 else 0 for j in range(len(gc))]
            for geser in GS:
                for ar in (1, -1):
                    I = [i for i, j in enumerate(ix) if j-geser >= 320 and zz[j-geser]*ar >= 1.5]
                    for h in (5, 10, 20):
                        y, bs, bd = HS[h]; E = [[], [], []]; last = -99
                        for i in I:
                            if i-last >= h and y[i] is not None: E[ms[i]].append(y[i]); last = i
                        if any(len(e) < n for e, n in zip(E, (15, 8, 10))): continue
                        nk = [sum(x > .004 for x in e)/len(e) for e in E]; tr = [sum(x < -.004 for x in e)/len(e) for e in E]
                        u = all(a >= .75 and a-q >= .12 for a, q in zip(nk, bs)); d = all(a >= .75 and a-q >= .12 for a, q in zip(tr, bd)); dk = min(nk) >= .68 or min(tr) >= .68
                        o.append((geser, u or d, dk, k, s, w, h, ar, nk, tr, [len(e) for e in E], [st.fmean(e) for e in E], bs))
    return o
if __name__ == "__main__":
    C, G = sys.argv[1:3]; GS = (0, 37, 83, 131, 181, 233)
    with Pool(3) as pl: X = [y for r in pl.imap_unordered(satu, [(f, G, GS) for f in glob.glob(os.path.join(C, "*_15th.json"))], chunksize=4) for y in r]
    for g in GS: q = [x for x in X if x[0] == g]; print("U geser", g, "aturan", len(q), "lolos", sum(x[1] for x in q), "dekat", sum(x[2] for x in q))
    for x in sorted((x for x in X if x[0] == 0 and (x[1] or x[2])), key=lambda x: -max(min(x[8]), min(x[9])))[:25]: print("LOLOS" if x[1] else "     ", x[3], x[4], f"{x[5]} hr {'naik' if x[7] > 0 else 'turun'} -> {x[6]} hr | naik", "/".join(f"{100*a:.0f}" for a in x[8]), "turun", "/".join(f"{100*a:.0f}" for a in x[9]), "n", x[10], "rata", "/".join(f"{100*a:+.1f}" for a in x[11]), "biasa naik", "/".join(f"{100*a:.0f}" for a in x[12]))

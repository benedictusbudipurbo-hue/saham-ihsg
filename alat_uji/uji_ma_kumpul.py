import json, glob, os, sys, math, bisect, statistics
from multiprocessing import Pool
CACHE = sys.argv[1]
def satu(p):
    try: b = [x for x in json.load(open(p)) if x.get("c")]
    except Exception: return {}
    n = len(b); c = [x["c"] for x in b]
    if n < 400: return {}
    P = [0]
    for x in c: P.append(P[-1] + x)
    ma = lambda i, k: (P[i+1]-P[i+1-k])/k
    lr = [0]+[math.log(c[i]/c[i-1]) for i in range(1, n)]
    out = {"ev": [], "ctl": []}
    val = []; kum = {14: [False]*n, 20: [False]*n}; akhir = {14: -99, 20: -99}
    s1 = s2 = 0
    for i in range(n):
        s1 += lr[i]; s2 += lr[i]**2
        if i >= 60: s1 -= lr[i-60]; s2 -= lr[i-60]**2
        v = (b[i].get("v") or 0)*c[i]; bisect.insort(val, v)
        if i >= 60: val.pop(bisect.bisect_left(val, (b[i-60].get("v") or 0)*c[i-60]))
        if i < 260: continue
        sig = math.sqrt(max(s2/60-(s1/60)**2, 0))
        for k in (14, 20):
            m = (ma(i, k), ma(i, 50), ma(i, 200))
            kum[k][i] = sig > 0 and (max(m)-min(m))/c[i] <= sig
        if i+60 >= n or val[len(val)//2] < 1e9 or not b[i].get("v") or abs(c[i]/c[i-1]-1) >= .35 or not sig: continue
        o = b[i+1].get("o")
        if not o: continue
        fw = {20: c[i+20]/o-1, 60: c[i+60]/o-1}
        balik = (c[i+60] > c[i]) != (c[i] > c[i-60])
        bes = abs(math.log(c[i+20]/c[i]))/(sig*math.sqrt(20))
        t = b[i]["t"]
        out["ctl"].append((t, fw, balik, bes))
        for k in (14, 20):
            if kum[k][i] and not any(kum[k][i-10:i]) and i-akhir[k] >= 20:
                akhir[k] = i
                m = (ma(i, k), ma(i, 50), ma(i, 200))
                pos = "atas" if c[i] > max(m) else "bawah" if c[i] < min(m) else "antara"
                out["ev"].append((k, t, pos, fw, balik, bes))
    return out
if __name__ == "__main__":
    fs = [f for f in glob.glob(os.path.join(CACHE, "*_15th.json")) if "IHSG" not in f]
    with Pool(max(2, os.cpu_count()-1)) as pl: hs = pl.map(satu, fs, chunksize=8)
    per = {}
    for h in hs:
        for t, fw, _, _ in h.get("ctl", []):
            for z, v in fw.items(): per.setdefault((t, z), []).append(v)
    med = {k: statistics.median(v) for k, v in per.items()}
    pr = lambda t: "latih" if t < "2019" else "uji"
    ctl = {}
    for h in hs:
        for t, fw, bl, bs in h.get("ctl", []):
            if t < "2011": continue
            d = ctl.setdefault(pr(t), [[], []]); d[0].append(bl); d[1].append(bs)
    for p, (bl, bs) in sorted(ctl.items()):
        print(f"PEMBANDING {p}: berbalik arah 60h {100*sum(bl)/len(bl):.1f}%  besaran median {statistics.median(bs):.3f}  n {len(bl)}")
    def tstat(xs):
        m = sum(v for _, v in xs)/len(xs); byt = {}
        for t, v in xs: byt.setdefault(t, []).append(v-m)
        se = math.sqrt(sum(sum(z)**2 for z in byt.values()))/len(xs); return m, m/se if se else 0
    for k in (14, 20):
        for p in ("latih", "uji"):
            ev = [e for h in hs for e in h.get("ev", []) if e[0] == k and e[1] >= "2011" and pr(e[1]) == p]
            if not ev: continue
            bl = 100*sum(e[4] for e in ev)/len(ev); bs = statistics.median(e[5] for e in ev)
            print(f"MA{k}/50/200 {p}: n {len(ev)}  berbalik {bl:.1f}% (pembanding {100*sum(ctl[p][0])/len(ctl[p][0]):.1f}%)  besaran {bs:.3f} (rasio median {bs/statistics.median(ctl[p][1]):.2f}; |gerak| > 2x biasa {100*sum(e[5]>2 for e in ev)/len(ev):.1f}% vs {100*sum(x>2 for x in ctl[p][1])/len(ctl[p][1]):.1f}%)")
            for pos in ("atas", "antara", "bawah"):
                xs = [e for e in ev if e[2] == pos]
                if len(xs) < 30: print("   ", pos, len(xs)); continue
                r = []
                for z in (20, 60):
                    m, t = tstat([(e[1], e[3][z]-med[(e[1], z)]) for e in xs]); md = statistics.median(e[3][z]-med[(e[1], z)] for e in xs)
                    r.append(f"{z}h rata {100*m:+.2f}% t {t:+.1f} med {100*md:+.2f}%")
                print(f"    {pos:6s} n {len(xs):5d}  " + "  ".join(r))

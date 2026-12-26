# PROTOKOL_jualbuka.txt bagian 2 (J3). python uji_jualjam.py ambil <folder negara4> <keluar> | luar <keluar> | indo <harga bei> <cache/tgl>
import glob, json, os, statistics as st, sys, time, urllib.request as Q
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 2 and st.stdev(d) else 0
AKHIR = {"SS": "2010-03-31", "SR": "2017-06", "QA": "2024"}
def unduh(a):
    k, o = a; p = os.path.join(o, k+".json")
    if os.path.exists(p): return "ada"
    for _ in range(3):
        try:
            r = json.load(Q.urlopen(Q.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{k}?period1=1096588800&period2=1798070400&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=25))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; g = r["meta"].get("gmtoffset", 0)
            json.dump([[time.strftime("%Y-%m-%d", time.gmtime(t+g)), *x] for t, *x in zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"], q["volume"]) if x[3] and x[0] and x[1] and x[2]], open(p, "w")); return "ok"
        except Exception as e:
            if "404" in str(e) or "400" in str(e): return "404"
            time.sleep(2)
    return "gagal"
def saham(p):
    k = os.path.basename(p)[:-5].rsplit(".", 1)[-1]; b = json.load(open(p)); n = len(b); O = []; tr = -99; z = AKHIR.get(k, "9")
    for i in range(61, n-1):
        t, o, h, l, c, v = b[i+1]
        if t < "2005" or t > z or not v or not b[i][5]: continue
        ps = b[i][4]; buruk = o == ps or o == c or not l*.999 <= o <= h*1.001; r = ps/b[i-1][4]-1
        L = .07 <= r < .36 and b[i][5] >= 5*sum(x[5] or 0 for x in b[i-19:i+1])/20 and i-tr >= 10
        if L: tr = i
        O.append((k, t, L, buruk, c/o-1 if not buruk and abs(c/o-1) < .5 else None, o/ps-1, (ps*sorted((x[5] or 0)*x[4] for x in b[i-59:i+1])[30]/ps) if i % 5 == 0 or L else None))
    return O
def lapor(nm, X):
    D = defaultdict(list); [D[t[:7]].append((g, g-m)) for t, g, m in X]; s = [-g for _, g, _ in X]; e = [-(g-m) for _, g, m in X]; ds = [-f(q[1] for q in v) for _, v in sorted(D.items())]
    print(f"{nm:14s} n {len(X):5d} | buka lebih tinggi daripada tutup: rata {100*f(s):+.2f}% tengah {100*st.median(s):+.2f}% sering {100*f(q > 0 for q in s):.0f}% | di atas saham lain {100*f(e):+.2f}% t {tt(ds):+.1f} tanpa 1% {100*f(sorted(e)[:-max(1, len(e)//100)]):+.2f}"); return ds
if __name__ == "__main__":
    if sys.argv[1] == "ambil":
        K = sorted(os.path.basename(p)[2:-5] for p in glob.glob(os.path.join(sys.argv[2], "s_*.json")) if not os.path.basename(p).startswith("s__")); os.makedirs(sys.argv[3], exist_ok=True)
        with ThreadPoolExecutor(8) as ex: r = list(ex.map(unduh, [(k, sys.argv[3]) for k in K]))
        print(len(K), {x: r.count(x) for x in set(r)})
    elif sys.argv[1] == "luar":
        with Pool(3) as p: E = [x for r in p.imap_unordered(saham, glob.glob(os.path.join(sys.argv[2], "*.json")), chunksize=8) for x in r]
        J = defaultdict(lambda: [0, 0]); N = defaultdict(list)
        for k, t, L, bu, g, _, nl in E: J[k, t[:4]][0] += bu; J[k, t[:4]][1] += 1; nl is not None and N[k, t[:4]].append(nl)
        MD = {q: st.median(v) for q, v in N.items()}; ok = {q for q, (a, b) in J.items() if a <= .4*b}
        print("porsi harga buka meragukan per bursa:", {k: f"{100*sum(a for (q, _), (a, b) in J.items() if q == k)/sum(b for (q, _), (a, b) in J.items() if q == k):.0f}%, tahun dipakai {sum(q[0] == k for q in ok)}/{sum(q[0] == k for q in J)}" for k in sorted({q[0] for q in J})})
        R = defaultdict(list); [R[k, t].append(g) for k, t, L, bu, g, _, nl in E if g is not None and (k, t[:4]) in ok]; R = {q: f(v) for q, v in R.items() if len(v) >= 8}; Z = []; nb = nj = 0
        for k in sorted({x[0] for x in E}):
            X = [(t, g, R[k, t]) for q, t, L, bu, g, _, nl in E if q == k and L and g is not None and nl >= MD[k, t[:4]] and (k, t) in R and (k, t[:4]) in ok]
            if len(X) < 50: print(k, len(X), "kejadian, tidak cukup"); continue
            lapor(k, X); nj += 1; nb += -f(g-m for _, g, m in X) > 0; Z += X
        t = tt(lapor("GABUNGAN", Z)); print(f"searah {nb}/{nj} bursa, t {t:+.1f} ->", "LOLOS" if nb >= 4 and t >= 2 else "TIDAK LOLOS")
    else:
        import uji_jualbuka as U
        FB, C = sys.argv[2:4]
        with Pool(3) as p:
            B = [x for r in p.imap_unordered(U.saham, [(q, os.path.join(C, os.path.basename(q)[:-4]+"_15th.json")) for q in glob.glob(os.path.join(FB, "*.csv"))], chunksize=12) for x in r]; Y = [x for r in p.imap_unordered(U.saham, [("", q) for q in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in q], chunksize=12) for x in r if x[1] < "2020"]
        for nm, X, a, z in (("BEI 2020-26", B, "2020", "9"), ("  2020-21", B, "2020", "2022"), ("  2022-23", B, "2022", "2024"), ("  2024-26", B, "2024", "9"), ("Yahoo 2015-19", Y, "2015", "2020")):
            R = defaultdict(list); [R[x[1]].append(x[2][0]) for x in X if x[0] == "H" and x[2][0] is not None]; lapor(nm, [(x[1], x[2][0], f(R[x[1]])) for x in X if x[0] == "L" and a <= x[1] < z and len(R[x[1]]) >= 20 and x[2][0] is not None])

# Uji kekokohan pola keluarga D (geser ambang + per tahun). python uji_asing_kokoh.py cache/<tgl> <folder prices BEI>
import csv, glob, json, math, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from latihan import fraksi
def satu(a):
    p, D = a; k = os.path.basename(p)[:-10]; q = os.path.join(D, k+".csv")
    if not os.path.exists(q): return []
    try: b = [x for x in json.load(open(p)) if x.get("c") and x.get("h") and x.get("l") and x.get("o") and "2019-06" <= x["t"] <= "2026-12-21"]
    except Exception: return []
    A = {}
    for r in csv.DictReader(open(q, encoding="utf-8")):
        try: A[r["date"]] = tuple(float(r[z] or 0) for z in ("volume", "value", "frequency", "foreign_buy", "foreign_sell", "non_regular_value"))
        except ValueError: pass
    n = len(b); out = []; c = [x["c"] for x in b]; nl = [(x.get("v") or 0)*x["c"] for x in b]; e = [A.get(x["t"]) for x in b]
    for i in range(61, n-1):
        z = e[i]; y = b[i+1]
        if not z or not z[0] or not z[2] or not (y.get("v") or 0) or not (b[i].get("v") or 0): continue
        med = st.median(nl[i-59:i+1])
        if med < 1e9 or abs(y["o"]/c[i]-1) > .36: continue
        w = [t[2] for t in e[i-19:i] if t]
        if len(w) < 15: continue
        m = y["o"]+fraksi(y["o"]); h20 = c[i+20]/m-1.004 if i+20 < n and all(abs(c[j]/c[j-1]-1) < .36 for j in range(i+2, i+21)) else None
        v20 = sum(x.get("v") or 0 for x in b[i-19:i+1])/20
        out.append((b[i]["t"], k, c[i]/c[i-1]-1, z[2]/(st.fmean(w) or 1), (z[3]-z[4])/z[0], med, c[i]/c[i-60]-1, c[i]/c[i-20]-1, z[5]/z[1] if z[1] else 0, y["c"]/y["o"]-1, h20, (b[i].get("v") or 0)/v20 if v20 else 0))
    return out
def cetak(nm, L, D1, D20, h):
    j, f, B = (9, lambda v: v < -.004, D1) if h == 1 else (10, lambda v: v > 0, D20)
    L = [x for x in L if x[j] is not None]
    if len(L) < 12: print(f"  {nm:58s} n {len(L)}"); return
    S = defaultdict(list)
    for x in L: S[x[0]].append(f(x[j])-B[x[0]][0])
    d = st.fmean(v for g in S.values() for v in g); se = math.sqrt(sum(sum(v-d for v in g)**2 for g in S.values()))/len(L)
    print(f"  {nm:58s} n {len(L):5d} {len(S):4d} tgl {len({x[1] for x in L}):3d} sh | tepat {100*sum(f(x[j]) for x in L)/len(L):.0f}% selisih {100*d:+.0f} (t {d/se if se else 0:+.1f}) | rata {100*st.fmean(x[j] for x in L):+.1f}% di atas biasa {100*st.fmean(x[j]-B[x[0]][1] for x in L):+.1f}% tengah {100*st.median(x[j] for x in L):+.1f}%")
if __name__ == "__main__":
    fs = [(f, sys.argv[2]) for f in glob.glob(os.path.join(sys.argv[1], "*_15th.json")) if "IHSG" not in f]
    with Pool(3) as pl: X = [y for r in pl.imap_unordered(satu, fs, chunksize=12) for y in r]
    g = defaultdict(list); [g[x[0]].append(x) for x in X]; D1 = {t: (sum(x[9] < -.004 for x in v)/len(v), st.fmean(x[9] for x in v)) for t, v in g.items()}; D20 = {}
    for t, v in g.items():
        w = [x[10] for x in v if x[10] is not None]
        if w: D20[t] = (sum(q > 0 for q in w)/len(w), st.fmean(w))
    print("baris", len(X)); c1 = lambda n, f: cetak(n, [x for x in X if f(x)], D1, D20, 1); c20 = lambda n, f: cetak(n, [x for x in X if f(x)], D1, D20, 20)
    print("LONJAKAN, besok tutup < buka"); 
    for r in (.05, .07, .1, .15): [c1(f"naik >= {100*r:.0f}% & frekuensi >= {q}x", lambda x: x[2] >= r and x[3] >= q) for q in (2, 3, 5, 8)]
    for y in range(2020, 2027): c1(f"{y}: naik >= 7% & frekuensi >= 5x", lambda x: x[0][:4] == str(y) and x[2] >= .07 and x[3] >= 5)
    c1("naik >= 7%, frekuensi >= 5x TAPI volume < 5x", lambda x: x[2] >= .07 and x[3] >= 5 and x[11] < 5); c1("naik >= 7%, volume >= 5x TAPI frekuensi < 5x", lambda x: x[2] >= .07 and x[3] < 5 and x[11] >= 5)
    for a, z in ((1e9, 3e9), (3e9, 1e10), (1e10, 5e10), (5e10, 9e99)): c1(f"  transaksi biasa Rp{a/1e9:.0f}-{min(z/1e9, 999):.0f} M", lambda x: a <= x[5] < z and x[2] >= .07 and x[3] >= 5)
    print("ASING MEMBORONG saham besar yang jatuh, untung 20 hari")
    for r in (-.2, -.3, -.4): [c20(f"turun >= {-100*r:.0f}% 60 hari, >= Rp{m/1e9:.0f} M, asing bersih >= {100*q:.0f}%", lambda x: x[6] <= r and x[5] >= m and x[4] >= q) for m in (1e10, 5e10) for q in (.1, .2, .3)]
    c20("sama (30%, Rp50 M) TANPA syarat asing", lambda x: x[6] <= -.3 and x[5] >= 5e10); c20("sama, asing JUAL bersih >= 20%", lambda x: x[6] <= -.3 and x[5] >= 5e10 and x[4] <= -.2); c20("asing bersih >= 20%, Rp50 M, TIDAK jatuh", lambda x: x[6] > -.3 and x[5] >= 5e10 and x[4] >= .2)
    for y in range(2020, 2027): c20(f"{y}: 30%, Rp50 M, 20%", lambda x: x[0][:4] == str(y) and x[6] <= -.3 and x[5] >= 5e10 and x[4] >= .2)
    print("NEGO BESAR sesudah naik, untung 20 hari")
    for r in (.15, .25, .4): [c20(f"naik >= {100*r:.0f}% 20 hari, Rp1-{m/1e9:.0f} M, nego >= {q}x reguler", lambda x: x[7] >= r and x[5] < m and x[8] >= q) for m in (3e9, 1e10) for q in (.5, 1, 2)]
    for y in range(2020, 2027): c20(f"{y}: 25%, Rp1-3 M, 1x", lambda x: x[0][:4] == str(y) and x[7] >= .25 and x[5] < 3e9 and x[8] >= 1)

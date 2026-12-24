# Lanjutan keluarga D: saham sangat likuid yang jatuh dalam (tanpa data asing), 2013-2026, jeda 20 hari per saham, t dikelompokkan per BULAN. python uji_raksasa_jatuh.py cache/<tgl>
import glob, json, math, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from latihan import fraksi
def satu(p):
    try: b = [x for x in json.load(open(p)) if x.get("c") and x.get("o") and "2012-06" <= x["t"] <= "2026-12-21"]
    except Exception: return []
    k = os.path.basename(p)[:-10]; n = len(b); c = [x["c"] for x in b]; nl = [(x.get("v") or 0)*x["c"] for x in b]; out = []
    for i in range(61, n-20):
        y = b[i+1]
        if not nl[i] or not (y.get("v") or 0): continue
        med = st.median(nl[i-59:i+1])
        if med < 1e10 or abs(y["o"]/c[i]-1) > .36 or any(abs(c[j]/c[j-1]-1) > .36 for j in range(i-59, i+21)): continue
        m = y["o"]+fraksi(y["o"]); out.append((b[i]["t"], k, med, c[i]/c[i-60]-1, i, c[i+20]/m-1.004, c[i+60]/m-1.004 if i+60 < n else None, min(c[i+1:i+21])/m-1))
    return out
if __name__ == "__main__":
    with Pool(3) as pl: H = pl.map(satu, [f for f in glob.glob(os.path.join(sys.argv[1], "*_15th.json")) if "IHSG" not in f], chunksize=12)
    B = defaultdict(list)
    for h in H:
        for x in h: B[x[0]].append((x[5], x[6]))
    B = {t: (st.fmean(q[0] > 0 for q in v), st.fmean(q[0] for q in v), st.fmean([q[1] for q in v if q[1] is not None] or [0])) for t, v in B.items()}
    def pilih(r, m, a="2013", z="2027"):
        o = []
        for h in H:
            last = -99
            for x in h:
                if a <= x[0] < z and x[2] >= m and x[3] <= r and x[4]-last >= 20: o.append(x); last = x[4]
        return o
    def cetak(nm, L):
        if len(L) < 8: print(f"{nm:40s} n {len(L)}"); return
        S = defaultdict(list); [S[x[0][:7]].append(x[5]-B[x[0]][1]) for x in L]; d = st.fmean(v for g in S.values() for v in g); se = math.sqrt(sum(sum(v-d for v in g)**2 for g in S.values()))/len(L)
        w = [x[6] for x in L if x[6] is not None]
        print(f"{nm:40s} n {len(L):4d} {len(S):3d} bln {len({x[1] for x in L}):3d} sh | naik {100*sum(x[5] > 0 for x in L)/len(L):.0f}% (biasa {100*st.fmean(B[x[0]][0] for x in L):.0f}) rata {100*st.fmean(x[5] for x in L):+.1f}% tengah {100*st.median(x[5] for x in L):+.1f}% di atas biasa {100*d:+.1f}% (t bulan {d/se:+.1f}) | 60 hari rata {100*st.fmean(w):+.1f}% naik {100*sum(v > 0 for v in w)/len(w):.0f}% | turun >15% di tengah jalan {100*sum(x[7] <= -.15 for x in L)/len(L):.0f}%")
    for m in (1e10, 5e10, 1e11):
        for r in (-.2, -.3, -.4, -.5): cetak(f"turun >= {-100*r:.0f}% 60 hari, >= Rp{m/1e9:.0f} M", pilih(r, m))
    for y in range(2013, 2027): cetak(f"  {y}: 40%, Rp50 M", pilih(-.4, 5e10, str(y), str(y+1)))
    for y in range(2013, 2027): cetak(f"  {y}: 30%, Rp50 M", pilih(-.3, 5e10, str(y), str(y+1)))

# "Tunggu turun dulu" sesudah lonjakan (naik >= 7%, volume >= 5x) + kandidat naik energi, per tahun. python uji_tunggu.py cache/<tgl>
import glob, json, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
F = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, F)
def satu(p):
    try: b = [x for x in json.load(open(p)) if x.get("c") and x.get("h") and x.get("l") and x.get("o") and "2014-06" <= x["t"] <= "2026-12-21"]
    except Exception: return []
    k = os.path.basename(p)[:-10]; out = []; n = len(b); c = [x["c"] for x in b]; v = [x.get("v") or 0 for x in b]
    for i in range(61, n-20):
        if b[i]["t"] < "2015" or not v[i] or not v[i+1]: continue
        if st.median(v[j]*c[j] for j in range(i-59, i+1)) < 1e9 or any(abs(c[j]/c[j-1]-1) > .36 for j in range(i, i+21)): continue
        o = b[i+1]["o"]
        if abs(o/c[i]-1) > .36: continue
        w = [x for x in b[i+1:i+21] if x.get("v")] or [b[i+1]]
        lo = lambda h: min([min(x["l"], x["c"]) for x in b[i+1:i+1+h] if x.get("v")] or [o])/o-1
        g = c[i]/c[i-1]-1; vx = v[i]/(sum(v[i-19:i+1])/20)
        out.append((b[i]["t"], k, .07 <= g and vx >= 5, lo(1), lo(3), lo(5), lo(10), lo(20), c[i+10]/o-1, c[i+20]/o-1, max(x["h"] for x in w)/o-1, c[i]/c[i-60]-1 >= .5 and sum(v[i-4:i+1])/5 >= 2*sum(v[i-19:i+1])/20, st.pstdev([c[j]/c[j-1]-1 for j in range(i-59, i)])))
    return out
if __name__ == "__main__":
    with Pool(3) as pl: X = [y for r in pl.imap_unordered(satu, [f for f in glob.glob(os.path.join(sys.argv[1], "*_15th.json")) if "IHSG" not in f], chunksize=12) for y in r]
    P = lambda L, f: f"{100*sum(map(f, L))/max(len(L), 1):.0f}"
    def cetak(nm, L): print(f"{nm:12s} n {len(L):6d} {len({x[1] for x in L}):3d} sh | sentuh -2% dalam 1/3/5/10/20 hr: "+"/".join(P(L, lambda x: x[j] <= -.02) for j in range(3, 8))+" | -5% 1/3/5/10/20: "+"/".join(P(L, lambda x: x[j] <= -.05) for j in range(3, 8))+" | -10% 5/10/20: "+"/".join(P(L, lambda x: x[j] <= -.10) for j in (5, 6, 7))+f" | tengah 10 hr {100*st.median(x[8] for x in L):+.1f}% 20 hr {100*st.median(x[9] for x in L):+.1f}%")
    S = [x for x in X if x[2]]; cetak("SEMUA HARI", X); cetak("LONJAKAN", S)
    for a, z in ((0, .025), (.025, .04), (.04, .06), (.06, 9)): cetak(f"gjlk {a}+ biasa", [x for x in X if a <= x[12] < z and not x[2]]); cetak("   lonjakan", [x for x in S if a <= x[12] < z])
    for y in range(2015, 2027): cetak(str(y), [x for x in S if x[0][:4] == str(y)])
    for h, j in ((5, 5), (10, 6)):
        T = [x for x in S if x[j] > -.02]; print(f"tidak pernah -2% dalam {h} hari: {len(T)} dari {len(S)}, 20 hari kemudian tengah {100*st.median(x[9] for x in T):+.0f}% rata {100*st.fmean(x[9] for x in T):+.0f}%")
    # tunggu di -5% selama 10 hari vs beli di buka, hasil 20 hari sesudah sinyal (kedua cara dinilai pada hari yang sama)
    A = [x[9]-.004 for x in S]; B = [(1+x[9])/.95-1.004 if x[6] <= -.05 else 0 for x in S]; print(f"beli di buka: rata {100*st.fmean(A):+.2f}% tengah {100*st.median(A):+.1f}% | antre di -5% (tidak terisi = 0): rata {100*st.fmean(B):+.2f}% tengah {100*st.median(B):+.1f}% terisi {P(S, lambda x: x[6] <= -.05)}%")
    from laporan_ihsg import FOLDER
    try: sek = {r["kode"]: r for r in __import__("csv").DictReader(open(os.path.join(F, "daftar_emiten.csv"), encoding="utf-8"))}; print(list(next(iter(sek.values())).items())[:8])
    except Exception as e: print(e)

# PROTOKOL_niche5.txt AA. python uji_ipo_anak.py cache/<tgl>
import bisect, csv, json, os, statistics as st, sys
A = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); C = sys.argv[1]
ih = [(x["t"], x["c"]) for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")]; T = [x[0] for x in ih]; I = [x[1] for x in ih]
W = ((-120, -61), (-60, -21), (-20, -1), (0, 0), (1, 5), (1, 20), (1, 60), (1, 120)); N = ["-120..-61", "-60..-21", "-20..-1", "hari catat", "+5", "+20", "+60", "+120"]; R = []
def seri(k):
    b = [(x["t"], x["c"]) for x in json.load(open(os.path.join(C, k+"_15th.json"))) if x.get("c")]
    try: dv = {d[0]: float(d[1]) for d in json.load(open(os.path.join(C, k+"_div.json")))}
    except Exception: dv = {}
    X = [x[0] for x in b]; tr = [1.0]
    for i in range(1, len(b)): d = sum(v for t, v in dv.items() if X[i-1] < t <= X[i]); tr.append(tr[-1]*(b[i][1]+d)/b[i-1][1])
    return X, [tr[bisect.bisect_right(X, t)-1] if X[0] <= t else None for t in T]
for r in csv.DictReader(open(os.path.join(A, "ipo_anak.csv"), encoding="utf-8")):
    try: X, s = seri(r["induk"])
    except Exception: print("tidak ada data", r["induk"]); continue
    z = bisect.bisect_left(T, r["tanggal"])
    def g(i, a, b):
        u, v = i+a-1, i+b
        return s[v]/s[u]-I[v]/I[u] if u >= 0 and v < len(T) and s[u] and s[v] else None
    o = [g(z, a, b) for a, b in W]; bi = []
    for a, b in W: q = [x for x in (g(i, a, b) for i in range(60, len(T), 3) if abs(i-z) > 130) if x is not None]; bi.append(sum(x > 0 for x in q)/len(q) if q else None)
    R.append((r, r["tanggal"], o, bi)); print(f'{r["tanggal"]} {r["induk"]}<-{r["anak"]:5s}', " ".join("   --  " if x is None else f"{100*x:+6.1f}%" for x in o))
def ring(nm, Q):
    print(nm)
    for j, n in enumerate(N):
        q = [(o[j], b[j]) for _, _, o, b in Q if o[j] is not None and b[j] is not None]
        if len(q) >= 5: v = [x for x, _ in q]; print(f"   {n:11s} n {len(q)} naik {100*sum(x > 0 for x in v)/len(v):.0f}% (biasa {100*st.fmean(b for _, b in q):.0f}) tengah {100*st.median(v):+.1f}% rata {100*st.fmean(v):+.1f}%")
ring("SEMUA", R); ring("s.d. 2019", [x for x in R if x[1] < "2020"]); ring("sejak 2020", [x for x in R if x[1] >= "2020"])
ring("induk sudah naik >10% di -60..-1", [x for x in R if x[2][1] is not None and x[2][1]+x[2][2] > .1]); ring("induk belum naik", [x for x in R if x[2][1] is not None and x[2][1]+x[2][2] <= .1])

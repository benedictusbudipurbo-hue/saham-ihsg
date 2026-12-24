# PROTOKOL_gabungan.txt tambahan. python uji_indeks_banding.py <folder BEI> <jkse_lama.json> <cache>
import bisect, csv, glob, json, os, statistics as st, sys
from collections import defaultdict
from datetime import date
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import uji_indeks as X, uji_backtest as U, sektor as K
F, J, C = sys.argv[1:4]; A = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); D = {os.path.basename(p)[:-4]: X.baca(p) for p in glob.glob(os.path.join(F, "*.csv"))}
ih = {x["t"]: x["c"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")}; TI = sorted(ih); I = lambda t: ih[TI[bisect.bisect_right(TI, t)-1]]
R = defaultdict(set); [R[r["umum"], r["efektif"], r["indeks"]].add((r["kode"], r["arah"])) for r in csv.DictReader(open(os.path.join(A, "indeks_msci.csv"), encoding="utf-8"))]
N = ("20h sebelum", "hari umum", "umum->efektif", "hari efektif", "+5"); T = {a: [[] for _ in N] for a in ("keluar", "biasa")}
for (u, e, ix), S in sorted(R.items()):
    kel = {k for k, a in S if a != "masuk"}; mas = {k for k, a in S if a == "masuk"}; o = {"keluar": [[] for _ in N], "biasa": [[] for _ in N], "masuk": [[] for _ in N]}
    for k, (b, KK) in D.items():
        t = [x[0] for x in b]; a = bisect.bisect_left(t, u); z = bisect.bisect_right(t, e)-1
        if a < 61 or a >= len(t) or st.median(x[4] for x in b[a-60:a]) < 1e9: continue
        g = "keluar" if k in kel else "masuk" if k in mas else "biasa"
        for j, (p, q) in enumerate(((a-20, a-1), (a-1, a), (a, z), (z-1, z), (z, z+5))):
            if q < len(t): v = KK[q]/KK[p]/(I(t[q])/I(t[p]))-1; o[g][j].append(v); T[g][j].append(v) if g in T else 0
    print(ix, e, " || ".join(f"{g}: "+" ".join(f"{100*st.median(q):+.0f}({100*sum(x < 0 for x in q)/len(q):.0f}%)" if q else "-" for q in o[g])+f" n{len(o[g][0])}" for g in ("keluar", "masuk", "biasa")))
    if o["keluar"][0] and ix == "MSCI": print("     IHSG umum->efektif", f"{100*(I(e)/I(u)-1):+.1f}%")
for g in T: print("SEMUA", g, " | ".join(f"{n} {100*st.median(q):+.1f} kalah {100*sum(x < 0 for x in q)/len(q):.0f}% n{len(q)}" for n, q in zip(N, T[g])))
G = defaultdict(list)
for r in csv.DictReader(open(os.path.join(A, "daftar_emiten.csv"), encoding="utf-8")):
    k = r["kode"]; pf = os.path.join(C, k+"_fund.json")
    if k not in D or not os.path.exists(pf): continue
    b, KK = D[k]; t = [x[0] for x in b]; fu = json.load(open(pf, encoding="utf-8")); pr = K.profil_untuk(k, r["nama"], r["sektor"] or ""); sim = {}
    for nm, a0, z0 in (("2 Jan-21 Des 2026", "2026-01-02", "2026-12-21"), ("15 Okt-21 Des 2026", "2026-10-15", "2026-12-21"), ("16 Nov-21 Des 2026", "2026-11-16", "2026-12-21")):
        a = bisect.bisect_right(t, a0)-1; z = bisect.bisect_right(t, z0)-1
        if a < 61 or z <= a or st.median(x[4] for x in b[a-60:a]) < 1e9: continue
        try: f = U.skor_pada(fu, date.fromisoformat(a0), b[a][1], r["sektor"] or "", pr, sim) if fu else None
        except Exception: f = None
        if f is not None: G[nm, "kuat" if f >= 4 else "baik" if f >= 2 else "netral" if f >= 0 else "lemah"].append((KK[z]/KK[a]-1, k))
for nm in ("2 Jan-21 Des 2026", "15 Okt-21 Des 2026", "16 Nov-21 Des 2026"): print(nm, "|", " | ".join(f"{g} n{len(q)} tengah {100*st.median(x for x, _ in q):+.0f}% turun {100*sum(x < 0 for x, _ in q)/len(q):.0f}% turun>30% {100*sum(x < -.3 for x, _ in q)/len(q):.0f}%" for g in ("kuat", "baik", "netral", "lemah") if (q := G[nm, g])), "| IHSG", f"{100*(I(nm and '2026-12-21')/I({'2': '2026-01-02', '15': '2026-10-15', '16': '2026-11-16'}[nm.split()[0]])-1):+.0f}%")

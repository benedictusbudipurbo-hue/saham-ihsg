# PROTOKOL_nyata.txt. python uji_nyata.py <cache> <jkse_lama.json> yahoo|lama|bei <folder harga>
import csv, glob, json, math, os, random, statistics as st, sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
import skor_baru as SB
from uji_portofolio import tegang
from uji_irisan import satu
from uji_jumlah import dd
GS = (0, 5, 10, 15); pr = math.prod
def baca(a):
    p, H = a; return os.path.basename(p)[:-4], {r["date"]: (float(r["bid"] or 0), float(r["offer"] or 0), float(r["close"] or 0)) for r in csv.DictReader(open(p)) if r["date"] in H}
if __name__ == "__main__":
    C, J, md, FL = sys.argv[1:5]; W = timezone(timedelta(hours=7)); q = json.load(open(J))["chart"]["result"][0]
    D = {datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"): x for t, x in zip(q["timestamp"], q["indicators"]["quote"][0]["close"]) if x}
    D = {t: x for t, x in D.items() if "1998-07" < t < "2012"} if md == "lama" else {x["t"]: x["c"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")}
    ND = os.environ.get("ND"); T = sorted(D); ci = [D[t] for t in T]; n = len(T); z = tegang(ci); rd = random.Random(23); aw = {"lama": "2004-11", "yahoo": "2018-12-28", "bei": "2021-03"}[md]; aw = "2011-12-28" if ND == "2012" else aw; ak = "2019-01-04" if ND == "2012" else "2100"
    M = {s: [i for i in range(270, n-2) if T[i-s][:7] != T[i-s-1][:7] and aw <= T[i] < ak] for s in GS}; semua = sorted({T[i] for L in M.values() for i in L})
    pp = [p for p in sorted(glob.glob(os.path.join(FL, {"lama": "*.json", "yahoo": "*_15th.json", "bei": "*.csv"}[md]))) if "IHSG" not in p]
    with Pool(3) as pl:
        R = sorted((x for x in pl.imap_unordered(satu, [(p, T, semua, md) for p in pp], chunksize=15) if x), key=lambda x: x[0]); BO = dict(pl.imap_unordered(baca, [(p, {T[i+1] for L in M.values() for i in L}) for p in pp], chunksize=15)) if md == "bei" else {}
    w = json.load(open(os.path.join(A, "..", "bobot_biasa.json")))["20"]; NM = list(w); w0 = list(w.values()); PR = {x[0]: x[2] for x in R}; F = {}
    for t in semua:
        q = [(x[0], x[1][t]) for x in R if t in x[1]]
        if len(q) >= (25 if md == "lama" else 50): F[t] = ([k for k, _ in q], list(zip(*[SB.rank([f[j] for _, f in q]) for j in range(13)])), {k: f[12] for k, f in q})
    ST = {s: [(i, b, {k: PR[k][b+1]/PR[k][i+1] for k in F[T[i]][0] if PR[k][i+1]} if T[i] in F else {}) for i, b in zip(M[s], M[s][1:])] for s in GS}; I = {s: [ci[b+1]/ci[i+1] for i, b, _ in ST[s]] for s in GS}
    def pilih(bb):
        o = {}
        for t, (K, rk, _) in F.items(): sc = [sum(a*b for a, b in zip(bb, r)) for r in rk]; o[t] = [K[i] for i in sorted(range(len(K)), key=lambda i: -sc[i])[:len(K)//5]]
        return o
    CT = defaultdict(int)
    def jalan(s, P, tun=False, nyata=False, hmin=0):
        v = []; pg = []
        for i, b, r in ST[s]:
            t = T[i]; t1 = T[i+1]; q = [] if t not in P or tun and z[i] else [k for k in P[t] if k in r and (not hmin or F[t][2][k] >= hmin)]; sp = set(pg)
            if nyata:
                qq = []
                for k in q:
                    x = BO[k].get(t1)
                    if k not in sp and (not x or not x[1]): CT["tak bisa beli"] += 1; continue
                    qq.append(k)
                q = qq; bi = 0; sq = set(q)
                for k in q:
                    if k not in sp: x = BO[k][t1]; bi += (x[1]/x[2]-1+.0015)/len(q); CT["beli"] += 1
                for k in pg:
                    if k not in sq:
                        x = BO[k].get(t1); CT["jual"] += 1
                        if not x or not x[0]: bi += .1/len(pg); CT["tak ada bid"] += 1
                        else: bi += (1-x[0]/x[2]+.0025)/len(pg)
            else: sq = set(q); bi = .003*((len(sq-sp)/len(q) if q else 0)+(len(sp-sq)/len(pg) if pg else 0))
            v.append((st.fmean(r[k] for k in q) if q else 1)*(1-bi)); pg = q
        return v
    kum = lambda v: [pr(v[:i+1]) for i in range(len(v))]; f = lambda V: f"{100*(st.fmean(pr(v) for v in V)-1):+.0f} [{' '.join(f'{100*(pr(v)-1):+.0f}' for v in V)}] dd {st.fmean(dd(kum(v)) for v in V):.0f} menang {sum(pr(v) > pr(I[s]) for s, v in zip(GS, V))}/4"; lg = lambda V: st.fmean(math.log(pr(v)) for v in V)
    P0 = pilih(w0); S0 = [jalan(s, P0) for s in GS]; print("==", md, "saham", len(R), T[M[0][0]], T[M[0][-1]], "bulan", len(I[0]), "| IHSG", f([I[s] for s in GS]))
    if ND:
        ny = md == "bei"; US = [jalan(s, P0, False, ny) for s in GS]; j = NM.index; RA = {"skor 13 ciri": w0, "MA200": [int(u == j("ma200")) for u in range(13)], "PUNCAK": [int(u == j("dd52")) for u in range(13)]}
        ac = sorted(lg([jalan(s, PA, False, ny) for s in GS]) for _ in range(200) for PA in [{t: rd.sample(K, len(K)//5) for t, (K, _, _) in F.items()}])
        for nm, bb in RA.items():
            P = pilih(bb); V = [jalan(s, P, False, ny) for s in GS]; o = [sum(sorted(math.log(a/b) for a, b in zip(v, I[s]))[:-5]) for s, v in zip(GS, V)]; gt = [len(set(P[T[i]])-set(P[T[b]]))/len(P[T[i]]) for s in GS for i, b, _ in ST[s] if T[i] in P and T[b] in P]
            print(f"ND {nm:12s}", f(V), "| kalahkan skor", sum(pr(a) > pr(b) for a, b in zip(V, US)), "/4 | kalahkan acak", f"{100*sum(x < lg(V) for x in ac)/200:.0f}% | tanpa 5 bulan terbaik vs IHSG", [f"{100*(math.exp(x)-1):+.0f}" for x in o], "| harga>=200", f([jalan(s, P, False, ny, 200) for s in GS]), "| tunai tegang", f([jalan(s, P, True, ny) for s in GS]), f"| ganti isi {100*st.fmean(gt):.0f}% | sama dgn skor {100*st.fmean(len(set(P[t]) & set(P0[t]))/len(P[t]) for t in P):.0f}%")
        sys.exit()
    if md == "bei":
        print("NA biaya tetap: tanpa keluar", f(S0), "| tunai saat tegang", f([jalan(s, P0, True) for s in GS])); N1 = [jalan(s, P0, False, True) for s in GS]; print("NA biaya NYATA: tanpa keluar", f(N1), dict(CT)); print("NA biaya NYATA: tunai saat tegang", f([jalan(s, P0, True, True) for s in GS])); print("NA biaya NYATA, harga >=200: tanpa keluar", f([jalan(s, P0, False, True, 200) for s in GS]), "| tunai saat tegang", f([jalan(s, P0, True, True, 200) for s in GS]))
        ac = []
        for _ in range(200): PA = {t: rd.sample(K, len(K)//5) for t, (K, _, _) in F.items()}; ac.append(lg([jalan(s, PA, False, True) for s in GS]))
        print(f"NA acak biaya nyata: tengah {100*(math.exp(st.median(ac))-1):+.0f}, skor mengalahkan {100*sum(x < lg(N1) for x in ac)/200:.0f}%"); pu = lambda V: st.fmean(1 for _ in V)
        SP = defaultdict(list)
        for t, (K, _, _) in F.items():
            i = T.index(t)
            for nm, KK in (("semua", K), ("skor teratas", P0[t])):
                for k in KK:
                    x = BO[k].get(T[i+1])
                    if x and x[0] and x[1]: g = x[2]; SP[nm, "<100" if g < 100 else "100-199" if g < 200 else "200-499" if g < 500 else "500-1999" if g < 2000 else ">=2000"].append(x[1]/x[0]-1)
        print("selisih bid-offer tengah / rata:", {k: f"{100*st.median(v):.2f}/{100*st.fmean(v):.2f}% n{len(v)}" for k, v in sorted(SP.items())}); sys.exit()
    print("NB skor 13 ciri", f(S0)); tn = [1 if x > 0 else -1 for x in w0]
    for j in range(13): V = [jalan(s, pilih([tn[j] if u == j else 0 for u in range(13)])) for s in GS]; print(f"  hanya {NM[j]:7s}", f(V), "| mengalahkan skor", sum(pr(a) > pr(b) for a, b in zip(V, S0)), "/4")
    KL = {"pendek": ("r1", "r5", "posisi", "volx"), "tren": ("r20", "r60", "mom12", "ma50", "ma200"), "puncak": ("dd52",), "gejolak": ("vol60",), "ukuran": ("nilai", "harga")}
    for nm, L in KL.items():
        for lb, bb in (("tanpa", [0 if NM[j] in L else w0[j] for j in range(13)]), ("hanya", [w0[j] if NM[j] in L else 0 for j in range(13)])): V = [jalan(s, pilih(bb)) for s in GS]; print(f"  {lb} keluarga {nm:8s}", f(V), "| mengalahkan skor", sum(pr(a) > pr(b) for a, b in zip(V, S0)), "/4")
    V = [jalan(s, pilih(tn)) for s in GS]; print("  sama berat", f(V), f"log {100*lg(V)/lg(S0):.0f}% dari skor"); ac = [lg([jalan(s, PP) for s in GS]) for _ in range(120) for PP in [pilih([a*rd.random() for a in tn])]]; print(f"  120 bobot acak tanda benar: tengah {100*(math.exp(st.median(ac))-1):+.0f} (log {100*st.median(ac)/lg(S0):.0f}% dari skor), 5% terburuk {100*(math.exp(sorted(ac)[6])-1):+.0f}, skor mengalahkan {100*sum(x < lg(S0) for x in ac)/120:.0f}%")
    for nm, tun in (("tanpa keluar", False), ("tunai saat tegang", True)):
        o = []
        for s in GS: e = sorted(math.log(a/b) for a, b in zip(jalan(s, P0, tun), I[s])); o.append((sum(e), sum(e[:-3]), sum(e[:-5]), sum(x > 0 for x in e)/len(e), sum(e[5:])))
        print("NC", nm, "selisih log lawan IHSG semua / tanpa 3 / tanpa 5 bulan terbaik:", [f"{100*(math.exp(a)-1):+.0f}/{100*(math.exp(b)-1):+.0f}/{100*(math.exp(c)-1):+.0f}" for a, b, c, *_ in o], "tanpa 5 terburuk", [f"{100*(math.exp(x[4])-1):+.0f}" for x in o], "bulan menang", f"{100*st.fmean(x[3] for x in o):.0f}%")

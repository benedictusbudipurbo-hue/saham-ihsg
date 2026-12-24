# PROTOKOL_terbawah.txt. python uji_terbawah.py <cache> <jkse_lama.json> yahoo|lama|bei <folder harga>
import bisect, csv, glob, json, math, os, random, statistics as st, sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
import skor_baru as SB
from uji_portofolio import tegang
from uji_irisan import bar_bei
HS = (5, 20, 60); NB = ("asing1", "asing5", "asing20", "asing60", "porsi asing", "beruntun", "asing-harga", "nilai/trans", "jml trans", "nego20")
def satu(a):
    p, H, md = a
    if md == "lama": k = os.path.basename(p)[:-5]; b = [{"t": x[0], "o": x[1], "h": x[2] or x[4], "l": x[3] or x[4], "c": x[4], "v": x[5] or 0} for x in json.load(open(p))["b"] if x[4]]
    elif md == "yahoo": k = os.path.basename(p)[:-10]; b = SB.muat([p])
    else: k = os.path.basename(p)[:-4]; b = bar_bei(p); X = {r["date"]: [float(r[z] or 0) for z in ("foreign_buy", "foreign_sell", "frequency", "non_regular_value", "volume", "value")] for r in csv.DictReader(open(p))}
    n = len(b); o = []
    if n < 270: return o
    c = [x["c"] for x in b]; nl = [x["nl"] if "nl" in x else (x.get("v") or 0)*x["c"] for x in b]; bad = [0]; [bad.append(bad[-1]+(not -.4 < c[i]/c[i-1]-1 < .6)) for i in range(1, n)]
    if md == "bei":
        U = [X[x["t"]] for x in b]; S = [[0.0]*6]; [S.append([p_+q for p_, q in zip(S[-1], u)]) for u in U]; run = [0]
        for u in U: run.append(run[-1]+1 if u[0] > u[1] else 0)
    for i in range(260, n-1):
        t = b[i]["t"]
        if t not in H or not (f := SB.ciri(b, c, nl, i)): continue
        g = None
        if md == "bei":
            w = lambda m: [p_-q for p_, q in zip(S[i+1], S[i+1-m])]; q1, q5, q20, q60 = w(1), w(5), w(20), w(60)
            if not (q1[4] and q5[2] and q60[2]): continue
            an = [(q[0]-q[1])/q[4] for q in (q1, q5, q20, q60)]; g = an+[(q20[0]+q20[1])/2/q20[4], run[i+1], None, q5[5]/q5[2]/(q60[5]/q60[2]), q5[2]/5/(q60[2]/60), q20[3]/q20[5]]
        o.append((t, k, tuple(f), tuple(c[i+1+h]/c[i+1]-1 if i+1+h < n and bad[i+1+h] == bad[i+1] else None for h in HS), g))
    return o
if __name__ == "__main__":
    C, J, md, FL = sys.argv[1:5]; W = timezone(timedelta(hours=7)); q = json.load(open(J))["chart"]["result"][0]
    D = {datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"): x for t, x in zip(q["timestamp"], q["indicators"]["quote"][0]["close"]) if x}
    if md == "lama": D = {t: x for t, x in D.items() if "1998-07" < t < "2012-06"}
    else: D = {x["t"]: x["c"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")}
    T = sorted(D); ci = [D[t] for t in T]; z = tegang(ci); aw = {"lama": "2004-04", "yahoo": "2019", "bei": "2021"}[md]; ix = {t: i for i, t in enumerate(T)}
    H = {T[i] for i in range(270, len(T)) if i % 5 == 0 and T[i] >= aw and (md != "lama" or T[i] < "2012")}; pp = [p for p in glob.glob(os.path.join(FL, {"yahoo": "*_15th.json", "lama": "*.json"}.get(md, "*.csv"))) if "IHSG" not in p]
    with Pool(3) as pl: R = [x for r in pl.imap_unordered(satu, [(p, H, md) for p in pp], chunksize=15) for x in r]
    G = defaultdict(list); [G[x[0]].append(x) for x in R]; w = list(json.load(open(os.path.join(A, "..", "bobot_biasa.json")))["20"].values()); rd = random.Random(21)
    MS = {"lama": (("2004-11", "2004", "2012"),), "yahoo": (("2019-21", "2019", "2022"), ("2022-23", "2022", "2024"), ("2024-26", "2024", "2027")), "bei": (("2021-22", "2021", "2023"), ("2023-24", "2023", "2025"), ("2025-26", "2025", "2027"))}[md]
    ms = lambda t: next((lb for lb, a, b in MS if a <= t < b), None); Q = {}
    for t, L in G.items():
        if len(L) < (25 if md == "lama" else 50): continue
        L.sort(key=lambda x: x[1]); rk = list(zip(*[SB.rank([x[2][j] for x in L]) for j in range(13)])); s = [sum(a*b for a, b in zip(w, r)) for r in rk]; Q[t] = (L, s, sorted(range(len(L)), key=lambda i: -s[i]))
    tt = lambda v, h: st.fmean(v)/(st.stdev(v) or 1)*math.sqrt(max(2, len(v)*min(1, 5/h))) if len(v) > 5 else 0
    print(md, "tanggal", {(lb, "tegang" if y else "biasa"): sum(ms(t) == lb and bool(z[ix[t]]) == y for t in Q) for lb, *_ in MS for y in (False, True)})
    if md != "bei":
        for h in (20, 60):
            a = HS.index(h)
            for y in (False, True):
                E = defaultdict(lambda: defaultdict(list)); B_ = defaultdict(lambda: defaultdict(list))
                for t, (L, s, o) in Q.items():
                    i = ix[t]
                    if bool(z[i]) != y or i+1+h >= len(T): continue
                    m = ci[i+1+h]/ci[i+1]-1; r = [x[3][a] for x in L]; ad = [j for j in range(len(L)) if r[j] is not None]
                    if len(ad) < 25: continue
                    mu = st.fmean(r[j] for j in ad); n5 = len(L)//5; vo = sorted(ad, key=lambda j: L[j][2][6]); ps = {j: e for e, j in enumerate(vo)}; lb = ms(t)
                    E[lb]["likuid"] += [(r[j] < m, r[j] < 0, r[j]-mu) for j in ad]
                    for sisi, urut in (("atas", o), ("bawah", o[::-1])):
                        kel = set(urut[:n5])
                        for pc in (2, 5, 10, 20):
                            pil = [j for j in urut[:max(1, round(len(L)*pc/100))] if r[j] is not None]; E[lb][sisi, pc] += [(r[j] < m, r[j] < 0, r[j]-mu) for j in pil]
                            for j in pil:
                                cd = sorted((v for v in vo[max(0, ps[j]-25):ps[j]+26] if v not in kel), key=lambda v: abs(ps[v]-ps[j]))[:10]
                                if cd: v = rd.choice(cd); E[lb][sisi, pc, "setara"].append((r[v] < m, r[v] < 0, r[v]-mu))
                    f = lambda K: st.fmean(r[j] for j in ad if j not in K)-mu
                    B_[lb]["tanpa bawah"].append(f(set(o[-n5:]))); B_[lb]["tanpa bergejolak"].append(f(set(vo[-n5:]))); B_[lb]["tanpa acak"].append(st.fmean(f(set(rd.sample(ad, n5))) for _ in range(5)))
                print(f"== LA {h} hari pasar {'TEGANG' if y else 'BIASA'}: %kalah IHSG / %turun / rata thd likuid  (gejolak setara)")
                for lb in E: print("  ", lb, "likuid", "/".join(f"{100*st.fmean(x[u] for x in E[lb]['likuid']):.0f}" for u in (0, 1)), "|", " | ".join(f"{sisi} {pc}%: {100*st.fmean(x[0] for x in v):.0f}/{100*st.fmean(x[1] for x in v):.0f}/{100*st.fmean(x[2] for x in v):+.1f} ({100*st.fmean(x[0] for x in e):.0f}/{100*st.fmean(x[1] for x in e):.0f}/{100*st.fmean(x[2] for x in e):+.1f}) n{len(v)}" for sisi in ("atas", "bawah") for pc in (2, 5, 10, 20) if (v := E[lb][sisi, pc]) and (e := E[lb][sisi, pc, "setara"])))
                if h == 20: print("   LB", " | ".join(lb+" "+" ".join(f"{nm} {100*st.fmean(v):+.2f} (t {tt(v, h):+.1f})" for nm, v in d.items()) for lb, d in B_.items()))
    else:
        for y in (False, True):
            print("== LC pasar", "TEGANG" if y else "BIASA")
            for h in HS:
                a = HS.index(h); V = defaultdict(dict); VS = defaultdict(dict)
                for t, (L, s, o) in Q.items():
                    if bool(z[ix[t]]) != y: continue
                    I = [j for j in range(len(L)) if L[j][3][a] is not None]
                    if len(I) < 50: continue
                    r = [L[j][3][a] for j in I]; sk = SB.rank([s[j] for j in I]); gr = [[L[j][4][u] for j in I] if u != 6 else None for u in range(10)]; ra, rh = SB.rank(gr[2]), SB.rank([L[j][2][2] for j in I]); gr[6] = [p_-q_ for p_, q_ in zip(ra, rh)]; ss = sum(x*x for x in sk); n5 = len(I)//5
                    for u in range(10):
                        x = SB.rank(gr[u]); be = sum(p_*q_ for p_, q_ in zip(x, sk))/ss
                        for x_, V_ in ((x, V), ([p_-be*q_ for p_, q_ in zip(x, sk)], VS)): od = sorted(range(len(I)), key=lambda j: -x_[j]); V_[u][t] = st.fmean(r[j] for j in od[:n5])-st.fmean(r[j] for j in od[-n5:])
                for u in range(10):
                    k = []
                    for V_ in (V, VS): v = V_[u]; m = [st.fmean(q_) if (q_ := [x for t, x in v.items() if ms(t) == lb]) else 0 for lb, *_ in MS]; tv = tt(list(v.values()), h); k.append((m, tv, len({x > 0 for x in m}) == 1 and abs(tv) >= 3))
                    print(f"  {h:2d}h {NB[u]:12s}", " || tanpa skor ".join("/".join(f"{100*x:+.1f}" for x in m)+f" t {tv:+.1f}" for m, tv, _ in k), "<<< CALON" if k[0][2] and k[1][2] else "")

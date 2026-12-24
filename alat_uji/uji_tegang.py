# PROTOKOL_tegang.txt JA JB. python uji_tegang.py <cache> <folder lama> <jkse_lama.json>
import bisect, glob, json, math, os, random, statistics as st, sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
import skor_baru as SB
from uji_portofolio import tegang
HS = (5, 20, 60); NM = list(SB.CIRI)+["beta", "kurs"]
def ihsg(C, J):
    W = timezone(timedelta(hours=7)); r = json.load(open(J))["chart"]["result"][0]
    D = {datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"): x for t, x in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if x}
    D.update({x["t"]: x["c"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c") and x["t"] > max(D)}); T = sorted(D); return T, [D[t] for t in T]
def awal(ri, rk, h): global RI, RK, H; RI, RK, H = ri, rk, h
def kor(x, y):
    n = len(x); a = sum(x)/n; b = sum(y)/n; sx = sum((p-a)**2 for p in x); sy = sum((q-b)**2 for q in y); s = sum((p-a)*(q-b) for p, q in zip(x, y)); return s, sx, sy
def satu(a):
    p, lama = a
    if lama: k = os.path.basename(p)[:-5]; b = [{"t": x[0], "o": x[1], "h": x[2] or x[4], "l": x[3] or x[4], "c": x[4], "v": x[5] or 0} for x in json.load(open(p))["b"] if x[4]]
    else: k = os.path.basename(p)[:-10]; b = SB.muat([p])
    n = len(b); o = []
    if n < 330: return o
    c = [x["c"] for x in b]; nl = [(x.get("v") or 0)*x["c"] for x in b]; r = [0]+[c[i]/c[i-1]-1 for i in range(1, n)]; bad = [0]; [bad.append(bad[-1]+(not -.4 < r[i] < .6)) for i in range(1, n)]
    for i in range(260, n-6):
        t = b[i]["t"]
        if t not in H or (lama and t >= "2012") or (not lama and t < "2012"): continue
        f = SB.ciri(b, c, nl, i)
        if not f: continue
        q = [(r[j], RI.get(b[j]["t"]), RK.get(b[j]["t"])) for j in range(i-249, i+1) if abs(r[j]) < .36]; u = [(x, m) for x, m, _ in q if m is not None]; bt = ku = None
        if len(u) > 150:
            s, _, sm = kor([x for x, _ in u], [m for _, m in u]); bt = s/sm; v = [(x-bt*m, z) for x, m, z in q if m is not None and z is not None]
            if len(v) > 150: s, sx, sz = kor([x for x, _ in v], [z for _, z in v]); ku = s/math.sqrt(sx*sz) if sx*sz else 0
        if bt is None: continue
        o.append((t, k, tuple(f)+(bt, ku), tuple(c[i+1+h]/c[i+1]-1 if i+1+h < n and bad[i+1+h] == bad[i+1] else None for h in HS)))
    return o
if __name__ == "__main__":
    C, FL, J = sys.argv[1:4]; T, c = ihsg(C, J); z = tegang(c); ix = {t: i for i, t in enumerate(T)}; a0 = bisect.bisect_left(T, "2003-01-01")
    H = {T[i] for i in range(a0, len(T)) if i % 5 == 0 and z[i]}; ri = {T[i]: c[i]/c[i-1]-1 for i in range(1, len(T))}; u = json.load(open(os.path.join(C, "MAKRO_usd.json"))); rk = {}; ut = [x[0] for x in u]; F = [None if (q := bisect.bisect_right(ut, t)-1) < 0 else u[q][1] for t in T]
    for i in range(1, len(T)):
        if F[i] and F[i-1] and abs(F[i]/F[i-1]-1) < .04: rk[T[i]] = F[i]/F[i-1]-1
    with Pool(3, awal, (ri, rk, H)) as pl: R = [x for r in pl.imap_unordered(satu, [(p, 0) for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p]+[(p, 1) for p in glob.glob(os.path.join(FL, "*.json"))], chunksize=20) for x in r]
    G = defaultdict(list); [G[x[0]].append(x) for x in R]; B = {}
    for t, L in G.items():
        if len(L) < (25 if t < "2012" else 50): continue
        L.sort(key=lambda x: x[1]); ad = [j for j in range(15) if all(x[2][j] is not None for x in L)]; Q = {j: SB.rank([x[2][j] for x in L]) for j in ad}
        if 14 not in Q and sum(x[2][14] is not None for x in L) > 40: m = st.median(x[2][14] for x in L if x[2][14] is not None); Q[14] = SB.rank([x[2][14] if x[2][14] is not None else m for x in L])
        for a, h in enumerate(HS):
            I = [i for i, x in enumerate(L) if x[3][a] is not None]
            if len(I) < 25: continue
            y = [L[i][3][a] for i in I]; m = st.fmean(y); ry = SB.rank(y); sy = math.sqrt(sum(v*v for v in ry)); qq = {j: [Q[j][i] for i in I] for j in Q}
            B[t, h] = ({j: sum(p*q for p, q in zip(v, ry))/((math.sqrt(sum(p*p for p in v))*sy) or 1) for j, v in qq.items()}, qq, [v-m for v in y])
    MS = (("2003-11", "2003", "2012"), ("2012-18", "2012", "2019"), ("2019-22", "2019", "2023"), ("2023-26", "2023", "2027")); ts = sorted(G); print("tanggal tegang", {lb: len({t for t, h in B if a <= t < b}) for lb, a, b in MS}, "baris", len(R))
    def bobot(LT, h): o = {}; [o.__setitem__(j, st.fmean(v)) for j in range(15) if (v := [B[t, h][0][j] for t in LT if j in B[t, h][0]])]; return o
    def nilai(w, t, h):
        _, Q, y = B[t, h]; s = [sum(w.get(j, 0)*Q[j][i] for j in Q) for i in range(len(y))]; o = sorted(range(len(y)), key=lambda i: -s[i]); q = len(o)//5; return st.fmean(y[i] for i in o[:q]), st.fmean(y[i] for i in o[-q:])
    def tt(v, h): return st.fmean(v)/(st.stdev(v) or 1)*math.sqrt(max(2, len(v)*min(1, 5/h)))
    wb = json.load(open(os.path.join(A, "..", "bobot_biasa.json"))); rd = random.Random(4); MU = (("2019-21", "2019", "2022"), ("2022-24", "2022", "2025"), ("2025-26", "2025", "2027"))
    for h in HS:
        LT = [t for t in ts if (t, h) in B and t < ("2019" if h < 60 else "2018-09")]; U = [t for t in ts if (t, h) in B and t >= "2019"]; print("== JA", h, "hari; belajar", len(LT), "uji", len(U))
        for nm, w in (("tegang 2003-18", bobot(LT, h)), ("tegang 2012-18", bobot([t for t in LT if t >= "2012"], h)), ("tegang 2003-11", bobot([t for t in LT if t < "2012"], h)), ("bobot biasa", {NM.index(k): v for k, v in wb[str(h) if str(h) in wb else "20"].items()})):
            v = {t: nilai(w, t, h) for t in U}; at, bw = [x[0] for x in v.values()], [x[1] for x in v.values()]
            print(f"  {nm:15s} atas {100*st.fmean(at):+.2f} (t {tt(at, h):+.1f}; bersih t {tt([x-.006 for x in at], h):+.1f}) bawah {100*st.fmean(bw):+.2f} (t {tt(bw, h):+.1f}) |", " | ".join(f"{lb} atas {100*st.fmean(x[0] for x in q):+.2f} menang {100*sum(x[0] > 0 for x in q)/len(q):.0f}% bawah {100*st.fmean(x[1] for x in q):+.2f} n{len(q)}" for lb, a, b in MU if (q := [x for t, x in v.items() if a <= t < b])))
            if nm == "tegang 2003-18": b1 = st.fmean(at); b2 = st.fmean(bw); print("     bobot", {NM[j]: round(x, 3) for j, x in w.items()})
        ac = []
        for _ in range(60): sg = [rd.choice((-1, 1)) for _ in range(len(LT)//8+1)]; w = {}; [w.__setitem__(j, st.fmean(x)) for j in range(15) if (x := [B[t, h][0][j]*sg[i//8] for i, t in enumerate(LT) if j in B[t, h][0]])]; ac.append(st.fmean(nilai(w, t, h)[0] for t in U[::2]))
        print(f"  tanda acak per blok: 95% di bawah {100*sorted(ac)[56]:+.2f}; tegang mengalahkan {100*sum(x < b1 for x in ac)/60:.0f}%")
    for h in (20, 60):
        print("== JB", h, "hari: selisih 20% teratas - terbawah")
        for j in range(15):
            v = {}
            for t in ts:
                if (t, h) in B and j in B[t, h][1]: Q, y = B[t, h][1][j], B[t, h][2]; o = sorted(range(len(y)), key=lambda i: -Q[i]); q = len(o)//5; v[t] = st.fmean(y[i] for i in o[:q])-st.fmean(y[i] for i in o[-q:])
            m = [st.fmean(q) if (q := [x for t, x in v.items() if a <= t < b]) else None for _, a, b in MS]; sm = len({x > 0 for x in m if x is not None}) == 1; t_ = tt(list(v.values()), h)
            print(f"  {NM[j]:7s}", " / ".join("-" if x is None else f"{100*x:+.1f}" for x in m), f"t {t_:+.1f}", "<<< POLA" if sm and abs(t_) >= 3 else "searah" if sm else "")

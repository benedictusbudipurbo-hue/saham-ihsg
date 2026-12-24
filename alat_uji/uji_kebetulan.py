# PROTOKOL_kebetulan.txt. python uji_kebetulan.py <cache> <jkse_lama.json> <folder lama> <keluaran.json>   lalu   python uji_kebetulan.py ringkas <keluaran.json>
import glob, json, math, os, random, statistics as st, sys
from datetime import datetime, timedelta, timezone
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
import skor_baru as SB
from uji_irisan import satu
GS = (0, 5, 10, 15)
def hitung(md, T, pl, pp, aw, ak):
    n = len(T); M = {s: [i for i in range(270, n-2) if T[i-s][:7] != T[i-s-1][:7] and aw <= T[i] < ak] for s in GS}; semua = sorted({T[i] for L in M.values() for i in L})
    R = sorted((x for x in pl.imap_unordered(satu, [(p, T, semua, md) for p in pp], chunksize=15) if x), key=lambda x: x[0]); PR = {x[0]: x[2] for x in R}; F = {}
    for t in semua:
        q = [(x[0], x[1][t]) for x in R if t in x[1]]
        if len(q) >= (25 if md == "lama" else 50): F[t] = q
    U = {}
    for t, q in F.items():
        m = len(q)//5
        for j in range(13): o = [k for _, k in sorted((-f[j], k) for k, f in q)]; U[t, j, 1] = o[:m]; U[t, j, -1] = [k for _, k in sorted((f[j], k) for k, f in q)][:m]
    H = {}
    for j in range(13):
        for ar in (1, -1):
            for s in GS:
                pg = set(); v = []
                for i, b in zip(M[s], M[s][1:]):
                    t = T[i]
                    if t not in F: continue
                    L = [k for k in U[t, j, ar] if PR[k][i+1]]; S = [k for k, _ in F[t] if PR[k][i+1]]; r = lambda K: st.fmean(PR[k][b+1]/PR[k][i+1] for k in K); g = math.log(r(L)/r(S)); sl = set(L); bi = .003*(len(sl-pg)/len(sl)+(len(pg-sl)/len(pg) if pg else 0)); v.append((t[:7], g, g+math.log(1-bi))); pg = sl
                H[f"{SB.CIRI[j]}{'+' if ar > 0 else '-'}|{s}"] = v
    return H
def tt(v): return st.fmean(v)/st.stdev(v)*len(v)**.5
if __name__ == "__main__":
    if sys.argv[1] != "ringkas":
        C, J, FL, OUT = sys.argv[1:5]; W = timezone(timedelta(hours=7)); q = json.load(open(J))["chart"]["result"][0]
        Tl = sorted(t for t in (datetime.fromtimestamp(t, W).strftime("%Y-%m-%d") for t, x in zip(q["timestamp"], q["indicators"]["quote"][0]["close"]) if x) if "1998-07" < t < "2012"); Ty = [x["t"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")]; o = []
        with Pool(3) as pl:
            o.append(hitung("lama", Tl, pl, sorted(glob.glob(os.path.join(FL, "*.json"))), "2004-11", "2100")); py = [p for p in sorted(glob.glob(os.path.join(C, "*_15th.json"))) if "IHSG" not in p]
            for a, b in (("2013-02", "2019-01-04"), ("2018-12-28", "2100")): o.append(hitung("yahoo", Ty, pl, py, a, b))
        json.dump({k: [x for y in o for x in y[k]] for k in o[0]}, open(OUT, "w")); print("bulan", {k: len(v) for k, v in list(json.load(open(OUT)).items())[:4]}); sys.exit()
    D = json.load(open(sys.argv[2])); N = sorted({k.split("|")[0] for k in D}); rd = random.Random(28); X = {}
    BL = sorted(set.intersection(*[{x[0] for x in D[f"{N[0]}|{s}"]} for s in GS]))
    for nm in N:
        P = [{x[0]: x for x in D[f"{nm}|{s}"]} for s in GS]; X[nm] = [[st.fmean(p[b][j] for p in P) for b in BL] for j in (1, 2)]
    n = len(BL); print("bulan bersama", n)
    for j, lb in ((1, "BERSIH"), (0, "KOTOR")):
        t0 = {nm: tt(X[nm][j]) for nm in N}; Z = {nm: [x-st.fmean(X[nm][j]) for x in X[nm][j]] for nm in N}; mx = []; sg = []
        for _ in range(5000 if j == 1 else 2000):
            ix = [];
            while len(ix) < n: a = rd.randrange(n); ix += [(a+u) % n for u in range(6)]
            ix = ix[:n]; w = {}
            for nm in N: v = [Z[nm][i] for i in ix]; m = sum(v)/n; s2 = sum(x*x for x in v)/n-m*m; w[nm] = m/math.sqrt(s2)*math.sqrt(n)
            mx.append(max(w.values())); sg.append(w["dd52+"])
        t1 = t0["dd52+"]; p1 = st.fmean(x >= t1 for x in sg); print(f"TA {lb}: urutan t", " ".join(f"{k}:{v:+.1f}" for k, v in sorted(t0.items(), key=lambda x: -x[1])[:8])); print(f"   dekat puncak t {t1:+.2f} rata {100*st.fmean(X['dd52+'][j]):+.2f}%/bulan | t tertinggi acak: tengah {st.median(mx):.2f}, 95% di bawah {sorted(mx)[int(.95*len(mx))]:.2f} | p 26 aturan {100*st.fmean(x >= t1 for x in mx):.1f}% | p tunggal {100*p1:.2f}% -> 100 aturan bebas {100*(1-(1-p1)**100):.0f}% | MA200 p26 {100*st.fmean(x >= t0['ma200+'] for x in mx):.1f}%")
    for lb, sel in (("seluruh masa", lambda b: True), ("sejak 2013", lambda b: b >= "2013")):
        V = [[x[1] for x in D[f"dd52+|{s}"] if sel(x[0])] for s in GS]; m, s = st.fmean(map(st.fmean, V)), st.fmean(map(st.stdev, V)); fi = lambda x: .5*(1+math.erf(x/2**.5))
        print(f"TB {lb}: rata {100*m:+.2f}% simpangan {100*s:.1f}%/bulan | bulan sampai t=2: {(2*s/m)**2:.0f} ({(2*s/m)**2/12:.1f} tahun), separuh keunggulan {(4*s/m)**2/12:.0f} tahun | tampak kalah sesudah", " ".join(f"{h}bln {100*fi(-m*h**.5/s):.0f}%" for h in (1, 3, 6, 12, 24)), "| nyata bergulir", " ".join(f"{h}bln {100*st.fmean(sum(v[a:a+h]) < 0 for v in V for a in range(len(v)-h+1)):.0f}%" for h in (1, 3, 6, 12, 24)))
        print(f"TC {lb}: 5% terburuk", " ".join(f"{h}bln {100*(math.exp(sorted(sum(v[a:a+h]) for v in V for a in range(len(v)-h+1))[int(.05*sum(len(v)-h+1 for v in V))])-1):+.1f}%" for h in (1, 3, 6, 12, 24)))

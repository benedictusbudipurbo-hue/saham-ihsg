# PROTOKOL_sederhana.txt. python uji_sederhana.py <cache> <folder harga bei> <folder dividen>
import bisect, csv, glob, json, os, statistics as st, sys
from datetime import date
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_bedah import kerja
from uji_wajar import baca
f = st.fmean; GS = (0, 5, 10, 15)
def bagi(a):
    """[(tanggal ex, imbal kotor)] = dividen / harga tutup sebelum ex (harga Yahoo; bila tidak ada, harga BEI)"""
    k, pd, py, pb = a
    if not os.path.exists(pd): return k, []
    d = [(date.fromtimestamp(t).isoformat(), x) for t, x in json.load(open(pd)) if x]
    if not d: return k, []
    if os.path.exists(py): H = [(x["t"], x["c"]) for x in json.load(open(py)) if x.get("c")]
    elif os.path.exists(pb): H = [(r["date"], float(r["close"])) for r in csv.DictReader(open(pb)) if float(r["close"] or 0)]
    else: return k, []
    T = [t for t, _ in H]; o = []
    for t, x in d:
        i = bisect.bisect_left(T, t)-1
        if i < 0: o.append((t, 0.0))      # sebelum harga ada: hanya untuk syarat 'membayar tiap tahun'
        elif x/H[i][1] <= .3: o.append((t, x/H[i][1]))
    return k, o
if __name__ == "__main__":
    C, FB, DV = sys.argv[1:4]; I = [(x["t"], x["c"]) for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")]; T = [t for t, _ in I]; ci = [c for _, c in I]; n = len(T)
    BI = [(r["tanggal"], float(r["suku_bunga"])) for r in csv.DictReader(open(os.path.join(A, "..", "suku_bunga.csv"), encoding="utf-8-sig")) if r["bank"] == "BI"]; bi = lambda t: BI[bisect.bisect_right([x[0] for x in BI], t)-1][1]
    M = {s: [i for i in range(1, n-2) if i-s >= 1 and T[i-s][:7] != T[i-s-1][:7]] for s in GS}; S = sorted({i for v in M.values() for i in v})
    YP = {os.path.basename(p)[:-10]: p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}; BP = {os.path.basename(p)[:-4]: p for p in glob.glob(os.path.join(FB, "*.csv"))}
    hs = {T[i+1] for i in S if T[i] >= "2021-02-20"}
    with Pool(3) as pl:
        RY = {x[0]: x[1:] for x in pl.imap_unordered(kerja, [(k, [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(p)) if x.get("c")], T, S) for k, p in sorted(YP.items())], chunksize=12) if x}
        RB = {x[0]: x[1:] for x in pl.imap_unordered(kerja, [(k, p, T, S) for k, p in sorted(BP.items())], chunksize=12) if x}
        DIV = dict(pl.imap_unordered(bagi, [(k, os.path.join(DV, k+".json"), YP.get(k, ""), BP.get(k, "")) for k in sorted(set(RY) | set(RB))], chunksize=20)); BO = dict(pl.imap_unordered(baca, [(BP[k], hs) for k in sorted(RB)], chunksize=12))
    def dv(k, a, b): return .9*sum(y for t, y in DIV.get(k, ()) if a < t <= b)
    def rajin(k, t):
        y = int(t[:4]); return all(any(f"{y-j-1}{t[4:]}" < x <= f"{y-j}{t[4:]}" for x, _ in DIV.get(k, ())) for j in range(3))
    for ms, R, awal in (("BEI 2021-26, biaya nyata", RB, "2021-02-20"), ("Yahoo 2012-26", RY, "2012-12-20")):
        nyata = R is RB; HS = {}
        for g, s in enumerate(GS):
            m = [i for i in M[s] if T[i] >= awal and sum(T[i] in F for F, _ in R.values()) >= 50]; o = {x: [] for x in ("P", "D", "B", "W", "DP", "SB", "I")}; pg = set(); H = {"D": {}, "B": {}}
            for u, (i, j) in enumerate(zip(m, m[1:])):
                t, a, b = T[i], T[i+1], T[j+1]; q = [(k, F[t], P[b]/P[a]-1+dv(k, a, b)) for k, (F, P) in R.items() if t in F and a in P]; ret = {x[0]: x[2] for x in q}
                def beli(k, bs): z = BO[k][a] if nyata else 0; return z[1]/z[2]-1+.0015 if nyata else bs
                def jual(k, bs): z = BO[k].get(a) if nyata else 0; return (.1 if not z or not z[0] else 1-z[0]/z[2]+.0025) if nyata else bs
                bisa = lambda k: not nyata or BO[k].get(a, (0, 0, 0))[1] > 0
                L = [k for k, _, _ in sorted(q, key=lambda x: (-x[1][0], x[0])) if k in pg or bisa(k)][:max(3, len(q)//5)]; Z = set(L); by = sum(beli(k, .0067) for k in Z-pg)/len(Z)+(sum(jual(k, .0067) for k in pg-Z)/len(pg) if pg else 0); o["P"].append((1-by)*(1+f(ret[k] for k in L))-1); pg = Z; o["W"].append(f(ret.values())+.0008)
                b80 = [k for k, _, _ in sorted(q, key=lambda x: (-x[1][2], x[0])) if bisa(k)][:80]
                for nm, pil in (("B", b80), ("D", [k for k in b80 if rajin(k, t)])):
                    h = H[nm]; v0 = sum(h.values()) if h else 1.0
                    if u % 12 == 0 and pil:
                        w = v0/len(pil); by = sum(max(0, w-h.get(k, 0))*beli(k, .0057) for k in pil)+sum(max(0, x-(w if k in pil else 0))*jual(k, .0057) for k, x in h.items()); h = {k: w*(1-by/v0) for k in pil}
                        if g == 0 and nm == "D": HS.setdefault("isi", []).append(len(pil))
                    h = {k: x*(R[k][1][b]/R[k][1][a]+dv(k, a, b)) for k, x in h.items()}; H[nm] = h; o[nm].append(sum(h.values())/v0-1)
                hr = (date.fromisoformat(b)-date.fromisoformat(a)).days/365; r = bi(a)/100; o["DP"].append(r*.8*hr); o["SB"].append((r+.0075)*(.9 if a >= "2021" else .85)*hr); o["I"].append(ci[j+1]/ci[i+1]-1)
            for k, v in o.items(): HS.setdefault(k, []).append(v)
        def kum(v):
            x = 1.0
            for r in v: x *= 1+r
            return x
        nb = len(HS["P"][0]); print(f"== {ms}: {nb} bulan, saham berdividen per tahun {HS.pop('isi')}")
        for k, V in HS.items():
            th = [100*(kum(v)**(12/len(v))-1) for v in V]; dd = []; br = min(kum(v[a:a+12])-1 for v in V for a in range(len(v)-11))
            for v in V:
                x = pk = 1.0; m = 0
                for r in v: x *= 1+r; pk = max(pk, x); m = min(m, x/pk-1)
                dd.append(m)
            w = {h: 100*f(kum(v[a:a+h]) > kum(z[a:a+h]) for v, z in zip(V, HS["SB"]) for a in range(len(v)-h+1)) for h in (12, 36)}
            print(f"  {k:2s} per tahun {f(th):+5.1f}% {[f'{x:+.1f}' for x in th]} total {100*(f(map(kum, V))-1):+4.0f}% | 12 bln terburuk {100*br:+4.0f}% terdalam {100*f(dd):4.0f}% | di atas SBN: 12 bln {w[12]:.0f}% 36 bln {w[36]:.0f}%")
        print("  P di atas", {k: sum(kum(a) > kum(b) for a, b in zip(HS["P"], HS[k])) for k in ("D", "B", "W", "DP", "SB", "I")}, "dari 4")

# PROTOKOL_anomali.txt HA. python uji_anomali_skor.py <cache>
import glob, math, os, random, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
import skor_baru as SB, anomali
HS = (5, 20, 60, 120)
def satu(a):
    p, H = a; k = os.path.basename(p)[:-10]; b = SB.muat([p]); n = len(b)
    if n < 330: return []
    c = [x["c"] for x in b]; nl = [(x.get("v") or 0)*x["c"] for x in b]; bad = [0]; [bad.append(bad[-1]+(not .6 < c[i]/c[i-1] < 1.6)) for i in range(1, n)]; o = []
    for i in range(260, n-6):
        if b[i]["t"] not in H: continue
        f = SB.ciri(b, c, nl, i)
        if f: o.append((b[i]["t"], k, tuple(round(x, 5) for x in f), tuple(c[i+1+h]/c[i+1]-1 if i+1+h < n and bad[i+1+h] == bad[i+1] else None for h in HS)))
    return o
if __name__ == "__main__":
    C = sys.argv[1]; T, D, A1, A2 = anomali.kalender(C); H = {t for i, t in enumerate(T) if i % 5 == 0 and t >= "2012" and (len(sys.argv) < 3 or sys.argv[2] != "BOBOT" or t < "2019")}
    print("hari bursa sejak 2012:", len(X := [t for t in T if t >= "2012"]), "| A1", f"{sum(t in A1 for t in X)/len(X):.0%}", "A2", f"{sum(t in A2 for t in X)/len(X):.0%}", "salah satu", f"{sum(t in A1 or t in A2 for t in X)/len(X):.0%}", "| A2 per tahun", {y: f"{sum(t in A2 for t in X if t[:4] == y)/max(1, sum(t[:4] == y for t in X)):.0%}" for y in sorted({t[:4] for t in X})})
    with Pool(2) as pl: R = [x for r in pl.imap_unordered(satu, [(p, H) for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p], chunksize=15) for x in r]
    G = defaultdict(list); [G[x[0]].append(x) for x in R]; B = {}
    for t, L in G.items():
        if len(L) < 50: continue
        Q = list(zip(*[SB.rank([x[2][j] for x in L]) for j in range(len(L[0][2]))])); B[t] = {}
        for j, h in enumerate(HS):
            q = [(r, x[3][j]) for r, x in zip(Q, L) if x[3][j] is not None]
            if len(q) < 50: continue
            y = SB.rank([v for _, v in q]); sy = math.sqrt(sum(v*v for v in y)) or 1; m = st.fmean(v for _, v in q); ic = [sum(r[z]*v for (r, _), v in zip(q, y))/(math.sqrt(sum(r[z]**2 for r, _ in q))*sy or 1) for z in range(len(q[0][0]))]; B[t][h] = (ic, [r for r, _ in q], [v-m for _, v in q])
    print("tanggal", len(B), "baris", len(R)); N = {"semua": lambda t: True, "normal(A1+A2)": lambda t: t not in A1 and t not in A2, "tanpa A1": lambda t: t not in A1, "tanpa A2": lambda t: t not in A2, "anomali": lambda t: t in A1 or t in A2, "tanpa 2026": lambda t: t < "2026-01-28"}
    def bobot(h, f): L = [B[t][h][0] for t in B if t < ("2019" if h < 60 else "2018-07") and h in B[t] and f(t)]; return [st.fmean(x) for x in zip(*L)]
    def nilai(w, t, h): ic, Q, y = B[t][h]; s = [sum(a*b for a, b in zip(w, r)) for r in Q]; u = sorted(range(len(s)), key=lambda i: -s[i])[:len(s)//5]; return st.fmean(y[i] for i in u)
    ts = sorted(t for t in B if t >= "2019")
    def ring(v, h):
        ne = max(2, len(v)*min(1, 5/h)); return f"n{len(v)} kotor {100*st.fmean(v):+.2f} bersih {100*st.fmean(v)-.6:+.2f} t {(st.fmean(v)-.006)/(st.stdev(v) or 1)*math.sqrt(ne):+.1f} (t kotor {st.fmean(v)/(st.stdev(v) or 1)*math.sqrt(ne):+.1f})"
    if len(sys.argv) > 2 and sys.argv[2] == "BOBOT":
        import json
        json.dump({str(h): {z: round(x, 6) for z, x in zip(SB.CIRI, bobot(h, N["tanpa A2"]))} for h in (20, 60)}, open(os.path.join(A, "..", "bobot_biasa.json"), "w"), indent=1); sys.exit()
    if len(sys.argv) > 2:      # HD: belajar tanpa pasar tegang
        import json
        Wk = json.load(open(os.path.join(A, "..", "bobot_skor.json"))); f2 = N["tanpa A2"]; MA = (("2019-21", "2019", "2022"), ("2022-23", "2022", "2024"), ("2024-26", "2024", "2027"))
        for h in HS[:3]:
            bt = "2019" if h < 60 else "2018-07"; LT = [t for t in sorted(B) if t < bt and h in B[t]]; m = len([t for t in LT if f2(t)]); w = bobot(h, f2); w0 = bobot(h, N["semua"]); U_ = [t for t in ts if h in B[t]]; rd = random.Random(3)
            print("==", h, "hari; tanggal belajar", len(LT), "tanpa tegang", m)
            for nm, ww in (("belajar tanpa tegang", w), ("belajar semua", w0), *((("bobot skor sekarang", [Wk[str(h)][z] for z in SB.CIRI]),) if str(h) in Wk else ())):
                v = {t: nilai(ww, t, h) for t in U_}; print(f"  {nm:22s} semua hari", ring(list(v.values()), h), "| pasar biasa", ring([x for t, x in v.items() if f2(t)], h), "| tegang", ring([x for t, x in v.items() if not f2(t)], h)); print("       per masa (pasar biasa, kotor):", " | ".join(f"{lb} {100*st.fmean(q):+.2f} n{len(q)} menang {100*sum(x > 0 for x in q)/len(q):.0f}%" for lb, a, z in MA if (q := [x for t, x in v.items() if f2(t) and a <= t < z])), "|| semua hari:", " | ".join(f"{lb} {100*st.fmean(q):+.2f}" for lb, a, z in MA if (q := [x for t, x in v.items() if a <= t < z])))
                if ww is w: x1, x2 = st.fmean(v.values()), st.fmean(x for t, x in v.items() if f2(t))
            U2 = U_[::3] if h < 60 else U_[::4]; b1 = st.fmean(nilai(w, t, h) for t in U2); ac = []
            for _ in range(200):
                blok = [LT[i:i+4] for i in range(0, len(LT), 4)]; rd.shuffle(blok); q = [t for b in blok for t in b][:m]; wa = [st.fmean(x) for x in zip(*[B[t][h][0] for t in q])]; ac.append(st.fmean(nilai(wa, t, h) for t in U2))
            print(f"  belajar acak: rata {100*st.fmean(ac):+.2f} 95% di bawah {100*sorted(ac)[189]:+.2f}; tanpa tegang {100*b1:+.2f} -> lebih baik dari {sum(x < b1 for x in ac)/2:.0f}%"); print("  bobot", {z: (round(p, 3), round(q, 3)) for z, p, q in zip(SB.CIRI, w, w0)})
        sys.exit()
    for h in HS:
        print("==", h, "hari"); V = {}
        for a, z in (("semua", "semua"), ("normal(A1+A2)", "normal(A1+A2)"), ("tanpa A1", "tanpa A1"), ("tanpa A2", "tanpa A2"), ("normal(A1+A2)", "semua"), ("anomali", "anomali"), ("semua", "tanpa 2026"), ("semua", "normal(A1+A2)"), ("semua", "anomali")):
            w = bobot(h, N[a]); V[a, z] = {t: nilai(w, t, h) for t in ts if h in B[t] and N[z](t)}; print(f"  latih {a:14s} -> uji {z:14s}", ring(list(V[a, z].values()), h))
        al = V["semua", "semua"]; K = [t for t in ts if t in al]; nb = len([t for t in K if N["normal(A1+A2)"](t)]); rd = random.Random(1); acak = []
        for _ in range(200):
            blok = [K[i:i+4] for i in range(0, len(K), 4)]; rd.shuffle(blok); q = [t for b in blok for t in b][:nb]; acak.append(st.fmean(al[t] for t in q))
        r = st.fmean(V["semua", "normal(A1+A2)"].values()); print(f"  buang acak: rata {100*st.fmean(acak):+.2f}, 95% di bawah {100*sorted(acak)[189]:+.2f}; membuang anomali {100*r:+.2f} -> lebih baik dari {sum(x < r for x in acak)/2:.0f}% pembuangan acak")

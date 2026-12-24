# PROTOKOL_gabungan.txt GA GC. python uji_gabungan.py <cache>
import csv, json, math, os, random, statistics as st, sys
from collections import defaultdict
from datetime import date
from multiprocessing import Pool
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); import pembanding as P, sektor as K, skor_baru as SB, uji_backtest as U
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); HH = (126, 250); BY = (1-.0025)/(1+.0015)
def satu(a):
    k, p, pf, nama, sek = a; b = [x for x in json.load(open(p)) if x.get("c")]; n = len(b); c = [x["c"] for x in b]; v = [x.get("v") or 0 for x in b]
    if n < 330: return []
    try: fu = json.load(open(pf, encoding="utf-8"))
    except Exception: fu = None
    prof = K.profil_untuk(k, nama, sek); sim = {}; ps = [0.0]; [ps.append(ps[-1]+x) for x in c]; vs = [0]; [vs.append(vs[-1]+x) for x in v]; ma = [None if i < 199 else (ps[i+1]-ps[i-199])/200 for i in range(n)]
    bad = [0]; [bad.append(bad[-1]+(not .6 < c[i]/c[i-1] < 1.5)) for i in range(1, n)]
    bh = [False]*n
    for i in range(21, n):
        g = c[i]/c[i-1]-1; bh[i] = g >= .15 or (g >= .07 and v[i]*20 >= 5*(vs[i+1]-vs[i-19])) or c[i]/c[i-5] <= .85 or bool(v[i] and P.kunci(b, i))
    o = []
    for i in range(260, n-21):
        t = b[i]["t"]
        if t[:7] == b[i-1]["t"][:7] or t < "2012" or st.median(x*y for x, y in zip(c[i-60:i], v[i-60:i])) < 1e9: continue
        fs = U.skor_pada(fu, date.fromisoformat(t), c[i], sek, prof, sim) if fu and t >= "2023-04" else None; R = {}
        for h in HH:
            if i+1+h < n and bad[i+1+h] == bad[i+1]:
                q = next((j+1 for j in range(i+1, i+h) if ma[j] and c[j] < ma[j]), i+1+h); R[h] = (c[i+1+h]/c[i+1]*BY-1, c[q]/c[i+1]*BY-1, q-i-1, tuple(round(c[i+1+d]/c[i+1], 4) for d in range(0, h+1, 5)))
        s = tuple(c[i+w]/c[i]-1 if i+w < n and bad[i+w] == bad[i] else None for w in (20, 60)); o.append((t[:7], k, not any(bh[i-19:i+1]), c[i] > ma[i], fs, R, s))
    return o
def ker(z, n): z = sorted(z); return st.fmean(z), st.median(z), z[len(z)//10], n
if __name__ == "__main__":
    C = sys.argv[1]; T = [(r["kode"], os.path.join(C, r["kode"]+"_15th.json"), os.path.join(C, r["kode"]+"_fund.json"), r["nama"], r["sektor"] or "") for r in csv.DictReader(open(os.path.join(F, "daftar_emiten.csv"), encoding="utf-8"))]
    with Pool(3) as pl: X = [x for r in pl.imap_unordered(satu, [t for t in T if os.path.exists(t[1])], chunksize=15) for x in r]
    D = defaultdict(list); [D[x[0]].append(x) for x in sorted(X, key=lambda x: x[:2])]; rd = random.Random(7); MA = (("2012-17", "2012", "2018"), ("2018-21", "2018", "2022"), ("2022-26", "2022", "2027"))
    def kel(L, h, nm):
        q = [x for x in L if h in x[5]]
        if nm == "SEMUA": return [x[5][h][0] for x in q]
        if nm.startswith("KUAT"): q = [x for x in q if (x[4] if x[4] is not None else -9) >= 4]
        if nm == "KUAT": return [x[5][h][0] for x in q]
        A = [x for x in q if x[2]]
        if nm in ("AMAN", "KUAT+AMAN"): return [x[5][h][0] for x in A]
        M = [x for x in A if x[3]]
        if nm == "ACAK=AMAN": return [x[5][h][0] for x in rd.sample(q, len(A))]
        if nm == "ACAK=AMAN+MA": return [x[5][h][0] for x in rd.sample(q, len(M))]
        if nm == "AMAN+MA tetap pegang": return [x[5][h][0] for x in M]
        if nm == "keluar acak":
            lama = [x[5][h][2] for x in M]; rd.shuffle(lama); return [x[5][h][3][min(len(x[5][h][3])-1, round(w/5))]*BY-1 for x, w in zip(M, lama)]
        if nm == "SEMUA+keluar MA": return [x[5][h][1] for x in q]
        return [x[5][h][1] for x in M]
    N = ("SEMUA", "AMAN", "ACAK=AMAN", "SEMUA+keluar MA", "AMAN+MA tetap pegang", "ACAK=AMAN+MA", "AMAN+MA keluar", "keluar acak")
    print("GA rata bulan [tengah saham] 10%terburuk")
    for h in HH:
        G = {nm: {t: kel(L, h, nm) for t, L in D.items()} for nm in N}
        for nm in N:
            o = []; dl = []
            for lb, a, z in MA:
                ts = [t for t in D if a <= t < z and len(G["SEMUA"][t]) >= 30 and len(G[nm][t]) >= 5]; al = sorted(x for t in ts for x in G[nm][t]); m = [st.fmean(G[nm][t]) for t in ts]
                dl += [st.fmean(G[nm][t])-st.fmean(G["SEMUA"][t]) for t in ts]; o.append(f"{100*st.fmean(m):+.1f} [{100*st.median(al):+.1f}] {100*al[len(al)//10]:.0f} rugi>30%:{100*sum(x < -.3 for x in al)/len(al):.0f} n{len(al)}")
            t = st.fmean(dl)/(st.pstdev(dl) or 1)*math.sqrt(len(dl)*21/h); print(f"  {h} {nm:22s}", " | ".join(o), f"| beda {100*st.fmean(dl):+.1f} t {t:+.1f}")
    print("GA+fundamental (tanggal yang sama)")
    for h in HH:
        ts = [t for t in D if len(kel(D[t], h, "KUAT")) >= 5]
        for nm in ("SEMUA", "KUAT", "KUAT+AMAN", "KUAT+AMAN+MA keluar"):
            z = {t: kel(D[t], h, nm) for t in ts}; al = sorted(x for t in ts for x in z[t])
            if len(al) < 20: print("  ", h, nm, "n", len(al)); continue
            print(f"  {h} {nm:22s} bulan {len(ts)} ({ts[0]}..{ts[-1]}) n{len(al)} rata {100*st.fmean(al):+.1f} tengah {100*st.median(al):+.1f} 10%buruk {100*al[len(al)//10]:.0f} rugi>30% {100*sum(x < -.3 for x in al)/len(al):.0f}")
    print("GC fundamental dihargai? korelasi peringkat skor vs hasil 20h / 60h; tengah (skor>=2) minus (skor<0)")
    for j, w in ((0, 20), (1, 60)):
        Q = defaultdict(list)
        for t, L in D.items():
            q = [(x[4], x[6][j]) for x in L if x[4] is not None and x[6][j] is not None]; a = [y for f, y in q if f >= 2]; z = [y for f, y in q if f < 0]
            if len(q) < 40 or len(a) < 8 or len(z) < 8: continue
            r1, r2 = SB.rank([x[0] for x in q]), SB.rank([x[1] for x in q]); m1, m2 = st.fmean(r1), st.fmean(r2); r = sum((p-m1)*(s-m2) for p, s in zip(r1, r2))/math.sqrt(sum((p-m1)**2 for p in r1)*sum((s-m2)**2 for s in r2)); Q[f"{t[:4]}K{(int(t[5:])+2)//3}"].append((r, st.median(a)-st.median(z), st.fmean(a)-st.fmean(z), len(a), len(z), st.median(y for _, y in q)))
        for k in sorted(Q): v = Q[k]; print(f"  {w}h {k} bulan{len(v)} korelasi {' '.join(f'{x[0]:+.2f}' for x in v)} | tengah {100*st.fmean(x[1] for x in v):+.1f} rata {100*st.fmean(x[2] for x in v):+.1f} | n {v[0][3]}/{v[0][4]} | pasar tengah {100*st.fmean(x[5] for x in v):+.1f}")

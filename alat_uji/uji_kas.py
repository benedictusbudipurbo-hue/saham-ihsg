# Uji PROTOKOL_kas.txt. python alat_uji/uji_kas.py cache/<tgl> <neraca.json> -> uji_kas.json
import csv, glob, json, os, statistics as st, sys
from datetime import date
from multiprocessing import Pool
AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, AKAR)
import fundamental as F, kas as KS, sektor as K, skor_baru as SB, uji_backtest as U
HS = (63, 126, 250); TG = ("2023-05-02", "2024-05-02", "2025-05-02", "2026-05-04")
def satu(p):
    b = SB.muat([p]); o = {}; T = [x["t"] for x in b]
    for t in TG:
        i = next((i for i, x in enumerate(T) if x >= t), None)
        if i is None or i < 60 or T[i] > t[:8]+"20" or not b[i].get("v"): continue
        if st.median((x.get("v") or 0)*x["c"] for x in b[i-59:i+1]) < 1e9: continue
        o[t] = (b[i]["c"], [b[i+h]["c"]/b[i]["c"]-1 if i+h < len(b) else None for h in HS])
    return os.path.basename(p)[:-10], o
def q10(v): v = sorted(v); return v[int(.1*len(v))]
def rk(v): return dict(n=len(v), rata=st.fmean(v), med=st.median(v), q10=q10(v), rugi30=sum(x < -.3 for x in v)/len(v)) if len(v) >= 8 else None
if __name__ == "__main__":
    c = sys.argv[1]; N = json.load(open(sys.argv[2])); E = {r["kode"]: r for r in csv.DictReader(open(os.path.join(AKAR, "daftar_emiten.csv"), encoding="utf-8-sig"))}
    fs = [f for f in glob.glob(os.path.join(c, "*_15th.json")) if "IHSG" not in f]
    with Pool(max(2, os.cpu_count()-1)) as pl: H = dict(pl.map(satu, fs, chunksize=12))
    R = []
    for t in TG:
        th = str(int(t[:4])-1); G = {}; ada = {}
        for k, o in H.items():
            if t not in o or k not in E or not N.get(k): continue
            e = E[k]; jn, kl = KS.jenis(k, e["nama"], e["sektor"]); x = N[k].get(th)
            ada[k] = (jn, kl)
            if not x or jn == "keuangan": continue
            sh = x.get("OrdinarySharesNumber"); kr = F.kurs(N[k].get("mu") or "IDR"); mc = sh*o[t][0]/kr if sh else None
            G.setdefault(kl, {})[k] = KS.ukuran(x, N[k].get(str(int(th)-1)) or {}, jn, mc)
        med = [st.median(v) if len(v) > 30 else None for v in ([H[k][t][1][j] for k in H if t in H[k] and H[k][t][1][j] is not None] for j in range(3))]
        for kl, g in G.items():
            S = KS.skor(g); P = {}
            for u in ("P1", "P2", "P3", "P4"):
                v = {k: d[u] for k, d in g.items() if d.get(u) is not None}
                if len(v) >= 5: P[u] = KS.persentil(v)
            for k in g:
                fu = json.load(open(os.path.join(c, k+"_fund.json"))); e = E[k]
                f = U.label_f(U.skor_pada(fu, date.fromisoformat(t), H[k][t][0], e["sektor"], K.profil_untuk(k, e["nama"], e["sektor"]), {}))
                R.append(dict(k=k, t=t, kl=kl, jn=ada[k][0], f=f, s=S.get(k, (None,))[0], u=S.get(k, (0, {}))[1], p={u: P[u].get(k) for u in P}, r=[None if y is None or m is None else y-m for y, m in zip(H[k][t][1], med)]))
    print("baris", len(R), {t: sum(x["t"] == t for x in R) for t in TG}, "median pasar", )
    out = {}
    def banding(nm, xs, nilai, j):
        v = [(nilai(x), x["r"][j], x["t"]) for x in xs if nilai(x) is not None and x["r"][j] is not None]
        a, b = [r for q, r, _ in v if q > 2/3], [r for q, r, _ in v if q <= 1/3]; A, B = rk(a), rk(b)
        if not A or not B: return None
        th = {}
        for t in TG:
            m, n = [r for q, r, z in v if q > 2/3 and z == t], [r for q, r, z in v if q <= 1/3 and z == t]
            if len(m) >= 4 and len(n) >= 4: th[t[:4]] = round(st.median(m)-st.median(n), 4)
        out[f"{nm}|{HS[j]}"] = dict(atas=A, bawah=B, th=th); return A, B, th
    def cetak(nm, xs, nilai):
        for j in range(3):
            z = banding(nm, xs, nilai, j)
            if z: A, B, th = z; print(f"{nm:26s}{HS[j]:4d}h atas n{A['n']:4d} med {100*A['med']:+6.1f} rata {100*A['rata']:+6.1f} q10 {100*A['q10']:+.0f} rugi30 {100*A['rugi30']:.0f}% | bawah med {100*B['med']:+6.1f} rata {100*B['rata']:+6.1f} q10 {100*B['q10']:+.0f} rugi30 {100*B['rugi30']:.0f}% | selisih med {100*(A['med']-B['med']):+.1f} per th {[round(100*x,1) for x in th.values()]}")
    um = [x for x in R if x["jn"] == "umum"]; bk = [x for x in R if x["jn"] == "bank"]
    # skor = rata-rata persentil; dijadikan persentil lagi per tahun supaya sepertiga atas/bawah sama besar
    for xs in (um, bk):
        for t in TG:
            q = KS.persentil({x["k"]: x["s"] for x in xs if x["t"] == t and x["s"] is not None})
            for x in xs:
                if x["t"] == t: x["q"] = q.get(x["k"])
    print("== SKOR SEHAT"); cetak("sehat", um, lambda x: x["q"]); cetak("bank", bk, lambda x: x["q"])
    for f in ("kuat", "baik", "netral", "lemah"): cetak("sehat | fund "+f, [x for x in um if x["f"] == f], lambda x: x["q"])
    print("== tiap ukuran")
    for u in KS.SEHAT: cetak(u, um, lambda x: x["u"].get(u))
    for u in ("P1", "P2", "P3", "P4"): cetak(u, um, lambda x: x["p"].get(u))
    print("== per sektor, 126 hari (petunjuk)")
    for kl in sorted({x["kl"] for x in um}):
        for nm, fn in [("sehat", lambda x: x["q"])]+[(u, (lambda u: lambda x: x["p"].get(u))(u)) for u in ("P1", "P2", "P3")]:
            z = banding(kl+"|"+nm, [x for x in um if x["kl"] == kl], fn, 1)
            if z: print(f"{kl:28s}{nm:6s} n {z[0]['n']}/{z[1]['n']} selisih med {100*(z[0]['med']-z[1]['med']):+.1f} per th {[round(100*x,1) for x in z[2].values()]}")
    json.dump(out, open(os.path.join(AKAR, "uji_kas.json"), "w"), indent=0)

# Uji paket lengkap semua jangka, PROTOKOL_paket.txt. Pakai: python alat_uji/uji_paket.py cache/<tgl>  -> uji_paket.json (di repo, dibaca paket.py)
import csv, json, math, os, statistics as st, sys
from datetime import date
from multiprocessing import Pool
AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, AKAR)
import skor_baru as SB, uji_backtest as U, sektor as K
HS = (1, 5, 20, 63, 126, 250); KEL = ("waktu", "rugi10", "rugi20", "trailing20", "target20/rugi10", "MA200")
BB, BJ = .0015, .0025

def jalur(o, c, m, i, akhir):
    """masuk buka i+1; kembalikan harga masuk dan indeks jual (buka) tiap aturan keluar; None = tidak terpicu"""
    a = o[i+1]; k = [None]*5; top = a; atas = m[i] and c[i] > m[i]
    r10, r20, t20 = a*.9, a*.8, a*1.2
    for j in range(i+1, akhir):
        x = c[j]
        if x > top: top = x
        if x <= r10:
            if k[0] is None: k[0] = j+1
            if k[3] is None: k[3] = j+1
        elif x >= t20 and k[3] is None: k[3] = j+1
        if x <= r20 and k[1] is None: k[1] = j+1
        if x <= top*.8 and k[2] is None: k[2] = j+1
        if atas and k[4] is None and m[j] and x < m[j]: k[4] = j+1
        if k[2] is not None and k[1] is not None and (k[4] is not None or not atas): break
    return a, [None]+k

def satu(a):
    k, p, pf, kal, nama, sek = a
    b = SB.muat([p])
    if len(b) < 300: return []
    ix = {x["t"]: j for j, x in enumerate(b)}; c0 = [x["c"] for x in b]; nl = [(x.get("v") or 0)*x["c"] for x in b]
    try: fund = json.load(open(pf, encoding="utf-8"))
    except Exception: fund = None
    prof = K.profil_untuk(k, nama, sek); simpan = {}
    n = len(kal); o = [0.0]*n; c = [0.0]*n; w = None
    for q, t in enumerate(kal):
        j = ix.get(t)
        if j is not None: w = c0[j]; o[q] = (b[j].get("o") or w) if b[j].get("v") else w; c[q] = w
        elif w: o[q] = c[q] = w
    ps = [0.0]
    for v in c: ps.append(ps[-1]+v)
    m = [(ps[q+1]-ps[q-199])/200 if q >= 199 and c[q-199] else None for q in range(n)]
    out = []
    for q in range(260, n-2, 5):
        j = ix.get(kal[q]); f = SB.ciri(b, c0, nl, j) if j is not None else None
        if not f: continue
        fs = U.skor_pada(fund, date.fromisoformat(kal[q]), c[q], sek, prof, simpan) if fund and kal[q] >= "2023-04-01" else None
        tr = []
        for d in ((0, 21, 42) if q % 10 == 0 else (0,)):
            if q+d+1 < n: tr.append(jalur(o, c, m, q+d, min(n-1, q+250)))
        R = {}
        for h in HS:
            z = q+h
            if z >= n or (h > 5 and q % 10): continue
            for e in range(6):
                if h < 20 and e: continue
                r = []
                for (x, jl), d in zip(tr, (0, 21, 42)):
                    s = jl[e]; hj = o[s] if s is not None and s <= z else c[z]
                    r.append(hj*(1-BJ)/(x*(1+BB))-1)
                R[h, e] = (r[0], sum(r)/3 if h >= 63 and len(r) == 3 else None)
        out.append((q, k, f, fs, R))
    return out

def stat(xs, h, langkah):
    """xs = [(hasil bersih, IHSG)]"""
    if len(xs) < 8: return None
    s = [a-b for a, b in xs]; sd = st.stdev(s) or 1e-9; ne = len(s)*min(1, langkah/h); r = sorted(a for a, _ in xs)
    th = lambda v: math.exp(st.fmean(math.log1p(x) for x in v)*250/h)-1
    return {"n": len(s), "neff": round(ne, 1), "rata": st.fmean(a for a, _ in xs), "ihsg": st.fmean(b for _, b in xs), "selisih": st.fmean(s), "t": st.fmean(s)/sd*math.sqrt(ne),
            "menang": sum(x > 0 for x in s)/len(s), "untung": sum(a > 0 for a, _ in xs)/len(s), "buruk10": r[len(r)//10], "th": th([a for a, _ in xs]), "th_ihsg": th([b for _, b in xs])}

if __name__ == "__main__":
    C = sys.argv[1]; I = [x for x in SB.muat([os.path.join(C, "IHSG_15th.json")])] or [x for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")]
    hari = date.today().isoformat(); I = [x for x in I if x["t"] < hari]; kal = [x["t"] for x in I]; ci = [x["c"] for x in I]
    W = json.load(open(os.path.join(AKAR, "bobot_skor.json"))); tugas = []
    for r in csv.DictReader(open(os.path.join(AKAR, "daftar_emiten.csv"), encoding="utf-8")):
        p = os.path.join(C, r["kode"]+"_15th.json")
        if os.path.exists(p): tugas.append((r["kode"], p, os.path.join(C, r["kode"]+"_fund.json"), kal, r["nama"], r["sektor"] or ""))
    with Pool(max(2, os.cpu_count()-1)) as pl: hs = pl.map(satu, tugas, chunksize=10)
    per = {}
    for x in (y for h in hs for y in h): per.setdefault(x[0], []).append(x)
    G = {}
    for q, xs in sorted(per.items()):
        if len(xs) < 40: continue
        xs.sort(key=lambda x: x[1]); R = list(zip(*[SB.rank([x[2][j] for x in xs]) for j in range(13)])); s = {}
        for h in (1, 5, 20): w = [W[str(h)][z] for z in SB.CIRI]; s[h] = [sum(a*b for a, b in zip(w, r)) for r in R]
        bawah = sorted(s[20])[len(xs)//5]; idx = range(len(xs)); lang = max(1, len(xs)/40)
        acak = [int(v*lang) for v in range(40)]; fund = [i for i in idx if (xs[i][3] if xs[i][3] is not None else -9) >= 4]
        P = {"ACAK": lambda h: acak, "SKOR": lambda h: sorted(idx, key=lambda i: -s[min(h, 20)][i])[:20], "FUND": lambda h: fund, "PAKET": lambda h: [i for i in fund if s[20][i] > bawah]}
        masa = "latih" if kal[q] < "2019-01-01" else "uji"
        for nm, f in P.items():
            for h in HS:
                pilih = f(h)
                if len(pilih) < 5 or q+h >= len(kal) or (masa == "latih" and kal[q+h] >= "2019-01-01"): continue
                ih = ci[q+h]/ci[q]-1        # IHSG tutup hari sinyal -> tutup hari ke-h (lebih berat bagi pilihan yang masuk besok)
                for e in range(6):
                    for cc in (0, 1):
                        v = [xs[i][4][h, e][cc] for i in pilih if (h, e) in xs[i][4] and xs[i][4][h, e][cc] is not None]
                        if len(v) >= 5: G.setdefault((nm, masa, h, KEL[e], ("sekaligus", "cicil")[cc]), []).append((q, sum(v)/len(v), ih, len(v)))
        
    out = {}
    for k, v in G.items():
        r = stat([(a, b) for _, a, b, _ in v], k[2], 5 if k[2] < 20 else 10)
        if r: r["saham"] = round(st.fmean(x[3] for x in v)); r["awal"] = kal[v[0][0]]; out["|".join(map(str, k))] = r
    # pembanding pada tanggal mulai yang SAMA dengan FUND/PAKET, dan selisih berpasangan
    for k in [k for k in G if k[0] in ("FUND", "PAKET")]:
        L = 5 if k[2] < 20 else 10; tg = {x[0]: x for x in G[k]}
        for nm in ("ACAK", "SKOR"):
            v = {x[0]: x for x in G.get((nm,)+k[1:], []) if x[0] in tg}
            r = stat([(x[1], x[2]) for x in v.values()], k[2], L)
            if not r: continue
            r["saham"] = 40 if nm == "ACAK" else 20; r["awal"] = kal[min(v)]; out["|".join(map(str, (nm+"_masa_fund",)+k[1:]))] = r
            z = stat([(tg[q][1], x[1]) for q, x in v.items()], k[2], L); out["|".join(map(str, k))][f"vs_{nm}"] = [z["selisih"], z["t"], z["menang"]]
    os.makedirs(os.path.join(AKAR, "hasil"), exist_ok=True)
    json.dump({"sampai": kal[-1], "r": out}, open(os.path.join(AKAR, "uji_paket.json"), "w"), indent=0)
    F = lambda x: f"{100*x:+6.1f}"
    def baris(k, r): print(f"{k:44s} n{r['n']:4d}/{r['neff']:5.0f} saham{r['saham']:3d} rata{F(r['rata'])} IHSG{F(r['ihsg'])} selisih{F(r['selisih'])} t{r['t']:+5.1f} menang{100*r['menang']:4.0f}% buruk10{F(r['buruk10'])} | setahun{F(r['th'])} vs{F(r['th_ihsg'])}")
    for h in HS:
        for nm in ("ACAK_masa_fund", "SKOR_masa_fund", "FUND", "PAKET"):
            k = f"{nm}|uji|{h}|waktu|sekaligus"
            if k in out: baris(k, out[k]); print("      vs ACAK", out[k].get("vs_ACAK"))
    print("== ATURAN KELUAR vs keluar waktu (selisih rata-rata, selisih 10% terburuk; poin)")
    for h in HS[2:]:
        for e in KEL[1:]+("cicil",):
            t = []
            for nm, ms in (("ACAK", "latih"), ("SKOR", "latih"), ("ACAK", "uji"), ("SKOR", "uji")):
                a = out.get(f"{nm}|{ms}|{h}|waktu|sekaligus"); b = out.get(f"{nm}|{ms}|{h}|waktu|cicil" if e == "cicil" else f"{nm}|{ms}|{h}|{e}|sekaligus")
                if a and b: t.append((100*(b["rata"]-a["rata"]), 100*(b["buruk10"]-a["buruk10"]), 100*(b["th"]-a["th"])))
            if len(t) == 4: print(f"{h:4d} {e:16s}", " ".join(f"{x:+5.1f}/{y:+5.1f}/{z:+5.1f}" for x, y, z in t), "MEMBANTU" if all(x >= 0 and y > 0 for x, y, _ in t) else "")

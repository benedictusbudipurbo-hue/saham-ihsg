# hidup_tenang/PROTOKOL.txt. python hidup_tenang/uji.py indo <cache/tgl> <lama> <div> <jkse_lama> [bulan] | bei <harga bei> <div> | luar <negara4,divluar> <merata,divmerata>
import csv, glob, json, os, statistics as st, sys, time
from bisect import bisect_right
from collections import defaultdict
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(A, "..", "alat_uji"))
from uji_nasib import f, gabung
SEK = {r["kode"]: r["sektor"] for r in csv.DictReader(open(os.path.join(A, "..", "daftar_emiten.csv"), encoding="utf-8"))}; BIAYA = .0067; PJK = .9
BL = [f"{y}-{m:02d}" for y in range(2003, 2027) for m in range(1, 13)]; NB = len(BL)
def olah(k, b, D, nilai=None):
    """per akhir bulan: (harga, dividen bulan itu, nilai transaksi tengah, gejolak 250) ; None sebelum tercatat"""
    if len(b) < 260: return None
    T = [x[0] for x in b]; c = [x[1] for x in b]; v = [x[2] or 0 for x in b]
    if any(not .1 <= c[i]/c[i-1] <= 5 for i in range(1, len(c))): return None
    dm = defaultdict(float); [dm.__setitem__(t[:7], dm[t[:7]]+u) for t, u in D]; O = []; r = [0]+[c[i]/c[i-1]-1 for i in range(1, len(c))]
    for m in BL:
        i = bisect_right(T, m+"-31")-1
        if i < 0: O.append(None); continue
        hidup = T[i][:7] == m; d = dm.get(m, 0); d = d if 0 < d < c[i]*.6 else 0
        O.append((c[i], d, st.median(c[q]*v[q] if nilai is None else v[q] for q in range(i-59, i+1)) if hidup and i >= 60 else 0, st.pstdev(r[i-249:i+1]) if hidup and i >= 250 else None))
    return k, O, T[-1][:7], dict(dm)
def bacadiv(p): return [(time.strftime("%Y-%m-%d", time.gmtime(t+25200)), u) for t, u in json.load(open(p))] if os.path.exists(p) else []
def s_indo(a): k, C, FL, DV = a; return olah(k, gabung(k, C, FL), bacadiv(os.path.join(DV, k+".json")))
def s_luar(a): p, dv = a; b = [x for x in json.load(open(p)) if x[1]]; return olah(os.path.basename(p)[2:-5], b, bacadiv(os.path.join(dv, os.path.basename(p))))
def s_bei(a):
    p, DV = a; b = []; g = 1.0; pc = None; F = []
    for r in csv.DictReader(open(p)):
        c, pv = float(r["close"] or 0), float(r["previous"] or 0)
        if not c: continue
        if pc and pv and abs(pv/pc-1) > .001: g *= pc/pv
        pc = c; b.append([r["date"], c*g, float(r["value"] or 0)]); F.append(g)
    if not b: return None
    for x in b: x[1] /= F[-1]             # skala harga terakhir = skala dividen Yahoo
    return olah(os.path.basename(p)[:-4], b, bacadiv(os.path.join(DV, os.path.basename(p)[:-4]+".json")), 1)
def jalan(X, mode, awal, akhir, bul=12, n=20, sektor=True, batas=1e9, tanam=False, nol=False):
    """simulasi bulanan; keluar: [(bulan, modal, dividen bersih dibelanjakan)], daftar per tahun, pergantian"""
    H = {}; V = 1.0; kas = 0.0; O = []; L = []; ganti = []
    for q in range(BL.index(awal), BL.index(akhir)+1):
        inc = 0.0
        for k in list(H):
            x = X[k][0][q]
            if nol and X[k][1] < BL[q] and X[k][1] < BL[NB-1]: H[k] = 0.0; continue
            d = H[k]*x[1]*PJK if X[k][1] >= BL[q] else 0; inc += d
        if tanam and H: s = sum(H[k]*X[k][0][q][0] for k in H); [H.__setitem__(k, H[k]*(1+inc*(1-BIAYA)/s)) for k in H if s]
        if (int(BL[q][5:]) == bul or not H) and q >= 36:
            lik = {k: x[0][q] for k, x in X.items() if x[0][q] and x[0][q][2] >= (batas if batas else 0) and x[0][q][3]}
            if not batas and lik: md = st.median(x[2] for x in lik.values()); lik = {k: x for k, x in lik.items() if x[2] >= md}
            if len(lik) < 24: O.append((BL[q], 0, 0)); continue
            g = sorted(x[3] for x in lik.values()); t2, t23 = g[len(g)//2], g[2*len(g)//3]
            dv = lambda k, a: sum(X[k][2].get(m, 0) for m in BL[q-12*a-11:q-12*a+1])
            def yh(k): u = [dv(k, a) for a in range(3)]; return (min(u[0], f(u)) if mode in ("utama", "dua") else u[0])/X[k][0][q][0]
            if mode == "semua": pil = list(lik); tahan = set(pil) & set(H)
            else:
                S = sorted((k for k in lik if 0 < yh(k) <= .20 and (mode == "tinggi" or lik[k][3] <= (t2 if mode == "utama" else t23) and all(dv(k, a) > 0 for a in range(3)))), key=yh, reverse=True)
                tahan = {k for k in H if k in lik and dv(k, 0) > 0 and lik[k][3] <= t23} if mode == "utama" else set(S[:2*n if mode == "dua" else n]) & set(H); pil = list(tahan); cs = defaultdict(int)
                for k in pil: cs[SEK.get(k)] += 1
                for k in S:
                    if len(pil) >= n: break
                    if k in tahan or mode != "tinggi" and sektor and cs[SEK.get(k)] >= 5: continue
                    pil.append(k); cs[SEK.get(k)] += 1
            if len(pil) < 8:
                if not H: O.append((BL[q], 0, 0)); continue
                pil = list(H); tahan = set(H)
            nl = {k: H[k]*X[k][0][q][0] for k in H}; tot = sum(nl.values()) if H else V; baru = [k for k in pil if k not in tahan]
            if mode == "utama" and H:
                uang = sum(nl[k] for k in H if k not in tahan); 
                if baru: per = uang*(1-2*BIAYA)/len(baru) if uang else 0; H = {**{k: H[k] for k in tahan}, **{k: per/lik[k][0] for k in baru if per}}
                elif uang: H = {k: H[k]*(1+uang*(1-2*BIAYA)/max(1e-9, tot-uang)) for k in tahan}
                ganti.append(uang/tot if tot else 0)
            else:
                w = tot/len(pil); beda = sum(abs(w-nl.get(k, 0)) for k in set(pil) | set(H)); tot -= BIAYA*beda; ganti.append(beda/2/max(tot, 1e-9) if H else 0); H = {k: tot/len(pil)/X[k][0][q][0] for k in pil}
            L.append((BL[q], sorted(H, key=yh, reverse=True) if mode != "semua" else [], {k: yh(k) for k in H if k in lik} if mode != "semua" else {}))
        O.append((BL[q], sum(H[k]*X[k][0][q][0] for k in H), inc))
    return [x for x in O if x[1] > 0], L, ganti
def ringkas(nm, O, ganti, dep=None):
    v0 = O[0][1]; y = {}; n = (len(O)-1)/12
    for m, v, d in O[1:]: y[m[:4]] = y.get(m[:4], 0)+d/v0*100
    pk = dd = 0
    for m, v, d in O: pk = max(pk, v); dd = min(dd, v/pk-1)
    print(f"{nm:24s} modal {100*((O[-1][1]/v0)**(1/n)-1):+.1f}%/th | dividen bersih/th dari modal awal: {' '.join(f'{k[2:]}:{u:.1f}' for k, u in y.items())} | terdalam {100*dd:.0f}% | ganti {100*f(ganti[1:] or [0]):.0f}%/th")
    return y, dd
def jendela(O, h, dep):
    r = []
    for i in range(0, len(O)-12*h, 3):
        a, b = O[i], O[i+12*h]; inc = sum(x[2] for x in O[i+1:i+12*h+1]); d = 1.0
        for x in O[i+1:i+12*h+1]: d *= 1+dep[x[0]]/12
        r.append((b[1]/a[1]-1, (b[1]+inc)/a[1]-1, d-1, inc/a[1]/h))
    return r
def total(O): return 1.0 if not O else (O[-1][1]/O[0][1])**(12/(len(O)-1))-1
if __name__ == "__main__":
    md = sys.argv[1]
    if md == "indo":
        C, FL, DV, JL = sys.argv[2:6]; BU = int(sys.argv[6]) if len(sys.argv) > 6 else 12; K = sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(FL, "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p})
        with Pool(3) as p: X = {x[0]: x[1:] for x in p.imap_unordered(s_indo, [(k, C, FL, DV) for k in K], chunksize=16) if x}
        r = json.load(open(JL))["chart"]["result"][0]; I = {}; [I.__setitem__(time.strftime("%Y-%m", time.gmtime(t+25200)), c) for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c]; [I.__setitem__(x["t"][:7], x["c"]) for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")]
        R = sorted((x["tanggal"], float(x["suku_bunga"])) for x in csv.DictReader(open(os.path.join(A, "..", "suku_bunga.csv"), encoding="utf-8")) if x["bank"] == "BI"); dep = {m: ((max((q for q in R if q[0] <= m+"-28"), default=None) or (0, 6.125))[1]-.5)/100*.8 for m in BL}
        inf = {x["bulan"]: float(x["inflasi_tahunan"])/100 for x in csv.DictReader(open(os.path.join(A, "..", "inflasi.csv"), encoding="utf-8"))}
        aw = f"2009-{BU:02d}"; ak = "2026-12"; Z = {}
        for nm, m, tn in (("ATURAN 2", "dua", 0), ("P1 dividen tertinggi", "tinggi", 0), ("P2 semua saham", "semua", 0), ("TANAM aturan 2", "dua", 1), ("TANAM P1", "tinggi", 1), ("TANAM P2", "semua", 1)): Z[nm] = jalan(X, m, aw, ak, BU, tanam=bool(tn)); ringkas(nm, Z[nm][0], Z[nm][2])
        json.dump({nm: [(m, v) for m, v, _ in z[0]] for nm, z in Z.items() if "TANAM" in nm} | {"dep": dep, "inf": inf, "ihsg": I, "inc": {nm: [(m, v, d) for m, v, d in z[0]] for nm, z in Z.items() if "TANAM" not in nm}}, open(os.path.join(sys.argv[-1] if os.path.isdir(sys.argv[-1]) else ".", "hd_deret.json"), "w")) if os.path.isdir(sys.argv[-1]) else None
        O = Z["ATURAN 2"][0]; m0 = O[0][0]; print("mulai", m0, "| IHSG", f"{100*((I[ak]/I[m0])**(12/(len(O)-1))-1):+.1f}%/th + dividen ±2%"); G = 1.0
        for m, _, _ in O[1:]: G *= 1+dep[m]/12
        print("deposito bersih", f"{100*(G**(12/(len(O)-1))-1):.1f}%/th", "| inflasi rata 2010-26", f"{100*f(inf.values()):.1f}%")
        for nm in ("ATURAN 2", "P1 dividen tertinggi", "P2 semua saham"):
            for h in (1, 3, 5, 10): w = jendela(Z[nm][0], h, dep); print(f"  {nm:22s} {h:2d} th: modal turun {100*f(x[0] < 0 for x in w):.0f}% | modal+dividen rugi {100*f(x[1] < 0 for x in w):.0f}% | menang deposito {100*f(x[1] > x[2] for x in w):.0f}% | hasil tengah {100*st.median(x[1] for x in w):+.0f}% terburuk {100*min(x[1] for x in w):+.0f}% | dividen/th tengah {100*st.median(x[3] for x in w):.1f}% terendah {100*min(x[3] for x in w):.1f}% ({len(w)})")
        for t, l, y in Z["ATURAN 2"][1]: print(" ", t, len(l), "yield hati-hati rata", f"{100*f(y.values()):.1f}%", " ".join(f"{k}:{100*y[k]:.0f}" for k in l if k in y) if t > "2023" else "")
    elif md == "bei":
        with Pool(3) as p: X = {x[0]: x[1:] for x in p.imap_unordered(s_bei, [(q, sys.argv[3]) for q in glob.glob(os.path.join(sys.argv[2], "*.csv"))], chunksize=16) if x}
        for nm, m, tn in (("ATURAN 2", "dua", 0), ("TANAM aturan 2", "dua", 1), ("TENANG-RUTIN", "utama", 0), ("P1", "tinggi", 0), ("P2", "semua", 0), ("TANAM utama", "utama", 1), ("TANAM P1", "tinggi", 1), ("TANAM P2", "semua", 1)): z = jalan(X, m, "2020-12", "2026-12", tanam=bool(tn), nol=True); ringkas(nm, z[0], z[2])
    else:
        for u in sys.argv[2:]:
            a, d = u.split(",")
            with Pool(3) as p: E = [x for x in p.imap_unordered(s_luar, [(q, d) for q in glob.glob(os.path.join(a, "s_*.json")) if not os.path.basename(q).startswith("s__")], chunksize=8) if x]
            for m in sorted({x[0].rsplit(".", 1)[-1] for x in E}):
                X = {x[0]: x[1:] for x in E if x[0].endswith("."+m)}; o = []; ak = {"SS": "2010-03", "SR": "2017-06", "QA": "2023-12"}.get(m, "2026-11")
                for q in ("dua", "tinggi", "semua", "utama"): z = jalan(X, q, "2007-12", ak, sektor=False, batas=None, tanam=True); o.append((total(z[0]), len(z[0]), min([len(l) for _, l, _ in z[1]] or [0])))
                z = jalan(X, "dua", "2007-12", ak, sektor=False, batas=None)[0]
                if len(z) < 72: print(m, "tidak cukup"); continue
                print(f"{m}: aturan 1 {100*o[3][0]:+.1f} | TANAM aturan 2 {100*o[0][0]:+.1f} | tertinggi {100*o[1][0]:+.1f} | semua {100*o[2][0]:+.1f} %/th ({o[0][1]} bln) | dividen bersih rata {100*12*f(x[2]/x[1] for x in z):.1f}% | modal {100*total(z):+.1f}%/th", "MENANG" if o[0][0] > o[2][0] else "kalah")

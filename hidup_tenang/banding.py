# hidup_tenang/PROTOKOL.txt: uji tekan, ketepatan perkiraan, perbandingan. python hidup_tenang/banding.py <cache/tgl> <lama> <div> <hd_deret.json> <emas/>
import glob, json, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import uji as U
f = st.fmean; BB = set("ADRO ITMG PTBA BSSR HRUM INDY BYAN TOBA DOID KKGI MBAP GEMS ABMM AADI".split())
def tekan(a):
    nm, X, ar = a; kw = dict(ar); by = kw.pop("biaya", None); aw = kw.pop("awal", "2009-12")
    if by: U.BIAYA = by
    z = U.jalan(X, "dua", aw, "2026-12", tanam=True, **kw); p = U.jalan(X, "semua", aw, "2026-12", tanam=True, **{k: v for k, v in kw.items() if k in ("bul", "batas")}); m = U.jalan(X, "dua", aw, "2026-12", **kw)[0]
    return nm, U.total(z[0]), U.total(p[0]), U.total(m), len(z[0])
if __name__ == "__main__":
    C, FL, DV, DR, EM = sys.argv[1:6]; K = sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(FL, "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}); J = json.load(open(DR))
    with Pool(3) as p: X = {x[0]: x[1:] for x in p.imap_unordered(U.s_indo, [(k, C, FL, DV) for k in K], chunksize=16) if x}
    O, L, _ = U.jalan(X, "dua", "2009-12", "2026-12"); B = defaultdict(float)
    print("KETEPATAN PERKIRAAN (tahun: hati-hati bersih %, nyata %, nyata/perkiraan, saham yang memotong >=30%, berhenti)"); R = []; pot = henti = n = 0
    for t, l, y in L:
        q = U.BL.index(t)
        if q+12 >= len(U.BL): break
        dv = lambda k, a: sum(X[k][2].get(m, 0) for m in U.BL[a-11:a+1]); w = [(dv(k, q), dv(k, q+12)) for k in l]; ny = f(b/X[k][0][q][0] for k, (a, b) in zip(l, w))*.9; pr = f(y.values())*.9; R.append(ny/pr); a1 = sum(b < .7*a for a, b in w); a0 = sum(b == 0 for a, b in w); pot += a1; henti += a0; n += len(w)
        [B.__setitem__(k, B[k]+b/X[k][0][q][0]) for k, (a, b) in zip(l, w)]; print(f"  {t} {100*pr:.1f} {100*ny:.1f} {ny/pr:.2f} {a1}/{len(w)} {a0}")
    print(f"  rasio tengah {st.median(R):.2f}, terendah {min(R):.2f}; memotong >=30% {100*pot/n:.0f}%, berhenti {100*henti/n:.0f}%"); T3 = sorted(B, key=B.get, reverse=True)[:3]; print("  penyumbang dividen terbesar:", T3)
    V = [("acuan", X, {}), ("tinjau Maret", X, {"bul": 3, "awal": "2010-03"}), ("tinjau Juni", X, {"bul": 6, "awal": "2010-06"}), ("tinjau September", X, {"bul": 9, "awal": "2010-09"}), ("10 saham", X, {"n": 10}), ("15 saham", X, {"n": 15}), ("30 saham", X, {"n": 30}), ("biaya 2x", X, {"biaya": .0134}), (">= Rp10 M", X, {"batas": 1e10}), ("tanpa batu bara", {k: v for k, v in X.items() if k not in BB}, {}), ("tanpa 3 terbesar", {k: v for k, v in X.items() if k not in T3}, {})]
    for v in V: b0 = U.BIAYA; r = tekan(v); U.BIAYA = b0; print(f"  {r[0]:18s} ditanam {100*r[1]:+.1f}% lawan P2 {100*r[2]:+.1f}% | dibelanjakan, modal {100*r[3]:+.1f}% {'' if r[1] > r[2] else 'KALAH'}")
    med = lambda s: (lambda Z: {t: st.median(v[-5:]) for t, v in Z.items()})((lambda Z: [Z[t[:7]].append(c) for t, c in json.load(open(os.path.join(EM, s+".json")))] and Z)(defaultdict(list)))
    g, r = med("GC_F"), med("IDR_X"); BL = [m for m in U.BL if "2010-05" <= m <= "2026-12"]; D = dict(J["TANAM aturan 2"]); I = J["ihsg"]; dep = J["dep"]; inf = {**J["inf"]}; la = 0
    for m in BL: la = inf.get(m, la); inf[m] = la
    a = lambda S, i: S[BL[i]]/S[BL[i-1]]-1; em = {m: g[m]*r[m] for m in BL if m in g and m in r}; [em.setdefault(m, em[BL[i-1]]) for i, m in enumerate(BL) if i]
    A = {"saham dividen": [a(D, i) for i in range(1, len(BL))], "deposito": [dep[m]/12 for m in BL[1:]], "SBN ritel": [((dep[m]/.8+.005)+.0075)*.9/12 for m in BL[1:]], "emas": [a(em, i) for i in range(1, len(BL))], "IHSG": [a(I, i)+.018/12 for i in range(1, len(BL))]}
    A["saham dividen, versi hati-hati"] = [x-.0437/12 for x in A["saham dividen"]]      # dikurangi 4,4 poin per tahun (anggapan pengaman, bukan taksiran)
    def camp(W): return [sum(w*A[k][i] for k, w in W.items()) for i in range(len(BL)-1)]
    M = {k: v for k, v in A.items()}; SD = "saham dividen"; SW = "saham dividen, versi hati-hati"
    for s, nm in ((SD, "uji"), (SW, "hati-hati")): M |= {f"50 dividen/50 SBN ({nm})": camp({s: .5, "SBN ritel": .5}), f"30 dividen/70 SBN ({nm})": camp({s: .3, "SBN ritel": .7}), f"40 dividen/40 SBN/20 emas ({nm})": camp({s: .4, "SBN ritel": .4, "emas": .2})}
    IF = [inf[m]/12 for m in BL[1:]]; N = len(IF)
    print("\nPERBANDINGAN 2010-05..2026-12: hasil/th, terdalam, 12 bln terburuk | ambil 4/5/6% per tahun naik ikut inflasi, 10 tahun: porsi jendela nilai nyata >=100% / >=50% / terburuk")
    for nm, r in M.items():
        v = pk = 1; dd = 0
        for x in r: v *= 1+x; pk = max(pk, v); dd = min(dd, v/pk-1)
        def p12(i): 
            u = 1
            for x in r[i:i+12]: u *= 1+x
            return u-1
        s = f"{nm:34s} {100*(v**(12/N)-1):+5.1f}% {100*dd:4.0f}% {100*min(p12(i) for i in range(N-11)):+4.0f}% |"
        for ab in (.04, .05, .06):
            H = []
            for i in range(0, N-119, 3):
                v = 1.0; h = 1.0
                for j in range(i, i+120): h *= 1+IF[j]; v = max(0, v*(1+r[j])-ab/12*h)
                H.append(v/h)
            s += f" {100*ab:.0f}%: {100*f(x >= 1 for x in H):.0f}/{100*f(x >= .5 for x in H):.0f}/{100*min(H):.0f}%"
        print(s, f"({len(H)})")

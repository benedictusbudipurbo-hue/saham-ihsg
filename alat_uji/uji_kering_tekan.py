# PROTOKOL_kering.txt uji tekan akhir. python uji_kering_tekan.py luar|indo|bei <folder> [lama]
import glob, os, sys, statistics as st
from bisect import bisect_right
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, tgl, tt, f, AKHIR
def saham(a):
    m, b = baca(a[0]); K = a[1].get(m, []); ak = AKHIR.get(m, "9"); n = len(b); O = []; bei = a[0][0] == "bei"
    if n < 330 or len(K) < 330: return O
    T = [q[0] for q in b]; c = [q[1] for q in b]; w = [q[1]*q[2] for q in b]; L = [0]*(n+1); bk = [0]*(n+1); pos = lambda t: bisect_right(T, t)-1
    for i in range(n): L[i+1] = L[i]+(w[i] > 0); bk[i+1] = bk[i]+(i > 0 and not .4 <= c[i]/c[i-1] <= 2.5)
    for t in range(271, len(K)-62, 20):
        i = pos(K[t])
        if i < 270 or T[i] < K[t-3] or L[i+1]-L[i-59] < 45 or bk[i+1] != bk[i-269] or K[t+61] > ak or m == "ID" and st.median(w[i-59:i+1]) < 1e9: continue
        lm = st.median(w[i-269:i-19]); j, q = pos(K[t+1]), pos(K[t+61])
        if lm <= 0 or bk[q+1] != bk[j+1] or not (bei or T[-1] >= K[t+61]): continue
        O.append((m, t, K[t], c[q]/c[j]-1, f(w[i-19:i+1])/lm <= .5 and abs(c[i]/c[i-20]-1) <= .05, c[i]/max(c[i-249:i+1]), c[i]/c[i-250], a[0][1]))
    return O
if __name__ == "__main__":
    md, X = sys.argv[1:3]
    if md == "indo": A = [(md, k, X, sys.argv[3]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(sys.argv[3], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(X, "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[2:-5] if md == "luar" else os.path.basename(p)[:-4], X, "") for p in glob.glob(os.path.join(X, "s_*.json" if md == "luar" else "*.csv")) if not os.path.basename(p).startswith("s__")]
    with Pool(3) as p:
        C = defaultdict(lambda: defaultdict(int)); [C[m].__setitem__(t, C[m][t]+1) for m, d in p.imap_unordered(tgl, A, chunksize=8) for t in d]
        KL = {m: sorted(t for t, q in d.items() if q >= (8 if md == "indo" else max(3, .15*max(d.values())))) for m, d in C.items()}; G = defaultdict(list)
        [G[x[0], x[1]].append(x) for r in p.imap_unordered(saham, [(a, KL) for a in A], chunksize=8) for x in r]
    G = {q: w for q, w in G.items() if len(w) >= 20}; hy = lambda t: t[:4]+("a" if t[5:7] < "07" else "b")
    def cetak(nm, D, mn=5):
        Z = defaultdict(list); M = defaultdict(list); [(Z[hy(x[2])].append(d), M[x[0]].append(d)) for x, d in D]; z = [f(w) for w in Z.values() if len(w) >= mn]
        print(f"  {nm:44s} {100*f(z):+.2f}% t {tt(z):+.1f} ({len(z)}) n {len(D)} | tengah {100*st.median(d for _, d in D):+.1f} | negatif di {sum(q < 0 for q in z)}/{len(z)} setengah tahun |", " ".join(f"{m} {100*f(w):+.1f}" for m, w in sorted(M.items()) if len(w) >= 30))
    P = []; Q = []; S = {}; DP = []; mk = [0, 0, 0, 0]
    for w in G.values():
        r = f(x[3] for x in w); u = sorted(w, key=lambda x: x[5]); a = {x[7]: i/len(w) for i, x in enumerate(u)}; u = sorted(w, key=lambda x: x[6]); b = {x[7]: i/len(w) for i, x in enumerate(u)}; bi = [x for x in w if not x[4]]
        for x in w: mk[2*x[4]] += x[3] > r; mk[2*x[4]+1] += 1
        for x in w:
            if not x[4]: continue
            P.append((x, x[3]-r)); k = sorted(bi, key=lambda y: abs(a[y[7]]-a[x[7]])+abs(b[y[7]]-b[x[7]]))[:5]; Q.append((x, x[3]-f(y[3] for y in k))); S.setdefault((x[0], x[7], hy(x[2])), Q[-1])
        d1, d0 = [x for x in w if x[5] >= .9 and x[4]], [x for x in w if x[5] >= .9 and not x[4]]
        if len(d0) >= 3: DP += [(x, x[3]-f(y[3] for y in d0)) for x in d1]
    cetak("kurang pasar", P); cetak("kurang kembar puncak & naik setahun", Q); cetak("sama, satu per saham per setengah tahun", list(S.values())); len(DP) > 60 and cetak("dekat puncak: kering kurang tidak kering", DP, 3)
    print(f"  mengalahkan rata-rata pasar: kering {100*mk[2]/mk[3]:.0f}% | saham lain {100*mk[0]/mk[1]:.0f}% | porsi kering {100*mk[3]/(mk[1]+mk[3]):.0f}% dari catatan")

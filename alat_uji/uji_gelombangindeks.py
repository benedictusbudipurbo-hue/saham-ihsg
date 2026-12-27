# PROTOKOL_siklusgelombang.txt bagian 3. python uji_gelombangindeks.py <jkse_rapi.json> <folder indeks>   (+-30 dtk)
import glob, math, os, random, statistics as st, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_siklusgelombang import ayun, f
from uji_trenihsg import baca
tt = lambda d: f(d)/st.stdev(d)*len(d)**.5
def lima(p, th):
    P = ayun(p, th); q = [math.exp(p[i]) for i in P]; O = []
    for i in range(len(P)-5):
        s, a, b, c, d, e = q[i:i+6]
        if a > s: O.append((P[i+5], b > s and c > a and d > a and e > c and not (c-b < a-s and c-b < e-d)))
    return O, [P[i] for i in range(1, len(P)) if q[i] > q[i-1]]
def kerja(a):
    nm, X, N = a; p = [math.log(c) for _, c in X]; r = [y-x for x, y in zip(p, p[1:])]; mu = f(r); R = random.Random(3); H = {}
    for th in (.06, .10):
        O, pk = lima(p, th)
        if len(O) < 8: continue
        T = []
        for _ in range(N):
            z = [0.0]
            for x in r: z.append(z[-1]+mu+(x-mu)*R.choice((1, -1)))
            u = lima(z, th)[0]; T.append(f(x[1] for x in u) if u else 0)
        A = f(x[1] for x in O); sah = {i for i, y in O if y}; K = {1: [], 0: []}
        for i in pk:
            j = next((q for q in range(i+1, len(p)) if p[q] <= p[i]-th), None)
            if j: K[i in sah].append([100*(math.exp(p[min(j+h, len(p)-1)]-p[j])-1) if j+h < len(p) else None for h in (60, 120)])
        g = lambda k, h: [x[h] for x in K[k] if x[h] is not None]
        H[th] = (A, f(T), sum(t < A for t in T)/N, len(O), sum(x[1] for x in O), [(f(g(1, h)) if g(1, h) else None, f(g(0, h)) if g(0, h) else None, len(g(1, h))) for h in (0, 1)])
    return nm, H
if __name__ == "__main__":
    I = baca(sys.argv[1]); L = [("IHSG", I, 200), ("IHSG s.d.2007", [x for x in I if x[0] < "2008"], 200), ("IHSG 2008-", [x for x in I if x[0] >= "2008"], 200)]
    for q in sorted(glob.glob(os.path.join(sys.argv[2], "*.json"))):
        Y = baca(q); n = os.path.basename(q)[:-5]
        if "J203" in n or len(Y) < 2500 or any(not .7 < b[1]/a[1] < 1.4 for a, b in zip(Y, Y[1:])): continue
        L.append((n, Y, 25))
    with Pool(3) as P: H = P.map(kerja, L, 1)
    for th in (.06, .10):
        print(f"AMBANG {th:.0%}")
        for nm, h in H[:3]:
            if th in h: x = h[th]; print(f"  {nm}: {100*x[0]:.1f}% lawan tiruan {100*x[1]:.1f}% persentil {100*x[2]:.0f} (deret {x[3]}, sah {x[4]}) | sesudah gelombang 5 lawan puncak lain: "+"; ".join(f"{hr} hr {a if a is None else round(a, 1)} / {b if b is None else round(b, 1)} (n {n})" for hr, (a, b, n) in zip((60, 120), x[5])))
        Z = [(n, h[th]) for n, h in H[3:] if th in h]; d = [100*(x[0]-x[1]) for _, x in Z]; print(f"  {len(Z)} indeks luar: beda {f(d):+.1f} poin t {tt(d):+.1f}, di atas tiruan {sum(x > 0 for x in d)}; rata asli {100*f(x[0] for _, x in Z):.1f}")
        for q, hr in enumerate((60, 120)):
            w = [x[5][q][0]-x[5][q][1] for _, x in Z if x[5][q][0] is not None and x[5][q][1] is not None and x[5][q][2] >= 2]; print(f"    sesudah gelombang 5 kurang puncak lain, {hr} hari: {f(w):+.2f} poin t {tt(w):+.1f} lebih buruk di {sum(x < 0 for x in w)}/{len(w)}")

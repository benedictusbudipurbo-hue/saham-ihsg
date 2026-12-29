# PROTOKOL_pantulsaham.txt. python uji_pantulsaham.py <harga bei> [KODE]
import glob, math, os, random, statistics as st, sys
from collections import deque
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 2 and st.stdev(d) else 0
def batas(c, N):
    """S, R dari hari i-N..i-10"""
    n = len(c); S = [None]*n; R = [None]*n; a = deque(); b = deque()
    for i in range(n):
        j = i-10
        if j < 0: continue
        while a and c[a[-1]] >= c[j]: a.pop()
        while b and c[b[-1]] <= c[j]: b.pop()
        a.append(j); b.append(j)
        while a[0] < i-N: a.popleft()
        while b[0] < i-N: b.popleft()
        if i >= N: S[i] = c[a[0]]; R[i] = c[b[0]]
    return S, R
def sentuh(c, S, R):
    """[(i, 'S'|'R')]"""
    O = []; js = jr = False; ls = lr = -99
    for i in range(len(c)):
        if S[i] is None: continue
        if c[i] >= S[i]*1.05: js = True
        if c[i] <= R[i]*.95: jr = True
        if js and S[i]*.98 <= c[i] <= S[i]*1.02 and R[i] > S[i]*1.05:
            if i-ls >= 10: O.append((i, "S")); ls = i
            js = False
        if jr and R[i]*.98 <= c[i] <= R[i]*1.02 and R[i] > S[i]*1.05:
            if i-lr >= 10: O.append((i, "R")); lr = i
            jr = False
    return O
def pantul(c, i, k):
    for j in range(i+1, min(len(c), i+61)):
        if c[j] >= c[i]*1.05: return k == "S"
        if c[j] <= c[i]*.95: return k == "R"
def dagang(c, S, R, E, lo=0, hi=10**9):
    O = []; bb = -1
    for i, k in E:
        if k != "S" or i+1 >= len(c) or i <= bb or not lo <= i < hi: continue
        j = i+1
        while j < len(c)-1 and j-i < 60 and c[j] < R[i]*.98 and c[j] >= S[i]*.95: j += 1
        j = min(len(c)-1, j+1) if j > i+1 else min(len(c)-1, i+2); O.append((i, j, c[j]/c[i+1]-1-.01)); bb = j
    return O
def ragam(c, n):
    x = [math.log(b/a) for a, b in zip(c, c[1:])]; m = f(x); y = [math.log(c[i+n]/c[i])-n*m for i in range(len(c)-n)]; return f(v*v for v in y)/n/st.pvariance(x)
def ukur(c, N):
    S, R = batas(c, N); E = sentuh(c, S, R); s = [pantul(c, i, k) for i, k in E if k == "S"]; r = [pantul(c, i, k) for i, k in E if k == "R"]; s = [x for x in s if x is not None]; r = [x for x in r if x is not None]; D = dagang(c, S, R, E); v = 1
    for x in D: v *= 1+x[2]
    return dict(S=100*f(s) if s else None, nS=len(s), R=100*f(r) if r else None, nR=len(r), C=100*(v-1), nC=len(D), V20=ragam(c, 20), V60=ragam(c, 60)), E, D
def tiru(a):
    c, b = a; R = random.Random(b); x = [q/p for p, q in zip(c, c[1:])]; R.shuffle(x); o = [c[0]]
    for r in x: o.append(o[-1]*r)
    return [ukur(o, N)[0] for N in (120, 60)]
def lain(a):
    m, b = baca(a); b = [q for q in b if q[2] > 0]
    if len(b) < 1000 or st.median(q[1]*q[2] for q in b) < 1e9: return None
    c = [q[1] for q in b]; h = len(c)//2
    if any(not .4 <= y/x <= 2.5 for x, y in zip(c, c[1:])): return None
    S, R = batas(c, 120); E = sentuh(c, S, R); p = lambda lo, hi: [100*x[2] for x in dagang(c, S, R, E, lo, hi)]; q = lambda lo, hi, k: [z for z in (pantul(c, i, j) for i, j in E if j == k and lo <= i < hi) if z is not None]
    return a[1], ragam(c[:h], 60), p(0, h), ragam(c[h:], 60), p(h, 10**9), q(0, 10**9, "S"), q(0, 10**9, "R")
if __name__ == "__main__":
    H = sys.argv[1]; K = sys.argv[2] if len(sys.argv) > 2 else "CMRY"; b = [q for q in baca(("bei", K, H, ""))[1] if q[2] > 0]; T = [q[0] for q in b]; c = [q[1] for q in b]
    with Pool(3) as p: Z = p.map(tiru, [(c, i) for i in range(1000)], 20); L = [x for x in p.map(lain, [("bei", os.path.basename(q)[:-4], H, "") for q in sorted(glob.glob(os.path.join(H, "*.csv")))], 8) if x]
    for w, N in enumerate((120, 60)):
        u, E, D = ukur(c, N); print(f"== {K} N={N}, {len(c)} hari, tahan terus {100*(c[-1]/c[N]-1):+.0f}%")
        for k, nm in (("S", "memantul di support %"), ("R", "memantul di resistance %"), ("V20", "rasio ragam 20"), ("V60", "rasio ragam 60"), ("C", "formula beli support, total %")):
            y = sorted(z[w][k] for z in Z if z[w][k] is not None); print(f"  {nm:30s} {u[k]:.2f} (n {u.get('n'+k, '')}) | tiruan tengah {st.median(y):.2f}, di atas {100*f(v < u[k] for v in y):.0f}% tiruan")
        if N == 120: print("  sentuhan:", " ".join(f"{k}{T[i][2:]}@{c[i]:.0f}{'+' if pantul(c, i, k) else '?' if pantul(c, i, k) is None else '-'}" for i, k in E)); print("  transaksi:", " ".join(f"{T[i+1][2:]}>{T[j][2:]}:{100*x:+.0f}%" for i, j, x in D))
        S, R = batas(c, N); print(f"  sekarang {T[-1]} tutup {c[-1]:.0f}, S {S[-1]:.0f}, R {R[-1]:.0f}")
    print("== SAHAM LAIN", len(L)); n = len(L)//5; v1 = set(x[0] for x in sorted(L, key=lambda x: x[1])[:n]); s1 = set(x[0] for x in sorted((x for x in L if x[2]), key=lambda x: -f(x[2]))[:n])
    print(f"semua saham: memantul di support {100*f(z for x in L for z in x[5]):.1f}% n {sum(len(x[5]) for x in L)}, di resistance {100*f(z for x in L for z in x[6]):.1f}%; {K} urutan rasio ragam separuh pertama", 1+sorted(x[1] for x in L).index(next(x[1] for x in L if x[0] == K)), "dari", len(L))
    for nm, P in (("20% paling bolak-balik", v1), ("20% formula terbaik", s1), ("dua-duanya", v1 & s1)):
        A = [f(x[4]) for x in L if x[0] in P and x[4]]; O = [f(x[4]) for x in L if x[0] not in P and x[4]]; d = f(A)-f(O); se = (st.variance(A)/len(A)+st.variance(O)/len(O))**.5
        print(f"{nm:24s} separuh kedua per transaksi {f(A):+.2f}% t {tt(A):+.1f} saham {len(A)} | saham lain {f(O):+.2f}% beda t {d/se:+.1f} | rasio ragam separuh kedua {st.median(x[3] for x in L if x[0] in P):.2f} lawan {st.median(x[3] for x in L if x[0] not in P):.2f}")
    a = [x[1] for x in L]; bb = [x[3] for x in L]; ra = {v: i for i, v in enumerate(sorted(a))}; rb = {v: i for i, v in enumerate(sorted(bb))}; print("korelasi peringkat sifat bolak-balik separuh 1 dan 2: %.2f" % st.correlation([ra[v] for v in a], [rb[v] for v in bb]))

# PROTOKOL_pantulsaham.txt putaran 146. python uji_kembalirata.py <harga bei> [KODE]
import glob, os, random, statistics as st, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_pantulsaham import baca, ragam, f, tt
SUSUN = ((60, .93), (60, .95), (60, .90), (40, .93), (90, .93))
def dagang(c, n, b, lo=0, hi=10**9):
    C = [0.0]
    for x in c: C.append(C[-1]+x)
    m = lambda i: (C[i+1]-C[i+1-n])/n; O = []; i = max(n-1, lo)
    while i < min(len(c)-1, hi):
        if c[i] <= b*m(i):
            j = i+1
            while j < len(c)-1 and j-i < 60 and c[j] < m(j): j += 1
            j = min(len(c)-1, j+1); O.append((i, j, c[j]/c[i+1]-1-.01)) if j > i+1 else None; i = j
        i += 1
    return O
def tot(D):
    v = 1
    for x in D: v *= 1+x[2]
    return 100*(v-1)
def tiru(a):
    c, b = a; R = random.Random(b); x = [q/p for p, q in zip(c, c[1:])]; R.shuffle(x); o = [c[0]]
    for r in x: o.append(o[-1]*r)
    return [tot(dagang(o, *s)) for s in SUSUN]
def lain(a):
    b = [q for q in baca(a)[1] if q[2] > 0]
    if len(b) < 1000 or st.median(q[1]*q[2] for q in b) < 1e9: return None
    c = [q[1] for q in b]; h = len(c)//2
    if any(not .4 <= y/x <= 2.5 for x, y in zip(c, c[1:])): return None
    return a[1], ragam(c[:h], 60), [100*x[2] for x in dagang(c, 60, .93, 0, h)], [100*x[2] for x in dagang(c, 60, .93, h)], ragam(c, 60)
if __name__ == "__main__":
    H = sys.argv[1]; K = sys.argv[2] if len(sys.argv) > 2 else "CMRY"; b = [q for q in baca(("bei", K, H, ""))[1] if q[2] > 0]; T = [q[0] for q in b]; c = [q[1] for q in b]; h = len(c)//2
    with Pool(3) as p: Z = p.map(tiru, [(c, i) for i in range(1000)], 20); L = [x for x in p.map(lain, [("bei", os.path.basename(q)[:-4], H, "") for q in sorted(glob.glob(os.path.join(H, "*.csv")))], 8) if x]
    print(f"{K} tahan terus {100*(c[-1]/c[60]-1):+.0f}%")
    for w, s in enumerate(SUSUN):
        D = dagang(c, *s); y = sorted(z[w] for z in Z); u = tot(D); print(f"rata {s[0]} batas {s[1]}: total {u:+.1f}% transaksi {len(D)} untung {sum(x[2] > 0 for x in D)} terburuk {100*min(x[2] for x in D):+.1f}% | separuh {tot([x for x in D if x[0] < h]):+.1f}/{tot([x for x in D if x[0] >= h]):+.1f} | hari pegang {sum(j-i for i, j, _ in D)} | tiruan tengah {st.median(y):+.1f}, di atas {100*f(v < u for v in y):.0f}%")
        if not w: print("  "+" ".join(f"{T[i+1][2:]}@{c[i+1]:.0f}>{T[j][2:]}@{c[j]:.0f}:{100*x:+.0f}%" for i, j, x in D))
    r = sum(c[-60:])/60; print(f"sekarang {T[-1]} tutup {c[-1]:.0f}, rata-rata 60 hari {r:.0f}, jarak {100*(c[-1]/r-1):+.1f}%")
    n = len(L)//5; o = sorted(L, key=lambda x: x[1]); P = {x[0] for x in o[:n]}; A = [f(x[3]) for x in L if x[0] in P and x[3]]; O = [f(x[3]) for x in L if x[0] not in P and x[3]]; se = (st.variance(A)/len(A)+st.variance(O)/len(O))**.5
    print(f"SAHAM LAIN {len(L)}: paling bolak-balik, separuh kedua {f(A):+.2f}% per transaksi t {tt(A):+.1f} tengah {st.median(A):+.1f} saham {len(A)} | lainnya {f(O):+.2f}% t {tt(O):+.1f} | beda t {(f(A)-f(O))/se:+.1f}")
    A = [x for x in L if x[4] < .5]; print("rasio ragam 60 seluruh riwayat < 0,5:", " ".join(f"{x[0]} {x[4]:.2f}" for x in sorted(A, key=lambda x: x[4])))

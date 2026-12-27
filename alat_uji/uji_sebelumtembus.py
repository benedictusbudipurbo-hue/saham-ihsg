# PROTOKOL_sebelumtembus.txt. python uji_sebelumtembus.py luar <harga> [<harga>] | indo <cache> <lama> | bei <harga bei>
import uji_sempitpuncak as U
from uji_sempitpuncak import *
JB = ("B1", "B2", "B3", "P")
def muat3(a):
    s = muat(a)
    if not s: return None
    m, k, T, c, ad, bk, lk, _ = s; v = [q[2] for q in baca(a)[1][:len(T)]]; n = len(T); E = []; Q = deque(); akhir = dict.fromkeys(JB, -99); V = [0.0]*(n+1); s1 = [0.0]*(n+1); s2 = [0.0]*(n+1); lalu = ()
    for i in range(n): r = c[i]/c[i-1]-1 if i else 0; V[i+1] = V[i]+v[i]; s1[i+1] = s1[i]+r; s2[i+1] = s2[i]+r*r
    sd = lambda i, h: max(0, (s2[i+1]-s2[i+1-h])/h-((s1[i+1]-s1[i+1-h])/h)**2)**.5
    for i in range(n):
        while Q and c[Q[-1]] < c[i]: Q.pop()
        Q.append(i)
        while Q[0] <= i-250: Q.popleft()
        g = ()
        if i >= 255 and i-Q[0] >= 10 and c[i] >= .95*c[Q[0]] and v[i] > 0:
            w = c[i-19:i+1]; b = sd(i, 20)
            if max(w)/min(w) <= 1.1 and 0 < b <= .7*sd(i, 120):
                g = ("B1",)
                if (V[i+1]-V[i-19])/20 <= .7*(V[i+1]-V[i-119])/120: g += ("B2",)
                if c[i] >= 1.25*min(c[i-249:i+1]): g += ("B3",)
            else: g = ("P",)
            for q in g:
                if q not in lalu and i-akhir[q] > 20 and ad[i+1]-ad[i-59] >= 45 and bk[i+1] == bk[i-249] and (not lk or lk[i]): akhir[q] = i; E.append((i, q))
        lalu = g
    return m, k, T, c, ad, bk, lk, E
if __name__ == "__main__":
    md, *a = sys.argv[1:]; U.KL = JB
    if md == "luar": A = [(md, os.path.basename(p)[2:-5], x, "") for x in a for p in glob.glob(os.path.join(x, "s_*.json")) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": A = [(md, k, a[0], a[1]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[:-4], a[0], "") for p in glob.glob(os.path.join(a[0], "*.csv"))]
    with Pool(3) as p:
        G = defaultdict(list); [G[s[0]].append(s) for s in p.imap_unordered(muat3, A, 8) if s]; cetak(md, [o for r in p.imap_unordered(bursa, sorted(G.items(), key=lambda z: -len(z[1]))) for o in r])

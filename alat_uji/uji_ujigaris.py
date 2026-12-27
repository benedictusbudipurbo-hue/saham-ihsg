# PROTOKOL_ujigaris.txt. python uji_ujigaris.py luar <harga> [<harga>] | indo <cache> <lama> | bei <harga bei>
import uji_sempitpuncak as U
from uji_sempitpuncak import *
KG = ("R1", "R2", "R3", "J", "P")
def muat4(a):
    s = muat(a)
    if not s: return None
    m, k, T, c, ad, bk, lk, _ = s; v = [q[2] for q in baca(a)[1][:len(T)]]; n = len(T); E = []; Q = deque(); V = [0.0]*(n+1); akhir = dict.fromkeys(KG, -99); pk = -99; tb = None
    for i in range(n): V[i+1] = V[i]+v[i]
    def catat(i, q):
        if i < 255 or v[i] <= 0 or ad[i+1]-ad[i-59] < 45 or bk[i+1] != bk[i-249] or (lk and not lk[i]): return
        if i-akhir[q] > 20: akhir[q] = i; E.append((i, q))
    for i in range(n):
        while Q and Q[0] < i-250: Q.popleft()   # Q = calon tertinggi i-250..i-1
        G = c[Q[0]] if Q else None
        if tb:                                   # [garis, hari tembus, pernah +3%, hari R1, jebol]
            g, h, naik, r1, jb = tb
            if i-h > 20 and not (r1 and i-r1 <= 5): tb = None
            else:
                if i-h <= 20 and not jb and c[i] < .95*g: catat(i, "J"); tb[4] = True
                if naik and not r1 and not tb[4] and i-h <= 20 and .98*g <= c[i] <= 1.01*g:
                    catat(i, "R1"); tb[3] = i
                    if i >= 50 and v[i] < (V[i]-V[i-50])/50: catat(i, "R3")
                elif r1 and r1 > 0:
                    if i-r1 > 5 or c[i] < .98*g: tb[3] = -1
                    elif c[i] > c[i-1]: catat(i, "R2"); tb[3] = -1
                if c[i] >= 1.03*g: tb[2] = True
        if G and i >= 250 and c[i] > G:
            if i-pk > 10: catat(i, "P"); tb = [G, i, c[i] >= 1.03*G, None, False]
            pk = i
        while Q and c[Q[-1]] <= c[i]: Q.pop()
        Q.append(i)
    return m, k, T, c, ad, bk, lk, E
if __name__ == "__main__":
    md, *a = sys.argv[1:]; U.KL = KG
    if md == "luar": A = [(md, os.path.basename(p)[2:-5], x, "") for x in a for p in glob.glob(os.path.join(x, "s_*.json")) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": A = [(md, k, a[0], a[1]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[:-4], a[0], "") for p in glob.glob(os.path.join(a[0], "*.csv"))]
    with Pool(3) as p:
        G = defaultdict(list); [G[s[0]].append(s) for s in p.imap_unordered(muat4, A, 8) if s]; O = [o for r in p.imap_unordered(bursa, sorted(G.items(), key=lambda z: -len(z[1]))) for o in r]
    cetak(md, O)
    if md == "luar": cetak("long", [o for o in O if o[3] in ("CA", "CM", "QA", "SR", "SS", "VN")])

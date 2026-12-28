# PROTOKOL_cangkir.txt. python uji_cangkir.py luar <harga> [<harga>] | indo <cache> <lama> | bei <harga bei>
import uji_sempitpuncak as U
from uji_sempitpuncak import *
KG = ("C1", "C2", "C3", "C4", "P")
def bentuk(c, p, i):
    """kelompok bentuk untuk puncak lama p dan hari tembus i"""
    G = c[p]; L = i-p; r = min(range(p, i), key=c.__getitem__); d = 1-c[r]/G; g = []
    if 35 <= L <= 250 and .12 <= d <= .35 and L/3 <= r-p <= 2*L/3:
        g.append("C1")
        for h in range(max(r, i-25), i-4):
            if c[h] >= .95*G and .88*c[h] <= min(c[h+1:i]) <= .97*c[h] and min(c[h+1:i]) >= (G+c[r])/2: g.append("C2"); break
    if d >= .12 and L <= 30: g.append("C3")
    if d >= .12 and L >= 120: g.append("C4")
    return g+["P"]
def muat5(a):
    s = muat(a)
    if not s: return None
    m, k, T, c, ad, bk, lk, _ = s; n = len(T); v = [ad[i+1] > ad[i] for i in range(n)]; E = []; Q = deque(); akhir = dict.fromkeys(KG, -99); pk = -99
    for i in range(n):
        while Q and Q[0] < i-250: Q.popleft()
        if i >= 250 and c[i] > c[Q[0]]:
            if i-pk > 10 and i >= 255 and v[i] and ad[i+1]-ad[i-59] >= 45 and bk[i+1] == bk[i-249] and not (lk and not lk[i]):
                for q in bentuk(c, Q[0], i):
                    if i-akhir[q] > 20: akhir[q] = i; E.append((i, q))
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
        G = defaultdict(list); [G[s[0]].append(s) for s in p.imap_unordered(muat5, A, 8) if s]; O = [o for r in p.imap_unordered(bursa, sorted(G.items(), key=lambda z: -len(z[1]))) for o in r]
    cetak(md, O)
    if md == "luar": cetak("long", [o for o in O if o[3] in ("CA", "CM", "QA", "SR", "SS", "VN")])

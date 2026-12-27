# PROTOKOL_jebakan.txt. python uji_jebakan.py luar <harga> [<harga>] | indo <cache> <lama> | bei <harga bei>
import uji_sempitpuncak as U
from uji_sempitpuncak import *
JB = ("J1", "J2", "J3", "P")
def muat3(a):
    s = muat(a)
    if not s: return None
    m, k, T, c, ad, bk, lk, _ = s; v = [q[2] for q in baca(a)[1][:len(T)]]; n = len(T); E = []; Q = deque(); V = [0.0]*(n+1); C = [0.0]*(n+1); akhir = dict.fromkeys(JB, -99); jb = None
    for i in range(n): V[i+1] = V[i]+v[i]; C[i+1] = C[i]+c[i]
    def catat(i, g):
        if i < 255 or v[i] <= 0 or ad[i+1]-ad[i-59] < 45 or bk[i+1] != bk[i-249] or (lk and not lk[i]): return
        for q in g:
            if i-akhir[q] > 20: akhir[q] = i; E.append((i, q))
    for i in range(n):
        while Q and Q[0] < i-60: Q.popleft()   # Q = calon terendah i-60..i-1
        if jb:
            D, h = jb
            if c[i] > D:
                g = ["J1"]
                if i >= 50 and v[i] >= 1.5*(V[i]-V[i-50])/50: g.append("J2")
                if i >= 200 and c[i] > (C[i+1]-C[i-199])/200: g.append("J3")
                catat(i, g); jb = None
            elif i-h >= 5: catat(i, ["P"]); jb = None
        elif i >= 60 and c[i] < c[Q[0]] and i-Q[0] >= 10: jb = (c[Q[0]], i)
        while Q and c[Q[-1]] >= c[i]: Q.pop()
        Q.append(i)
    return m, k, T, c, ad, bk, lk, E
if __name__ == "__main__":
    md, *a = sys.argv[1:]; U.KL = JB
    if md == "luar": A = [(md, os.path.basename(p)[2:-5], x, "") for x in a for p in glob.glob(os.path.join(x, "s_*.json")) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": A = [(md, k, a[0], a[1]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[:-4], a[0], "") for p in glob.glob(os.path.join(a[0], "*.csv"))]
    with Pool(3) as p:
        G = defaultdict(list); [G[s[0]].append(s) for s in p.imap_unordered(muat3, A, 8) if s]; cetak(md, [o for r in p.imap_unordered(bursa, sorted(G.items(), key=lambda z: -len(z[1]))) for o in r])

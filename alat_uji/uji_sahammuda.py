# PROTOKOL_sahammuda.txt. python uji_sahammuda.py luar <harga> [<harga>] | indo <cache> <lama> | bei <harga bei>
from datetime import date
import uji_sempitpuncak as U
from uji_sempitpuncak import *
JB = ("M1", "M2", "M3", "P"); o_ = lambda t: date.fromisoformat(t[:10]).toordinal()
def muat4(a):
    s = muat(a)
    if not s: return None
    m, k, T, c, ad, bk, lk, _ = s; v = [q[2] for q in baca(a)[1][:len(T)]]; n = len(T); E = []; V = [0.0]*(n+1); akhir = dict.fromkeys(JB, -99); Q = deque(); mx = 0; pk = 0
    for i in range(n): V[i+1] = V[i]+v[i]
    for i in range(n):
        while Q and c[Q[-1]] < c[i]: Q.pop()
        Q.append(i)
        while Q[0] <= i-750: Q.popleft()
        baru = c[i] > mx*(1+1e-9); g = []
        if i <= 750:
            if baru:
                if i-pk >= 120:
                    g = ["M1"]
                    if i >= 50 and v[i] >= 1.5*(V[i]-V[i-50])/50: g.append("M2")
                    if min(c[pk:i]) <= .7*mx: g.append("M3")
                pk = i
        elif Q[0] == i:
            if i-pk >= 120: g = ["P"]
            pk = i
        mx = max(mx, c[i])
        if not g or i < 255 or v[i] <= 0 or ad[i+1]-ad[i-59] < 45 or bk[i+1] != bk[i-249] or (lk and not lk[i]): continue
        for q in g:
            if i-akhir[q] > 20: akhir[q] = i; E.append((i, q))
    return m, k, T, c, ad, bk, lk, E
if __name__ == "__main__":
    md, *a = sys.argv[1:]; U.KL = JB
    if md == "luar": A = [(md, os.path.basename(p)[2:-5], x, "") for x in a for p in glob.glob(os.path.join(x, "s_*.json")) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": A = [(md, k, a[0], a[1]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[:-4], a[0], "") for p in glob.glob(os.path.join(a[0], "*.csv"))]
    with Pool(3) as p:
        G = defaultdict(list); [G[s[0]].append(s) for s in p.imap_unordered(muat4, A, 8) if s]; L = []
        for m, X in G.items():
            aw = max(min(o_(s[2][0]) for s in X), o_(os.environ.get("AWAL", "1900-01-01"))-120); nb = 0   # AWAL: abaikan riwayat yang mulai sebelum tanggal ini
            for q, s in enumerate(X):
                if o_(s[2][0]) <= aw+120: X[q] = s[:7]+([e for e in s[7] if e[1] == "P"],)
                else: nb += 1
            print(m, "saham", len(X), "baru tercatat", nb, end=" | ")
        print(); O = [o for r in p.imap_unordered(bursa, sorted(G.items(), key=lambda z: -len(z[1]))) for o in r]; cetak(md, O)
        for k in JB:
            u = sorted(100*o[4] for o in O if o[0] == k and o[1] == 20)
            if len(u) > 20: q = max(1, len(u)//20); print(f"tanpa {q} kejadian terbaik ({k}, 20 hari): {f(u[:-q]):+.2f}% dari {f(u):+.2f}%, terbaik {u[-1]:+.0f}%")

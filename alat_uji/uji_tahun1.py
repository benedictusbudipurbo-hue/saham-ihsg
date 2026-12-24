# PROTOKOL_tahun1.txt. python uji_tahun1.py <bedah.json> <cicil.json>
import json, random, statistics as st, sys
from multiprocessing import Pool
f = st.fmean; HZ = (1, 3, 6, 12, 24); SBN = 1.053**(1/12); BS = .0067
def sim(a):
    s, G, N = a; rd = random.Random(3800+10*s+N); o = []
    L = [(t, {x[0]: x[4] for x in sorted(q, key=lambda x: (-x[1], x[0]))[:max(3, len(q)//5)]}) for t, q in G]
    for u in range(len(L)-23):
        for _ in range(20):
            pg = []; v = []
            for t, R in L[u:u+24]:
                br = [k for k in pg if k in R]; c = [k for k in R if k not in br]; br += rd.sample(c, min(N-len(br), len(c))); bi = BS*(len(set(br)-set(pg))/len(br)+(len(set(pg)-set(br))/len(pg) if pg else 0)); v.append((1+f(R[k] for k in br))*(1-bi)-1); pg = br
            o.append((L[u][0], v))
    return N, o
if __name__ == "__main__":
    D = json.load(open(sys.argv[1]))["Y"]; Z = {x[0]: x[5] for o in json.load(open(sys.argv[2])) for x in o}
    kt = f(f(f(x[4] for x in sorted(q, key=lambda x: (-x[1], x[0]))[:max(3, len(q)//5)])-f(x[4] for x in q) for _, q in g) for g in D); pot = kt-.0059; print(f"unggul kotor uji {100*kt:.2f}%/bulan, potongan wajar {100*pot:.2f}%/bulan")
    with Pool(3) as pl: O = {}; [O.setdefault(n, []).extend(o) for n, o in pl.imap_unordered(sim, [(s, D[s], n) for n in (10, 5) for s in range(4)])]
    p = lambda q, x: sorted(q)[int(x*(len(q)-1))]
    for N in (10, 5):
        for vr, pt in (("UJI", 0), ("WAJAR", pot)):
            for aw in ("semua", "tegang"):
                X = [[r-pt for r in v] for t, v in O[N] if aw == "semua" or Z.get(t)]; print(f"== {N} saham, {vr}, awal {aw}: {len(X)} percobaan"); br = []
                for h in HZ:
                    q = []
                    for v in X:
                        k = 1.0
                        for r in v[:h]: k *= 1+r
                        q.append(100*(k-1))
                    br.append(f"{h:2d} bln tengah {st.median(q):+4.0f} [{p(q, .1):+4.0f}..{p(q, .9):+4.0f}] rugi {100*f(x < 0 for x in q):2.0f}% <SBN {100*f(x < 100*(SBN**h-1) for x in q):2.0f}%")
                dd, rb = [], []
                for v in X:
                    k = pk = 1.0; m = 0; b = mb = 0
                    for i, r in enumerate(v):
                        if i < 12: k *= 1+r; pk = max(pk, k); m = min(m, k/pk-1)
                        b = b+1 if r < 0 else 0; mb = max(mb, b)
                    dd.append(100*m); rb.append(mb)
                print("   "+"\n   ".join(br)+f"\n   terdalam dalam 12 bln: tengah {st.median(dd):.0f}%, 10% terburuk {p(dd, .1):.0f}% | bulan rugi beruntun dalam 24 bln: tengah {st.median(rb):.0f}, 10% terburuk {p(rb, .9)} | pernah turun >=20% dalam 12 bln {100*f(x <= -20 for x in dd):.0f}%")

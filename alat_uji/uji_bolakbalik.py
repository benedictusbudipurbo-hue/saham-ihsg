# PROTOKOL_bolakbalik.txt. python uji_bolakbalik.py <BURSA,..> <folder...>
import glob, json, math, os, random, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5/2**.5 if len(d) > 4 and st.stdev(d) else 0
SUS = ((True, .93), (True, .88), (True, .83)) if os.environ.get("DOSIS") == "1" else ((True, .93),) if os.environ.get("DOSIS") else ((False, .93), (True, .93))
def muat(p): return [(q[0], q[1], q[2] or 0) for q in json.load(open(p)) if q[1]]
def ragam(x):
    n = len(x)
    if n < 500: return None
    m = f(x); v = f((a-m)**2 for a in x); C = [0.0]
    for a in x: C.append(C[-1]+a-m)
    return f((C[i+60]-C[i])**2 for i in range(0, n-59, 2))/60/v if v else None
def kejadian(b, I, rel, bt=.93):
    """[(bulan, rasio ragam, hasil - indeks, hasil mutlak)]"""
    c = [q[1]/(I[q[0]] if rel else 1) for q in b]; h = [q[1] for q in b]; n = len(b); O = []; C = [0.0]; V = [0]; J = [0]; x = [math.log(q/p) for p, q in zip(c, c[1:])]
    for i, q in enumerate(b): C.append(C[-1]+c[i]); V.append(V[-1]+(q[2] > 0)); J.append(J[-1]+(i > 0 and not .4 <= h[i]/h[i-1] <= 2.5))
    m = lambda i: (C[i+1]-C[i-59])/60; i = 500
    while i < n-2:
        if c[i] <= bt*m(i) and V[i+1]-V[i-59] >= 45 and b[i+1][2] > 0 and J[i+1] == J[i-499]:
            j = i+1
            while j < n-1 and j-i < 60 and c[j] < m(j): j += 1
            j = min(n-1, j+1)
            if J[j+1] == J[i+1]:
                r = ragam(x[i-500:i])
                if r is not None: O.append((b[i+1][0][:7], r, 100*(h[j]/h[i+1]-I[b[j][0]]/I[b[i+1][0]]), 100*(h[j]/h[i+1]-1), j-i-1))
            i = j
        i += 1
    return O
def bursa(a):
    k, D = a; B = [b for b in map(muat, sorted(p for d in D for p in glob.glob(os.path.join(d, "s_*."+k+".json")))) if len(b) > 600]; return k, hitung(B)
def hitung(B):
    G = defaultdict(list)
    for b in B:
        for p, q in zip(b, b[1:]):
            if q[2] > 0 and p[2] > 0: G[q[0]].append(max(-.15, min(.15, q[1]/p[1]-1)))
    I = {}; v = 1.0
    for t in sorted({q[0] for b in B for q in b}):
        if len(G[t]) >= 5: v *= 1+f(G[t])
        I[t] = v
    return [[e for b in B for e in kejadian(b, I, rel, bt)] for rel, bt in SUS]
def lapor(R):
    for w, nm, sf in [(w, ("V2" if rel else "V1")+f" batas {bt} sifat < {sf}", sf) for w, (rel, bt) in enumerate(SUS) for sf in ((.5, .35, .25) if os.environ.get("DOSIS") else (.5,))]:
        M = {k: [defaultdict(list), defaultdict(list)] for k in R}
        for k, r in R.items():
            for t, s, h, *_ in r[w]:
                if s < sf or s >= .5: M[k][s >= .5][t].append(h)
        def seri(z): return {t: f(f(M[k][z][t]) for k in M if t in M[k][z]) for t in {t for k in M for t in M[k][z]}}
        a, b = seri(0), seri(1); d = {t: f(f(M[k][0][t])-f(M[k][1][t]) for k in M if t in M[k][0] and t in M[k][1]) for t in {t for k in M for t in M[k][0] if t in M[k][1]}}
        print(nm)
        for n, q, g in (("BOLAK", a, lambda k: f(h for v in M[k][0].values() for h in v)), ("LAIN", b, lambda k: f(h for v in M[k][1].values() for h in v)), ("BOLAK - LAIN", d, lambda k: f(h for v in M[k][0].values() for h in v)-f(h for v in M[k][1].values() for h in v))):
            y = [q[t] for t in sorted(q)]; h = len(y)//2; P = {k: g(k) for k in M if M[k][0] and M[k][1]}; print(f"  {n:13s} {f(y):+.2f}% t {tt(y):+.1f} bulan {len(y)} paruh {f(y[:h]):+.2f}/{f(y[h:]):+.2f} | bursa+ {sum(v > 0 for v in P.values())}/{len(P)} "+" ".join(f"{k}{v:+.1f}" for k, v in P.items()))
        e = [h for k in M for v in M[k][0].values() for h in v]; mu = [(x[3], x[4]) for k in R for x in R[k][w] if x[1] < sf]; print(f"  BOLAK hasil MUTLAK {f(x[0] for x in mu):+.2f}% per kejadian, tengah pegang {st.median(x[1] for x in mu):.0f} hari"); print(f"  BOLAK kejadian {len(e)} tengah {st.median(e):+.2f} menang {100*f(h > 0 for h in e):.0f}% tanpa 5% terbaik {f(sorted(e)[:-max(1, len(e)//20)]):+.2f} | LAIN kejadian {sum(len(v) for k in M for v in M[k][1].values())}")
def buat(acak):
    R = random.Random(7); B = []
    for k in range(60):
        x = 0; b = []; y = 0
        for i in range(3000): e = R.gauss(0, .02); y = y+e if acak else .95*y+e; b.append((f"{2005+i//250}-{1+i%250//21:02d}-{1+i%21:02d}", 100*math.exp(y), 1))
        B.append(b)
    return B
if __name__ == "__main__":
    if sys.argv[1] == "periksa":
        for a in (False, True): print("BUATAN", "acak" if a else "kembali ke tengah"); lapor({"X": hitung(buat(a))})
    else:
        with Pool(3) as p: lapor(dict(p.map(bursa, [(k, sys.argv[2:]) for k in sys.argv[1].split(",")], 1)))

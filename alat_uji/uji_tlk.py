# PROTOKOL_tlk.txt. python alat_uji/uji_tlk.py cache/<tgl> -> uji_tlk.json
import bisect, glob, json, math, os, random, statistics as st, sys
from multiprocessing import Pool
AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, AKAR)
import skor_baru as SB
from latihan import fraksi
NM = ("A1 trend saja", "A2 trend+lokasi", "A3 +lilin", "A4 LENGKAP", "B breakout", "C inside bar")
def lilin(b, i, s):
    o, h, l, c = b[i]; R = h-l; B = abs(c-o); f = 4*fraksi(c)
    if R < .5*s or R < f: return False
    at, bw = h-max(o, c), min(o, c)-l; o1, c1 = b[i-1][0], b[i-1][3]
    return (B <= .35*R and bw >= 2*B and bw >= .55*R and at <= .15*R) or B <= .08*R or (c1 < o1 and c > o and o <= c1 and c >= o1 and B > o1-c1 and B >= .5*R)
def satu(p):
    x = [q for q in SB.muat([p]) if q.get("o") and q["l"] > 0 and q["l"] <= min(q["o"], q["c"])*1.0001 and q["h"] >= max(q["o"], q["c"])*.9999]
    x = [q for q in x if q["t"] >= "2014-09-01"]; n = len(x)
    if n < 120: return None
    T = [q["t"] for q in x]; b = [(q["o"], q["h"], q["l"], q["c"]) for q in x]; v = [(q.get("v") or 0)*q["c"] for q in x]; g = [0]+[b[i][3]/b[i-1][3]-1 for i in range(1, n)]
    lay = [False]*n; ev = []; w = []; P, D = [], []; akhir = {}
    a = q2 = 0.0; tunda = []; induk = []
    def tambah(z, i, stop):
        if i-akhir.get(z, -99) < 10 or i+1 >= n: return
        m = b[i+1][0]+fraksi(b[i+1][0]); r = (m-stop)/m
        if .01 <= r <= .15: akhir[z] = i; ev.append((T[i+1], i+1, z, round(r, 5)))
    for i in range(n):
        bisect.insort(w, v[i]); a += g[i]; q2 += g[i]**2
        if i >= 60: w.pop(bisect.bisect_left(w, v[i-60])); a -= g[i-60]; q2 -= g[i-60]**2
        j = i-5
        if j >= 5:
            if b[j][1] == max(z[1] for z in b[j-5:i+1]) and b[j][1] > b[j-1][1]: P.append((j, b[j][1]))
            if b[j][2] == min(z[2] for z in b[j-5:i+1]) and b[j][2] < b[j-1][2]: D.append((j, b[j][2]))
        if i < 61: continue
        lay[i] = w[len(w)//2] >= 1e9 and v[i] > 0 and abs(g[i]) < .35
        s = math.sqrt(max(0, q2/60-(a/60)**2))*b[i][3]; o, h, l, c = b[i]
        for z in list(tunda):                       # menunggu konfirmasi A4: (indeks lilin, tinggi, rendah)
            if c < z[2] or i-z[0] > 3: tunda.remove(z)
            elif c > z[1]:
                tunda.remove(z)
                if lay[i]: tambah(3, i, z[2]-fraksi(z[2]))
        for z in list(induk):
            if i-z[0] > 5 or c < z[2]: induk.remove(z)
            elif c > z[1]:
                induk.remove(z)
                if lay[i]: tambah(5, i, z[2]-fraksi(z[2]))
        if not lay[i] or not s: continue
        stop = l-fraksi(l)
        if len(P) > 1 and len(D) > 1 and P[-2][1] < P[-1][1] and D[-2][1] < D[-1][1] and c > D[-1][1]:
            tambah(0, i, stop)
            H1 = P[-2][1]
            if i > P[-1][0] and h < P[-1][1] and abs(l-H1) <= s and c >= H1-s:
                tambah(1, i, stop)
                if lilin(b, i, s): tambah(2, i, stop); tunda.append((i, h, l))
        t20 = max(z[1] for z in b[i-20:i]); r20 = min(z[2] for z in b[i-20:i]); B = c-o
        if t20-r20 <= 6*s and c > t20 and B >= .6*(h-l) and B >= s: tambah(4, i, stop)
        o1, h1, l1, c1 = b[i-1]
        if c1-o1 >= s and c1-o1 >= .6*(h1-l1) and h <= h1 and l >= l1: induk.append((i-1, h1, l1))
    return os.path.basename(p)[:-10], T, b, lay, ev
def jalan(b, i, r):
    m = b[i][0]+fraksi(b[i][0]); stop, tar = m*(1-r), m*(1+2*r); n = min(len(b), i+60)
    for j in range(i, n):
        o, h, l, c = b[j]
        if j > i and o <= stop: return (o-fraksi(o))/m-1-.004, 0
        if l <= stop: return (stop-fraksi(stop))/m-1-.004, 0
        if h >= tar: return tar/m-1-.004, 1
    return (None, 0) if n < i+60 else (b[n-1][3]/m-1-.004, 2)
if __name__ == "__main__":
    fs = [f for f in glob.glob(os.path.join(sys.argv[1], "*_15th.json")) if "IHSG" not in f]
    with Pool(max(2, os.cpu_count()-1)) as pl: X = {r[0]: r[1:] for r in pl.map(satu, fs, chunksize=12) if r}
    ada = {}
    for k, (T, b, lay, _) in X.items():
        for i in range(len(T)-1):
            if lay[i]: ada.setdefault(T[i+1], []).append((k, i+1))
    acak = random.Random(7); G = {}
    for k in sorted(X):
        T, b, lay, ev = X[k]
        for t, i, z, r in ev:
            if t < "2015": continue
            y, m = jalan(b, i, r)
            if y is None: continue
            q = [w for w in ada[t] if w[0] != k]; c = [jalan(X[a][1], j, r) for a, j in acak.sample(q, min(10, len(q)))]; c = [u for u in c if u[0] is not None]
            if c: G.setdefault((z, "latih" if t < "2019" else "uji"), []).append((t, y, st.fmean(u[0] for u in c), m == 1, st.fmean(u[1] == 1 for u in c), r))
    out = {}
    for (z, ms), v in sorted(G.items()):
        S = {}
        for t, y, c, *_ in v: S.setdefault(t, []).append(y-c)
        d = st.fmean(y-c for _, y, c, *_ in v); se = math.sqrt(sum(sum(x-d for x in q)**2 for q in S.values()))/len(v)
        o = out[NM[z]+"|"+ms] = dict(n=len(v), bersih=st.fmean(x[1] for x in v), acak=st.fmean(x[2] for x in v), target=st.fmean(x[3] for x in v), target_acak=st.fmean(x[4] for x in v), t=d/se, risiko=st.median(x[5] for x in v), rR=st.fmean(x[1]/x[5] for x in v))
        print(f"{NM[z]:18s}{ms:6s} n{o['n']:6d} risiko {100*o['risiko']:.1f}% | bersih {100*o['bersih']:+.2f}% ({o['rR']:+.2f}R) vs acak {100*o['acak']:+.2f}% selisih {100*d:+.2f} t {o['t']:+.1f} | kena target {100*o['target']:.0f}% vs {100*o['target_acak']:.0f}%")
    json.dump(out, open(os.path.join(AKAR, "uji_tlk.json"), "w"), indent=0)

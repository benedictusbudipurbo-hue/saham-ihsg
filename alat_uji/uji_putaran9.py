# PROTOKOL_niche9.txt. python uji_putaran9.py <folder prices BEI> <cache> <AL|LAIN>
import bisect, csv, glob, json, math, os, random, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
MS = lambda t: 0 if t < "2022" else 1 if t < "2024" else 2; NB, LB = 600, .03; VR = ("DASAR", "CEPAT", "PASAR25", "PASAR50", "CEPAT+P25")
def ihsg(cache): return [x for x in json.load(open(os.path.join(cache, "IHSG_15th.json"))) if x.get("c")]
def rentang(H, L, C): return [0.0]+[math.log(max(H[i], C[i-1])/min(L[i], C[i-1]))**2 for i in range(1, len(C))]
def baca(p):
    b = []
    for r in csv.DictReader(open(p, encoding="utf-8")):
        try: b.append((r["date"], *[float(r[q] or 0) for q in ("open", "high", "low", "close", "previous", "volume", "value", "bid", "offer")]))
        except ValueError: pass
    return [x for x in b if x[0] <= "2026-12-21" and x[4] > 0 and x[5] > 0]
def dasar(b):
    K = [1.0]; [K.append(K[-1]*x[4]/x[5]) for x in b[1:]]; n = len(b)
    H = [K[i]*max(b[i][2], b[i][4])/b[i][4] for i in range(n)]; L = [K[i]*(min(b[i][3], b[i][4]) if b[i][3] > 0 else b[i][4])/b[i][4] for i in range(n)]; return K, H, L
def al(a):
    p, MF = a; b = baca(p); n = len(b); Z = {}
    if n < 90: return Z
    K, H, L = dasar(b); s = [0.0]; [s.append(s[-1]+x) for x in rentang(H, L, K)]; md = 0
    for i in range(61, n-1):
        if i % 5 == 1 or not md: md = st.median(x[7] for x in b[i-60:i])
        t = b[i][0]
        if md < 1e9 or not b[i][6]: continue
        a5, a20, a60 = ((s[i+1]-s[i+1-w])/w for w in (5, 20, 60)); d = math.sqrt(.6*a20+.4*a60); c = math.sqrt(.3*a5+.4*a20+.3*a60); m = MF.get(t, 1)
        if d <= 0: continue
        tk = 0 if d < .03 else 1 if d < .045 else 2 if d < .07 else 3; ga = (d, c, d*m**.25, d*m**.5, c*m**.25); g = []
        for w in (1, 5): g += [math.log(max(H[i+1:i+w+1])/K[i]), math.log(K[i]/min(L[i+1:i+w+1]))] if i+w < n else [None]*2
        z = Z.get((t[:7], tk)) or Z.setdefault((t[:7], tk), [[defaultdict(int) for _ in range(20)], [0]*5, 0]); z[2] += 1
        for v in range(5):
            z[1][v] += ga[v]
            for j in range(4):
                if g[j] is not None: z[0][v*4+j][min(NB, max(0, int(g[j]/ga[v]/LB)+1))] += 1
    return Z
def lain(p):
    b = baca(p); n = len(b); G = []; A = []
    if n < 90: return G, A
    K, H, L = dasar(b); tr = rentang(H, L, K); s = [0.0]; [s.append(s[-1]+x) for x in tr]; md = 0; ra = rb = 0
    for i in range(1, n):
        t, o, h, l, c, pr, v, nl, bd, of = b[i]; g = c/pr-1; up = v > 0 and c == h and of == 0 and bd > 0 and g >= .095; dn = v > 0 and c == l and bd == 0 and of > 0 and g <= -.045
        if v: ra = ra+1 if up else 0; rb = rb+1 if dn else 0
        if i < 61: continue
        if i % 5 == 1 or not md: md = st.median(x[7] for x in b[i-60:i])
        if md < 1e9 or not v: continue
        if (up or dn) and i+1 < n and b[i+1][6]:
            y = b[i+1]; y_up = y[4] == y[2] and y[9] == 0 and y[8] > 0 and y[4]/y[5]-1 >= .095; y_dn = y[4] <= (y[3] or y[4]) and y[8] == 0 and y[9] > 0 and y[4]/y[5]-1 <= -.045
            A.append((t, 1 if up else -1, ra if up else rb, y_up if up else y_dn, (y[4] > y[5]) if up else (y[4] < y[5])))
        if o > 0 and l > 0 and l <= o <= h:
            sg = math.sqrt((s[i]-s[i-20])/20)
            if sg > 0: G.append((MS(t), (o/pr-1)/sg, (h/o-1)/sg, (1-l/o)/sg, c > o, c > pr, c < pr))
    return G, A
if __name__ == "__main__":
    fl = glob.glob(os.path.join(sys.argv[1], "*.csv")); ih = ihsg(sys.argv[2]); IC = [x["c"] for x in ih]; T = [x["t"] for x in ih]; IR = rentang([max(x.get("h") or 0, x["c"]) for x in ih], [min(x.get("l") or 9e9, x["c"]) for x in ih], IC); s = [0.0]; [s.append(s[-1]+x) for x in IR]
    if sys.argv[3] == "AL":
        MF = {T[i]: math.sqrt(((s[i+1]-s[i-4])/5)/((s[i+1]-s[i-59])/60)) for i in range(60, len(T))}
        with Pool(2) as pl: R = pl.map(al, [(f, MF) for f in fl], chunksize=12)
        G = {}
        for Z in R:
            for k, z in Z.items():
                y = G.setdefault(k, [[[0]*(NB+1) for _ in range(20)], [0]*5, 0]); y[2] += z[2]
                for v in range(5): y[1][v] += z[1][v]
                for q in range(20):
                    for a, m in z[0][q].items(): y[0][q][a] += m
        B = sorted({k[0] for k in G}); D = {}
        for v in range(5):
            for j in range(4):
                for mi in range(12, len(B)):
                    ok = al_ = 0; lb = []
                    for tk in range(4):
                        if (B[mi], tk) not in G: continue
                        hh = [sum(x) for x in zip(*[G[m, tk][0][v*4+j] for m in B[mi-12:mi] if (m, tk) in G])]; tot = sum(hh)
                        if tot < 300: continue
                        c = q = 0
                        while c+hh[q] < .95*tot: c += hh[q]; q += 1
                        now = G[B[mi], tk]; ok += sum(now[0][v*4+j][:q+1]); al_ += sum(now[0][v*4+j]); lb.append((q*LB*now[1][v]/now[2], now[2]))
                    if al_: D[v, j, B[mi]] = (100*ok/al_, sum(a*b for a, b in lb)/sum(b for _, b in lb))
        for v, nm in enumerate(VR):
            s_ = []
            for a, z in (("2021", "2024"), ("2024", "2027")):
                o = []
                for j, nj in enumerate(("atas1", "bawah1", "atas5", "bawah5")):
                    q = [x for (vv, jj, m), x in D.items() if vv == v and jj == j and a <= m < z]; o.append(f"{nj} simp {st.fmean(abs(x[0]-95) for x in q):.2f} buruk {min(x[0] for x in q):.0f} lebar {100*st.fmean(x[1] for x in q):.1f}")
                s_.append(a+"+: "+" | ".join(o))
            print("AL", nm); [print("    ", x) for x in s_]
        for v, nm in enumerate(VR): print(nm, "bawah5 per tahun", {y: round(st.fmean(x[0] for (vv, jj, m), x in D.items() if vv == v and jj == 3 and m[:4] == y), 1) for y in ("2021", "2022", "2023", "2024", "2025", "2026")})
    else:
        print("AM. IHSG"); hh = [max(x.get("h") or 0, x["c"]) for x in ih]; ll = [min(x.get("l") or 9e9, x["c"]) for x in ih]
        for w in (1, 5, 20):
            Z = []
            for i in range(60, len(T)-w):
                sg = math.sqrt(.6*(s[i+1]-s[i-19])/20+.4*(s[i+1]-s[i-59])/60); Z.append((T[i], math.log(max(hh[i+1:i+w+1])/IC[i])/sg, math.log(IC[i]/min(ll[i+1:i+w+1]))/sg, sg))
            for a, nm in ((1, "atas "), (2, "bawah")):
                E = defaultdict(list); W = []
                for y in range(2016, 2027):
                    q = sorted(z[a] for z in Z if f"{y-5}" <= z[0] < f"{y}"[:4])[:-w or None]; qq = q[int(.95*len(q))]
                    for z in Z:
                        if z[0][:4] == str(y): e = "2016-19" if y < 2020 else "2020-22" if y < 2023 else "2023-26"; E[e].append(z[a] <= qq); E[str(y)].append(z[a] <= qq); W.append(qq*z[3])
                print(f"  {w} hari {nm}", " ".join(f"{k}:{100*st.fmean(v):.0f}" for k, v in sorted(E.items(), key=lambda x: (len(x[0]), x[0]))), f"lebar tengah {100*st.median(W):.1f}%")
        with Pool(1) as pl: R = pl.map(lain, fl, chunksize=20)
        X = [g for r in R for g in r[0]]; print("AN. celah", len(X), "| n | kembali menyentuh tutup kemarin (pembanding) | tutup di sisi celah")
        N0 = [[g for g in X if g[0] == m and abs(g[1]) < .25] for m in range(3)]
        for ar in (1, -1):
            for a, z in ((.25, .5), (.5, 1), (1, 2), (2, 99)):
                o = []
                for m in range(3):
                    q = [g for g in X if g[0] == m and a <= g[1]*ar < z]; j = 3 if ar > 0 else 2
                    if len(q) < 30: o.append(f"n{len(q)}"); continue
                    random.seed(1); r = random.choices(N0[m], k=min(20000, len(q)*2)); d = random.choices(q, k=len(r)); o.append(f"n{len(q)} {100*sum(g[j] >= abs(g[1])-1e-9 for g in q)/len(q):.0f}% ({100*sum(y[j] >= abs(e[1])-1e-9 for y, e in zip(r, d))/len(r):.0f}) sisi {100*sum(g[5] if ar > 0 else g[6] for g in q)/len(q):.0f}%")
                print("  ", "buka naik " if ar > 0 else "buka turun", f"{a}-{z} gejolak", " | ".join(o))
        A = [g for r in R for g in r[1]]; print("AO. lama terkunci: besok terkunci lagi / besok tutup searah")
        for ar, nm in ((1, "ARA"), (-1, "ARB")):
            for d in range(1, 6):
                print("  ", nm, "hari ke", d if d < 5 else "5+", " | ".join(f"n{len(q)} {100*sum(x[3] for x in q)/max(1, len(q)):.0f}% / {100*sum(x[4] for x in q)/max(1, len(q)):.0f}%" for m in range(3) if (q := [x for x in A if x[1] == ar and MS(x[0]) == m and (x[2] == d or d == 5 and x[2] >= 5)]) is not None), "| batas 7% kini", (lambda q: f"n{len(q)} {100*sum(x[3] for x in q)/max(1, len(q)):.0f}% / {100*sum(x[4] for x in q)/max(1, len(q)):.0f}%")([x for x in A if x[1] == ar and x[0] >= "2026-10-19" and (x[2] == d or d == 5 and x[2] >= 5)]))

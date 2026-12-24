# PROTOKOL_portofolio.txt. python uji_portofolio.py <cache> <jkse_lama.json>
import bisect, glob, json, math, os, random, statistics as st, sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
import skor_baru as SB, pasar_tegang as PT
E_ = os.environ.get; BS = float(E_("BIAYA", .003)); GESER = int(E_("GESER", 0)); ISI = int(E_("ISI", 0)); HMIN = float(E_("HMIN", 0)); TMIN = float(E_("TMIN", 0)); BUANG = int(E_("BUANG", 0)); LAMA = E_("LAMA")      # penjatuhan IC
def tegang(c):
    """sama dengan pasar_tegang.rinci tetapi sekali jalan"""
    n = len(c); ps = [0.0, 0.0]; [ps.append(ps[-1]+math.log(c[i]/c[i-1])**2) for i in range(1, n)]; g = [None]*20+[math.sqrt(max(0, ps[i+1]-ps[i-19])/20) for i in range(20, n)]; z = [None]*n; L = []
    for i in range(20, n):
        if i >= 270: z[i] = g[i] >= L[int(.8*len(L))] or c[i]/max(c[i-249:i+1])-1 <= -.15
        bisect.insort(L, g[i])
        if len(L) > 750: L.pop(bisect.bisect_left(L, g[i-750]))
    return z
def satu(a):
    p, T, M = a
    if LAMA: k = os.path.basename(p)[:-5]; b = [{"t": x[0], "o": x[1], "h": x[2] or x[4], "l": x[3] or x[4], "c": x[4], "v": x[5] or 0} for x in json.load(open(p))["b"] if x[4]]
    else: k = os.path.basename(p)[:-10]; b = SB.muat([p])
    n = len(b)
    if n < 300: return None
    c = [x["c"] for x in b]; nl = [(x.get("v") or 0)*x["c"] for x in b]; ix = {x["t"]: i for i, x in enumerate(b)}; F = {}
    for t in M:
        i = ix.get(t)
        if i is None or i < 260: continue
        f = SB.ciri(b, c, nl, i)
        if f and c[i] >= HMIN and (not TMIN or st.median(nl[i-60:i]) >= TMIN): F[t] = (tuple(f), c[i] > sum(c[i-199:i+1])/200)
    if not F: return None
    P = {}; w = None; g = 1.0; lalu = None         # indeks harga tanpa lompatan data rusak
    for t in T:
        i = ix.get(t)
        if i is not None:
            if lalu is not None: r = c[i]/lalu; g *= r if .6 < r < 1.6 else 1
            lalu = c[i]
        P[t] = g if lalu is not None else None
    return k, F, P
def stat(v, T): # v = nilai harian
    pk = v[0]; dd = 0
    for x in v: pk = max(pk, x); dd = min(dd, x/pk-1)
    return v[-1]/v[0]-1, dd
if __name__ == "__main__":
    C, J = sys.argv[1:3]; I = [x for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")]; I = I if not LAMA else [{"t": datetime.fromtimestamp(a_, timezone(timedelta(hours=7))).strftime("%Y-%m-%d"), "c": b_} for r_ in [json.load(open(J))["chart"]["result"][0]] for a_, b_ in zip(r_["timestamp"], r_["indicators"]["quote"][0]["close"]) if b_ and 900000000 < a_ < 1325000000]; T = [x["t"] for x in I]; ci = [x["c"] for x in I]; ih = dict(zip(T, ci)); zt = tegang(ci); tg = {T[i]: zt[i] for i in range(270, len(T))}; assert all(zt[i] == PT.rinci(ci, i)[0] for i in range(800, len(T), 41))
    if E_("MASUK"): mw = int(E_("MASUK")); tg = {T[i]: zt[i] and not ci[i] > sum(ci[i-mw+1:i+1])/mw for i in range(270, len(T))}      # JD: masuk lagi lebih awal
    M = [i for i in range(270, len(T)-2) if T[i-GESER][:7] != T[i-GESER-1][:7]]; w = list(json.load(open(os.path.join(A, "..", "bobot_biasa.json")))["20"].values())
    with Pool(3) as pl: R = [x for x in pl.imap_unordered(satu, [(p, T, [T[i] for i in M]) for p in sorted(glob.glob(os.path.join(LAMA or C, "*.json" if LAMA else "*_15th.json"))) if "IHSG" not in p], chunksize=15) if x]
    R.sort(); PR = {k: P for k, _, P in R}; L = {}
    for i in M:
        t = T[i]; q = [(k, F[t]) for k, F, _ in R if t in F]
        if len(q) < (25 if LAMA else 50): continue
        rk = list(zip(*[SB.rank([f[0][j] for _, f in q]) for j in range(len(w))])); s = [sum(a*b for a, b in zip(w, r)) for r in rk]; o = sorted(range(len(q)), key=lambda z: -s[z]); L[i] = ([k for k, _ in q], [q[z][0] for z in o[:ISI or len(q)//5]], {k for k, f in q if f[1]})
    m = [i for i in M if i in L]; print("bulan", len(m), T[m[0]], T[m[-1]], "saham per bulan", len(L[m[0]][0]), "..", len(L[m[-1]][0]), "| bulan tegang", sum(tg[T[i]] for i in m))
    def jalan(pilih, harian=False):
        """nilai harian; pilih(i) -> (daftar, porsi) ; [] = tunai"""
        V = [1.0]; H = [m[0]+1]; pos = {}; tunai = 1.0; mi = set(m); keluar = False
        for d in range(m[0]+1, len(T)):
            t = T[d]; nil = {k: u*(PR[k][t]/PR[k][T[d-1]]) for k, u in pos.items()} if pos else {}; pos = nil; tot = tunai+sum(pos.values())
            if d-1 in mi:
                q, por = pilih(d-1); q = [k for k in q if PR[k][t]]; tuju = {k: tot*por/len(q) for k in q} if q else {}; put = sum(abs(tuju.get(k, 0)-pos.get(k, 0)) for k in set(tuju) | set(pos)); bi = put*BS; tot -= bi; tuju = {k: u*(1-bi/(tot+bi)) for k, u in tuju.items()}; pos = tuju; tunai = tot-sum(pos.values())
            elif harian and pos and tg[T[d-1]]: tunai = tot-sum(pos.values())+sum(pos.values())*(1-BS); pos = {}
            V.append(tunai+sum(pos.values())); H.append(d)
        return V[1:]
    if BUANG:      # penyumbang terbesar P4 di masa uji
        sb = defaultdict(float)
        for a_, b_ in zip(m, m[1:]):
            if T[a_] >= "2019" and not tg[T[a_]]:
                for k in L[a_][1]:
                    if PR[k][T[a_+1]]: sb[k] += (PR[k][T[b_+1]]/PR[k][T[a_+1]]-1)/len(L[a_][1])
        bg = sorted(sb, key=lambda k: -sb[k])[:BUANG]; print("dibuang", [(k, f"{100*sb[k]:+.0f}") for k in bg]); L = {i: ([k for k in x[0] if k not in bg], [k for k in x[1] if k not in bg], x[2]) for i, x in L.items()}
    D = [T[d] for d in range(m[0]+1, len(T))]; bs = lambda i: not tg[T[i]]; iv = [ih[t] for t in D]
    def ihsg_t():
        x = 1.0; o = []; dalam = False; mi = set(m)
        for d in range(m[0]+1, len(T)):
            if dalam: x *= ci[d]/ci[d-1]
            if d-1 in mi:
                z = bs(d-1); x *= 1-BS if z != dalam else 1; dalam = z
            o.append(x)
        return o
    N = {"IHSG dipegang": iv, "IHSG bila tidak tegang": ihsg_t(), "P1 semua likuid": jalan(lambda i: (L[i][0], 1)), "P2 skor selalu": jalan(lambda i: (L[i][1], 1)), "P3 semua, tidak tegang": jalan(lambda i: (L[i][0] if bs(i) else [], 1)), "P4 skor, tidak tegang": jalan(lambda i: (L[i][1] if bs(i) else [], 1)),
         "P5 P4 + MA200": jalan(lambda i: ((q := [k for k in L[i][1] if k in L[i][2]]) if bs(i) else [], len([k for k in L[i][1] if k in L[i][2]])/len(L[i][1]))), "P4 periksa harian": jalan(lambda i: (L[i][1] if bs(i) else [], 1), True), "P5 periksa harian": jalan(lambda i: ([k for k in L[i][1] if k in L[i][2]] if bs(i) else [], len([k for k in L[i][1] if k in L[i][2]])/len(L[i][1])), True)}
    if E_("JE"):      # pembanding adil: bulan tegang dimasuki acak
        sj = lambda v: v[bisect.bisect_left(D, "2012" if LAMA else "2027")-1]/v[max(0, bisect.bisect_left(D, "2003" if LAMA else "2019")-1)]-1; AW = "2003" if LAMA else "2019"; mt = [i for i in m if zt[i] and T[i] >= AW]; rj = random.Random(9); dsr = sj(jalan(lambda i: (L[i][1] if not zt[i] else [], 1)))
        for w_ in (50, 100):
            ya = {i for i in m if zt[i] and ci[i] > sum(ci[i-w_+1:i+1])/w_}; ny = len(ya & set(mt)); hs = sj(jalan(lambda i: (L[i][1] if not zt[i] or i in ya else [], 1))); ac = []
            for _ in range(100): pk_ = set(rj.sample(mt, ny)); ac.append(sj(jalan(lambda i: (L[i][1] if not zt[i] or i in pk_ else [], 1))))
            ac.sort(); print(f"JE {'2003-11' if LAMA else '2019-26'} geser {GESER} MA{w_}: tunai {100*dsr:+.0f} masuk awal {100*hs:+.0f} | acak tengah {100*st.median(ac):+.0f} 90% di bawah {100*ac[89]:+.0f} | mengalahkan {sum(x < hs for x in ac)}% | bulan tegang {len(mt)} dimasuki {ny}")
        sys.exit()
    MA = (("belajar 2012-18", "2012", "2019"), ("2019-21", "2019", "2022"), ("2022-23", "2022", "2024"), ("2024-26", "2024", "2027"), ("UJI 2019-26", "2019", "2027")); ir = {lb: [max(0, bisect.bisect_left(D, a)-1), bisect.bisect_left(D, z)] for lb, a, z in MA}
    if LAMA: MA = (("2003-07", "2003", "2008"), ("2008-11", "2008", "2012"), ("UJI 2003-11", "2003", "2012")); ir = {lb: [max(0, bisect.bisect_left(D, a)-1), bisect.bisect_left(D, z)] for lb, a, z in MA}
    UJ = MA[-1][0]
    def masa(v): return {lb: stat(v[a:z], None) for lb, (a, z) in ir.items()}
    for nm, v in N.items(): r = masa(v); th = (1+r[UJ][0])**(1/((ir[UJ][1]-ir[UJ][0])/245))-1; print(f"{nm:24s}", " | ".join(f"{lb} {100*x:+.0f}% (dd {100*y:.0f})" for lb, (x, y) in r.items()), f"| setahun {100*th:+.1f}%")
    bl = [z for z in range(1, len(D)) if D[z][:7] != D[z-1][:7] and D[z] >= MA[-1][1]]; rb = lambda v: [math.log(v[b]/v[a]) for a, b in zip(bl, bl[1:])]
    for x, y in (("P4 skor, tidak tegang", "P3 semua, tidak tegang"), ("P5 P4 + MA200", "P3 semua, tidak tegang"), ("P4 skor, tidak tegang", "IHSG dipegang"), ("P2 skor selalu", "P1 semua likuid"), ("P5 P4 + MA200", "IHSG dipegang")):
        d = [p-q for p, q in zip(rb(N[x]), rb(N[y]))]; e = [z for z in d if abs(z) > 1e-12]; print(f"  t bulanan {x} vs {y}: {st.fmean(d)/st.stdev(d)*len(d)**.5:+.1f} (rata {100*st.fmean(d):+.2f}%/bulan; bulan berbeda {len(e)}, menang {100*sum(z > 0 for z in e)/len(e):.0f}%)")
    rd = random.Random(5); ac = [masa(jalan(lambda i: (rd.sample(L[i][0], len(L[i][1])) if bs(i) else [], 1))) for _ in range(int(sys.argv[3]) if len(sys.argv) > 3 else 60)]
    for lb, *_ in (MA if LAMA else MA[1:]): s = sorted(x[lb][0] for x in ac); r4, r5 = masa(N["P4 skor, tidak tegang"])[lb][0], masa(N["P5 P4 + MA200"])[lb][0]; print(f"  ACAK {lb}: tengah {100*st.median(s):+.0f}% 95% di bawah {100*s[int(.95*len(s))]:+.0f}% | P4 mengalahkan {100*sum(x < r4 for x in s)/len(s):.0f}%, P5 {100*sum(x < r5 for x in s)/len(s):.0f}%")
    print("per tahun", {y: "/".join(f"{100*(v[max(z)]/v[max(0, min(z)-1)]-1):+.0f}" for v in (N["IHSG dipegang"], N["P1 semua likuid"], N["P3 semua, tidak tegang"], N["P4 skor, tidak tegang"], N["P5 P4 + MA200"])) for y in sorted({t[:4] for t in D}) if (z := [j for j, t in enumerate(D) if t[:4] == y])}, "(IHSG/P1/P3/P4/P5)")
    print("putaran per bulan (saham baru)", f"{100*st.fmean(len(set(L[b_][1])-set(L[a_][1]))/len(L[b_][1]) for a_, b_ in zip(m, m[1:])):.0f}%")
    if LAMA or E_("PENDEK"): sys.exit()
    # IB
    W7 = timezone(timedelta(hours=7)); r = json.load(open(J))["chart"]["result"][0]; q = [(datetime.fromtimestamp(t, W7).strftime("%Y-%m-%d"), x) for t, x in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if x]; Tl = [x[0] for x in q]; c = [x[1] for x in q]; n = len(c); z = tegang(c)
    print("IB hari tegang", f"{100*sum(bool(x) for x in z[270:])/(n-270):.0f}%"); ev = []; run = 0; lama = []
    for i in range(270, n):
        if z[i]: run += 1
        else:
            if run >= 20: ev.append((i, run))
            if run: lama.append(run)
            run = 0
    print("  masa tegang >=20 hari:", len(ev), "lama tengah", st.median(r for _, r in ev), "terlama", sorted(ev, key=lambda x: -x[1])[:4] and [(Tl[i], r) for i, r in sorted(ev, key=lambda x: -x[1])[:5]], "| sekarang sudah", run)
    for lb, a, b in (("1990-2007", "1990", "2008"), ("2008-2026", "2008", "2027")):
        for h in (20, 60, 250):
            f = lambda S_: f"n{len(S_)} naik {100*sum(x > 0 for x in S_)/len(S_):.0f}% tengah {100*st.median(S_):+.1f} buruk10 {100*sorted(S_)[len(S_)//10]:.0f}" if S_ else "-"; H = [i for i in range(270, n-h) if a <= Tl[i] < b]
            print(f"  {lb} {h:3d}h | sesudah tegang selesai", f([c[i+h]/c[i]-1 for i, _ in ev if i+h < n and a <= Tl[i] < b]), "| semua hari", f([c[i+h]/c[i]-1 for i in H]), "| saat tegang", f([c[i+h]/c[i]-1 for i in H if z[i]]), "| saat biasa", f([c[i+h]/c[i]-1 for i in H if not z[i]]))

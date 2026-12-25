# PROTOKOL_wajar3.txt. python uji_wajar3.py <k3_luar.json> <k3_indo.json> <jkse_lama.json> <cache/tgl>
import bisect, json, os, random, statistics as st, sys, time
from collections import defaultdict
f = st.fmean; BI, DP = .0134, .0035
def taksir(E):
    s = [e[2][0][2] for e in E]; m = f(s); Q = defaultdict(float)
    for e, x in zip(E, s): Q[e[0][:4]+str((int(e[0][5:7])-1)//3)] += x-m
    k = len(Q); return m, (sum(x*x for x in Q.values())*k/(k-1))**.5/len(s)
def jalan(E, T, sd, g, pot=5):
    """E: (hari beli, hasil kotor) -> nilai akhir, terpakai, jumlah dibeli, nilai per tahun"""
    rd = random.Random(sd); D = defaultdict(list); [D[i].append(h) for i, h in E]; kas = 1.0; P = []; pk = n = 0; Y = {}; bh = DP/21
    for i in range(E[0][0], len(T)):
        kas *= 1+bh
        for x in [x for x in P if x[0] == i]: kas += x[1]*(1+x[2])*(1-BI/2); P.remove(x)
        if i in D:
            c = D[i][:]; rd.shuffle(c)
            for h in c[:pot-len(P)]:
                u = min(kas, (kas+sum(x[1] for x in P))/pot); kas -= u; P.append((i+20, u*(1-BI/2), h+g)); n += 1
        pk += len(P)/pot; Y[T[i][:4]] = kas+sum(x[1] for x in P)
    return kas+sum(x[1] for x in P), pk/(len(T)-E[0][0]), n, Y
if __name__ == "__main__":
    H = json.load(open(sys.argv[1])); Y = json.load(open(sys.argv[2]))["Y"]; R = {"Indonesia": taksir(Y), **{k: taksir(v) for k, v in H.items()}}
    for k, (m, s) in R.items(): print(f"{k:20s} {100*m:+.2f}% +- {100*s:.2f}")
    w = {k: 1/s**2 for k, (m, s) in R.items()}; W = sum(w.values()); mu = sum(w[k]*R[k][0] for k in R)/W; q = sum(w[k]*(R[k][0]-mu)**2 for k in R); t2 = max(0, (q-(len(R)-1))/(W-sum(x*x for x in w.values())/W)); v = {k: 1/(R[k][1]**2+t2) for k in R}; V = sum(v.values()); mu = sum(v[k]*R[k][0] for k in R)/V; sm = V**-.5
    m, s = R["Indonesia"]; b = t2/(t2+s*s); wj = b*m+(1-b)*mu; se = (b*s*s+((1-b)*sm)**2)**.5; print(f"gabungan {100*mu:+.2f}% +- {100*sm:.2f}, beda antar bursa {100*t2**.5:.2f}, bobot Indonesia {b:.2f}")
    print(f"harapan wajar kotor {100*wj:+.2f}% +- {100*se:.2f} | bersih {100*(wj-BI):+.2f}% (90%: {100*(wj-BI-1.645*se):+.2f} s.d. {100*(wj-BI+1.645*se):+.2f}) | uji bersih {100*(m-BI):+.2f}%")
    a = json.load(open(sys.argv[3]))["chart"]["result"][0]; I = {time.strftime("%Y-%m-%d", time.gmtime(t+25200)): c for t, c in zip(a["timestamp"], a["indicators"]["quote"][0]["close"]) if c}; I.update((x["t"], x["c"]) for x in json.load(open(os.path.join(sys.argv[4], "IHSG_15th.json")))); T = sorted(t for t in I if "2004" <= t < "2026")
    ev = [(bisect.bisect_right(T, e[0]), e[2][0][1], e[2][0][1]-e[2][0][2]) for e in Y]; ev = [x for x in ev if x[0]+20 < len(T)]; A = [(i, h) for i, h, _ in ev]; B = [(i, x) for i, _, x in ev]; th = (len(T)-A[0][0])/245; pa = lambda x: 100*(x**(1/th)-1)
    for nm, E, gs in (("uji", A, 0), ("harapan wajar", A, wj-m), ("saham biasa, tanggal sama", B, 0)):
        for lo, C, k in (("semua", T, 200),): X = [jalan(E, C, i, gs) for i in range(k)]; q = sorted(x[0] for x in X); print(f"{nm:26s} tengah {pa(st.median(q)):+.1f}%/th (5-95%: {pa(q[10]):+.1f} s.d. {pa(q[-11]):+.1f}) | uang terpakai {100*f(x[1] for x in X):.0f}% | dibeli {f(x[2] for x in X):.0f} dari {len(E)}")
        if nm != "uji": continue
        for a, b in (("2004", "2010"), ("2011", "2015"), ("2016", "2020"), ("2021", "2025")): print("  ", a, "s.d. akhir", b, f"{100*(st.median((x[3][b]/(x[3][str(int(a)-1)] if str(int(a)-1) in x[3] else 1)) for x in X)-1):+.0f}%", "IHSG", f"{100*([I[t] for t in T if t[:4] <= b][-1]/([I[t] for t in T if t[:4] < a] or [I[T[A[0][0]]]])[-1]-1):+.0f}%")
    print(f"deposito {pa((1+DP/21)**(len(T)-A[0][0])):+.1f}%/th | IHSG {pa(I[T[-1]]/I[T[A[0][0]]]):+.1f}%/th | {T[A[0][0]]} s.d. {T[-1]}")

# PROTOKOL_siklusgelombang.txt bagian 2. python uji_trenihsg.py <jkse_rapi.json> <folder indeks>
import glob, json, math, os, random, statistics as st, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_siklusgelombang import ukur, f
def baca(p):
    d = json.load(open(p)); d = d if isinstance(d, list) else list(d.values())[0]; X = [(x[0], x[1]) if isinstance(x, list) else (x["t"], x["c"]) for x in d]; return [(str(t)[:10], c) for t, c in X if c]
def vr(r, h):
    p = [0.0]; m = f(r); [p.append(p[-1]+x) for x in r]; return f((p[i+h]-p[i]-h*m)**2 for i in range(len(p)-h))/(h*f((x-m)**2 for x in r))
def aturan(X, a, b, n=60):
    s = [i for i, x in enumerate(X) if a <= x[0] < b and i > n+1]; k = d = 1.0; pk = pd = 1.0; jk = jd = 0; ps = 0; g = 0
    for i in s:
        r = X[i][1]/X[i-1][1]; q = X[i-1][1] > X[i-1-n][1]; z = (r if q else 1.04**(1/245))*(1-.0015*0-(.003 if q != ps else 0)); g += q != ps; ps = q
        k *= z; d *= r; pk = max(pk, k); pd = max(pd, d); jk = min(jk, k/pk-1); jd = min(jd, d/pd-1)
    t = len(s)/245; return 100*(k**(1/t)-1), 100*(d**(1/t)-1), 100*jk, 100*jd, g/t
if __name__ == "__main__":
    X = baca(sys.argv[1]); r = [math.log(b[1]/a[1]) for a, b in zip(X, X[1:])]; R = random.Random(5); B = [r[i:i+60] for i in range(0, len(r), 60)]
    for th in (.06, .10, .20):
        A = ukur(r, th)["E1"]; T = []
        for _ in range(300): R.shuffle(B); u = ukur([x for b in B for x in b], th); T.append(u["E1"] or 0)
        print(f"(a) ambang {th:.0%}: lima gelombang asli {100*A:.1f}% tiruan yang trennya utuh {100*f(T):.1f}% persentil {100*sum(z < A for z in T)/len(T):.0f}")
    M = (("1990", "2004"), ("2004", "2012"), ("2012", "2019"), ("2019", "2027"))
    for a, b in M+(("2004", "2027"),):
        w = [x for x, q in zip(r, X[1:]) if a <= q[0] < b]; T = sorted(vr([f(w)+(x-f(w))*R.choice((1, -1)) for x in w], 60) for _ in range(100)); v = vr(w, 60); z = aturan(X, a, b)
        print(f"(b,c) IHSG {a}-{int(b)-1}: T60 {v:.2f} (tiruan tengah {T[50]:.2f}, persentil {sum(t < v for t in T)}) | ikut tren {z[0]:+.1f}%/th lawan pegang {z[1]:+.1f} | terdalam {z[2]:.0f} lawan {z[3]:.0f} | ganti {z[4]:.1f}/th")
    H = []
    for p in sorted(glob.glob(os.path.join(sys.argv[2], "*.json"))):
        if "JKSE" in p.upper(): continue
        try: Y = baca(p)
        except Exception: continue
        w = [math.log(b[1]/a[1]) for a, b in zip(Y, Y[1:]) if b[0] >= "2004"]
        if len(w) < 2500: continue
        H.append((os.path.basename(p)[:-5], vr(w, 60), *aturan(Y, "2004", "2027")))
    print("luar sejak 2004:", len(H), "indeks | T60 rata", round(f(x[1] for x in H), 2), "| ikut tren lebih baik", sum(x[2] > x[3] for x in H), "| lebih dangkal", sum(x[4] > x[5] for x in H), "| beda rata", round(f(x[2]-x[3] for x in H), 2)); print(" ".join(f"{x[0]}:{x[1]:.2f}/{x[2]-x[3]:+.1f}" for x in H))

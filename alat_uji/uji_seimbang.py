# PROTOKOL_seimbang.txt. python uji_seimbang.py <jkse_rapi.json> <folder indeks> [ihsg]   (env KAS=0.04 BIAYA=0.003 PORSI=0.5)
import glob, os, statistics as st, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_trenihsg import baca
f = st.fmean; KAS = float(os.environ.get("KAS", .04)); BI = float(os.environ.get("BIAYA", .003)); PO = float(os.environ.get("PORSI", .5)); N = 120
NM = ["S0 dibiarkan", "S1 tiap bulan", "S2 setahun sekali", "S3 melenceng 10 poin", "S4 hanya menambah"]
def bulanan(X):
    d = {}
    for t, c in X: d[t[:7]] = c
    return sorted(d.items())
def jalan(c, cara):
    s, k = PO, 1-PO; puncak = 1; dd = 0; g = (1+KAS)**(1/12); ex = 0
    for i in range(1, len(c)):
        s *= c[i]/c[i-1]; k *= g; v = s+k; p = s/v; ex += p
        if i < len(c)-1 and (cara == 1 or cara == 2 and i % 12 == 0 or cara == 3 and abs(p-PO) >= .1 or cara == 4 and p <= PO-.1):
            b = abs(PO*v-s); v -= b*BI; s = PO*v; k = v-s
        puncak = max(puncak, v); dd = min(dd, v/puncak-1)
    return 100*((s+k)**(12/(len(c)-1))-1), 100*dd, 100*ex/(len(c)-1)
def olah(X):
    B = bulanan(X); c = [x[1] for x in B]; return [(B[i][0], [jalan(c[i:i+N+1], q) for q in range(5)]) for i in range(0, len(c)-N, 3)]
def cetak(nm, A):
    print(nm, len(A), "indeks,", sum(len(v) for v in A.values()), "masa 10 tahun")
    for q in range(5):
        h = [[r[1][q] for r in v] for v in A.values()]; e = [f(r[1][q][0]-r[1][1][0] for r in v) for v in A.values()]; z = [f(r[1][q][0]-r[1][0][0] for r in v) for v in A.values()]
        P = [[f(x) for v in A.values() for x in [[r[1][q][0]-r[1][1][0] for r in v if (r[0] < "2008") == a]] if x] for a in (True, False)]
        print(f"  {NM[q]:22s} hasil {f(f(x[0] for x in v) for v in h):5.2f}%/th terdalam {f(f(x[1] for x in v) for v in h):6.1f} porsi {f(f(x[2] for x in v) for v in h):3.0f} | lawan S1 {f(e):+.2f} indeks+ {sum(x > 0 for x in e)}/{len(e)} mulai <2008 {f(P[0]) if P[0] else 0:+.2f} >=2008 {f(P[1]) if P[1] else 0:+.2f} | lawan S0 {f(z):+.2f} indeks+ {sum(x > 0 for x in z)}/{len(z)}")
A = {}
for p in sorted(glob.glob(os.path.join(sys.argv[2], "*.json"))):
    Y = baca(p)
    if "J203" in p or len(Y) < 3000 or any(not .7 < b[1]/a[1] < 1.4 for a, b in zip(Y, Y[1:])): continue
    R = olah(Y)
    if len(R) >= 8: A[os.path.basename(p)[:-5]] = R
cetak("LUAR", A)
if "ihsg" in sys.argv: cetak("IHSG", {"IHSG": olah(baca(sys.argv[1]))})

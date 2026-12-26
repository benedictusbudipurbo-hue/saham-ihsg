# lanjutan PROTOKOL_hari.txt (keterangan): gerak nyata hari pertama. python uji_hari_nyata.py <jkse_rapi.json>
import json, sys
from uji_hari import *
R = baca(json.load(open(sys.argv[1]))); M = minggu(R)
def baris(nm, v): v and print(f"{nm:34s} n {len(v):4d} rata {100*f(v):+.2f}% tengah {100*st.median(v):+.2f} t {tt(v):+.1f} naik {100*sum(x > 0 for x in v)/len(v):.0f}%")
for a, b in (("1990", "2001"), ("2002", "2013"), ("2014", "2026"), ("2020", "2026")):
    D = [(w, l) for l, w in zip(M, M[1:]) if a <= w[0][0][:4] <= b and l]; print(a, b)
    baris("Jumat turun -> Senin", [w[0][1] for w, l in D if l[-1][1] < 0]); baris("Jumat turun >=1% -> Senin", [w[0][1] for w, l in D if l[-1][1] <= -.01]); baris("Jumat naik -> Senin", [w[0][1] for w, l in D if l[-1][1] > 0])
    baris("minggu lalu <=-3% -> Senin", [w[0][1] for w, l in D if sum(x for _, x in l) <= -.03]); baris("hari lain sesudah hari turun", [y[1] for w, _ in D for x, y in zip(w, w[1:]) if x[1] < 0]); baris("hari lain sesudah hari naik", [y[1] for w, _ in D for x, y in zip(w, w[1:]) if x[1] > 0])
Y = defaultdict(list); [Y[w[0][0][:4]].append(w[0][1]) for l, w in zip(M, M[1:]) if l and l[-1][1] < 0]
print("tahun Senin negatif sesudah Jumat turun:", sum(f(v) < 0 for v in Y.values()), "dari", len(Y), "| sejak 2014", " ".join(f"{y[2:]}:{100*f(v):+.2f}" for y, v in sorted(Y.items()) if y >= "2014"))

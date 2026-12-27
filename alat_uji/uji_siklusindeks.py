# IHSG sendiri lawan 1000 tiruan (PROTOKOL_siklusgelombang.txt). python uji_siklusindeks.py <jkse_rapi.json>
import json, math, os, random, statistics as st, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_siklusgelombang import ukur, f
c = [x[1] for x in json.load(open(sys.argv[1])) if x[1]]; r = [math.log(y/x) for x, y in zip(c, c[1:])]; mu = f(r); R = random.Random(7)
for nm, th in (("ambang 6%", .06), ("ambang 10%", .10), ("ambang 20%", .20)):
    A = ukur(r, th); T = [ukur([mu+(x-mu)*R.choice((1, -1)) for x in r], th) for _ in range(300)]; T = [x for x in T if x]
    print(nm, "hari", len(c), "|", " ".join(f"{k} {A[k]:.3f} (tiruan {f(v):.3f}, persentil {100*sum(z < A[k] for z in v)/len(v):.0f})" for k in A for v in [[t[k] for t in T if t[k] is not None]] if A[k] is not None and v))

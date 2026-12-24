# Kekokohan AA: tanggal digeser (plasebo), per kelompok, tanpa satu per satu. python uji_ipo_anak_kokoh.py cache/<tgl>
import io, contextlib, random, runpy, statistics as st, sys, os, bisect
with contextlib.redirect_stdout(io.StringIO()): m = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "uji_ipo_anak.py"))
R, T, I, seri = m["R"], m["T"], m["I"], m["seri"]; SR = {}; J = ((-60, -21), (-20, -1), (0, 0), (1, 5), (1, 20), (1, 60))
for r, *_ in R: SR.setdefault(r["induk"], seri(r["induk"])[1])
def g(k, i, a, b):
    s = SR[k]; u, v = i+a-1, i+b
    return s[v]/s[u]-I[v]/I[u] if u >= 0 and v < len(T) and s[u] and s[v] else None
E = [(r["induk"], r["anak"], bisect.bisect_left(T, d)) for r, d, *_ in R]; f = lambda x: f"{100*sum(q > 0 for q in x)/len(x):.0f}% naik, tengah {100*st.median(x):+.1f}% (n {len(x)})"
for a, b in J:
    x = [q for q in (g(k, i, a, b) for k, _, i in E) if q is not None]; ab = [SR[k][i+b]/SR[k][i+a-1]-1 for k, _, i in E if i+b < len(T) and SR[k][i+a-1] and SR[k][i+b]]; P = []
    for z in range(400):
        random.seed(z); y = [q for q in (g(k, random.randrange(130, len(T)-61), a, b) for k, _, i in E) if q is not None]; P.append(sum(q > 0 for q in y)/len(y))
    o = sum(q > 0 for q in x)/len(x); p = sum(q >= o for q in P)/400 if o > .5 else sum(q <= o for q in P)/400
    print(f"{a:+d}..{b:+d}: lawan IHSG {f(x)} | tanpa IHSG {f(ab)} | tanggal acak seekstrem ini {100*p:.1f}% (acak rata {100*st.fmean(P):.0f}% naik)")
    print("      ", " ; ".join(f"{n}: {f([q for q in (g(k, i, a, b) for k, c, i in E if w(k, c, i)) if q is not None])}" for n, w in (("s.d.2019", lambda k, c, i: T[i] < "2020"), ("2020-23", lambda k, c, i: "2020" <= T[i] < "2024"), ("2024+", lambda k, c, i: T[i] >= "2024"), ("BUMN", lambda k, c, i: k in "WIKA PTPP ADHI TLKM"), ("bukan BUMN", lambda k, c, i: k not in "WIKA PTPP ADHI TLKM"))))
i5 = {k: 0 for k, *_ in E}
u = {}; [u.setdefault(k, []).append(g(k, i, 1, 5)) for k, _, i in E]; print("satu suara per induk, +5 hari:", f([st.fmean([q for q in v if q is not None]) for v in u.values() if any(q is not None for q in v)]))

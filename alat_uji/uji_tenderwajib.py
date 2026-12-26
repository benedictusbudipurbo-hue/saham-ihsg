# PROTOKOL_tenderwajib.txt. python uji_tenderwajib.py <harga bei> <cache/tgl>
import csv, json, os, sys, statistics as st, glob
from bisect import bisect_left, bisect_right
P, C = sys.argv[1:3]; f = st.fmean; tt = lambda s: f(s)/st.stdev(s)*len(s)**.5
ix = json.load(open(os.path.join(C, "IHSG_15th.json"))); ix = sorted((q.get("t") or q.get("tgl") or q.get("date"), q.get("c") or q.get("close")) for q in ix); IT = [q[0] for q in ix]
I = lambda t: ix[bisect_right(IT, t)-1][1]
A, B, K = [], {20: [], 60: []}, []
for e in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), os.environ.get("BERKAS", "tender_wajib.csv")))):
    k, h, a, z = e["kode"], float(e["harga"]), e["awal"], e["akhir"]; fl = os.path.join(P, k+".csv")
    if not os.path.exists(fl): print(k, "tidak ada"); continue
    R = []; g = 1; pc = None
    for r in csv.DictReader(open(fl)):
        c, pv = float(r["close"] or 0), float(r["previous"] or 0)
        if not c: continue
        if pc and pv and abs(pv/pc-1) > .001: g *= pc/pv
        pc = c; R.append((r["date"], c, g, float(r["value"] or 0), float(r["offer"] or 0)))
    T = [x[0] for x in R]; i, j = bisect_left(T, a), bisect_right(T, z)-1
    if i >= len(T) or j-i < 5: print(k, "data kurang"); continue
    if R[i-1][0] < a[:8]+"00" and False: pass
    laba = None; ter = -9; hr = 0
    for q in range(i, j-4):
        d, c, _, v, of = R[q]
        if of and v > 0:
            u = h*.996/(of*1.0015)-1; ter = max(ter, u)
            if u >= .01 and v >= 5e7: hr += 1; laba = laba or (d, of, u, v)
    aw = R[i-1][1]
    print(f"{k:5s}{a} tender {h:>8g} sebelum {aw:>7g} ({100*(h/aw-1):+.0f}%) akhir {R[j][1]:>7g} ({100*(h/R[j][1]-1):+.0f}%) | celah terbaik {100*ter:+.1f}%" + (f" | BISA {laba[0]} offer {laba[1]:g} untung {100*laba[2]:+.1f}% nilai {laba[3]/1e6:.0f} jt, {hr} hari" if laba else ""))
    if laba: A.append((k, laba[2], laba[3], hr))
    ret = lambda x, y: R[y][1]*R[y][2]/(R[x][1]*R[x][2])-1-(I(R[y][0])/I(R[x][0])-1)
    K.append((a, ret(i, j), R[i][1] < h))
    for n in B:
        if j+n < len(R): B[n].append((a, ret(j, j+n)))
print(f"A: {len(A)} kejadian bisa, tengah {100*st.median(x[1] for x in A):+.1f}% nilai tengah {st.median(x[2] for x in A)/1e6:.0f} jt" if A else "A: 0")
for nm, L in (("C awal-akhir", K), ("B 20", B[20]), ("B 60", B[60])):
    y = [min(1, x[1]) for x in sorted(L)]; m = len(y)//2; print(f"{nm}: rata {100*f(y):+.1f}% tengah {100*st.median(y):+.1f}% menang {100*f(v > 0 for v in y):.0f}% t {tt(y):+.1f} paruh {100*f(y[:m]):+.1f}/{100*f(y[m:]):+.1f} n {len(y)}")
print("\nD: jaminan harga bawah")
def D(sb, bt, cetak=False):
    O = []
    for e in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), os.environ.get("BERKAS", "tender_wajib.csv")))):
        k, h, a, z = e["kode"], float(e["harga"]), e["awal"], e["akhir"]; fl = os.path.join(P, k+".csv")
        if not os.path.exists(fl): continue
        R = [(r["date"], float(r["bid"] or 0), float(r["offer"] or 0), float(r["value"] or 0), float(r["close"] or 0)) for r in csv.DictReader(open(fl))]; T = [x[0] for x in R]; i, j = bisect_left(T, a), bisect_right(T, z)-1-sb
        for q in range(i, j):
            d, b, o, v, c = R[q]
            if o and v >= 5e7 and o <= bt*h:
                m = o*1.0015; ps = (R[j][1] or R[j][4]*.93)*.9975; ut = max(ps, h*.996)/m-1; O.append((a, k, ut, ps/m-1, I(T[j])/I(d)-1, ps > h*.996)); cetak and print(f"  {k:5s}{e.get('batas') or '':6s}{d} offer {o:g} tender {h:g} -> {'jual' if ps > h*.996 else 'tender'} {100*ut:+.1f}% (tanpa tender {100*(ps/m-1):+.1f}%, IHSG {100*(I(T[j])/I(d)-1):+.1f}%)"); break
    y = [x[2] for x in O]; w = [x[2]-x[4] for x in O]; u = sorted(y)[:-3]; m = len(y)//2
    print(f"sebelum akhir {sb} hr, batas {bt}: n {len(y)} rata {100*f(y):+.1f} tengah {100*st.median(y):+.1f} terburuk {100*min(y):+.1f} untung {100*f(v > 0 for v in y):.0f}% t {tt(y):+.1f} | tanpa 3 terbaik {100*f(u):+.1f} | lawan IHSG {100*f(w):+.1f} t {tt(w):+.1f} | tanpa hak tender {100*f(x[3] for x in O):+.1f} terburuk {100*min(x[3] for x in O):+.1f} | paruh {100*f(y[:m]):+.1f}/{100*f(y[m:]):+.1f} | dijual {sum(x[5] for x in O)}")
D(3, 1, True); D(1, 1); D(5, 1); D(3, .99); D(3, 1.02)

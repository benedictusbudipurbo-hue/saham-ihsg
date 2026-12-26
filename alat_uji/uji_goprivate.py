# PROTOKOL_goprivate.txt T2. python uji_goprivate.py <harga bei> <investor-types>
import csv, glob, os, sys, statistics as st
P, H = sys.argv[1:3]; f = st.fmean
TENDER = {"EDGE": 11500, "IGAR": 1200, "IPAC": 250, "BTPN": 4500, "IBST": 5400, "SUPR": 45000, "SMCB": 960, "SCPI": 100000, "CNTX": 400}       # diumumkan 2026 atau masih berjalan (berita)
G = []; semua = 0
for p in glob.glob(H+"/*.csv"):
    k = os.path.basename(p)[:-4]; q = f"{P}/{k}.csv"; r = [x for x in csv.DictReader(open(p)) if x["date"] <= "2026-02-01"]
    if not r or not os.path.exists(q): continue
    b = list(csv.DictReader(open(q))); g = 1.0; pc = None; B = []
    for x in b:
        c, pv = float(x["close"] or 0), float(x["previous"] or 0)
        if not c: continue
        if pc and pv and abs(pv/pc-1) > .001: g *= pc/pv
        pc = c; B.append((x["date"], c, c*g, float(x["volume"] or 0), float(x["value"] or 0), float(x["listed_shares"] or 0)))
    A = [x for x in B if x[0] <= "2026-02-02"]; Z = [x for x in B if x[0] <= "2026-12-22"]
    if len(A) < 60 or not A[-1][5]: continue
    x = r[-1]; cp = (float(x["local_cp"] or 0)+float(x["foreign_cp"] or 0))/A[-1][5]; semua += 1
    if A[-1][1] <= 50 or sum(z[3] > 0 for z in A[-60:]) < 20: continue
    akhir = Z[-1][2]; gp = k in TENDER
    if gp: akhir = TENDER[k]*Z[-1][2]/Z[-1][1]
    G.append((k, cp, akhir/A[-1][2]-1, gp, st.median(z[4] for z in A[-60:])/1e6, len([z for z in Z if z[0] > "2026-02-02" and z[3] > 0])))
print(semua, "saham punya data,", len(G), "bisa dibeli"); print("go private yang TIDAK bisa dibeli menurut syarat / tak ada:", sorted(set(TENDER)-{x[0] for x in G}))
def baris(nm, w):
    y = [x[2] for x in w]; print(f"{nm:34s} n {len(w):3d} go private {sum(x[3] for x in w)} ({100*f(x[3] for x in w):.1f}%) rata-rata {100*f(y):+.0f}% tengah {100*st.median(y):+.0f}% untung {100*f(v > 0 for v in y):.0f}% | nilai transaksi tengah Rp{st.median(x[4] for x in w):.0f} juta/hari")
for a in (.85, .9, .8): baris(f"perusahaan >= {100*a:.0f}%", w := [x for x in G if x[1] >= a]); baris("   tanpa yang go private", [x for x in w if not x[3]]); s = sorted(w, key=lambda x: -x[2]); baris("   tanpa satu terbaik", s[1:])
baris("pembanding: < 85%", [x for x in G if x[1] < .85]); baris("pembanding: < 85%, sama sepinya", [x for x in G if x[1] < .85 and x[4] < 500])
print("go private:", [(k, round(c, 2), f"{100*h:+.0f}%", f"Rp{v:.0f} jt") for k, c, h, g, v, _ in G if g]); print("kelompok:", sorted(((k, round(c, 2), round(100*h)) for k, c, h, *_ in G if c >= .85), key=lambda x: -x[2]))
i = {x["date"]: x for x in []}

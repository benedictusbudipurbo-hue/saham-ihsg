# PROTOKOL_jam.txt uji tekan. python uji_jam_tekan.py <harga bei> <cache/tgl>
import csv, glob, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from pembanding import kunci
from uji_jam import bulan, f, fr, muat, tt
def saham(a):
    b = muat(a); n = len(b); O = []; k = os.path.basename(a[0])[:-4]; R = {r["date"]: (float(r["open"] or 0) > 0, float(r["value"] or 0)/max(1, float(r["volume"] or 0))) for r in csv.DictReader(open(a[0]))}
    if n < 90: return O
    C = [x[4]*x[7] for x in b]; K = [{"t": x[0], "h": x[2], "l": x[3], "c": x[4], "v": x[5]} for x in b]
    def beli(j):      # harga beli menjelang tutup hari j; terkunci ARA -> buka hari berikutnya + 1 fraksi
        x = b[j]
        if kunci(K, j) == 1:
            for m in range(j+1, min(n, j+15)):
                if b[m][5] and b[m][1] and b[m][2] != b[m][3]: return (b[m][1]+fr(b[m][1]))*b[m][7]
            return None
        return (x[8] if x[8] >= x[4] else x[4]+fr(x[4]))*x[7]
    for i in range(61, n-6):
        x, y = b[i], b[i+1]
        if not x[5] or not y[5] or not y[1] or y[2] == y[3]: continue
        nl = st.median(z[6] for z in b[i-59:i+1])
        if nl < 1e9: continue
        r, r5 = C[i]/C[i-1]-1, C[i-5]/C[i-6]-1; L = r >= .07 and x[5] >= 5*sum(z[5] for z in b[i-19:i+1])/20
        g = .05 <= r < .20 and not L; g5 = .05 <= r5 < .20 and not g and not L
        if not g and not g5: continue
        o, c = y[1]*y[7], C[i+1]; w = R[y[0]][1]; w = w if y[3]*.999 <= w <= y[2]*1.001 else None; h = [beli(j) for j in (i+1, i+3, i+5)]
        O.append((y[0], c/o-1, k, g, R[y[0]][0], nl, kunci(K, i) == 1, *[1-q/o if q else None for q in h], None if w is None else w/y[4]-1, kunci(K, i+1) == 1))
    return O
if __name__ == "__main__":
    FB, C = sys.argv[1:3]
    with Pool(3) as p: E = [x for r in p.imap_unordered(saham, [(q, os.path.join(C, os.path.basename(q)[:-4]+"_15th.json")) for q in glob.glob(os.path.join(FB, "*.csv"))], chunksize=12) for x in r]
    G = [x for x in E if x[3]]; MS = (("2020", "2022"), ("2022", "2024"), ("2024", "9")); m = lambda X, j: " ".join(f"{100*f(x[j] for x in X if a <= x[0] < z and x[j] is not None):+.2f}" for a, z in MS if any(a <= x[0] < z for x in X))
    for nm, X in (("acuan", G), ("T1 buka resmi", [x for x in G if x[4]]), ("T2 >= Rp10 M", [x for x in G if x[5] >= 1e10]), ("T4 bukan ARA", [x for x in G if not x[6]]), ("T5 palsu 5 hari", [x for x in E if not x[3]])): print(f"{nm:16s} n {len(X):5d} {100*f(x[1] for x in X):+.2f}% tengah {100*st.median(x[1] for x in X):+.2f} t {tt(bulan(X)):+.1f} | {m(X, 1)}")
    U = defaultdict(list); [U[x[2]].append(x[1]) for x in G]; d = [f(v) for v in U.values() if len(v) >= 5]; print(f"T3 per saham: {len(d)} saham, rata {100*f(d):+.2f}% t {tt(d):+.1f}, searah {100*f(q < 0 for q in d):.0f}%")
    print(f"besok tutup terkunci ARA: {100*f(x[11] for x in G):.1f}% kejadian")
    for nm, j in (("T6 hemat pembeli, tutup besok", 7), ("T8 tutup hari ke-3", 8), ("T8 tutup hari ke-5", 9), ("T7 rata transaksi / tutup", 10)):
        X = [x for x in G if x[j] is not None]; print(f"{nm:30s} n {len(X)} {100*f(x[j] for x in X):+.2f}% tengah {100*st.median(x[j] for x in X):+.2f} untung {100*f(x[j] > 0 for x in X):.0f}% t {tt(bulan(X, j)):+.1f} | {m(X, j)}")

# tekanan jendela A di BEI resmi (keterangan). python uji_musimdividen_tekan.py <harga bei> <div> <cache> <lama>
from uji_musimdividen import *
if __name__ == "__main__":
    a = sys.argv[1:]; A = [(("bei", os.path.basename(p)[:-4], a[0], ""), os.path.join(a[1], os.path.basename(p)[:-4]+".json"), (a[2], a[3])) for p in glob.glob(os.path.join(a[0], "*.csv"))]
    with Pool(3) as p: O = [o for o in bursa(("ID", [s for s in p.imap_unordered(muat, A, 8) if s], 0)) if o[0] == "A" and o[1] >= "2021"]
    B = defaultdict(list); [B[o[1]].append(o[3]) for o in O]
    for n in (1, 5, 10): v = [100*f(x) for x in B.values() if len(x) >= n]; print(f"bulan berisi >= {n}: {f(v):+.2f}% t {tt(v):+.1f} ({len(v)} bulan)")
    r = sorted((100*o[3] for o in O), reverse=True); k = len(r)//20
    print(f"per kejadian {f(r):+.2f} tengah {st.median(r):+.2f} | tanpa 5% terbaik {f(r[k:]):+.2f} tanpa 5% terbaik & terburuk {f(r[k:-k]):+.2f} | menang {100*sum(x > 0 for x in r)/len(r):.0f}% n {len(r)}")
    Y = defaultdict(list); [Y[o[1][:4]].append(100*o[3]) for o in O]; print(" ".join(f"{y}:{f(v):+.1f}({len(v)})" for y, v in sorted(Y.items())))
    M = defaultdict(list); [M[o[1][5:]].append(100*o[3]) for o in O]; print("bulan beli:", " ".join(f"{y}:{f(v):+.1f}({len(v)})" for y, v in sorted(M.items())))

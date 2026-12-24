# Batas gerak harga (bukan arah). PROTOKOL_niche8.txt bagian AH; definisi DIKUNCI 24 Des 2026.
# s = gejolak dari rentang harian 5 (0,3) + 20 (0,4) + 60 hari (0,3), dikali (gejolak IHSG 5 hari / 60 hari)^0,25 (PROTOKOL_niche9.txt AL). Batas = harga x exp(+-q s).
# Tingkat gejolak memakai 20 hari (0,6) + 60 hari (0,4).
# q = kuantil 95% dari 12 bulan sebelumnya, per 4 tingkat gejolak, dihitung ulang tiap bulan. Tidak pernah memakai bulan yang sedang dinilai.
# Uji: python batas_gerak.py <jumlah bulan>
import glob, json, math, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
F = os.path.dirname(os.path.abspath(__file__)); NB, LB, HS = 1000, .02, (1, 5)


def ihsg(cache):
    """(tanggal, tutup, tertinggi, terendah, jumlah berjalan kuadrat rentang)"""
    b = [x for x in json.load(open(os.path.join(cache, "IHSG_15th.json"))) if x.get("c")]; c = [x["c"] for x in b]
    h = [max(x.get("h") or 0, x["c"]) for x in b]; l = [min(x.get("l") or 9e9, x["c"]) for x in b]; s = [0.0, 0.0]
    for i in range(1, len(b)):
        s.append(s[-1] + math.log(max(h[i], c[i - 1]) / min(l[i], c[i - 1])) ** 2)
    return [x["t"] for x in b], c, h, l, s


def batas_ihsg(cache):
    """batas IHSG {1: (atas, bawah), 5: ...} dari 5 tahun terakhir (PROTOKOL_niche9.txt AM)"""
    T, c, h, l, s = ihsg(cache); sg = lambda i: math.sqrt(.6 * (s[i + 1] - s[i - 19]) / 20 + .4 * (s[i + 1] - s[i - 59]) / 60); n = len(c); o = {}
    for w in HS:
        I = range(max(60, n - 1230), n - w); a = sorted(math.log(max(h[i + 1:i + w + 1]) / c[i]) / sg(i) for i in I); b = sorted(math.log(c[i] / min(l[i + 1:i + w + 1])) / sg(i) for i in I)
        o[w] = (c[-1] * math.exp(a[int(.95 * len(a))] * sg(n - 1)), c[-1] * math.exp(-b[int(.95 * len(b))] * sg(n - 1)))
    return T[-1], c[-1], o


def satu(a):
    p, bar, MF = a; k = os.path.basename(p)[:-10]
    try:
        b = [x for x in json.load(open(p)) if x.get("c")][-bar:]
    except Exception:
        return k, []
    n = len(b); c = [x["c"] for x in b]; h = [max(x.get("h") or 0, x["c"]) for x in b]; l = [min(x.get("l") or 9e9, x["c"]) for x in b]; s = [0.0, 0.0]; o = []
    for i in range(1, n):
        s.append(s[-1] + math.log(max(h[i], c[i - 1]) / min(l[i], c[i - 1])) ** 2)
    md = 0
    for i in range(61, n):
        if i % 5 == 1 or not md or i == n - 1:
            md = st.median((x.get("v") or 0) * x["c"] for x in b[i - 60:i])
        a5, a20, a60 = ((s[i + 1] - s[i + 1 - w]) / w for w in (5, 20, 60)); d = math.sqrt(.6 * a20 + .4 * a60)
        if md < 1e9 or not b[i].get("v") or d <= 0:
            continue
        sg = math.sqrt(.3 * a5 + .4 * a20 + .3 * a60) * MF.get(b[i]["t"], 1)
        r = []
        for w in HS:
            sah = i + w < n and all(abs(c[j] / c[j - 1] - 1) < .36 for j in range(i + 1, i + w + 1))
            r += [int(math.log(max(h[i + 1:i + w + 1]) / c[i]) / sg / LB) + 1, int(math.log(c[i] / min(l[i + 1:i + w + 1])) / sg / LB) + 1] if sah else [None, None]
        o.append((b[i]["t"], c[i], sg, 0 if d < .03 else 1 if d < .045 else 2 if d < .07 else 3, [None if z is None else min(NB, max(0, z)) for z in r]))
    return k, o


def hitung(cache, bulan=4):
    """(q per bulan, {kode: baris terakhir}, [(tanggal, kode, [tepat atas1, bawah1, atas5, bawah5])] untuk <bulan> bulan terakhir)"""
    T, _, _, _, s = ihsg(cache); MF = {T[i]: (((s[i + 1] - s[i - 4]) / 5) / ((s[i + 1] - s[i - 59]) / 60)) ** .125 for i in range(max(60, len(T) - 330 - 22 * bulan - 30), len(T))}      # akar lalu pangkat 0,25
    with Pool(max(2, (os.cpu_count() or 2) - 1)) as pl:
        R = [x for x in pl.map(satu, [(p, 330 + 22 * bulan, MF) for p in glob.glob(os.path.join(cache, "*_15th.json")) if not p.endswith("IHSG_15th.json")], chunksize=20) if x[1]]
    G = {}
    for _, o in R:
        for t, _, _, tk, z in o:
            y = G.setdefault((t[:7], tk), [[0] * (NB + 1) for _ in range(4)])
            for j in range(4):
                if z[j] is not None:
                    y[j][z[j]] += 1
    B = sorted({k[0] for k in G}); Q = {}
    for mi in range(max(1, len(B) - bulan), len(B)):
        for tk in range(4):
            for j in range(4):
                hh = [sum(G[m, tk][j][q] for m in B[max(0, mi - 12):mi] if (m, tk) in G) for q in range(NB + 1)]; tot = sum(hh); n = 0
                if tot >= 300:
                    for q in range(NB + 1):
                        n += hh[q]
                        if n >= .95 * tot:
                            Q[B[mi], tk, j] = q; break
    L = [(t, k, [None if z[j] is None or (t[:7], tk, j) not in Q else z[j] <= Q[t[:7], tk, j] for j in range(4)]) for k, o in R for t, _, _, tk, z in o if t[:7] in B[-bulan:]]
    return Q, {k: o[-1] for k, o in R}, L


def batas_saham(Q, x):
    """[atas1, bawah1, atas5, bawah5] dalam rupiah (belum dibulatkan) atau None"""
    t, c, sg, tk, _ = x
    return None if any((t[:7], tk, j) not in Q for j in range(4)) else [c * math.exp((1, -1, 1, -1)[j] * Q[t[:7], tk, j] * LB * sg) for j in range(4)]


if __name__ == "__main__":
    from aturan_hari_ini import cache_terbaru
    Q, A, L = hitung(cache_terbaru(), int(sys.argv[1]) if len(sys.argv) > 1 else 4); T = defaultdict(list)
    for t, k, v in L:
        T[t[:4]].append(v)
        T["semua"].append(v)
    f = lambda V, j: 100 * sum(v[j] for v in V if v[j] is not None) / max(1, sum(v[j] is not None for v in V))
    for y, V in sorted(T.items()):
        d = [v for v in V if v[0] is not None]; print(y, "n", len(V), "| atas besok %.1f bawah besok %.1f atas 5h %.1f bawah 5h %.1f" % tuple(f(V, j) for j in range(4)), "| dua sisi besok %.1f" % (100 * sum(v[0] and v[1] for v in d) / max(1, len(d))))
    print("IHSG", batas_ihsg(cache_terbaru()))
    for k in ("EMTK", "AMRT", "BBCA", "VKTR"):
        if k in A: print(k, A[k][:4], [round(z) for z in batas_saham(Q, A[k]) or []])

"""Penilai nyata aturan "dekat puncak setahun" terhadap batas gugur yang dikunci 24 Des 2026 (PROTOKOL_penilai.txt, PROTOKOL_kebetulan.txt).
Membaca arsip_skor/ (ditulis awan sekali per hari bursa) dan harga di cache terbaru. Bukan saran."""
import glob, json, math, os
FOLDER = os.path.dirname(os.path.abspath(__file__))
MULAI, BATAS = "2027-01", ((3, -9.9), (6, -11.8), (12, -16.8), (24, -15.4))


def nilai(arsip=None, cache=None, mulai=MULAI, kunci="puncak", dasar="label"):
    """-> {bulan: [{t, beli, jual, n, g}], jalan: hasil bulan berjalan atau None, hilang: [kode tanpa harga]}; g = log hasil daftar / rata-rata likuid"""
    arsip = arsip or os.path.join(FOLDER, "arsip_skor"); cache = cache or max(glob.glob(os.path.join(FOLDER, "cache", "20*")))
    T = [x["t"] for x in json.load(open(os.path.join(cache, "IHSG_15th.json"))) if x.get("c")]; ix = {t: i for i, t in enumerate(T)}; A = {}
    for p in sorted(glob.glob(os.path.join(arsip, "20*.json"))):
        d = json.load(open(p))
        if d["t"][:7] >= mulai and d.get(kunci) and d["t"] in ix:
            A.setdefault(d["t"][:7], d)
    A = [A[b] for b in sorted(A)]; P, hilang = {}, set()

    def harga(k):
        if k not in P:
            f = os.path.join(cache, k + "_15th.json"); P[k] = None
            if os.path.exists(f):
                b = [(x["t"], x["c"]) for x in json.load(open(f)) if x.get("c")]; g = 1.0; m = {}
                for q, (t, c) in enumerate(b):
                    r = c / b[q - 1][1] if q else 1
                    g *= r if .6 < r < 1.6 else 1; m[t] = g
                P[k] = []; lalu = None
                for t in T:
                    lalu = m.get(t, lalu); P[k].append(lalu)
            else:
                hilang.add(k)
        return P[k]

    def hasil(d, i, j):
        r = {k: harga(k)[j] / harga(k)[i] for k in d[dasar] if harga(k) and harga(k)[i]}; a = [r[k] for k in d[kunci] if k in r]
        return (math.log(sum(a) / len(a) / (sum(r.values()) / len(r))), sum(a) / len(a), sum(r.values()) / len(r)) if a and len(r) >= 20 else None
    o = []; jalan = None
    for u, d in enumerate(A):
        i = ix[d["t"]] + 1; j = ix[A[u + 1]["t"]] + 1 if u + 1 < len(A) else None
        if j is not None and j < len(T):
            g = hasil(d, i, j) or (0.0, 1.0, 1.0); o.append({"t": d["t"], "beli": T[i], "jual": T[j], "n": len(d[kunci]), "g": g[0], "a": g[1], "b": g[2]})
        elif i < len(T) - 1:
            jalan = (hasil(d, i, len(T) - 1) or [None])[0]
            break
    return {"bulan": o, "jalan": jalan, "hilang": sorted(hilang)}


def putusan(o, batas=None):
    """-> [(bulan, batas, hasil atau None, 'belum'/'lolos'/'GUGUR')]"""
    g = [x["g"] for x in o]; r = []
    for h, b in batas or BATAS:
        x = 100 * (math.exp(sum(g[:h])) - 1) if len(g) >= h else None
        r.append((h, b, x, "belum" if x is None else "GUGUR" if x < b else "lolos"))
    return r


def _pk(x): return f"{x:+.1f}%".replace(".", ",").replace("-", "−")


def kalimat(N=None):
    N = N or nilai(); o = N["bulan"]; R = putusan(o); gg = [r for r in R if r[3] == "GUGUR"]
    if gg:
        return f"<b>GUGUR</b> pada pemeriksaan {gg[0][0]} bulan: {_pk(gg[0][2])} terhadap saham likuid, melewati batas {_pk(gg[0][1])}. Jangan dipakai lagi"
    if not o:
        return "penilaian batas gugur mulai Januari 2027, pemeriksaan pertama sesudah 3 bulan penuh"
    dp = next((r for r in R if r[3] == "belum"), None); x = 100 * (math.exp(sum(y["g"] for y in o)) - 1)
    return f"sesudah {len(o)} bulan penuh, {_pk(x)} terhadap saham likuid" + (f"; pemeriksaan berikutnya pada bulan ke-{dp[0]}, gugur bila di bawah {_pk(dp[1])}" if dp else "; semua pemeriksaan lolos")


def halaman():
    N = nilai(); R = putusan(N["bulan"])
    s = '<h3>Penilaian nyata, dihitung sendiri tiap hari</h3><p>Status: ' + kalimat(N) + '.</p>'
    if N["jalan"] is not None:
        s += f'<p>Bulan berjalan, belum dinilai: {_pk(100 * (math.exp(N["jalan"]) - 1))}.</p>'
    s += '<div class="gulir"><table class="at"><tr><th class=ki>Pemeriksaan</th><th>Batas gugur</th><th>Hasil nyata</th><th>Putusan</th></tr>' + "".join(
        f'<tr><td class="ki">{h} bulan</td><td data-l="Batas gugur">{_pk(b)}</td><td data-l="Hasil nyata">{"belum" if x is None else _pk(x)}</td><td data-l="Putusan">{"menunggu" if p == "belum" else p}</td></tr>' for h, b, x, p in R) + '</table></div>'
    if N["hilang"]:
        s += f'<p class="redup">{len(N["hilang"])} saham tidak ikut dihitung karena harganya tidak tersedia: {", ".join(N["hilang"])}.</p>'
    return s


if __name__ == "__main__":
    n = nilai(); print(len(n["bulan"]), "bulan;", kalimat(n))

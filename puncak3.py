"""Daftar harian "tertinggi 3 tahun yang baru" dan rapor otomatisnya (CALON putaran 41, PROTOKOL_kejadian.txt, dikunci 25 Des 2026).
Awan menambah baris ke arsip_puncak3/kejadian.csv saat kejadian terjadi, sebelum hasilnya diketahui; di laptop hanya membaca. Bukan daftar beli."""
import csv, glob, html, json, math, os, statistics as st
from datetime import datetime
from itertools import accumulate
from multiprocessing import Pool
from skor_baru import muat
FOLDER = os.path.dirname(os.path.abspath(__file__)); HASIL = os.path.join(FOLDER, "hasil"); ARSIP = os.path.join(FOLDER, "arsip_puncak3", "kejadian.csv")
MULAI, HARI, TELAT = "2026-12-28", 20, 5
BATAS = ((20, -3.8), (40, -1.4), (80, 0.4))
e = html.escape


def satu(a):
    """-> kode, kejadian [(tgl, tutup, bar sesudahnya)], {tgl diminta: (layak, bar sesudahnya, naik sejak beli, hasil 20 hari)}, tutup terakhir"""
    k, berkas, minta, lihat = a
    b = muat(berkas); m = len(b)
    if m < 320:
        return k, [], {}, None
    r = [0.0]
    for x, y in zip(b, b[1:]):
        z = y["c"] / x["c"]; r.append(math.log(z) if .6 < z < 1.6 else 0.0)
    L = list(accumulate(r)); v = [x.get("v") or 0 for x in b]; ix = {x["t"]: i for i, x in enumerate(b)}

    def layak(i):
        return i >= 250 and v[i] > 0 and sum(1 for x in v[i - 59:i + 1] if x) >= 45 and st.median((v[j]) * b[j]["c"] for j in range(i - 59, i + 1)) >= 1e9
    K = []; l3 = -999
    for i in range(max(750, m - lihat - 260), m):
        if L[i] > max(L[i - 749:i]):
            if i - l3 > 250 and i >= m - lihat and layak(i):
                K.append((b[i]["t"], b[i]["c"], m - 1 - i))
            l3 = i
    N = {}
    for t in minta:
        i = ix.get(t)
        if i is not None:
            N[t] = (layak(i), m - 1 - i, math.exp(L[-1] - L[i + 1]) - 1 if i + 1 < m else None, math.exp(L[i + 1 + HARI] - L[i + 1]) - 1 if i + 1 + HARI < m else None)
    return k, K, N, b[-1]["t"]


def hitung(arsip=ARSIP, mulai=MULAI, tulis=None, lihat=45, cache=None, satu=satu):
    tulis = bool(os.environ.get("GITHUB_ACTIONS")) if tulis is None else tulis
    R = list(csv.DictReader(open(arsip, encoding="utf-8"))) if os.path.exists(arsip) else []
    P = {}
    for d in cache or sorted(glob.glob(os.path.join(FOLDER, "cache", "20*")))[-2:]:
        for p in glob.glob(os.path.join(d, "*_15th.json")):
            P.setdefault(os.path.basename(p)[:-10], []).append(p)
    ih = P.pop("IHSG"); T = [x["t"] for x in muat(ih)]; akhir = T[-1]; minta = sorted({x["tanggal"] for x in R})
    with Pool(min(4, os.cpu_count() or 2)) as pl:
        X = pl.map(satu, [(k, p, minta, lihat) for k, p in sorted(P.items())], chunksize=20)
    K = sorted((t, k, c, n) for k, ks, _, _ in X for t, c, n in ks); N = {k: n for k, _, n, _ in X}
    batas = T[-TELAT] if len(T) >= TELAT else T[0]; ada = {(x["tanggal"], x["kode"]) for x in R}
    baru = [dict(tanggal=t, kode=k, tutup=f"{c:g}", dicatat=datetime.now().isoformat(timespec="minutes")) for t, k, c, _ in K if t >= mulai and t >= batas and (t, k) not in ada]
    if tulis and baru:
        os.makedirs(os.path.dirname(arsip), exist_ok=True); awal = not os.path.exists(arsip)
        with open(arsip, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, ["tanggal", "kode", "tutup", "dicatat"]); w.writeheader() if awal else None; w.writerows(baru)
    dasar = {}
    for t in minta:
        dasar[t] = {k: n[t][3] for k, n in N.items() if t in n and n[t][0] and n[t][3] is not None}
    H = []
    for x in R + baru:
        n = N.get(x["kode"], {}).get(x["tanggal"]); d = dasar.get(x["tanggal"], {}); lain = [y for k, y in d.items() if k != x["kode"]]
        lewat = sum(1 for t in T if t > x["tanggal"]); z = dict(x, jalan=n[2] if n else None, lewat=lewat, hasil=None, selisih=None)
        if n and n[3] is not None and len(lain) >= 15:
            z.update(hasil=n[3], selisih=n[3] - sum(lain) / len(lain), biasa=sum(y > 0 for y in lain) / len(lain))
        z["macet"] = z["selisih"] is None and lewat > HARI + 15; H.append(z)
    return {"akhir": akhir, "catatan": sorted(H, key=lambda z: (z["tanggal"], z["kode"])), "kejadian": K, "baru": len(baru)}


def putusan(H, batas=BATAS):
    g = [z["selisih"] * 100 for z in H if z["selisih"] is not None]; o = []
    for n, b in batas:
        x = sum(g[:n]) / n if len(g) >= n else None; o.append((n, b, x, "belum" if x is None else "GAGAL" if x < b else "lolos"))
    return o


pk = lambda x, d=1: f"{x:+.{d}f}%".replace(".", ",").replace("-", "−")
rb = lambda x: f"{float(x):,.0f}".replace(",", ".")
BL = "Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des".split()
tg = lambda t: f"{int(t[8:])} {BL[int(t[5:7]) - 1]} {t[:4]}"


def halaman(D, B0=None):
    """B0 = keterangan pola lain yang memakai mesin yang sama (sempit.py)"""
    B0 = B0 or {}; judul, kait, batas, mulai = B0.get("judul", "Tertinggi 3 tahun yang baru"), B0.get("kait", "puncak3"), B0.get("batas", BATAS), B0.get("mulai", MULAI); perlu = B0.get("perlu", "Perlu sekitar 130 kejadian, kira-kira 3 tahun, untuk mulai yakin.")
    H = D["catatan"]; J = [z for z in H if z["selisih"] is not None]; B = [z for z in H if z["selisih"] is None]; R = putusan(H, batas); gg = next((x for x in R if x[3] == "GAGAL"), None); dp = next((x for x in R if x[3] == "belum"), None)

    def tb(ju, bs):
        return '<div class="gulir"><table class="p3"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f"<td>{x}</td>" for x in a[1:]) + "</tr>" for a in bs) + "</table></div>"
    sh = lambda k: f'<a href="emiten/{e(k)}.html"><b>{e(k)}</b></a>' if os.path.exists(os.path.join(HASIL, "emiten", k + ".html")) else f"<b>{e(k)}</b>"
    o = ['<style>.p3{border-collapse:collapse;width:100%}.p3 td,.p3 th{padding:8px 6px;border-bottom:1px solid #30363d;text-align:right;font-size:14px}.p3 .ki{text-align:left}.gulir{overflow-x:auto}.redup{color:#8b949e}.kotak{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:14px 16px;margin:14px 0}.kotak h3{margin:0 0 6px;font-size:18px}</style>',
         '<nav><a href="index.html">&#8962; beranda</a> · <a href="pembanding.html#' + kait + '">hasil ujinya</a></nav>',
         f'<h2 style="font-size:24px;margin:8px 0">{judul}</h2><p class="redup">Data penutupan {tg(D["akhir"])}. Bukan daftar beli.</p>']
    if gg:
        o.append(f'<div class="kotak"><h3>Status: gagal</h3><p>Sesudah {gg[0]} kejadian, rata-ratanya {pk(gg[2])} terhadap saham biasa, melewati batas {pk(gg[1])} yang dikunci sejak awal. <b>Jangan dipakai lagi.</b></p></div>')
    elif J:
        g = [z["selisih"] * 100 for z in J]; n = len(J); nk = sum(z["hasil"] > 0 for z in J); bs = sum(z["biasa"] for z in J) / n
        o.append(f'<div class="kotak"><h3>Rapor sejauh ini</h3><p><b>{n} kejadian sudah genap 20 hari bursa.</b> Rata-ratanya {pk(sum(g) / n)} dibanding saham biasa, selisih tengahnya {pk(st.median(g))}. Yang naik {nk} dari {n}; saham biasa {100 * bs:.0f} dari 100.</p>'
                 + (f'<p>Pemeriksaan berikutnya sesudah {dp[0]} kejadian. Gagal bila rata-ratanya di bawah {pk(dp[1])}.</p>' if dp else '<p>Ketiga pemeriksaan sudah lolos.</p>') + f'<p class="redup">{perlu}</p></div>')
    else:
        o.append(f'<div class="kotak"><h3>Rapor sejauh ini</h3><p><b>Belum ada kejadian yang genap 20 hari bursa.</b> Pencatatan mulai {tg(mulai)}.</p><p>Pemeriksaan pertama sesudah {batas[0][0]} kejadian. Gagal bila rata-ratanya di bawah {pk(batas[0][1])} dibanding saham biasa.</p><p class="redup">{perlu}</p></div>')
    if B:
        o.append('<div class="kotak"><h3>Sedang berjalan</h3>' + tb(("Saham", "Kejadian", "Harga", "Sejak beli*", "Hari"), [(sh(z["kode"]), tg(z["tanggal"]), rb(z["tutup"]), pk(100 * z["jalan"]) if z["jalan"] is not None and z["lewat"] > 1 else "menunggu", "tersendat" if z["macet"] else f'{max(0, z["lewat"] - 1)} dari {HARI}') for z in reversed(B)])
                 + '<p class="redup">*Dihitung dari harga tutup sehari sesudah kejadian, sebelum biaya. "Tersendat" berarti harga tidak keluar, misalnya karena disuspensi.</p></div>')
    if J:
        o.append('<details class="kotak"><summary><b>Sudah genap 20 hari</b></summary>' + tb(("Saham", "Kejadian", "Hasil", "Dibanding saham biasa"), [(sh(z["kode"]), tg(z["tanggal"]), pk(100 * z["hasil"]), pk(100 * z["selisih"])) for z in reversed(J)]) + "</details>")
    C = [x for x in D["kejadian"] if x[0] < mulai]
    if C and len(H) < 10:
        o.append('<details class="kotak"' + ("" if H else " open") + '><summary><b>Contoh sebelum pencatatan dimulai</b></summary><p class="redup">Kejadian dalam 45 hari bursa terakhir. Tidak masuk rapor.</p>' + tb(("Saham", "Kejadian", "Harga"), [(sh(k), tg(t), rb(c)) for t, k, c, _ in reversed(C)]) + "</details>")
    if B0.get("cara"):
        return "".join(o) + B0["cara"]
    o.append('<div class="kotak"><h3>Cara membacanya</h3><p>Saham masuk daftar bila harga tutupnya lebih tinggi daripada semua harga tutup 3 tahun terakhir, untuk pertama kali dalam setahun. Hanya saham dengan transaksi biasanya Rp1 miliar sehari ke atas.</p>'
             '<p><b>Dalam uji 2004–2026,</b> saham seperti ini rata-rata unggul 3–4% dalam 20 hari dari saham biasa. Tetapi hanya 48 dari 100 yang naik, dan sebagian besar untungnya datang dari segelintir saham. Selisih tengahnya cuma +0,3%, belum dikurangi biaya.</p>'
             '<p><b>Harapan yang wajar lebih kecil:</b> sekitar 2% sebelum biaya dan 0,6% sesudah biaya, karena di enam bursa lain keunggulannya hanya sekitar 1,7%. Bisa juga nol atau rugi. <a href="pembanding.html#wajar3">Hitungannya</a></p>'
             '<p><b>Mengapa dicatat tiap hari:</b> uji dari data lama tidak cukup. Di sini saham dicatat sebelum hasilnya diketahui, dan catatan yang jelek tidak bisa dihapus.</p>'
             '<p class="redup">Alat belajar, bukan nasihat investasi. Program ini bukan penasihat berlisensi. Harga dari Yahoo, tanpa dividen dan biaya.</p></div>')
    return "".join(o)


def main():
    import ringkasan as RK
    D = hitung(); open(os.path.join(HASIL, "puncak3.html"), "w", encoding="utf-8").write(RK.halaman("Tertinggi 3 tahun yang baru", halaman(D)))
    print(f"Tertinggi 3 tahun: data {D['akhir']}, {len(D['catatan'])} catatan ({D['baru']} baru), {len(D['kejadian'])} kejadian 45 hari terakhir")
    try:
        import sempit; sempit.main()   # pola kedua, langkah awan yang sama
    except Exception as x:
        print("Menyempit di puncak gagal:", x)


if __name__ == "__main__":
    main()

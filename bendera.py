"""Jumlah bendera merah per saham (pengguna 26 Des 2026: "Ya, pasang"). FREKUENSI SEJARAH TENTANG RISIKO, bukan ramalan arah. Dasar: PROTOKOL_merah.txt (putaran 83).

Definisi DIKUNCI 26 Des 2026, sama dengan alat_uji/uji_merah.py: saham ramai (nilai transaksi tengah 60 hari >= Rp1 M, diperdagangkan >= 45 dari 60 hari, >= 271 hari data tanpa lompatan data).
 1 harga <= 50% tutup tertinggi 250 hari; 2 gejolak harian 250 hari di sepertiga tertinggi saham ramai; 3 tanpa dividen 365 hari; 4 rata-rata nilai 20 hari <= 0,5x nilai tengah 250 hari sebelumnya dan harga 20 hari +-5%.
TABEL = angka tetap BEI resmi 2020-2026. JANGAN tampilkan tanpa "risiko, bukan arah" dan "tanpa bendera bukan berarti aman".
Dipanggil naik_turun.py sesudah tahan3; `python bendera.py` memasang ulang di kartu dan Jelajah yang sudah ada (pratinjau lokal).
"""
import glob, json, os, re, statistics as st
from datetime import date, timedelta
FOLDER = os.path.dirname(os.path.abspath(__file__)); HASIL = os.path.join(FOLDER, "hasil")
TABEL = ((5, 44, "−3%"), (16, 36, "−8%"), (29, 31, "−16%"), (38, 28, "−17%"))       # sempat -50% setahun, mengalahkan pasar 120 hari, nilai tengah lawan pasar
WARNA = ("#3fb950", "#d29922", "#f0883e", "#f85149")


def hitung(cache):
    """{kode: (jumlah, [4 bool], [4 keterangan])}"""
    X = {}; akhir = [x["t"] for x in json.load(open(os.path.join(cache, "IHSG_15th.json"))) if x.get("c")][-1]; batas = (date.fromisoformat(akhir) - timedelta(days=365)).isoformat(); segar = (date.fromisoformat(akhir) - timedelta(days=7)).isoformat()
    for p in glob.glob(os.path.join(cache, "*_15th.json")):
        k = os.path.basename(p)[:-10]; q = os.path.join(cache, k + "_div.json")
        if k == "IHSG" or not os.path.exists(q):
            continue
        b = [(x["t"], x["c"], x["c"] * (x.get("v") or 0)) for x in json.load(open(p)) if x.get("c")][-271:]
        if len(b) < 271 or b[-1][0] < segar:
            continue
        c = [x[1] for x in b]; w = [x[2] for x in b]
        if st.median(w[-60:]) < 1e9 or sum(x > 0 for x in w[-60:]) < 45 or any(not .4 <= c[i] / c[i - 1] <= 2.5 for i in range(1, len(c))):
            continue
        D = [t for t, u in json.load(open(q, encoding="utf-8")) if u and t <= akhir]; lm = st.median(w[1:-20])
        X[k] = (c[-1] / max(c[-250:]), st.pstdev(c[i] / c[i - 1] - 1 for i in range(len(c) - 250, len(c))), max(D) if D else None, st.fmean(w[-20:]) / lm if lm else 9, c[-1] / c[-21] - 1)
    if len(X) < 60:
        return {}
    g = sorted(x[1] for x in X.values()); b = g[2 * len(g) // 3]; O = {}; ps = lambda v: f"{100 * v:.0f}%"
    for k, (h, s, d, r, m) in X.items():
        B = [h <= .5, s > b, not (d and d > batas), r <= .5 and abs(m) <= .05]
        O[k] = (sum(B), B, [f"{ps(h)} dari harga tertinggi setahun", f"rata-rata gerak harian {100 * s:.1f}%, batasnya {100 * b:.1f}%".replace(".", ","), f"dividen terakhir tercatat {d}" if d else "belum ada dividen yang tercatat", f"transaksi 20 hari {ps(r)} dari biasanya, harga {100 * m:+.0f}%".replace("-", "−")])
    return O


JUDUL = ("Harga tinggal separuh atau kurang dari tertinggi setahun", "Gerak termasuk sepertiga paling liar", "Tanpa dividen 12 bulan terakhir", "Transaksi mengering, harga diam")


def kotak(x, jatuh=0):
    """jatuh = porsi saham ramai yang tinggal <= 50% dari puncak; >= 30% = keadaan pasar yang angkanya berbeda (PROTOKOL_merah.txt)"""
    n, B, K = x; i = min(n, 3); a = TABEL[i]
    return (f'<!--BENDERA--><div class="kotak" id="bendera"><h3>Bendera merah: <span style="color:{WARNA[i]}">{n} dari 4</span></h3><ul style="list-style:none;padding:0;margin:8px 0">'
            + "".join(f'<li style="margin:7px 0">{"🚩" if B[j] else "▫️"} {"<b>" if B[j] else ""}{JUDUL[j]}{"</b>" if B[j] else ""}<br><span class="redup" style="font-size:12px">{K[j]}</span></li>' for j in range(4)) + "</ul>"
            f'<p>Dari 100 catatan saham ramai dengan {"tanpa bendera" if n == 0 else f"{n} bendera" if n < 3 else "3 bendera atau lebih"}, <b>{a[0]} sempat turun 50% dalam setahun</b> (BEI 2020–2026).</p>'
            + (f'<p style="padding:8px 10px;border-left:3px solid #d29922;background:#2b2412"><b>Hati-hati membaca angka itu sekarang.</b> Saat ini {100 * jatuh:.0f}% saham ramai tinggal separuh atau kurang dari puncaknya. Pada keadaan seperti ini di masa lalu, angkanya lebih kecil: 1–14 dari 100 tanpa bendera, 8–24 dengan 3 bendera atau lebih (Indonesia dan 10 bursa luar). Urutannya masih sama, bedanya menyempit. Ini bukan tanda pasar sudah selesai turun.</p>' if jatuh >= .3 else "") +
            '<details><summary>Bandingkan menurut jumlah bendera</summary><div class="gulir"><table><tr><th style="text-align:left">Bendera</th><th>Sempat −50% setahun</th><th>Mengalahkan pasar 120 hari</th></tr>'
            + "".join(f'<tr{" class=ini" if q == i else ""}><td>{("0", "1", "2", "3 atau 4")[q]}</td><td>{t[0]}%</td><td>{t[1]}%</td></tr>' for q, t in enumerate(TABEL)) + "</table></div></details>"
            '<p class="redup">Ini risiko, bukan ramalan turun: beberapa saham berbendera justru melesat. Tanpa bendera bukan berarti aman, dan saat pasar runtuh hampir semua ikut jatuh. Bukan saran. <a href="../pembanding.html#merah">Buktinya</a></p></div><!--/BENDERA-->'
            ).replace("dengan tanpa bendera", "tanpa bendera")


def pasang(cache):
    O = hitung(cache); n = lc = 0; jatuh = sum(x[1][0] for x in O.values()) / max(1, len(O))
    for p in glob.glob(os.path.join(HASIL, "emiten", "*.html")):
        k = os.path.basename(p)[:-5]; h = open(p, encoding="utf-8", newline="").read()
        if k == "index":
            a = h.find("<script>var DATA="); z = h.find(";</script>", a)
            if a < 0 or z < 0:
                continue
            a += len("<script>var DATA="); D = json.loads(h[a:z])
            for d in D: d["bm"] = O[d["k"]][0] if d["k"] in O else None
            b = h[:a] + json.dumps(D, ensure_ascii=False).replace("</", "<\\/") + h[z:]
        else:
            b = re.sub(r"<!--BENDERA-->.*?<!--/BENDERA-->|<!--BENDERAL-->.*?<!--/BENDERAL-->", "", h, flags=re.S)
            if k in O:
                for jangkar in ("<!--/JATUH6-->", "<!--TAHAN3-->"):
                    if jangkar in b: b = b.replace(jangkar, jangkar + kotak(O[k], jatuh) if "/" in jangkar else kotak(O[k], jatuh) + jangkar, 1); n += 1; break
                if O[k][0] >= 3:            # hanya yang banyak benderanya; yang nol tidak diberi tanda supaya tidak dibaca "aman"
                    b, i = re.subn(r'(<div class="redup">[^<]+ · [^<]+</div>)', lambda m: m.group(1) + f"<!--BENDERAL--><a href='#bendera' title='Lebih sering jatuh separuh dalam setahun menurut uji; risiko, bukan arah' style='display:inline-block;margin:6px 6px 0 0;padding:3px 10px;border-radius:12px;background:#3a1d1f;color:#ff9b93;border:1px solid #f85149;font-size:12px;text-decoration:none'>🚩 {O[k][0]} bendera merah</a><!--/BENDERAL-->", b, count=1); lc += i
        if b != h:
            with open(p, "w", encoding="utf-8", newline="") as f: f.write(b)
    print(f"Bendera merah: {n} kartu, {lc} tanda di kepala; jumlah bendera " + ", ".join(f"{j}: {sum(x[0] == j for x in O.values())}" for j in range(5)) + f"; {100 * jatuh:.0f}% saham tinggal separuh dari puncak")


if __name__ == "__main__":
    from aturan_hari_ini import cache_terbaru
    pasang(cache_terbaru())

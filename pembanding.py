"""DAFTAR PEMBANDING POLA (24 Des 2026, pengguna: "pola yang akurat jangan langsung diabaikan, simpan sebagai pembanding" + efek aturan pemerintah/pejabat).

Semua pola yang pernah tampak akurat dirapor tiap hari dengan definisi yang DIKUNCI 24 Des 2026, terbukti maupun tidak. Pola yang gagal uji tidak pernah dipakai sebagai saran.
Dasar: PROTOKOL_niche.txt .. PROTOKOL_niche4.txt. Menulis hasil/pembanding.html dan kotak batas atas/bawah di kartu (penanda <!--BATAS-->; bila tidak ada, dilewati).
  python pembanding.py      sesudah naik_turun.py dan aturan_hari_ini.py
Alat belajar, bukan nasihat investasi.
"""
import bisect, csv, glob, html, json, math, os, statistics as st
import batas_gerak as BGR
from latihan import fraksi
F = os.path.dirname(os.path.abspath(__file__)); H = os.path.join(F, "hasil"); MULAI = "2026-12-24"; N60 = 60


def batas(p, t, atas):
    """batas auto-reject papan utama/pengembangan; papan pemantauan khusus dan akselerasi (10%) tidak ikut"""
    d = .35 if p <= 200 else .25 if p <= 5000 else .20
    if atas:
        return d
    for a, z, b in (("2020-03-10", "2020-03-13", .10), ("2020-03-13", "2023-06-05", .07), ("2023-06-05", "2023-09-04", .15), ("2025-04-08", "2026-10-19", .15), ("2026-10-19", "2027-07-01", .07)):
        if a <= t < z:
            return b
    return d


def kunci(b, i):
    """+1 = tutup terkunci di batas atas, -1 = di batas bawah, 0 = tidak"""
    x, p = b[i], b[i - 1]["c"]; c = x["c"]; r = c / p - 1
    if not x.get("v") or abs(r) >= .36:
        return 0
    if c >= (x.get("h") or c) * .9999 and r > .09 and (c + fraksi(c)) / p - 1 > batas(p, x["t"], True) + 1e-9:
        return 1
    if c <= (x.get("l") or c) * 1.0001 and r < -.04 and p > 14 and (c - fraksi(c * .999)) / p - 1 < -batas(p, x["t"], False) - 1e-9:
        return -1
    return 0


def nilai_tr(b, i):
    return st.median((x.get("v") or 0) * x["c"] for x in b[i - 59:i + 1])


def arb_dalam(b, i):
    """ARB yang biasanya berlanjut dalam: harga >= 124 dan (volume <= 0,3x rata 20 hari ATAU sudah >= 3 hari ARB berturut). PROTOKOL_niche7.txt"""
    v = sum(x.get("v") or 0 for x in b[i - 20:i]) / 20
    return b[i]["c"] >= 124 and (b[i]["v"] <= .3 * v or all(kunci(b, j) == -1 for j in (i - 1, i - 2)))


def ipo_lepas(b):
    """hari PERTAMA saham baru (umur < 60 hari) tidak lagi terkunci ARA; ARA hari-1 tak terlihat karena Yahoo tidak punya harga IPO"""
    return next((i for i in range(2, min(60, len(b))) if b[i].get("v") and kunci(b, i - 1) == 1 and kunci(b, i) != 1), None)


def ipo_muda(cache):
    """{kode: harian} saham yang tercatat < 200 hari dan belum punya berkas harga (laporan_ihsg.py melewati riwayat < 80 hari)"""
    import urllib.request as U
    from concurrent.futures import ThreadPoolExecutor
    from datetime import datetime, timedelta, timezone
    kode = [r["kode"] for r in csv.DictReader(open(os.path.join(F, "daftar_emiten.csv"), encoding="utf-8")) if not os.path.exists(os.path.join(cache, r["kode"] + "_15th.json"))]
    W = timezone(timedelta(hours=7)); kini = datetime.now(W)

    def satu(k):
        try:
            r = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{k}.JK?range=6mo&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=8))["chart"]["result"][0]
            if kini.timestamp() - (r["meta"].get("firstTradeDate") or 0) > 200 * 86400:
                return k, None
            q = r["indicators"]["quote"][0]
            return k, [{"t": datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"), "h": h, "l": l, "c": c, "v": v} for t, h, l, c, v in zip(r["timestamp"], q["high"], q["low"], q["close"], q["volume"]) if c]
        except Exception:
            return k, None
    with ThreadPoolExecutor(8) as ex:
        return {k: b for k, b in ex.map(satu, kode) if b}


def radar(s, i):
    """+1 = hampir pasti bergerak >= 5% besok (arah tak diketahui), -1 = hampir pasti tenang (< 3%), 0 = biasa. s = jumlah berjalan kuadrat rentang harian. PROTOKOL_kreatif.txt CD, DIKUNCI 24 Des 2026"""
    sg = math.sqrt(.3 * (s[i + 1] - s[i - 4]) / 5 + .4 * (s[i + 1] - s[i - 19]) / 20 + .3 * (s[i + 1] - s[i - 59]) / 60); rg = math.sqrt(s[i + 1] - s[i])
    return 1 if sg >= .09 and rg >= .2 else -1 if sg <= .02 and rg <= .02 else 0


def pindai(cache):
    """{pola: {"kini": [...], "lalu": [(tanggal, kode, benar)]}} untuk 60 hari bursa terakhir"""
    ih = [x for x in json.load(open(os.path.join(cache, "IHSG_15th.json"))) if x.get("c")]; T = [x["t"] for x in ih]; akhir = T[-1]; aw = T[-N60 - 26]
    sek = {r["kode"]: r["sektor"] for r in csv.DictReader(open(os.path.join(F, "daftar_emiten.csv"), encoding="utf-8"))}; Q = {k: {"kini": [], "lalu": []} for k in ("radar", "tenang", "ara", "arb", "arb_dalam", "ipo", "lepas", "pantul", "energi", "ihsg", "luas")}
    naik = {}

    def catat_ipo(k, b):
        b = [x for x in b if x["t"] <= akhir]; i = ipo_lepas(b)
        if i and b[i]["t"] >= aw:
            if b[i]["t"] == akhir:
                Q["ipo"]["kini"].append((k, b[i]["c"] / b[i - 1]["c"] - 1))
            elif len(b) > i + 5:
                Q["ipo"]["lalu"].append((b[i]["t"], k, min(min(y.get("l") or 9e9, y["c"]) for y in b[i + 1:i + 6]) <= b[i]["c"] * .95))
    for k, b in ipo_muda(cache).items():
        catat_ipo(k, b)
    for p in glob.glob(os.path.join(cache, "*_15th.json")):
        k = os.path.basename(p)[:-10]
        if k == "IHSG":
            continue
        try:
            b = [x for x in json.load(open(p)) if x.get("c")]; baru = len(b) < 250; b = b if baru else b[-190:]
        except Exception:
            continue
        if baru and b and b[0]["t"] >= "2025-12":
            catat_ipo(k, b)
        s = [0.0, 0.0]
        for j in range(1, len(b)):
            q = b[j - 1]["c"]; s.append(s[-1] + math.log(max(b[j].get("h") or 0, b[j]["c"], q) / min(b[j].get("l") or 9e9, b[j]["c"], q)) ** 2)
        for i in range(max(61, bisect.bisect_left([x["t"] for x in b], aw)), len(b)):
            x = b[i]
            if not x.get("v") or nilai_tr(b, i) < 1e9:
                continue
            c = x["c"]; q = naik.setdefault(x["t"], [0, 0]); q[0] += 1; q[1] += c > b[i - 1]["c"]; z = kunci(b, i); kini = x["t"] == akhir; sah = lambda n: len(b) > i + n and all(abs(b[j]["c"] / b[j - 1]["c"] - 1) < .36 for j in range(i + 1, i + n + 1))
            rd = radar(s, i) if abs(c / b[i - 1]["c"] - 1) < .36 else 0
            if rd:
                n = "radar" if rd > 0 else "tenang"
                if kini:
                    Q[n]["kini"].append((k, c / b[i - 1]["c"] - 1))
                elif sah(1) and b[i + 1].get("v"):
                    y = b[i + 1]; m = max(max(y.get("h") or 0, y["c"]) / c - 1, 1 - min(y.get("l") or 9e9, y["c"]) / c); Q[n]["lalu"].append((x["t"], k, m >= .05 if rd > 0 else m < .03))
            if z:
                n = "ara" if z > 0 else "arb"
                if kini:
                    Q[n]["kini"].append((k, c / b[i - 1]["c"] - 1))
                elif sah(1) and b[i + 1].get("v"):
                    y = b[i + 1]; Q[n]["lalu"].append((x["t"], k, max(y.get("h") or 0, y["c"]) >= c * 1.02 if z > 0 else min(y.get("l") or 9e9, y["c"]) <= c * .98))
            if z < 0 and arb_dalam(b, i):
                if kini:
                    Q["arb_dalam"]["kini"].append((k, c / b[i - 1]["c"] - 1))
                elif sah(1) and b[i + 1].get("v"):
                    Q["arb_dalam"]["lalu"].append((x["t"], k, min(b[i + 1].get("l") or 9e9, b[i + 1]["c"]) <= c * .95))
            if not z and c < b[i - 1]["c"] and kunci(b, i - 1) == 1:
                if kini:
                    Q["lepas"]["kini"].append((k, c / b[i - 1]["c"] - 1))
                elif sah(5):
                    Q["lepas"]["lalu"].append((x["t"], k, min(min(y.get("l") or 9e9, y["c"]) for y in b[i + 1:i + 6]) <= c * .95))
            if c / b[i - 5]["c"] - 1 <= -.15 and all(abs(b[j]["c"] / b[j - 1]["c"] - 1) < .36 for j in range(i - 4, i + 1)):
                if kini:
                    Q["pantul"]["kini"].append((k, c / b[i - 5]["c"] - 1))
                elif sah(21):
                    m = b[i + 1]["c"]; Q["pantul"]["lalu"].append((x["t"], k, max(max(y.get("h") or 0, y["c"]) for y in b[i + 2:i + 22]) >= m * 1.08))
            v5, v60 = sum(y.get("v") or 0 for y in b[i - 4:i + 1]) / 5, sum(y.get("v") or 0 for y in b[i - 59:i + 1]) / 60
            if sek.get(k) == "Energy" and c / b[i - 60]["c"] - 1 >= .5 and v5 >= 2 * v60:
                if kini:
                    Q["energi"]["kini"].append((k, c / b[i - 60]["c"] - 1))
                elif sah(21):
                    m = b[i + 1]["c"]; Q["energi"]["lalu"].append((x["t"], k, max(max(y.get("h") or 0, y["c"]) for y in b[i + 2:i + 22]) >= m * 1.05))
    c = [x["c"] for x in ih]
    for i in range(len(ih) - N60 - 61, len(ih)):
        r = c[i] / c[i - 1] - 1
        if r >= .018:
            if i == len(ih) - 1:
                Q["ihsg"]["kini"].append(("IHSG", r))
            elif i + 20 < len(ih):
                Q["ihsg"]["lalu"].append((T[i], "IHSG", c[i + 20] > c[i]))
        n = naik.get(T[i])
        if n and n[0] >= 50 and n[1] / n[0] <= .192:
            if i == len(ih) - 1:
                Q["luas"]["kini"].append(("IHSG", n[1] / n[0]))
            elif i + 60 < len(ih):
                Q["luas"]["lalu"].append((T[i], "IHSG", c[i + 60] > c[i]))
    return akhir, T[-N60 - 1], Q


e = html.escape
pc = lambda v, d=1: f"{100 * v:+.{d}f}%".replace(".", ",").replace("-", "−")
# nama, arti, uji, biasa, status
POLA = [("gerak", "Batas gerak harga besok (semua saham likuid)", "besok harga tertinggi dan terendah tetap di dalam batas yang tertulis di kartu saham", "90 tiap tahun 2022–2026 (tiap sisi 95); 321 ribu pengamatan", "sasaran 90", "terbukti", "batas"),
        ("radar", "Radar gerak besar: gejolak tinggi dan hari ini rentangnya ≥ 22%", "besok sempat bergerak ≥ 5% dari harga tutup, ke atas ATAU ke bawah (58 naik, 60 turun, 27 dua-duanya)", "harga resmi BEI: 94 / 90 / 91 (4.627 kejadian), tiap tahun 88–95", "26 / 22 / 28", "terbukti", "batas"),
        ("tenang", "Saham tenang: gejolak rendah dan hari ini rentangnya ≤ 2%", "besok tidak bergerak sampai 3% ke atas maupun ke bawah", "harga resmi BEI: 95 / 96 / 96 (12.134 kejadian), tiap tahun 93–97", "49 / 55 / 48", "terbukti", "batas"),
        ("ara", "Tutup terkunci di batas atas (ARA)", "besok sempat ≥ 2% lebih tinggi daripada harga tutup", '97 / 94 / 93; harga resmi BEI 95 (1.723 kejadian); dari harga buka besok arahnya sudah habis (<a href="#dibuka">lihat</a>)', "55 / 60 / 57", "terbukti", "naik"),
        ("arb", "Tutup terkunci di batas bawah (ARB)", "besok sempat ≥ 2% lebih rendah daripada harga tutup", 'harga resmi BEI 2020–2026: 94 (8.816 kejadian), tiap tahun 90–98; dari harga buka besok arahnya sudah habis (<a href="#dibuka">lihat</a>)', "50", "terbukti", "turun"),
        ("arb_dalam", "ARB dengan volume ≤ 0,3 kali biasa, atau sudah 3 hari ARB beruntun (harga ≥ Rp124)", "besok sempat ≥ 5% lebih rendah daripada harga tutup", 'harga resmi BEI: 94 / 94 / 93 (2.007 kejadian); dari harga buka besok arahnya sudah habis (<a href="#dibuka">lihat</a>)', "ARB lain 78 / 76 / 84", "terbukti", "turun"),
        ("ipo", "Saham IPO baru: hari pertama tidak lagi terkunci ARA", "dalam 5 hari sempat ≥ 5% lebih rendah daripada harga tutup", "harga resmi BEI: 89 / 88 / 91 (233 saham); bila hari itu tutup turun 98 / 92 / 92. Dalam 20 hari sempat ≥ 10% lebih rendah: 83 / 81 / 81 (biasa 37 / 46 / 50)", "60 (saham sama, hari lain)", "calon", "turun"),
        ("lonjakan", "Naik ≥ 7% dengan volume ≥ 5 kali", "dalam 10 hari ada harga 2% di bawah harga buka besok", "92 / 94 / 96", "78", "terbukti", "turun"),
        ("calon", "Naik ≥ 15% sehari, volume < 5 kali", "dalam 10 hari ada harga 2% di bawah harga buka besok", "94 / 90 / 95", "82 / 86 / 87", "calon", "turun"),
        ("lepas", "Kemarin ARA, hari ini tutup turun", "dalam 5 hari sempat ≥ 5% lebih rendah daripada harga tutup", 'harga resmi BEI: 79 / 83 / 81 (727 kejadian; 2020–21 / 2022–23 / 2024–26); dari harga buka besok arahnya sudah habis (<a href="#dibuka">lihat</a>)', "39 / 37 / 46", "calon", "turun"),
        ("pantul", "Jatuh ≥ 15% dalam 5 hari", "dalam 20 hari sempat +8%", "73", "63", "pembanding", "naik"),
        ("energi", "Saham energi naik ≥ 50% dalam 60 hari dan volume ≥ 2 kali", "dalam 20 hari sempat +5%", "93 / 83 / 89", "52 / 67 / 63", "pembanding", "naik"),
        ("ihsg", "IHSG naik ≥ 1,8% dalam sehari", "20 hari kemudian IHSG lebih tinggi", "80 / 73 / 67 (hanya 38 kejadian)", "60 / 57 / 54", "pembanding", "naik"),
        ("luas", "Hanya ≤ 19% saham naik dalam sehari (panik)", "60 hari kemudian IHSG lebih tinggi", "71 / 73 / 67 (hanya 40 kejadian)", "56 / 62 / 53", "pembanding", "naik")]
# hasil di harga sebelum 2011 yang tidak pernah dipakai mencari pola (PROTOKOL_buta.txt): (lulus True/False/None = sampel kecil, teks)
BUTA = {"radar": (True, "90 (biasa 20), 448 kejadian"), "tenang": (True, "94 (biasa 52), 2.011 kejadian"), "gerak": (True, "95,0 / 95,0 tiap sisi, 2001–2010"), "ara": (True, "84 (biasa 44), 58 kejadian; hanya 38 dari 8 kejadian pada 2000–2005"), "arb": (None, "70, hanya 10 kejadian"), "arb_dalam": (None, "60, hanya 5 kejadian"),
        "ipo": (False, "78 (biasa 41), 95 saham IPO 2011–2019; 2 poin di bawah syarat"), "lonjakan": (True, "86 (biasa 74), 446 kejadian"), "calon": (True, "92 (biasa 82), 247 kejadian; lulus tipis"), "lepas": (None, "58, hanya 26 kejadian"),
        "pantul": (False, "69 (biasa 48), 2.011 kejadian; di bawah 80 tetapi jauh di atas biasa"), "energi": (False, "76 (biasa 73), 266 kejadian"), "ihsg": (False, "66 (biasa 56), 404 kejadian 1990–2010"), "luas": (None, "belum diuji")}
MATI = [("Buka anjlok ≤ −5% lalu naik", "tampak 78 / 80 / 62", "Harga pembukaan Yahoo salah. Dengan harga resmi BEI hanya 38."),
        ("Asing memborong saham besar yang jatuh", "62", "Saat asing justru menjual pun 57; jadi bukan karena asing."),
        ("Laba kuartal naik 20–50%, 5 hari kemudian", "55 / 63", "Baru 85 laporan. Diuji lagi pada musim laporan Maret–April 2027."),
        ("Mesin belajar 30 ciri, paling yakin: sempat +5% dalam 10 hari", "78 / 78", "Saham yang sama bergejolaknya sudah 71."),
        ("Mesin belajar, paling yakin: besok turun", "62 / 63", "Biasa 54 / 50; tidak cukup kuat."),
        ("Kemiripan bentuk grafik dengan masa lalu", "43–60", "Setara tebakan."),
        ("Komoditas dunia bergerak tajam 5–60 hari, saham menyusul", "0 dari 2.362 lolos", "Sama dengan kebetulan."),
        ("Antre beli jauh di bawah harga (1–3 kali gejolak), jual di tutup atau +3%", "35–49 / 50–72", "Sering kena target kecil, tetapi rata-rata tetap rugi. Harga murah hari itu biasanya ada sebabnya."),
        ("Beli sesudah pemecahan saham (stock split)", "31–43", "36 kejadian; sesudah pemecahan justru lebih sering turun, tetapi belum cukup kuat."),
        ("Kalah dari IHSG 5 hari sesudah tanggal ex dividen ≥ 5%", "70 / 75 / 62", "Biasa 50 / 56 / 51. Masa terakhir melemah menjadi 62, di bawah syarat 70."),
        ("Banyak saham ARA atau ARB sekaligus, IHSG sesudahnya", "setara biasa", "Jumlah saham terkunci tidak memberi petunjuk arah IHSG."),
        ("Pasar dunia turun selama libur panjang bursa, IHSG menyusul turun", "67 dari 12 libur", "Searah, tetapi kejadiannya terlalu sedikit."),
        ("Jumlah saham bertambah tanpa rights issue (private placement, waran): kalah dari pasar 60 hari", "63 / 74 / 63", "Biasa 64 / 54 / 62. Hanya kuat di satu masa."),
        ("Lonjakan ≥ 7% dipertajam agar sempat −5%, −10%, atau −15% dalam 10 hari", "0 gabungan lolos", "12 ciri diuji berpasangan. Dasarnya sudah 74 / 78 / 80 untuk −5%."),
        ("Batas gerak 20 hari", "93–97, lalu 86 pada 2026", "Batas bawah tertembus saat pasar jatuh panjang; yang dipakai hanya besok dan 5 hari."),
        ("Buka jauh di atas atau di bawah harga kemarin, lalu kembali menutup celahnya hari itu", "17–66", "Harga buka resmi BEI. Makin besar celahnya makin jarang tertutup; tidak ada yang mencapai 80."),
        ("Sesudah terkunci ARA, besok terkunci ARA lagi", "19 / 17 / 21", "Sesudah ARB: 29 / 30 / 34, naik menjadi 74 / 61 / 66 bila sudah 5 hari beruntun. Belum 80."),
        ("IHSG sudah jatuh 40% dari puncak: 12 bulan kemudian lebih tinggi", "2 dari 4", "1990 dan 1997 masih turun; 2008 dan 2020 naik lebih dari 50%. Terlalu sedikit untuk aturan."),
        ("Saham 6–12 bulan: 10 ciri harga dan transaksi, tunggal dan berpasangan", "0 dari 520 lolos", "Terbaik: transaksi menyusut, 250 hari kemudian kalah dari IHSG 68 / 69 / 67 (biasa 63)."),
        ("Sektor terkuat 3–12 bulan terus menang", "38–79", "Berubah-ubah antar masa."),
        ("Ukuran transaksi membesar 3–5 kali saat harga diam (tanda pemain besar?)", "setara biasa", "3.786 kejadian. Bila harga naik ≥ 5% tetapi ukuran transaksinya kecil, besok sempat −2% pada 72 / 71 / 72 (biasa 55 / 56 / 58): di bawah syarat."),
        ("Ditutup di harga antrean jual dengan jarak antrean lebar: besok sempat −2%", "65 / 58 / 65", "Biasa 43 / 38 / 45. Wajar karena antreannya renggang; belum 80."),
        ("Anak usaha melonjak, induk yang diam menyusul (dan sebaliknya)", "setara biasa", "Sekitar 50 pasangan, 3.386 kejadian."),
        ("Bulan purnama dan bulan baru", "49–61", "Pembanding konyol, sengaja diuji. IHSG setara biasa, seperti seharusnya."),
        ("Sesudah lonjakan, ARA, ARB, atau naik 2 kali lipat: kalah dari IHSG 3–12 bulan kemudian", "50–85", "Bergantung masanya. Kuat pada 2022–2023, tetapi hampir setara biasa pada masa lain."),
        ("Saham paling tenang tidak pernah turun 30% dalam 6 bulan", "91 / 77 / 96", "Bagus kecuali saat krisis: yang dibeli pada 2020 hanya 24."),
        ("Saham bangun dari Rp50: besok sempat +2%", "65 / 53 / 71", "Jauh di atas biasa (26 / 21 / 44), tetapi belum 80 dan sulit diperjualbelikan."),
        ("Satu saham grup konglomerat melonjak, saudaranya menyusul", "setara biasa", "10 grup diuji; saudaranya tidak ikut naik di hari-hari berikutnya."),
        ("Harga pasar nego jauh di atas atau di bawah harga pasar", "setara biasa", "Tidak memberi petunjuk arah."),
        ("Pasangan saham sesektor yang renggang", "2 pola lolos awal", "Tidak terbukti di masa ketiga.")]


def tautan(k):
    return f"<a href=emiten/{e(k)}.html>{e(k)}</a>" if os.path.exists(os.path.join(H, "emiten", k + ".html")) else e(k)


def kotak_batas(z, x, k, dalam=False):
    atas = z > 0; w = "#3fb950" if atas else "#f85149"
    isi = ("Dalam harga resmi BEI 2020–2026, besoknya harga sempat <b>2% lebih tinggi pada 95 dari 100 kejadian</b> (hari biasa 44) dan harga buka rata-rata 7% lebih tinggi. Tetapi sesudah dibuka, harga rata-rata turun 2,7% sampai penutupan. "
           "Artinya untuk yang sudah memegang: besok biasanya ada harga lebih tinggi, dan paling sering di sekitar pembukaan. Untuk yang belum punya: membeli di harga buka besok lebih sering merugi pada hari itu. <b>Cek antrean jual di aplikasi sekuritas:</b> angka ini hanya berlaku bila antrean jual kosong."
           if atas else "Dalam harga resmi BEI 2020–2026, besoknya harga sempat <b>2% lebih rendah pada 94 dari 100 kejadian</b> (hari biasa 50). Artinya mengantre beli di harga batas bawah hari ini hampir selalu terlalu cepat. "
           "Hati-hati: selama terkunci, hampir tidak ada pembeli, jadi saham sulit dijual. <b>Cek antrean beli di aplikasi sekuritas:</b> bila masih ada pembeli, angkanya turun menjadi sekitar 75.")
    if dalam:
        isi += " <b>Hari ini juga memenuhi syarat ARB lanjutan</b> (volume sangat tipis atau sudah 3 hari ARB beruntun): besoknya sempat 5% lebih rendah pada 94 dari 100 kejadian."
    return (f'<div class="kotak" id="batas" style="border-color:{w}"><h3 style="color:{w}">Terkunci di batas {"atas (ARA)" if atas else "bawah (ARB)"}</h3><p>Pada {x["t"]} saham ini ditutup {pc(x["r"])}, di batas harian bursa. {isi}</p>'
            '<p class="redup">Ini frekuensi masa lalu, bukan kepastian dan bukan saran. <a href="../pembanding.html">Lihat rapor pola</a></p></div>')


rp = lambda v: f"Rp{v:,.0f}".replace(",", ".")


def kotak_gerak(x, w, papan):
    """x = baris terakhir batas_gerak, w = [atas1, bawah1, atas5, bawah5]; besok dijepit batas auto-reject bursa, dibulatkan ke fraksi harga"""
    t, c = x[0], x[1]; khusus = papan in ("Pemantauan Khusus", "Akselerasi"); ba, bb = (.10, .10) if khusus else (batas(c, t, True), batas(c, t, False))
    naik = lambda v: math.ceil(v / fraksi(v) - 1e-9) * fraksi(v); turun = lambda v: math.floor(v / fraksi(v) + 1e-9) * fraksi(v)
    a1, b1 = min(naik(w[0]), turun(c * (1 + ba))), max(turun(w[1]), naik(c * (1 - bb))); a5, b5 = naik(w[2]), turun(w[3])
    return (f'<div class="kotak" id="gerak"><h3>Batas gerak harga</h3><p>Dari harga tutup {rp(c)} ({t}):</p>'
            f'<p><b>Hari bursa berikutnya:</b> 95 dari 100 kali harga tertinggi tidak melewati <b class="pos">{rp(a1)}</b> ({pc(a1 / c - 1, 0)}), dan 95 dari 100 kali harga terendah tidak lebih rendah dari <b class="neg">{rp(b1)}</b> ({pc(b1 / c - 1, 0)}).<br>'
            f'<b>5 hari bursa ke depan:</b> tidak melewati {rp(a5)} ({pc(a5 / c - 1, 0)}), tidak lebih rendah dari {rp(b5)} ({pc(b5 / c - 1, 0)}).</p>'
            '<p class="redup">Ini batas jauhnya gerak, bukan ramalan arah dan bukan target harga. Order jual di atas batas atas atau order beli di bawah batas bawah jarang kena besok. Di uji 2022–2026 ketepatannya per tahun 94–96 untuk besok dan 92–97 untuk 5 hari, tetapi saat pasar jatuh serentak batas bawah lebih sering tertembus: pada bulan terburuk 88 (besok) dan 79 (5 hari). '
            'Pembagian dividen, rights issue, atau pemecahan saham mengubah harga di luar hitungan ini. <a href="../pembanding.html">Rapor</a></p></div>')


def kotak_rights(r):
    return (f'<div class="kotak" style="border-color:#d29922"><h3 style="color:#d29922">Rights issue: tanggal ex {r["tanggal_ex"]}</h3><p>Dari 62 rights issue 2020–2026, 79 dari 100 saham kalah dari IHSG dalam 5 hari sesudah tanggal ex, nilai tengah −8,1%. '
            f'Jadwal dari <a href="{e(r["sumber"])}">berita</a> dan bisa berubah. Sampelnya kecil dan ini bukan saran. <a href="../pembanding.html#rights">Rincian</a></p></div>')


def kotak_indeks(r, T):
    """saham yang dikeluarkan/diturunkan dari MSCI/FTSE (indeks_msci.csv, PROTOKOL_gabungan.txt GB)"""
    e_, t = r["efektif"], T[-1]; ju = f'{"Turun kelas di" if r["arah"] == "turun" else "Dikeluarkan dari"} indeks {r["indeks"]}'; tg = lambda s: f"{s[8:]}-{s[5:7]}-{s[:4]}"
    if t < e_:
        s = f'Diumumkan {tg(r["umum"])}, berlaku sesudah penutupan {tg(e_)}. Dalam 56 kejadian 2025–2026, dari pengumuman sampai hari berlaku <b>84 dari 100 saham kalah dari IHSG</b> (saham biasa 60), nilai tengah −9%.'
    else:
        s = f'Berlaku sesudah penutupan {tg(e_)}. Dalam 51 kejadian, 5 hari sesudahnya <b>76 dari 100 saham lebih baik daripada IHSG</b> (saham biasa 43), nilai tengah +3,6%.'
    return f'<div class="kotak" id="indeks"><h3 class="turun">{ju}</h3><p>{s} Dana yang meniru indeks terpaksa menjual, jadi harganya bisa bergerak tanpa hubungan dengan bisnisnya.</p><p class="redup">Baru 7 tanggal peninjauan, jadi statusnya calon. Bukan saran. <a href="../pembanding.html#indeks">Hasil uji</a> · <a href="{r["sumber"]}">sumber</a></p></div>'


def awas_gerak(b, i, ex):
    """batas 95% tidak berlaku sesudah kejadian besar (PROTOKOL_untung.txt EC)"""
    z = kunci(b, i); g = b[i]["c"] / b[i - 1]["c"] - 1; v = sum(x.get("v") or 0 for x in b[i - 19:i + 1]) / 20
    s = ("terkunci ARA", 61, 89) if z > 0 else ("terkunci ARB", 96, 84) if z < 0 else ("melonjak dengan volume besar", 82, 88) if .07 <= g < .36 and v and (b[i].get("v") or 0) >= 5 * v else ("ex rights issue", 98, 85) if ex == b[i]["t"] else None
    return f'<div class="kotak"><h3 class="turun">Awas: batas gerak di bawah kurang bisa dipegang</h3><p>Hari ini saham ini {s[0]}. Sesudah kejadian seperti ini, besok harga tetap di bawah batas atas hanya pada <b>{s[1]} dari 100</b> kejadian, dan di atas batas bawah pada <b>{s[2]} dari 100</b> (hari biasa 95).</p></div>' if s else ""


def kartu(cache, BG=None):
    n = 0; T = [x["t"] for x in json.load(open(os.path.join(cache, "IHSG_15th.json"))) if x.get("c")]; aw = T[-11]      # kotak tampil sejak terjadwal sampai 10 hari bursa sesudah ex
    RI = {r["kode"]: r for r in csv.DictReader(open(os.path.join(F, "rights.csv"), encoding="utf-8")) if r["status"] == "jadwal" and r["tanggal_ex"] >= aw}
    PP = {r["kode"]: r["papan"] for r in csv.DictReader(open(os.path.join(F, "daftar_emiten.csv"), encoding="utf-8"))}
    IX = {r["kode"]: r for r in csv.DictReader(open(os.path.join(F, "indeks_msci.csv"), encoding="utf-8")) if r["arah"] != "masuk" and r["umum"] <= T[-1] and r["efektif"] >= T[-6]}      # sampai 5 hari bursa sesudah berlaku
    for p in glob.glob(os.path.join(H, "emiten", "*.html")):
        h = open(p, encoding="utf-8").read(); k = os.path.basename(p)[:-5]
        if "<!--BATAS-->" not in h:
            continue
        isi = aw_g = ""
        try:
            b = [x for x in json.load(open(os.path.join(cache, k + "_15th.json"))) if x.get("c")][-62:]; z = kunci(b, len(b) - 1) if len(b) > 60 and nilai_tr(b, len(b) - 1) >= 1e9 else 0
            if z:
                isi = kotak_batas(z, {"t": b[-1]["t"], "r": b[-1]["c"] / b[-2]["c"] - 1}, k, z < 0 and arb_dalam(b, len(b) - 1)); n += 1
            aw_g = awas_gerak(b, len(b) - 1, RI.get(k, {}).get("tanggal_ex")) if len(b) > 30 else ""
        except Exception:
            pass
        if k in IX:
            isi += kotak_indeks(IX[k], T); n += 1
        if k in RI:
            isi += kotak_rights(RI[k]); n += 1
        if BG and k in BG[1] and BG[1][k][0] == T[-1]:
            w = BGR.batas_saham(BG[0], BG[1][k])
            if w:
                isi += aw_g + kotak_gerak(BG[1][k], w, PP.get(k, ""))
        with open(p, "w", encoding="utf-8") as f:
            f.write(h.replace("<!--BATAS-->", isi))
    return n


def efek(cache):
    D = {}
    def muat(k):
        if k not in D:
            try:
                b = [(x["t"], x["c"]) for x in json.load(open(os.path.join(cache, k + "_15th.json"))) if x.get("c")]
            except Exception:
                b = []
            D[k] = ([x[0] for x in b], [x[1] for x in b])
        return D[k]
    T, _ = muat("IHSG")
    def gerak(k, t, a, z):
        X, c = muat(k); i = bisect.bisect_left(T, t)
        if i + z >= len(T) or not X:
            return None
        u, v = bisect.bisect_right(X, T[i + a - 1]) - 1, bisect.bisect_right(X, T[i + z]) - 1
        return c[v] / c[u] - 1 if u >= 0 and X[u] >= T[max(0, i - 15)] else None
    o = []
    for r in csv.DictReader(open(os.path.join(F, "aturan_pemerintah.csv"), encoding="utf-8")):
        w = []
        for a, z in ((0, 0), (1, 5), (1, 20), (1, 60)):
            ih = gerak("IHSG", r["tanggal"], a, z); q = [x for x in (gerak(k, r["tanggal"], a, z) for k in r["saham"].split()) if x is not None]; w.append(None if ih is None or not q else st.fmean(q) - (0 if r["saham"] == "IHSG" else ih))
        o.append((r, w))
    return o


def ipo_anak(cache):
    """saham induk di sekitar hari catat anak usahanya, dikurangi IHSG, dividen ditambahkan"""
    ih = [(x["t"], x["c"]) for x in json.load(open(os.path.join(cache, "IHSG_15th.json"))) if x.get("c")]; T = [x[0] for x in ih]; I = [x[1] for x in ih]; o = []
    for r in csv.DictReader(open(os.path.join(F, "ipo_anak.csv"), encoding="utf-8")):
        try:
            b = [(x["t"], x["c"]) for x in json.load(open(os.path.join(cache, r["induk"] + "_15th.json"))) if x.get("c")]
        except Exception:
            continue
        try:
            dv = [(d[0], float(d[1])) for d in json.load(open(os.path.join(cache, r["induk"] + "_div.json")))]
        except Exception:
            dv = []
        X = [x[0] for x in b]; tr = [1.0]
        for i in range(1, len(b)):
            tr.append(tr[-1] * (b[i][1] + sum(v for t, v in dv if X[i - 1] < t <= X[i])) / b[i - 1][1])
        z = bisect.bisect_left(T, r["tanggal"]); w = []
        for a, n in JI:
            u, v = z + a - 1, z + n; ok = u >= 0 and v < len(T) and X[0] <= T[u]
            w.append(tr[bisect.bisect_right(X, T[v]) - 1] / tr[bisect.bisect_right(X, T[u]) - 1] - I[v] / I[u] if ok else None)
        o.append((r, w))
    return o


JI = ((-60, -21), (-20, -1), (0, 0), (1, 5), (1, 20), (1, 60)); NI = ("60–21 hari sebelum (masa rumor)", "20 hari terakhir", "Hari catat", "5 hari sesudah", "20 hari sesudah", "60 hari sesudah"); BI = (45, 45, 46, 46, 45, 45)


def bagian_ipo(cache, ang):
    R = [x for x in ipo_anak(cache) if x[1][2] is not None or x[0]["tanggal"] >= MULAI]; L = [x for x in R if x[0]["tanggal"] < MULAI]; B = [x for x in R if x[0]["tanggal"] >= MULAI]; m = []
    for j, n in enumerate(NI):
        q = [w[j] for _, w in L if w[j] is not None]; q2 = [w[j] for _, w in B if w[j] is not None]
        m.append(f'<tr><td class="ki">{n}</td><td data-l="Naik">{100 * sum(x > 0 for x in q) / len(q):.0f}%</td><td data-l="Biasa">{BI[j]}%</td><td data-l="Nilai tengah" class="{"pos" if st.median(q) > 0 else "neg"}">{pc(st.median(q))}</td><td data-l="Sejak dikunci">{f"{sum(x > 0 for x in q2)} dari {len(q2)} naik" if q2 else "belum ada"}</td></tr>')
    ren = "".join(f'<li><b>{tautan(r["induk"])}</b>: {e(r["anak"])}. {e(r["status"])}. <a href="{e(r["sumber"])}">berita</a></li>' for r in csv.DictReader(open(os.path.join(F, "rencana_ipo_anak.csv"), encoding="utf-8")))
    return ('<div class="kotak" id="ipo"><h3>Anak usaha masuk bursa: apa yang terjadi pada saham induk</h3>'
            f'<p><b>Naik saat rumor, melemah saat jadi kenyataan.</b> Dari {len(L)} IPO anak usaha sejak 2013, saham induk lebih sering mengalahkan IHSG sebelum hari catat, lalu lebih sering kalah sesudahnya.</p>'
            '<div class="gulir"><table class="at"><tr><th class="ki">Waktu terhadap hari catat anak</th><th>Induk mengalahkan IHSG</th><th>Hari biasa</th><th>Nilai tengah</th><th>Sejak dikunci</th></tr>' + "".join(m) + '</table></div>'
            f'<p><b>Rencana yang diketahui dari berita:</b></p><ul>{ren}</ul>'
            '<p class="redup">Belum tentu terjadi. Masa rumor hanya bisa ditandai sesudah tanggal IPO diketahui, dan rumor yang batal tidak ada di hitungan ini, jadi kenaikan sebelum IPO tampak lebih mudah daripada kenyataannya. Pelemahan sesudah hari catat lebih bisa dipegang karena tanggalnya pasti. Kejadiannya sedikit; bukan saran.</p>'
            '<details><summary>Semua IPO anak usaha</summary><div class="gulir"><table class="at"><tr><th class="ki">Hari catat</th><th class="ki">Induk ← anak</th><th>60–21 sebelum</th><th>20 sebelum</th><th>Hari catat</th><th>+5</th><th>+20</th><th>+60</th></tr>'
            + "".join(f'<tr><td class="ki">{r["tanggal"]}</td><td class="ki">{e(r["induk"])} ← {e(r["anak"])}{" (afiliasi)" if r["hubungan"] != "anak" else ""}</td>' + "".join(ang(x) for x in w) + '</tr>' for r, w in R[::-1]) + '</table></div></details></div>')


def rights(cache):
    """gerak 5 dan 10 hari sesudah hari ex rights issue (dari TUTUP hari ex), dikurangi IHSG"""
    ih = [(x["t"], x["c"]) for x in json.load(open(os.path.join(cache, "IHSG_15th.json"))) if x.get("c")]; T = [x[0] for x in ih]; I = [x[1] for x in ih]; o = []
    for r in csv.DictReader(open(os.path.join(F, "rights.csv"), encoding="utf-8")):
        w = [None, None]; z = bisect.bisect_left(T, r["tanggal_ex"])
        try:
            b = [(x["t"], x["c"]) for x in json.load(open(os.path.join(cache, r["kode"] + "_15th.json"))) if x.get("c")]; X = [x[0] for x in b]
            for j, n in enumerate((5, 10)):
                if z + n < len(T) and X[0] <= T[z]:
                    u, v = b[bisect.bisect_right(X, T[z]) - 1][1], b[bisect.bisect_right(X, T[z + n]) - 1][1]
                    w[j] = v / u - I[z + n] / I[z] if abs(v / u - 1) < .8 else None
        except Exception:
            pass
        o.append((r, w))
    return o


def bagian_rights(cache, ang, akhir):
    R = rights(cache); J = [x for x in R if x[0]["status"] == "jadwal"]; q = [w[0] for r, w in J if w[0] is not None]
    baris = "".join(f'<tr><td class="ki">{r["tanggal_ex"]}</td><td class="ki"><b>{tautan(r["kode"])}</b> <a href="{e(r["sumber"])}">berita</a></td>{ang(w[0])}{ang(w[1])}</tr>' for r, w in J)
    return ('<div class="kotak" id="rights"><h3>Rights issue: saham melemah sesudah tanggal ex</h3>'
            '<p>Dari 62 rights issue 2020–2026 (harga resmi BEI), <b>79 dari 100 saham kalah dari IHSG dalam 5 hari sesudah tanggal ex</b> (tanggal acak 55), nilai tengah −8,1%. Per masa: 71 / 82 / 83. Harga 2% lebih murah daripada tutup hari ex sempat muncul dalam 5 hari pada 94 dari 100. '
            'Sebabnya masuk akal: saham baru bertambah, dan sebagian pemegang menjual untuk menebus haknya.</p>'
            f'<div class="gulir"><table class="at"><tr><th class="ki">Tanggal ex</th><th class="ki">Saham</th><th>+5 hari</th><th>+10 hari</th></tr>{baris}</table></div>'
            f'<p><b>Rapor sejak dikunci:</b> ' + (f'{sum(x < 0 for x in q)} dari {len(q)} kalah dari IHSG' if q else "belum ada yang genap 5 hari") + '. Angka = saham dikurangi IHSG.</p>'
            '<p class="redup">Jadwal dari berita dan masih bisa berubah; cek pengumuman resmi di BEI. Hanya 17–24 kejadian per masa, di bawah syarat 30, jadi buktinya kuat tetapi sampelnya kecil. Pemegang saham yang tidak menebus haknya terdilusi; hitungan ini tidak memasukkan nilai haknya. Bukan saran.</p></div>')


def bagian_untung():
    """akurat belum tentu untung (PROTOKOL_untung.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="untung"><h3>Akurat belum tentu untung</h3><p>Data resmi BEI 2020–21 / 2022–23 / 2024–26, beli di harga rata-rata besoknya. Di BEI ritel tidak bisa mengambil untung dari harga turun, jadi pola turun dipakai untuk <b>tidak membeli</b> dan untuk <b>memikirkan keluar</b>.</p>'
            '<p><b>Contoh: saham jatuh ≥ 15%, dibeli, dijual saat +8% atau pada hari ke-20.</b> Untung pada 70 / 66 / 76 dari 100 kejadian, tetapi rata-rata bersihnya −2,6 / −2,6 / 0,0%. Banyak untung kecil habis oleh sedikit rugi besar (5% terburuk: −35 sampai −41%).</p>'
            '<p><b>Bila tetap dibeli atau dipegang 20 hari sesudah pola turun</b> (rata-rata, sebelum biaya):</p>'
            + tb(("Pola", "Hasil", "Saham likuid biasa"), (("ARB lanjutan", "−10,1 / −9,7 / −9,8%", "+3,2 / −0,1 / −0,3%"), ("Terkunci ARB", "−2,8 / −6,2 / −2,7%", "+2,9 / −0,4 / −0,1%"), ("Jatuh ≥ 15% dalam 5 hari", "−3,4 / −4,2 / −0,8%", "+3,5 / −0,1 / −0,6%")))
            + '<p><b>Sebagai tanda keluar:</b> sesudah ARB lanjutan, 45 dari 100 pemegang harus menunggu lebih dari sehari sampai ada pembeli. Bila baru bisa keluar saat itu, 20 hari berikutnya saham itu rata-rata +0,2 / −3,9 / −0,8%. Jadi sebagian besar kerugian sudah terjadi sebelum bisa keluar; tidak ada pola pendek yang lolos sebagai tanda keluar (untuk 3–12 bulan, MA200 di atas membantu).</p>'
            '<p class="redup">Per jam (215 saham, Des 2023–Des 2026): tidak ada jam yang harganya lebih baik secara berarti (beda kurang dari 0,1%), dan arah jam pertama tidak menentukan sisa hari. Bukan saran.</p></div>')


def bagian_gabungan():
    """aturan gabungan, indeks MSCI/FTSE, apakah fundamental dihargai (PROTOKOL_gabungan.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="gabungan"><h3>Aturan gabungan: hindari pola bahaya, keluar di bawah MA200</h3><p>Beli hanya bila 20 hari terakhir tanpa lonjakan, ARA, ARB, atau jatuh 15%, dan harga di atas MA200. Keluar sesudah tutup di bawah MA200. Paling lama setahun, sesudah biaya, mulai 2012–17 / 2018–21 / 2022–25:</p>'
            + tb(("Cara", "Rata-rata", "Nilai tengah", "10% terburuk", "Rugi > 30%"), (("Semua saham likuid, dipegang", "+3,6 / +8,0 / +6,9%", "−5,6 / −7,8 / −11,4%", "−43 / −51 / −51%", "20 / 26 / 27%"), ("<b>Aturan gabungan</b>", "+4,0 / +4,7 / +8,3%", "−4,8 / −5,5 / −4,7%", "−17 / −18 / −18%", "2 / 1 / 3%"), ("Pembanding: keluar pada hari acak", "+1,8 / +2,2 / +4,3%", "−1,3 / −2,1 / −1,3%", "−24 / −24 / −24%", "6 / 7 / 6%")))
            + '<p><b>Meredam rugi besar: ya. Menambah untung: tidak terbukti.</b> Lebih dari separuh transaksi tetap berakhir rugi kecil. Hampir semua manfaat datang dari MA200, bukan dari menghindari pola bahaya.</p>'
            '<p>Ditambah fundamental kuat (sejak April 2025 saja): rata-rata +13,7%, nilai tengah −1,6%, 10% terburuk −13%. Semua saham pada tanggal yang sama: +3,8%, −17,0%, −60%. Baru satu masa, jadi <b>calon</b>.</p></div>'
            '<div class="kotak" id="indeks"><h3>Pengaruh indeks MSCI dan FTSE</h3>'
            + tb(("Saham dikeluarkan atau turun kelas", "Kalah dari IHSG", "Saham likuid biasa", "Nilai tengah"), (("Hari pengumuman", "84%", "52%", "−2,5%"), ("Pengumuman sampai hari berlaku", "84%", "60%", "−9,3%"), ("5 hari sesudah berlaku", "24%", "57%", "+3,6%")))
            + '<p>56 kejadian pada 7 tanggal (2025–2026). Tertekan sejak diumumkan, lalu sering memantul sesudah dana indeks selesai menjual. Status: <b>calon</b>, karena tanggalnya baru sedikit. Saham yang masuk indeks naik pada hari pengumuman (nilai tengah +2,0%), sesudahnya tidak berpola.</p>'
            '<p><b>Yang masih menggantung:</b> MSCI mengusulkan Indonesia turun dari Emerging Market ke Standalone Market. Masukan diterima sampai 30 April 2027, keputusan paling lambat 30 Juni 2027 (<a href="https://english.kontan.co.id/news/msci-says-no-decision-made-on-indonesia-market-downgrade-proposal">Kontan</a>). FTSE menunda penambahan saham sampai setidaknya Maret 2027 (<a href="https://market.bisnis.com/read/20261114/7/2021285/ftse-tegaskan-ri-di-emerging-market-tunda-evaluasi-hingga-maret-2027">Bisnis.com</a>).</p></div>'
            '<div class="kotak" id="dihargai"><h3>Apakah fundamental masih dihargai?</h3>'
            + tb(("Nilai tengah saham likuid", "2 Jan–21 Des 2026", "15 Okt–21 Des 2026"), (("Kuat", "−24%", "−13%"), ("Baik", "−33%", "−15%"), ("Netral", "−49%", "−23%"), ("Lemah", "−55%", "−30%"), ("IHSG", "−41%", "−11%")))
            + '<p>Hampir semua ikut jatuh: sejak 15 Oktober 84 dari 100 saham berfundamental kuat turun. Tetapi yang kuat jatuh jauh lebih sedikit. Masa ketika fundamental benar-benar tidak dihargai justru pertengahan 2025: saham lemah mengungguli yang kuat sekitar 15 poin dalam 60 hari.</p>'
            '<p class="redup">Saham yang dihapus dari bursa tidak terhitung. Bukan saran.</p></div>')


def bagian_portofolio():
    """portofolio utuh skor pasar biasa (PROTOKOL_portofolio.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="portofolio"><h3>Portofolio utuh: skor pasar biasa, tunai saat tegang</h3><p>Status: skornya <b>calon kuat</b>; aturan tunainya hanya <b>pembanding</b>, peredam risiko (<a href="#jumlah">koreksi</a>). Tiap awal bulan pegang 20% saham likuid dengan skor teratas; bila pasar tegang, semuanya uang tunai. Sesudah biaya 0,3% tiap beli dan tiap jual:</p>'
            + tb(("Cara", "Apr 2004–2011", "2019–21", "2022–23", "2024–26", "Turun terdalam 2019–26"), (("<b>Aturan portofolio</b>", "+628%", "+10%", "+15%", "+52%", "−25%"), ("Semua saham likuid, tunai saat tegang", "+274%", "−15%", "−8%", "+23%", "−41%"), ("IHSG dipegang", "+405%", "+6%", "+11%", "−28%", "−46%")))
            + '<p>Mengalahkan semua portofolio acak yang dicoba. Skornya belajar dari 2012–2018, jadi 2004–2011 belum pernah dipakainya. Tetap di atas IHSG saat biaya dinaikkan menjadi 1% tiap sisi (+19%), saham murah dibuang (+78%), atau 10 penyumbang terbesar dibuang (+31%); IHSG −16%.</p>'
            '<p><b>Kelemahannya:</b></p><ul style="margin:4px 0 8px 18px;padding:0"><li>Hasil sangat bergantung pada tanggal transaksi: +92%, +21%, +80%, atau +171% bila digeser 0, 5, 10, atau 15 hari bursa.</li><li>Keunggulan terhadap IHSG belum meyakinkan secara statistik (t 1,5; syarat 2). Pada 2004–2007 hanya setara IHSG.</li><li>Sekitar 45% isinya berganti tiap bulan, dan isinya bisa 40–50 saham.</li></ul>'
            '<p><b>Diuji lagi dengan modal dibagi 4</b> (tiap bagian dibelanjakan pada tanggal berbeda, berjarak 5 hari bursa), supaya hasil tidak bergantung pada satu tanggal:</p>'
            + tb(("Cara", "Nov 2004–2011", "2019–2026", "Turun terdalam 2019–26"), (("<b>Modal dibagi 4</b>", "+348%", "+91%", "−34%"), ("Satu tanggal, terburuk sampai terbaik", "+195% s.d. +448%", "+21% s.d. +171%", "−25% s.d. −44%"), ("IHSG dipegang", "+324%", "−16%", "−46%")))
            + '<p>Membagi modal tidak menambah hasil rata-rata; gunanya mengurangi untung-untungan tanggal. Cara ini tetap kalah dari IHSG pada 2004–2007 (+159% lawan +205%) dan 2022–2023 (+6% lawan +11%), jadi statusnya tetap <b>calon kuat</b>.</p>'
            '<p><b>Saham hapus dan suspensi bukan penyebab keunggulannya.</b> Dengan data resmi BEI yang masih memuat saham itu (Maret 2021–2026), hasilnya +128% tanpa saham tersebut, +124% dengan saham tersebut, dan +123% bila semua saham yang berhenti diperdagangkan dianggap bernilai nol. IHSG −16%.</p>'
            '<p><b>Perubahan yang dicoba, tidak satu pun lolos:</b></p>'
            + tb(("Perubahan", "Menang dari 8 percobaan", "Hasil"), (("Jual saham yang jatuh 10% sehari", "5", "Pembanding: lebih baik dari keluar acak, tetapi tidak menambah untung secara konsisten"), ("Lepas hanya bila keluar dari 40% teratas", "5", "Pembanding: pergantian isi turun dari 46% ke 21% per bulan"), ("Jual saham yang baru melonjak", "1", "Gagal: lebih buruk daripada keluar acak"), ("Porsi besar untuk saham tenang", "0", "Gagal: lebih buruk daripada porsi acak")))
            + '<p>Artinya lonjakan adalah tanda jangan membeli di harga buka, tetapi <b>bukan tanda jual</b> bagi yang sudah memegang saham berskor tinggi.</p>'
            '<p class="redup">Arti "tegang" dipilih sesudah melihat 2019–2026, jadi bukti sebenarnya adalah catatan nyata sejak 24 Des 2026. <a href="skor_baru.html#biasa">Keadaan hari ini</a>. Bukan saran.</p></div>')


def bagian_terbawah():
    """ketepatan skor menurut ketatnya pilihan + data asing BEI di pasar biasa (PROTOKOL_terbawah.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="terbawah"><h3>Seberapa sering saham berskor rendah kalah?</h3><p>Dari 100 saham yang dibeli saat <b>pasar biasa</b>, sebanyak ini kalah dari IHSG dalam 60 hari bursa:</p>'
            + tb(("Kelompok", "2004–11", "2019–21", "2022–23", "2024–26"), (("<b>20% skor terbawah</b>", "65", "65", "73", "59"), ("Semua saham likuid", "58", "62", "64", "54"), ("Acak, gejolak setara", "58", "61", "65", "55"), ("20% skor teratas", "50", "55", "57", "52")))
            + '<p><b>Status: pembanding, belum lolos.</b> Skor terbawah lebih sering kalah di keempat masa, tetapi selisihnya hanya 3–9 poin; syaratnya 10 poin dan minimal 65 dari 100. Membuang 20% terbawah menambah 0,2–0,5% per 20 hari sebelum biaya, lebih baik daripada membuang saham secara acak di keempat masa. Pada 2022–2023, membuang saham paling bergejolak justru lebih baik.</p>'
            '<p><b>Dua hal yang perlu diingat:</b></p><ul style="margin:4px 0 8px 18px;padding:0"><li>Lebih dari separuh saham likuid kalah dari IHSG, dan yang skornya teratas pun kalah sekitar separuhnya. Keunggulan skor datang dari sebagian saham yang naik besar, jadi memilih satu atau dua saham saja bisa meleset.</li><li>Memilih lebih ketat (2% atau 5% teratas) tidak membuatnya lebih sering benar secara konsisten.</li></ul>'
            '<p>Aturan ini hanya untuk pasar biasa. Saat pasar tegang pada 2019–2021, saham skor terbawah justru memantul lebih tinggi daripada saham lain.</p>'
            '<p><b>Dana asing, jumlah transaksi, dan pasar nego (data BEI 2021–2026):</b> 0 dari 30 susunan lolos di pasar biasa. Yang terdekat, nilai per transaksi yang membesar, sebagian besar sudah tercakup dalam skor.</p>'
            '<p class="redup">Bukan saran jual atau beli.</p></div>')


def bagian_jumlah():
    """berapa saham perlu dipegang + kerapuhan aturan tunai (PROTOKOL_jumlah.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="jumlah"><h3>Berapa saham yang perlu dipegang?</h3><p>1.000 pemegang tiruan masing-masing memilih acak dari 20% skor teratas, 2019–2026, tunai saat pasar tegang, sesudah biaya:</p>'
            + tb(("Jumlah saham", "Mengalahkan IHSG", "Tetap rugi", "Hasil tengah", "10% paling sial"), (("1 saham", "46 dari 100", "60 dari 100", "−25%", "−83%"), ("3 saham", "71", "37", "+27%", "−50%"), ("5 saham", "82", "28", "+40%", "−36%"), ("10 saham", "91", "16", "+56%", "−15%"), ("20 saham", "98", "8", "+71%", "+5%")))
            + '<p>Dengan skor yang sama, satu saham lebih sering rugi daripada untung. <b>Dalam jendela 12 bulan, 20 saham pun hanya mengalahkan IHSG pada 57 dari 100</b> (saham likuid acak: 35). Pada 2004–2011 polanya lebih lemah: 5–20 saham mengalahkan IHSG pada 49–64 dari 100 di seluruh masa.</p>'
            '<h3>Koreksi: tunai saat tegang meredam, bukan menambah hasil</h3>'
            + tb(("Cara", "Hasil Nov 2004–2011", "Turun terdalam", "Hasil 2019–2026", "Turun terdalam"), (("Skor teratas, tidak pernah keluar", "+448%", "−45 s.d. −53%", "+107%", "−39 s.d. −44%"), ("<b>Skor teratas, tunai saat tegang</b>", "+307%", "−15 s.d. −32%", "+85%", "−23 s.d. −44%"), ("IHSG dipegang", "+310%", "−53 s.d. −58%", "−17%", "−42 s.d. −45%")))
            + '<p>Rata-rata 4 tanggal beli, penurunan dihitung per bulan. Aturan tunai mengurangi hasil di kedua masa karena ikut melewatkan pantulan. Dibanding keluar pada bulan acak, ia lebih baik daripada 93 dan 86 dari 100 percobaan (syarat 90 di keduanya). Pada IHSG 1991–2003, yang belum pernah dipakai menyusun aturan ini, 82 dari 100.</p>'
            '<p><b>Aturannya juga peka.</b> Dari 9 batas "tegang" yang dicoba, semuanya mengalahkan IHSG pada 2019–2026, tetapi hanya 3 pada 2004–2011. Jadi yang masih calon kuat adalah <b>skornya</b>; aturan tunai statusnya <b>pembanding</b> sebagai peredam risiko. Aturan yang dikunci tidak diganti supaya catatan nyatanya tetap jujur.</p>'
            '<p class="redup">Hasil masa lalu dari data Yahoo. Bukan saran.</p></div>')


def bagian_nyata():
    """dekat puncak setahun vs skor + biaya nyata BEI (PROTOKOL_nyata.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="nyata"><h3>Paling mendekati lolos: dekat puncak setahun</h3><p>Tiap bulan pegang 20% saham likuid yang harganya paling dekat dengan puncak tutup setahun, tanpa pernah keluar. Rata-rata 4 tanggal beli, sesudah biaya:</p>'
            + tb(("Aturan", "Nov 2004–2011", "2013–2018", "2019–2026", "Biaya nyata BEI 2021–2026"), (("<b>Dekat puncak setahun</b>", "+537%", "+78%", "+265%", "+124%"), ("Harga di atas MA200 (paling jauh)", "+732%", "+61%", "+240%", "+67%"), ("Skor 13 ciri", "+449%", "+69%", "+107%", "+48%"), ("IHSG dipegang", "+310%", "+34%", "−17%", "−16%")))
            + '<p><b>Status: pembanding</b> (sempat calon, diturunkan oleh <a href="#kokoh">uji kerapuhan</a>). Mengalahkan IHSG pada 15 dari 16 percobaan (4 tanggal beli di 4 masa), skor 13 ciri pada 14 dari 16, dan semua dari 200 kelompok saham acak di tiap masa. Dua masa terakhir tumpang tindih, jadi buktinya lebih sedikit daripada 16. MA200 hanya mengalahkan skor pada 2 dari 4 di 2013–2018: <b>pembanding</b>.</p>'
            '<p><b>Kelemahannya:</b></p><ul style="margin:4px 0 8px 18px;padding:0"><li>Dipilih sesudah melihat 13 ciri diuji, jadi sebagian keunggulannya bisa kebetulan. Bukti sebenarnya adalah <a href="skor_baru.html#puncak">catatan nyata sejak 24 Des 2026</a>.</li><li>Nilainya tetap pernah turun 53% (2004–2011) dan 33% (2019–2026).</li><li>Tanpa 5 bulan terbaiknya, ia tidak lagi unggul dari IHSG pada sebagian besar percobaan 2004–2018. Pada 2019–2026 tetap unggul.</li><li>Isinya puluhan saham, dan 37–53% berganti tiap bulan.</li></ul>'
            '<h3>Biaya nyata di BEI</h3><p>Membeli di harga jual terbaik dan menjual di harga beli terbaik, ditambah komisi dan pajak, memangkas hasil skor dari +93% menjadi +48% (2021–2026). Skor tetap mengalahkan IHSG (−16%) dan semua kelompok acak (tengah −57%). Selisih harga beli-jual tengahnya:</p>'
            + tb(("Harga saham", "Selisih beli-jual"), (("Di bawah Rp100", "1,4%"), ("Rp100–199", "0,7%"), ("Rp200–499", "0,7%"), ("Rp500–1.999", "0,6%"), ("Rp2.000 ke atas", "0,4%")))
            + '<p>Artinya sering berganti saham murah sangat mahal biayanya: saham acak yang diputar tiap bulan kehilangan lebih dari separuh nilainya.</p><p class="redup">Data Yahoo dan ringkasan harian BEI. Bukan saran.</p></div>')


def bagian_kokoh():
    """uji kerapuhan dekat puncak setahun (PROTOKOL_puncak.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="kokoh"><h3>Mencoba menjatuhkan "dekat puncak setahun"</h3>'
            + tb(("Uji", "Syarat", "Hasil", ""), (("Ganti angkanya: 10/20/30% teratas, puncak 120/250/500 hari, dipegang 1/3/6 bulan", "24 dari 27 mengalahkan IHSG di tiga masa", "23 dari 27", "meleset tipis"), ("Lawan saham acak yang sama bergejolak", "95% di tiga masa", "96 / 100 / 100%", "lolos"), ("Lawan saham acak dari sektor yang sama", "95% di tiga masa", "92 / 99 / 100%", "meleset tipis"), ("Kekuatan statistik lawan saham likuid, 251 bulan", "t 3 di 4 tanggal beli", "2,5 / 2,5 / 3,3 / 2,7", "belum")))
            + '<p><b>Status turun menjadi pembanding</b>, karena syaratnya ditulis sebelum hasil dilihat. Keempat susunan yang gagal semuanya memakai puncak 120 hari, pada 2013–2018. Semua 18 susunan dengan puncak 250 atau 500 hari mengalahkan IHSG di ketiga masa.</p>'
            '<p><b>Hanya bekerja saat pasar biasa.</b> Unggul 0,9 / 1,0 / 1,8% per bulan dari saham likuid saat pasar biasa, tetapi −0,6 / +0,3 / 0,0% saat pasar tegang (2004–11 / 2013–18 / 2019–26).</p>'
            '<p><b>Berapa saham?</b> 500 pemegang tiruan yang memilih acak dari kelompok ini, sesudah biaya, 2004–11 / 2013–18 / 2019–26:</p>'
            + tb(("Jumlah saham", "Mengalahkan IHSG, dari 100", "Tetap rugi, dari 100"), (("1", "52 / 46 / 62", "12 / 38 / 44"), ("5", "85 / 70 / 97", "0 / 9 / 7"), ("10", "80 / 82 / 100", "0 / 1 / 0"), ("20", "75 / 91 / 100", "0 / 0 / 0")))
            + '<p>Itu untuk seluruh masa 6–8 tahun. Dalam jendela 12 bulan, 20 saham mengalahkan IHSG pada 64 / 55 / 74 dari 100.</p><p class="redup">Saham yang dihapus dari bursa tidak termasuk di masa lama. Bukan saran.</p></div>')


def bagian_negara():
    """aturan terkunci dekat puncak di bursa negara lain (PROTOKOL_negara.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="negara"><h3>Apakah "dekat puncak setahun" bekerja di negara lain?</h3><p>Aturan yang sama persis dipakai di bursa yang belum pernah dilihat saat menyusunnya. Keunggulan per bulan atas rata-rata saham di daftar negara itu, 2005–2026, <b>sebelum biaya</b>:</p>'
            + tb(("Negara", "Seluruh masa", "Pasar biasa", "Pasar tegang", "Mendukung?"), (("Malaysia (107 saham)", "+0,80%", "+0,96%", "+0,36%", "ya"), ("Thailand (108)", "+0,61%", "+0,89%", "0,00%", "ya"), ("Singapura (94)", "+0,33%", "+0,43%", "+0,10%", "ya"), ("India (112, sejak 2008)", "−0,07%", "+0,19%", "−0,98%", "tidak"), ("<b>Rata-rata 4 negara</b>", "+0,45%", "", "", "t 3,7")))
            + '<p><b>Didukung luar negeri:</b> 3 dari 4 negara mendukung dan kekuatan statistiknya 3,7 (syarat 3). Di keempat negara, aturan ini lebih baik saat pasar biasa daripada saat tegang, sama seperti di Indonesia.</p>'
            '<p><b>Aturan pembanding MA200 malah lebih kuat di luar negeri:</b> +0,73% per bulan, mendukung di 4 dari 4 negara, t 5,8. Di Indonesia ia gagal mengalahkan skor pada 2013–2018, jadi statusnya tidak berubah.</p>'
            '<p><b>Batas bukti ini:</b></p><ul style="margin:4px 0 8px 18px;padding:0"><li>Keunggulannya kecil. Biaya jual-beli bisa menghabiskan sekitar separuhnya.</li><li>Daftarnya saham besar dan menengah yang masih ada sekarang; saham yang sudah hilang tidak ikut.</li><li>Filipina tidak bisa diuji karena Yahoo tidak punya datanya.</li></ul>'
            '<p class="redup">Status di Indonesia tetap pembanding; bukti ini menambah keyakinan, bukan membuktikan. Bukan saran.</p></div>')


def bagian_keluar5():
    """tanda keluar/masuk umum di 5 negara (PROTOKOL_keluar5.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="keluar5"><h3>Kapan keluar? Enam tanda umum diuji di 5 negara</h3><p>Hasil 20 hari bursa sesudah tanda muncul saat <b>pasar biasa</b>, dibanding rata-rata saham lain pada hari yang sama (Indonesia, Malaysia, Thailand, Singapura, India):</p>'
            + tb(("Tanda", "Indonesia", "Arah benar", "Kesimpulan"), (("Tembus turun MA200 sesudah lama di atasnya", "−0,6%", "5 dari 5 negara", "<b>pembanding</b>: lemah tetapi searah"), ("Turun 20% dari puncak setahun", "−0,1%", "1 dari 5", "bukan tanda keluar"), ("Turun 10% dalam 5 hari", "−0,5%", "1 dari 5", "bukan tanda keluar"), ("Tembus turun MA50 sesudah lama di atasnya", "−0,4%", "2 dari 5", "bukan tanda keluar"), ("Puncak setahun baru, sesudah 60 hari tanpa puncak", "+3,0%", "5 dari 5", "<b>pembanding</b>: untungnya habis oleh biaya"), ("Tembus naik MA200 sesudah lama di bawahnya", "+0,1%", "2 dari 5", "bukan tanda masuk")))
            + '<p><b>Sesudah harga jatuh, keluar umumnya sudah terlambat.</b> Turun 20% dari puncak, jatuh 10% seminggu, atau tembus MA50 tidak diikuti hasil yang konsisten lebih buruk daripada saham lain. Tanda ini masih bisa dipakai untuk membatasi kerugian, tetapi bukan ramalan bahwa harga akan terus tertinggal.</p>'
            '<p><b>Tembus turun MA200</b> satu-satunya tanda keluar yang searah di semua negara. Gagal tipis: di Indonesia 2015–2026 ia lebih baik daripada 94% saham acak yang sama bergejolak (syarat 95), dan efeknya kecil.</p>'
            '<p><b>Puncak setahun baru</b> mengalahkan semua kelompok acak yang sama bergejolak, juga di 4 negara lain. Namun hanya 49 dari 100 kejadian yang mengalahkan rata-rata; untungnya datang dari sebagian kecil saham. Dengan harga beli-jual nyata di BEI 2021–2026 sisanya tidak meyakinkan (t 0,1), dan kejadian tengahnya rugi 1,7% terhadap saham lain.</p>'
            '<p class="redup">Saat pasar tegang tidak satu pun dari enam tanda ini kuat. Bukan saran.</p></div>')


def bagian_hemat():
    """versi hemat dekat puncak, sesudah biaya, 5 negara (PROTOKOL_hemat.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="hemat"><h3>Bisakah "dekat puncak" dijalankan lebih hemat?</h3><p>Semua angka <b>sesudah biaya</b>. Unggul per bulan atas rata-rata saham, dan hasil total dengan harga beli-jual nyata di BEI (Maret 2021–2026, IHSG −16%):</p>'
            + tb(("Cara", "Indonesia 2004–26", "Rata-rata 5 negara", "BEI, biaya nyata", "Isi berganti per bulan"), (("<b>Aturan terkunci</b>: susun ulang tiap bulan", "+0,76%", "+0,28%", "+119%", "36%"), ("Lepas hanya bila keluar dari 40% teratas", "+0,72%", "+0,33%", "+105%", "16%"), ("Susun ulang tiap 3 bulan", "+0,49%", "+0,27%", "+89%", "18%"), ("Lepas di 40%, dan diam saat pasar tegang", "+0,62%", "+0,29%", "+93%", "12%")))
            + '<p><b>Tidak ada versi hemat yang lolos.</b> Biayanya memang turun, tetapi untungnya ikut turun karena isinya kurang segar. Di BEI, aturan terkunci tetap yang tertinggi pada 3 dari 4 tanggal beli.</p>'
            '<p><b>Yang berguna:</b> melepas saham hanya bila keluar dari 40% teratas memotong jumlah transaksi lebih dari separuh dengan hasil yang hampir sama. Itu penghematan tenaga, bukan tambahan untung.</p>'
            '<p><b>Sesudah biaya, bukti luar negeri melemah:</b> aturan terkunci masih unggul di Malaysia (+0,56%) dan Thailand (+0,37%), hampir nol di Singapura (+0,06%), dan rugi di India (−0,36%). Kekuatan statistik gabungannya turun menjadi t 2,4 (syarat 3).</p>'
            '<p class="redup">Biaya luar Indonesia dianggap 0,3% tiap sisi. Bukan saran.</p></div>')


def bagian_penilai():
    """penilai batas gugur yang berjalan sendiri (penilai.py, PROTOKOL_penilai.txt)"""
    try:
        import penilai
        s = penilai.halaman()
    except Exception as x:
        print("Penilai gagal:", x); s = "<h3>Penilaian nyata</h3><p>Penilai gagal dihitung hari ini.</p>"
    return ('<div class="kotak" id="penilai">' + s + '<p><b>Batas ini rem darurat, bukan alat bukti.</b> Diuji pada sejarah: aturan yang benar tetap salah digugurkan pada 12 dari 100 kejadian dalam 24 bulan. Aturan yang sebenarnya tidak punya keunggulan hanya tertangkap 26 dari 100, dan yang kalah 1% per bulan 73 dari 100. Jadi "lolos" tidak berarti terbukti.</p>'
            '<p class="redup">Daftar saham dikunci pada hari bursa pertama tiap bulan mulai Januari 2027, dibeli pada penutupan hari berikutnya. Sebelum biaya. Bukan saran.</p></div>')


def bagian_modal():
    """jumlah saham, modal dan lot untuk dekat puncak (PROTOKOL_modal.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="modal"><h3>"Dekat puncak": perlu berapa saham dan modal?</h3><p>Daftarnya berisi sekitar 50 saham. Bagaimana bila hanya memegang beberapa, dipilih acak dari daftar? Simulasi Maret 2021–2026 dengan modal Rp10 juta, lot 100 lembar, dan harga beli-jual nyata BEI (IHSG sekitar −16%):</p>'
            + tb(("Jumlah saham", "Di atas IHSG", "Berakhir rugi", "Hasil tengah", "10% bernasib terburuk", "Penurunan terdalam"), (("1", "57 dari 100", "49 dari 100", "+4%", "−76%", "−66%"), ("3", "81", "26", "+56%", "−36%", "−48%"), ("<b>5</b>", "91", "16", "+74%", "−15%", "−41%"), ("10", "98", "4", "+95%", "+19%", "−36%"), ("20", "100", "1", "+115%", "+43%", "−33%")))
            + '<p><b>Jumlah saham jauh lebih menentukan daripada modal.</b> Lima saham adalah jumlah terkecil yang memenuhi syarat uji. Modal Rp5 juta sampai Rp100 juta memberi hasil yang hampir sama, karena pembulatan lot hanya menyisakan sekitar 2% kas.</p>'
            '<p><b>Memegang satu saham dari daftar ini hampir sama dengan melempar koin,</b> dan 1 dari 10 undian kehilangan tiga perempat uangnya. Sebagai kendali, 10 saham acak dari semua saham likuid berakhir rugi pada 70 dari 100 undian.</p>'
            '<p><b>Jangan dibaca sebagai peluang ke depan.</b> Semua undian berasal dari satu masa yang sama, yaitu masa ketika aturan ini kebetulan atau memang bekerja. Nilainya tetap pernah turun sepertiga, dan <a href="#kebetulan">untungnya sesudah biaya belum terbukti</a>. Biaya minimum per transaksi, bila sekuritas Anda memakainya, belum dihitung.</p>'
            '<p class="redup">Tiap bulan saham yang keluar dari daftar dijual dan diganti. Bukan saran jumlah modal atau saham.</p></div>')


def bagian_pilih5():
    """cara memilih 5/10 saham dari daftar dekat puncak (PROTOKOL_pilih5.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="pilih5"><h3>Bila hanya memegang 5 atau 10: pilih yang mana?</h3><p>Diuji apakah cara memilih dari daftar "dekat puncak" mengurangi nasib buruk. Modal Rp10 juta, Maret 2021–2026, biaya nyata:</p>'
            + tb(("Cara memilih", "Hasil tengah", "10% bernasib terburuk", "Penurunan terdalam"), (("<b>5 saham</b>, acak", "+74%", "−11%", "−42%"), ("5 saham, sektor berbeda", "+80%", "−14%", "−43%"), ("5 saham, paling tenang", "+42%", "−5%", "−31%"), ("<b>10 saham</b>, acak", "+96%", "+15%", "−35%"), ("10 saham, sektor berbeda", "+126%", "+20%", "−39%"), ("10 saham, paling tenang", "+43%", "+12%", "−27%")))
            + '<p><b>Tidak ada cara yang lolos syarat.</b> Memilih sektor yang berbeda tidak mengurangi risiko, dan penurunan terdalamnya malah sedikit lebih buruk. Memilih saham yang tenang memang membuat penurunan lebih dangkal, tetapi hasil tengahnya hampir separuhnya hilang.</p>'
            '<p><b>Yang paling menolong adalah menambah jumlah saham.</b> Dari 5 ke 10 saham, nasib terburuk membaik dari −11% menjadi +15% tanpa mengurangi hasil tengah.</p>'
            '<p class="redup">"Paling tenang" = separuh daftar dengan gejolak 60 hari terendah. Satu masa sejarah, bukan peluang ke depan. Bukan saran.</p></div>')


def bagian_cicil():
    """masuk sekaligus lawan dicicil (PROTOKOL_cicil.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="cicil"><h3>Mulai saat pasar tegang: masuk sekaligus atau dicicil?</h3><p>Isi "dekat puncak", Indonesia 2004–2026, dilihat 24 bulan sesudah mulai pada <b>pasar tegang</b>. Uang yang belum masuk berbunga 4% setahun:</p>'
            + tb(("Cara masuk", "Hasil tengah", "10% terburuk", "Berakhir rugi", "Titik terendah di 10% terburuk"), (("<b>Sekaligus</b>", "+67%", "−9%", "22 dari 100", "−41%"), ("Dicicil 3 bulan", "+67%", "−11%", "21", "−42%"), ("Dicicil 6 bulan", "+64%", "−13%", "21", "−38%"), ("Dicicil 12 bulan", "+55%", "−13%", "21", "−29%")))
            + '<p><b>Mencicil tidak memperbaiki hasil akhir.</b> Peluang ruginya sama, dan cicil 12 bulan hanya mengalahkan sekaligus pada 28 dari 100 awal. Hasil serupa muncul bila isinya semua saham likuid.</p>'
            '<p><b>Manfaat mencicil ada di perjalanannya:</b> cicil 12 bulan membuat titik terendah pada kasus buruk −29%, bukan −41%. Itu berguna bila guncangan awal membuat orang menjual di saat yang salah.</p>'
            '<p><b>Ini bukan tanda untuk masuk sekarang.</b> Yang dibandingkan hanya cara masuk, dan 22 dari 100 awal tetap rugi sesudah dua tahun. Hasilnya juga cenderung terlalu bagus, karena saham yang sudah hilang dari bursa sebagian besar tidak ada di data lama.</p>'
            '<p class="redup">Masa tegang yang benar-benar terpisah hanya 17, dan jendela 24 bulannya saling tumpang tindih. Bukan saran.</p></div>')


def bagian_bedah():
    """asal keunggulan dekat puncak (PROTOKOL_bedah.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="bedah"><h3>Dari mana untung "dekat puncak" berasal?</h3><p><b>1. Bukan dari segelintir saham.</b> Di tiap masa, 20 saham yang paling naik dihapus dari seluruh pasar seolah tidak pernah ada. Unggul per bulan atas rata-rata saham, sebelum biaya:</p>'
            + tb(("Masa", "Semua saham", "Tanpa 20 saham paling naik"), (("2004–2011", "+0,61%", "+1,05%"), ("2012–2018", "+0,98%", "+0,66%"), ("2019–2026", "+1,29%", "+1,14%"), ("Data resmi BEI 2021–2026", "+1,69%", "+1,51%")))
            + '<p>Sesudah dihapus pun ia mengalahkan semua dari 300 daftar acak di keempat masa. Kekuatan statistik 2004–2011 tetap lemah (t 1,2).</p>'
            '<p><b>2. Sebagian besar dari menghindari yang jatuh.</b> Pada 2019–2026, saham di daftar jatuh 20% atau lebih dalam sebulan pada 6,1% kejadian, di luar daftar 8,1%. Lonjakan 30% ke atas: 5,6% lawan 4,5%. Pada dua masa sebelumnya bedanya hampir hanya di sisi jatuh.</p>'
            '<p><b>3. Tiap saham tetap untung-untungan.</b> Hanya 48 dari 100 saham di daftar yang mengalahkan rata-rata sebulan kemudian, dan di luar daftar 41. Keunggulannya baru terasa bila memegang banyak saham.</p>'
            '<p><b>4. Paling kuat di bulan-bulan awal.</b> Unggul per bulan menurut lamanya saham berada di daftar:</p>'
            + tb(("Masa", "Bulan ke-1", "Bulan ke-2 dan 3", "Bulan ke-4 dan seterusnya"), (("2004–2011", "+1,2%", "+1,3%", "−1,3%"), ("2012–2018", "+1,6%", "+1,0%", "0,0%"), ("2019–2026", "+2,0%", "+1,5%", "+0,8%")))
            + '<p>Arahnya sama di semua masa, tetapi ini terlihat sesudah membedah data, jadi aturan terkunci tidak diubah. Dugaan ini kemudian <a href="#negara2">gugur di 7 bursa lain</a>.</p>'
            '<p><b>5. Lebih besar di saham yang bergejolak dan lebih kecil</b> (2019–2026: gejolak tinggi +1,8%, rendah +0,7%; transaksi kecil +1,8%, besar +0,6%). Di situ biaya beli-jual juga paling mahal.</p>'
            '<p class="redup">Sebelum biaya. Bukan saran.</p></div>')


def bagian_negara2():
    """dekat puncak + umur di daftar di 7 bursa baru (PROTOKOL_negara2.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="negara2"><h3>"Dekat puncak" di 7 bursa yang belum pernah dilihat</h3><p>Aturan yang sama tanpa diubah, 2005–2026. Unggul per bulan atas rata-rata saham di bursa itu:</p>'
            + tb(("Bursa", "Sebelum biaya", "Sesudah biaya"), (("Taiwan", "+0,62%", "+0,36%"), ("Polandia", "+0,61%", "+0,33%"), ("Hong Kong", "+0,29%", "+0,04%"), ("Korea", "+0,23%", "−0,03%"), ("Brasil", "+0,12%", "−0,16%"), ("Turki", "+0,11%", "−0,18%"), ("Afrika Selatan", "+0,06%", "−0,22%"), ("<b>Rata-rata</b>", "<b>+0,29%</b>", "<b>+0,02%</b>")))
            + '<p><b>Arahnya benar di 7 dari 7 bursa, tetapi lemah.</b> Kekuatan statistik gabungannya t 2,2, di bawah syarat 3. Sesudah biaya rata-ratanya nol. Bersama putaran 25, arahnya benar di 10 dari 11 bursa luar negeri.</p>'
            '<p><b>Dugaan "melemah sesudah 3 bulan di daftar" gugur.</b> Dugaan itu muncul dari <a href="#bedah">pembedahan data Indonesia</a>. Di bursa baru selisih gabungannya hanya +0,06% per bulan (t 0,3), jadi jangan dipakai sebagai aturan.</p>'
            '<p class="redup">Biaya dianggap 0,3% tiap sisi. Daftar berisi saham yang masih tercatat sekarang. Bukan saran.</p></div>')


def bagian_wajar():
    """mengapa Indonesia lebih besar + harapan wajar (PROTOKOL_wajar.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="wajar"><h3>Berapa harapan yang wajar dari "dekat puncak"?</h3><p>Di Indonesia unggulnya tampak jauh lebih besar daripada di luar negeri (rata-rata 11 bursa +0,34% per bulan). Sebabnya sebagian besar <b>saham kecil</b>. Unggul per bulan sebelum biaya:</p>'
            + tb(("Masa", "Semua saham likuid", "80 saham terbesar", "Sisanya, lebih kecil"), (("2012–2018", "+0,98%", "+0,65%", "+1,59%"), ("2019–2026", "+1,30%", "+0,53%", "+1,79%"), ("Data resmi BEI 2021–2026", "+1,69%", "+0,79%", "+2,11%")))
            + '<p><b>Di 80 saham terbesar, Indonesia mirip negara lain.</b> Dengan biaya nyata BEI 2021–2026, sisanya tinggal +0,28% per bulan dan tidak meyakinkan (t 0,5).</p>'
            '<p><b>Keunggulan terbesar ada di saham yang lebih kecil:</b> bersih +1,44% per bulan (t 2,9) pada 2021–2026. Namun itu satu masa saja, tidak punya pembanding luar negeri, dan memakai harga beli-jual penutupan. Bila uangnya besar, harga nyatanya bisa lebih buruk.</p>'
            '<p><b>Harapan yang lebih wajar:</b> bila hasil Indonesia digabung dengan 11 bursa lain, taksirannya turun dari +0,96% menjadi <b>+0,59% per bulan sebelum biaya</b>. Biayanya sendiri sekitar 0,51% per bulan. Jadi untung bersihnya bisa saja mendekati nol.</p>'
            '<p class="redup">Pembanding luar negeri berisi saham besar dan menengah, jadi taksiran ini cenderung hati-hati untuk saham kecil. Bukan saran.</p></div>')


def bagian_sederhana():
    """dekat puncak lawan deposito, SBN, saham berdividen (PROTOKOL_sederhana.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="sederhana"><h3>Lebih baik daripada deposito, SBN, atau saham berdividen?</h3><p>Hasil <b>per tahun</b> sesudah biaya, pajak, dan dividen:</p>'
            + tb(("Pilihan", "2012–2026", "BEI 2021–2026, biaya nyata", "12 bulan terburuk"), (("\"Dekat puncak\", <b>hasil uji</b>", "+14,1%", "+19,4%", "−36%"), ("\"Dekat puncak\", <b>harapan wajar</b>", "+5,3%", "+2,6%", "−48%"), ("SBN ritel (perkiraan)", "+5,6%", "+5,3%", "+4%"), ("Deposito (perkiraan)", "+4,5%", "+4,1%", "+3%"), ("Saham besar rajin dividen", "+1,1%", "−3,2%", "−50%"), ("80 saham terbesar", "−0,1%", "−4,3%", "−52%"), ("IHSG, tanpa dividen", "+1,3%", "−3,0%", "−42%")))
            + '<p><b>Dalam uji, aturan ini menang</b> atas semua pilihan di kedua masa, dan mengalahkan SBN pada 79 dari 100 masa 3 tahun sejak 2012.</p>'
            '<p><b>Dengan <a href="#wajar">harapan yang wajar</a>, ia tidak lebih baik daripada SBN,</b> padahal pernah turun hampir separuh dalam setahun. Jadi seluruh keunggulannya bergantung pada apakah hasil uji itu berulang, dan itu belum terbukti.</p>'
            '<p><b>Memegang saham besar begitu saja kalah dari deposito</b> pada kedua masa, termasuk yang rajin membayar dividen. Masa ini berakhir saat pasar jatuh, jadi hasilnya akan tampak lebih baik bila pasar pulih.</p>'
            '<p class="redup">Anggapan: deposito = BI Rate dipotong pajak 20%; SBN ritel = BI Rate + 0,75% dipotong pajak 10% (15% sebelum 2021); dividen dipotong 10% lalu dibelanjakan lagi. Bukan data resmi tiap bulan. Data 2012–2026 tidak memuat sebagian besar saham yang sudah hilang dari bursa. Bukan saran.</p></div>')


def bagian_kapasitas():
    """besar uang per saham untuk dekat puncak (PROTOKOL_kapasitas.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="kapasitas"><h3>Berapa rupiah per saham sebelum pesanan sendiri merusak untung?</h3><p>"Dekat puncak", BEI 2021–2026. Unggul bersih per bulan sesudah biaya nyata dan <b>perkiraan</b> dampak pesanan:</p>'
            + tb(("Uang per saham", "Semua saham likuid", "Di luar 80 terbesar"), (("Rp1 juta", "+1,10%", "+1,39%"), ("Rp10 juta", "+1,03%", "+1,28%"), ("<b>Rp50 juta</b>", "+0,89%", "+1,08%"), ("Rp100 juta", "+0,78%", "+0,93%"), ("Rp250 juta", "+0,58%", "+0,63%"), ("Rp500 juta", "+0,34%", "+0,29%"), ("Rp1 miliar", "+0,01%", "−0,19%")))
            + '<p><b>Batas yang masih lolos syarat uji: sekitar Rp50 juta per saham.</b> Bila dampak pesanan ternyata setengah atau dua kali perkiraan, batasnya antara Rp10 juta dan Rp100 juta lebih. Di atas itu untungnya menipis, dan habis di sekitar Rp1 miliar per saham.</p>'
            '<p><b>Untuk uang perorangan, ukuran pesanan bukan masalah utamanya.</b> Yang menentukan adalah apakah keunggulannya sendiri berulang. Dengan <a href="#wajar">harapan yang wajar</a>, untungnya sudah habis pada sekitar Rp5 juta per saham, dan di saham kecil habis oleh biaya tetap saja.</p>'
            '<p class="redup">Dampak pesanan dianggap sebanding dengan gejolak harian dan akar porsi pesanan terhadap transaksi sehari. Ini anggapan umum, bukan hasil pengukuran di BEI, karena data antrean tidak tersedia. Bukan saran.</p></div>')


def bagian_tahun1():
    """pengalaman 24 bulan pertama menjalankan dekat puncak (PROTOKOL_tahun1.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="tahun1"><h3>Apa yang biasanya dialami di tahun pertama?</h3><p>Menjalankan "dekat puncak" dengan 10 saham, mulai dari tiap bulan sejak 2004, sesudah biaya, memakai <a href="#wajar">harapan yang wajar</a>:</p>'
            + tb(("Sesudah", "Hasil tengah", "10% terburuk", "10% terbaik", "Rugi", "Kalah dari SBN"), (("1 bulan", "+1%", "−7%", "+10%", "44 dari 100", "47 dari 100"), ("3 bulan", "+2%", "−13%", "+21%", "43", "47"), ("6 bulan", "+4%", "−16%", "+35%", "40", "46"), ("12 bulan", "+7%", "−23%", "+57%", "39", "48"), ("24 bulan", "+13%", "−25%", "+104%", "37", "48")))
            + '<p><b>Rugi di bulan-bulan awal itu biasa,</b> bukan tanda aturannya rusak, dan untung di awal juga bukan bukti ia bekerja. Peluangnya hampir seperti melempar koin.</p>'
            '<p><b>Siapkan diri untuk ini:</b> 3 sampai 4 bulan rugi berturut-turut dalam dua tahun adalah hal yang umum, dan pada 1 dari 10 kasus 6 bulan atau lebih. Pada 29 dari 100 kasus nilainya pernah turun 20% atau lebih dalam tahun pertama.</p>'
            '<p><b>Mulai saat pasar tegang, sebarannya lebih lebar:</b> sesudah 12 bulan hasil tengahnya +18%, tetapi 10% terburuknya −30%.</p>'
            '<p>Bila angka-angka ini terasa terlalu berat, itu alasan yang baik untuk tetap berlatih saja. Lihat juga: <a href="#jeda">berhenti dulu atau tetap jalan?</a></p>'
            '<p class="redup">Tanpa dividen. Data lama tidak memuat sebagian besar saham yang sudah hilang dari bursa, jadi kenyataannya bisa lebih buruk. Bukan saran.</p></div>')


def bagian_jeda():
    """berhenti dulu saat buruk, atau tetap jalan (PROTOKOL_jeda.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="jeda"><h3>Saat hasilnya buruk: berhenti dulu atau tetap jalan?</h3>'
            '<p><b>Belum ada aturan berhenti yang terbukti membantu.</b> Tiga aturan diuji pada "dekat puncak" di Indonesia sejak 2004, sesudah biaya:</p>'
            + tb(("Aturan", "Hasil per tahun", "Penurunan terdalam", "Hasil tanpa 2008–2009", "Terdalam tanpa 2008–2009"), (("Tetap jalan", "+15,6%", "−51%", "+18,1%", "−36%"), ("Turun 20%, berhenti 6 bulan", "+15,9%", "−36%", "+16,1%", "−36%"), ("3 bulan rugi beruntun, tunggu 1 bulan untung", "+17,0%", "−36%", "+17,8%", "−35%"), ("Pasar di bawah rata-rata 10 bulan, tunggu di luar", "+18,3%", "−31%", "belum diuji", "belum diuji")))
            + '<p><b>Dua aturan pertama tampak meredam kerugian, tetapi itu hampir seluruhnya karena krisis 2008.</b> Tanpa dua tahun itu, penurunannya sama dalam dan hasilnya sedikit lebih kecil.</p>'
            '<p><b>Aturan ketiga paling menarik di Indonesia,</b> tetapi hasilnya hanya lebih baik di 6 dari 11 bursa lain. Syarat yang ditulis sebelumnya adalah 8. Penurunannya memang lebih dangkal di semua bursa itu, dengan sekitar sepertiga waktu berada di luar pasar.</p>'
            '<p><b>Artinya:</b> bulan-bulan yang buruk saja bukan alasan yang teruji untuk berhenti. Bila tetap ingin berhenti, tulis dulu kapan Anda akan masuk lagi. Batas gagal yang dikunci ada di <a href="#penilai">penilai otomatis</a>.</p>'
            '<p class="redup">Status ketiganya: pembanding. Angka hasil uji, bukan <a href="#wajar">harapan yang wajar</a>, yang lebih rendah. Tanpa dividen; sebagian besar saham yang sudah hilang dari bursa tidak ada di data. Bukan saran.</p></div>')


def bagian_luar():
    """pola dicari di bursa tanpa short, diuji sekali di Indonesia (PROTOKOL_luar.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="luar"><h3>Pola dari bursa yang juga tanpa short</h3>'
            '<p>Data Indonesia sudah terlalu sering dipakai mencari pola. Maka 15 ciri baru dicari dulu di enam bursa pada masa belum ada short: Vietnam, Tiongkok (sampai awal 2010), Mesir, Sri Lanka, Arab Saudi, dan Qatar. Yang lolos lalu diuji satu kali di Indonesia.</p>'
            + tb(("Saham yang", "Bursa tanpa short, per bulan", "Indonesia, per bulan", "Putusan"), (("Paling dekat harga terendah setahun", "−0,38%", "−0,57%", "Pembanding, nyaris lolos"), ("Sudah naik paling banyak dalam 4 tahun", "−0,56%", "−0,36%", "Pembanding"), ("Sudah turun paling banyak dalam 4 tahun", "+0,45%", "+0,01%", "Pembanding"), ("Tren turunnya paling lurus", "−0,43%", "−0,31%", "Pembanding"), ("Terbaik menurut gabungan ketiga ciri itu", "tidak dihitung", "+0,75%", "Calon"), ("Dekat puncak setahun (acuan)", "+0,38%", "+1,00%", "Calon, dikunci")))
            + '<p>Angkanya selisih dari rata-rata semua saham, sebelum biaya.</p>'
            '<p><b>Pelajaran untuk keluar atau tidak membeli:</b> saham yang menempel di harga terendah setahun cenderung terus tertinggal. Arahnya sama di keempat masa di Indonesia. "Sudah murah karena jatuh" bukan alasan membeli.</p>'
            '<p><b>Dekat puncak mendapat dukungan dari luar:</b> polanya juga positif di 5 dari 6 bursa tanpa short, tetapi hanya sekitar sepertiga dari angka di Indonesia. Ini sejalan dengan <a href="#wajar">harapan yang wajar</a>.</p>'
            '<p><b>Gabungan itu tidak menggantikan dekat puncak.</b> Sesudah biaya hasilnya sedikit lebih rendah, dan hanya 49 dari 100 sahamnya mengalahkan saham tengah.</p>'
            '<p class="redup">Di bursa luar hanya saham yang sekarang masih tercatat, jadi saham yang pernah jatuh dalam tampak lebih bagus daripada kenyataannya. Bukan saran.</p></div>')


def bagian_puncak3():
    """kejadian dari bursa tanpa short: tertinggi 3 tahun baru (PROTOKOL_kejadian.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="puncak3"><h3>Calon baru: tertinggi 3 tahun</h3>'
            '<p>Dua belas kejadian dicari di enam bursa tanpa short. Tiga lolos, lalu diuji satu kali di Indonesia. Angkanya selisih dari rata-rata semua saham dalam 20 hari bursa, sebelum biaya:</p>'
            + tb(("Kejadian", "Bursa tanpa short", "Indonesia", "Putusan"), (("Tertinggi 3 tahun, pertama dalam setahun", "+2,4%", "+3 s.d. +4%", "Calon"), ("Terendah setahun, volume meledak", "−2,0%", "−1,2%", "Pembanding"), ("Terendah setahun, volume sepi", "−1,7%", "−1,0%", "Pembanding")))
            + '<p><b>Yang membuatnya layak jadi calon:</b> positif di keenam bursa tanpa short dan di keempat masa di Indonesia. Hasilnya juga lebih baik daripada saham yang baru mencapai tertinggi setahun saja, dan daripada saham lain yang gejolaknya setara.</p>'
            '<p><b>Bukan pola yang akurat.</b> Hanya 48 dari 100 kejadian yang naik, dibanding 41 untuk saham biasa pada tanggal yang sama. Sekitar empat per lima keuntungannya datang dari 20 kejadian saja dari 469. Selisih tengahnya cuma +0,3%, jadi satu saham lebih sering mengecewakan sesudah biaya.</p>'
            '<p><b>Masa 2012–2018 merugi tipis sesudah biaya</b> (−0,4%).</p>'
            '<p class="redup">Pola ini bersaudara dengan "dekat puncak" yang sudah dikunci, bukan bukti yang berdiri sendiri. Dividen belum dihitung. Bukan saran beli.</p><p><a href="puncak3.html">Daftar harian dan rapor nyatanya</a></p></div>')


def bagian_keluar3():
    """kapan keluar sesudah tertinggi 3 tahun (PROTOKOL_keluar3.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="keluar3"><h3>Kapan keluar sesudah tertinggi 3 tahun?</h3><p><b>Belum ada cara keluar yang terbukti lebih baik daripada menjual sesudah 20 hari bursa.</b> Delapan cara dibandingkan pada 1.543 kejadian di enam bursa tanpa short, sesudah biaya dan dikurangi hasil saham biasa:</p>'
            + tb(("Cara keluar", "Unggul per kejadian", "Lama pegang", "Unggul per tahun modal", "Menang atas 20 hari"), (("Sesudah 20 hari", "+1,1%", "20 hari", "+13,3%", "acuan"), ("Sesudah 60 hari", "+1,4%", "60 hari", "+5,7%", "4 dari 6 bursa"), ("Sesudah 120 hari", "+2,5%", "120 hari", "+5,1%", "2 dari 6"), ("Sesudah 250 hari", "+6,0%", "250 hari", "+6,0%", "2 dari 6"), ("Turun 20% dari puncaknya", "+4,3%", "122 hari", "+8,5%", "2 dari 6"), ("Turun 30% dari puncaknya", "+4,9%", "174 hari", "+6,0%", "2 dari 6"), ("Tutup di bawah MA50", "+1,4%", "48 hari", "+9,3%", "4 dari 6"), ("Tutup di bawah MA200", "+4,6%", "153 hari", "+8,5%", "2 dari 6")))
            + '<p><b>Per tahun modal</b> berarti keunggulan itu dihitung seolah uangnya terus dipakai untuk kejadian baru. Kenyataannya kejadian baru sering tidak ada, jadi angka ini terlalu bagus.</p>'
            '<p><b>Artinya:</b> keunggulannya paling cepat terkumpul di minggu-minggu awal. Menahan setahun memberi lebih banyak per saham, tetapi jauh lebih lambat, dan di Tiongkok menjelang 2008 justru merugi.</p>'
            '<p class="redup">Syaratnya menang di sedikitnya 5 dari 6 bursa. Tidak ada yang lolos, jadi data Indonesia sengaja tidak dibuka. Semua cara disimpan sebagai pembanding. Bukan saran.</p></div>')


def bagian_pasar6():
    """menunggu di luar saat pasar di bawah rata-rata 10 bulan, bursa tanpa short (PROTOKOL_pasar6.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="pasar6"><h3>Menunggu di luar saat pasar lemah: apa yang benar-benar didapat?</h3><p><b>Yang konsisten adalah kerugian terdalam yang lebih kecil, bukan hasil yang lebih besar.</b> Aturannya: saat rata-rata semua saham berada di bawah rata-rata 10 bulannya, uang ditaruh di deposito. Diuji pada "dekat puncak" di enam bursa tanpa short:</p>'
            + tb(("Bursa", "Hasil per tahun: tetap jalan", "Hasil per tahun: dengan aturan", "Terdalam: tetap jalan", "Terdalam: dengan aturan"), (("Vietnam", "+13,8%", "+13,9%", "−34%", "−25%"), ("Tiongkok sampai 2010", "+34,3%", "+45,4%", "−68%", "−26%"), ("Mesir", "+24,6%", "+23,8%", "−45%", "−38%"), ("Sri Lanka", "+26,9%", "+22,7%", "−40%", "−31%"), ("Arab Saudi", "+5,5%", "+9,4%", "−52%", "−22%"), ("Qatar", "+4,7%", "+6,2%", "−55%", "−37%"), ("Indonesia (putaran 39)", "+15,6%", "+18,3%", "−51%", "−31%")))
            + '<p><b>Digabung dengan <a href="#jeda">uji sebelumnya</a>:</b> kerugian terdalamnya lebih kecil di 17 dari 17 bursa luar, dan juga di Indonesia. Hasilnya lebih besar hanya di 10 dari 17.</p>'
            '<p><b>Statusnya tetap pembanding.</b> Syaratnya hasil lebih baik di 5 dari 6 bursa, dan yang tercapai 4. Aturan ini juga membuat uang berada di luar pasar sekitar sepertiga waktu, sehingga awal pemulihan sering terlewat.</p>'
            '<p class="redup">Hasil per tahun tinggi karena data hanya memuat saham yang masih tercatat. Bandingkan antar kolom, jangan dipakai sebagai harapan. Bukan saran.</p></div>')


def bagian_beda3():
    """tanda pembeda di hari kejadian (PROTOKOL_beda3.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="beda3"><h3>Bisakah pemenangnya dikenali di hari kejadian?</h3><p><b>Belum bisa.</b> Hanya sekitar separuh saham "tertinggi 3 tahun" yang naik. Sembilan tanda dicoba untuk memisahkan yang menang dari yang gagal, pada 1.543 kejadian di enam bursa tanpa short. Angkanya keunggulan dalam 20 hari terhadap saham biasa:</p>'
            + tb(("Tanda di hari kejadian", "Bila tinggi", "Bila rendah", "Searah di"), (("Banyak saham lain ikut mencetak puncak", "+0,3%", "+2,3%", "6 dari 6 bursa"), ("Volume jauh di atas biasanya", "+0,4%", "+2,2%", "4 dari 6"), ("Sudah naik banyak dalam 20 hari", "+0,6%", "+2,0%", "4 dari 6"), ("Harganya bergejolak", "+0,7%", "+1,9%", "5 dari 6"), ("Jauh di atas MA200", "+0,9%", "+1,7%", "4 dari 6"), ("Naik tajam di hari itu", "+1,2%", "+1,4%", "4 dari 6"), ("Transaksinya besar", "+1,5%", "+1,1%", "4 dari 6"), ("Lama tidak mencetak puncak", "+1,9%", "+0,6%", "3 dari 3"), ("Pasar di atas rata-rata 200 harinya", "+1,5%", "+1,8%", "1 dari 2")))
            + '<p><b>Hanya tanda pertama yang cukup kuat, lalu gagal di Indonesia.</b> Di sini arahnya malah terbalik: +3,0% saat ramai dan +2,1% saat sepi. Bedanya terlalu kecil untuk dibedakan dari kebetulan.</p>'
            '<p><b>Artinya:</b> daftar harian tidak perlu disaring lagi. Siapa pun yang mengaku tahu mana yang akan menang dari daftar ini belum punya dasar dari data kami.</p>'
            '<p class="redup">Dua tanda terakhir jarang bisa dihitung, jadi belum terjawab. Delapan tanda selain yang pertama sengaja tidak dilihat di Indonesia. Kenaikan di atas 50% dihitung 50%. Sebelum biaya. Bukan saran.</p></div>')


def bagian_wajar3():
    """harapan wajar + mengikuti daftar tertinggi 3 tahun (PROTOKOL_wajar3.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="wajar3"><h3>Bagaimana kalau daftar "tertinggi 3 tahun" benar-benar diikuti?</h3><p><b>Harapan wajarnya kalah dari deposito.</b> Dihitung 2004–2025: modal dibagi 5 tempat, tiap saham dijual sesudah 20 hari bursa, sesudah biaya. Saat daftarnya kosong, uang menganggur di deposito:</p>'
            + tb(("Cara", "Hasil per tahun"), (("Ikuti daftar, menurut data lama", "+8,6%"), ("<b>Ikuti daftar, harapan wajar</b>", "<b>+2,4%</b>"), ("Beli saham biasa di tanggal yang sama", "+0,4%"), ("Deposito saja", "+4,2%"), ("IHSG, tanpa dividen", "+11,7%")))
            + '<p><b>Mengapa harapan wajarnya jauh lebih kecil?</b> Di Indonesia keunggulannya +3,8% per kejadian sebelum biaya. Di enam bursa lain hanya +0,5% sampai +2,3%. Angka Indonesia kemungkinan ikut terbantu keberuntungan, jadi ditarik mendekati rata-rata semua bursa: sekitar +2,0%.</p>'
            '<p>Sesudah biaya beli dan jual, sisanya sekitar <b>+0,6% per kejadian</b>, dengan kisaran −0,2% sampai +1,5%. Jadi belum terbukti menutup biaya.</p>'
            '<p><b>Uangnya juga jarang bekerja:</b> hanya 27% waktu. Kejadiannya sedikit dan sering datang bersamaan.</p>'
            '<p class="redup">Daftar harian tetap dicatat dan dinilai, karena itulah cara mengetahui angka mana yang benar. Sebagai cara utama mengelola uang, daftar ini tidak cukup. Bukan saran.</p></div>')


def bagian_sabar():
    """menawar lawan beli menjelang tutup (PROTOKOL_sabar.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="sabar"><h3>Menawar rendah lalu menunggu, atau beli menjelang tutup?</h3><p><b>Menawar rendah ternyata lebih mahal.</b> Diuji pada 9.898 pesanan dari daftar "dekat puncak", dengan harga beli dan jual resmi BEI 2021–2026. Acuannya: beli dan jual menjelang tutup pada harga yang tersedia. Tanda minus berarti lebih rugi daripada acuan:</p>'
            + tb(("Cara memasang", "Saat membeli", "Saat menjual", "Bolak-balik"), (("Menawar 1 hari, lalu dikejar", "−0,31%", "+0,09%", "−0,22%"), ("Menawar sampai 3 hari, lalu dikejar", "−0,47%", "+0,05%", "−0,42%"), ("Di harga pembukaan", "−0,19%", "+0,24%", "+0,06%")))
            + '<p><b>Mengapa?</b> Tawaran rendah paling sering terisi saat harganya memang sedang turun, dan menjelang tutup saham itu biasanya lebih murah lagi. Sebaliknya, saham yang naik tidak terisi dan harus dikejar lebih mahal.</p>'
            '<p><b>Artinya:</b> kerjakan beli dan jual menjelang tutup, tanpa menawar sejak pagi. Menjual di pembukaan condong sedikit lebih baik, tetapi buktinya belum cukup.</p>'
            '<p class="redup">Berlaku untuk pesanan kecil. Tawaran dianggap terisi hanya bila harga melewatinya. Pergerakan antrean di dalam hari tidak ada di data. Bukan saran.</p></div>')


def bagian_buka():
    """pembukaan lawan penutupan (PROTOKOL_buka.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    H = ((2015, -.23, .12), (2016, -.06, .17), (2017, -.15, .18), (2018, -.18, .16), (2019, -.18, .18), (2020, -.10, .17), (2021, -.16, .22), (2022, -.18, .13), (2023, -.10, .05), (2024, -.09, .09), (2025, -.16, .33), (2026, -.31, .13)); p = lambda x: f"{x:+.2f}%".replace(".", ",").replace("-", "−")
    return ('<div class="kotak" id="buka"><h3>Pagi mahal, sore murah?</h3><p><b>Ya, rata-rata begitu, di 12 dari 12 tahun.</b> Saham yang ramai cenderung turun sedikit dari pembukaan ke penutupan, lalu naik sedikit dari penutupan ke pembukaan besok:</p>'
            + tb(("Tahun", "Dari buka ke tutup", "Dari tutup ke buka besok"), [(y, p(a), p(b)) for y, a, b in H])
            + '<p><b>Untuk membeli:</b> jangan di pembukaan, menjelang tutup biasanya lebih murah.</p>'
            '<p><b>Untuk menjual:</b> pembukaan paling banyak setara dengan menjelang tutup. Harga pembukaannya memang 0,22% lebih tinggi pada 2.648 penjualan 2015–2020. Tetapi bila Anda mendapat harga satu tingkat di bawahnya, hasilnya justru 0,28% lebih buruk.</p>'
            '<p><b>Bukan peluang harian.</b> Membeli sore dan menjual pagi tidak menutup biaya 0,40% ditambah selisih harga jual dan beli.</p>'
            '<p class="redup">Rata-rata per hari, saham dengan transaksi biasanya Rp1 miliar ke atas. Harga pembukaan sebelum 2015 tidak dipakai karena sering hanya salinan harga tutup. Bukan saran.</p></div>')


def bagian_dividen():
    """harga di sekitar tanggal ex dividen (PROTOKOL_dividen.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="dividen"><h3>Dividen: jual sebelum atau sesudah haknya didapat?</h3><p><b>Sesudah.</b> Di hari ex, harga biasanya turun hanya sekitar 81% dari dividennya, jadi pemegang saham masih sedikit untung. Diuji pada dividen 3% ke atas, 2012–2026, dibanding saham biasa dan sesudah pajak dividen 10%:</p>'
            + tb(("Cara", "Unggul sebelum biaya", "Sesudah biaya", "Kejadian"), (("Beli 5 hari sebelum cum, jual di hari cum", "+0,69%", "−0,18%", "653"), ("Beli di hari cum, jual di hari ex", "+0,87%", "0,00%", "658"), ("Beli di hari cum, tahan 20 hari", "+0,26%", "−0,61%", "657")))
            + '<p><b>Polanya nyata.</b> Kedua cara pertama untung di 2012–2019 maupun 2020–2026, dan hilang begitu tanggalnya diganti tanggal palsu.</p>'
            '<p><b>Tetapi bukan untuk berburu dividen:</b> biaya beli dan jual memakan semuanya. Manfaatnya hanya bagi yang memang sudah mau menjual: tunggu sampai hari ex, supaya dividennya didapat dulu. Itu menang di 62 dari 100 kejadian, bukan selalu.</p>'
            '<p class="redup">Hari cum adalah hari terakhir membeli untuk mendapat dividen, hari ex sehari sesudahnya. Pajak dividen Anda bisa berbeda. Bukan saran.</p></div>')


def bagian_pilih250():
    """memilih dari daftar dekat puncak menurut kenaikan setahun (PROTOKOL_pilihdaftar.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    try:
        import pilih250
        rp = pilih250.kotak()
    except Exception as x:
        print("Rapor pilih 250 gagal:", x); rp = "<p>Rapor nyatanya gagal dihitung hari ini.</p>"
    return ('<div class="kotak" id="pilih250"><h3>Calon baru: memilih dari daftar "dekat puncak"</h3><p><b>Saham yang naik paling banyak dalam setahun lebih baik daripada pilihan acak, tetapi jatuhnya juga jauh lebih dalam.</b> Memilih 10 saham dari daftar tiap bulan, sesudah biaya:</p>'
            + tb(("Cara memilih 10 saham", "Hasil 2004–2026 per tahun", "Terdalam 2004–2026", "Hasil 2021–2026 per tahun", "Terdalam 2021–2026"), (("Naik setahun terbesar", "+22,1%", "−65%", "+25,7%", "−66%"), ("Acak, hasil tengah", "+13,5%", "−54%", "+13,5%", "−33%"), ("Seluruh daftar", "+15,5%", "−54%", "+16,4%", "−33%")))
            + '<p><b>Mengapa jadi calon:</b> arahnya sama di 6 dari 6 bursa tanpa short dan di 4 dari 4 masa di Indonesia. Hasilnya mengalahkan semua dari 200 orang yang memilih acak, dan bertahan di kelima uji tekan.</p>'
            '<p><b>Harapan yang wajar lebih kecil:</b> sekitar +0,3% per bulan di atas pilihan acak, sebelum tambahan biaya. Angka di tabel terlalu bagus, karena sebagian saham yang sudah hilang dari bursa tidak ada di data lama.</p>'
            '<p><b>Harganya:</b> modal pernah tinggal sepertiga. Hampir semua orang yang memilih acak mengalami penurunan yang lebih ringan.</p>'
            '<p class="redup">Empat cara lain tidak lolos: naik 5 hari, naik 20 hari, baru mencetak puncak, dan volume yang membesar. Aturan "dekat puncak" dan halaman Kerja bulanan tidak diubah. Bukan saran.</p>' + rp + '</div>')


def bagian_redam250():
    """meredam calon naik setahun terbesar (PROTOKOL_redam250.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="redam250"><h3>Bisakah calon itu dibuat tidak terlalu dalam jatuhnya?</h3><p><b>Belum ada cara yang lolos.</b> Tiga peredam dicoba pada <a href="#pilih250">"naik setahun terbesar"</a> di enam bursa tanpa short:</p>'
            + tb(("Peredam", "Penurunan terdalam mengecil", "Hasil tidak kalah dari seluruh daftar"), (("Menunggu di luar saat pasar lemah", "35%, di 6 dari 6 bursa", "4 dari 6 (perlu 5)"), ("Membuang sepertiga saham paling liar", "9%, di 6 dari 6", "3 dari 6"), ("Bobot kecil untuk saham liar", "6%, di 6 dari 6", "4 dari 6")))
            + '<p><b>Pelajarannya:</b> memilih saham yang lebih tenang hampir tidak menolong, karena jatuh yang dalam datang dari seluruh pasar. Yang benar-benar meredam adalah mengurangi uang di saham, dan itu bisa memakan hasil.</p>'
            '<p class="redup">"Pasar lemah" berarti rata-rata semua saham di bawah rata-rata 10 bulannya. Karena tidak ada yang lolos, data Indonesia sengaja tidak dibuka. Bukan saran.</p></div>')


def bagian_teman():
    """gerak sendiri dan saham teman (PROTOKOL_teman.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="teman"><h3>Naik karena pasar, atau naik sendiri?</h3><p><b>Saham yang naik dengan tenaganya sendiri cenderung melanjutkan, tetapi ini bukan tanda baru.</b> "Naik sendiri" adalah kenaikan setahun setelah dikurangi bagian yang hanya terbawa pasar. Selisih 20% teratas terhadap rata-rata saham lain, per bulan sebelum biaya:</p>'
            + tb(("Diuji pada", "Selisih", "Lolos?"), (("Enam bursa tanpa short", "+0,42%", "ya, 5 dari 6"), ("Indonesia 2004–2026", "+0,77%", "ya, semua masa"), ("Data BEI 2021–2026", "+1,29%", "ya"), ("Di antara saham dengan kenaikan setahun yang mirip", "+0,26%", "<b>tidak</b>, gagal tipis")))
            + '<p><b>Baris terakhir yang menentukan.</b> Sebagian besar keunggulannya sama dengan yang sudah ditangkap oleh "naik setahun" dan "dekat puncak", jadi disimpan sebagai <b>pembanding</b>. Saham pilihannya mengalahkan saham tengah hanya 51 dari 100 kali: untungnya datang dari sedikit saham yang naik besar.</p>'
            '<p>Dipakai untuk meredam <a href="#pilih250">"naik setahun terbesar"</a>, penurunan terdalam hanya mengecil 8% di enam bursa, terlalu sedikit. Data Indonesia untuk bagian ini tidak dibuka.</p>'
            '<p class="redup">Yang gugur: saham yang bergerak searah temannya, saham yang tertinggal dari temannya, kepekaan terhadap pasar, dan saham yang lambat mengikuti pasar (bagus di luar negeri, berbalik di Indonesia). Bukan saran.</p></div>')


def bagian_jatuh():
    """saham mana yang jatuh dalam (PROTOKOL_jatuh.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="jatuh"><h3>Saham mana yang akan jatuh dalam?</h3><p><b>Arah harga sulit ditebak, tetapi risiko jatuhnya cukup bisa.</b> Petunjuk terbaiknya sederhana: seberapa liar geraknya setahun terakhir. Dari 100 saham likuid, yang sempat jatuh 30% atau lebih dalam 6 bulan berikutnya:</p>'
            + tb(("Masa", "20% paling tenang", "Semua saham", "20% paling liar"), (("2004–2011", "11", "22", "34"), ("2012–2018", "8", "21", "33"), ("2019–2026", "12", "28", "49"), ("Data BEI 2021–2026", "7", "26", "50")))
            + '<p><b>Saham paling liar 3 sampai 7 kali lebih sering jatuh dalam</b> dibanding yang paling tenang, dan ini berlaku di setiap masa. Sepuluh tanda lain dicoba untuk memperbaikinya. Tujuh menolong di enam bursa luar negeri, tetapi di Indonesia gabungannya tidak menambah apa pun.</p>'
            '<p><b>Tenang bukan berarti untung.</b> Hasil rata-rata saham tenang kira-kira sama dengan saham lain, hanya jatuh dalamnya lebih jarang. Dan "aman" pun bukan pasti: saat krisis pasar, saham tenang ikut jatuh.</p>'
            '<p class="redup">Syarat "akurat" adalah 90 dari 100 saham tenang tidak jatuh di keempat masa. Hasilnya 89, 92, 88, dan 93, jadi belum lolos. Saham yang dihapus dari bursa sebagian tidak tercatat, maka risiko sebenarnya bisa lebih besar. Bukan saran.</p></div>')


def bagian_nyangkut():
    """sudah rugi 30%: tahan, tambah atau lepas (PROTOKOL_nyangkut.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="nyangkut"><h3>Sudah rugi 30%: tahan, tambah, atau lepas?</h3><p><b>Turun 30% bukan alasan untuk menambah.</b> Di tujuh bursa yang diuji, saham yang sudah turun 30% dari harga beli tidak terbukti lebih bagus daripada saham lain sesudahnya. Peluang kembali ke harga beli:</p>'
            + tb(("Pasar", "Dalam 1 tahun", "Dalam 2 tahun"), (("Indonesia 2004–2011", "42 dari 100", "57"), ("Indonesia 2012–2018", "28", "39"), ("Indonesia 2019–2026", "30", "42"), ("Data BEI 2021–2026", "29", "37"), ("Enam bursa tanpa short", "23 sampai 56", "36 sampai 87")))
            + '<p><b>Dibanding pindah ke rata-rata saham lain</b>, di Indonesia menahan berakhir lebih buruk 64 dari 100 kali sesudah 6 bulan, dan rata-ratanya kalah di setiap masa. Di enam bursa lain rata-ratanya kurang lebih sama. Karena tidak didukung luar negeri, ini <b>pembanding</b>, bukan aturan jual. Perkiraan wajarnya hanya sekitar 1,5% per 6 bulan, kira-kira habis oleh biaya pindah.</p>'
            '<p><b>Cara berpikir yang benar:</b> harga beli Anda tidak diketahui pasar. Tanyakan "kalau hari ini belum punya, apakah saya akan membelinya?" Menambah sama dengan membeli baru.</p>'
            '<p class="redup">Tujuh tanda untuk membedakan mana yang pulih dicoba (gejolak, keadaan pasar, MA200, lama rugi, volume, kenaikan sebelumnya, besarnya transaksi). Tidak ada yang lolos. Sebagian saham yang sudah dihapus tidak tercatat, jadi nasib sebenarnya bisa lebih buruk. Bukan saran.</p></div>')


def bagian_untung50():
    """sudah untung 50%: ambil atau biarkan (PROTOKOL_untung50.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="untung50"><h3>Sudah untung 50%: ambil atau biarkan?</h3><p><b>Naik 50% bukan alasan untuk buru-buru menjual.</b> Hasil 6 bulan berikutnya bila dibiarkan, dibanding pindah ke rata-rata saham lain, sebelum biaya:</p>'
            + tb(("Pasar", "Selisih rata-rata", "Untung habis dalam 1 tahun", "Dalam 2 tahun"), (("Indonesia 2004–2011", "+1,4%", "27 dari 100", "41"), ("Indonesia 2012–2018", "+5,2%", "30", "46"), ("Indonesia 2019–2026", "+3,7%", "43", "57"), ("Data BEI 2021–2026", "+4,3%", "47", "62"), ("Enam bursa tanpa short", "+2,2%", "13 sampai 38", "33 sampai 53")))
            + '<p><b>Tetapi rata-rata ini menipu bila dibaca terlalu cepat.</b> Hanya 41 dari 100 yang mengalahkan rata-rata saham lain; untungnya datang dari sedikit saham yang terus naik jauh. Untuk satu saham, kemungkinan besar Anda tidak merasakannya. "Untung habis" berarti harga sempat kembali ke harga beli.</p>'
            '<p><b>Menjual sebagian</b> memberi hasil di antara keduanya: untung sudah diamankan, tetapi bagian dari kenaikan besar ikut berkurang.</p>'
            '<p>Bandingkan dengan <a href="#nyangkut">saham yang sudah rugi 30%</a>: di Indonesia yang untung cenderung lanjut, yang rugi cenderung tertinggal. Tetapi sebagai cara mengelola banyak saham, bedanya <a href="#kebiasaan">tidak terasa</a>.</p>'
            '<p class="redup">Status: pembanding. Di enam bursa arahnya sama di 5, tetapi buktinya belum sekuat syarat (t 2,4, perlu 3). Perkiraan wajarnya sekitar +2,6% per 6 bulan. Tanda untuk memilih mana yang lanjut naik tidak ada yang lolos di Indonesia. Bukan saran.</p></div>')


def bagian_kebiasaan():
    """cara mengelola 10 saham acak (PROTOKOL_kebiasaan.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="kebiasaan"><h3>Potong yang rugi, atau jual yang untung?</h3><p><b>Untuk hasil jangka panjang, hampir tidak ada bedanya.</b> 300 orang tiruan memegang 10 saham acak dan mengelolanya dengan cara berbeda. Hasil tengah per tahun sesudah biaya, dan penurunan terdalam:</p>'
            + tb(("Cara mengelola", "Indonesia 2004–2026", "Data BEI 2021–2026"), (("Jual yang untung 30%, tahan yang rugi", "+8,0%, terdalam −62%", "−3,2%, terdalam −43%"), ("Jual yang rugi 30%, biarkan yang untung", "+8,2%, terdalam −68%", "−0,8%, terdalam −54%"), ("Tidak pernah menjual", "+8,6%, terdalam −69%", "−0,2%, terdalam −50%"), ("Jual di untung 30% maupun rugi 30%", "<b>+5,2%</b>, terdalam −62%", "<b>−3,5%</b>, terdalam −41%")))
            + '<p><b>Yang jelas merugikan di Indonesia adalah terlalu sering menjual.</b> Menjual di kedua sisi kalah sekitar 3,6% per tahun dari yang hanya menjual yang untung, dan kalah di setiap masa.</p>'
            '<p><b>Ini mengoreksi dugaan kami sendiri.</b> Per kejadian, saham yang <a href="#nyangkut">rugi 30%</a> memang cenderung tertinggal dan yang <a href="#untung50">untung 50%</a> cenderung lanjut. Tetapi dalam satu portofolio kejadian itu jarang, jadi pengaruhnya habis. Di enam bursa lain, menjual yang untung bahkan sedikit lebih baik, walau belum bermakna.</p>'
            '<p>Jadi untung atau rugi terhadap harga beli bukan patokan yang berguna. Saham apa yang dipilih, seberapa sering bertransaksi, dan berapa banyak uang di saham lebih menentukan.</p>'
            '<p class="redup">Saham dipilih acak, diperiksa tiap 20 hari bursa, biaya 0,67% per sisi, belum termasuk dividen. Bukan saran.</p></div>')


def bagian_porsi():
    """porsi uang di saham (PROTOKOL_porsi.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="porsi"><h3>Berapa porsi uang di saham?</h3><p><b>Ini pengatur risiko yang paling bisa diandalkan.</b> Porsi IHSG dijaga tetap tiap bulan, sisanya disimpan dengan bunga 4% setahun. Desember 1994 sampai Desember 2026, sesudah biaya, termasuk perkiraan dividen 2,2% setahun:</p>'
            + tb(("Uang di saham", "Hasil per tahun", "Penurunan terdalam", "Masa 5 tahun yang rugi"), (("25%", "+6,2%", "−17%", "0 dari 100"), ("50%", "+7,9%", "−35%", "0"), ("75%", "+9,2%", "−51%", "6"), ("100%", "+10,2%", "−64%", "10")))
            + '<p><b>Tiap tambahan uang di saham menambah hasil sedikit dan menambah jatuhnya banyak.</b> Dari separuh menjadi seluruhnya, hasil naik 2,3% per tahun, sedangkan penurunan terdalam memburuk dari 35% menjadi 64%.</p>'
            '<p>Sejak 2012 tambahan risikonya tidak dibayar: 25% di saham menghasilkan +4,3% per tahun, 100% di saham +3,9%.</p>'
            '<p class="redup">Dikoreksi 25 Desember 2026: versi pertama belum menghitung dividen dan menyebut semua uang di saham "hampir tidak menambah hasil". Dengan dividen, tambahannya 2,3% per tahun, bukan 1,1%.</p>'
            '<p><b>Mengecilkan porsi saat pasar bergejolak</b> juga dicoba di enam bursa tanpa short. Dibanding porsi tetap dengan jumlah uang yang sama, penurunannya hanya mengecil 3% dan hasilnya kalah di 4 dari 6 bursa. Jadi tidak lolos, dan data Indonesia untuk bagian ini tidak dibuka.</p>'
            '<p class="redup">Dividen diperkirakan dari dua ETF Indonesia di bursa AS (2009–2026) dan dianggap sama setiap tahun. Bunga 4% juga anggapan tetap; bunga sebenarnya berubah-ubah, misalnya jauh lebih tinggi pada 1998. Porsi yang cocok bergantung pada keadaan Anda sendiri. Bukan saran.</p></div>')


def bagian_pasangan():
    """sisa uang: deposito, emas atau dolar (PROTOKOL_pasangan.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="pasangan"><h3>Sisa uang di luar saham: deposito, emas, atau dolar?</h3><p><b>Belum ada pasangan yang terbukti melindungi.</b> Separuh uang di IHSG, separuh lagi di tempat lain, diseimbangkan tiap bulan. Indonesia 2002 sampai Desember 2026, sesudah perkiraan biaya:</p>'
            + tb(("Separuh sisanya", "Hasil per tahun", "Penurunan terdalam", "Pada bulan saham terburuk"), (("Deposito 4%", "+8,1%", "−30%", "+0,3%"), ("Emas", "+13,2%", "−33%", "+1,7%"), ("Dolar tanpa bunga", "+7,5%", "<b>−25%</b>", "<b>+3,4%</b>")))
            + '<p><b>Emas menaikkan hasil, tetapi bukan pelindung yang bisa dipegang.</b> Hasilnya tinggi karena harga emas naik sangat besar di masa ini, dan itu belum tentu berulang. Sejak 2021 emas justru ikut turun pada bulan-bulan terburuk saham (−4,3%), dan penurunan terdalamnya tidak lebih kecil daripada deposito.</p>'
            '<p><b>Dolar meredam di semua masa di Indonesia</b>, karena rupiah biasanya melemah saat IHSG jatuh. Harganya: hampir tidak ada hasil. Di enam bursa lain syaratnya tidak lolos, jadi statusnya pembanding.</p>'
            '<p>Bila rupiah menguat, dolar merugi. Jadi memegang dolar berarti mengurangi risiko sekaligus melepas sebagian untung saat keadaan membaik.</p>'
            '<p class="redup">Penurunan dihitung dari harga akhir bulan, jadi lebih kecil daripada hitungan harian di <a href="#porsi">tabel porsi</a>. Emas dunia dikali kurs, dengan biaya 1% setiap memindahkan uang; emas batangan bisa lebih mahal. IHSG tanpa dividen, deposito dianggap tetap 4%. Bukan saran.</p></div>')


def bagian_pulihpasar():
    """sesudah indeks jatuh 30% (PROTOKOL_pulihpasar.txt); angka tetap s.d. 23 Des 2026"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="pulihpasar"><h3>IHSG sudah jatuh dalam: apakah akan pulih?</h3><p><b>Sejauh ini IHSG selalu pulih, tetapi butuh tahunan.</b> Sejak 1990, IHSG delapan kali turun 30% atau lebih dari puncaknya. Tujuh yang sudah selesai:</p>'
            + tb(("Saat turun 30%", "Sempat turun lagi dalam setahun", "3 tahun kemudian", "Kembali ke puncak lama"), (("April 1991", "−47%", "+7%", "5,7 tahun"), ("Juli 1994", "−8%", "+62%", "2,5 tahun"), ("Agustus 1997", "−30%", "−1%", "6,4 tahun"), ("September 1999", "−21%", "−21%", "4,3 tahun"), ("Mei 2000", "−31%", "−8%", "3,6 tahun"), ("September 2008", "−41%", "+88%", "1,5 tahun"), ("Maret 2020", "−9%", "+53%", "1,6 tahun")))
            + '<p><b>Yang kedelapan sedang berjalan.</b> Batas 30% terlewati 19 Mei 2026, dan sesudah itu IHSG sempat turun 22% lagi. Pada 23 Desember 2026 IHSG di 5.189, yaitu 43% di bawah puncak 9.135 (20 Januari 2026).</p>'
            '<p><b>Turun 30% bukan tanda bahwa dasarnya sudah tercapai.</b> Di 27 bursa lain (130 kejadian), 3 tahun kemudian indeks untung 76 dari 100 kali di pasar berkembang dan 66 di pasar maju. Itu tidak lebih sering daripada membeli di hari biasa (77 dan 73). Yang kembali ke puncak dalam 5 tahun: 71 dan 55 dari 100.</p>'
            '<p>Jadi "pasar akan normal lagi" masuk akal dari sejarah, tetapi kapan waktunya tidak bisa dibaca dari dalamnya penurunan. Uang yang akan dipakai dalam beberapa tahun ke depan paling berisiko di sini.</p>'
            '<p class="redup">Indeks tanpa dividen, belum dikurangi inflasi. Kejadian Indonesia hanya tujuh, terlalu sedikit untuk peluang yang pasti. Hampir semua bursa pembanding di sini membolehkan short. Keadaan sekarang adalah fakta, bukan ramalan. Bukan saran.</p></div>')


def bagian_utuh():
    """aturan dekat puncak x porsi (PROTOKOL_rencana_utuh.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="utuh"><h3>Kalau semuanya digabung, apa yang wajar diharapkan?</h3><p>Aturan <b>dekat puncak</b> yang sudah dikunci, dijalankan dengan sebagian uang; sisanya disimpan dengan bunga 4% setahun. Hasil wajar per tahun, sesudah biaya dan termasuk perkiraan dividen 2,2%:</p>'
            + tb(("Uang di saham", "Wajar 2004–2026", "Penurunan terdalam", "Wajar bila seperti 2021–2026"), (("25%", "+6,8%", "−15%", "+4,4%"), ("50%", "<b>+9,2%</b>", "−30%", "<b>+4,4%</b>"), ("75%", "+11,3%", "−44%", "+4,1%"), ("100%", "+13,0%", "−55%", "+3,6%")))
            + '<p><b>"Wajar" bukan angka masa lalu apa adanya.</b> Keunggulan di masa lalu biasanya sebagian keberuntungan, jadi sudah dikecilkan memakai bukti dari bursa lain. Angka uji apa adanya lebih tinggi: porsi 50% menghasilkan +10,3% per tahun sebelum dividen.</p>'
            '<p><b>Belum layak disebut rencana yang aman.</b> Bila lima tahun ke depan mirip 2021–2026, hasil wajarnya hanya kira-kira sama dengan simpanan 4%, dan menambah uang di saham tidak menolong. Dengan separuh uang di saham, 5 tahun kemudian kalah dari simpanan 8 dari 100 kali menurut sejarah panjang, dan 40 dari 100 kali menurut keadaan 2021–2026.</p>'
            '<p>Yang menentukan hasil akhirnya terutama keadaan pasar, lalu porsi uang, baru cara memilih saham.</p>'
            '<p class="redup">Dikoreksi 25 Desember 2026: versi pertama belum menghitung dividen, sehingga porsi 50% pada 2021–2026 tertulis +3,3%, di bawah simpanan.</p>'
            '<p class="redup">Penurunan dari harga akhir bulan. Dividen dianggap sama dengan rata-rata pasar; bunga 4% adalah anggapan. Berlaku untuk uang kecil per saham, lihat <a href="#kapasitas">kapasitas</a>. Bukan saran.</p></div>')


def bagian_lama2000():
    """tiga aturan terkunci pada masa sebelum 2005 (PROTOKOL_2000.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="sebelum2005"><h3>Ujian ulang di masa yang belum pernah dilihat</h3><p><b>Tiga aturan yang dikunci diuji sekali pada 13 bursa luar negeri sebelum 2005. Tidak satu pun terbukti ulang.</b> Aturannya tidak diubah. Angka di bawah adalah selisih terhadap rata-rata pembandingnya, sebelum biaya:</p>'
            + tb(("Aturan", "Bursa tanpa short", "10 bursa lain", "Gabungan", "Bursa yang positif", "Putusan"), (("Dekat puncak, per bulan", "−0,44%", "+1,05%", "+0,06%", "7 dari 13", "tidak memutuskan"), ("Naik setahun terbesar, per bulan", "−0,08%", "+1,10%", "+0,28%", "11 dari 13", "tidak memutuskan"), ("Tertinggi 3 tahun, per 20 hari", "+2,52%", "+0,40%", "+2,43%", "9 dari 12", "tidak memutuskan")))
            + '<p><b>Yang paling perlu diperhatikan: "dekat puncak" minus di bursa tanpa short</b>, yaitu Tiongkok, Malaysia, dan Mesir, padahal bursa seperti itulah yang paling mirip BEI. Minusnya belum cukup kuat untuk menyatakan aturannya salah, tetapi jelas bukan dukungan.</p>'
            '<p><b>Harapan wajar dekat puncak kemudian dihitung ulang</b> dengan mengutamakan bursa tanpa short dan memasukkan masa sebelum 2005. Hasilnya +0,67% per bulan, jadi angka yang dipakai selama ini, +0,59% sebelum biaya, bertahan dan tidak dinaikkan. Sesudah biaya nyata sekitar 0,5%, sisanya hanya kira-kira +0,1% per bulan.</p>'
            '<p><b>Apakah daftar saham luar negerinya terlalu bagus?</b> Diperiksa dengan mengambil saham merata menurut nomor kode, bukan dari nama yang dikenal. Hasil dekat puncak di Malaysia +0,96% (nama dikenal +0,77%), Taiwan +0,50% (+0,57%), dan Hong Kong +0,66% (+0,30%). Jadi dugaan itu tidak terbukti.</p>'
            '<p><b>Tiongkok tetap pengecualian:</b> Shanghai −0,31% dan Shenzhen −0,43% per bulan pada masa tanpa short. Aturan ini tidak berlaku di semua bursa.</p>'
            '<p>Tidak memutuskan berarti masih bisa benar dan masih bisa kebetulan. Yang akan menentukan adalah rapor nyata yang dicatat sejak akhir Desember 2026.</p>'
            '<p class="redup">Data yang tersedia pendek, sebagian besar 4 tahun per bursa, dan hanya memuat saham yang sekarang masih tercatat. Sebelum 2001 isinya terutama Tiongkok dan India. Bukan saran.</p></div>')


def bagian_fraksi():
    """menekan biaya dekat puncak (PROTOKOL_fraksi.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="fraksi"><h3>Bisakah biaya transaksinya ditekan?</h3><p><b>Bisa, dengan lebih jarang mengganti saham, bukan dengan menghindari saham berfraksi mahal.</b> Aturan dekat puncak di BEI, Maret 2021 sampai 2026, dengan harga beli dan jual yang sebenarnya. Angka per bulan di atas rata-rata saham likuid:</p>'
            + tb(("Cara", "Sebelum biaya", "Biaya", "Sesudah biaya", "Saham berganti tiap bulan"), (("Aturan semula", "+1,67%", "0,51%", "+1,17%", "38%"), ("Lewati saham berfraksi mahal", "+1,57%", "0,48%", "+1,10%", "46%"), ("Lewati saham berjarak jual-beli lebar", "+1,67%", "0,57%", "+1,11%", "48%"), ("Fraksi murah, dan saham ditahan lebih lama", "+1,39%", "<b>0,25%</b>", "+1,14%", "22%")))
            + '<p>Menghindari saham mahal membuat daftarnya lebih pendek, sehingga saham lebih sering berganti dan penghematannya hilang. Cara terakhir menahan saham selama masih termasuk 40% terdekat ke puncak. Biayanya separuh, hasil bersihnya hampir sama, jadi <b>tidak lolos sebagai perbaikan</b> dan disimpan sebagai pembanding.</p>'
            '<p>Angka di atas adalah hasil uji satu masa yang bagus. Harapan wajarnya jauh lebih kecil, +0,59% per bulan sebelum biaya. Bila keunggulannya memang sekecil itu, transaksi yang jarang menjadi makin penting.</p>'
            '<p class="redup">Fraksi adalah langkah harga terkecil di BEI: Rp1 di bawah Rp200, Rp2 di bawah Rp500, Rp5 di bawah Rp2.000. Berfraksi mahal berarti satu langkahnya lebih dari 0,5% harga. Bukan saran.</p></div>')


def bagian_dividen_ubah():
    """dividen naik / dipotong / berhenti (PROTOKOL_dividen_ubah.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="dividenubah"><h3>Dividen dinaikkan atau dipotong: tanda arah harga?</h3><p><b>Hampir tidak, bila Anda baru masuk sesudah tanggal ex.</b> Diuji di 17 bursa luar negeri. Angka per bulan dibanding rata-rata semua saham di bursa itu, dividen ikut dihitung, sebelum biaya:</p>'
            + tb(("Dividen setahun terakhir", "6 bursa tanpa short", "11 bursa lain"), (("Naik 10% atau lebih", "+0,11%", "+0,10%"), ("Baru naik, 3 bulan terakhir", "−0,02%", "−0,04%"), ("Dipotong atau berhenti", "−0,13%", "−0,01%"), ("Mulai membagi lagi", "+0,03%", "+0,25%"), ("Tidak membagi 2 tahun", "+0,11%", "+0,04%")))
            + '<p><b>Tidak ada yang lolos</b>, jadi aturan ini tidak dibuka di data Indonesia. Saham yang menaikkan dividen memang sedikit lebih baik di 13 dari 17 bursa, tetapi hanya sekitar 0,1% per bulan. Satu kali beli dan jual saja sudah lebih mahal dari itu.</p>'
            '<p>Artinya: dividen yang dipotong bukan alasan cukup untuk menjual sesudah tanggal ex, dan dividen yang naik bukan alasan cukup untuk membeli.</p>'
            '<p class="redup">Yang tidak diuji: gerak harga pada hari pengumuman, karena tanggal pengumuman tidak ada di data. Catatan dividen Yahoo bisa berlubang. Bukan saran.</p></div>')


def bagian_sepi():
    """jenis saham: dividen, sepi, sepi & dekat puncak (PROTOKOL_jenis.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="sepi"><h3>Saham yang sepi transaksinya: lebih untung?</h3><p><b>Di atas kertas ya, sesudah biaya tidak.</b> Yang disebut sepi di sini: 20% saham dengan nilai transaksi terkecil, tetapi masih di atas Rp1 miliar per hari. Di Indonesia hasilnya +0,92% per bulan di atas rata-rata saham likuid. Lalu pola ini diuji lebih keras:</p>'
            + tb(("Uji", "Hasil", "Lolos?"), (("Biaya beli dan jual nyata, BEI 2021–26", "+0,92% − 0,86% = <b>+0,06%</b>", "tidak"), ("Tanpa 20 saham penyumbang terbesar", "minus di 2 dari 4 masa; 20 saham itu menyumbang 94% untung", "tidak"), ("Hanya saham di atas Rp3 miliar per hari", "minus di 3 dari 4 masa", "tidak"), ("Baru dibeli 5 hari kemudian", "tetap plus", "ya")))
            + '<p>Bila ditahan setahun, 45% saham sepi untung, sama dengan saham lain. Keunggulannya datang dari segelintir saham yang melonjak, bukan dari kebanyakan saham.</p>'
            '<h3>Sepi dan sekaligus dekat puncak</h3><p>Perpaduan ini tampak bagus di Indonesia. Karena dugaannya lahir dari angka Indonesia, buktinya harus dari luar negeri. Selisihnya terhadap aturan dekat puncak saja, per bulan:</p>'
            + tb(("Bursa", "Selisih", "Lebih baik di"), (("6 bursa tanpa short", "−0,12%", "2 dari 6"), ("11 bursa lain", "+0,29%", "10 dari 11"), ("Contoh saham merata (4 bursa)", "−0,32%", "1 dari 4")))
            + '<p>Baris terakhir memakai saham yang diambil merata, bukan hanya nama yang masih dikenal sekarang. Di situ keunggulannya hilang. <b>Jadi perpaduan ini pembanding, dan aturan dekat puncak tidak diubah.</b></p>'
            '<p>Yang juga diuji dan tidak lolos: dividen besar, rajin membagi dividen 5 tahun, dan rajin membagi sekaligus tenang.</p>'
            '<p class="redup">Sebelum biaya kecuali disebutkan. Dividen ikut dihitung. Bukan saran.</p></div>')


def bagian_isipasar():
    """isi pasar sebagai tanda arah pasar (PROTOKOL_isipasar.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="isipasar"><h3>Banyak saham ikut naik: tanda pasar sehat?</h3><p><b>Sedikit membantu, tetapi belum terbukti.</b> Lima tanda dari isi pasar diuji di 17 bursa luar negeri. Angkanya adalah kenaikan seluruh pasar 60 hari bursa kemudian, dibanding keadaan biasa:</p>'
            + tb(("Tanda", "6 bursa tanpa short", "11 bursa lain", "Lolos?"), (("60% saham atau lebih di atas rata-rata 200 hari", "+2,7%", "+1,5%", "tidak"), ("Pasar dekat puncak, tetapi kurang dari separuh saham yang ikut", "terlalu jarang", "−1,7%", "tidak"), ("Semua saham bergerak seragam", "−1,2%", "+2,6%", "tidak"), ("30% saham atau lebih di harga terendah setahun", "−1,1%", "−1,2%", "tidak"), ("Bangkit cepat dari lesu", "+0,9%", "−0,2%", "tidak")))
            + '<p>Tanda pertama searah di semua 17 bursa. Saat menyala, pasar naik 69 dari 100 kali, biasanya 63, di enam bursa tanpa short. Tetapi bursa dunia bergerak bersama, sehingga buktinya masih lemah. Keunggulannya juga menyusut menjadi sekitar 1% bila arah pasarnya sendiri sudah dilihat. Statusnya <b>pembanding</b>.</p>'
            '<p><b>Banyak saham di harga terendah bukan tanda beli.</b> Sesudahnya pasar lebih jarang naik dan lebih sering turun lagi 10% atau lebih, walau kejadiannya sedikit.</p>'
            '<p class="redup">Tidak ada yang lolos di luar negeri, jadi data Indonesia tidak dibuka. Bukan saran.</p></div>')


def bagian_arah():
    """apakah pola terpasang benar-benar menunjuk arah (PROTOKOL_arah.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="arah"><h3>Sesudah lonjakan: benar tanda turun, atau cuma bergerak liar?</h3><p><b>Arah turunnya nyata, tetapi jauh lebih lemah daripada angka 94%.</b> Lonjakan berarti naik 7% atau lebih dengan volume 5 kali biasa. Dihitung dari harga buka besoknya, BEI 2020–2026, 2.079 kejadian:</p>'
            + tb(("Dalam 10 hari", "Sesudah lonjakan", "Hari biasa"), (("Sempat 2% lebih murah", "94%", "79%"), ("Sempat 2% lebih mahal", "82%", "75%"), ("Turun 2% <b>lebih dulu</b>, menurut harga tutup", "<b>71%</b>", "55%"), ("Turun 5% lebih dulu", "67%", "53%")))
            + '<p>Angka 94% mudah tercapai karena harganya bergerak banyak ke dua sisi. Ukuran yang adil adalah mana yang datang lebih dulu. Dengan ukuran itu tandanya tetap ada: menunggu lebih sering mendapat harga yang lebih murah daripada harga buka. Hasil akhirnya belum terbukti lebih besar.</p>'
            '<h3>Berlaku juga di luar negeri</h3><p>Dihitung dari harga tutup hari berikutnya, porsi yang turun 2% lebih dulu:</p>'
            + tb(("Bursa", "Sesudah lonjakan", "Hari biasa", "Lebih sering turun di"), (("6 bursa tanpa short", "55%", "47%", "6 dari 6"), ("11 bursa lain", "53%", "47%", "8 dari 11"), ("Indonesia 2004–2026", "57%", "52%", "4 dari 4 masa")))
            + '<p>Dari harga tutup selisihnya mengecil. Penyebabnya, penurunan banyak terjadi pada hari pertama: 73 dari 100 tutup di bawah harga bukanya, hari biasa 58.</p>'
            '<p><b>Dua pola lain:</b> naik 15% tanpa volume besar tetap calon, karena kejadiannya di bursa tanpa short terlalu sedikit. Jatuh 15% dalam 5 hari bukan tanda pantulan: di Indonesia, 55% turun 8% lagi lebih dulu, hampir sama dengan biasanya.</p>'
            '<p class="redup">Yang tidak menyentuh kedua batas tidak dihitung dalam porsi "lebih dulu". Bukan saran.</p></div>')


def bagian_tertinggal():
    """bursa yang tertinggal dari bursa lain (PROTOKOL_tertinggal.txt); angka tetap 26 Des 2026"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="tertinggal"><h3>IHSG tertinggal jauh dari bursa lain: akan mengejar?</h3><p><b>Belum tentu. Bursa yang tertinggal tidak terbukti mengejar.</b> Saat ini IHSG yang terburuk dari 29 bursa, dihitung dalam dolar sampai Desember 2026:</p>'
            + tb(("Selama", "IHSG", "Bursa yang di tengah"), (("1 tahun", "−45%", "+2%"), ("3 tahun", "−40%", "+40%"), ("5 tahun", "−39%", "+37%")))
            + '<p>Bagaimana nasib bursa lain yang pernah seperti itu? Data 28 bursa sejak 2004, dibanding rata-rata semua bursa:</p>'
            + tb(("Keadaan", "Sesudahnya", "Mengalahkan rata-rata"), (("Termasuk 20% terburuk selama 3 tahun", "−0,6% dalam 1 tahun", "42 dari 100"), ("Termasuk 20% terburuk selama 5 tahun", "−2,7% dalam 3 tahun", "41 dari 100"), ("Terburuk 3 tahun, tetapi sudah mulai naik", "−3,4% dalam 1 tahun", "34 dari 100"), ("Termasuk 20% terbaik selama 1 tahun", "+0,5% dalam 1 tahun", "48 dari 100")))
            + '<p>Tidak ada yang lolos. Dalam dolar, bursa yang tertinggal 3 tahun untung setahun kemudian pada 53 dari 100 kali. Jadi "sudah jatuh paling dalam" saja <b>bukan alasan masuk</b>. Pemulihan perlu sebab, misalnya rupiah yang berhenti melemah dan perbaikan aturan bursa; itu dipantau di <a href="#normal">bagian pasar normal</a>.</p>'
            '<p class="redup">Baru sekitar 20 tahun data, jadi buktinya lemah ke dua arah. Tanpa dividen. Bukan ramalan dan bukan saran.</p></div>')


def bagian_dibuka():
    """ARA, ARB, lepas, IPO dari harga buka besok (PROTOKOL_kunci2arah.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="dibuka"><h3>Terkunci ARA atau ARB: masih ada arah sesudah pasar buka?</h3><p><b>Hampir tidak. Geraknya sudah terjadi di harga buka.</b> Ketepatan 94–95% pada pola ARA dan ARB dihitung dari harga tutup, padahal orang baru bisa membeli atau menjual besoknya. Dari harga buka besok, seberapa sering harga bergerak 5% ke arah pola lebih dulu daripada 5% ke arah sebaliknya? BEI 2020–2026:</p>'
            + tb(("Pola", "Arah pola", "Searah lebih dulu", "Hari biasa", "Masih ada arah?"), (("Terkunci ARA (951)", "naik", "39%", "45%", "tidak, malah berlawanan"), ("Terkunci ARB (8.713)", "turun", "58%", "57%", "tidak"), ("ARB dalam (1.725)", "turun", "63%", "56%", "tidak; terbalik sejak 2024"), ("Lepas dari ARA (438)", "turun", "59%", "56%", "tidak"), ("IPO lepas ARA (57)", "turun", "67%", "55%", "belum cukup data"), ("<b>Lonjakan</b> (2.079)", "turun", "<b>67%</b>", "53%", "<b>ya, di semua masa</b>")))
            + '<p><b>Sesudah ARA, membeli di pembukaan lebih sering rugi.</b> Harga buka tengahnya sudah 4,8% lebih tinggi, lalu dari buka sampai tutup hari itu tengahnya turun 3,1%.</p>'
            '<p><b>Sesudah ARB, menjual di pembukaan juga tidak lagi unggul.</b> Yang tetap benar: antreannya sering tidak laku, jadi saham yang terkunci ARB sulit dijual.</p>'
            '<p class="redup">Kolom harga buka resmi banyak yang kosong sebelum Desember 2024. Yang kosong diisi harga buka Yahoo, hanya bila masuk rentang harga resmi hari itu. Bukan saran.</p></div>')


def bagian_jualbuka():
    """pemegang saham yang baru melonjak: jual di buka atau tahan (PROTOKOL_jualbuka.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="jualbuka"><h3>Saham yang saya pegang baru melonjak: jual di harga buka besok?</h3><p><b>Menjual hanya untuk membeli lagi lebih murah tidak terbukti untung.</b> Harganya memang lebih sering turun, tetapi biaya dan sedikit saham yang terus terbang menghabiskan untungnya. BEI 2020–2026, 1.724 lonjakan, dihitung dari harga buka besoknya:</p>'
            + tb(("Sesudah", "Lebih murah pada", "Gerak tengah", "Gerak rata-rata", "Jual lalu beli lagi, bersih"), (("1 hari", "70%", "−3,2%", "−2,2%", "+0,7%, belum meyakinkan"), ("5 hari", "66%", "−4,4%", "−1,8%", "+0,2%"), ("10 hari", "62%", "−4,9%", "−0,8%", "−0,8%"), ("20 hari", "62%", "−6,1%", "+1,0%", "−2,5%"), ("60 hari", "65%", "−11,4%", "+2,1%", "−3,6%")))
            + '<p><b>Bila memang sudah mau menjual, harga buka lebih sering lebih baik daripada harga tutup hari itu</b> (calon, belum terbukti). Harga bukanya lebih tinggi pada 70 dari 100 kejadian, rata-rata 2,2%, dan searah di semua masa sejak 2015. Di bursa lain tanpa short hal ini tidak lolos: searah hanya di 1 dari 3 bursa yang datanya cukup.</p>'
            '<p class="redup">Harga buka tidak harus tepat didapat: harga rata-rata transaksi hari itu juga di atas harga tutup pada 75 dari 100 kejadian. Ini soal jam menjual, bukan anjuran menjual. Bukan saran.</p></div>')


def bagian_terbang():
    """lonjakan mana yang terus naik (PROTOKOL_terbang.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="terbang"><h3>Lonjakan mana yang terus naik, mana yang jatuh?</h3><p><b>Dua ciri membedakannya di Indonesia, tetapi belum terbukti.</b> Gerak 20 hari dari harga buka besoknya, dikurangi rata-rata saham lain:</p>'
            + tb(("Lonjakan yang", "2015–2019", "2020–2023", "2024–2026"), (("membawa harga ke tertinggi 250 hari", "+8,6%", "+10,8%", "+4,9%"), ("tidak sampai tertinggi 250 hari", "−1,9%", "+1,1%", "−2,7%"), ("datang sesudah harga turun 20% dalam 60 hari", "−4,4%", "−2,5%", "−4,5%"), ("tidak didahului penurunan itu", "+0,9%", "+5,0%", "+0,3%")))
            + '<p>Rata-rata itu terangkat oleh sedikit saham. Di kelompok tertinggi 250 hari, yang naik 20% atau lebih hanya 21–28 dari 100, dan pada 2024–2026 nilai tengahnya tetap turun 4,0%.</p>'
            '<p><b>Di bursa tanpa short, keduanya tidak lolos.</b> Ciri tertinggi 250 hari searah hanya di 2 dari 4 bursa; ciri sesudah turun 20% hanya punya 2 bursa dengan data cukup. Karena itu statusnya pembanding dan aturan lonjakan tidak diubah.</p>'
            '<p class="redup">Enam ciri lain tidak membedakan: tutup di harga tertinggi, terkunci ARA, harga di bawah Rp200, asing beli, saham ramai, dan naik 15% atau lebih. Bukan saran.</p></div>')


def bagian_sahambaru():
    """perusahaan yang menambah jumlah saham (PROTOKOL_sahambaru.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="sahambaru"><h3>Perusahaan menambah jumlah saham: tanda buruk untuk setahun?</h3><p><b>Belum terbukti menurunkan harga, tetapi sahamnya lebih sering jatuh dalam.</b> Jumlah saham bertambah karena rights issue, penjualan saham ke pihak tertentu, atau utang yang diubah menjadi saham. Pemecahan saham tidak dihitung. BEI 2021–2026:</p>'
            + tb(("Dalam 12 bulan terakhir", "Hasil per bulan, dibanding saham lain", "Jatuh 30% dalam 120 hari", "Saham dengan gejolak mirip"), (("Bertambah 5% atau lebih (136 saham)", "−0,1%", "40%", "32%"), ("Bertambah 25% atau lebih (71 saham)", "−1,7%, belum meyakinkan", "44%", "33%")))
            + '<p>Hasil bulanannya tidak lolos. Risiko jatuh yang lebih besar searah di dua paruh waktu, tetapi baru saya periksa sesudah hasil pertama terlihat. Karena itu statusnya pembanding, bukan aturan.</p>'
            '<p>Yang sudah terpasang tetap berlaku: pada 5 hari sesudah tanggal ex rights issue, saham biasanya kalah dari IHSG (sampelnya kecil).</p>'
            '<p class="redup">Hanya enam tahun data dan tanpa bursa pembanding. Bukan saran.</p></div>')


def bagian_jam():
    """jam beli/jual sesudah saham naik kemarin (PROTOKOL_jam.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="jam"><h3>Kemarin naik banyak: beli atau jual jam berapa hari ini?</h3><p><b>Nyata di BEI: harga paginya cenderung lebih mahal daripada harga tutup.</b> Makin besar kenaikan kemarin, makin besar selisihnya. Gerak dari harga buka sampai tutup, 2015–2026, lonjakan volume dihitung terpisah:</p>'
            + tb(("Kemarin", "Rata-rata", "Nilai tengah", "Turun / naik", "Nyata?"), (("naik kurang dari 2%", "−0,1%", "−0,2%", "50 / 36 dari 100", "tidak"), ("naik 2–5%", "−0,2%", "−0,6%", "56 / 35 dari 100", "belum"), ("<b>naik 5–10%</b> (22.809)", "−0,6%", "−1,1%", "60 / 33 dari 100", "<b>ya, di 4 masa</b>"), ("<b>naik 10–20%</b> (5.139)", "−1,0%", "−2,0%", "63 / 32 dari 100", "<b>ya, di 4 masa</b>"), ("naik 7% atau lebih dengan volume 5 kali (2.518)", "−2,1%", "−3,0%", "69 / 26 dari 100", "ya, di 4 masa")))
            + '<p>Bagi orang yang <b>memang sudah memutuskan</b> membeli atau menjual saham yang kemarin naik 5–20%:</p><ul><li><b>Pembeli:</b> membeli menjelang tutup lebih murah pada 59 dari 100 kejadian, rata-rata 0,3%. Itu sudah termasuk saat tidak kebagian karena saham terkunci ARA. Menunggu 3 atau 5 hari tidak membantu.</li><li><b>Penjual:</b> harga rata-rata transaksi hari itu di atas harga tutup pada 63 dari 100 kejadian, rata-rata 0,6%. Jadi jangan menunggu sampai tutup.</li></ul>'
            '<p>Sudah dicoba dijatuhkan: harga buka resmi saja, saham ramai saja, satu saham satu suara, dan tanpa saham terkunci ARA. Semuanya bertahan. Ketika gerak kemarin diganti gerak lima hari sebelumnya, efeknya hilang.</p>'
            '<p class="redup">Ini hanya soal jam, bukan alasan membeli atau menjual, dan untungnya tidak menutup biaya beli-jual. Khas bursa: di Tiongkok arahnya berlawanan. Bukan saran.</p></div>')


def bagian_nasib():
    """nasib satu saham yang dipegang lama (PROTOKOL_nasib.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="nasib"><h3>Pilih satu saham lalu pegang lama: seperti apa nasibnya?</h3><p><b>Kebanyakan saham kalah dari IHSG.</b> Saya menghitung semua saham yang ramai pada awal tiap tahun, dipegang 5 tahun, dividen ditanam lagi. Dari 18 tahun mulai (2005–2022), di 17 tahun kurang dari separuh saham mengalahkan IHSG. Yang mulai 2011–2022 hanya 21–39 dari 100.</p>'
            '<p>Rata-ratanya tetap bagus karena sedikit saham naik sangat besar. Bila yang dipilih hanya satu, kemungkinan besar bukan saham itu yang terpilih.</p>'
            '<p><b>Seberapa besar bedanya bila disebar?</b> Saham dipilih acak, dipegang 5 tahun, sudah dipotong biaya, mulai 2011–2022:</p>'
            + tb(("Jumlah saham", "Mengalahkan deposito", "Rugi", "Rugi 30% atau lebih"), (("1", "34%", "57%", "39%"), ("3", "42%", "46%", "22%"), ("5", "43%", "41%", "15%"), ("10", "47%", "32%", "7%"), ("20", "53%", "23%", "2%")))
            + '<p>Menyebar tidak menaikkan hasil rata-rata. Gunanya memperkecil peluang rugi besar. Untuk yang mulai 2005–2010 hasilnya jauh lebih baik (satu saham mengalahkan deposito pada 66 dari 100), karena pasar saat itu naik tajam.</p>'
            '<p><b>Saham IPO tidak berbeda.</b> Dibeli 60 hari bursa sesudah tercatat lalu dipegang 3 tahun, 47 dari 100 mengalahkan saham lama yang di tengah (460 IPO).</p>'
            '<p class="redup">Dugaan awal saya, "kebanyakan saham kalah dari deposito", tidak lolos syarat: benar di 12 dari 18 tahun mulai, perlu 13. Perbandingan dengan IHSG baru dilihat sesudahnya. Jendela 5 tahun saling tumpang tindih, dan saham yang sudah dihapus tidak ada di data, jadi kenyataannya mungkin lebih buruk. Deposito dihitung 4% bersih per tahun. Bukan saran.</p></div>')


def bagian_ciri3():
    """ciri saham untuk pegangan 3 tahun (PROTOKOL_ciri3.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="ciri3"><h3>Pegang 3 tahun: ciri apa yang mengurangi rugi besar?</h3><p><b>Dua ciri: membayar dividen dan bergerak tenang.</b> Statusnya calon kuat. Semua saham ramai di BEI, dibeli awal tahun 2005–2023, dipegang 3 tahun, dividen ditanam lagi:</p>'
            + tb(("Saat dibeli", "Rugi 50% atau lebih", "Rugi", "Nilai tengah", "Rata-rata"), (("<b>dividen dan tenang</b>", "<b>9%</b>", "45%", "+8%", "+40%"), ("tenang, tanpa dividen", "22%", "53%", "−3%", "+45%"), ("dividen, tetapi liar", "20%", "56%", "−9%", "+25%"), ("<b>tanpa dividen dan liar</b>", "<b>33%</b>", "64%", "−27%", "+33%")))
            + '<p>"Dividen" berarti membayar dividen dalam 12 bulan terakhir. "Tenang" berarti gejolak harian setahun terakhirnya lebih kecil daripada saham yang di tengah.</p>'
            '<p><b>Batas pentingnya:</b></p><ul><li>Kelompok terbaik pun rugi pada 45 dari 100 kejadian.</li><li>Hanya 37–39 dari 100 saham berciri dividen atau tenang yang mengalahkan IHSG; yang tidak berciri itu 27 dari 100.</li><li>Hasil rata-ratanya tidak jauh berbeda. Gunanya menghindari rugi besar, bukan mengejar untung besar.</li></ul>'
            '<p><b>Cara mengujinya.</b> Ciri ini dicari di bursa tanpa short, diperiksa di Hong Kong, Malaysia, Tiongkok dan Taiwan (searah di 4 dari 4), lalu dibuka sekali di Indonesia. Hasilnya bertahan pada saham sangat ramai, satu saham satu suara, bulan beli lain, tanpa bank dan barang konsumsi, serta harga resmi BEI yang memuat saham yang dihapus.</p>'
            '<p>Yang tidak lolos untuk 3 tahun: sedang naik setahun terakhir, dekat harga tertinggi, dan sudah jatuh 3 tahun.</p>'
            '<p class="redup">Syarat tahap pertama mustahil dipenuhi karena hanya tiga bursa yang datanya cukup, jadi buktinya saya tambah dengan empat bursa baru. Jendela 3 tahun saling tumpang tindih. Bukan saran.</p></div>')


def bagian_bukalagi():
    """harga modal pemegang + dibuka lagi sesudah berhenti (PROTOKOL_modalpemegang.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="bukalagi"><h3>Berhenti diperdagangkan, lalu dibuka lagi dan turun</h3><p><b>Di BEI ini tanda bahaya.</b> Saham ramai yang tidak diperdagangkan 5 hari bursa atau lebih, lalu turun 5% atau lebih pada hari pertama dibuka. Ada 69 kejadian, 2020–2026, dihitung 20 hari sejak tutup hari berikutnya:</p>'
            + tb(("Dalam 20 hari", "Saham itu", "Saham biasa"), (("Rugi", "<b>72%</b>", "54%"), ("Kalah dari rata-rata pasar", "67%", "–"), ("Selisih dari rata-rata pasar, nilai tengah", "−14,8%", "–"), ("Turun lagi 10% atau lebih", "52%", "–")))
            + '<p><b>Masalahnya: keluar pun sulit.</b> Pada 55 dari 69 kejadian, hari pertama ditutup tanpa satu pun antrean beli. Sehari sesudahnya masih 44 dari 69. Jadi perlindungannya ada sebelum berhenti: jangan menaruh terlalu banyak uang di satu saham.</p>'
            '<p><b>Batasnya:</b> kejadiannya sedikit, dan sejak 2024 selisihnya mengecil (3–9%). Di bursa luar selisihnya lebih kecil (4%), dan saham itu tidak lebih sering rugi daripada saham biasa. Statusnya pembanding. Yang dibuka lagi tanpa turun juga bukan tanda beli.</p>'
            '<h3 id="modalpemegang">Harga modal rata-rata para pemegang</h3><p>Taksirannya: rata-rata harga setahun terakhir, ditimbang volume. <b>Mengurutkan saham menurut untung-rugi pemegangnya tidak menambah apa pun</b> sesudah disamakan dengan pola dekat puncak dan naik setahun.</p>'
            '<p>Satu kejadian menarik: saham yang lama di bawah harga modal, lalu menembus ke atas. Di enam bursa tanpa short, saham itu <b>kalah</b> 0,9% dari pasar dalam 20 hari. Mungkin karena yang lama rugi menjual begitu balik modal. Di Indonesia arahnya sama (−0,7%), tetapi belum cukup kuat, jadi hanya pembanding. Gunanya: menembus harga rata-rata itu bukan alasan membeli.</p><p class="redup">Bukan saran.</p></div>')


def bagian_berlipat():
    """saham yang sudah berlipat dua dalam 60 hari bursa (PROTOKOL_berlipat.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="berlipat"><h3>Sudah naik dua kali lipat dalam 3 bulan: ikut atau keluar?</h3><p><b>Mirip lotre, bukan pola.</b> Kebanyakan mengecewakan, sedikit sekali yang melesat lagi. Ada 289 kejadian pada harga resmi BEI 2020–2026, dihitung sejak tutup hari berikutnya:</p>'
            + tb(("Sesudahnya", "Hasil"), (("Rugi dalam 120 hari", "67% (saham biasa 64%)"), ("Nilai tengah 120 hari", "<b>−21%</b>"), ("Berlipat dua lagi dalam 120 hari", "10%"), ("Pernah turun separuh dalam 250 hari", "<b>38%</b> (semua saham 17%)"), ("Kembali ke sekitar harga asal dalam setahun", "40%"), ("Kembali ke sekitar harga asal dalam dua tahun", "<b>59%</b>")))
            + '<p><b>Rata-ratanya menipu.</b> Rata-rata, saham ini mengalahkan pasar 5%. Tetapi tanpa 5% kejadian terbaik, hasilnya menjadi kalah 10%. Orang yang memegang satu saham seperti ini hanya menang di 33 dari 100 percobaan; dengan sepuluh saham, sekitar 50 dari 100.</p>'
            '<p>Keunggulan itu juga hilang bila batasnya digeser. Saham yang naik 1,5 kali: setara pasar. Yang naik 3 kali: kalah sekitar 14%, walau kejadiannya sedikit.</p>'
            '<p><b>Sesudah berlipat lalu turun 20% dari puncaknya?</b> Turunnya itu tidak memberi tanda apa pun, baik untuk keluar maupun untuk membeli lagi.</p>'
            '<p><b>Gunanya bagi pemegang:</b> kenaikan cepat menggandakan risiko jatuh separuh, terutama karena sahamnya memang liar. Yang perlu diperiksa adalah besarnya porsi saham itu di antara seluruh uang Anda.</p>'
            '<p class="redup">Di sepuluh bursa luar, nilai tengah gabungannya juga kalah 14–16% dari pasar. Tetapi tidak ada hasil yang mencapai batas bukti yang dikunci, jadi statusnya pembanding. Bukan saran.</p></div>')


def bagian_akumulasi():
    """akumulasi diam-diam: transaksi ramai, harga diam (PROTOKOL_akumulasi.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="akumulasi"><h3>"Akumulasi diam-diam": ramai berminggu-minggu, harga diam</h3><p><b>Tandanya akan bergerak besar, bukan akan naik.</b> Yang dihitung: nilai transaksi 20 hari terakhir minimal 3 kali biasanya, ramainya bertahan, dan harganya bergerak paling banyak 5%. Ada 1.030 catatan pada harga resmi BEI 2020–2026:</p>'
            + tb(("Dalam 60 hari", "Ramai, harga diam", "Harga diam, transaksi biasa", "Saham yang sama liarnya"), (("Sempat naik 20%", "39%", "22%", "32%"), ("Sempat turun 20%", "33%", "20%", "38%"), ("<b>Salah satunya</b>", "<b>66%</b>", "40%", "64%"), ("Rugi di akhir", "60%", "58%", "–")))
            + '<p>Dilihat dari sisi naiknya saja, polanya tampak hebat: 39% lawan 22%. Begitu sisi turunnya ikut dihitung dan dibandingkan dengan saham yang sama liarnya, bedanya hampir habis.</p>'
            '<p><b>Petunjuk bandar yang biasa dipakai tidak membantu.</b> Selisih rata-rata 60 hari dari saham pembandingnya:</p>'
            + tb(("Saat ramai dan diam", "Selisih rata-rata", "Catatan"), (("Asing beli bersih", "+11%", "109"), ("Asing <b>jual</b> bersih", "+13%", "155"), ("Ukuran per transaksi membesar", "+3%", "222"), ("Ukuran per transaksi mengecil", "+4%", "109")))
            + '<p>Asing membeli atau menjual, hasilnya mirip. Angka positifnya ditarik oleh beberapa pemenang besar dan catatannya sedikit, jadi jangan dibaca sebagai keunggulan.</p>'
            '<p><b>Di enam bursa tanpa short</b>, selisih "akumulasi" persis nol (−0,03%, dari 7.332 catatan). Kebalikannya, saham yang transaksinya mengering dengan harga diam, sedikit kalah dari pasar (1,7% dalam 60 hari) di 6 dari 6 bursa. Itu kemudian diuji lagi dan menjadi <a href="#kering">calon</a>.</p><p class="redup">Bukan saran.</p></div>')


def bagian_kering():
    """transaksi mengering + saham tidur bangun (PROTOKOL_kering.txt); angka tetap, definisi DIKUNCI 26 Des 2026"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="kering"><h3>Transaksinya mengering: calon tanda kalah dari pasar</h3><p><b>Lolos semua tahap uji, tetapi efeknya kecil.</b> Yang dihitung: nilai transaksi 20 hari terakhir paling banyak separuh biasanya, dan harganya diam (bergerak paling banyak 5%). Hasil 60 hari dikurangi rata-rata pasar:</p>'
            + tb(("Data", "Kurang pasar", "Sesudah disamakan*"), (("Enam bursa tanpa short (tempat dicari)", "−1,8%", "−2,3%"), ("Empat bursa lain (bukti)", "−1,6%", "−0,9%"), ("Indonesia 2004–2026", "<b>−2,9%</b>", "−1,3%"), ("Harga resmi BEI 2020–2026", "−3,0%", "−3,0%")))
            + '<p class="redup">*Dibandingkan dengan saham yang sama jaraknya dari harga tertinggi dan sama naiknya setahun terakhir.</p>'
            '<p><b>Harapan yang wajar: kalah sekitar 1–1,5% dalam 60 hari.</b> Angka uji Indonesia (2,9%) sebagian berasal dari pola lama. Sesudah disamakan, bukti Indonesia sendiri tidak lagi bermakna; yang menguatkannya bursa luar.</p>'
            '<p><b>Ini bukan pola yang akurat per saham.</b> Dari 100 saham yang mengering, 39–41 tetap mengalahkan rata-rata pasar. Pada saham lain 40–43. Bedanya baru terasa bila memilih banyak saham.</p>'
            '<p><b>Cara memakainya:</b> bila dua saham sama menariknya, yang transaksinya mengering sedikit kurang baik. Itu bukan alasan menjual, karena bedanya kira-kira sama dengan biaya sekali jual-beli.</p>'
            '<h3 id="bangun">"Saham tidur bangun"</h3><p>Sesudah mengering, tiba-tiba transaksinya 5 kali lipat dan harganya naik 3–15%. Di enam bursa tanpa short, 60 hari berikutnya <b>setara pasar</b> (0,0%, 228 kejadian). Yang sempat naik 20% malah lebih sedikit daripada saham biasa (26% lawan 31%). Jadi ini gugur sebagai tanda awal kenaikan.</p><p class="redup">Bukan saran.</p></div>')


def bagian_support():
    """support dan resistance yang berkali-kali diuji (PROTOKOL_support.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="support"><h3>Support dan resistance: makin sering diuji, makin kuat?</h3><p><b>Tidak terbukti.</b> Yang dihitung: batas terendah atau tertinggi sekitar 6 bulan yang sudah disentuh 3 kali atau lebih. Hasil 20 hari dikurangi rata-rata pasar:</p>'
            + tb(("Kejadian", "Dugaan umum", "6 bursa tanpa short", "BEI 2020–2026"), (("Turun lagi ke support", "memantul", "−0,2%", "−1,1%"), ("Jebol support", "turun terus", "+0,4%", "+0,4%"), ("Naik lagi ke resistance", "tertahan", "+0,3%", "+2,2%"), ("Tembus resistance", "naik terus", "−0,3%", "<b>+4,9%</b>")))
            + '<p>Tidak satu pun lolos di bursa luar. Support yang sering diuji malah tidak lebih baik daripada yang baru sekali disentuh.</p>'
            '<p><b>Jebol support bukan tanda keluar yang andal.</b> Sesudahnya, turun 5% lebih dulu terjadi pada 46 dari 100 kejadian. Pada semua saham di BEI juga 46.</p>'
            '<p><b>Tembus resistance di BEI</b> tampak menarik, tetapi jangan terburu-buru. Hanya 179 kejadian, 45% yang mengalahkan pasar, dan tanpa 9 pemenang terbesar keunggulannya tinggal 0,4%. Di enam bursa luar hasilnya kalah tipis. Karena itu disimpan sebagai pembanding. Kemungkinan besar ini wajah lain dari pola <a href="#nyata">dekat puncak</a>.</p>'
            '<p class="redup">Garis support tetap boleh dipakai untuk menentukan batas rugi. Gunanya mengatur risiko, bukan meramal arah. Bukan saran.</p></div>')


def bagian_merah():
    """menghitung bendera merah = informasi risiko (PROTOKOL_merah.txt); angka tetap, definisi DIKUNCI 26 Des 2026"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="merah"><h3>Menghitung bendera merah: seberapa besar risiko jatuh separuh?</h3><p><b>Makin banyak bendera, makin sering jatuh dalam.</b> Empat benderanya sederhana:</p><ol><li>Harganya tinggal separuh atau kurang dari harga tertinggi setahun.</li><li>Geraknya termasuk sepertiga paling liar di bursa.</li><li>Tidak membayar dividen dalam 12 bulan terakhir.</li><li><a href="#kering">Transaksinya mengering</a>.</li></ol><p>Harga resmi BEI 2020–2026, termasuk saham yang dihapus:</p>'
            + tb(("Jumlah bendera", "Sempat turun 50% dalam setahun", "Mengalahkan pasar (120 hari)", "Nilai tengah dibanding pasar"), (("<b>0</b>", "<b>5%</b>", "44%", "−3%"), ("1", "16%", "36%", "−8%"), ("2", "29%", "31%", "−16%"), ("<b>3 atau 4</b>", "<b>38%</b>", "28%", "−17%")))
            + '<p><b>Urutannya sangat stabil.</b> Pada data 2008–2025, saham dengan tiga bendera lebih sering jatuh separuh daripada yang tanpa bendera di 18 dari 18 tahun. Sepuluh bursa luar menunjukkan urutan yang mirip.</p>'
            '<p><b>Bendera lain menambah keterangan di luar gejolak.</b> Di antara saham yang sama-sama liar, yang tanpa bendera lain jatuh separuh pada 25 dari 100 catatan. Dengan dua bendera lain, 38 dari 100.</p>'
            '<p><b>Batas pentingnya:</b></p><ul><li><b>Ini risiko, bukan arah.</b> Rata-rata hasilnya tidak terbukti lebih buruk, karena beberapa saham berbendera melesat sangat tinggi.</li><li><b>Bencana pasar tidak terhindar.</b> Tanpa bendera pun, 63% saham sempat jatuh separuh sesudah 2008, dan 43% sesudah 2019 (pandemi).</li><li><b>Angkanya mengecil saat pasar sudah jatuh dalam.</b> Bila 30% saham atau lebih tinggal separuh dari puncaknya, seperti Desember 2026, yang jatuh separuh lagi hanya 1–14 dari 100 tanpa bendera dan 8–24 dengan tiga bendera (Indonesia dan sepuluh bursa luar). Urutannya masih sama. Itu bukan tanda pasar sudah selesai turun.</li><li>Tidak ada jaminan: 5 dari 100 saham tanpa bendera tetap jatuh separuh.</li></ul>'
            '<p class="redup">Dugaan awalnya, yaitu hasil rata-rata memburuk bersama jumlah bendera, gagal di bursa luar. Yang bertahan hanya sisi risikonya. Bukan saran.</p></div>')


def bagian_pemimpin():
    """saham seperti apa yang memimpin sesudah pasar jatuh (PROTOKOL_pemimpin.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="pemimpin"><h3>Sesudah pasar jatuh parah, saham seperti apa yang memimpin?</h3><p><b>Yang paling jatuh, tetapi hanya bila pasarnya benar-benar pulih.</b> "Jatuh parah" berarti minimal 30% saham ramai tinggal separuh dari puncaknya, seperti di BEI sejak Mei 2026. Dibandingkan: sepertiga saham yang paling jatuh dan sepertiga yang paling bertahan. Hasil 120 hari:</p>'
            + tb(("Keadaan", "Paling jatuh dikurangi paling bertahan"), (("Sepuluh bursa luar, 13 tahun kejadian", "<b>+10%</b>"), ("… bila pasar kemudian naik", "+13%"), ("… bila pasar kemudian turun lagi", "<b>−6%</b>"), ("Indonesia 2008–2009", "+84%"), ("Indonesia 2020", "+43%"), ("<b>BEI 2026 sejauh ini</b>", "<b>−15%</b>")))
            + '<p>Di masa biasa justru sebaliknya: saham yang bertahan sedikit lebih baik (3%).</p>'
            '<p><b>Jadi ini penguat, bukan peluang yang aman.</b> Untungnya lebih besar bila pasar pulih, ruginya lebih dalam bila tidak. Di BEI, yang membeli saham paling jatuh pada Mei–Juni 2026 rugi 23% dalam 120 hari. Yang membeli saham paling bertahan rugi 8%.</p>'
            '<p><b>Bisakah menunggu tanda pasar berbalik?</b> Saya uji satu tanda sederhana: rata-rata saham sudah naik 5% dalam 20 hari. Gagal. Di bursa luar, pasar untung sesudahnya pada 77% tanggal yang bertanda dan 72% yang tidak. Di BEI tanda itu muncul akhir Juli dan akhir Agustus 2026, lalu dalam 60 hari pasar turun lagi 16% dan 27%.</p>'
            '<p><b>Ciri lain</b> (tenang, membayar dividen, ramai, atau sudah bangkit duluan) tidak ada yang lolos sebagai pemimpin.</p>'
            '<p><b>Yang perlu diingat pengguna pola <a href="#nyata">dekat puncak</a>:</b> bila pasar suatu saat pulih cepat dari keadaan ini, pola itu kemungkinan tertinggal jauh untuk sementara. Itu pernah terjadi pada 2009 dan 2020.</p>'
            '<p class="redup">Saham yang bangkrut tidak ada di data luar negeri, jadi angka "paling jatuh" terlalu bagus. Indonesia hanya punya tiga kejadian. Statusnya pembanding. Bukan saran.</p></div>')


def bagian_siklus():
    """bulan baik tiap saham (PROTOKOL_siklus.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="siklus"><h3>Apakah tiap saham punya bulan baiknya sendiri?</h3><p><b>Di luar negeri ya, tetapi kecil. Di BEI belum terbukti.</b> Caranya: untuk tiap saham dicari bulan kalender yang biasanya lebih baik daripada bulan lainnya, dari 4–10 tahun sebelumnya. Lalu dilihat apakah bulan itu tahun berikutnya baik lagi. Dividen sudah dihitung.</p>'
            + tb(("Data", "Bulan baik dikurangi bulan buruk, per bulan", "Kekuatan bukti (t, perlu 2 lebih)"), (("Sepuluh bursa luar, 226 bulan", "<b>+0,54%</b>", "6,3 (kuat)"), ("… hanya saham paling ramai", "+0,32%", "2,8"), ("Indonesia, 236 bulan", "+0,36%", "1,1 (lemah)"), ("Harga resmi BEI 2024–2026, 34 bulan", "+0,71%", "1,2 (lemah)")))
            + '<p><b>Mengapa belum bisa dipakai:</b></p><ul><li>Saham yang sedang di bulan baiknya hanya unggul sekitar 0,3% di atas pasar. Biaya beli dan jual sekitar 0,6%.</li><li>Saham di bulan baiknya mengalahkan rata-rata pada 44 dari 100 kejadian, di bulan buruknya 42. Hampir sama.</li><li>Di Indonesia, bulan sebelahnya malah tampak sama baiknya. Jadi belum terlihat sebagai siklus yang khas.</li></ul>'
            '<p><b>Artinya untuk grafik siklus:</b> kalimat seperti "saham ini biasanya naik di bulan Maret" sendirian bukan alasan membeli.</p>'
            '<p><b>Diuji bersamaan:</b> saham yang naik pelan-pelan dan merata tidak lebih baik daripada yang naik lewat lompatan (beda 0,2% dalam 60 hari).</p>'
            '<p class="redup">Kelemahan lain: di luar negeri, bukti dari tahun ganjil saja jauh lebih lemah daripada dari tahun genap. Statusnya pembanding. Bukan saran.</p></div>')


def bagian_goprivate():
    """keluar dari bursa dengan harga tender (PROTOKOL_goprivate.txt); angka tetap per 26 Des 2026"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    K = (("RMBA, 2021", "306", "1.000", "+227%"), ("HITS, 2025", "116", "330", "+184%"), ("CNTX, 2024", "142", "400", "+182%"), ("EDGE, 2026", "4.790", "11.500", "+140%"), ("IGAR, 2026", "510", "1.200", "+135%"), ("BTPN, 2026 (belum disetujui)", "2.340", "4.500", "+92%"), ("MASA, 2024", "6.200", "8.400", "+35%"), ("IPAC, 2026", "189", "250", "+32%"), ("SMCB, 2025 (belum disetujui)", "775", "960", "+24%"), ("TURI, 2022", "1.560", "1.700", "+9%"), ("META, 2023", "238", "250", "+5%"), ("SUPR, 2025", "43.850", "45.000", "+3%"), ("IBST, 2026", "8.475", "5.400", "<b>−36%</b>"))
    return ('<div class="kotak" id="goprivate"><h3>Perusahaan keluar dari bursa: apakah harga tendernya peluang?</h3><p><b>Untungnya besar, tetapi hanya untuk yang sudah memegang.</b> Bila perusahaan go private, pemegang kendali menawari pemegang saham publik harga tertentu. Dari 13 kejadian yang ditemukan, 12 ditawar di atas harga perdagangan terakhir, nilai tengahnya +35%.</p>'
            '<details><summary>Lihat 13 kejadian</summary>' + tb(("Saham, tahun terakhir diperdagangkan", "Harga terakhir", "Harga tender", "Beda"), K) + '</details>'
            '<p><b>Mengapa tidak bisa dijadikan strategi:</b></p><ul><li><b>Sesudah diumumkan biasanya sudah terlambat.</b> Pada RMBA, TURI, dan EDGE, hari pengajuan rencana sekaligus menjadi hari perdagangan terakhir. BTPN bahkan disuspensi seminggu sebelum rencananya diumumkan.</li><li><b>Calonnya tidak bisa ditebak.</b> Saya uji 98 saham yang minimal 85% dipegang perusahaan. Dibeli awal Februari 2026, hanya 2 yang go private tahun itu. Kelompoknya turun 25%, sedangkan saham lain turun 19%.</li><li><b>Tidak selalu di atas harga pasar.</b> Pembeli terakhir IBST ditawar 36% lebih rendah.</li></ul>'
            '<p><b>Bila saham yang Anda pegang disuspensi karena go private:</b></p><ul><li>Jangan panik menjual. HITS jatuh dari 302 ke 116 dalam tiga hari perdagangan terakhirnya, lalu ditawar 330.</li><li>Rencananya perlu disetujui pemegang saham independen dalam rapat. Suara Anda dihitung.</li><li>Catat masa tendernya. Yang tidak ikut akan memegang saham yang tidak lagi diperdagangkan. Pada CNTX, hanya sekitar 20% saham publik yang ikut.</li></ul>'
            '<p>Kejadian ini mungkin makin sering, karena batas minimal saham publik naik dari 7,5% ke 15% sejak 31 Maret 2026.</p>'
            '<p class="redup">Harga terakhir dari data resmi BEI, harga tender dari berita, misalnya <a href="https://katadata.co.id/finansial/bursa/69e61267ade6a/edge-go-private-setelah-5-tahun-ipo-tawarkan-harga-premium-rp-11500-per-saham">Katadata</a>, <a href="https://investasi.kontan.co.id/news/btpn-berencana-voluntary-delisting-cek-profil-dan-harga-tender-offer-sahamnya">Kontan</a> dan <a href="https://www.cnbcindonesia.com/market/20261204144427-17-791194/free-float-di-bawah-15-deretan-emiten-ini-pilih-delisting-sukarela">CNBC Indonesia</a>. Daftarnya mungkin tidak lengkap, dan uji calonnya hanya satu tahun. Cocokkan dengan pengumuman resmi. Bukan saran.</p></div>')


def bagian_bintang():
    """menghitung tanda baik (PROTOKOL_bintang.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    try:
        import bintang as BT; from aturan_hari_ini import cache_terbaru; nyata = BT.kalimat(cache_terbaru())
    except Exception as x:
        print("Rapor tanda baik gagal:", repr(x)); nyata = "sedang tidak tersedia."
    return ('<div class="kotak" id="bintang"><h3>Menghitung tanda baik: makin banyak, makin sering untung?</h3><p><b>Ya, dan ini stabil. Tetapi bukan berarti untungnya lebih besar.</b> Empat tanda dihitung untuk tiap saham ramai:</p><ul><li>harganya termasuk sepertiga paling dekat ke puncak setahun</li><li>geraknya termasuk sepertiga paling tenang</li><li>membayar dividen dalam 12 bulan terakhir</li><li>transaksinya tidak mengering</li></ul><p>Dipegang 120 hari bursa, dividen dihitung, harga resmi BEI 2021–2026 termasuk saham yang dihapus:</p>'
            + tb(("Tanda baik", "Untung", "Mengalahkan rata-rata pasar", "Sempat turun 30%"), (("0", "31%", "28%", "37%"), ("1", "33%", "31%", "40%"), ("2", "41%", "38%", "28%"), ("3", "47%", "45%", "17%"), ("<b>4</b>", "<b>54%</b>", "<b>55%</b>", "<b>9%</b>")))
            + '<p><b>Seberapa kuat buktinya:</b> di data Indonesia 2007–2026, saham dengan 4 tanda lebih sering untung daripada saham dengan 0–1 tanda pada 17 dari 20 tahun, dan lebih jarang sempat turun 30% pada 20 dari 20 tahun. Hasilnya bertahan di saham yang paling ramai, di jangka 60 dan 250 hari, dan bila salah satu dari dua tanda pertama dibuang. Di sepuluh bursa luar porsinya juga naik berurutan: untung 45% menjadi 62%.</p>'
            '<p><b>Batas yang perlu diingat:</b></p><ul><li>Dengan 4 tanda pun, 46 dari 100 tetap rugi. Itu hanya sedikit lebih baik daripada lempar koin.</li><li>Rata-rata untungnya tidak lebih besar daripada memilih saham yang <a href="#nyata">dekat puncak</a> saja. Yang membaik adalah seberapa sering, bukan seberapa besar.</li><li>Pada 2025 kelompok ini tertinggal 21% dari saham 0–1 tanda, karena yang melesat justru saham liar.</li><li>Keempat tandanya dipilih karena sudah pernah tampak baik. Penentunya tetap catatan nyata ke depan.</li></ul>'
            '<p><b>Saat pasar jatuh parah</b> (30% saham tinggal separuh dari puncaknya, seperti sekarang): di bursa luar, saham dengan 4 tanda tidak lebih sering mengalahkan pasar, 40 lawan 44 dari 100. Yang tetap lebih baik hanya risikonya. Di Indonesia urutannya bertahan, tetapi contohnya sedikit.</p>'
            f'<p><b>Catatan nyata:</b> {nyata}</p>'
            '<p><b>Diuji bersamaan, gagal:</b> perusahaan rutin berdividen yang harganya sedang murah dibanding kebiasaannya sendiri. Di luar negeri hampir tidak ada bedanya (+1,5% setahun, tidak meyakinkan).</p>'
            '<p class="redup">Statusnya calon kuat untuk ketepatan, bukan untuk besar untung. Bukan saran.</p></div>')


def bagian_masukbaik():
    """kapan masuk dan keluar dari saham bertanda baik (PROTOKOL_masukbaik.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="masukbaik"><h3>Saham bertanda baik: kapan masuk, kapan curiga?</h3><p>Lanjutan <a href="#bintang">hitungan tanda baik</a>. Yang dilihat hanya saham dengan 3 atau 4 tanda. Angkanya porsi yang mengalahkan rata-rata pasar.</p>'
            '<p><b>1. Menunggu harganya turun dulu? Tidak terbukti menolong.</b> Saham yang baru turun sebulan terakhir dibanding yang baru naik, hasil 20 hari berikutnya:</p>'
            + tb(("Data", "Baru turun", "Baru naik"), (("Sepuluh bursa luar", "46%", "46%"), ("Indonesia 2007–2026", "48%", "49%"), ("BEI 2021–2026", "48%", "49%")))
            + '<p>Rata-ratanya pun sedikit lebih baik yang baru naik (0,3% di luar negeri, 0,5–1,0% di Indonesia). Beda sekecil itu kira-kira sama dengan biaya, jadi juga bukan alasan mengejar yang sudah naik.</p>'
            '<p><b>2. Tanda yang sudah bertahan lebih baik daripada yang baru muncul.</b> Baru punya 3–4 tanda (60 hari bursa lalu paling banyak 1), dibanding yang sudah punya sejak 60 hari lalu, hasil 120 hari:</p>'
            + tb(("Data", "Baru muncul", "Sudah bertahan"), (("Sepuluh bursa luar", "40%", "47%"), ("Indonesia 2007–2026", "39%", "50%"), ("BEI 2021–2026", "34%", "46%")))
            + '<p><b>3. Tanda yang hilang adalah peringatan.</b> Dulu punya 3–4 tanda dan sekarang paling banyak 1, dibanding yang tetap punya, hasil 60 hari:</p>'
            + tb(("Data", "Tandanya hilang", "Tetap bertanda"), (("Sepuluh bursa luar", "42%", "47%"), ("Indonesia 2007–2026", "46%", "54%"), ("BEI 2021–2026", "39%", "57%")))
            + '<p><b>Batasnya:</b></p><ul><li>Nomor 2 dan 3 tidak lolos syarat, karena hanya searah di 4 dari 8 bursa luar. Statusnya pembanding.</li><li>Nomor 3 bukan perintah jual. Di BEI rata-ratanya memang tertinggal 5%, tetapi contohnya hanya 203 catatan. Di Indonesia sejak 2007 bedanya 2% dan belum meyakinkan.</li><li>Pada nomor 2, rata-rata untungnya tidak berbeda secara meyakinkan. Yang berbeda hanya seberapa sering.</li></ul>'
            '<p class="redup">Bukan saran.</p></div>')


def bagian_portobaik():
    """tanda baik dijalankan sebagai portofolio (PROTOKOL_portobaik.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    K = ("Portofolio", "Hasil per tahun", "Gejolak setahun", "Penurunan terdalam")
    return ('<div class="kotak" id="portobaik"><h3>Kalau tanda baik dijalankan sebagai portofolio?</h3><p><b>Lebih tenang, tetapi belum terbukti mengalahkan pasar.</b> Aturannya: tiap 20 hari bursa beli semua saham dengan <a href="#bintang">4 tanda baik</a>, bobot sama, lalu pegang sampai tandanya tinggal 1 atau kurang. Dividen dan biaya 0,3% tiap sisi sudah dihitung.</p>'
            '<p><b>Indonesia, Desember 2004 – November 2026</b></p>' + tb(K, (("4 tanda baik", "+9,6%", "18%", "−49%"), ("IHSG dengan dividen", "+8,4%", "–", "−55%"), ("Semua saham ramai", "+8,6%", "26%", "−61%")))
            + '<p><b>Harga resmi BEI, Februari 2021 – November 2026</b></p>' + tb(K, (("4 tanda baik", "+10,1%", "12%", "<b>−14%</b>"), ("IHSG dengan dividen", "−1,1%", "–", "<b>−42%</b>"), ("Semua saham ramai", "+0,8%", "22%", "−40%")))
            + '<p><b>Mengapa belum bisa disebut mengalahkan pasar:</b></p><ul><li>Di sepuluh bursa luar, unggulnya atas semua saham hanya 1,5% setahun dan tidak meyakinkan (6 dari 10 bursa).</li><li>Sejak 2004 di Indonesia, ia menang atas IHSG pada 12 dari 22 tahun. Hampir sama dengan lempar koin.</li><li>Sebagian besar unggulnya pada 2021–2026 datang dari 2026 saja, ketika IHSG jatuh. Di lima tahun lain bedanya 0 sampai 7%.</li><li>Bila hanya memakai separuh saham yang paling ramai, sejak 2004 ia kalah 2,3% setahun dari IHSG. Unggulnya ada di saham yang lebih sepi, yang lebih sulit dijual.</li></ul>'
            '<p><b>Yang konsisten hanya ketenangannya.</b> Gejolak dan penurunan terdalamnya lebih kecil daripada semua saham di 10 dari 10 bursa luar, dan juga di Indonesia. Tetapi pada 2008 nilainya tetap pernah turun hampir separuh.</p>'
            '<p class="redup">Penurunan diukur tiap 20 hari bursa, jadi yang sebenarnya sedikit lebih dalam. Statusnya pembanding. Bukan saran.</p></div>')


def bagian_bangkit():
    """saham terpuruk yang bangkit (PROTOKOL_bangkit.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="bangkit"><h3>Saham terpuruk yang mulai bangkit: peluang?</h3><p><b>Tidak terbukti.</b> Yang diuji: saham yang baru menembus tertinggi setahun, tetapi harganya masih 40% atau lebih di bawah tertingginya 3–5 tahun terakhir. Bila pasar pulih, saham seperti ini akan banyak muncul. Hasil 60 hari bursa:</p>'
            + tb(("Data", "Untung", "Mengalahkan pasar", "Sempat turun 20%"), (("Sepuluh bursa luar, 3.531 kejadian", "48%", "42%", "26%"), ("Indonesia, 312 kejadian", "46%", "44%", "34%"), ("BEI 2021–2026, 102 kejadian", "42%", "39%", "36%")))
            + '<p>Rata-ratanya kadang tampak bagus, misalnya 5,4% di atas pasar di Indonesia. Itu datang dari sedikit saham yang melesat. Lebih dari separuhnya tetap kalah dari pasar.</p>'
            '<p><b>Sesudah pasar jatuh parah pun sama.</b> Di Indonesia sesudah kejatuhan pasar, terutama 2008 dan 2020, saham yang bangkit seperti ini mengalahkan pasar hanya pada 44 dari 100 kejadian dalam 60 hari dan 38 dalam 120 hari.</p>'
            '<p><b>Diuji bersamaan:</b> harga yang diam setahun lalu menembus ke atas. Hasilnya sama dengan pasar. Bedanya hanya lebih tenang: sempat turun 20% pada 9–16 dari 100 kejadian, lawan 25–39 untuk tembusan lain.</p>'
            '<p class="redup">Gugur di luar negeri, jadi angka Indonesia hanya keterangan. Bukan saran.</p></div>')


def bagian_harijatuh():
    """saham pada hari pasar anjlok (PROTOKOL_harijatuh.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="harijatuh"><h3>Hari pasar anjlok: yang tetap hijau atau yang terjatuh?</h3><p><b>Yang tetap hijau ternyata bukan tanda kuat.</b> Yang diuji: hari ketika rata-rata saham turun 2% atau lebih. Saham dibeli di penutupan hari berikutnya, lalu dibandingkan dengan saham lain yang sama liarnya. Selisih sesudah 20 hari bursa, sebelum biaya:</p>'
            + tb(("Saham pada hari itu", "Sepuluh bursa luar", "Indonesia (Yahoo)", "BEI 2021–2026"), (("Tetap naik 1% atau lebih", "−1,7%", "+0,1%", "−2,0%"), ("Naik 1% atau lebih dan ramai", "−2,0%", "−0,5%", "−2,0%"), ("Seperlima yang jatuh terdalam", "+0,8%", "+0,8%", "−0,5%"), ("Biasanya tahan saat pasar turun*", "−0,1%", "+0,4%", "+0,2%")))
            + '<p class="redup">* Dipilih tiap 20 hari bursa dari perilakunya setahun terakhir, bukan dari satu hari anjlok.</p>'
            '<p><b>Hijau saat pasar merah.</b> Di luar negeri polanya jelas: kalah di 9 dari 10 bursa, dan tidak muncul di hari biasa. Di Indonesia arahnya mirip tetapi belum pasti: hanya 43–45 dari 100 yang mengalahkan kembarannya. Jadi jangan mengejar saham hanya karena hijau sendirian. Ini juga bukan tanda jual.</p>'
            '<p><b>Yang jatuh terdalam.</b> Pulihnya sedikit, dan di Indonesia hanya 51–52 dari 100 yang menang. Selisihnya hampir habis untuk biaya jual-beli sekitar 0,6%, dan di data resmi BEI malah minus.</p>'
            '<p><b>Jangka 1–5 hari pun tidak menolong.</b> Bila yang jatuh terdalam dibeli di penutupan hari anjlok dan dijual 5 hari kemudian, rata-rata hasilnya di Indonesia +0,1% (Yahoo) dan −0,4% (BEI) sebelum biaya.</p>'
            '<p><b>Pasarnya sendiri</b> naik 60 dari 100 kali dalam 20 hari sesudah hari anjlok, hampir sama dengan sesudah hari biasa (58). Jadi hari anjlok bukan tanda beli.</p>'
            '<p class="redup">Status: pembanding. Lolos di luar negeri, tidak lolos di Indonesia. Bukan saran.</p></div>')


def bagian_pendek():
    """trading 1-10 hari dan syarat untungnya (PROTOKOL_pendek.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="pendek"><h3>Trading 1–10 hari: adakah yang menguntungkan?</h3><p><b>Belum ada pola beli yang menguntungkan sesudah biaya.</b> Masalah utamanya biaya: makin pendek jangkanya, makin tepat tebakan yang dibutuhkan hanya untuk impas. Dihitung dari harga beli dan jual resmi BEI 2024–2026, ongkos 0,4%:</p>'
            + tb(("Nilai transaksi per hari", "Biaya bolak-balik", "1 hari", "3 hari", "5 hari", "20 hari"), (("Rp1–5 miliar", "1,2%", "76%", "64%", "61%", "55%"), ("Rp5–20 miliar", "1,1%", "72%", "62%", "59%", "54%"), ("Rp20–100 miliar", "0,9%", "68%", "60%", "58%", "54%"), ("Di atas Rp100 miliar", "0,8%", "65%", "58%", "56%", "53%")))
            + '<p class="redup">Kolom hari = berapa dari 100 tebakan harus benar supaya impas, dengan anggapan besar untung dan rugi sama. Biaya sudah termasuk selisih harga beli dan jual.</p>'
            '<p><b>Membeli sembarang saham</b> lalu menjual 5 hari kemudian berakhir untung sesudah biaya hanya pada 34–42 dari 100 kali.</p>'
            '<p><b>Delapan keadaan yang diuji</b> di sepuluh bursa luar: turun sebentar saat tren naik, turun tiga hari dekat puncak, turun dengan volume kering, letupan naik dalam tren, hari berbalik arah, tiga hari hijau, diam di puncak, dan jatuh sendirian. Tujuh tidak lolos. Untuk pola beli, keunggulannya paling besar 0,3% dalam 3–5 hari.</p>'
            '<p><b>Jatuh sendirian: jangan buru-buru menadah.</b> Artinya saham turun 10% atau lebih dalam 5 hari padahal pasar tidak ikut turun. Di luar negeri sahamnya memantul sedikit. Di BEI 2021–2026 malah lanjut melemah: 0,9% di bawah pasar dalam 5 hari dan 1,3% dalam 10 hari (4.246 kejadian). Di data Yahoo Indonesia yang lebih panjang, pelemahannya lebih kecil dan belum pasti.</p>'
            '<p class="redup">Status jatuh sendirian: pembanding, karena arah turunnya baru terlihat di data BEI itu sendiri. Bukan tanda jual, bukan saran.</p></div>')


def bagian_tenderwajib():
    """tender wajib sebagai jaminan harga bawah (PROTOKOL_tenderwajib.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="tenderwajib"><h3>Tender wajib: jaminan harga bawah selama sebulan</h3><p><b>Calon: jarang rugi, tetapi untungnya biasanya kecil.</b> Saat perusahaan berganti pengendali, pengendali baru wajib menawar saham publik di harga tertentu selama 30 hari. Kalau saham bisa dibeli di harga tender atau lebih murah, kerugiannya terbatas: bila harga turun, sahamnya ditenderkan; bila naik, dijual di pasar.</p>'
            + tb(("21 kejadian 2020–2026 yang bisa dibeli", "Hasil sesudah ongkos"), (("Untung atau impas", "19 dari 21"), ("Hasil tengah", "+0,6%"), ("Terburuk", "−0,4%"), ("Terbaik", "+51% (MBSS), +47% (LUCY)"), ("Rata-rata tanpa tiga terbaik", "+0,6%")))
            + '<p><b>Harapan wajar: +0,6% untuk uang yang tertahan sekitar enam minggu</b>, kira-kira setara deposito. Lonjakan besar hanya terjadi pada 2 dari 21 kejadian dan tidak bisa ditebak.</p>'
            '<p><b>Aturan yang diuji:</b> beli pada hari pertama masa penawaran ketika harga jual di pasar tidak lebih tinggi dari harga tender. Tiga hari bursa sebelum penawaran berakhir, pilih yang lebih tinggi: jual di pasar atau tenderkan.</p>'
            '<p><b>Diuji ulang pada kejadian baru:</b> aturan yang sama dijalankan pada tender lain yang belum pernah dilihat. Dua yang jumlah sahamnya tidak dibatasi berhasil: SILO +4,2% dan MAPI +1,7%. Arahnya mendukung, tetapi dua kejadian terlalu sedikit untuk memutuskan.</p>'
            '<p><b>Jebakan: tender yang jumlahnya dibatasi.</b> Pada tender sukarela, saham yang diserahkan bisa hanya diterima sebagian. Harga pasarnya memang tampak jauh lebih murah, tetapi sisa saham yang tidak diterima harus dijual di pasar. Bila tidak ada yang diterima, hasilnya −19% di IATA dan −6% di AUTO. Pastikan dokumennya menyebut semua saham publik dibeli.</p>'
            '<p><b>Batasnya:</b></p><ul><li>Pada 22 dari 43 kejadian, harga tender selalu di bawah harga pasar, jadi tidak ada jaminannya. Contoh: IDEA Desember 2026, harga tender Rp66 saat harga pasar akhir November Rp494.</li><li>Jaminan hilang begitu masa penawaran berakhir. Sesudahnya separuh lebih saham kalah dari IHSG.</li><li>Formulir harus diserahkan lewat sekuritas sebelum batas waktu. Saham terkunci sampai dibayar, paling lambat 12 hari sesudah penutupan. Biaya tiap sekuritas bisa berbeda; di sini dianggap 0,4%.</li><li>Kejadian dikumpulkan dari berita dan keterbukaan informasi, jadi mungkin tidak lengkap. Aturannya dirumuskan sesudah melihat data, jadi perlu dibuktikan pada kejadian baru.</li></ul>'
            '<p class="redup">Status: calon. Baca dokumen tender yang resmi. Bukan saran.</p></div>')


def bagian_buyback():
    """buyback dan uji ulang tender (PROTOKOL_buyback.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="buyback"><h3>Perusahaan membeli kembali sahamnya: tanda beli?</h3><p><b>Tidak terbukti.</b> 67 buyback tahun 2020–2026 dibandingkan dengan saham lain yang sama liarnya dan sama naik-turunnya sebelum itu:</p>'
            + tb(("Sesudah buyback dimulai", "Saham buyback", "Kembarannya"), (("Menang dalam 20 hari bursa", "49 dari 100", "50"), ("Menang dalam 60 hari bursa", "52 dari 100", "50"), ("Sempat turun 10% dalam 60 hari", "62 dari 100", "61")))
            + '<p>Nilai buyback yang besar (2% kapitalisasi atau lebih) juga tidak lebih baik. Jadi buyback tidak menahan harga, dan bukan alasan untuk membeli.</p>'
            '<p class="redup">Status: gugur. Daftar dari berita, jadi tidak lengkap. Bukan saran.</p></div>')


def bagian_mesin():
    """mesin belajar dilatih di sepuluh bursa luar (PROTOKOL_mesin.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="mesin"><h3>Mesin yang belajar sendiri: lebih pintar dari aturan sederhana?</h3><p><b>Di luar negeri ya, di Indonesia tidak.</b> Komputer mempelajari 29 ciri harga dan transaksi dari sepuluh bursa luar, lalu memilih 20% saham terbaik untuk 60 hari bursa. Data Indonesia tidak pernah dipakai untuk melatihnya. Angka di bawah = selisih dengan rata-rata semua saham per 60 hari, sebelum biaya:</p>'
            + tb(("Diuji di", "Pilihan mesin", "Dekat puncak setahun"), (("Sepuluh bursa luar, 2009–2026", "+1,8% (10 dari 10 bursa)", "+0,8% (7 dari 10)"), ("Indonesia, 2009–2026", "+1,3%", "+1,6%"), ("Indonesia, harga resmi BEI 2021–2026", "+2,6%", "+3,9%")))
            + '<p>Di Indonesia arahnya benar, tetapi belum bisa dibedakan dari kebetulan (t 1,0; syaratnya 2). Dari 100 saham pilihan mesin, 57–60 mengalahkan saham tengah, tetapi hanya 44–49 yang benar-benar untung.</p>'
            '<p><b>Artinya:</b> rumus yang rumit tidak mengalahkan aturan sederhana “dekat puncak”. Aturan itu sendiri harapan wajarnya hanya sekitar +0,1% per bulan sesudah biaya.</p>'
            '<p class="redup">Status: pembanding, tidak dipasang. Bukan saran.</p></div>')


def bagian_hari():
    """hari dalam seminggu (PROTOKOL_hari.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="hari"><h3>Hari Senin lebih jelek?</h3><p><b>Dulu ya, sekarang hampir tidak lagi.</b> Yang paling jelas dulu adalah Senin sesudah hari Jumat yang turun. Ini gerak IHSG pada Senin seperti itu:</p>'
            + tb(("Masa", "Rata-rata Senin", "Senin naik"), (("1990–2001", "−0,45%", "33 dari 100"), ("2002–2013", "−0,43%", "44 dari 100"), ("2014–2026", "−0,10%", "50 dari 100")))
            + '<p>Di 30 bursa luar ceritanya sama: dulu berlaku di semuanya, lalu hilang sejak 2012. Pola yang sudah dikenal banyak orang memang sering habis.</p>'
            '<p><b>Gunanya:</b> hampir tidak ada. Sisa selisihnya jauh di bawah biaya beli dan jual, sekitar 1%. Jadi hari Senin bukan alasan untuk menunda atau menjual.</p>'
            '<p class="redup">“Senin” = hari bursa pertama minggu itu. Status: pembanding. Bukan saran.</p></div>')


def bagian_musimdividen():
    """musim dividen yang ditebak dari tahun lalu (PROTOKOL_musimdividen.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="musimdividen"><h3>Beli jauh sebelum musim dividennya: untung?</h3><p><b>Ada tanda, tetapi belum cukup.</b> Perusahaan biasanya membagi dividen di bulan yang hampir sama tiap tahun, jadi tanggalnya bisa ditebak dari tahun lalu. Yang diuji: beli 40 hari bursa sebelum tanggal tebakan, jual 15 hari sebelumnya. Angkanya selisih dengan saham pembayar dividen lain pada waktu yang sama, sebelum biaya:</p>'
            + tb(("Diuji di", "Selisih"), (("Sepuluh bursa luar", "+0,5% (searah di 8 dari 10)"), ("Indonesia s.d. 2014", "−0,5%"), ("Indonesia 2015–2020", "−1,0%"), ("BEI 2021–2026, per kejadian", "+1,5%")))
            + '<p>Sejak 2021 hasilnya positif tiap tahun, tetapi hanya 52 dari 100 kejadian yang menang. Tanpa 5% kejadian terbaik, selisihnya menjadi −0,3%. Sesudah biaya sekitar 1%, sisanya tinggal kira-kira +0,5%.</p>'
            '<p>Memegang sampai lewat tanggal dividen juga tidak lebih baik, dan sesudah musim dividen lewat harganya tidak terbukti melemah.</p>'
            '<p class="redup">Status: pembanding, tidak dipasang. Bukan saran.</p></div>')


def bagian_sempitpuncak():
    """menyempit di dekat puncak lalu tembus (PROTOKOL_sempitpuncak.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="sempitpuncak"><h3>Menyempit di dekat puncak, lalu tembus</h3><p><b>Bagus di Indonesia, tetapi tidak didukung luar negeri.</b> Yang dicari: saham yang 20 hari bergerak sempit dan tenang, lalu ditutup di harga tertinggi setahun dengan volume 1,5 kali biasa atau lebih. Hasil 20 hari bursa sesudahnya, dibanding rata-rata semua saham dan sebelum biaya:</p>'
            + tb(("Diuji di", "Menyempit lalu tembus", "Tembus puncak biasa"), (("Sepuluh bursa luar", "+0,6% (menang 53 dari 100)", "+1,1% (50)"), ("Indonesia 2002–2026", "+3,8% (menang 63)", "+1,4% (54)"), ("Harga resmi BEI 2021–2026", "+4,5% (menang 68)", "+2,3% (53)")))
            + '<p>“Menang” = mengalahkan saham tengah. Yang benar-benar untung lebih sedikit: 55–60 dari 100. Di Indonesia hasilnya tetap positif ketika aturannya digeser sedikit, tanpa kejadian terbaik, dan di tiap masa.</p>'
            '<p><b>Harapan wajar:</b> sekitar +0,9% per 20 hari sebelum biaya, jadi kira-kira habis oleh biaya. Angka ini menggabungkan hasil Indonesia dengan hasil luar negeri yang jauh lebih lemah.</p>'
            '<p><b>Batasnya:</b></p><ul><li>Di saham yang ramai (Rp10 miliar sehari atau lebih) hasilnya jauh lebih kecil dan belum bisa dibedakan dari kebetulan.</li><li>Dengan harga antrean nyata di BEI, hanya 51 dari 100 kejadian yang masih unggul.</li><li>Jarang terjadi: sekitar 15 kali setahun.</li><li>Menyempit saja, tanpa puncak setahun, sudah diuji dan gagal.</li></ul>'
            '<p class="redup">Status: pembanding. Bukan saran.</p><p><a href="sempit.html">Daftar harian dan rapor nyatanya</a></p></div>')


def bagian_jebakan():
    """jebol dasar lalu cepat kembali (PROTOKOL_jebakan.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="jebakan"><h3>Jebol dasar, lalu cepat kembali: saatnya beli?</h3><p><b>Tidak.</b> Banyak trader menganggap ini “jebakan turun”: harga menembus dasar 60 hari, lalu dalam 5 hari kembali ke atasnya. Katanya sesudah itu harga naik. Hasil 20 hari bursa sesudah kembali, dibanding rata-rata semua saham dan sebelum biaya:</p>'
            + tb(("Diuji di", "Kembali", "Kembali dengan volume ramai"), (("Sepuluh bursa luar", "−0,8% (lebih buruk di 9 dari 10)", "−0,8%"), ("Indonesia 2002–2026", "−0,5%", "−1,1%"), ("Harga resmi BEI 2021–2026", "−1,9%", "−2,9%")))
            + '<p>Volume yang ramai tidak menolong; di Indonesia malah lebih buruk. Di BEI hanya 37–40 dari 100 yang untung dalam 20 hari.</p>'
            '<p><b>Gunanya:</b> harga yang kembali ke atas dasar lamanya bukan alasan untuk membeli atau menambah. Tetapi ini juga bukan tanda jual: 48 dari 100 tetap mengalahkan saham tengah.</p>'
            '<p class="redup">Status: gugur sebagai peluang, disimpan sebagai pembanding. Bukan saran.</p></div>')


def bagian_sebelumtembus():
    """masuk sebelum tembus, saat menyempit di bawah puncak (PROTOKOL_sebelumtembus.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="sebelumtembus"><h3>Masuk sebelum tembus puncak?</h3><p><b>Lebih tenang, tetapi tidak lebih untung.</b> Yang diuji: saham yang sedang menyempit paling jauh 5% di bawah harga tertinggi setahun, dan belum menembusnya. Pembandingnya saham yang sama dekatnya dengan puncak tetapi bergerak lebar. Hasil 20 hari dibanding rata-rata semua saham, sebelum biaya:</p>'
            + tb(("Diuji di", "Menyempit", "Bergerak lebar"), (("Sepuluh bursa luar", "+0,6%", "+0,8%"), ("Indonesia 2002–2026", "+2,6%", "+2,0%"), ("Harga resmi BEI 2021–2026", "+3,2%", "+2,7%")))
            + '<p>Selisih keduanya kecil dan di luar negeri malah terbalik. Artinya yang bekerja adalah dekatnya dengan puncak, bukan menyempitnya.</p>'
            '<p><b>Yang konsisten adalah risikonya.</b> Dalam 60 hari, porsi yang turun 7% lebih dulu sebelum naik 7%:</p>'
            + tb(("Diuji di", "Menyempit", "Bergerak lebar"), (("Sepuluh bursa luar", "34 dari 100", "41"), ("Indonesia", "38", "43"), ("BEI 2021–2026", "37", "46")))
            + '<p><b>Harapan wajar:</b> pola dekat puncak sendiri hanya sekitar +0,1% per bulan sesudah biaya. Jadi angka Indonesia di atas jangan dijadikan patokan ke depan.</p>'
            '<p class="redup">Status: pembanding, tidak dipasang. Bukan saran.</p></div>')


def bagian_perdana():
    """memesan di harga perdana e-IPO (PROTOKOL_perdana.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="perdana"><h3>Memesan saham di harga perdana (e-IPO)</h3><p><b>Untungnya nyata, tetapi hanya untuk pesanan kecil.</b> Dari 319 IPO sejak 2020, 84 dari 100 bisa dijual di atas harga perdana pada penutupan hari pertama. Untungnya ada di tiap tahun, rata-rata +19,5%.</p>'
            '<p><b>Mengapa tidak bisa diperbesar?</b> IPO yang bagus diperebutkan. Berapa pun pesanannya, ritel sering hanya mendapat <a href="https://www.cnbcindonesia.com/market/20251216111941-17-694578/ipo-supa-oversubscribe-31869-kali-ritel-cuma-kebagian-3-7-lot">3–7 lot</a> atau <a href="https://progres.id/bisnis/ipo-rlco-oversubscribed-tertinggi-sepanjang-sejarah-mayoritas-investor-ritel-hanya-kebagian-1-lot.html">1 lot</a>. IPO yang sepi memberi semua yang dipesan, dan justru di situ ruginya. Hitungan bila selalu ikut semua IPO, dan yang ramai hanya memberi 5 lot:</p>'
            + tb(("Pesanan tiap IPO", "Jual di hari pertama", "Tahan selama terkunci batas atas"), (("Rp1 juta", "+Rp1,0 juta per tahun", "+Rp4,0 juta per tahun"), ("Rp5 juta", "+Rp0,6 juta", "+Rp4,6 juta"), ("Rp10 juta", "−Rp0,2 juta", "+Rp3,8 juta"), ("Rp50 juta", "−Rp6,7 juta", "−Rp2,7 juta")))
            + '<p><b>Harapan wajar:</b> sekitar Rp11 ribu sampai Rp90 ribu per IPO dengan pesanan Rp1 juta. Hitungan di atas memakai rata-rata 46 IPO setahun, padahal 2026 <a href="https://wartaekonomi.co.id/read657143/bursa-saham-ri-sepi-ipo-di-2026-cuma-9-emiten-dan-raup-rp257-triliun">hanya ada 9</a>.</p>'
            '<p><b>Batasnya:</b></p><ul><li>Tahun 2023 jelek: 28 dari 100 IPO rugi di hari pertama, yang terburuk −48%.</li><li>28 dari 319 IPO tidak punya pembeli di penutupan hari pertama, jadi baru bisa dijual kemudian.</li><li>Bila pesanan hanya dipenuhi di IPO yang rugi, menjual di penutupan hari pertama bisa merugi. Menjual begitu harga mulai bergerak lebih tahan: <a href="#pilihipo">hasil ujinya</a>.</li><li>Memegang lama tidak membantu: sesudah 120 hari nilai tengahnya tinggal +2,7% dan hampir separuhnya rugi.</li><li>Jumlah lot yang diterima di atas adalah anggapan dari berita, bukan data resmi tiap IPO. Pola ini juga belum dicek di luar negeri.</li></ul>'
            '<p class="redup">Status: calon. Baca prospektusnya. Bukan saran untuk memesan IPO tertentu.</p></div>')


def bagian_pilihipo():
    """memilih IPO dan cara keluarnya (PROTOKOL_pilihipo.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="pilihipo"><h3>IPO: bisakah dipilih, dan kapan dijual?</h3><p><b>Dipilih: tidak bisa.</b> Delapan tanda yang diketahui sebelum memesan diuji: hasil lima IPO sebelumnya, besar penawaran, harga perdana, arah IHSG, dan lainnya. Tidak ada yang lolos di dua masa. IPO yang akan sepi tidak bisa dikenali dari hal-hal itu.</p>'
            '<p><b>Dijual: begitu harganya mulai bergerak.</b> Selama harga terkunci di batas atas sepanjang hari, ditahan. Pada hari pertama harganya bergerak naik-turun, dijual hari itu juga. Ini diuji pada keadaan terburuk: pesanan hanya dipenuhi di IPO yang rugi, yang lain cuma memberi 1 sampai 5 lot. Hasil pesanan Rp1 juta di tiap IPO, rata-rata per tahun:</p>'
            + tb(("Cara menjual", "Yang lain memberi 1 lot", "Yang lain memberi 5 lot"), (("Begitu harga bergerak", "+Rp0,5 juta", "+Rp3,1 juta"), ("Penutupan hari pertama", "−Rp0,9 juta", "+Rp0,2 juta"), ("Penutupan saat kunci lepas", "−Rp0,1 juta", "+Rp3,2 juta")))
            + '<p>Hanya cara pertama yang tetap untung di kedua keadaan, dan untung di 6 dari 7 tahun. Tahun 2023 tetap rugi.</p>'
            '<p><b>Batasnya:</b></p><ul><li>Pesanan besar tetap kalah. Pada keadaan terburuk, pesanan Rp50 juta rugi Rp16–20 juta setahun.</li><li>Kadang terlalu cepat: 149 dari 319 IPO dijual, lalu ternyata terkunci naik lagi. Pada 2020–2022 menahan lebih lama memberi rata-rata lebih besar.</li><li>Harganya dianggap harga rata-rata hari itu.</li></ul>'
            '<p class="redup">Status: cara keluar untuk calon <a href="#perdana">harga perdana</a>. Bukan saran untuk memesan IPO tertentu.</p></div>')


def bagian_selisih():
    """mengambil selisih harga beli dan jual (PROTOKOL_selisih.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="selisih"><h3>Antre beli di bawah, jual satu fraksi di atas</h3><p><b>Sering menang, tetapi tidak menghasilkan.</b> Idenya: di saham murah yang diam di tempat, pasang beli di harga antrean beli, lalu jual satu fraksi lebih tinggi. Satu fraksi di sana bernilai 1% atau lebih. Hasil per transaksi sesudah biaya, harga resmi BEI 2020–2026:</p>'
            + tb(("Anggapan antrean", "Transaksi yang untung", "Hasil rata-rata"), (("Selalu dapat giliran (terlalu ramah)", "92 dari 100", "+0,1%"), ("Dapat hanya bila harga turun melewatinya", "66 dari 100", "−2,1%")))
            + '<p><b>Mengapa?</b> Pesanan beli paling mudah terpenuhi justru ketika harganya sedang jatuh. Untungnya kecil dan sering, ruginya jarang tetapi besar: pada anggapan kedua, 5 dari 100 transaksi rugi 14% atau lebih.</p>'
            '<p><b>Pelajarannya:</b> “92 dari 100 menang” belum berarti untung. Selalu lihat juga besarnya rugi ketika kalah.</p>'
            '<p class="redup">Status: gugur. Bukan saran.</p></div>')


def bagian_sahammuda():
    """saham muda menembus tertinggi sejak tercatat (PROTOKOL_sahammuda.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="sahammuda"><h3>Saham muda yang menembus tertinggi sejak IPO</h3><p><b>Tampak hebat, tetapi karena dua atau tiga saham saja.</b> Yang diuji: saham yang tercatat 1 sampai 3 tahun, lama diam sesudah IPO, lalu ditutup di harga tertinggi sepanjang masa. Hasil 20 hari dibanding rata-rata bursanya, sebelum biaya:</p>'
            + tb(("Data", "Rata-rata", "Tanpa 2–3 saham terbaik"), (("BEI resmi 2020–2026 (46 kejadian)", "+6,9%", "−0,1%"), ("Indonesia sejak 2012, Yahoo (74 kejadian)", "+6,9%", "+1,0%")))
            + '<p><b>Di enam bursa tanpa jual kosong</b> polanya tidak lolos: hasilnya tidak bisa dibedakan dari kebetulan, dan kalah dari saham tua yang menembus tertinggi tiga tahun. Di BEI, sesudah 60 hari hanya 35 dari 100 yang mengalahkan saham biasa, dan nilai tengahnya tertinggal 17%.</p>'
            '<p><b>Pelajarannya:</b> satu saham yang naik 180% bisa membuat pola biasa tampak istimewa. Selalu tanyakan hasilnya tanpa beberapa pemenang terbesar.</p>'
            '<p class="redup">Status: pembanding. Bukan saran.</p></div>')


def bagian_januari():
    """efek Januari antar saham (PROTOKOL_januari.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="januari"><h3>Efek Januari: beli saham terpuruk di akhir tahun?</h3><p><b>Tidak terbukti.</b> Katanya saham yang paling jatuh setahun ini akan berbalik di Januari. Yang diuji: beli di penutupan terakhir Desember, jual di akhir Januari. Hasil dibanding rata-rata saham bursanya, sebelum biaya:</p>'
            + tb(("Yang dibeli", "Enam bursa tanpa jual kosong", "Indonesia, 21 Januari", "Tahun yang unggul di Indonesia"), (("Paling jatuh setahun", "−0,5%", "+0,7%", "10 dari 21"), ("Paling sepi", "−0,1%", "+0,5%", "12 dari 21"), ("Paling dekat puncak", "+0,5%", "+0,4%", "11 dari 21")))
            + '<p>Semuanya setara lempar koin. Angka Indonesia untuk saham terpuruk pun terangkat satu tahun saja, yaitu Januari 2019 (+19%). Menjual lebih cepat, sesudah 10 hari, juga tidak menolong.</p>'
            '<p><b>Jangan tertukar</b> dengan <a href="#musim">akhir Desember</a>: itu tentang IHSG secara keseluruhan pada lima hari bursa terakhir, bukan tentang saham mana yang dipilih.</p>'
            '<p class="redup">Status: gugur. Bukan saran.</p></div>')


def bagian_dasarpuncak():
    """pemulihan sesudah jatuh dalam dan tanda dasar/puncak (PROTOKOL_dasarpuncak.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="dasarpuncak"><h3>Dari dasar ke puncak: seberapa jauh, dan bisakah dikenali?</h3><p><b>Kebanyakan tidak kembali ke puncak lamanya dalam 3 tahun.</b> Saham Indonesia 2003–2026, dihitung sejak pertama kali jatuh sedalam ini dari tertinggi 3 tahun:</p>'
            + tb(("Sudah jatuh", "Perlu naik untuk kembali", "Kembali dalam 1 tahun", "Kembali dalam 3 tahun", "Untung sesudah 3 tahun", "Sempat turun lagi (tengah)"), (("Jatuh 50%", "+100%", "13 dari 100", "28 dari 100", "40 dari 100", "−51%"), ("Jatuh 70%", "+233%", "9 dari 100", "16 dari 100", "44 dari 100", "−54%"), ("Jatuh 80%", "+400%", "4 dari 100", "11 dari 100", "38 dari 100", "−57%")))
            + '<p>Data resmi BEI 2020–2026 lebih buruk: yang jatuh 70% hanya 8 dari 100 kembali dalam 3 tahun.</p>'
            '<p><b>Kalau tepat di dasar?</b> Untuk saham yang jatuh 50%, dasarnya baru datang sekitar 9 bulan kemudian, di 27% dari harga puncak. Dari sana kenaikan tertinggi setahun berikutnya bernilai tengah <b>+108%</b>. Walau begitu, dalam 2 tahun yang pulih hanya 57% dari kerugiannya, dan yang pulih penuh 22 dari 100. Dasar itu baru diketahui sesudah lewat.</p>'
            '<p><b>Bisakah dikenali saat itu juga? Tidak dengan 16 tanda yang diuji.</b> Calon dasar dianggap berhasil bila naik 30% sebelum turun 10%. Calon puncak sebaliknya: turun 30% sebelum naik 10%. Hasil Indonesia:</p>'
            + tb(("Tanda", "Berhasil", "Selisih dengan calon lain"), (("<b>Dasar:</b> semua saham yang jatuh ≥50%", "25 dari 100", "–"), ("RSI di bawah 30", "22", "−1"), ("Kembali di atas MA50", "26", "−1"), ("60 hari tanpa terendah baru", "26", "−3"), ("Volume 3x dan naik", "27", "+2"), ("Jatuh 20% dalam 10 hari", "25", "0"), ("Sudah di atas MA200 lagi", "28", "+2"), ("<b>Puncak:</b> semua saham yang naik ≥2x", "25 dari 100", "–"), ("RSI di atas 80", "20", "−4"), ("Jebol MA50", "24", "+1"), ("Turun 20% dari puncak", "30", "+2"), ("Harga 2x MA200", "28", "+1")))
            + '<p>Lemparan acak pun menghasilkan 25 dari 100, karena jarak ke +30% tiga kali lebih jauh daripada ke −10%. Selisih dihitung di bulan yang sama, jadi bisa berbeda dari pengurangan langsung. Enam tanda lain hasilnya serupa. Di luar negeri harga 2x MA200 nyaris lolos (+10 poin), tetapi di Indonesia tidak terulang.</p>'
            '<p><b>Batasnya:</b> data Yahoo kurang memuat saham yang sudah dihapus, jadi kenyataannya cenderung lebih buruk. Masa jatuh 2026 ikut terhitung.</p>'
            '<p class="redup">Status: angka pemulihan = informasi; tanda dasar dan puncak = gugur. Bukan saran.</p></div>')


def bagian_gelombang():
    """siklus lama, Elliott Wave, dan pola lain lawan harga tiruan (PROTOKOL_siklusgelombang.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="gelombang"><h3>Apakah siklus yang lalu memenuhi Elliott Wave?</h3><p><b>Tidak lebih daripada harga acak.</b> Lima gelombang selalu bisa ditemukan di grafik mana pun. Maka harga asli dibandingkan dengan harga tiruan: besar gerak hariannya sama, arah naik-turunnya diundi. Kalau teorinya benar, polanya harus lebih sering di harga asli.</p>'
            + tb(("Saham di 11 bursa", "Harga asli", "Harga tiruan"), (("Ayunan memenuhi aturan lima gelombang", "6,1%", "6,0%"), ("Koreksi berhenti di rasio Fibonacci", "19,6%", "19,3%"), ("Lalu diikuti koreksi A-B-C dan puncak baru", "6,3%", "6,8%"), ("Gelombang ketiga paling panjang", "63%", "67%"), ("Ketidakteraturan jarak antar puncak (makin kecil makin teratur)", "0,80", "0,80")))
            + '<p>Di saham Indonesia saja: 5,3% lawan 5,8%. Baris terakhir berarti siklusnya tidak punya jadwal: jarak dari puncak ke puncak sama acaknya dengan harga tiruan.</p>'
            '<p><b>IHSG agak berbeda, tetapi tidak berguna.</b> Sejak 1990 bentuk lima gelombang muncul 18 kali dari 115 kesempatan, sekitar dua kali harga tiruan. Di 28 indeks negara lain kelebihan itu tidak ada. Teorinya bilang sesudah gelombang kelima pasar terkoreksi. Nyatanya, IHSG 60 hari kemudian naik 3,2%, setara dengan sesudah puncak lain (2,7%).</p>'
            '<p><b>Adakah pola lain?</b></p><ul><li><b>Naiknya cepat, turunnya lama.</b> Di saham Indonesia, ayunan naik berlangsung sekitar 18% lebih singkat daripada ayunan turun. Searah di 9 dari 11 bursa. Ini sifat pasar, bukan tanda beli.</li>'
            '<li><b>Tren IHSG dulu berlanjut, sekarang tidak konsisten.</b> Memegang IHSG hanya saat naik dalam 60 hari terakhir unggul jauh sebelum 2004 (+13% lawan +1% setahun), tetapi kalah pada 2004–2011 dan 2012–2018, serta kalah di 25 dari 29 indeks luar. Manfaat yang tersisa: penurunannya lebih dangkal (−29% lawan −61% sejak 2004).</li></ul>'
            '<p class="redup">Status: Elliott Wave gugur sebagai tanda. Kotak Elliott di kartu saham tetap ada hanya sebagai pembanding. Bukan saran.</p></div>')


def bagian_lantai50():
    """lantai harga Rp50 (PROTOKOL_lantai50.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="lantai50"><h3>Beli saham Rp51–60: ruginya terbatas?</h3><p><b>Tidak. Lantai Rp50 bukan pelindung.</b> Idenya terdengar masuk akal: harga tidak bisa turun jauh di bawah Rp50, sedangkan naiknya tidak terbatas. Hasil nyata memakai harga resmi BEI 2020–2026, beli di antrean jual dan jual di antrean beli:</p>'
            + tb(("Dipegang", "Yang untung", "Nilai tengah", "Tidak ada pembeli saat mau dijual"), (("20 hari bursa", "31 dari 100", "−4%", "17 dari 100"), ("60 hari bursa", "33 dari 100", "−8%", "29 dari 100"), ("120 hari bursa", "34 dari 100", "−11%", "35 dari 100")))
            + '<p>Untuk 20 hari, rata-ratanya 3% lebih buruk daripada saham Rp101–150. Bila saham tanpa pembeli dianggap tetap laku di harga penutupan, rata-ratanya sedikit lebih tinggi, tetapi selisihnya tidak bisa dibedakan dari kebetulan.</p>'
            '<p><b>Dua sebabnya:</b></p><ul><li><b>Lantai itu jebakan.</b> Di Rp50 antrean beli sering kosong. Harganya memang berhenti turun, tetapi uangnya tidak bisa keluar.</li><li><b>Lantainya bocor.</b> Sejak 2023 harga di bawah Rp50 menjadi biasa. Dari catatan saham Rp51–60 pada 2023, separuhnya pernah di bawah Rp50 dalam setahun, dan 42 dari 100 menyentuh Rp30 atau kurang.</li></ul>'
            '<p><b>Saham yang “bangun” dari Rp50</b> juga tidak menolong. Dibeli sehari sesudahnya, hanya 22 dari 100 yang untung dalam 5 hari.</p>'
            '<p class="redup">Status: gugur. Bukan saran.</p></div>')


def bagian_terlambat():
    """tanggal terbit laporan keuangan (PROTOKOL_terlambat.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="terlambat"><h3>Laporan keuangan terlambat: tanda bahaya?</h3><p><b>Bukan tanda jual, dan melapor cepat bukan tanda beli.</b> Anggapannya, perusahaan sehat melapor cepat dan yang bermasalah menunda. Diuji pada 7 kuartal (Q1 2025 sampai Q3 2026), hasil 20 hari dibanding saham ramai lain:</p>'
            + tb(("Kelompok", "Selisih rata-rata", "Mengalahkan saham biasa"), (("20% pertama yang melapor", "−0,1%", "53 dari 100"), ("Belum melapor saat tenggat", "+4,5%", "54 dari 100"), ("Lebih lambat 10 hari dari tahun lalu", "−1,4%", "46 dari 100")))
            + '<p><b>Angka +4,5% itu menipu.</b> Tanpa 5% saham terbaik tinggal +0,3%. Dibeli di antrean jual dan dijual di antrean beli, tinggal +1,6% dan tidak bisa dibedakan dari kebetulan. Jadi untungnya milik segelintir saham yang melesat.</p>'
            '<p><b>Batasnya:</b> baru 7 kuartal, dan hanya saham yang masih ramai diperdagangkan. Saham yang disuspensi karena sangat terlambat melapor tidak ikut terhitung, dan itu risiko tersendiri.</p>'
            '<p class="redup">Status: belum melapor = pembanding; dua lainnya gugur. Bukan saran.</p></div>')


def bagian_mereda():
    """gejolak pasar mereda (PROTOKOL_mereda.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="mereda"><h3>Gejolak pasar mereda: sudah aman masuk?</h3><p><b>Belum tentu. Pasar yang tenang kembali tidak lebih aman daripada hari biasa.</b> Yang dihitung: gejolak indeks melonjak dua kali lipat dari biasanya, lalu kembali hampir normal. Hasil 120 hari bursa sesudahnya:</p>'
            + tb(("Pasar", "Untung", "Sempat turun 10%", "Kejadian"), (("28 indeks luar negeri", "63 dari 100 (hari biasa 64)", "33 dari 100 (hari biasa 31)", "452"), ("IHSG sejak 1993", "71 dari 100 (hari biasa 64)", "18 dari 100 (hari biasa 35)", "17")))
            + '<p><b>IHSG tampak lebih baik, tetapi kejadiannya hanya 17.</b> Selisihnya belum bisa dibedakan dari kebetulan, dan di luar negeri tidak terulang.</p>'
            '<p><b>Keadaan sampai 23 Desember 2026:</b> gejolak IHSG melonjak 16 Oktober dan mereda 1 Desember. Hati-hati, tanda yang sama muncul 5 Agustus 2026, dan 60 hari bursa sesudahnya IHSG tertinggal sekitar 20 poin persen dari rata-ratanya.</p>'
            '<p class="redup">Status: pembanding, tidak dipakai untuk menentukan waktu masuk. Bukan saran.</p></div>')


def bagian_seimbang():
    """menyeimbangkan ulang saham dan simpanan (PROTOKOL_seimbang.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="seimbang"><h3>Porsi saham melenceng: seberapa sering dikembalikan?</h3><p><b>Setahun sekali sudah cukup.</b> Contohnya separuh uang di saham, separuh di simpanan 4% setahun. Saat saham naik atau turun, porsinya bergeser, lalu dikembalikan ke separuh-separuh. Rata-rata semua masa 10 tahun, tanpa dividen, sesudah biaya:</p>'
            + tb(("Cara", "28 indeks luar, per tahun", "Penurunan terdalam", "IHSG, per tahun", "Penurunan terdalam IHSG"), (("Dibiarkan", "5,5%", "−24%", "8,3%", "−30%"), ("Tiap bulan", "5,5%", "−23%", "8,0%", "−26%"), ("Setahun sekali", "5,7%", "−22%", "8,3%", "−25%"), ("Hanya bila melenceng 10 poin", "5,7%", "−23%", "8,4%", "−26%")))
            + '<p><b>Ini bukan sumber untung.</b> Setahun sekali mengalahkan tiap bulan di 27 dari 28 indeks, tetapi hanya 0,2% setahun, dan untuk masa yang mulai sejak 2008 selisihnya nol.</p>'
            '<p><b>Gunanya:</b> risikonya tidak membesar diam-diam. Di IHSG, uang yang dibiarkan pelan-pelan berisi saham lebih banyak, sehingga jatuhnya lebih dalam. Mengeceknya tiap bulan tidak menambah apa-apa selain kerja dan biaya.</p>'
            '<p class="redup">Status: pembanding, cara mengelola dan bukan sinyal. Porsi separuh hanya contoh. Bukan saran.</p></div>')


def bagian_poles():
    """memoles portofolio di akhir kuartal (PROTOKOL_poles.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="poles"><h3>Akhir kuartal: dana memoles portofolio?</h3><p><b>Tidak ada jejak yang bisa dipakai.</b> Dugaannya, pengelola dana membeli saham yang sudah naik dan membuang yang jatuh menjelang laporan kuartal, lalu berbalik sesudahnya. Diuji pada 90 akhir kuartal di 10 bursa luar negeri, dibanding rata-rata semua saham:</p>'
            + tb(("Saham", "Dugaan", "Hasil 5 hari", "Bursa yang positif"), (("Paling naik, sebelum akhir kuartal", "naik", "+0,02%", "5 dari 10"), ("Paling naik, sesudahnya", "turun", "+0,16%", "6 dari 10"), ("Paling jatuh, sebelum akhir kuartal", "turun", "+0,10%", "6 dari 10"), ("Paling jatuh, sesudahnya", "naik", "+0,01%", "5 dari 10")))
            + '<p>Semua selisihnya mendekati nol, dua di antaranya malah berlawanan arah, dan akhir kuartal tidak berbeda dari akhir bulan biasa.</p>'
            '<p>Data Indonesia sengaja tidak dibuka, karena pola yang gagal di luar negeri lalu tampak bagus di satu negara biasanya hanya kebetulan.</p>'
            '<p class="redup">Status: gugur. Jangan tertukar dengan pola IHSG di akhir Desember, yang diuji terpisah. Bukan saran.</p></div>')


def bagian_istirahat():
    """juara yang sedang istirahat / momentum menengah (PROTOKOL_istirahat.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="istirahat"><h3>Juara yang sedang istirahat: layak ditunggu?</h3><p><b>Tidak.</b> Dugaannya, saham yang naik kencang 6-12 bulan lalu lalu diam setengah tahun akan melanjutkan kenaikannya. Diuji 262 bulan di 10 bursa luar negeri, dibanding rata-rata semua saham:</p>'
            + tb(("Saham", "20 hari", "60 hari", "Bursa positif (20 hari)"), (("Naik kencang 6-12 bulan lalu", "+0,02%", "-0,10%", "6 dari 10"), ("Naik kencang 6 bulan terakhir", "+0,13%", "+0,38%", "6 dari 10"), ("Juara lama yang sekarang diam", "-0,28%", "-0,42%", "4 dari 10"), ("Kuat di kedua masa", "+0,16%", "+0,42%", "7 dari 10"), ("<b>Pembanding: dekat puncak setahun</b>", "+0,38%", "+0,88%", "7 dari 10")))
            + '<p>Tidak satu pun dari empat cara itu memenuhi syarat, dan tidak satu pun mengungguli dekat puncak. Angka dekat puncak di tabel berasal dari bursa yang sudah pernah dipakai, jadi bukan bukti baru, dan belum dipotong ongkos.</p>'
            '<p class="redup">Status: gugur. Data Indonesia sengaja tidak dibuka. Bukan saran.</p></div>')


def bagian_menyusul():
    """saham kecil menyusul saham besar (PROTOKOL_menyusul.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="menyusul"><h3>Saham besar sudah naik: saham kecil menyusul?</h3><p><b>Tidak.</b> Dugaannya, kabar baik masuk ke saham ramai dulu, lalu saham yang lebih sepi menyusul beberapa hari kemudian. Diuji pada 1.415 kejadian di 10 bursa luar negeri, saat saham besar naik jauh lebih cepat daripada saham kecil:</p>'
            + tb(("Sesudah saham besar melaju", "5 hari", "20 hari"), (("Saham kecil dibanding saham besar", "+0,08%", "+0,04%"), ("Saham kecil dibanding kebiasaannya sendiri", "+0,01%", "-0,20%"), ("Saham kecil yang belum bergerak dibanding saham kecil lain", "+0,09%", "-0,03%")))
            + '<p>Semua selisihnya mendekati nol, jauh di bawah ongkos jual beli di BEI sekitar 0,8-1,2%. Jadi "yang besar sudah naik, tinggal yang kecil" bukan alasan membeli.</p>'
            '<p class="redup">Status: gugur. Data Indonesia sengaja tidak dibuka. Bukan saran.</p></div>')


def bagian_teratur():
    """transaksi yang teratur (PROTOKOL_teratur.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="teratur"><h3>Saham yang transaksinya teratur tiap hari: lebih baik?</h3><p><b>Tidak.</b> Ada saham yang nilai transaksinya hampir sama setiap hari, ada yang melonjak-lonjak. Dugaannya, yang teratur lebih sehat. Diuji di 10 bursa luar negeri selama 262 bulan, dibanding rata-rata semua saham:</p>'
            + tb(("Kelompok", "20 hari", "60 hari"), (("Transaksi paling teratur", "-0,18%", "-0,46%"), ("Teratur dan dekat puncak setahun", "0,00%", "+0,17%"), ("Teratur, pada gejolak dan keramaian yang mirip", "+0,03%", "-0,07%"), ("Transaksinya makin teratur", "+0,01%", "+0,03%")))
            + '<p>Tidak satu pun lolos. Menambah syarat "teratur" pada saham dekat puncak malah membuat hasilnya lebih buruk. Jadi teratur atau tidaknya transaksi bukan alasan membeli.</p>'
            '<p class="redup">Status: gugur. Data Indonesia sengaja tidak dibuka. Bukan saran.</p></div>')


def bagian_ujigaris():
    """kembali ke garis yang baru ditembus (PROTOKOL_ujigaris.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="ujigaris"><h3>Harga baru tembus: tunggu kembali ke garisnya dulu?</h3><p><b>Menunggu tidak lebih baik.</b> Nasihat populernya: jangan mengejar harga yang baru menembus tertinggi setahun, tunggu turun lagi ke garis itu, baru beli. Diuji di 10 bursa luar negeri, dibanding rata-rata semua saham pada tanggal yang sama:</p>'
            + tb(("Waktu beli", "20 hari", "60 hari"), (("Langsung sesudah tembus", "+1,14%", "+2,59%"), ("Saat harga kembali ke garis", "+0,25%", "+1,66%"), ("Sesudah kembali lalu memantul", "+0,48%", "+1,76%"), ("Kembali ke garis, transaksi sepi", "+0,84%", "+2,44%"), ("Sesudah jebol 5% di bawah garis", "+0,24%", "+0,53%")))
            + '<p>Tidak ada cara menunggu yang lolos. Baris terakhir juga penting: harga yang jatuh 5% di bawah garis tembusnya <b>bukan tanda akan terus turun</b>, hasilnya sama seperti saham biasa.</p>'
            '<p>Ini tidak berarti "kejarlah yang baru tembus". Kelebihan 20 hari kira-kira habis oleh ongkos jual beli di BEI (0,8-1,2%), dan hanya sekitar 51 dari 100 kejadian yang mengalahkan saham lain.</p>'
            '<p class="redup">Status: gugur. Data Indonesia sengaja tidak dibuka. Bukan saran.</p></div>')


def bagian_pembelikuat():
    """transaksi lebih ramai saat naik daripada saat turun (PROTOKOL_pembelikuat.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="pembelikuat"><h3>Lebih ramai saat naik daripada saat turun: tanda pembeli kuat?</h3><p><b>Bukan tanda baru.</b> Kepercayaannya: bila uang yang berpindah pada hari naik jauh lebih besar daripada pada hari turun, ada pembeli kuat. Diuji di 10 bursa luar negeri, dibanding rata-rata semua saham pada bulan yang sama:</p>'
            + tb(("Kelompok saham", "20 hari", "60 hari"), (("Pembeli paling kuat", "+0,18%", "+0,54%"), ("Pembeli kuat dan dekat puncak setahun", "+0,33%", "+0,71%"), ("Pembeli kuat, kenaikan dan jarak puncak disamakan", "+0,04%", "+0,14%"), ("Pembeli kuat, harga diam 60 hari", "-0,05%", "+0,05%"), ("Penjual kuat, kenaikan dan jarak puncak disamakan", "-0,05%", "-0,23%"), ("Pembanding: dekat puncak setahun saja", "+0,38%", "+0,89%")))
            + '<p>Baris ketiga adalah kuncinya. Begitu dibandingkan dengan saham yang naiknya sama banyak, kelebihannya hampir hilang. Jadi "pembeli kuat" terutama hanya cara lain melihat bahwa harganya sudah naik.</p>'
            '<p>Kebalikannya juga berlaku: transaksi yang lebih ramai saat turun <b>bukan tanda keluar</b> yang bisa diandalkan. Semua kelebihan 20 hari di tabel ini di bawah ongkos jual beli di BEI (0,8-1,2%).</p>'
            '<p class="redup">Status: pembanding (digabung dekat puncak), sisanya gugur. Data Indonesia sengaja tidak dibuka. Bukan saran.</p></div>')


def bagian_papankhusus():
    """masuk dan keluar papan pemantauan khusus (PROTOKOL_papankhusus.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="papankhusus"><h3>Saham di papan pemantauan khusus: beli menjelang keluar?</h3><p><b>Untungnya terlihat, tetapi tidak bisa diambil.</b> Sesudah disuspensi, saham biasanya masuk papan khusus (lelang berkala) selama 7 hari bursa lalu kembali ke papan biasa. Diuji dengan data resmi BEI 2025-2026, dibanding rata-rata saham likuid pada tanggal yang sama:</p>'
            + tb(("Cara", "Rata-rata", "Nilai tengah", "Menang", "Harga nyata + ongkos"), (("Beli hari ke-5 di papan, jual saat keluar (155 kejadian)", "+7,8%", "+4,2%", "60 dari 100", "+1,8%, tidak meyakinkan"), ("Beli hari ke-5 di papan, tahan 5 hari (248)", "+6,7%", "-1,1%", "47 dari 100", "+0,9%, tidak meyakinkan"), ("Beli saat keluar, tahan 5 hari (191)", "+1,7%", "-2,8%", "43 dari 100", "-2,7%"), ("Beli saat keluar, tahan 20 hari (191)", "+9,0%", "+0,4%", "50 dari 100", "+3,2%, tidak meyakinkan")))
            + '<p>Mengapa hilang? Pada cara pertama, 44 dari 155 saham <b>tidak punya penjual</b> saat mau dibeli. Justru yang itu naik rata-rata 17,6%. Yang benar-benar bisa dibeli hanya 3,9%, sebelum selisih antrean dan ongkos. Yang mudah dibeli adalah yang kurang diminati.</p>'
            '<p>Bagi yang memegang sahamnya: ini masa yang liar ke dua arah. Dalam 5 hari sesudah keluar dari papan, 17 dari 100 naik 20% atau lebih dan 16 dari 100 turun 20% atau lebih.</p>'
            '<p class="redup">Status: pembanding (cara pertama), sisanya gugur. Anggota papan ditaksir dari harga buka yang kosong, bukan daftar resmi; datanya baru 2 tahun. Bukan saran.</p></div>')


def bagian_cangkir():
    """bentuk cangkir, pegangan, pulih cepat/lambat (PROTOKOL_cangkir.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="cangkir"><h3>Pola cangkir (cup and handle): bentuknya penting?</h3><p><b>Belum terbukti.</b> Resep terkenal: harga turun lalu pulih membentuk cangkir, turun sedikit lagi (pegangan), kemudian menembus puncak lamanya. Diuji di 10 bursa luar negeri pada 25.621 tembusan, dibanding rata-rata semua saham pada tanggal yang sama:</p>'
            + tb(("Bentuk sebelum tembus", "20 hari", "60 hari", "Menang (60 hari)"), (("Cangkir bulat", "+1,0%", "+3,5%", "52 dari 100"), ("Cangkir dengan pegangan", "+0,8%", "+2,7%", "55 dari 100"), ("Pulih cepat (paling lama 30 hari)", "+0,6%", "+0,0%", "46 dari 100"), ("Pulih lambat (120 hari atau lebih)", "+1,3%", "+2,2%", "49 dari 100"), ("Pembanding: semua yang tembus", "+1,1%", "+2,6%", "52 dari 100")))
            + '<p>Cangkir bulat paling mendekati: pada 60 hari positif di 10 dari 10 bursa, tetapi kelebihannya belum cukup meyakinkan. Menunggu "pegangan" tidak menolong, dan yang pulih cepat paling lemah pada 60 hari.</p>'
            '<p>Hati-hati membaca rata-ratanya. Di semua bentuk, <b>saham yang di tengah justru tertinggal</b> 1 sampai 6% pada 60 hari. Rata-rata positif datang dari sedikit saham yang melesat.</p>'
            '<p class="redup">Status: cangkir bulat = pembanding, sisanya gugur. Data Indonesia sengaja tidak dibuka. Angka belum dikurangi ongkos. Bukan saran.</p></div>')


def bagian_naikkelas():
    """peringkat keramaian naik/turun dibanding setahun lalu (PROTOKOL_naikkelas.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="naikkelas"><h3>Dulu sepi, sekarang ramai: saham yang naik kelas?</h3><p><b>Tidak ada kelebihan sendiri.</b> Dugaannya: saham yang setahun lalu sepi lalu kini termasuk ramai sedang mendapat pembeli baru, dan itu bertahan lama. Diuji di 10 bursa luar negeri, dibanding rata-rata semua saham pada bulan yang sama:</p>'
            + tb(("Kelompok saham", "20 hari", "60 hari"), (("Naik kelas paling jauh", "+0,08%", "+0,15%"), ("Naik kelas dan dekat puncak setahun", "+0,38%", "+0,75%"), ("Naik kelas, kenaikan dan jarak puncak disamakan", "+0,06%", "+0,12%"), ("Naik kelas, harga setahun belum bergerak", "-0,02%", "+0,05%"), ("Turun kelas, kenaikan dan jarak puncak disamakan", "-0,05%", "-0,09%"), ("Pembanding: dekat puncak setahun saja", "+0,38%", "+0,87%")))
            + '<p>Baris kedua terlihat bagus, tetapi sama saja dengan baris terakhir. Yang bekerja adalah dekatnya puncak, bukan naik kelasnya. Pola yang sama terjadi pada uji "pembeli kuat".</p>'
            '<p>Berguna untuk diingat: saham yang makin ramai tetapi harganya belum bergerak <b>bukan tanda akan menyusul naik</b>, dan saham yang makin sepi <b>bukan tanda harus keluar</b>.</p>'
            '<p class="redup">Status: pembanding (digabung dekat puncak), sisanya gugur. Data Indonesia sengaja tidak dibuka. Angka belum dikurangi ongkos. Bukan saran.</p></div>')


def bagian_puncakteman():
    """dekat puncak bersama saham sekelompoknya (PROTOKOL_puncakteman.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="puncakteman"><h3>Dekat puncak bersama teman sekelompoknya: lebih kuat?</h3><p><b>Tidak, malah sedikit lebih lemah.</b> Dugaannya: saham dekat puncak lebih meyakinkan bila saham lain yang biasa bergerak searah dengannya juga dekat puncak. "Teman" di sini 10 saham yang geraknya paling mirip. Diuji di 10 bursa luar negeri selama 260 bulan:</p>'
            + tb(("Kelompok saham", "20 hari", "60 hari", "Bursa yang positif (60 hari)"), (("Teman-temannya dekat puncak", "-0,19%", "-0,53%", "0 dari 10"), ("Dekat puncak bersama temannya, dibanding seluruh daftar dekat puncak", "-0,10%", "-0,37%", "2 dari 10"), ("Teman dekat puncak, kenaikan dan jarak puncak sendiri disamakan", "-0,12%", "-0,43%", "0 dari 10"), ("Jauh dari puncak, temannya sudah di puncak", "-0,20%", "-0,62%", "2 dari 10")))
            + '<p>Baris terakhir menjawab harapan yang sering terdengar, "temannya sudah naik, ini pasti menyusul". <b>Saham yang tertinggal dari kelompoknya tidak menyusul</b>, rata-rata malah makin tertinggal sedikit.</p>'
            '<p>Arah kebalikannya (dekat puncak sendirian) tampak sedikit lebih baik, tetapi baru terlihat sesudah hasil keluar dan kecil sekali, jadi tidak dijadikan aturan.</p>'
            '<p class="redup">Status: gugur. Data Indonesia sengaja tidak dibuka. Aturan dekat puncak tidak berubah. Bukan saran.</p></div>')


def bagian_peganglama():
    """dekat puncak dipegang 1/3/6/12 bulan sesudah ongkos (PROTOKOL_peganglama.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="peganglama"><h3>Dekat puncak: pegang sebulan atau setahun?</h3><p><b>Memegang lebih lama menghemat ongkos, tetapi kelebihannya ikut habis.</b> Ongkos memakan hampir seluruh kelebihan aturan dekat puncak, jadi dicoba memegang lebih lama supaya jarang jual beli. Diuji di 10 bursa luar negeri selama 250 bulan. Angka per bulan, di atas rata-rata semua saham:</p>'
            + tb(("Lama pegang", "Sebelum ongkos", "Sesudah ongkos 1% bolak-balik"), (("1 bulan (aturan sekarang)", "+0,46%", "+0,07%"), ("3 bulan", "+0,28%", "+0,09%"), ("6 bulan", "+0,16%", "+0,05%"), ("12 bulan", "+0,01%", "-0,05%")))
            + '<p>Kelebihan menurut umur sejak dibeli:</p>'
            + tb(("Bulan ke-", "Kelebihan bulan itu"), (("1", "+0,46%"), ("2 dan 3", "+0,17% dan +0,19%"), ("4", "+0,08%"), ("5 dan 6", "-0,01% dan +0,05%"), ("7 sampai 12", "-0,03% sampai -0,23%")))
            + '<p><b>Gunanya:</b> dekat puncak adalah tanda jangka pendek. Membeli karena dekat puncak lalu menyimpannya setahun tidak punya dasar di data ini. Sesudah sekitar empat bulan, saham itu sama saja dengan saham lain.</p>'
            '<p>Sesudah ongkos, tidak ada lama pegang yang meyakinkan. Semuanya mendekati nol.</p>'
            '<p class="redup">Status: gugur. Data Indonesia sengaja tidak dibuka. Aturan yang dikunci tetap disusun ulang tiap bulan. Bukan saran.</p></div>')


def bagian_struktur():
    """blok nego, rights, harga perdana (PROTOKOL_struktur.txt, putaran 123-125); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="struktur"><h3>Blok besar, rights issue, harga perdana</h3><p><b>Tidak ada peluang beli yang lolos.</b> Dicari peluang dari kejadian khusus di BEI, memakai data resmi 2020 sampai 22 Desember 2026. Beli sehari sesudah kejadian, lalu dibandingkan dengan rata-rata saham likuid, sebelum ongkos:</p>'
            + tb(("Kejadian", "Jumlah", "20 hari", "60 hari", "Menang (20 hari)"), (("Blok besar di pasar nego, harga 10% lebih di atas pasar", "199", "-4,2%", "-3,3%", "30 dari 100"), ("Blok besar, harga setara pasar", "566", "-0,3%", "+3,3%", "42 dari 100"), ("Blok besar, harga 10% lebih di bawah pasar", "447", "+2,4%", "+10,4%", "43 dari 100"), ("5 hari sesudah ex rights", "62", "+1,2%", "+2,4%", "39 dari 100"), ("30 hari sesudah ex rights", "60", "+3,3%", "+0,9%", "33 dari 100"), ("Kembali ke atas harga perdana", "48", "+5,5%", "-4,2%", "44 dari 100"), ("Jatuh ke bawah harga perdana", "237", "-1,9%", "-0,2%", "41 dari 100")))
            + '<p><b>Hati-hati dengan angka plus.</b> Pada blok murah, +10,4% itu berasal dari segelintir saham yang melonjak. Tanpa 5% terbaik, hasilnya -4,0%, dan saham yang di tengah kalah 6,1%.</p>'
            '<p><b>Gunanya:</b> blok besar yang dibeli jauh di atas harga pasar sering dianggap kabar baik. Di data ini, 20 hari sesudahnya saham itu justru lebih sering kalah. Buktinya belum cukup kuat untuk dijadikan aturan.</p>'
            '<p class="redup">Status: blok mahal dan jatuh ke bawah harga perdana jadi pembanding arah turun, sisanya gugur. Ada 21 uji sekaligus, jadi satu yang tampak menonjol bisa saja kebetulan. Bukan saran.</p></div>')


def bagian_naiksendiri():
    """kenaikan milik saham sendiri vs ikut pasar (PROTOKOL_naiksendiri.txt, putaran 126); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="naiksendiri"><h3>Naik karena dirinya sendiri atau ikut pasar?</h3><p><b>Sedikit lebih baik daripada melihat kenaikan biasa, tetapi belum cukup.</b> Kenaikan setahun tiap saham dipisah: bagian yang ikut pasar dan bagian miliknya sendiri. Diuji di 10 bursa luar negeri selama 262 bulan, di atas rata-rata semua saham, sebelum ongkos:</p>'
            + tb(("Yang dibeli", "20 hari", "60 hari"), (("Paling naik karena dirinya sendiri", "+0,16%", "+0,48%"), ("Sama, dan dekat puncak", "+0,35%", "+0,94%"), ("Paling lemah karena dirinya sendiri", "-0,25%", "-0,68%"), ("Pembanding: kenaikan setahun terbesar", "+0,04%", "+0,09%"), ("Pembanding: dekat puncak saja", "+0,37%", "+0,88%")))
            + '<p><b>Artinya:</b> digabung dengan dekat puncak pun hasilnya sama saja dengan dekat puncak sendirian. Pada saham yang kenaikan dan jarak ke puncaknya setara, tanda ini tidak menambah apa-apa.</p>'
            '<p class="redup">Status: pembanding. Data Indonesia sengaja tidak dibuka. Bukan saran.</p></div>')


def bagian_pencari():
    """mesin pencari 15.226 aturan x 3 (PROTOKOL_pencari.txt, putaran 127-129); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="pencari"><h3>Mesin pencari: 15.226 gabungan tanda sekaligus</h3><p><b>Satu calon baru ditemukan, yaitu tanda jangan beli.</b> Semua gabungan satu sampai tiga tanda harga dan volume dicoba. Kecuali baris pertama, sepertiga saham tersepi dibuang dulu, dan masa pegangnya 60 hari bila tidak disebut. Aturan dicari di 5 bursa, lalu diuji di 5 bursa lain. Sebagai pengaman, seluruh pencarian diulang pada data yang hasilnya dikocok.</p>'
            + tb(("Yang dicari", "Lolos di bursa pencari", "Di data yang dikocok", "Lolos di bursa penguji"), (("Yang akan unggul, semua saham", "99", "0", "1"), ("Yang akan unggul, tanpa saham tersepi", "2", "0", "0"), ("Yang akan unggul, dipegang 20 hari", "0", "0", "0"), ("Yang akan unggul, dipegang 120 hari", "0", "0", "0"), ("Yang akan tertinggal, 60 hari", "181", "0", "6 dari 20 teratas"), ("Yang akan tertinggal, 20 hari", "11", "0", "1 (gagal di Indonesia)"), ("Yang akan tertinggal, 120 hari", "315", "0", "10 dari 20, semua keluarga tanda di bawah ini")))
            + '<p><b>Pelajaran untuk pola naik:</b> 97 dari 99 aturan hilang begitu sepertiga saham tersepi dibuang. Untungnya hanya ada di saham yang sulit dibeli dan dijual. Di saham yang bisa ditransaksikan, tidak ada gabungan yang mengalahkan "dekat puncak". Satu-satunya yang lolos di luar negeri gagal tipis di Indonesia (t 1,9, syaratnya 2).</p>'
            '<h4>Calon baru: tertinggal saat pasar naik</h4><p>Tiga syarat: <b>pasar sedang naik</b>, harga saham termasuk <b>sepertiga yang paling jauh dari puncak setahunnya</b>, dan rata-rata 50 harinya termasuk <b>yang paling rendah dibanding rata-rata 200 hari</b>. Dibandingkan dengan rata-rata saham lain selama 60 hari:</p>'
            + tb(("Data", "Tertinggal", "Kalah dari rata-rata"), (("5 bursa penguji", "-2,3% (harapan wajar)", "64 dari 100"), ("Indonesia 2004-2026", "-3,8%", "64 dari 100"), ("BEI resmi 2021-2026", "-3,9%", "tidak dilaporkan")))
            + '<p>Di Indonesia saat pasar naik, saham seperti ini untung pada 37 dari 100 kejadian, sedangkan semua saham 43 dari 100.</p>'
            '<p><b>Berapa lama?</b> Di 5 bursa penguji, sesudah 120 hari saham seperti ini tertinggal 4,0% dan kalah pada 66 dari 100. Jadi ketinggalannya bertambah, tidak dikejar. Tandanya sekarang ada di kartu saham.</p>'
            '<p><b>Batasnya:</b></p><ul><li><b>Tidak berlaku saat pasar turun.</b> Pada bulan seperti itu tandanya hilang.</li><li>36 dari 100 tetap mengalahkan rata-rata, jadi ini bukan alasan menjual.</li><li><b>Kekuatannya mengecil di BEI.</b> Tertinggal 6,1% pada 2022 dan 4,6% pada 2025, tetapi hanya 0,3% pada 2024. Pada 2026 malah unggul 1,4%, dari 2 bulan saja.</li><li>Hampir seluruh kekuatannya berasal dari "jauh dari puncak". Syarat rata-rata 50 dan 200 hari hanya sedikit menambah.</li></ul>'
            '<p><b>Gunanya:</b> saat pasar sedang naik, jangan tergoda membeli saham yang tertinggal jauh dengan alasan "belum naik". Yang tertinggal cenderung tetap tertinggal.</p>'
            '<p class="redup">Status: calon. Lolos lima uji tekan, tetapi sebagian bursa penguji pernah dipakai di putaran lain. Bukan saran.</p></div>')


def bagian_pencaribei():
    """mesin pencari dengan data resmi BEI (PROTOKOL_pencaribei.txt, putaran 133); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="pencaribei"><h3>Mesin pencari dengan data asing dan antrean BEI</h3><p><b>Tidak ada peluang beli yang bertahan.</b> Mesin yang sama diberi data yang tidak ada di grafik biasa: beli-jual asing, besar tiap transaksi, letak harga tutup, gerak malam dan siang, jarak antrean, dan pasar nego. Aturan dicari pada Juli 2020 sampai Maret 2023, lalu diuji sejak Juli 2023.</p>'
            + tb(("Yang dicari", "Lolos masa pencari", "Lolos masa penguji", "Data kocokan yang ikut lolos"), (("Unggul, 20 hari", "210", "1", "0 dari 10 kali"), ("Unggul, 60 hari", "22", "0", "0 dari 10 kali"), ("Tertinggal, 20 hari", "285", "1", "3 dari 10 kali"), ("Tertinggal, 60 hari", "111", "0", "0 dari 10 kali")))
            + '<p><b>Satu yang unggul, gugur di uji tekan.</b> Saham kecil yang naik dan geraknya menyempit tampak +4,0% dalam 20 hari. Dengan harga antrean yang nyata tinggal +2,3%. Tanpa 10 saham penyumbang terbesar hasilnya −1,6%, dan pada saham dengan transaksi di atas Rp5 miliar −4,3%.</p>'
            '<p><b>Satu yang tertinggal, jadi pembanding.</b> Saham yang jarang disentuh asing, ditutup di bawah harga rata-rata hariannya, dan lemah selama 60 hari tertinggal 2,3% dalam 20 hari. Arahnya sama di 7 dari 7 tahun. Tetapi data yang dikocok pun meloloskan hal serupa 3 dari 10 kali, jadi buktinya belum cukup.</p>'
            '<p><b>Pelajarannya:</b> banyak aturan yang tampak menghasilkan 4 sampai 11% pada 2020–2023, lalu hampir semuanya hilang sesudah itu.</p>'
            '<p class="redup">Status: gugur dan pembanding. Datanya hanya sekitar 6 tahun dan tidak ada bandingan luar negeri. Bukan saran.</p></div>')


def bagian_pencaripasar():
    """mesin pencari keadaan pasar (PROTOKOL_pencaripasar.txt, putaran 134); angka tetap"""
    return ('<div class="kotak" id="pencaripasar"><h3>Kapan waktu terbaik masuk pasar?</h3><p><b>Tidak ada jawaban yang bertahan.</b> Mesin pencari dipakai untuk pasarnya, bukan sahamnya. Ada 15.226 gabungan keadaan pada 29 indeks luar negeri: tren, jarak dari puncak, gejolak, pasar dunia, dan musim. Pencarian memakai 15 negara sampai 2010, pengujian memakai 14 negara lain sejak 2011.</p>'
            '<ul><li>Gabungan yang mendahului kenaikan di atas biasanya: <b>0</b>.</li><li>Gabungan yang mendahului penurunan: <b>0</b>.</li></ul>'
            '<p>Syaratnya selisih sedikitnya 2% dalam 60 hari dan konsisten antar negara. Kelebihan yang lebih kecil mungkin ada, tetapi tidak bisa dibedakan dari kebetulan.</p>'
            '<p><b>Sebagai patokan:</b> tanpa memilih waktu sama sekali, indeks-indeks itu rata-rata naik sekitar 2% per 60 hari, sebelum dividen.</p>'
            '<p class="redup">Status: gugur. IHSG sengaja tidak dibuka. Bukan saran.</p></div>')


def bagian_pengikut():
    """pemimpin dan pengikut antar saham (PROTOKOL_pengikut.txt, putaran 135); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="pengikut"><h3>Saham A melonjak, saham B menyusul?</h3><p><b>Tidak terbukti.</b> Semua pasangan saham ramai BEI dicoba, 9.165 pasangan. Kejadiannya: A naik 5% di atas pasar, B belum ikut. B dibeli di harga buka besoknya. Pasangan dipilih dari Juli 2020 sampai Maret 2023, lalu semuanya dijalankan sejak Juli 2023:</p>'
            + tb(("Dipegang", "Pasangan terpilih", "Terpilih bila tanggalnya diacak", "Hasil saat dipilih", "Hasil sesudahnya", "Dengan harga nyata"), (("1 hari", "8", "6 sampai 11", "+1,3%", "−0,2%", "−0,8%"), ("5 hari", "90", "65 sampai 86", "+2,7%", "0,0%", "−0,7%")))
            + '<p><b>Contoh jebakannya:</b> pada masa pencarian, ANTM naik rata-rata 8,9% dalam 5 hari sesudah INAF melonjak, dari 16 kejadian. Tampak meyakinkan, padahal banyaknya pasangan seperti itu hampir sama dengan bila tanggalnya diacak.</p>'
            '<p><b>Gunanya:</b> kalimat "kalau saham ini terbang, saham itu biasanya menyusul" sebaiknya tidak dijadikan alasan membeli.</p>'
            '<p class="redup">Status: gugur. Bukan saran.</p></div>')


def bagian_pencaritahun():
    """mesin pencari pegangan setahun + dividen (PROTOKOL_pencaritahun.txt, putaran 136); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="pencaritahun"><h3>Dipegang setahun: siapa yang jarang rugi besar?</h3><p><b>Rajin membayar dividen dan tenang.</b> Mesin pencari dijalankan untuk pegangan setahun, dividen ikut dihitung. Tidak ada gabungan tanda yang terbukti memberi untung lebih besar. Yang terlihat jelas adalah siapa yang lebih sering rugi besar:</p>'
            + tb(("Indonesia 2006–2025, setahun", "Untung", "Rugi 30% atau lebih", "Rugi 50% atau lebih", "Hasil tengah"), (("Rajin dividen dan tenang", "57 dari 100", "8", "2", "+4,3%"), ("Semua saham", "45 dari 100", "22", "9", "−4,3%"), ("Jarang dividen dan liar", "35 dari 100", "38", "19", "−18,1%")))
            + '<p>Di harga resmi BEI sejak 2023 urutannya sama: rugi 30% atau lebih terjadi pada 9, 22, dan 30 dari 100.</p>'
            '<p><b>Batasnya penting:</b></p><ul><li><b>Untung rata-ratanya tidak lebih besar.</b> Di harga resmi BEI, kelompok rajin dan tenang malah 7,1% di bawah rata-rata semua saham. Rata-rata itu ditarik oleh segelintir saham liar yang melesat.</li><li>43 dari 100 tetap rugi dalam setahun.</li></ul>'
            '<p><b>Hasil mesinnya:</b> dari 15.226 gabungan, yang unggul 0. Yang tertinggal 560 lolos di bursa pencari, dan 10 dari 20 teratas lolos di bursa penguji. Data kocokan selalu 0. Tiga yang terkuat dibuka di Indonesia: dua gagal, dan satu (jarang dividen dan liar) gugur di harga resmi BEI. Ketiganya jadi pembanding.</p>'
            '<p class="redup">Sejalan dengan <a href="#ciri3">dividen dan tenang yang dipegang 3 tahun</a>. Bukan saran.</p></div>')


def bagian_buangburuk():
    """keranjang tanpa saham bertanda buruk (PROTOKOL_buangburuk.txt, putaran 137); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="buangburuk"><h3>Keranjang luas, saham bertanda buruk dibuang</h3><p><b>Arahnya benar, tetapi di Indonesia belum terbukti.</b> Sekeranjang saham ramai dibeli sama rata. Lalu dibuang yang <a href="#pencari">tertinggal jauh saat pasar naik</a> dan yang punya dua <a href="#merah">bendera merah</a> atau lebih. Selisihnya per 60 hari, sesudah ongkos:</p>'
            + tb(("Data", "Selisih", "Masa terburuk: keranjang biasa", "Masa terburuk: sesudah dibuang"), (("10 bursa luar negeri", "+0,48%", "−16,5%", "−15,2%"), ("Indonesia 2004–2026", "+0,65%", "−22,8%", "−20,4%"), ("Harga resmi BEI", "+0,02%", "−25,7%", "−20,3%")))
            + '<p>"Masa terburuk" adalah rata-rata 10% masa yang paling jelek.</p>'
            '<p><b>Artinya:</b> lolos di luar negeri (t 3,4), tetapi di Indonesia t-nya hanya 1,5 dari syarat 2. Yang sama di ketiga data adalah masa terburuknya lebih ringan. Jadi gunanya meredam, bukan menambah untung.</p>'
            '<p class="redup">Status: pembanding. Bukan saran.</p></div>')


def bagian_duamesin():
    """separuh dekat puncak, separuh dividen tenang (PROTOKOL_duamesin.txt, putaran 138); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="duamesin"><h3>Formula dua mesin: separuh dekat puncak, separuh dividen</h3><p><b>Tampak hebat, lalu gagal saat diuji ulang.</b> Separuh uang mengikuti saham dekat puncak, separuh lagi saham yang rajin membayar dividen dan tenang. Keuntungannya dibanding membeli semua saham sama rata, sesudah ongkos:</p>'
            + tb(("Bursa", "Selisih per tahun", "Bursa yang untung lebih", "Tahun yang untung lebih"), (("8 bursa pertama", "+3,7%", "8 dari 8", "17 dari 20"), ("6 bursa baru", "−0,3%", "2 dari 6", "10 dari 20"), ("Semua digabung", "+1,9%", "10 dari 14", "16 dari 20")))
            + '<p>Di 8 bursa pertama t-nya 2,6 dari syarat 3. Maka aturan yang sama diuji lagi di India, Thailand, Singapura, Korea, Afrika Selatan, dan Polandia. Hasilnya hilang, jadi Indonesia tidak dibuka.</p>'
            '<p><b>Yang bertahan:</b> jalannya lebih mulus. Penurunan terdalamnya lebih ringan daripada membeli semua saham di 12 dari 14 bursa. Tetapi tetap dalam: 27 sampai 71%.</p>'
            '<p class="redup">Status: gugur sebagai formula untung, disimpan sebagai cara meredam. Bukan saran.</p></div>')


def bagian_ulangtertinggal():
    """uji ulang tanda tertinggal saat pasar naik (PROTOKOL_ulangtertinggal.txt, putaran 139); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="ulangtertinggal"><h3>Tanda 🐢 diuji ulang di delapan bursa baru</h3><p><b>Bertahan, tetapi lebih lemah.</b> Saat pasar naik, saham yang <a href="#pencari">tertinggal jauh</a> cenderung makin tertinggal dalam 60 hari berikutnya:</p>'
            + tb(("Data", "Tertinggal", "Kalah dari saham lain"), (("Indonesia 2004–2026", "3,8%", "64 dari 100"), ("5 bursa penguji lama", "2,4%", "64 dari 100"), ("8 bursa baru", "1,4%", "59 dari 100")))
            + '<p>Di bursa baru arahnya sama di 8 dari 8 bursa (t 3,3). Harapan wajarnya sekarang diturunkan menjadi sekitar <b>1,4%</b>.</p>'
            '<p><b>Gunanya:</b> alasan untuk tidak membeli saat pasar naik. 41 dari 100 tetap mengalahkan saham lain, jadi bukan alasan menjual. Saat pasar turun tanda ini tidak berlaku.</p>'
            '<p class="redup">Status: calon. Bukan saran.</p></div>')


def bagian_pencarisepuluh():
    """mesin pencari 10 bursa + 8 penguji baru (PROTOKOL_pencarisepuluh.txt, putaran 140); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="pencarisepuluh"><h3>Mesin pencari dengan 18 bursa: hampir ketemu</h3><p><b>Lolos di luar negeri, gagal tipis di Indonesia.</b> Sepuluh bursa dipakai mencari dan delapan bursa baru menguji. Dari 15.226 gabungan, dua aturan beli lolos keduanya. Data kocokan menghasilkan 0.</p>'
            '<p>Yang terkuat: saham <b>dekat puncak setahun</b>, transaksinya <b>sedang</b>, dibeli saat <b>pasar naik</b>, dipegang 120 hari. Kelebihannya dibanding saham lain, sebelum ongkos:</p>'
            + tb(("Data", "Kelebihan", "t (syarat)"), (("10 bursa pencari", "+4,0%", "3,8 (3,5)"), ("8 bursa penguji baru", "+2,7%", "2,7 (2,5)"), ("Indonesia 2004–2026", "+6,0%", "1,97 (2)"), ("Harga resmi BEI", "+4,8%", "0,9"), ("Harga resmi BEI, tanpa 20 saham terbaik", "−7,0%", "−1,7")))
            + '<p><b>Kenapa tidak dipakai:</b> untungnya datang dari segelintir saham yang melesat. Hanya 48 dari 100 yang mengalahkan saham lain, dan hasil tengahnya 1,3% di bawah. Kalau 20 saham itu terlewat, hasilnya kalah.</p>'
            '<p><b>Pelajarannya:</b> semua 14 aturan terbaik memuat saham dekat puncak atau baru mencetak puncak. Mesin selalu kembali ke pola <a href="#nyata">dekat puncak</a>, tidak ada keluarga lain.</p>'
            '<p class="redup">Status: pembanding. Bukan saran.</p></div>')


def bagian_ikuttren():
    """sistem utuh ikut tren, dicek sebulan sekali (PROTOKOL_ikuttren.txt, putaran 141-142); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="ikuttren"><h3>Sistem ikut tren, dicek sebulan sekali</h3><p><b>Meredam di luar negeri, tetapi tidak di BEI.</b> Aturannya: beli saham yang menempel di puncak setahun, paling banyak 20. Jual kalau harganya turun di bawah rata-rata 200 hari. Uang yang menganggur disimpan.</p>'
            + tb(("Data", "Sistem, per tahun", "Semua saham, per tahun", "Jatuh terdalam sistem", "Jatuh terdalam semua saham"), (("Indonesia 2004–2026", "+13,4%", "+11,4%", "−52%", "−58%"), ("Harga resmi BEI 2021–2026", "+8,9%", "−0,4%", "−51%", "−45%"))) +
            '<p>Angka sudah dipotong ongkos. Di 18 bursa luar negeri, jatuh terdalamnya selalu lebih ringan daripada memegang semua saham. Rata-rata 27–34% dibanding 54–58%, dengan hasil tahunan kira-kira sama.</p>'
            '<p><b>Kenapa tidak dipakai:</b></p><ul><li>Kelebihannya belum bisa dibedakan dari kebetulan. t-nya 0,6 di Indonesia dan 1,4 di 8 bursa penguji baru, dari syarat 2.</li><li>Untung di BEI berasal dari tahun 2025 (+117%). Tahun 2026 rugi 47%, lebih dalam daripada semua saham (42%).</li><li>Tanpa 10 saham penyumbang terbesar, hasil di BEI menjadi −2,1% per tahun.</li></ul>'
            '<p class="redup">Status: pembanding. Bukan saran.</p></div>')


def bagian_modalkecil():
    """e-IPO pesanan kecil + tender wajib + simpanan (PROTOKOL_modalkecil.txt, putaran 143); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="modalkecil"><h3>Formula modal kecil: kumpulkan peluang kecil</h3><p><b>Sedikit di atas simpanan, dan untungnya dalam rupiah kecil.</b> Formula ini tidak menebak arah harga:</p>'
            '<ol><li>Pesan setiap <a href="#perdana">e-IPO</a> sekitar Rp1 juta. Jual pada hari pertama harganya mulai bergerak.</li><li>Ikut <a href="#tenderwajib">tender wajib</a> bila harga pasar di bawah atau sama dengan harga tender.</li><li>Sisa uang diam di simpanan.</li></ol>'
            '<p>Hasil 2020–2026 bila penjatahan IPO-nya buruk: dapat penuh hanya di IPO yang rugi, dan 1 lot di yang lain. Simpanan saja menghasilkan 3,5% per tahun.</p>'
            + tb(("Modal", "Lebih dari simpanan, per tahun", "Tanpa 5% IPO terbaik", "Tahun terburuk (2023)"), (("Rp10 juta", "Rp490 ribu", "−Rp60 ribu", "−12,3%"), ("Rp50 juta", "Rp620 ribu", "+Rp70 ribu", "+0,4%"), ("Rp100 juta", "Rp850 ribu", "+Rp290 ribu", "+2,5%"))) +
            '<p>Hanya modal Rp50 juta yang memenuhi semua syarat, itu pun tipis. Bila penjatahannya sedang (3 lot di IPO yang ramai), lebihnya sekitar Rp2,7–3,2 juta per tahun.</p>'
            '<p><b>Lebih aman dengan pesanan lebih kecil:</b> <a href="#satulot">1 sampai 5 lot per IPO</a>.</p><p><b>Batasnya:</b></p><ul><li><b>Tidak bisa diperbesar.</b> Pesanan Rp5 juta per IPO malah kalah dari simpanan, karena IPO yang sepi diterima penuh.</li><li>Bergantung pada jumlah IPO: 79 pada 2023, hanya 9 pada 2026.</li><li>Cara jualnya menentukan. Bila dijual di penutupan hari pertama, hasilnya kalah dari simpanan.</li><li>Semua bagiannya ditemukan di data yang sama, jadi ini belum bukti baru.</li></ul>'
            '<p class="redup">Status: calon. Bukan saran.</p></div>')


def bagian_satulot():
    """e-IPO dipesan sedikit lot (PROTOKOL_satulot.txt, putaran 144); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="satulot"><h3>e-IPO: memesan sedikit justru lebih aman</h3><p><b>Dengan 1 sampai 5 lot, hasilnya di atas simpanan pada 7 dari 7 tahun.</b> IPO yang sepi dan rugi biasanya diterima penuh, sedangkan yang ramai hanya memberi 1 lot. Kalau dari awal pesanannya sedikit, yang rugi pun hanya sedikit.</p>'
            '<p>Lebihnya dari simpanan per tahun, 319 IPO 2020–2026, modal Rp10 juta:</p>'
            + tb(("Pesanan tiap IPO", "Penjatahan buruk", "Penjatahan kejam", "Tahun di atas simpanan"), (("1 lot", "Rp913 ribu", "Rp223 ribu", "7 dari 7"), ("5 lot", "Rp867 ribu", "Rp177 ribu", "7 dari 7"), ("10 lot", "Rp810 ribu", "Rp120 ribu", "6 dari 7"))) +
            '<p>Buruk: IPO yang rugi diterima penuh, yang lain 1 lot. Kejam: sama, dan seperlima IPO yang paling untung tidak memberi satu lot pun. Dijual pada hari pertama harganya bergerak.</p>'
            '<p><b>Batasnya:</b></p><ul><li><b>Untungnya kecil dan tidak bisa diperbesar:</b> kira-kira Rp5–20 ribu per IPO.</li><li>Ongkos tetap Rp5.000 per IPO sudah menghapus untungnya pada penjatahan kejam. Periksa dulu biaya transfer dan biaya bulanan sekuritas.</li><li>Tahun 2026 hanya ada 9 IPO, jadi untungnya sekitar Rp70–550 ribu.</li><li>Dihitung dari data yang sama dengan <a href="#perdana">uji e-IPO</a> sebelumnya, jadi belum bukti baru.</li></ul>'
            '<p class="redup">Status: calon. Bukan saran memesan IPO tertentu.</p></div>')


def bagian_pantulsaham():
    """CMRY memantul? (PROTOKOL_pantulsaham.txt, putaran 145-146); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="pantulsaham"><h3>CMRY: benar bolak-balik, tetapi bukan karena garis support</h3><p><b>Harga CMRY memang cenderung kembali ke tengah.</b> Dalam 60 hari geraknya jauh lebih pendek daripada 1.000 harga tiruan yang urutan harinya dikocok. Tetapi menyentuh support atau resistance tidak terbukti membuatnya memantul.</p>'
            + tb(("CMRY, 2021–2026", "Memantul", "Harga tiruan"), (("Di support (14 kali)", "57 dari 100", "50 dari 100"), ("Di resistance (15 kali)", "60 dari 100", "50 dari 100"))) +
            '<p>Dengan 14–15 kejadian, selisih sebesar itu masih mudah terjadi karena kebetulan. Pada 211 saham bersama-sama hasilnya 48 dan 49 dari 100, seperti lempar koin.</p>'
            '<p><b>Formula yang dicoba:</b> beli sesudah harga 7% di bawah rata-rata 60 hari, jual sesudah kembali ke rata-rata itu. Ongkos 1% sudah dihitung.</p>'
            + tb(("Rata-rata yang dipakai", "Hasil total", "Lebih baik dari harga tiruan"), (("40 hari", "+16%", "69 dari 100"), ("60 hari", "+56%", "90 dari 100"), ("90 hari", "−1%", "49 dari 100"))) +
            '<p>Dengan 60 hari, 10 dari 13 transaksi untung, yang terburuk −14%, dan memegang terus memberi +17%.</p>'
            '<p><b>Kenapa belum lolos:</b></p><ul><li>Syaratnya 95 dari 100, yang tercapai 90.</li><li>Untungnya hilang bila rata-ratanya diganti 90 hari.</li><li>Pada 42 saham lain yang paling bolak-balik, cara yang sama rugi 0,6% per transaksi.</li></ul>'
            '<p class="redup">Status: pembanding. Bukan saran membeli atau menjual CMRY.</p></div>')


def bagian_sebabcmry():
    """CMRY bergerak karena apa? (PROTOKOL_sebabcmry.txt, putaran 147); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="sebabcmry"><h3>CMRY bergerak karena apa?</h3><p><b>Labanya naik dua kali lipat, tetapi pembeli makin pelit menilainya.</b> Dua hal itu saling meniadakan, sehingga harganya kembali ke tempat yang sama.</p>'
            + tb(("Akhir tahun", "Harga", "Laba per lembar", "Harga dibagi laba"), (("2022", "4.250", "Rp134", "32 kali"), ("2023", "4.010", "Rp156", "26 kali"), ("2024", "5.400", "Rp191", "28 kali"), ("2025", "5.650", "Rp256", "22 kali"), ("22 Des 2026", "4.200", "Rp271 (4 kuartal terakhir)", "15,5 kali"))) +
            '<p>Bahwa inilah sebab bolak-baliknya adalah tafsiran dari angka di atas, belum diuji.</p><p><b>Gerak 20 harinya ikut siapa?</b></p>'
            + tb(("Penyebab", "Menjelaskan gerak saat itu", "Meramal 20 hari berikutnya"), (("Dana asing masuk atau keluar", "17%", "0%"), ("Pasar secara umum", "14%", "0%"), ("Saham sejenis (ICBP, INDF, MYOR, ULTJ)", "7%", "0,5%"), ("Rupiah", "1%, tidak nyata", "0%"))) +
            '<p>Digabung, semuanya hanya menjelaskan 28%. Sisanya hal lain, misalnya berita perusahaan. Penyebab ini terlihat bersamaan dengan geraknya, jadi tidak bisa dipakai menebak.</p>'
            '<p><b>Dijadikan formula?</b> Saham yang labanya naik 20% lebih tetapi harganya diam kalah dari rata-rata semua saham pada 2 dari 3 tahun. Jadi formula ini gugur.</p>'
            '<p class="redup">Lihat juga <a href="#pantulsaham">apakah CMRY memantul</a>. Bukan saran membeli atau menjual.</p></div>')


def bagian_bolakbalik():
    """Saham bolak-balik dibeli saat jauh di bawah rata-rata (PROTOKOL_bolakbalik.txt, putaran 148-149); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="bolakbalik"><h3>Membeli saham bolak-balik saat jatuh sendirian: gugur</h3><p><b>Bagus di 10 bursa pertama, hilang di 8 bursa berikutnya.</b> Idenya dari CMRY: cari saham yang suka kembali ke tengah, beli saat turun 7% di bawah rata-rata 60 harinya dibanding pasar, lalu jual saat kembali.</p>'
            + tb(("Hasil di atas pasar, sebelum ongkos", "10 bursa pertama", "8 bursa baru"), (("Saham bolak-balik", "+0,68%", "+0,23%"), ("Yang paling bolak-balik", "+1,60%", "0,00%"), ("Saham lain", "−0,76%", "−0,20%"))) +
            '<p>Per transaksi, dipegang paling lama 60 hari. Di 8 bursa baru semua selisihnya masih bisa terjadi karena kebetulan.</p>'
            '<p>Karena tidak lolos ujian ulang, data Indonesia tidak dibuka untuk pola ini.</p>'
            '<p class="redup">Status: gugur, disimpan sebagai pembanding. Asal idenya: <a href="#pantulsaham">CMRY</a>.</p></div>')


def bagian_duaide():
    """Dunia serempak dan miring pasar (PROTOKOL_duniaserempak.txt, PROTOKOL_miringpasar.txt, putaran 150-151); angka tetap"""
    return ('<div class="kotak" id="duniaserempak"><h3>Saat bursa dunia naik bersama: tidak cukup kuat</h3><p><b>Bursa memang sedikit lebih baik saat dunia sedang naik, tetapi bedanya bisa saja kebetulan.</b> Diuji di 40 indeks negara, 1992–2026.</p>'
            '<p>Bila lebih dari separuh bursa dunia sedang naik, bulan berikutnya rata-rata +0,95%. Bila tidak, +0,33%. Beda ini hanya mengalahkan 83 dari 100 urutan acak (syaratnya 95), dan sejak 2008 menyusut dari +1,05% menjadi +0,27%.</p>'
            '<p class="redup">Status: gugur. IHSG tidak dibuka untuk uji ini.</p></div>'
            '<div class="kotak" id="miringpasar"><h3>Saham yang "ikut naik tapi tidak ikut jatuh": tidak berlanjut</h3><p><b>Saham seperti ini justru sedikit tertinggal sesudahnya.</b> Di 10 bursa luar, hasilnya 0,51% di bawah rata-rata semua saham dalam 60 hari berikutnya, dan hanya 2 bursa yang lebih baik.</p>'
            '<p>Jadi, sifat "tahan jatuh" setahun terakhir jangan dianggap jaminan untuk bulan-bulan berikutnya.</p>'
            '<p class="redup">Status: gugur. Data Indonesia tidak dibuka untuk uji ini.</p></div>')


def bagian_dividenmurah():
    """Imbal dividen tertinggi menurut sejarah saham itu sendiri (PROTOKOL_dividenmurah.txt, putaran 152); angka tetap"""
    return ('<div class="kotak" id="dividenmurah"><h3>Membeli saat dividennya "lebih murah dari biasanya": tidak membantu</h3><p><b>Imbal dividen yang lebih tinggi dari biasanya bukan tanda diskon.</b> Imbal dividen adalah dividen setahun dibagi harga. Yang diuji: beli saat imbalnya termasuk tertinggi dalam 5–10 tahun saham itu, dan dividennya tidak dipotong, lalu pegang setahun.</p>'
            '<p>Di 10 bursa luar, hasilnya 0,33% per tahun di bawah semua saham dividen yang rajin membayar. Hanya 42 dari 100 pembelian yang unggul.</p>'
            '<p>Dugaannya, harga saham itu turun karena ada alasannya. Alasan itu tidak diuji di sini.</p>'
            '<p class="redup">Status: gugur. Data Indonesia tidak dibuka untuk uji ini.</p></div>')


def bagian_rekorabadi():
    """Rekor harga sepanjang masa (PROTOKOL_rekorabadi.txt, putaran 153); angka tetap"""
    return ('<div class="kotak" id="rekorabadi"><h3>Menembus rekor harga sepanjang masa: tidak terbukti</h3><p><b>Rata-ratanya tampak untung, tetapi kebanyakan pembelian kalah dari pasar.</b> Yang diuji: saham menutup di harga tertinggi sepanjang datanya, sesudah sedikitnya setahun tanpa rekor.</p>'
            '<p>Di 10 bursa luar, hasil 60 hari berikutnya +2,03% di atas pasar, tetapi masih bisa terjadi karena kebetulan. Hanya 43 dari 100 pembelian yang unggul, dan hasil tengahnya −3,2%.</p>'
            '<p>Rekor sepanjang masa juga tidak terbukti lebih baik daripada tertinggi 3 tahun: bedanya +0,42% dalam 60 hari, setara kebetulan.</p>'
            '<p class="redup">Status: gugur. Data Indonesia tidak dibuka untuk uji ini.</p></div>')


def bagian_lamatertinggal():
    """Lama tertinggal, dengan dan tanpa penguatan (PROTOKOL_lamajatuhkuat.txt, putaran 154-155); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="lamatertinggal"><h3>Saham yang lama tertinggal: nyaris, tetapi belum lolos</h3><p><b>Saham yang paling lemah selama 4 tahun sebelum setahun terakhir sedikit lebih baik sesudahnya.</b> Arahnya sama di 17 dari 18 bursa luar, tetapi untungnya kecil dan belum memenuhi syarat.</p>'
            + tb(("Di atas rata-rata saham lain, 60 hari", "10 bursa pertama", "8 bursa baru"), (("Lama tertinggal", "+1,08%", "+0,75%"), ("Lama tertinggal dan setahun ini menguat", "+0,47%", "+0,92%"))) +
            '<p><b>Dua alasan untuk tidak memakainya:</b> ongkos jual beli di BEI sekitar 0,8–1,2% sudah menghabiskan untung itu. Selain itu, saham yang bangkrut tidak ada di daftar, jadi hasil aslinya kemungkinan lebih rendah.</p>'
            '<p class="redup">Status: pembanding. Data Indonesia tidak dibuka untuk uji ini.</p></div>')


def bagian_kebetulan():
    """peluang kebetulan + lama pembuktian dekat puncak (PROTOKOL_kebetulan.txt); angka tetap, batas gugur DIKUNCI 24 Des 2026"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="kebetulan"><h3>Apakah "dekat puncak" cuma kebetulan?</h3><p>Bila banyak aturan dicoba, selalu ada satu yang tampak hebat karena beruntung. Peluang keberuntungan murni menghasilkan pemenang sekuat ini, dari data Indonesia 2004–2026:</p>'
            + tb(("Dihitung terhadap", "Sebelum biaya", "Sesudah biaya"), (("26 aturan sejenis", "0,5%", "<b>6,1%</b>"), ("100 aturan bebas (perkiraan kasar)", "5%", "21%")))
            + '<p><b>Polanya sendiri kemungkinan nyata, tetapi untungnya sesudah biaya belum pasti.</b> Syaratnya di bawah 5% sesudah biaya dengan 26 aturan; hasilnya 6,1%, jadi belum lolos.</p>'
            '<h3>Berapa lama sampai catatan nyata membuktikannya?</h3><p>Lama sekali: <b>sekitar 3 sampai 7 tahun</b>, bila keunggulannya sebesar di uji. Dalam jangka pendek hasilnya sebagian besar keberuntungan. Bahkan ketika aturan ini bekerja, sejarahnya kalah dari rata-rata saham pada:</p>'
            + tb(("Sesudah", "Tampak kalah", "Batas gugur"), (("1 bulan", "36 dari 100", "belum dinilai"), ("3 bulan", "28", "−9,9%"), ("6 bulan", "23", "−11,8%"), ("12 bulan", "16", "−16,8%"), ("24 bulan", "11", "−15,4%")))
            + '<p><b>Batas gugur dikunci 24 Des 2026.</b> Bila hasil nyata kumulatif terhadap rata-rata saham likuid lebih buruk daripada batas itu, aturan dinyatakan gugur. Batasnya adalah 5% hasil terburuk dalam sejarah. Jadi hasil pertama di akhir Januari belum bisa membuktikan maupun menggugurkan apa pun.</p>'
            '<p class="redup">Dihitung sebelum biaya, sama seperti rapor nyatanya. Bukan saran.</p></div>')


def bagian_anomali():
    """apakah uji gagal karena masa anomali (PROTOKOL_anomali.txt); angka tetap"""
    def tb(ju, B): return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"
    return ('<div class="kotak" id="anomali"><h3>Bagaimana bila masa anomali diabaikan?</h3><p>Keunggulan 20% saham dengan skor teratas dibanding saham likuid lain, uji 2019–2026, sebelum biaya ±0,6%:</p>'
            + tb(("Belajar dan diuji pada", "5 hari", "20 hari", "60 hari"), (("Semua hari", "+0,1%", "+0,3%", "+0,8%"), ("Tanpa jendela MSCI, FTSE/S&amp;P, LQ45", "+0,1%", "+0,2%", "+1,2%"), ("<b>Tanpa pasar tegang</b>", "+0,5%", "+1,3%", "+3,1%"), ("Skor yang sama, saat pasar tegang", "0,0%", "+0,1%", "−1,2%")))
            + '<p><b>Ya, sebagian uji melemah karena masa anomali.</b> Penyebabnya terutama pasar tegang, bukan tanggal peninjauan indeks. Belajar tanpa masa tegang lebih baik daripada 96–100% percobaan yang membuang masa acak. Sesudah biaya hasilnya +0,7% (20 hari) dan +2,5% (60 hari), belum cukup kuat untuk disebut terbukti: <b>calon</b>. <a href="skor_baru.html#biasa">Keadaan pasar hari ini</a></p>'
            '<p><b>Sejak MSCI membekukan Indonesia (28 Januari 2026), pola naik berbalik.</b> Rata-rata 20 hari sesudahnya:</p>'
            + tb(("Pola", "Sebelum", "Sejak 28 Jan 2026"), (("Terkunci ARA", "+4,1%", "−11,3%"), ("Lonjakan volume besar", "+3,2%", "−9,6%"), ("Naik ≥ 15%", "−1,0%", "−10,2%"), ("ARB lanjutan", "−8,8%", "−13,9%")))
            + '<p>Pola turun tetap bekerja di kedua masa. Pada masa biasa pun, tidak ada pola harga tunggal yang layak dibeli sesudah biaya.</p>'
            '<p class="redup">Tegang = gejolak IHSG 20 hari termasuk 20% tertinggi dari 3 tahun sebelumnya, atau IHSG 15% di bawah puncak setahun. Pada 2026, 93% hari bursa tergolong tegang. Bukan saran.</p></div>')


def bagian_jauh():
    """risiko 1 tahun menurut gejolak + nasib IPO (PROTOKOL_jauh.txt); angka tetap, bukan hitungan harian"""
    isi = "".join(f'<tr><td class="ki">{a}</td><td data-l="Sempat turun 30%">{x}</td><td data-l="Sempat turun 50%">{y}</td><td data-l="Sempat naik 50%">{z}</td></tr>' for a, x, y, z in (("Paling tenang (gejolak harian ≤ 3,1%)", "33 / 48 / 20", "7 / 21 / 4", "13 / 11 / 14"), ("Sedang (3,7–4,3%)", "39 / 44 / 41", "12 / 25 / 11", "20 / 26 / 24"), ("Paling liar (≥ 5,3%)", "47 / 49 / 64", "23 / 24 / 32", "38 / 41 / 40")))
    ipo = "".join(f'<tr><td class="ki">{a}</td><td data-l="Kalah dari IHSG">{x}</td><td data-l="Nilai tengah">{y}</td><td data-l="Jatuh > 50%">{z}</td></tr>' for a, x, y, z in (("2003–2010 (72 saham)", "71", "−22%", "21"), ("2011–2019 (237 saham)", "56", "−9%", "10"), ("2020–2025 (270 saham)", "66", "−26%", "29")))
    return ('<div class="kotak" id="jauh"><h3>Lebih jauh ke depan: 1 tahun</h3><p><b>Seberapa sering saham likuid sempat turun atau naik sejauh ini dalam setahun?</b> Dari 100 kejadian, dibeli pada 2012–2017 / 2018–2021 / 2022–2025:</p>'
            f'<div class="gulir"><table class="at"><tr><th class="ki">Jenis saham</th><th>Sempat turun 30%</th><th>Sempat turun 50%</th><th>Sempat naik 50%</th></tr>{isi}</table></div>'
            '<p>Bahkan saham paling tenang bisa jatuh 30% bila pasar krisis: dari yang dibeli pada 2020, hanya 24 dari 100 yang bertahan selama 6 bulan.</p>'
            '<p><b>Membeli saham IPO di penutupan hari pertama, setahun kemudian</b> (dibanding IHSG):</p>'
            f'<div class="gulir"><table class="at"><tr><th class="ki">Tahun IPO</th><th>Kalah dari IHSG (dari 100)</th><th>Nilai tengah</th><th>Jatuh lebih dari 50%</th></tr>{ipo}</table></div>'
            '<p class="redup">Mirip lotere: sebagian besar kalah, segelintir melonjak sangat besar sehingga rata-ratanya tetap positif. Tidak ada pola 3–12 bulan yang lolos syarat; tabel ini hanya gambaran risiko. Saham yang sudah dihapus dari bursa tidak terhitung, jadi risiko sebenarnya lebih besar. Bukan saran.</p></div>')


def belum_tutup(cache, akhir):
    """True bila harga hari terakhir diambil sebelum 16.15 WIB hari itu juga (24 Des 2026: data lokal 09.20 pernah terbaca sebagai penutupan)"""
    from datetime import datetime, timedelta, timezone
    return datetime.fromtimestamp(os.path.getmtime(os.path.join(cache, "IHSG_15th.json")), timezone(timedelta(hours=7))).strftime("%Y-%m-%d %H:%M") < akhir + " 16:15"


def bagian_normal(cache):
    """syarat pasar kembali biasa, terukur (PROTOKOL_rupiah.txt); keadaan hidup + hasil uji tetap"""
    import pasar_tegang as PT
    c = [x["c"] for x in json.load(open(os.path.join(cache, "IHSG_15th.json"))) if x.get("c")]; tg, g, b, d = PT.rinci(c, len(c) - 1); perlu = max(c[-250:]) * .85; nanti = max(c[-150:]) * .85
    rb = lambda x: f"{x:,.0f}".replace(",", "."); pk = lambda x, n=1: f"{x:+.{n}f}".replace(".", ",").replace("-", "−"); tk = lambda x: f'<b>{"terpenuhi" if x else "belum"}</b>'
    B = [("Gejolak IHSG 20 hari di bawah batas", f"{pk(g).lstrip('+')}% (batas {pk(b).lstrip('+')}%)", tk(g < b)), ("IHSG kurang dari 15% di bawah puncak setahun", f"{rb(c[-1])}, perlu di atas {rb(perlu)}", tk(d > -15))]
    try:
        u = [x[1] for x in json.load(open(os.path.join(cache, "MAKRO_usd.json")))]; r = 100 * (u[-1] / u[-61] - 1); B.append(("Rupiah tidak melemah 60 hari", f"Rp{rb(u[-1])} per dolar, dolar {pk(r)}%", tk(r <= 0)))
    except Exception as x:
        print("Rupiah gagal:", x)
    try:
        s = [x for x in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "suku_bunga.csv"), encoding="utf-8")) if x["bank"] == "BI"]; a, z = float(s[-2]["suku_bunga"]), float(s[-1]["suku_bunga"])
        B.append(("Suku bunga BI turun", f"{z:.2f}% sejak {s[-1]['tanggal']}, sebelumnya {a:.2f}%".replace(".", ","), tk(z < a)))
    except Exception as x:
        print("Bunga gagal:", x)
    B.append(("Aturan BEI dan OJK ditegakkan nyata", "dinilai dari kejadian, tidak bisa dihitung dari harga", '<a href="aturan.html">pantau</a>'))
    return ('<div class="kotak" id="normal"><h3>Kapan pasar kembali biasa?</h3><div class="gulir"><table class="at"><tr><th class="ki">Syarat</th><th>Sekarang</th><th>Status</th></tr>'
            + "".join(f'<tr><td class="ki">{x}</td><td data-l="Sekarang">{y}</td><td data-l="Status">{w}</td></tr>' for x, y, w in B) + '</table></div>'
            + f'<p>Dua baris pertama adalah aturan alat ini; sisanya pandangan pengguna yang ikut dipantau. Batas IHSG ikut turun bila puncak lama lewat setahun: dalam ±100 hari bursa menjadi {rb(nanti)}, bila tidak ada puncak baru.</p>'
            '<p><b>Uji 2010–2026: rupiah bergerak bersama IHSG, bukan mendahuluinya.</b> Pada waktu yang sama hubungannya kuat (korelasi −0,5), tetapi rupiah bulan lalu hampir tidak meramal IHSG bulan berikutnya (0,0 dan −0,2). Dalam 16 masa tegang yang sudah selesai, dasar IHSG muncul lebih dulu daripada titik terlemah rupiah pada 14 kejadian.</p>'
            '<p><b>Bunga turun belum terbukti mempercepat.</b> Sesudah BI menurunkan bunga, 57% hari tegang kembali biasa dalam 60 hari; sesudah BI menaikkan bunga, 73%. Hanya 8 dan 6 kejadian terpisah, jadi ini belum bisa dipastikan.</p>'
            '<p><b>Memilih saham saat pasar tegang: belum ada cara yang terbukti.</b> Skor khusus masa tegang gagal, dan dari 15 ciri saham tidak ada yang konsisten sejak 2003.</p>'
            f'<p><b>Tanda awal pemulihan (pembanding, belum lolos):</b> IHSG di atas rata-rata 100 hari. Sekarang <b>{"ya" if c[-1] > sum(c[-100:]) / 100 else "belum"}</b>: {rb(c[-1])}, rata-ratanya {rb(sum(c[-100:]) / 100)}. Masuk lagi pada tanda ini mengalahkan tunai penuh di semua percobaan, tetapi hanya mengalahkan 80–96% bulan masuk acak. Bukan saran.</p></div>')


def bagian_kalender(cache):
    """pola 5 hari bursa terakhir Desember/Februari + lama memegang (IHSG 1990-2026, PROTOKOL_niche10.txt); rapor hidup sejak Des 2026"""
    b = [(x["t"], x["c"]) for x in json.load(open(os.path.join(cache, "IHSG_15th.json"))) if x.get("c")]; G = {}
    for i, (t, _) in enumerate(b):
        G.setdefault(t[:7], []).append(i)
    akhir = max(G)
    def rapor(bl, ar):
        o = [(m, b[v[-1]][1] / b[v[-6]][1] - 1) for m, v in sorted(G.items()) if m[5:] == bl and m >= "2026-12" and m < akhir and len(v) >= 12]
        return "; ".join(f'{m[:4]}: {pc(x)} {"tepat" if x * ar > 0 else "meleset"}' for m, x in o) or "belum ada"
    lama = "".join(f'<tr><td class="ki">{a}</td><td data-l="1990–2007">{x}</td><td data-l="2008–2026">{y}</td><td data-l="Terburuk">{z}</td></tr>' for a, x, y, z in (("1 bulan", 55, 57, "−33%"), ("6 bulan", 62, 65, "−50%"), ("1 tahun", 63, 69, "−55%"), ("3 tahun", 74, 84, "−51%"), ("5 tahun", 78, 95, "−42%"), ("10 tahun", 95, 99, "−30%")))
    return ('<div class="kotak" id="musim"><h3>Pola kalender IHSG sejak 1990</h3>'
            '<p><b class="pos">Lima hari bursa terakhir Desember: IHSG naik pada 33 dari 36 tahun (92%)</b>, bulan lain 52%. Nilai tengah hanya +1,5%. Per paruh: 89 / 94. '
            'Pada tahun pasar sedang turun ketepatannya lebih rendah: 8 dari 11 (73%). Yang meleset: 1998, 2000, 2020.</p>'
            '<p><b>Hanya berlaku untuk indeks.</b> Saham likuid satuan naik cuma pada 49 dari 100 (bulan lain 39), dan pada 2020–2022 hanya 16–36.</p>'
            '<p><b>Pembanding: lima hari bursa terakhir Februari.</b> IHSG turun pada 28 dari 36 tahun (78%), tetapi melemah: 14 dari 17, 6 dari 7, lalu 8 dari 12 sejak 2015. Ditemukan setelah melihat 12 bulan sekaligus, jadi bisa kebetulan. Diturunkan dari calon karena tidak lolos di luar negeri.</p>'
            f'<p><b>Rapor sejak dikunci.</b> Desember: {rapor("12", 1)}. Februari: {rapor("02", -1)}.</p>'
            '<h3 id="kalenderluar">Diuji di 35 bursa dan indeks luar negeri</h3><p><b>Pola akhir Desember didukung luar negeri:</b> pasar naik pada 73% tahun di 6 bursa tanpa short, 81% di 11 bursa lain, dan 72% di 18 indeks lain. Pada bulan lain 53–57%. <b>Karena itu harapan wajarnya sekitar 72–81%, bukan 92%.</b> Kelebihannya sekitar 0,9% dalam lima hari, hampir sama dengan biaya beli dan jual.</p>'
            '<div class="gulir"><table class="at"><tr><th class="ki">Pola kalender lain</th><th>Luar negeri</th><th>IHSG 1990–2026</th><th>Status</th></tr>'
            + "".join(f'<tr><td class="ki">{a}</td><td data-l="Luar negeri">{x}</td><td data-l="IHSG 1990–2026">{y}</td><td data-l="Status">{z}</td></tr>' for a, x, y, z in (("Hari terakhir dan 3 hari pertama tiap bulan", "+0,13% per hari", "+0,09% per hari; sejak 2019 +0,01%", "pembanding"), ("November–April dibanding Mei–Oktober", "+5,4%", "+8,8%; sejak 2019 −2,4%", "calon lemah"), ("Akhir Februari", "−0,2%", "lihat di atas", "pembanding"), ("Ramadan (5 bursa)", "−0,5%", "tidak dibuka", "gugur")))
            + '</table></div><p class="redup">Kedua pola pertama pernah kuat di IHSG, tetapi hilang atau terbalik sejak 2019. Jangan dijadikan tanda masuk.</p>'
            '<h3>Peluang untung menurut lama memegang IHSG</h3><p>Dibeli di awal bulan mana pun, tanpa menghitung dividen, inflasi, dan biaya:</p>'
            f'<div class="gulir"><table class="at"><tr><th class="ki">Lama</th><th>1990–2007 (%)</th><th>2008–2026 (%)</th><th>Hasil terburuk</th></tr>{lama}</table></div>'
            '<p class="redup">Jangka 5–10 tahun saling tumpang tindih, jadi sebenarnya hanya sedikit masa yang terpisah. Berlaku untuk indeks, bukan saham satuan: saham bisa jatuh dan tidak pernah kembali. Bukan saran.</p></div>')


def halaman(cache, BG=None):
    import ringkasan as RK, lonjakan as LJ
    akhir, aw, Q = pindai(cache); Q["gerak"] = {"kini": [], "lalu": [(t, k, v[0] and v[1]) for t, k, v in BG[2] if v[0] is not None and v[1] is not None] if BG else []}
    for n, cl in (("lonjakan", False), ("calon", True)):
        _, a, b = LJ.hitung(cache, calon=cl); Q[n] = {"kini": [(x["k"], x["naik"]) for x in a], "lalu": [(x["t"], x["k"], x["lo10"] <= -.02) for x in b if x["usai"]]}
    skor = lambda L: f'<b>{100 * sum(x[2] for x in L) / len(L):.0f}%</b> <span class="redup">dari {len(L)}</span>' if L else '<span class="redup">belum ada</span>'
    def buta(k):
        s, x = BUTA.get(k, (None, "belum diuji")); return f'<br><span style="color:{"#3fb950" if s else "#8b949e" if s is None else "#f85149"};font-size:12px"><b>{"Ujian buta lulus" if s else "Ujian buta" if s is None else "Ujian buta gagal"}:</b> {x}</span>'
    W = {"terbukti": "#3fb950", "calon": "#d29922", "pembanding": "#8b949e"}
    o = ["""<style>.at td,.at th{padding:6px 8px;border-bottom:1px solid #30363d;text-align:right;font-size:13px;vertical-align:top}.at .ki{text-align:left}.at{border-collapse:collapse;width:100%}.gulir{overflow-x:auto}.pos{color:#3fb950}.neg{color:#f85149}.redup{color:#8b949e}
.kotak{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:14px 16px;margin:14px 0}.kotak h3{margin:0 0 6px;font-size:18px}.cip2{display:inline-block;border:1px solid #30363d;border-radius:12px;padding:2px 9px;margin:2px;font-size:13px}
@media(max-width:640px){.at tr:first-child{display:none}.at tr{display:block;padding:8px 0;border-bottom:1px solid #30363d}.at td{display:block;border:0;padding:2px 0;text-align:left}.at td[data-l]::before{content:attr(data-l) ": ";color:#8b949e;font-size:12px}}</style>
<nav><a href="index.html">&#8962; beranda</a> · <a href="yang_bertahan.html">ringkasan pola yang bertahan</a> · <a href="aturan.html">daftar aturan</a> · <a href="pagi.html">ramalan pagi</a></nav>
<h2 style="font-size:24px;margin:8px 0">Rapor semua pola dan efek aturan pemerintah</h2>""",
         f'<p class="redup">{"<b class=neg>Harga SEMENTARA, bursa masih berjalan saat data diambil:</b>" if belum_tutup(cache, akhir) else "Harga penutupan"} {akhir}. Semua definisi dikunci {MULAI}. Pola yang belum terbukti tetap disimpan sebagai pembanding, karena bisa cocok lagi pada keadaan tertentu; pola itu tidak dipakai sebagai saran.</p>',
         '<div class="kotak"><h3>Rapor pola</h3><div class="gulir"><table class="at"><tr><th class="ki">Pola</th><th class="ki">Yang diramal</th><th>Tepat di uji (%)</th><th>Hari biasa (%)</th><th>60 hari terakhir</th><th>Sejak dikunci</th></tr>']
    for k, nm, arti, uji, biasa, status, arah in POLA:
        L = Q[k]["lalu"]; B = [x for x in L if x[0] >= MULAI]; A = [x for x in L if aw <= x[0] < MULAI] if k != "luas" else [x for x in L if x[0] < MULAI]
        kini = sorted(Q[k]["kini"], key=lambda x: (abs(x[1]) if k == "tenang" else -abs(x[1]))); cip = "".join(f'<span class="cip2">{e(x[0]) if x[0] == "IHSG" else tautan(x[0])} {pc(x[1], 0)}</span>' for x in kini[:12]) + (f' <span class="redup">+{len(kini) - 12} lagi</span>' if len(kini) > 12 else "")
        o.append(f'<tr><td class="ki"><b class="{dict(naik="pos", turun="neg").get(arah, "")}">{e(nm)}</b><br><span style="color:{W[status]};font-size:12px">{status}</span>' + (f'<div>Hari ini: {cip}</div>' if kini else "") + f'</td><td class="ki">{arti}</td><td data-l="Uji">{uji}{buta(k)}</td><td data-l="Biasa">{biasa}</td><td data-l="60 hari">{skor(A)}</td><td data-l="Sejak dikunci">{skor(B)}</td></tr>')
    o.append('</table></div><p><b>Apa itu ujian buta?</b> Semua pola dicari di data 2011–2026. Ujian buta menerapkan aturan yang sama persis pada harga sebelum 2011 (340 saham, 92 ribu hari-saham) yang belum pernah dilihat sebelumnya. Lulus = 80 atau lebih dan minimal 10 poin di atas biasa. Saham yang sudah dihapus dari bursa tidak ada di data itu.</p><p class="redup">Tiga angka = 2015–2019 / 2020–2022 / 2023–2026. Pola 20 atau 60 hari baru dinilai sesudah genap waktunya. Ramalan dari pasar AS punya rapor sendiri di <a href="pagi.html">ramalan pagi</a>. Saham papan pemantauan khusus tidak ikut di pola batas atas/bawah.</p><p><b>Cek antrean untuk ARA dan ARB.</b> Pola ini kuat bila antrean lawannya kosong: tidak ada penjual (ARA) atau tidak ada pembeli (ARB). Data Yahoo tidak memuat antrean, jadi rapor 60 hari di atas lebih rendah. Dicocokkan dengan data BEI 15 Agustus–21 Desember 2026: ARB dengan antrean beli kosong 95%, yang masih ada pembeli 75%; ARA dengan antrean jual kosong 95%.</p></div>')
    try:
        ti, ci, bi = BGR.batas_ihsg(cache); an = lambda v: f"{v:,.0f}".replace(",", ".")
        o.append(f'<div class="kotak" id="ihsg"><h3>Batas gerak IHSG</h3><p>Dari penutupan {an(ci)} ({ti}):<br><b>Hari bursa berikutnya:</b> 95 dari 100 kali tidak melewati <b class="pos">{an(bi[1][0])}</b> ({pc(bi[1][0] / ci - 1)}), dan 95 dari 100 kali tidak lebih rendah dari <b class="neg">{an(bi[1][1])}</b> ({pc(bi[1][1] / ci - 1)}).<br>'
                 f'<b>5 hari bursa ke depan:</b> tidak melewati {an(bi[5][0])} ({pc(bi[5][0] / ci - 1)}), tidak lebih rendah dari {an(bi[5][1])} ({pc(bi[5][1] / ci - 1)}).</p>'
                 '<p class="redup">Bukan ramalan arah. Di uji 2016–2019 / 2020–2022 / 2023–2026 batas atas tepat 95 / 96 / 96 dan batas bawah 95 / 95 / 95 dari 100 untuk besok; 5 hari 95 / 96 / 95 dan 96 / 94 / 93. Pada tahun pasar jatuh batas bawah 5 hari lebih sering tertembus (88 pada 2020, 89 pada 2026).</p></div>')
    except Exception as ex:
        print("Batas IHSG gagal:", ex)
    try:
        o.append(bagian_kalender(cache)); o.append(bagian_normal(cache)); o.append(bagian_nyata()); o.append(bagian_kokoh()); o.append(bagian_bedah()); o.append(bagian_negara2()); o.append(bagian_wajar()); o.append(bagian_sederhana()); o.append(bagian_kapasitas()); o.append(bagian_tahun1()); o.append(bagian_jeda()); o.append(bagian_pasar6()); o.append(bagian_isipasar()); o.append(bagian_luar()); o.append(bagian_puncak3()); o.append(bagian_keluar3()); o.append(bagian_beda3()); o.append(bagian_wajar3()); o.append(bagian_sabar()); o.append(bagian_buka()); o.append(bagian_dividen()); o.append(bagian_dividen_ubah()); o.append(bagian_pilih250()); o.append(bagian_redam250()); o.append(bagian_teman()); o.append(bagian_jatuh()); o.append(bagian_nyangkut()); o.append(bagian_untung50()); o.append(bagian_kebiasaan()); o.append(bagian_porsi()); o.append(bagian_pasangan()); o.append(bagian_pulihpasar()); o.append(bagian_tertinggal()); o.append(bagian_utuh()); o.append(bagian_lama2000()); o.append(bagian_fraksi()); o.append(bagian_sepi()); o.append(bagian_arah()); o.append(bagian_jam()); o.append(bagian_dibuka()); o.append(bagian_jualbuka()); o.append(bagian_terbang()); o.append(bagian_sahambaru()); o.append(bagian_nasib()); o.append(bagian_ciri3()); o.append(bagian_bukalagi()); o.append(bagian_berlipat()); o.append(bagian_akumulasi()); o.append(bagian_kering()); o.append(bagian_support()); o.append(bagian_merah()); o.append(bagian_pemimpin()); o.append(bagian_siklus()); o.append(bagian_goprivate()); o.append(bagian_bintang()); o.append(bagian_masukbaik()); o.append(bagian_portobaik()); o.append(bagian_bangkit()); o.append(bagian_harijatuh()); o.append(bagian_pendek()); o.append(bagian_tenderwajib()); o.append(bagian_buyback()); o.append(bagian_mesin()); o.append(bagian_hari()); o.append(bagian_musimdividen()); o.append(bagian_sempitpuncak()); o.append(bagian_jebakan()); o.append(bagian_sebelumtembus()); o.append(bagian_perdana()); o.append(bagian_pilihipo()); o.append(bagian_selisih()); o.append(bagian_sahammuda()); o.append(bagian_januari()); o.append(bagian_dasarpuncak()); o.append(bagian_gelombang()); o.append(bagian_lantai50()); o.append(bagian_terlambat()); o.append(bagian_mereda()); o.append(bagian_seimbang()); o.append(bagian_poles()); o.append(bagian_istirahat()); o.append(bagian_menyusul()); o.append(bagian_teratur()); o.append(bagian_ujigaris()); o.append(bagian_pembelikuat()); o.append(bagian_papankhusus()); o.append(bagian_cangkir()); o.append(bagian_naikkelas()); o.append(bagian_puncakteman()); o.append(bagian_peganglama()); o.append(bagian_struktur()); o.append(bagian_naiksendiri()); o.append(bagian_pencari()); o.append(bagian_pencaribei()); o.append(bagian_pencaripasar()); o.append(bagian_pengikut()); o.append(bagian_pencaritahun()); o.append(bagian_buangburuk()); o.append(bagian_duamesin()); o.append(bagian_ulangtertinggal()); o.append(bagian_pencarisepuluh()); o.append(bagian_ikuttren()); o.append(bagian_modalkecil()); o.append(bagian_satulot()); o.append(bagian_pantulsaham()); o.append(bagian_sebabcmry()); o.append(bagian_bolakbalik()); o.append(bagian_duaide()); o.append(bagian_dividenmurah()); o.append(bagian_rekorabadi()); o.append(bagian_lamatertinggal()); o.append(bagian_kebetulan()); o.append(bagian_penilai()); o.append(bagian_modal()); o.append(bagian_pilih5()); o.append(bagian_cicil()); o.append(bagian_negara()); o.append(bagian_hemat()); o.append(bagian_keluar5()); o.append(bagian_portofolio()); o.append(bagian_jumlah()); o.append(bagian_terbawah()); o.append(bagian_anomali()); o.append(bagian_gabungan()); o.append(bagian_untung()); o.append(bagian_jauh())
    except Exception as ex:
        print("Pola kalender gagal:", ex)
    o.append('<div class="kotak"><h3>Calon yang bisa Anda cek sendiri di POST</h3><p><b class="neg">Tutup 6% atau lebih di atas harga rata-rata hari itu, volume ≥ 3 kali, dan bukan ARA.</b> Besoknya sempat 2% lebih rendah pada 77 / 85 / 87 dari 100 (saham yang sama bergejolaknya: 52 / 52 / 57; 586 kejadian resmi BEI). '
             'Harga rata-rata = nilai transaksi dibagi volume. Yahoo tidak punya nilai transaksi, jadi pola ini tidak bisa dirapor otomatis.</p></div>')
    o.append('<div class="kotak"><h3>Tampak akurat, tetapi gugur</h3><div class="gulir"><table class="at"><tr><th class="ki">Pola</th><th>Tepat (%)</th><th class="ki">Mengapa gugur</th></tr>' + "".join(f'<tr><td class="ki">{a}</td><td data-l="Tepat">{b}</td><td class="ki">{c}</td></tr>' for a, b, c in MATI) + '</table></div></div>')
    R = efek(cache); ang = lambda x: '<td class="redup">–</td>' if x is None else f'<td class="{"pos" if x > 0 else "neg"}">{pc(x)}</td>'
    o.append(bagian_rights(cache, ang, akhir))
    o.append(bagian_ipo(cache, ang))
    def ringkas(L):
        s = []
        for j, n in ((0, "hari itu"), (1, "5 hari berikutnya"), (3, "60 hari berikutnya")):
            q = [w[j] for _, w in L if w[j] is not None]
            if q:
                s.append(f'{n} {pc(st.median(q))} ({sum(x < 0 for x in q)} dari {len(q)} turun)')
        return "; ".join(s)
    P = [x for x in R if x[0]["jenis"] != "pejabat" and x[0]["saham"] != "IHSG"]; G = [x for x in R if x[0]["jenis"] == "pejabat" and x[0]["arah"] == "pos"]
    o.append('<div class="kotak" id="aturan"><h3>Efek aturan pemerintah dan pejabat</h3><p>Angka = gerak saham yang terkena dikurangi IHSG, nilai tengah.</p>'
             f'<p><b>Aturan yang merugikan:</b> {ringkas([x for x in P if x[0]["arah"] == "neg"])}.<br><b>Aturan yang menguntungkan:</b> {ringkas([x for x in P if x[0]["arah"] == "pos"])}.<br><b>Pemilik atau keluarganya mendapat jabatan:</b> {ringkas(G)}.</p>'
             '<p class="redup">Kejadian masih sedikit, jadi ini catatan sejarah, bukan aturan. Hubungan pejabat dengan emiten diambil dari berita umum dan bukan tuduhan. Berita cenderung hanya menyebut saham yang sudah naik, jadi gerak "hari itu" terlihat lebih besar daripada sebenarnya.</p>'
             '<details><summary>Semua kejadian</summary><div class="gulir"><table class="at"><tr><th class="ki">Tanggal</th><th class="ki">Peristiwa</th><th>Hari itu</th><th>+5 hari</th><th>+20 hari</th><th>+60 hari</th></tr>')
    for r, w in sorted(R, key=lambda x: x[0]["tanggal"], reverse=True):
        s = f'<a href="{e(r["sumber"])}">berita</a>' if r["sumber"].startswith("http") else "tanggal perlu dicek"
        o.append(f'<tr><td class="ki">{r["tanggal"]}</td><td class="ki">{e(r["peristiwa"])}<br><span class="redup" style="font-size:12px">{e(r["saham"])} · {s}</span></td>' + "".join(ang(x) for x in w) + '</tr>')
    o.append('</table></div></details></div><div class="kotak" id="kalender"><h3>Aturan yang akan datang</h3><div class="gulir"><table class="at"><tr><th class="ki">Mulai</th><th class="ki">Perihal</th><th class="ki">Yang terkena</th></tr>')
    for r in csv.DictReader(open(os.path.join(F, "kalender_aturan.csv"), encoding="utf-8")):
        if r["tanggal"] >= akhir:
            o.append(f'<tr><td class="ki">{r["tanggal"] if r["status"] in ("berlaku", "jadwal") else "belum final"}</td><td class="ki">{e(r["perihal"]).replace("12.5%", "12,5%")} <a href="{e(r["sumber"])}">berita</a></td><td class="ki">{e(r["terdampak"])}</td></tr>')
    o.append('</table></div><p class="redup">Dari berita, belum dicocokkan ke dokumen resmi. Alat belajar, bukan nasihat investasi; program ini bukan penasihat berlisensi.</p></div>')
    with open(os.path.join(H, "pembanding.html"), "w", encoding="utf-8") as f:
        f.write(RK.halaman("Rapor semua pola", "".join(o)))
    return {k: (len(v["kini"]), len(v["lalu"]), round(100 * sum(x[2] for x in v["lalu"]) / len(v["lalu"])) if v["lalu"] else None) for k, v in Q.items()}


if __name__ == "__main__":
    from aturan_hari_ini import cache_terbaru
    ch = cache_terbaru()
    try:
        BG = BGR.hitung(ch)
    except Exception as ex:
        print("Batas gerak gagal:", ex); BG = None
    print("Pembanding:", halaman(ch, BG), "kartu batas", kartu(ch, BG))
    try:
        import yang_bertahan; yang_bertahan.main(ch)
    except Exception as ex:
        print("Pola yang bertahan gagal:", ex)

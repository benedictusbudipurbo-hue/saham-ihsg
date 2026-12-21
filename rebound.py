"""
POTENSI REBOUND TEKNIKAL jangka pendek (pengguna 20 Des 2026): saham yang jatuh terlalu dalam terlalu cepat
(jenuh jual) sering memantul sedikit dalam hari-minggu. Diuji mundur 15 tahun sebelum ditampilkan.

Ukuran jenuh (semua dalam satuan gejolak harian saham itu sendiri, sig = simpangan baku return 60 hari):
  - ma20z = (harga / MA20 - 1) / sig        : seberapa jauh di bawah rata-rata 20 hari
  - z5    = return 5 hari / (sig x akar 5)   : seberapa tajam jatuhnya seminggu terakhir
  - RSI 2 hari (ditampilkan saja), kapitulasi = hari turun > 2 sig dengan volume > 3x median 20 hari
Status:
  - "kuat"  : ma20z < -2,5 DAN z5 < -2   (jenuh jual kuat)
  - "jenuh" : ma20z < -2   ATAU z5 < -2  (jenuh jual)
  - "beli"  : RSI 2 hari > 95 (jenuh beli jangka pendek; sisi sebaliknya, ditampilkan sebagai catatan)
v2 (20 Des, pengguna: perbaiki bila menambah ketepatan): SKOR PENDUKUNG 0-3 untuk jenuh kuat =
  likuid (median transaksi >= Rp10 M) + pasar ikut panik (IHSG z5 < -1,5) + masih di atas MA200.
  Angka 2011-2018 -> 2019-2026 (10 hari vs saham biasa). KOREKSI 21 Des: syarat skor dipilih sambil melihat
  hasil KEDUA periode, jadi 2019-2026 BUKAN bukti terpisah; bukti bersih = rapor nyata harian:
    skor >= 2: +1,16% (menang 58%) -> +0,93% (54%), positif 11 dari 14 tahun; 5 hari +0,53% -> +0,52%
    skor 0   : -0,46% -> +0,20%;  v1 "kuat + di atas MA200": +0,74% -> +0,93% (sinyal hampir separuh)
  Gagal (tidak dipakai): kapitulasi volume, posisi tutup harian (clv), menunggu konfirmasi 1 hari naik (rugi:
  pantulan terlewat); untuk jenuh biasa tidak ada saringan yang bertahan di data uji.
  Rentang hasil v2 = kuantil z (return / (sig x akar h)) kelompok x gejolak saham itu (v1 memakai kuantil mentah
  gabungan: simulasi 3 bulan hanya 38% masuk rentang tengah dan 22-25% di bawah batas 10% terburuk).

Uji mundur: tiap hari bursa, saham dengan transaksi median 60 hari >= Rp1 M; satu kejadian per saham per status lalu jeda
10 hari bursa; masuk di harga BUKA hari berikutnya, hasil 5/10/20 hari bursa dibanding median semua saham
(definisi sama) pada tanggal yang sama. Saham = yang punya kartu hari ini (bias selamat: saham delisting tidak ikut).
Biaya beli+jual ±0,4% memakan sebagian besar keunggulan.
Keluaran: kotak <!--REBOUND--> di kartu, halaman hasil/rebound.html, data jelajah rb/rz/rs, rapor nyata harian
(rebound_riwayat.csv, masuk repo lewat workflow).
Alat belajar, bukan nasihat investasi.
"""
import bisect
import csv
import glob
import json
import math
import os
import statistics
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import ringkasan as RK
import saham_ihsg as S
import uji_backtest as U

FOLDER = os.path.dirname(os.path.abspath(__file__))
HASIL = os.path.join(FOLDER, "hasil")
HS = (5, 10, 20)
JEDA = 10
MIN_NILAI = 1e9
LIKUID = 10e9
PANIK_IHSG = -1.5
VERSI = "v2"             # naikkan bila aturan berubah (rapor nyata dipisah per versi)
BIAYA = 0.004            # perkiraan biaya beli + jual (fee broker + pajak jual), tanpa selisih harga
STATUS = {"kuat": "Jenuh jual kuat", "jenuh": "Jenuh jual", "beli": "Jenuh beli jangka pendek"}
GRUP = [("kuat_lolos", "Jenuh jual kuat · skor pendukung 2-3"), ("kuat_lemah", "Jenuh jual kuat · skor pendukung 0-1"),
        ("jenuh", "Jenuh jual (satu ukuran saja)"), ("beli_atas", "Jenuh beli jangka pendek · di atas MA200"),
        ("beli_bawah", "Jenuh beli jangka pendek · di bawah MA200")]
NAMA_GRUP = dict(GRUP)
# kelompok v1 (fase MA200) tetap bisa dibaca di rapor nyata lama
NAMA_GRUP.update({"atas": "di atas MA200", "ringan": "di bawah MA200 sampai -20%", "dalam": "di bawah MA200 lebih dari -20%",
                  "bawah": "di bawah MA200"})


def status(x):
    if x["ma20"] < -2.5 and x["z5"] < -2:
        return "kuat"
    if x["ma20"] < -2 or x["z5"] < -2:
        return "jenuh"
    if x["r2"] is not None and x["r2"] > 95:
        return "beli"
    return None


def pendukung(x):
    """Tiga syarat pendukung (v2). x["panik"] diisi tandai_pasar()."""
    return {"likuid": x["med"] >= LIKUID, "panik": bool(x.get("panik")), "atas": x["ma200"] > 0}


def skor(x):
    return sum(pendukung(x).values())


def kelompok(x):
    st = status(x)
    if st == "kuat":
        return "kuat_lolos" if skor(x) >= 2 else "kuat_lemah"
    if st == "beli":
        return "beli_atas" if x["ma200"] > 0 else "beli_bawah"
    return st


def fitur(b):
    """Fitur harian (rolling, O(n)). Hanya hari i >= 260 dengan data lengkap."""
    n = len(b)
    c = [x["c"] for x in b]
    r2 = S.rsi(c, 2)
    lr = [0.0] + [math.log(c[i] / c[i - 1]) if c[i] and c[i - 1] else 0.0 for i in range(1, n)]
    out = [None] * n
    s1 = s2 = 0.0
    m20 = m200 = 0.0
    nilai, vol = [], []           # jendela terurut
    for i in range(n):
        s1 += lr[i]; s2 += lr[i] ** 2
        m20 += c[i]; m200 += c[i]
        bisect.insort(nilai, c[i] * b[i]["v"]); bisect.insort(vol, b[i]["v"])
        if i >= 60:
            s1 -= lr[i - 60]; s2 -= lr[i - 60] ** 2
            nilai.pop(bisect.bisect_left(nilai, c[i - 60] * b[i - 60]["v"]))
        if i >= 20:
            m20 -= c[i - 20]
            vol.pop(bisect.bisect_left(vol, b[i - 20]["v"]))
        if i >= 200:
            m200 -= c[i - 200]
        if i < 260 or not c[i] or not c[i - 1] or not c[i - 5]:
            continue
        sig = math.sqrt(max(s2 / 60 - (s1 / 60) ** 2, 0)) or 1e-9
        v20 = vol[len(vol) // 2] or 1
        out[i] = {"t": b[i]["t"], "c": c[i], "r1": lr[i], "r2": r2[i], "sig": sig, "ma20v": m20 / 20,
                  "ma20": (c[i] / (m20 / 20) - 1) / sig, "z5": math.log(c[i] / c[i - 5]) / (sig * math.sqrt(5)),
                  "z1": lr[i] / sig, "vk": b[i]["v"] / v20, "ma200": c[i] / (m200 / 200) - 1,
                  "med": nilai[len(nilai) // 2], "v": b[i]["v"]}
        fw = {}
        for h in HS:
            if i + h < n and b[i + 1]["o"]:
                fw[h] = c[i + h] / b[i + 1]["o"] - 1
        out[i]["fw"] = fw
    return out


def ihsg_panik(cache):
    """{tanggal: z5 IHSG}. Data IHSG tanpa volume -> volume/open diisi tiruan (tidak dipakai)."""
    with open(os.path.join(cache, "IHSG_15th.json"), encoding="utf-8") as f:
        b = json.load(f)
    for r in b:
        r["t"] = date.fromisoformat(r["t"])
        r["v"] = r.get("v") or 1
        r["o"] = r.get("o") or r["c"]
    return {x["t"]: x["z5"] for x in fitur(b) if x}


def tandai_pasar(data, z5_ihsg):
    for xs in data.values():
        for x in xs:
            z = z5_ihsg.get(x["t"])
            x["panik"] = z is not None and z < PANIK_IHSG


def layak(x):
    return x and x["med"] >= MIN_NILAI and x["v"] > 0 and abs(x["r1"]) < 0.35


def siap(arg):
    cache, k = arg
    try:
        return k, fitur(U.muat(cache, k))
    except Exception:
        return k, None


def kuantil(xs, q):
    return xs[min(len(xs) - 1, int(q * len(xs)))]


def uji(data):
    per_t = {}
    for xs in data.values():
        for x in xs:
            if layak(x):
                for h, v in x["fw"].items():
                    per_t.setdefault((x["t"], h), []).append(v)
    med = {key: statistics.median(v) for key, v in per_t.items()}
    ev = {}
    for xs in data.values():
        last = {}                   # jeda per status: jenuh yang mendalam menjadi "kuat" tetap dihitung
        for i, x in enumerate(xs):
            if not layak(x):
                continue
            st = status(x)
            if st is None or i - last.get(st, -99) < JEDA:
                continue
            last[st] = i
            g = kelompok(x)
            for h, v in x["fw"].items():
                if (x["t"], h) in med:
                    ev.setdefault((g, h), []).append((x["t"].year, v - med[(x["t"], h)], v / (x["sig"] * math.sqrt(h))))
    hasil = {}
    for (g, h), xs in ev.items():
        if len(xs) < 30:
            continue
        lebih = [e for _, e, _ in xs]
        z = sorted(r for _, _, r in xs)
        awal = [e for y, e, _ in xs if y < 2019]
        akhir = [e for y, e, _ in xs if y >= 2019]
        hasil[(g, h)] = {"n": len(xs), "lebih": statistics.median(lebih), "rata": statistics.mean(lebih),
                         "menang": sum(1 for e in lebih if e > 0) / len(xs),
                         "z10": kuantil(z, 0.10), "z25": kuantil(z, 0.25), "z50": kuantil(z, 0.50), "z75": kuantil(z, 0.75),
                         "awal": statistics.median(awal) if len(awal) >= 20 else None,
                         "akhir": statistics.median(akhir) if len(akhir) >= 20 else None}
    return hasil, med


def vonis(x):
    """Label jujur dari hasil 10 hari bursa."""
    if not x:
        return "data kurang", "#8b949e"
    stabil = (x["awal"] is None or x["awal"] > 0) and (x["akhir"] is None or x["akhir"] > 0)
    if x["lebih"] >= 0.005 and x["menang"] >= 0.53 and stabil:
        return "lolos uji lampau (efek kecil)", "#3fb950"
    if x["lebih"] > 0.001 and stabil:
        return "tipis (habis dimakan biaya)", "#d29922"
    if x["lebih"] < -0.001:
        return "cenderung tertinggal", "#f85149"
    return "tidak terbukti", "#f85149"


def pc(v):
    return RK.pct(100 * v)


def baris_uji(hasil, g, judul):
    sel = ""
    for h in HS:
        x = hasil.get((g, h))
        sel += (f"<td><b>{pc(x['lebih'])}</b><div class='kecil2'>menang {100 * x['menang']:.0f}%</div></td>" if x else "<td>–</td>")
    x10 = hasil.get((g, 10))
    vn, w = vonis(x10)
    stab = (f"{pc(x10['awal']) if x10['awal'] is not None else '–'} / {pc(x10['akhir']) if x10['akhir'] is not None else '–'}"
            if x10 else "–")
    return (f"<tr><td class='kiri'>{judul}</td><td>{x10['n'] if x10 else 0}</td>{sel}<td>{stab}</td>"
            f"<td style='color:{w}'><b>{vn}</b></td></tr>")


KEPALA = ("<tr><th class='kiri'>Kelompok</th><th>Kejadian</th><th>5 hari</th><th>10 hari</th><th>20 hari</th>"
          "<th>10 hari: 2011-18 / 2019-26</th><th>Vonis (10 hari)</th></tr>")


def tabel_uji(hasil):
    r = "".join(baris_uji(hasil, g, nama) for g, nama in GRUP)
    return f"<div class='gulir'><table class='kpi'>{KEPALA}{r}</table></div>"


def teks_pendukung(x):
    p = pendukung(x)
    tanda = lambda b: "<span class='pos'>✓</span>" if b else "<span class='neg'>✗</span>"
    return (f"{tanda(p['likuid'])} likuid (transaksi biasa ≥ Rp10 M/hari) · {tanda(p['panik'])} pasar ikut jual panik "
            f"(IHSG jatuh tajam 5 hari) · {tanda(p['atas'])} masih di atas MA200")


def kotak(k, x, hasil, catatan=None):
    st = status(x)
    g = kelompok(x)
    meter = (f"RSI 2 hari <b>{x['r2']:.0f}</b> · harga {x['ma20']:+.1f}σ dari MA20 · gerak 5 hari {x['z5']:+.1f}σ · "
             f"{'di atas' if x['ma200'] > 0 else 'di bawah'} MA200 ({pc(x['ma200'])})").replace(".", ",")
    kap = x["z1"] < -2 and x["vk"] > 3
    if st in ("kuat", "jenuh"):
        h = hasil.get((g, 10))
        vn, w = vonis(h)
        isi = f"<p><b style='color:{w}'>{NAMA_GRUP[g]}</b>. Vonis uji untuk kelompok ini: <b style='color:{w}'>{vn}</b>.</p>"
        if st == "kuat":
            isi += f"<p class='redup'>Skor pendukung {skor(x)}/3: {teks_pendukung(x)}.</p>"
        if h:
            s = x["sig"] * math.sqrt(10)
            r10, r25, r75 = (h[f"z{q}"] * s for q in (10, 25, 75))
            isi += (f"<ul class='akar'><li>Dari <b>{h['n']}</b> kejadian serupa sejak 2011, 10 hari bursa kemudian (masuk di harga buka besoknya) "
                    f"median <b>{pc(h['lebih'])}</b> dibanding saham biasa, menang {100 * h['menang']:.0f}%.</li>"
                    f"<li>Hasil biasa untuk saham segejolak ini (tengah 50%): {pc(r25)} s/d {pc(r75)}, kira-kira "
                    f"Rp{RK.ribu(x['c'] * (1 + r25))}–Rp{RK.ribu(x['c'] * (1 + r75))}. 1 dari 10 kejadian justru turun {pc(r10)} atau lebih.</li>"
                    + (f"<li>Biaya beli + jual ±{f'{100 * BIAYA:.1f}'.replace('.', ',')}% sudah memakan sebagian besar keunggulan ini.</li>"
                       if h["lebih"] > 0 else "<li>Kelompok ini malah tertinggal dari saham biasa: tidak ada alasan rebound di sini.</li>")
                    + "</ul>")
        if x["ma200"] <= -0.2:
            isi += ("<p class='redup'>Harga sudah jauh di bawah MA200: yang jatuh dalam tren turun sering terus jatuh "
                    "(momentum, lihat kotak Suasana).</p>")
    else:
        batas = x["ma20v"] * (1 - 2 * x["sig"])
        isi = (f"<p>Tidak sedang jenuh jual. Masuk wilayah jenuh jual bila harga ditutup sekitar ≤ <b>Rp{RK.ribu(batas)}</b> "
               f"(2σ di bawah MA20; batas bergeser tiap hari) atau jatuh tajam lebih dari 2σ dalam 5 hari.</p>")
        if st == "beli":
            hb = hasil.get((g, 5))
            isi += (f"<p><b style='color:#d29922'>Jenuh beli jangka pendek</b> (RSI 2 hari &gt; 95)."
                    + (f" Di uji, 5 hari kemudian median {pc(hb['lebih'])} dibanding saham biasa (menang {100 * hb['menang']:.0f}%): "
                       "sering istirahat sebentar, tetapi efeknya kecil, bukan alasan menjual." if hb else "") + "</p>")
    if kap:
        isi += "<p class='redup'>Hari ini tampak kapitulasi: turun tajam dengan volume lebih dari 3x biasa (di uji tidak menambah ketepatan).</p>"
    return f"""<div class="kotak" id="rebound"><h4>Potensi rebound teknikal (jangka pendek, 1-4 minggu)</h4>
<p class="redup">{meter}</p>
{isi}
<p class="redup">Rebound teknikal = pantulan singkat setelah jatuh terlalu dalam terlalu cepat. Ini permainan jangka pendek dengan efek kecil;
bukan tanda dasar harga jangka panjang. Untuk jangka menengah, saham yang sangat lemah cenderung tetap lemah (kotak Suasana).
Uji, rapor nyata harian dan daftar hari ini: <a href="../rebound.html">halaman rebound teknikal</a>. Alat belajar, bukan nasihat investasi.</p>{baris_catatan(catatan)}</div>"""


def main():
    cache = U.folder_cache()
    kartu = [p for p in glob.glob(os.path.join(HASIL, "emiten", "*.html")) if not p.endswith("index.html")]
    kode = sorted(os.path.basename(p)[:-5] for p in kartu)
    riwayat = baca_riwayat()
    tambahan = sorted({r["kode"] for r in riwayat} - set(kode))      # saham yang sudah keluar dari kartu tetap dinilai
    with ThreadPoolExecutor(6) as ex:
        semua = {k: [x for x in v if x] for k, v in ex.map(siap, [(cache, k) for k in kode + tambahan]) if v}
    tandai_pasar(semua, ihsg_panik(cache))
    data = {k: v for k, v in semua.items() if k in set(kode)}
    hasil, med = uji(data)
    for (g, h), x in sorted(hasil.items()):
        if h == 10:
            print(f"Rebound uji {g}: n={x['n']} lebih {100 * x['lebih']:+.2f}% menang {100 * x['menang']:.0f}% -> {vonis(x)[0]}")
    kini = {k: xs[-1] for k, xs in data.items() if xs}
    riwayat = catat(riwayat, kini, hasil)
    rapor = nilai(riwayat, semua, med)
    n = 0
    for p in kartu:
        k = os.path.basename(p)[:-5]
        with open(p, encoding="utf-8") as f:
            s = f.read()
        if "<!--REBOUND-->" not in s:
            continue
        s = s.replace("<!--REBOUND-->", kotak(k, kini[k], hasil, rapor["per_saham"].get(k)) if k in kini else "")
        with open(p, "w", encoding="utf-8") as f:
            f.write(s)
        n += 1
    print(f"Kotak rebound ditempel ke {n} kartu.")
    tulis_halaman(kini, hasil, rapor)
    tempel_jelajah(kini)


def tulis_halaman(kini, hasil, rapor=None):
    nama = {}
    p = os.path.join(FOLDER, "daftar_emiten.csv")
    if os.path.exists(p):
        import csv
        with open(p, encoding="utf-8") as f:
            nama = {r["kode"]: r["nama"] for r in csv.DictReader(f)}
    urut_g = {"kuat_lolos": 0, "kuat_lemah": 1, "jenuh": 2}
    jual = sorted((k for k, x in kini.items() if status(x) in ("kuat", "jenuh")),
                  key=lambda k: (urut_g[kelompok(kini[k])], -skor(kini[k]), kini[k]["ma20"]))
    beli = sorted((k for k, x in kini.items() if status(x) == "beli"), key=lambda k: -kini[k]["r2"])
    t_kini = max(x["t"] for x in kini.values())
    baris = ""
    for k in jual:
        x = kini[k]
        st, g = status(x), kelompok(x)
        vn, w = vonis(hasil.get((g, 10)))
        s20 = f"{x['ma20']:+.1f}σ".replace(".", ",")
        s5 = f"{x['z5']:+.1f}σ".replace(".", ",")
        baris += (f"<tr><td class='kiri'><a href='emiten/{k}.html'><b>{k}</b></a><div class='kecil2'>{RK.e(nama.get(k, ''))}</div></td>"
                  f"<td>Rp{RK.ribu(x['c'])}</td><td>{STATUS[st]}{f'<div class=kecil2>skor {skor(x)}/3</div>' if st == 'kuat' else ''}</td><td>{s20}</td><td>{s5}</td>"
                  f"<td>{x['r2']:.0f}</td><td>{pc(x['ma200'])}</td><td style='color:{w}'>{vn}</td>"
                  f"<td>{'ya' if x['z1'] < -2 and x['vk'] > 3 else ''}</td></tr>")
    n_terbaik = sum(1 for k in jual if kelompok(kini[k]) == "kuat_lolos")
    panik = any(x.get("panik") for x in kini.values() if x["t"] == max(y["t"] for y in kini.values()))
    kb = ", ".join(f"<a href='emiten/{k}.html'>{k}</a>" for k in beli) or "tidak ada"
    xk = hasil.get(("kuat_lolos", 10))
    ring = (f"Kelompok paling jelas, <b>jenuh jual kuat dengan skor pendukung 2-3</b>: 10 hari bursa kemudian median <b>{pc(xk['lebih'])}</b> "
            f"dibanding saham biasa, menang {100 * xk['menang']:.0f}% dari {xk['n']} kejadian." if xk else "")
    isi = f"""<nav><a href="index.html">&#8592; beranda</a> · <a href="emiten/index.html">semua saham</a> · <a href="uji_backtest.html">uji mundur</a></nav>
<h1>Potensi rebound teknikal (jangka pendek)</h1>
<p class="redup">Data {t_kini.strftime('%d-%m-%Y')} · {len(kini)} saham. Hari ini {len(jual)} saham jenuh jual, {len(beli)} jenuh beli jangka pendek.</p>
<div class="kotak analisa"><h4>Kesimpulan uji (jujur)</h4><ul class="akar">
<li><b>Rebound teknikal itu nyata, tetapi kecil.</b> {ring}</li>
<li>Biaya beli + jual ±0,4% memakan sebagian besar keunggulan. Ini bukan mesin uang; paling berguna untuk <b>memilih waktu masuk</b>
saham yang memang sudah ingin dibeli karena alasan lain (fundamental, bemo), bukan untuk mengejar pantulan.</li>
<li><b>Skor pendukung (perbaikan v2)</b>: pantulan jauh lebih sering bila (1) sahamnya likuid, (2) <b>pasar ikut jual panik</b>
(yang jatuh bersama pasar memantul; yang jatuh sendirian biasanya karena berita dan tidak memantul), (3) masih di atas MA200.
Skor 2-3: +1,2% (2011-18) lalu +0,9% (2019-26); skor 0: −0,5% lalu +0,2%. <b>Catatan jujur:</b> syarat skor dipilih sambil melihat hasil KEDUA periode, jadi 2019-26 bukan bukti terpisah dan angkanya bisa terlalu bagus. Bukti bersih baru datang dari rapor nyata harian.</li>
<li>Yang diuji dan <b>tidak</b> menambah ketepatan: lonjakan volume (kapitulasi), posisi harga penutupan dalam hari itu, dan
menunggu satu hari naik sebagai konfirmasi (malah rugi: pantulannya sudah terlewat). Jenuh jual biasa (satu ukuran) tidak
terbukti dengan saringan apa pun. Jenuh beli jangka pendek hanya sedikit tertinggal: bukan alasan menjual.</li>
<li>Jangka menengah (3-12 bulan) polanya berbalik menjadi <b>momentum</b>: yang jenuh jual cenderung tetap tertinggal (kotak Suasana per saham).</li></ul></div>
<div class="kotak"><h4>Cara mengukur</h4><ul class="akar">
<li><b>Jarak dari MA20</b> dalam satuan gejolak harian saham itu (σ, simpangan baku return 60 hari): -2σ = jauh di bawah rata-rata 20 hari.</li>
<li><b>Jatuh 5 hari</b> dalam σ×√5. <b>Jenuh jual</b> = salah satu di bawah -2; <b>jenuh jual kuat</b> = MA20 di bawah -2,5σ <i>dan</i> jatuh 5 hari di bawah -2σ.</li>
<li><b>Skor pendukung</b> (0-3, hanya untuk jenuh kuat): likuid (transaksi biasa ≥ Rp10 M/hari) + pasar panik (IHSG jatuh 5 hari
lebih dari 1,5σ) + harga di atas MA200. Hari ini pasar {"<b>sedang panik</b>" if panik else "tidak sedang panik"}.</li>
<li><b>Jenuh beli jangka pendek</b> = RSI 2 hari di atas 95. Kapitulasi = turun lebih dari 2σ dengan volume lebih dari 3x biasa (dicatat, tidak dipakai menilai).</li>
<li>Uji: tiap hari bursa sejak 2012, saham dengan transaksi ≥ Rp1 M/hari, satu kejadian per saham lalu jeda 10 hari, masuk di harga buka besoknya,
dibanding median semua saham pada tanggal sama. Saham delisting tidak ikut (bias selamat).</li></ul></div>
<div class="kotak" id="uji"><h4>Hasil uji mundur: selisih median vs saham biasa</h4>{tabel_uji(hasil)}
<p class="redup">Vonis: lolos uji lampau = 10 hari ≥ +0,5%, menang ≥ 53%, positif di kedua periode. Angka belum dikurangi biaya.
Rentang harga di kartu disesuaikan dengan gejolak tiap saham (kuantil hasil dalam satuan σ×√hari).</p></div>
{bagian_rapor(rapor, hasil) if rapor else ""}
<div class="kotak" id="daftar"><h4>Jenuh jual hari ini ({len(jual)} saham)</h4>
<p><b>Kelompok yang lolos uji (jenuh jual kuat, skor pendukung 2-3) hari ini: {n_terbaik} saham.</b>{" Yang lain di daftar ini belum terbukti memantul (lihat kolom Vonis)." if jual else ""}</p>
<p class="redup">Urut: kelompok lolos dulu, lalu skor, lalu yang paling jauh dari MA20.
Saring di jelajah: <a href="emiten/index.html#fr=terbaik&amp;u=rz%2B">jenuh kuat skor 2-3</a> · <a href="emiten/index.html#fr=jual&amp;u=rz%2B">semua jenuh jual</a>.</p>
<div class="gulir"><table class="kpi"><tr><th class="kiri">Saham</th><th>Harga</th><th>Status</th><th>vs MA20</th><th>Jatuh 5 hari</th>
<th>RSI 2</th><th>vs MA200</th><th>Vonis kelompok</th><th>Kapitulasi</th></tr>{baris}</table></div>
<p class="redup">Jenuh beli jangka pendek hari ini: {kb}.</p></div>
<p class="redup">Saya bukan penasihat berlisensi; ini keluaran aturan yang sama untuk semua saham. Alat belajar, bukan nasihat investasi.</p>"""
    gaya = "<style>a{color:#58a6ff}.kpi td.kiri,.kpi td.kiri *{text-align:left}</style>"
    with open(os.path.join(HASIL, "rebound.html"), "w", encoding="utf-8") as f:
        f.write(RK.halaman("Potensi rebound teknikal", gaya + isi))
    print(f"hasil/rebound.html: {len(jual)} jenuh jual, {len(beli)} jenuh beli.")


def tempel_jelajah(kini):
    p = os.path.join(HASIL, "emiten", "index.html")
    if not os.path.exists(p):
        return
    with open(p, encoding="utf-8") as f:
        s = f.read()
    a = s.find("<script>var DATA=")
    b = s.find(";</script>", a)
    if a < 0 or b < 0:
        return
    xs = json.loads(s[a + len("<script>var DATA="):b])
    for d in xs:
        x = kini.get(d["k"])
        d["rb"] = status(x) if x else None
        d["rz"] = round(x["ma20"], 1) if x else None
        d["rs"] = skor(x) if x and status(x) == "kuat" else None
        if x and d.get("tr") is None:
            d["tr"] = round(100 * x["ma200"], 1)
    s = s[:a] + "<script>var DATA=" + json.dumps(xs, ensure_ascii=False).replace("</", "<\\/") + s[b:]
    with open(p, "w", encoding="utf-8") as f:
        f.write(s)
    print(f"Penjelajah: status rebound diisi untuk {sum(1 for d in xs if d['rb'])} saham.")


# ------------------------------------------------------------------ rapor nyata (pengguna 20 Des 2026)
# Tiap hari semua sinyal hari itu dicatat ke rebound_riwayat.csv (masuk repo lewat workflow). Sesudah 5/10/20 hari bursa
# lewat, hasil NYATA dihitung dengan cara yang sama persis dengan uji mundur (masuk buka besoknya, vs median semua saham
# tanggal sama) lalu dibandingkan dengan harapan uji yang dicatat saat sinyal muncul. Catatan memakai jeda 10 hari per
# saham per status seperti uji. Kolom versi = versi aturan; rapor dipisah per versi bila aturan berubah.
RIWAYAT = os.path.join(FOLDER, "rebound_riwayat.csv")
KOLOM = ["tanggal", "kode", "status", "fase", "versi", "harga", "harap5", "harap10", "harap20", "p10", "p25", "p75"]


def baca_riwayat():
    if not os.path.exists(RIWAYAT):
        return []
    with open(RIWAYAT, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def catat(riwayat, kini, hasil):
    t = max(x["t"] for x in kini.values()).isoformat()
    baru = []
    for k, x in sorted(kini.items()):
        st = status(x)
        if st is None or x["t"].isoformat() != t or not layak(x):
            continue
        g = kelompok(x)
        h = {hh: hasil.get((g, hh)) for hh in HS}
        r = {"tanggal": t, "kode": k, "status": st, "fase": g, "versi": VERSI, "harga": f"{x['c']:g}"}
        for hh in HS:
            r[f"harap{hh}"] = f"{h[hh]['lebih']:.4f}" if h[hh] else ""
        s10 = x["sig"] * math.sqrt(10)                 # rentang mentah untuk saham ini (v2: disesuaikan gejolak)
        for q in (10, 25, 75):
            r[f"p{q}"] = f"{h[10][f'z{q}'] * s10:.4f}" if h[10] else ""
        baru.append(r)
    sisa = [r for r in riwayat if r["tanggal"] != t]          # jalan ulang di hari sama: ganti, jangan dobel
    semua = sorted(sisa + baru, key=lambda r: (r["tanggal"], r["kode"], r["status"]))
    with open(RIWAYAT, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=KOLOM)
        w.writeheader()
        w.writerows(semua)
    print(f"Riwayat rebound: {len(baru)} sinyal dicatat untuk {t}, total {len(semua)} baris.")
    return semua


def nilai(riwayat, semua, med):
    """Hasil nyata tiap catatan (dengan jeda 10 hari per saham per status) + ringkasan per kelompok."""
    idx = {k: {x["t"].isoformat(): (i, x) for i, x in enumerate(xs)} for k, xs in semua.items()}
    akhir = {}
    dinilai, per_saham = [], {}
    for r in riwayat:
        d = idx.get(r["kode"], {}).get(r["tanggal"])
        if not d:
            continue
        i, x = d
        kunci = (r["kode"], r["status"])
        if kunci in akhir and i - akhir[kunci] < JEDA:
            continue
        akhir[kunci] = i
        e = {"r": r, "nyata": {}, "mentah": {}}
        for h in HS:
            if h in x["fw"] and (x["t"], h) in med:
                e["mentah"][h] = x["fw"][h]
                e["nyata"][h] = x["fw"][h] - med[(x["t"], h)]
        dinilai.append(e)
        per_saham.setdefault(r["kode"], []).append(e)
    grup = {}
    for e in dinilai:
        r = e["r"]
        for h, v in e["nyata"].items():
            g = grup.setdefault((r["versi"], r["status"], r["fase"], h), {"nyata": [], "harap": [], "dalam": 0, "buruk": 0, "searah": 0})
            g["nyata"].append(v)
            hp = float(r[f"harap{h}"]) if r[f"harap{h}"] else 0.0
            g["harap"].append(hp)
            g["searah"] += (v > 0) == (hp > 0)
            if h == 10 and r["p25"]:
                m = e["mentah"][h]
                g["dalam"] += float(r["p25"]) <= m <= float(r["p75"])
                g["buruk"] += m <= float(r["p10"])
    return {"dinilai": dinilai, "grup": grup, "per_saham": per_saham, "n_catat": len(riwayat),
            "mulai": min((r["tanggal"] for r in riwayat), default=None)}


def bagian_rapor(rapor, hasil):
    g = rapor["grup"]
    n_nilai = sum(1 for e in rapor["dinilai"] if e["nyata"])
    mulai = rapor["mulai"]
    if not g:
        return (f"<div class='kotak' id='rapor'><h4>Rapor nyata (uji maju harian)</h4><p>Sinyal dicatat setiap hari bursa sejak "
                f"{mulai or 'hari ini'} ({rapor['n_catat']} catatan). Belum ada yang bisa dinilai: hasil 5 hari bursa muncul sekitar "
                f"seminggu lagi, 10 hari sekitar 2 minggu, 20 hari sekitar sebulan. Penilaian memakai cara yang sama dengan uji mundur "
                f"(masuk di harga buka besoknya, dibanding median semua saham), jadi angkanya setara.</p></div>")
    baris = ""
    for (v, st, f, h), x in sorted(g.items(), key=lambda kv: (kv[0][0], kv[0][1] != "kuat", kv[0][1], kv[0][2], kv[0][3])):
        n = len(x["nyata"])
        nyata, harap = statistics.median(x["nyata"]), statistics.median(x["harap"])
        menang = sum(1 for e in x["nyata"] if e > 0) / n
        nf = NAMA_GRUP.get(f, f)
        kal = (f"{100 * x['dalam'] / n:.0f}% / {100 * x['buruk'] / n:.0f}%" if h == 10 else "")
        baris += (f"<tr><td class='kiri'>{nf if f in dict(GRUP) else STATUS[st] + ' · ' + nf}</td><td>{v}</td><td>{h} hari</td><td>{n}</td>"
                  f"<td>{pc(harap)}</td><td class='{'pos' if nyata > 0 else 'neg'}'><b>{pc(nyata)}</b></td>"
                  f"<td>{100 * menang:.0f}%</td><td>{100 * x['searah'] / n:.0f}%</td><td>{kal}</td></tr>")
    akhir = sorted((e for e in rapor["dinilai"] if 10 in e["nyata"]), key=lambda e: e["r"]["tanggal"], reverse=True)[:15]
    contoh = "".join(f"<tr><td>{e['r']['tanggal']}</td><td class='kiri'><a href='emiten/{e['r']['kode']}.html'>{e['r']['kode']}</a></td>"
                     f"<td>{STATUS[e['r']['status']]}</td><td>{pc(e['mentah'][10])}</td><td><b>{pc(e['nyata'][10])}</b></td></tr>"
                     for e in akhir)
    return f"""<div class="kotak" id="rapor"><h4>Rapor nyata (uji maju harian sejak {mulai})</h4>
<p>{rapor['n_catat']} sinyal dicatat, {n_nilai} sudah bisa dinilai. Harapan = hasil uji mundur kelompok itu saat sinyal muncul;
nyata = yang benar-benar terjadi, dihitung dengan cara sama (masuk buka besoknya, dibanding median semua saham).
<b>Sampel kecil = masih banyak kebetulan</b>; butuh puluhan kejadian per kelompok sebelum bisa disimpulkan.</p>
<div class="gulir"><table class="kpi"><tr><th class="kiri">Kelompok</th><th>Versi</th><th>Jangka</th><th>n</th><th>Harapan</th><th>Nyata</th>
<th>Menang</th><th>Searah harapan</th><th>Dalam rentang 25-75% / di bawah 10% terburuk</th></tr>{baris}</table></div>
<p class="redup">Kalibrasi baik bila sekitar 50% hasil masuk rentang tengah dan sekitar 10% jatuh di bawah batas 10% terburuk.</p>
{"<p class='redup'>15 sinyal terakhir yang sudah dinilai 10 hari:</p><div class='gulir'><table class='kpi'><tr><th>Tanggal</th><th class='kiri'>Saham</th><th>Status</th><th>Hasil mentah</th><th>vs saham biasa</th></tr>" + contoh + "</table></div>" if contoh else ""}</div>"""


def baris_catatan(catatan):
    if not catatan:
        return ""
    xs = [e for e in catatan if 10 in e["nyata"]]
    if not xs:
        return f"<p class='redup'>Rapor nyata saham ini: {len(catatan)} sinyal tercatat, belum ada yang genap 10 hari bursa.</p>"
    isi = ", ".join(f"{e['r']['tanggal'][5:]} {STATUS[e['r']['status']].lower()} → {pc(e['nyata'][10])}" for e in xs[-5:])
    return f"<p class='redup'>Rapor nyata saham ini (10 hari, vs saham biasa): {isi}.</p>"


if __name__ == "__main__":
    main()

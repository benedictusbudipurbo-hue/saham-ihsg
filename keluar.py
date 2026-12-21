"""
Saran ukuran posisi agar MUDAH KELUAR tanpa merusak harga (pengguna 19 Des 2026), per saham.

Masalahnya: menjual banyak sekaligus di saham yang transaksinya tipis memakan antrean beli (bid) beberapa
fraksi ke bawah, harga jatuh karena penjualan kita sendiri. Aturan praktis yang dipakai di sini:
  - Ukur transaksi harian dengan MEDIAN nilai (Rp) 60 hari bursa terakhir (rata-rata tertipu hari lonjakan),
    plus hari sepi (persentil 10) untuk melihat seberapa sering transaksi mengering.
  - Partisipasi: jual paling banyak 10% dari transaksi harian biasa per hari. Ukuran "mudah keluar" =
    10% x median x 3 hari (bisa habis dalam 3 hari bursa tanpa mendominasi pasar).
  - Perkiraan tekanan harga bila dijual SEKALIGUS dalam satu hari = gejolak harian x akar(ukuran / transaksi
    harian) (hukum akar, kaidah umum penelitian dampak pasar; tanpa data antrean BEI ini hanya taksiran kasar),
    ditambah setengah fraksi harga (biaya menyeberang selisih beli-jual).
  - Uji kasar dari data harian: hari dengan transaksi N kali biasa, seberapa jauh harga bergerak (dalam satuan
    gejolak harian). Ini KORELASI (hari ramai sering hari berita), bukan bukti dampak penjualan kita.
Keluaran: kotak <!--KELUAR--> di kartu + data jelajah (kl = nilai aman 3 hari Rp juta, lk = golongan likuiditas).
Alat belajar, bukan nasihat investasi.
"""
import glob
import json
import math
import os
import statistics

import ringkasan as RK
import saham_ihsg as S
import uji_backtest as U

FOLDER = os.path.dirname(os.path.abspath(__file__))
HASIL = os.path.join(FOLDER, "hasil")
HARI = 60
PARTISIPASI = 0.10
HARI_KELUAR = 3
UKURAN = [10e6, 50e6, 100e6, 500e6, 1e9, 5e9, 25e9]
GOL = [(50e9, "sangat likuid", "#3fb950"), (10e9, "likuid", "#3fb950"), (1e9, "sedang", "#d29922"),
       (0, "tipis", "#f85149")]


def tick(c):
    return 1 if c < 200 else 2 if c < 500 else 5 if c < 2000 else 10 if c < 5000 else 25


def rp(v):
    if v >= 1e12:
        return f"Rp{v / 1e12:.1f} T".replace(".", ",")
    if v >= 1e9:
        return f"Rp{v / 1e9:.1f} M".replace(".", ",").replace(",0 M", " M")
    return f"Rp{v / 1e6:.0f} jt"


def golongan(med):
    return next((n, w) for b, n, w in GOL if med >= b)


def ukur(b):
    """Angka likuiditas dari bar harian (sudah urut). None bila data kurang."""
    xs = [r for r in b if r.get("c") and r.get("v") is not None][-(HARI + 1):]
    if len(xs) < 30:
        return None
    nilai = [r["c"] * r["v"] for r in xs[1:]]
    rr = [math.log(xs[i]["c"] / xs[i - 1]["c"]) for i in range(1, len(xs)) if xs[i - 1]["c"]]
    med = statistics.median(nilai)
    if med <= 0:
        return None
    c = xs[-1]["c"]
    s = sorted(nilai)
    return {"c": c, "med": med, "p10": s[len(s) // 10], "sepi": sum(1 for v in nilai if v < 0.2 * med) / len(nilai),
            "nol": sum(1 for v in nilai if v == 0) / len(nilai), "sig": statistics.pstdev(rr) or 0.0,
            "tick": tick(c) / c, "n": len(nilai)}


def dampak(m, q):
    """Taksiran turunnya harga (fraksi) bila q rupiah dijual dalam satu hari."""
    return m["sig"] * math.sqrt(q / m["med"]) + m["tick"] / 2


def uji_korelasi(cache, kode):
    """Hari transaksi N x median 60 hari sebelumnya -> median |return| / gejolak 60 hari. Korelasi saja."""
    wadah = {k: [] for k in ("<0,5x", "0,5-1x", "1-2x", "2-3x", "3-5x", ">=5x")}
    for k in kode:
        try:
            b = U.muat(cache, k)
        except Exception:
            continue
        b = [r for r in b if r.get("c") and r.get("v") is not None]
        nilai = [r["c"] * r["v"] for r in b]
        for i in range(len(b) - 750, len(b)):
            if i < 62:
                continue
            lalu = nilai[i - 60:i]
            med = statistics.median(lalu)
            rr = [math.log(b[j]["c"] / b[j - 1]["c"]) for j in range(i - 59, i)]
            sig = statistics.pstdev(rr)
            if med <= 0 or sig <= 0:
                continue
            x = nilai[i] / med
            g = ("<0,5x" if x < 0.5 else "0,5-1x" if x < 1 else "1-2x" if x < 2 else "2-3x" if x < 3
                 else "3-5x" if x < 5 else ">=5x")
            wadah[g].append(abs(math.log(b[i]["c"] / b[i - 1]["c"])) / sig)
    return {g: (statistics.median(v), len(v)) for g, v in wadah.items() if len(v) >= 30}


def kotak(k, m, uji):
    nm, w = golongan(m["med"])
    aman1 = PARTISIPASI * m["med"]
    aman3 = aman1 * HARI_KELUAR
    alasan = [f"Transaksi harian biasa (median {m['n']} hari) <b>{rp(m['med'])}</b>; hari sepi (10% terendah) {rp(m['p10'])}"
              + (" — transaksi sering mengering, sisakan ruang lebih." if m["p10"] < 0.3 * m["med"] else ".")]
    if m["sepi"] >= 0.1:
        alasan.append(f"{100 * m['sepi']:.0f}% hari transaksinya kurang dari seperlima biasa"
                      + (f", {100 * m['nol']:.0f}% hari tanpa transaksi sama sekali" if m["nol"] > 0 else "")
                      + ": antrean beli bisa kosong mendadak.")
    alasan.append(f"Satu fraksi harga = {100 * m['tick']:.2f}% ".replace(".", ",")
                  + ("(mahal: tiap turun satu fraksi langsung terasa; pasang jual LIMIT, jangan harga pasar)."
                     if m["tick"] >= 0.005 else "(kecil, selisih beli-jual murah)."))
    alasan.append(f"Gejolak harian ±{100 * m['sig']:.1f}%".replace(".", ",")
                  + ": makin bergejolak, makin besar tekanan bila dijual sekaligus.")
    baris = ""
    for q in UKURAN:
        hari = q / aman1
        d = dampak(m, q)
        if hari > 200 and q > UKURAN[0]:
            break
        warna = "pos" if hari <= HARI_KELUAR else "kun" if hari <= 10 else "neg"
        baris += (f"<tr><td class='kiri'>{rp(q)}</td><td class='{warna}'>{'&lt; 1 hari' if hari < 1 else f'±{hari:.0f} hari'}</td>"
                  f"<td>{100 * q / m['med']:.0f}%</td><td class='{'neg' if d >= 0.05 else 'kun' if d >= 0.02 else 'pos'}'>"
                  f"−{100 * d:.1f}%</td></tr>".replace(".", ","))
    uj = ""
    if uji:
        uj = ("<details><summary class='redup'>Uji kasar: hari ramai vs gerak harga (semua saham, 3 tahun)</summary>"
              "<p class='redup'>Hari dengan transaksi N kali biasa → median gerak harga dalam satuan gejolak harian. "
              "Hari ramai sering hari berita, jadi ini korelasi, bukan bukti dampak penjualan kita; tetapi polanya cocok "
              "dengan hukum akar: gerak naik pelan, bukan lurus, saat transaksi membesar.</p><table class='kpi'><tr>"
              + "".join(f"<th>{g}</th>" for g in uji) + "</tr><tr>"
              + "".join(f"<td>{v[0]:.2f}x</td>".replace(".", ",") for v in uji.values()) + "</tr></table></details>")
    return f"""<div class="kotak" id="keluar"><h4>Mudah keluar? Ukuran posisi tanpa merusak harga</h4>
<p>Likuiditas <b style="color:{w}">{nm}</b>. Supaya bisa keluar dalam {HARI_KELUAR} hari bursa tanpa menguasai pasar
(jual ≤ {100 * PARTISIPASI:.0f}% transaksi harian), posisi wajar paling banyak sekitar <b>{rp(aman3)}</b>
(≤ {rp(aman1)} per hari).</p>
<ul class="akar">{''.join(f'<li>{a}</li>' for a in alasan)}</ul>
<div class="gulir"><table class="kpi"><tr><th class="kiri">Ukuran posisi</th><th>Waktu keluar (10%/hari)</th>
<th>Dibanding transaksi 1 hari</th><th>Taksiran tekanan bila dijual sekaligus</th></tr>{baris}</table></div>
<p><b style="color:#d29922">Cicil, jangan satu order.</b> Batas {rp(aman1)} itu untuk SEHARI PENUH. Antrean beli pada satu saat biasanya jauh lebih tipis:
potret 21-12-2026 pukul 09:23 di 5 saham, antrean yang tampil (6-7 tingkat harga) hanya 6-16% transaksi harian, dan di 3 dari 5 saham lebih kecil dari batas sehari.
Lihat antrean beli di aplikasi sekuritas dulu; satu order sebaiknya tidak lebih besar dari antrean di 1-2 harga teratas, lalu tunggu terisi lagi.</p>
<p class="redup"><b>Cara keluar:</b> pecah penjualan per hari (≤ {rp(aman1)}), pasang harga LIMIT di antrean beli teratas atau 1 fraksi di atasnya,
jangan menyapu antrean ke bawah; utamakan hari ramai (transaksi di atas biasa) dan hindari menjual semua di sesi pra-penutupan.
Bila posisi sudah lebih besar dari batas, mulai mencicil lebih awal, jangan menunggu harga jatuh.</p>
<p class="redup">Taksiran tekanan = gejolak harian × √(ukuran ÷ transaksi harian) + setengah fraksi harga: kaidah umum, bukan hasil data antrean BEI
(tidak tersedia). Angka nyata bisa lebih buruk saat pasar panik, saat saham masuk papan pemantauan khusus, atau kena batas auto reject.</p>
{uj}</div>"""


def main():
    cache = U.folder_cache()
    kartu = [p for p in glob.glob(os.path.join(HASIL, "emiten", "*.html")) if not p.endswith("index.html")]
    kode = sorted(os.path.basename(p)[:-5] for p in kartu)
    data = {}
    for k in kode:
        try:
            m = ukur(U.muat(cache, k))
        except Exception:
            m = None
        if m:
            data[k] = m
    uji = uji_korelasi(cache, kode)
    print("Uji korelasi transaksi vs gerak:", {g: round(v[0], 2) for g, v in uji.items()})
    n = 0
    for p in kartu:
        k = os.path.basename(p)[:-5]
        with open(p, encoding="utf-8") as f:
            s = f.read()
        if "<!--KELUAR-->" not in s:
            continue
        s = s.replace("<!--KELUAR-->", kotak(k, data[k], uji) if k in data else "")
        with open(p, "w", encoding="utf-8") as f:
            f.write(s)
        n += 1
    print(f"Kotak mudah keluar ditempel ke {n} kartu.")
    tempel_jelajah(data)


def tempel_jelajah(data):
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
        m = data.get(d["k"])
        d["kl"] = round(PARTISIPASI * HARI_KELUAR * m["med"] / 1e6) if m else None
        d["lk"] = golongan(m["med"])[0] if m else None
    s = s[:a] + "<script>var DATA=" + json.dumps(xs, ensure_ascii=False).replace("</", "<\\/") + s[b:]
    with open(p, "w", encoding="utf-8") as f:
        f.write(s)
    print(f"Penjelajah: batas mudah keluar diisi untuk {sum(1 for d in xs if d['kl'] is not None)} saham.")


if __name__ == "__main__":
    main()

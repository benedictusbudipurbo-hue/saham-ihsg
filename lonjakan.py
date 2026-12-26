"""Peringatan "sehari sesudah lonjakan" (pengguna 24 Des 2026: cari pola paling akurat, meskipun niche). Dasar: PROTOKOL_niche.txt.

Aturan TETAP sejak 24 Des 2026 (jangan digeser; rapor menilai aturan ini): hari ini naik >= 7%, volume >= 5x rata-rata 20 hari,
nilai transaksi tengah 60 hari >= Rp1 M. Yang diramal, untuk hari bursa BERIKUTNYA (C: 10 hari bursa berikutnya):
  A. harga sempat turun >= 2% di bawah harga buka    B. tutup lebih rendah daripada harga buka (selisih > 0,4%)
  C. dalam 10 hari harga menyentuh >= 2% di bawah harga buka itu (alat_uji/uji_tunggu.py: 94%, tiap tahun 2015-2026 89-97%; hari biasa 78%)
Dipakai aturan_hari_ini.py (bagian + rapor) dan naik_turun.py (kotak merah di kartu).
CALON (bukan terbukti, PROTOKOL_niche2.txt L): naik >= 15% sehari dengan volume < 5x dan tanpa lonjakan terkunci 10 hari terakhir. Dipantau saja (calon=True), juga dikunci.
Bukan sinyal jual kosong: gunanya menahan diri agar tidak membeli di harga buka. Alat belajar, bukan nasihat investasi.
"""
import glob, json, os, statistics as st
MULAI = "2026-12-24"
UJI = {"n1": 1232, "a1": 81, "b1": 67, "n2": 1243, "a2": 87, "b2": 70, "ba": 45, "bb": 49, "c": 94, "bc": 78, "c5": 83, "bc5": 51, "sisa": 6, "naiksisa": 35}      # 2015-2022, 2023-2026, hari biasa (data BEI)


def hitung(cache, nama=None, hari=60, calon=False):
    """(sinyal di bar terakhir, hasil sinyal `hari` hari bursa terakhir yang hari berikutnya sudah ada)"""
    kal = [x["t"] for x in json.load(open(os.path.join(cache, "IHSG_15th.json")))]; akhir, batas = kal[-1], kal[-min(len(kal), hari + 1)]
    kini, lalu = [], []
    for p in glob.glob(os.path.join(cache, "*_15th.json")):
        k = os.path.basename(p)[:-10]
        if k == "IHSG":
            continue
        try:
            b = [x for x in json.load(open(p)) if x.get("c")][-(hari + 90):]
        except Exception:
            continue
        kunci = -99
        for i in range(60, len(b)):
            z = b[i]; v = z.get("v") or 0; naik = z["c"] / b[i - 1]["c"] - 1
            if not v or not .07 <= naik < .36:
                continue
            v20 = sum(q.get("v") or 0 for q in b[i - 19:i + 1]) / 20; kunci = i if v >= 5 * v20 else kunci
            if z["t"] < batas or (naik < .15 or i - kunci <= 10 if calon else v < 5 * v20) or st.median((q.get("v") or 0) * q["c"] for q in b[i - 59:i + 1]) < 1e9:
                continue
            x = {"k": k, "n": (nama or {}).get(k, ""), "t": z["t"], "naik": naik, "kali": v / v20, "h": z["c"]}
            if i + 1 < len(b):
                y = b[i + 1]
                if y.get("o") and y.get("l") and y.get("v") and abs(y["o"] / z["c"] - 1) <= .36:
                    w = [q for q in b[i + 1:i + 11] if q.get("l") and q.get("v")]; lo = min(min(q["l"], q["c"]) for q in w) / y["o"] - 1
                    x.update(lo10=lo if len(b) > i + 10 or lo <= -.02 else None, usai=len(b) > i + 10, t2=y["t"], buka=y["o"], rendah=min(y["l"], y["c"]) / y["o"] - 1, tutup=y["c"] / y["o"] - 1); lalu.append(x)
            elif z["t"] == akhir:
                kini.append(x)
    return akhir, sorted(kini, key=lambda x: -x["naik"]), sorted(lalu, key=lambda x: (x["t"], x["k"]), reverse=True)


pc = lambda v, d=1: f"{100 * v:+.{d}f}%".replace(".", ",").replace("-", "−")
KALIMAT = (f'Dalam uji 2015–2026, sesudah lonjakan seperti ini harga <b>2% lebih murah dari harga buka besok</b> muncul dalam 10 hari bursa pada <b>{UJI["c"]} dari 100 kejadian</b> '
           f'(hari biasa {UJI["bc"]}; tiap tahun 89–97), dan 5% lebih murah pada {UJI["c5"]} dari 100 (biasa {UJI["bc5"]}). ')
SISA = (f'Yang jarang terjadi: {UJI["sisa"]} dari 100 tidak pernah turun, dan 20 hari kemudian rata-rata naik {UJI["naiksisa"]}%. Karena itu menunggu membuat harga beli hampir selalu lebih murah, '
        'tetapi rata-rata hasilnya tidak terbukti lebih besar. Harga 2% lebih mahal juga sempat muncul pada 82 dari 100 kejadian. '
        'Yang lebih dulu tercapai menurut harga tutup: turun 2% pada 71 dari 100 (hari biasa 55), data BEI 2020–2026.')
RINCI = (f'Dalam uji 2015–2026 (±2.500 kejadian), sehari sesudah lonjakan seperti ini harga <b>sempat turun 2% atau lebih di bawah harga buka</b> pada {UJI["a1"]}–{UJI["a2"]} dari 100 kejadian '
           f'(hari biasa {UJI["ba"]}), dan <b>tutup di bawah harga buka</b> pada {UJI["b1"]}–{UJI["b2"]} dari 100 (hari biasa {UJI["bb"]}).')


def kotak_kartu(x):
    return (f'<div class="kotak" id="lonjakan" style="border-color:#f85149"><h3 style="color:#f85149">Baru melonjak: hati-hati membeli di harga buka</h3>'
            f'<p>Pada {x["t"]} saham ini naik {pc(x["naik"])} dengan volume {x["kali"]:.0f} kali biasa. {KALIMAT}</p>'
            f'<p class="redup">{SISA} '
            '<a href="../aturan.html#lonjakan">Lihat rapor aturan ini</a></p></div>')


def bagian_calon(cache, nama, e):
    akhir, kini, lalu = hitung(cache, nama, calon=True); U = [x for x in lalu if x["usai"]]; N = [x for x in U if x["t"] >= MULAI]
    n = lambda L: f'{100 * sum(x["lo10"] <= -.02 for x in L) / len(L):.0f}% dari {len(L)} kejadian'
    return ('<div class="kotak" id="calon"><h3>Calon pola turun: naik 15% atau lebih dalam sehari</h3><div class="bukti"><b>Belum terbukti, hanya dipantau.</b> Volumenya kurang dari 5 kali biasa, jadi tidak masuk aturan di atas. '
            'Dalam uji, harga 2% di bawah harga buka besok muncul dalam 10 hari pada 94 / 90 / 95 dari 100 kejadian (2015–2019 / 2020–2022 / 2023–2026). Saham yang sama bergejolaknya: 82 / 86 / 87, jadi keunggulannya kecil.</div>'
            f'<p><b>{akhir}:</b> ' + (" ".join(f'<a class="cip keluar" href="emiten/{e(x["k"])}.html">{e(x["k"])} {pc(x["naik"], 0)}</a>' for x in kini) or "tidak ada") + '</p>'
            f'<p class="redup">Rapor sejak dikunci ({MULAI}): {n(N) if N else "belum ada yang genap 10 hari"}.' + (f' 60 hari bursa terakhir: {n(U)}.' if U else '') + '</p></div>')


def bagian(kini, lalu, akhir, e, angka):
    o = ['<div class="kotak" id="lonjakan"><h3>Baru melonjak: jangan membeli di harga buka besok</h3>', f'<div class="bukti"><b>Bukti:</b> {KALIMAT}Dibanding saham yang sama bergejolaknya pun lebih sering: 91–97 lawan 71–88. {RINCI} '
         'Pola ini dicari di 2015–2019, disaring di 2020–2022, lalu dibuktikan di 2023–2026, dan muncul lagi di harga resmi BEI. Membeli saat harga sudah turun 2% pun masih rugi saat tutup pada ±73 dari 100. '
         'Untuk yang sudah memegang: dalam uji ini, harga buka lebih sering lebih baik daripada harga tutup hari itu.</div>', f'<p>{SISA}</p>']
    if kini:
        o.append('<div class="gulir"><table class="at"><tr><th class="ki">Saham</th><th>Tanggal</th><th>Naik hari itu</th><th>Volume</th><th>Harga tutup</th></tr>' + "".join(
            f'<tr><td class="ki"><a href="emiten/{e(x["k"])}.html"><b>{e(x["k"])}</b></a><br><span class="redup" style="font-size:12px">{e(x["n"][:28])}</span></td><td data-l="Tanggal">{x["t"]}</td>'
            f'<td data-l="Naik" class="pos">{pc(x["naik"])}</td><td data-l="Volume">{x["kali"]:.0f}x</td><td data-l="Tutup">{angka(x["h"])}</td></tr>' for x in kini) + '</table></div>')
    else:
        o.append(f'<p class="redup">Tidak ada saham yang memenuhi pada {akhir}.</p>')
    def nilai(L):
        U = [x for x in L if x["usai"]]; n = len(L); return (f'2% lebih murah dalam 10 hari <b>{100 * sum(x["lo10"] <= -.02 for x in U) / len(U):.0f}%</b> ({len(U)} kejadian yang genap 10 hari); ' if U else '') + f'{n} kejadian: sempat turun ≥ 2% di bawah buka <b>{100 * sum(x["rendah"] <= -.02 for x in L) / n:.0f}%</b>, tutup di bawah buka <b>{100 * sum(x["tutup"] < -.004 for x in L) / n:.0f}%</b>'
    baru = [x for x in lalu if x["t"] >= MULAI]; lama = [x for x in lalu if x["t"] < MULAI]
    o.append(f'<p><b>Rapor nyata sejak aturan dikunci ({MULAI}):</b> ' + (nilai(baru) if baru else "belum ada kejadian yang bisa dinilai") + '.</p>')
    if lama:
        o.append(f'<p class="redup">Sebelum dikunci, dalam 60 hari bursa terakhir: {nilai(lama)}.</p>')
    if lalu:
        o.append('<details><summary>Kejadian terakhir satu per satu</summary><div class="gulir"><table class="at"><tr><th class="ki">Saham</th><th>Melonjak</th><th>Hari berikutnya</th><th>Terendah vs buka</th><th>Tutup vs buka</th><th>Terendah 10 hari</th></tr>' + "".join(
            f'<tr><td class="ki"><b>{e(x["k"])}</b></td><td data-l="Melonjak">{x["t"]} ({pc(x["naik"], 0)})</td><td data-l="Berikutnya">{x["t2"]}</td><td data-l="Terendah" class="{"neg" if x["rendah"] <= -.02 else ""}">{pc(x["rendah"])}</td>'
            f'<td data-l="Tutup" class="{"neg" if x["tutup"] < -.004 else "pos" if x["tutup"] > .004 else ""}">{pc(x["tutup"])}</td><td data-l="10 hari">{pc(x["lo10"]) if x["lo10"] is not None else "menunggu"}</td></tr>' for x in lalu[:40]) + '</table></div></details>')
    return "".join(o) + '</div>'

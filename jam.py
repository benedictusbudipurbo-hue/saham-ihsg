"""Kotak "jam beli atau jual" di kartu saham (pengguna 26 Des 2026: "ya pasang"). Dasar: PROTOKOL_jam.txt (putaran 75).

Aturan TETAP sejak 26 Des 2026 (jangan digeser; rapor menilai aturan ini): hari bursa terakhir naik >= 5% dan < 20% (tutup ke tutup),
bukan lonjakan (naik >= 7% DAN volume >= 5x rata-rata 20 hari; itu kotak lonjakan.py), nilai transaksi tengah 60 hari >= Rp1 M.
Untuk hari bursa BERIKUTNYA: harga buka cenderung lebih mahal daripada harga tutup. HANYA memilih jam bila sudah memutuskan; bukan sinyal,
untungnya (pembeli +0,3%, penjual +0,6%) tidak menutup biaya beli-jual. Dipanggil naik_turun.py; `python jam.py` = pasang ulang di kartu yang sudah ada (pratinjau lokal).
"""
import glob, json, os, re, statistics as st
F = os.path.dirname(os.path.abspath(__file__)); MULAI = "2026-12-28"
pc = lambda v, d=1: f"{100 * v:+.{d}f}%".replace(".", ",").replace("-", "−")


def hitung(cache, hari=60):
    """({kode: (tanggal, naik)} di hari bursa terakhir, [(tanggal beli, tutup/buka - 1)] hasil `hari` hari bursa terakhir)"""
    kal = [x["t"] for x in json.load(open(os.path.join(cache, "IHSG_15th.json"))) if x.get("c")]; akhir, batas = kal[-1], kal[-min(len(kal), hari + 1)]; kini, lalu = {}, []
    for p in glob.glob(os.path.join(cache, "*_15th.json")):
        k = os.path.basename(p)[:-10]
        if k == "IHSG":
            continue
        try:
            b = [x for x in json.load(open(p)) if x.get("c")][-(hari + 90):]
        except Exception:
            continue
        for i in range(60, len(b)):
            z = b[i]; v = z.get("v") or 0; r = z["c"] / b[i - 1]["c"] - 1
            if z["t"] < batas or not v or not .05 <= r < .20 or r >= .07 and v >= 5 * sum(q.get("v") or 0 for q in b[i - 19:i + 1]) / 20 or st.median((q.get("v") or 0) * q["c"] for q in b[i - 59:i + 1]) < 1e9:
                continue
            if i + 1 < len(b):
                y = b[i + 1]
                if y.get("o") and y.get("v") and y.get("h") != y.get("l") and abs(y["o"] / z["c"] - 1) <= .36:
                    lalu.append((y["t"], y["c"] / y["o"] - 1))
            elif z["t"] == akhir:
                kini[k] = (z["t"], r)
    return kini, lalu


def rapor(lalu):
    n = lambda L: f'{100 * sum(v < 0 for _, v in L) / len(L):.0f} dari 100 tutup di bawah harga buka, {100 * sum(v > 0 for _, v in L) / len(L):.0f} di atasnya, rata-rata {pc(st.fmean(v for _, v in L))} ({len(L)} kejadian)'
    baru = [x for x in lalu if x[0] >= MULAI]
    return (f'60 hari bursa terakhir di semua saham: {n(lalu)}. ' if lalu else "") + (f'Sejak aturan dikunci: {n(baru)}. ' if baru else "")


def kotak(x, rp):
    t, r = x; a, b, c = ("60", "33", "0,6%") if r < .10 else ("63", "32", "1,0%")
    return (f'<div class="kotak" id="jamkartu"><h3>Baru naik {pc(r)[1:]}: pilih jam beli atau jual</h3><p>Naiknya pada {t}. Dalam uji BEI 2015–2026, sesudah kenaikan sebesar ini harga hari bursa berikutnya tutup <b>di bawah harga buka</b> pada {a} dari 100 kejadian '
            f'dan di atasnya pada {b}, rata-rata turun {c}.</p><p>Hanya bila Anda <b>memang sudah memutuskan</b>:</p><ul><li><b>Membeli:</b> menjelang tutup lebih murah daripada di harga buka pada 59 dari 100 kejadian, rata-rata 0,3%.</li>'
            '<li><b>Menjual:</b> jangan menunggu tutup. Harga rata-rata transaksi hari itu lebih tinggi daripada harga tutup pada 63 dari 100 kejadian, rata-rata 0,6%.</li></ul>'
            f'<p class="redup">{rp}Untungnya kecil dan tidak menutup biaya beli-jual, jadi ini bukan sinyal beli atau jual. Bukan saran. <a href="../pembanding.html#jam">Lihat ujinya</a></p></div>')


def main():
    from aturan_hari_ini import cache_terbaru
    kini, lalu = hitung(cache_terbaru()); rp = rapor(lalu); n = 0
    for p in glob.glob(os.path.join(F, "hasil", "emiten", "*.html")):
        h = open(p, encoding="utf-8").read(); k = os.path.basename(p)[:-5]; g = re.sub(r'<div class="kotak" id="jamkartu">.*?</div>', "", h, flags=re.S)
        if k in kini and '<div class="kotak" id="naikturun">' in g:
            g = g.replace('<div class="kotak" id="naikturun">', kotak(kini[k], rp) + '<div class="kotak" id="naikturun">', 1); n += 1
        if g != h:
            with open(p, "w", encoding="utf-8") as f:
                f.write(g)
    print(f"Jam beli/jual: {n} dari {len(kini)} saham dipasang; {rp}"); print(sorted((k, round(100 * v[1], 1)) for k, v in kini.items()))


if __name__ == "__main__":
    main()

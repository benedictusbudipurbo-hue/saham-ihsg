"""Kotak "Risiko jatuh 6 bulan" di kartu (pengguna 25 Des 2026: "ya buatkan"). FREKUENSI SEJARAH, bukan ramalan. Dasar: PROTOKOL_jatuh.txt.

Saham likuid (transaksi tengah 60 hari >= Rp1 M, daftar gejolak_tingkat.json) diurutkan menurut gejolak 250 hari, dibagi 5 tingkat. TABEL = dari 100 saham,
berapa yang harga tutupnya sempat <= -30% dalam 120 hari bursa sesudah dibeli; angka tetap dari alat_uji/uji_jatuh.py. JANGAN sebut "akurat" (syaratnya tidak lolos).
Dipanggil naik_turun.py; `python jatuh6.py` memasang/mengganti kotak di kartu yang sudah ada (pratinjau lokal).
"""
import glob, json, math, os, re, statistics as st
FOLDER = os.path.dirname(os.path.abspath(__file__)); HASIL = os.path.join(FOLDER, "hasil")
NAMA = ["paling tenang", "tenang", "sedang", "liar", "paling liar"]
TABEL = (("2004–2011", (11, 18, 18, 28, 34)), ("2012–2018", (8, 14, 21, 27, 33)), ("2019–2026", (12, 18, 26, 36, 49)), ("Data BEI 2021–2026", (7, 15, 23, 35, 50)))
SEMUA = 28          # semua saham likuid 2019-2026


def gejolak(b):
    """simpangan gerak harian (log) 250 hari; None bila riwayat < 251 hari. Lompatan di luar 0,6-1,6 dianggap pecah saham, sama dengan ujinya."""
    c = [x["c"] for x in b][-251:]
    return st.pstdev(math.log(y / x) if .6 < y / x < 1.6 else 0.0 for x, y in zip(c, c[1:])) if len(c) == 251 else None


def tingkat(kode):
    """{kode: (tingkat 0-4, gejolak)} di antara saham likuid"""
    import skor_baru as SB
    D = sorted(glob.glob(os.path.join(FOLDER, "cache", "20*")))[-2:]; G = {}
    for k in kode:
        g = gejolak(SB.muat([os.path.join(d, k + "_15th.json") for d in D]))
        if g and g > 1e-4: G[k] = g
    u = sorted(G, key=lambda k: (G[k], k)); m = len(u)
    return {k: (next(g for g in range(5) if i < (g + 1) * m // 5), G[k]) for i, k in enumerate(u)} if m >= 50 else {}


def kotak(tk, g):
    ps = f"{100 * g:.1f}".replace(".", ","); a = TABEL[2][1][tk]; w = ("#3fb950", "#3fb950", "#d29922", "#f0883e", "#f85149")[tk]
    kal = ("jauh lebih jarang daripada" if a < .6 * SEMUA else "lebih jarang daripada" if a < .85 * SEMUA else "hampir sama dengan" if a < 1.15 * SEMUA else "lebih sering daripada" if a < 1.6 * SEMUA else "jauh lebih sering daripada")
    return ('<!--JATUH6--><div class="kotak" id="jatuh6"><h3>Risiko jatuh 6 bulan</h3>'
            f'<p>Gerak saham ini setahun terakhir termasuk kelompok <b style="color:{w}">{NAMA[tk]}</b> (tingkat {tk + 1} dari 5 di antara saham likuid). Dari 100 saham di kelompok ini, <b>{a} sempat jatuh 30% atau lebih</b> dalam 6 bulan sesudah dibeli (2019–2026).</p>'
            f'<p>Itu {kal} rata-rata saham likuid, yaitu {SEMUA} dari 100.</p>'
            '<details><summary>Bandingkan semua tingkat</summary><div class="gulir"><table><tr><th style="text-align:left">Kelompok</th>' + "".join(f"<th>{m}</th>" for m, _ in TABEL) + "</tr>"
            + "".join(f'<tr{" class=ini" if i == tk else ""}><td>{NAMA[i]}</td>' + "".join(f"<td>{v[i]}</td>" for _, v in TABEL) + "</tr>" for i in range(5)) + "</table></div></details>"
            '<p class="redup">Ini risiko, bukan arah: saham liar juga lebih sering naik besar, dan saham tenang belum tentu untung. Saat krisis semua ikut jatuh; pada tanggal terburuk, 79 dari 100 saham paling tenang pun sempat turun 30%. '
            f'Tingkat ini dari gerak harian setahun ({ps}%), jadi bisa berbeda dari kotak 20 hari yang memakai 60 hari terakhir. <a href="../pembanding.html#jatuh">Buktinya</a>. Bukan saran.</p></div><!--/JATUH6-->')


def main():
    J = json.load(open(os.path.join(HASIL, "gejolak_tingkat.json"))); T = tingkat(J["l"]); n = 0; AK = "belum termasuk biaya dan saham yang sudah dihapus dari bursa.</p></div>"
    for p in glob.glob(os.path.join(HASIL, "emiten", "*.html")):
        k = os.path.basename(p)[:-5]; h = open(p, encoding="utf-8", newline="").read(); b = re.sub(r"<!--JATUH6-->.*?<!--/JATUH6-->", "", h, flags=re.S)
        if k in T and b.count(AK) == 1: b = b.replace(AK, AK + kotak(*T[k])); n += 1
        if b != h:
            with open(p, "w", encoding="utf-8", newline="") as f: f.write(b)
    print(f"Risiko jatuh 6 bulan: {n} kartu, {len(T)} saham bertingkat")


if __name__ == "__main__":
    main()

"""PAKET LENGKAP DI SEMUA JANGKA (pengguna 23 Des 2026: "bagaimana memakai program ini agar profit optimum, masuk/keluar efektif ... di semua time frame").
Menampilkan uji_paket.json (alat_uji/uji_paket.py, PROTOKOL_paket.txt; dijalankan manual, bukan tiap hari) -> hasil/paket.html.
Alat belajar, bukan nasihat investasi."""
import json, os
FOLDER = os.path.dirname(os.path.abspath(__file__))
HS = (1, 5, 20, 63, 126, 250); NM = {1: "1 hari", 5: "5 hari", 20: "1 bulan", 63: "3 bulan", 126: "6 bulan", 250: "12 bulan"}


def main():
    D = json.load(open(os.path.join(FOLDER, "uji_paket.json"))); R = D["r"]
    p = lambda v, d=1: "–" if v is None else (f"{100 * v:+.{d}f}%").replace(".", ",").replace("-", "−")
    w = lambda v: "" if v is None or abs(v) < .003 else "pos" if v > 0 else "neg"
    a = lambda nm, ms, h, k="waktu", c="sekaligus": R.get(f"{nm}|{ms}|{h}|{k}|{c}")
    o = ["""<style>.pk{border-collapse:collapse;width:100%}.pk td,.pk th{padding:6px 8px;border-bottom:1px solid #30363d;text-align:right;font-size:13px}.pk .ki{text-align:left}
.gulir{overflow-x:auto}.redup{color:#8b949e}.pos{color:#3fb950}.neg{color:#f85149}.kotak{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:14px 16px;margin:14px 0}.kotak h3{margin:0 0 6px;font-size:18px}.kotak li{margin:4px 0}</style>""",
         '<nav><a href="index.html">&#8962; beranda</a> · <a href="aturan.html">daftar aturan</a> · <a href="skor_baru.html">skor baru</a> · <a href="rapor.html">rapor ramalan</a></nav>',
         f'<h2 style="font-size:24px;margin:8px 0">Paket lengkap: jangka mana yang masuk akal</h2><p class="redup">Pilih, masuk, dan keluar diuji sebagai satu paket di enam jangka, sesudah biaya 0,4% per putaran, dibanding IHSG. Data sampai {D["sampai"]}.</p>',
         '<div class="kotak"><h3>Kesimpulan</h3><ul style="margin:4px 0 0 18px;padding:0">'
         '<li><b>Tidak ada pilihan saham yang terbukti mengalahkan pasar di semua ujian, pada jangka berapa pun.</b></li>'
         '<li><b>1 dan 5 hari: pasti berat.</b> Biaya memakan hasil di semua cara memilih.</li>'
         '<li><b>Fundamental kuat = rugi besar lebih jarang</b>, bukan untung lebih besar. Terhadap saham acak pada masa yang sama, rata-ratanya tidak lebih tinggi, tetapi 10% kasus terburuknya jauh lebih ringan.</li>'
         '<li><b>Keluar saat tutup di bawah MA200</b> (untuk saham yang dibeli di atas MA200) adalah satu-satunya aturan keluar yang membantu di semua ujian 3 dan 6 bulan.</li>'
         '<li><b>Target untung +20% merugikan</b>: memotong saham yang naik jauh. <b>Mencicil tidak menaikkan hasil</b>, hanya sedikit meredam ayunan.</li></ul></div>',
         '<div class="kotak"><h3>1. Memilih saham, uji 2019–2026</h3><div class="gulir"><table class="pk"><tr><th class="ki">Pegang</th><th>IHSG</th><th>Saham acak</th><th>Skor baru</th><th>Skor baru − IHSG</th><th>Menang dari IHSG</th><th>10% terburuk</th></tr>']
    for h in HS:
        x, s = a("ACAK", "uji", h), a("SKOR", "uji", h)
        o.append(f'<tr><td class="ki"><b>{NM[h]}</b></td><td>{p(s["ihsg"])}</td><td>{p(x["rata"])}</td><td>{p(s["rata"])}</td><td class="{w(s["selisih"])}">{p(s["selisih"])}</td><td>{100 * s["menang"]:.0f}%</td><td>{p(s["buruk10"])}</td></tr>')
    o.append('</table></div><p class="redup">Rata-rata per putaran, bersih biaya. Saham acak = 40 saham likuid menurut abjad. Rata-rata saham acak yang tinggi pada 6–12 bulan berasal dari sedikit saham yang naik ratusan persen.</p></div>')
    o.append('<div class="kotak"><h3>2. Fundamental kuat, sejak April 2025</h3><div class="gulir"><table class="pk"><tr><th class="ki">Pegang</th><th>IHSG</th><th>Fundamental kuat</th><th>Saham acak, masa sama</th><th>10% terburuk: kuat</th><th>10% terburuk: acak</th><th>Jendela terpisah</th></tr>')
    for h in HS[2:]:
        f, x = a("FUND", "uji", h), a("ACAK_masa_fund", "uji", h)
        if f and x:
            o.append(f'<tr><td class="ki"><b>{NM[h]}</b></td><td>{p(f["ihsg"])}</td><td>{p(f["rata"])}</td><td>{p(x["rata"])}</td><td>{p(f["buruk10"])}</td><td>{p(x["buruk10"])}</td><td>{max(1, round(f["neff"]))}</td></tr>')
    o.append('</table></div><p class="redup">Selisih besar terhadap IHSG di masa ini terutama karena saham-saham raksasa jatuh dalam; saham acak pun menang. Jendela yang benar-benar terpisah sangat sedikit, jadi ini petunjuk, bukan bukti. '
             'Angka lama "+13% di atas saham biasa" memakai saham yang likuid sekarang, sehingga cenderung terlalu bagus.</p></div>')
    o.append('<div class="kotak"><h3>3. Aturan keluar</h3><p class="redup">Perubahan terhadap "jual saat waktunya habis", pada empat ujian (saham acak dan skor baru, 2011–2018 dan 2019–2026). Membantu = hasil tidak turun dan 10% terburuk membaik di keempatnya.</p><div class="gulir"><table class="pk"><tr><th class="ki">Aturan</th><th>Pegang</th><th>Hasil rata-rata</th><th>10% terburuk</th><th>Ujian lolos</th></tr>')
    for k, nm in (("MA200", "Tutup di bawah MA200"), ("rugi10", "Rugi 10%"), ("rugi20", "Rugi 20%"), ("trailing20", "Turun 20% dari puncak"), ("target20/rugi10", "Untung 20% atau rugi 10%"), ("cicil", "Mencicil 3 kali")):
        for h in (63, 126, 250):
            t = []
            for n_ in ("ACAK", "SKOR"):
                for m in ("latih", "uji"):
                    x, y = a(n_, m, h), a(n_, m, h, "waktu", "cicil") if k == "cicil" else a(n_, m, h, k)
                    t.append((y["rata"] - x["rata"], y["buruk10"] - x["buruk10"]))
            r, b, n = sum(x for x, _ in t) / 4, sum(y for _, y in t) / 4, sum(x >= 0 and y > 0 for x, y in t)
            o.append(f'<tr><td class="ki">{f"<b>{nm}</b>" if h == 63 else ""}</td><td>{NM[h]}</td><td class="{w(r)}">{p(r)}</td><td class="{w(b)}">{p(b)}</td><td>{n}/4{" ✓" if n == 4 else ""}</td></tr>')
    o.append('</table></div><p class="redup">Pemicu = harga penutupan, jual di pembukaan besoknya. Saham yang terkunci di batas bawah dan tidak ada pembeli tidak tergambar, jadi kenyataannya bisa lebih buruk.</p></div>')
    o.append('<div class="kotak"><h3>Cara memakai menurut jangka</h3><div class="gulir"><table class="pk"><tr><th class="ki">Jangka</th><th class="ki">Menurut uji</th><th class="ki">Halaman yang dipakai</th></tr>'
             + "".join(f'<tr><td class="ki"><b>{x}</b></td><td class="ki">{y}</td><td class="ki">{z}</td></tr>' for x, y, z in (
                 ("1–5 hari", "Tidak dianjurkan oleh uji: kalah biaya.", '<a href="skor_baru.html">Skor baru</a>, hanya untuk memilih hari saat memang mau membeli atau menjual'),
                 ("1 bulan", "Setara IHSG; biaya masih terasa.", "sama"),
                 ("3–6 bulan", "Setara IHSG; keluar di bawah MA200 meredam rugi.", '<a href="penutupan.html#m200=T3&t1=1000&u=n2+">Yang baru turun menembus MA200</a>'),
                 ("12 bulan", "Biaya paling ringan; fundamental kuat meredam kasus terburuk.", '<a href="aturan.html">Daftar aturan</a>, <a href="rencana.html">Rencana</a>')))
             + '</table></div></div>')
    o.append('<p class="redup">Keterbatasan: saham yang sudah dihapus dari bursa tidak ada dalam data; dividen tidak dihitung di kedua sisi; selisih harga jual-beli belum dihitung. Alat belajar, bukan nasihat investasi; program ini bukan penasihat berlisensi.</p>')
    import ringkasan as RK
    open(os.path.join(FOLDER, "hasil", "paket.html"), "w", encoding="utf-8").write(RK.halaman("Paket lengkap semua jangka", "".join(o)))
    print("hasil/paket.html selesai.")


if __name__ == "__main__":
    main()

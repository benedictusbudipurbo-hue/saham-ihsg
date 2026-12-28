"""Kotak "Naik besar vs turun besar" di kartu (pengguna 24 Des 2026). FREKUENSI SEJARAH, bukan ramalan.

Saham likuid diurutkan menurut gejolak harian 60 hari lalu dibagi 5 tingkat (peringkat vol60 dari skor_baru.py -> hasil/gejolak_tingkat.json).
Tabel = berapa dari 100 kejadian berakhir >= +10% / <= -10% sesudah 20 hari bursa di tingkat itu (gejolak5.json, alat_uji/uji_gejolak5.py).
Dasar: PROTOKOL_naik_turun.txt: urutan risiko turun kuat (8/8 tahun) dan gejolak saja sama baiknya dengan rumus 25 ciri; arah naik tidak lolos.
"""
import glob, json, os
FOLDER = os.path.dirname(os.path.abspath(__file__)); HASIL = os.path.join(FOLDER, "hasil")
NAMA = ["paling tenang", "tenang", "sedang", "bergejolak", "paling bergejolak"]
r = lambda v: f"{100 * v:.0f}"


def sendiri(k):
    """porsi jendela 20 hari saham ini sendiri, 3 tahun terakhir"""
    import skor_baru as SB
    b = SB.muat([os.path.join(d, k + "_15th.json") for d in sorted(glob.glob(os.path.join(FOLDER, "cache", "20*")))[-2:]])
    c = [x["c"] for x in b][-770:]; y = [c[i + 20] / c[i] - 1 for i in range(len(c) - 20)]
    return (sum(v >= .1 for v in y) / len(y), sum(v <= -.1 for v in y) / len(y), len(y)) if len(y) >= 480 else None


def batang(nm, v, w, tebal=False):
    return (f'<div style="display:grid;grid-template-columns:152px 1fr 78px;gap:8px;align-items:center;margin:5px 0;font-size:14px"><span>{nm}</span>'
            f'<span style="background:#0d1117;border-radius:5px;height:14px;display:block"><i style="display:block;height:14px;border-radius:5px;background:{w};width:{min(100, 200 * v):.0f}%"></i></span>'
            f'<b style="text-align:right">{r(v)} dari 100</b></div>')


def kotak(tk, sg, own, U):
    M = U["2019-2026"]; g = M["tingkat"][tk]; a = '<div class="kotak" id="naikturun"><h3>Naik besar vs turun besar (20 hari bursa)</h3>'
    seb = g["turun"] / g["naik"]
    kal = ("Turun besar jauh lebih sering daripada naik besar." if seb >= 1.4 else "Turun besar sedikit lebih sering daripada naik besar." if seb > 1.1
           else "Naik besar dan turun besar hampir sama seringnya." if seb > .9 else "Turun besar sedikit lebih jarang daripada naik besar.")
    o = [a, f'<p>Gejolak harian saham ini {100 * sg:.1f}%'.replace(".", ",") + f', termasuk kelompok <b>{NAMA[tk]}</b> (tingkat {tk + 1} dari 5 di antara saham likuid). Saham lain di kelompok yang sama, 2019–2026:</p>',
         batang("Naik 10% atau lebih", g["naik"], "#3fb950"), batang("Turun 10% atau lebih", g["turun"], "#f85149"), f'<p><b>{kal}</b> Sisanya, {100 - round(100 * g["naik"]) - round(100 * g["turun"])} dari 100, bergerak kurang dari 10%.</p>']
    if own:
        o.append(f'<p class="redup">Saham ini sendiri, 3 tahun terakhir: naik ≥ 10% sebanyak {r(own[0])} dan turun ≥ 10% sebanyak {r(own[1])} dari 100 jendela 20 hari. Jendelanya saling tumpang tindih, jadi buktinya sedikit.</p>')
    o.append('<details><summary>Bandingkan semua tingkat gejolak</summary><div class="gulir"><table><tr><th style="text-align:left">Kelompok</th><th>Naik ≥ 10%</th><th>Turun ≥ 10%</th><th>Hasil tengah</th></tr>'
             + "".join(f'<tr{" class=ini" if i == tk else ""}><td>{NAMA[i]}</td><td>{r(q["naik"])}</td><td>{r(q["turun"])}</td><td>{100 * q["tengah"]:+.1f}%</td></tr>'.replace("-", "−").replace(".", ",") for i, q in enumerate(M["tingkat"]))
             + "</table></div></details>")
    o.append(f'<p class="redup">Ini catatan masa lalu, bukan ramalan untuk saham ini. Gunanya menentukan <b>jumlah beli</b>: makin sering turun besar, makin kecil porsinya. Dari {M["tanggal"]} tanggal, belum termasuk biaya dan saham yang sudah dihapus dari bursa.</p></div>')
    return "".join(o)


def main():
    J = json.load(open(os.path.join(HASIL, "gejolak_tingkat.json"))); U = json.load(open(os.path.join(FOLDER, "gejolak5.json"), encoding="utf-8")); n = kosong = 0
    import lonjakan as LJ
    from aturan_hari_ini import cache_terbaru
    ch = cache_terbaru(); lj = {x["k"]: x for x in LJ.hitung(ch, hari=1)[1]} if ch else {}
    import jam as JM
    try:
        jk, jl = JM.hitung(ch); jr = JM.rapor(jl)         # kemarin naik 5-20% tanpa lonjakan volume: pilih jam (putaran 75)
    except Exception as g:
        print("  jam beli/jual gagal", repr(g)); jk, jr = {}, ""
    import jatuh6 as J6
    try:
        T6 = J6.tingkat(J["l"])         # tingkat gejolak setahun (kotak "Risiko jatuh 6 bulan")
    except Exception as g:
        print("  risiko 6 bulan gagal", repr(g)); T6 = {}
    for p in glob.glob(os.path.join(HASIL, "emiten", "*.html")):
        h = open(p, encoding="utf-8").read()
        if "<!--NAIKTURUN-->" not in h:
            continue
        k = os.path.basename(p)[:-5]; x = J["l"].get(k)
        try:
            isi = kotak(x[0], x[1], sendiri(k), U) if x else ""
        except Exception as g:
            print("  gagal", k, repr(g)); isi = ""
        n += bool(isi); kosong += not isi
        isi += J6.kotak(*T6[k]) if k in T6 else ""
        if k in jk and k not in lj:
            isi = JM.kotak(jk[k], jr) + isi
        if k in lj:
            isi = LJ.kotak_kartu(lj[k]) + isi
        with open(p, "w", encoding="utf-8") as f:
            f.write(h.replace("<!--NAIKTURUN-->", isi))
    print(f"Naik besar vs turun besar: {n} kartu terisi, {kosong} tanpa tingkat gejolak (tidak likuid atau riwayat kurang), {len(lj)} baru melonjak, {len(T6)} dengan risiko 6 bulan, {len(jk)} dengan jam beli/jual.")
    try:
        import tahan3 as T3; T3.pasang(ch)         # tanda "dividen dan tenang" + filter Jelajah (putaran 77)
    except Exception as g:
        print("  pegang 3 tahun gagal", repr(g))
    try:
        import bendera as BM; BM.pasang(ch)        # jumlah bendera merah + filter Jelajah (putaran 83)
    except Exception as g:
        print("  bendera merah gagal", repr(g))
    try:
        import tertinggal as TG; TG.pasang(ch)        # tanda jangan beli saat pasar naik (putaran 129)
    except Exception as g:
        print("  tertinggal gagal", repr(g))
    try:
        import bintang as BT; BT.pasang(ch)        # jumlah tanda baik, filter Jelajah, arsip harian (putaran 87)
    except Exception as g:
        print("  tanda baik gagal", repr(g))
    try:
        import jarak as JP; JP.pasang(ch)         # jarak ke puncak + sejarah pemulihan (putaran 106)
    except Exception as g:
        print("  jarak ke puncak gagal", repr(g))
    try:
        import subprocess, sys                     # kluster terpisah "hidup tenang dari dividen": hidup_tenang/
        subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "hidup_tenang", "halaman.py")], check=True, timeout=300)
    except Exception as g:
        print("  hidup tenang gagal", repr(g))


if __name__ == "__main__":
    main()

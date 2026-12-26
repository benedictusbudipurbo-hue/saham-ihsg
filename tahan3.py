"""Tanda "dividen dan tenang" untuk pegangan 3 tahun (pengguna 26 Des 2026: "Ya, pasang"). FREKUENSI SEJARAH, bukan ramalan. Dasar: PROTOKOL_ciri3.txt (putaran 77).

Saham likuid (daftar gejolak_tingkat.json). dividen = membayar dalam 365 hari terakhir (cache/<tgl>/<KODE>_div.json dari dividen.py);
tenang = gejolak harian 250 hari di bawah nilai tengah saham likuid. Definisi DIKUNCI 26 Des 2026. TABEL = angka tetap uji BEI 2005-2023, pegang 3 tahun.
JANGAN tampilkan tanpa batasnya: kelompok terbaik pun rugi 45 dari 100 dan kebanyakan kalah dari IHSG.
Dipanggil naik_turun.py; `python tahan3.py` memasang ulang di kartu dan Jelajah yang sudah ada (pratinjau lokal).
"""
import glob, json, os, re, statistics as st
from datetime import date, timedelta
FOLDER = os.path.dirname(os.path.abspath(__file__)); HASIL = os.path.join(FOLDER, "hasil")
NAMA = {"dt": "dividen dan tenang", "t": "tenang, tanpa dividen", "d": "dividen, tetapi liar", "x": "tanpa dividen dan liar"}
TABEL = {"dt": (9, 45, "+8%", "+40%"), "t": (22, 53, "−3%", "+45%"), "d": (20, 56, "−9%", "+25%"), "x": (33, 64, "−27%", "+33%")}      # rugi >= 50%, rugi, nilai tengah, rata-rata


def kelompok(cache, kode):
    """{kode: (kelompok, tanggal dividen terakhir atau None)}; saham tanpa berkas dividen dilewati"""
    import jatuh6 as J6
    T = J6.tingkat(kode)
    if not T:
        return {}
    m = st.median(g for _, g in T.values()); O = {}
    akhir = [x["t"] for x in json.load(open(os.path.join(cache, "IHSG_15th.json"))) if x.get("c")][-1]; batas = (date.fromisoformat(akhir) - timedelta(days=365)).isoformat()
    for k, (_, g) in T.items():
        p = os.path.join(cache, k + "_div.json")
        if os.path.exists(p):
            D = [t for t, u in json.load(open(p, encoding="utf-8")) if u and t <= akhir]; dv = bool(D) and max(D) > batas
            O[k] = (("dt" if dv else "t") if g < m else "d" if dv else "x", max(D) if D else None)
    return O


def kotak(x):
    g, t = x; a = TABEL[g]; w = {"dt": "#3fb950", "x": "#f85149"}.get(g, "#d29922")
    dv = f"Dividen terakhir tercatat {t}." if t else "Belum ada dividen yang tercatat."
    return (f'<!--TAHAN3--><div class="kotak" id="tahan3"><h3>Bila dipegang 3 tahun</h3><p>Saham ini termasuk kelompok <b style="color:{w}">{NAMA[g]}</b>. {dv}</p>'
            f'<p>Dari 100 saham di kelompok ini, <b>{a[0]} rugi 50% atau lebih</b> setelah 3 tahun, dan {a[1]} rugi (BEI 2005–2023, dividen ditanam lagi).</p>'
            '<details><summary>Bandingkan keempat kelompok</summary><div class="gulir"><table><tr><th style="text-align:left">Saat dibeli</th><th>Rugi ≥ 50%</th><th>Rugi</th><th>Nilai tengah</th><th>Rata-rata</th></tr>'
            + "".join(f'<tr{" class=ini" if q == g else ""}><td>{NAMA[q]}</td>' + "".join(f"<td>{v}</td>" for v in TABEL[q]) + "</tr>" for q in NAMA) + "</table></div></details>"
            '<p class="redup">Gunanya mengenali risiko rugi besar, bukan mencari untung besar: hanya 37–39 dari 100 saham berciri dividen atau tenang yang mengalahkan IHSG. Dividen bisa dihentikan dan saham tenang bisa berubah liar. '
            'Catatan masa lalu, bukan ramalan. Bukan saran. <a href="../pembanding.html#ciri3">Buktinya</a></p></div><!--/TAHAN3-->')


def pasang(cache):
    O = kelompok(cache, json.load(open(os.path.join(HASIL, "gejolak_tingkat.json")))["l"]); n = lc = 0
    for p in glob.glob(os.path.join(HASIL, "emiten", "*.html")):
        k = os.path.basename(p)[:-5]; h = open(p, encoding="utf-8", newline="").read()
        if k == "index":
            a = h.find("<script>var DATA="); z = h.find(";</script>", a)
            if a < 0 or z < 0:
                continue
            a += len("<script>var DATA="); D = json.loads(h[a:z])
            for d in D: d["t3"] = O[d["k"]][0] if d["k"] in O else None
            b = h[:a] + json.dumps(D, ensure_ascii=False).replace("</", "<\\/") + h[z:]
        else:
            b = re.sub(r"<!--TAHAN3-->.*?<!--/TAHAN3-->|<!--TAHAN3L-->.*?<!--/TAHAN3L-->", "", h, flags=re.S)
            if k in O:
                isi = kotak(O[k])
                if "<!--/JATUH6-->" in b: b = b.replace("<!--/JATUH6-->", "<!--/JATUH6-->" + isi, 1); n += 1
                if O[k][0] == "dt":         # tanda di kepala kartu, tepat di bawah nama perusahaan
                    b, i = re.subn(r'(<div class="redup">[^<]+ · [^<]+</div>)', lambda m: m.group(1) + "<!--TAHAN3L--><a href='#tahan3' title='Lebih jarang rugi besar dalam 3 tahun menurut uji; bukan saran' style='display:inline-block;margin:6px 6px 0 0;padding:3px 10px;border-radius:12px;background:#152a3a;color:#79c0ff;border:1px solid #1f6feb;font-size:12px;text-decoration:none'>🛡 Dividen dan tenang</a><!--/TAHAN3L-->", b, count=1); lc += i
        if b != h:
            with open(p, "w", encoding="utf-8", newline="") as f: f.write(b)
    c = {g: sum(x[0] == g for x in O.values()) for g in NAMA}; print(f"Pegang 3 tahun: {n} kartu, {lc} tanda dividen dan tenang; {c}")


if __name__ == "__main__":
    from aturan_hari_ini import cache_terbaru
    pasang(cache_terbaru())

"""
RENCANA TRANSAKSI: target dulu atau stop dulu, jumlah lot, biaya (pengguna 21 Des 2026, ide dari "Time Machine"
video day-trader-skill; kode ditulis sendiri, tidak ada yang diambil dari repo itu, dan TIDAK ADA pengirim order).

Halaman hasil/rencana.html menghitung di browser (rencana_isi.html), datanya hasil/rencana/<KODE>.json dari sini:
  - Simulasi 10.000 jalan: hari-hari 60 bursa terakhir (gap, tinggi, rendah, tutup) diambil acak, arah rata-rata
    DIHILANGKAN supaya tren kemarin tidak dianggap berlanjut. Stop & target di hari yang sama = stop.
  - Sejarah: harga masuk tiap hari selama 3 tahun terakhir dengan jarak stop/target yang sama.
  - Lot = batas rugi / rugi bersih per lembar (termasuk biaya dan 1 fraksi selip di stop).
Uji 21 Des 2026 (protokol ditulis dulu; 8.057 titik per tatanan 2019-2026, horizon 20 hari): 60 hari dipilih atas 250 hari dari data
< 2019; selisih ramalan vs nyata paling besar 3,5 poin (stop), 3,2 poin (target) -> COCOK di rata-rata. Tetapi ramalan yang
ekstrem berlebihan (ramalan target 64% -> nyata 48%). Horizon lain belum diuji. Angka uji = konstanta di rencana_isi.html.
Aturan day trading di video itu (tembus rentang 15 menit pertama) diuji di 100 saham BEI teramai, 57 hari: rata-rata
-0,18% kotor (t -4,1), -0,58% bersih -> TIDAK dipakai.
Alat belajar, bukan nasihat investasi.
"""
import glob
import json
import os

import keluar as K
import ringkasan as RK
import uji_backtest as U

FOLDER = os.path.dirname(os.path.abspath(__file__))
HASIL = os.path.join(FOLDER, "hasil")
BAR = 751           # 3 tahun bursa + 1 penutupan awal


def jelajah():
    """Label fundamental/sinyal/nama yang sudah dihitung modul lain, supaya tidak ada dua versi angka."""
    p = os.path.join(HASIL, "emiten", "index.html")
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8") as f:
        s = f.read()
    a = s.find("<script>var DATA=")
    b = s.find(";</script>", a)
    return {d["k"]: d for d in json.loads(s[a + len("<script>var DATA="):b])} if 0 <= a < b else {}


def bersih(b):
    """[[buka, tinggi, rendah, tutup], ...] rapi: bar tanpa harga dibuang, tinggi/rendah memuat buka dan tutup."""
    o = []
    for x in b:
        c = x.get("c")
        if not c:
            continue
        bk = x.get("o") or c
        o.append([round(v, 2) for v in (bk, max(x.get("h") or c, bk, c), min(x.get("l") or c, bk, c), c)])
    return o[-BAR:]


def kotak(k):
    return (f'<div class="kotak" id="rencana"><h4>Target dulu atau stop dulu?</h4><p>Hitung peluangnya untuk harga beli, stop dan target '
            f'pilihan Anda, lengkap dengan biaya dan jumlah lot.</p><p><a href="../rencana.html#{k}" style="color:#58a6ff;font-weight:600">'
            f'Buka rencana transaksi {k} &#8594;</a></p></div>')


def main():
    cache = U.folder_cache()
    tujuan = os.path.join(HASIL, "rencana")
    os.makedirs(tujuan, exist_ok=True)
    info = jelajah()
    kartu = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(HASIL, "emiten", "*.html")) if not p.endswith("index.html")}
    daftar, n, tgl = [], 0, ""
    for k in sorted(kartu):
        try:
            b = U.muat(cache, k)
            m, d = K.ukur(b), info.get(k, {})
            xs = bersih(b)
        except Exception as ex:
            print(f"  {k}: gagal ({ex})")
            continue
        if len(xs) < 121 or not m:
            continue
        diam = sum(1 for i in range(len(xs) - 60, len(xs)) if xs[i][3] == xs[i - 1][3]) / 60
        t = max(x["t"] for x in b if x.get("c")).isoformat()
        tgl = max(tgl, t)
        with open(os.path.join(tujuan, k + ".json"), "w", encoding="utf-8") as f:
            json.dump({"k": k, "n": d.get("n", ""), "t": t, "fl": d.get("fl"), "sg": d.get("sg"), "med": round(m["med"]),
                       "aman": round(K.PARTISIPASI * K.HARI_KELUAR * m["med"]), "sig": round(m["sig"], 5), "diam": round(diam, 2),
                       "b": xs}, f, separators=(",", ":"), ensure_ascii=False)
        daftar.append(k)
        with open(kartu[k], encoding="utf-8") as f:
            s = f.read()
        if "<!--RENCANA-->" in s:
            with open(kartu[k], "w", encoding="utf-8") as f:
                f.write(s.replace("<!--RENCANA-->", kotak(k)))
            n += 1
    with open(os.path.join(FOLDER, "rencana_isi.html"), encoding="utf-8") as f:
        isi = f.read()
    isi = isi.replace("/*KODE*/[]", json.dumps(daftar)).replace("<!--OPSI-->", "".join(f'<option value="{k}">' for k in daftar))
    with open(os.path.join(HASIL, "rencana.html"), "w", encoding="utf-8") as f:
        f.write(RK.halaman("Rencana transaksi", isi))
    print(f"hasil/rencana.html: {len(daftar)} saham, data {tgl}, tautan ditempel ke {n} kartu.")


if __name__ == "__main__":
    main()

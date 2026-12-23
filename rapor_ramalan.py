"""RAPOR RAMALAN (pengguna 22 Des 2026: "uji data saham kemarin dengan penutupan hari ini, berapa persen keakuratannya, beri time frame").

Label yang dikunci di arsip_penutupan/<tgl>.json (dan kolom tambahan di arsip_penutupan/tambahan/kolom_baru.json) dicocokkan dengan
harga SESUDAH tanggal itu, per jenis ramalan pada jangka waktunya sendiri. Setiap persen tepat selalu disandingkan dengan pembanding
(tebakan biasa pada tanggal yang sama), karena "tepat 55%" tidak berarti apa-apa kalau hari itu 55% saham memang naik.

  - Skor teknikal harian (tk: KUAT/CENDERUNG NAIK, NETRAL, CENDERUNG/KUAT TURUN): 1, 5, 20 hari bursa.
      tepat arah = label naik & harga naik / label turun & harga turun; tepat relatif = label naik & mengalahkan median semua saham.
  - Tembus MA50/MA200 "±1 hari" dan "±2 hari" (a5/a2: N1 T1 N2 T2): tepat bila harga tutup sudah di sisi lain garis pada hari ke-1 / ke-2.
      pembanding = semua saham di bawah (atas) garis yang ternyata menembus dalam waktu yang sama.
  - Kecenderungan 20 hari (kc huruf pertama N/T): 20 hari berikutnya searah?
  - Arah harga 3 bulan (ha) dan sinyal aturan (sg) / fundamental (fl): jangka 63 hari dan 12 bulan; sebelum matang ditampilkan
      hasil sementara relatif terhadap saham biasa, dengan tanggal matangnya.
Harga sesudahnya dari cache 15 tahun (berkas tiap saham yang tanggal terakhirnya paling baru). Halaman: hasil/rapor.html.
Alat belajar, bukan nasihat investasi.
"""
import bisect
import glob
import html
import json
import os
import statistics
from datetime import date, datetime, timedelta

FOLDER = os.path.dirname(os.path.abspath(__file__))
HASIL = os.path.join(FOLDER, "hasil")
e = html.escape


def arsip():
    """{tgl: {kode: {kolom: nilai}}} hanya arsip final; kolom tambahan digabung."""
    tam = {}
    p = os.path.join(FOLDER, "arsip_penutupan", "tambahan", "kolom_baru.json")
    if os.path.exists(p):
        tam = json.load(open(p, encoding="utf-8"))
    BARU = ["kc", "m5", "a5", "t5", "n5", "a2", "t2", "n2"]
    out = {}
    for f in sorted(glob.glob(os.path.join(FOLDER, "arsip_penutupan", "20*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        if not d.get("final"):
            continue
        K = d["kolom"]
        rows = {}
        for b in d["baris"]:
            x = dict(zip(K, b))
            for c, v in zip(BARU, tam.get(d["t"], {}).get(x["k"], [])):
                x.setdefault(c, v)
            rows[x["k"]] = x
        out[d["t"]] = rows
    return out


def harga_cache():
    """{kode: (tanggal[], tutup[])} dari berkas *_15th.json yang paling baru per saham."""
    terbaik = {}
    for d in sorted(glob.glob(os.path.join(FOLDER, "cache", "20*")))[-2:]:      # dua hari terakhir cukup (unduhan pagi kadang tertinggal)
        for p in glob.glob(os.path.join(d, "*_15th.json")):
            k = os.path.basename(p)[:-10]
            try:
                b = [x for x in json.load(open(p)) if x.get("c")]
                unduh = datetime.fromtimestamp(os.path.getmtime(p))
            except Exception:
                continue
            # bar hari ini yang diunduh sebelum 16:45 WIB = harga SIANG, bukan penutupan: jangan dipakai menilai
            # (22 Des 2026: rapor sempat menilai label 21 Des dengan harga pukul 11.15 dan dilaporkan sebagai penutupan)
            while b and b[-1]["t"] >= unduh.date().isoformat() and (unduh.hour, unduh.minute) < (16, 45):
                b.pop()
            if b and (k not in terbaik or b[-1]["t"] >= terbaik[k][0][-1]):
                terbaik[k] = ([x["t"] for x in b], [x["c"] for x in b])
    return terbaik


_PS = {}


def ma(c, j, n):
    """rata-rata n tutup sampai j; jumlah kumulatif disimpan per deret (cepat)."""
    ps = _PS.get(id(c))
    if ps is None:
        ps = [0.0]
        for v in c:
            ps.append(ps[-1] + v)
        _PS[id(c)] = ps
    return (ps[j + 1] - ps[j + 1 - n]) / n if j >= n - 1 else None


def main():
    A = arsip()
    H = harga_cache()
    hari_ihsg = H.get("IHSG", ([], []))[0]
    tgl_akhir = max((t[-1] for t, _ in H.values() if t), default="")

    def maju(k, t, h):
        """gerak tutup hari t -> h hari bursa sesudahnya (None bila belum ada)."""
        x = H.get(k)
        if not x:
            return None
        T, C = x
        i = bisect.bisect_left(T, t)
        if i >= len(T) or T[i] != t or i + h >= len(T):
            return None
        return C[i + h] / C[i] - 1

    hasil = {}

    def catat(jenis, h, t, tepat, pemb):
        r = hasil.setdefault((jenis, h), {"n": 0, "tepat": 0, "pemb": [], "tgl": set(), "per_tgl": {}, "pemb_tgl": {}})
        r["n"] += 1; r["tepat"] += tepat; r["tgl"].add(t)
        if pemb is not None:
            r["pemb"].append(pemb); r["pemb_tgl"][t] = pemb
        pt = r["per_tgl"].setdefault(t, [0, 0]); pt[0] += 1; pt[1] += tepat

    for t, rows in A.items():
        for h in (1, 5, 20, 63, 250):
            g = {k: maju(k, t, h) for k in rows}
            g = {k: v for k, v in g.items() if v is not None}
            if len(g) < 50:
                continue
            med = statistics.median(g.values())
            naik_semua = sum(v > 0 for v in g.values()) / len(g)
            turun_semua = sum(v < 0 for v in g.values()) / len(g)       # banyak saham tidak bergerak: turun != 1 - naik
            atas_med = sum(v > med for v in g.values()) / len(g)
            bawah_med = sum(v < med for v in g.values()) / len(g)
            for k, v in g.items():
                x = rows[k]
                tk = x.get("tk") or ""
                if tk and h in (1, 5, 20):
                    if "NAIK" in tk:
                        catat("tk_naik", h, t, v > 0, naik_semua); catat("tk_naik_rel", h, t, v > med, atas_med)
                    elif "TURUN" in tk:
                        catat("tk_turun", h, t, v < 0, turun_semua); catat("tk_turun_rel", h, t, v < med, bawah_med)
                kc = (x.get("kc") or "??")[0]
                if h == 20 and kc in "NT":
                    catat("kc", h, t, (v > 0) if kc == "N" else (v < 0), naik_semua if kc == "N" else turun_semua)
                ha = x.get("ha") or ""
                if h == 63 and ha:
                    if "naik" in ha:
                        catat("ha_naik", h, t, v > med, atas_med)
                    elif "turun" in ha:
                        catat("ha_turun", h, t, v < med, bawah_med)
                if h in (63, 250) and x.get("sg"):
                    sg = x["sg"]
                    if sg.startswith("BELI"):
                        catat("sg_beli", h, t, v > med, atas_med)
                    elif sg.startswith("JUAL"):
                        catat("sg_jual", h, t, v < med, bawah_med)
        # tembus MA ±1/±2 hari
        for k, x in rows.items():
            for kol, n in (("a5", 50), ("a2", 200)):
                tanda = x.get(kol)
                if tanda not in ("N1", "T1", "N2", "T2") or k not in H:
                    continue
                T, C = H[k]
                i = bisect.bisect_left(T, t)
                if i >= len(T) or T[i] != t:
                    continue
                hh = int(tanda[1])
                if i + hh >= len(T):
                    continue
                naik = tanda[0] == "N"
                kena = any((C[j] > ma(C, j, n)) if naik else (C[j] < ma(C, j, n)) for j in range(i + 1, i + hh + 1) if ma(C, j, n))
                catat(f"tembus{n}_{tanda}", hh, t, kena, None)
        # pembanding tembus: semua saham di sisi itu yang menembus dalam 1 / 2 hari
        for n in (50, 200):
            for hh in (1, 2):
                for naik in (True, False):
                    tot = kena = 0
                    for k in rows:
                        if k not in H:
                            continue
                        T, C = H[k]
                        i = bisect.bisect_left(T, t)
                        if i >= len(T) or T[i] != t or i + hh >= len(T) or not ma(C, i, n):
                            continue
                        di_bawah = C[i] < ma(C, i, n)
                        if di_bawah != naik:
                            continue
                        tot += 1
                        kena += any((C[j] > ma(C, j, n)) if naik else (C[j] < ma(C, j, n)) for j in range(i + 1, i + hh + 1) if ma(C, j, n))
                    if tot:
                        hasil.setdefault(("pemb_tembus", n, hh, naik), []).append(kena / tot)

    # ---------------------------------------------------------------- halaman
    def pc(x, d=0):
        return "–" if x is None else f"{100 * x:.{d}f}".replace(".", ",") + "%"
    NAMA = [
        ("tk_naik", "Skor teknikal harian: label NAIK → harga naik", (1, 5, 20), "arah mutlak; pembanding = porsi semua saham yang naik"),
        ("tk_naik_rel", "Skor teknikal harian: label NAIK → mengalahkan median semua saham", (1, 5, 20), "relatif; pembanding = porsi saham di atas median"),
        ("tk_turun", "Skor teknikal harian: label TURUN → harga turun", (1, 5, 20), "arah mutlak; pembanding = porsi semua saham yang turun"),
        ("tk_turun_rel", "Skor teknikal harian: label TURUN → kalah dari median", (1, 5, 20), "relatif; pembanding = porsi saham di bawah median"),
        ("tembus50_N1", "Bisa tembus naik MA50 ±1 hari", (1,), "pembanding = saham di bawah MA50 yang tembus naik besoknya"),
        ("tembus50_T1", "Bisa tembus turun MA50 ±1 hari", (1,), "pembanding = saham di atas MA50 yang tembus turun besoknya"),
        ("tembus50_N2", "Bisa tembus naik MA50 ±2 hari", (2,), "pembanding sama, 2 hari"),
        ("tembus50_T2", "Bisa tembus turun MA50 ±2 hari", (2,), "pembanding sama, 2 hari"),
        ("tembus200_N1", "Bisa tembus naik MA200 ±1 hari", (1,), "pembanding = saham di bawah MA200 yang tembus naik besoknya"),
        ("tembus200_T1", "Bisa tembus turun MA200 ±1 hari", (1,), "pembanding = saham di atas MA200 yang tembus turun besoknya"),
        ("kc", "Kecenderungan 20 hari (N/T) berlanjut 20 hari", (20,), "pembanding = porsi semua saham yang searah"),
        ("ha_naik", "Arah harga 3 bulan: cenderung naik → mengalahkan median", (63,), "relatif; pembanding = porsi saham di atas/bawah median"),
        ("ha_turun", "Arah harga 3 bulan: cenderung turun → kalah dari median", (63,), "relatif; pembanding = porsi saham di atas/bawah median"),
        ("sg_beli", "Sinyal BELI bertahap → mengalahkan median", (63, 250), "relatif; jangka uji 12 bulan"),
        ("sg_jual", "Sinyal JUAL / hindari → kalah dari median", (63, 250), "relatif; jangka uji 12 bulan"),
    ]
    pemb_tembus = {}
    for kk, v in hasil.items():
        if isinstance(kk, tuple) and kk and kk[0] == "pemb_tembus":
            pemb_tembus[kk[1:]] = statistics.mean(v)

    tgl_label = sorted(t for t, rows in A.items() if any(x.get("tk") for x in rows.values()))
    tgl_semua = sorted(A)
    awal_label = tgl_label[0] if tgl_label else None

    def matang(t0, h):
        """perkiraan tanggal hasil pertama (hari bursa ≈ hari kerja)."""
        if not t0:
            return "–"
        d = date.fromisoformat(t0); n = 0
        while n < h:
            d += timedelta(days=1)
            if d.weekday() < 5:
                n += 1
        return d.isoformat()

    gaya = """<style>.rp td,.rp th{padding:6px 8px;border-bottom:1px solid #30363d;text-align:right;font-size:13px}.rp .ki{text-align:left}
.rp{border-collapse:collapse;width:100%}.gulir{overflow-x:auto}.pos{color:#3fb950}.neg{color:#f85149}.redup{color:#8b949e}
.kotak{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:14px 16px;margin:14px 0}.kotak h3{margin:0 0 6px;font-size:18px}
@media(max-width:640px){.rp tr:first-child{display:none}.rp tr{display:block;border-bottom:1px solid #30363d;padding:6px 0}
.rp td{display:inline-block;border:0;padding:2px 10px 2px 0;text-align:left}.rp td.ki{display:block}.rp td[data-l]::before{content:attr(data-l) " ";color:#8b949e;font-size:11px}}</style>"""
    o = [gaya, '<nav><a href="index.html">&#8962; beranda</a> · <a href="petunjuk.html">cara pakai</a> · <a href="aturan.html">daftar aturan</a></nav>',
         '<h2 style="font-size:24px;margin:8px 0">Rapor ramalan: seberapa tepat, pada jangka berapa</h2>',
         f'<p class="redup">Label dikunci tiap sore di arsip penutupan, lalu dicocokkan dengan harga sesudahnya. Harga sampai {e(tgl_akhir)}. '
         f'Label skor teknikal, sinyal dan arah 3 bulan tercatat sejak {e(awal_label or "–")}; tanda tembus MA dan kecenderungan sejak {e(tgl_semua[0] if tgl_semua else "–")} '
         '(dihitung dari harga, bisa dinilai mundur). <b>Tepat</b> selalu dibandingkan dengan <b>pembanding</b> = tebakan biasa pada tanggal yang sama: '
         'ramalan baru berguna bila jelas di atas pembandingnya, dengan banyak tanggal.</p>']

    # kemarin -> hari ini
    if len(tgl_semua) >= 1:
        t_kem = None
        for t in reversed(tgl_label):
            if hasil.get(("tk_naik", 1)) and t in hasil[("tk_naik", 1)]["per_tgl"]:
                t_kem = t; break
        if t_kem:
            o.append(f'<div class="kotak"><h3>Kemarin → hari ini (label {e(t_kem)}, dinilai 1 hari bursa sesudahnya)</h3><div class="gulir"><table class="rp">'
                     '<tr><th class="ki">Ramalan</th><th>Dinilai</th><th>Tepat</th><th>Pembanding</th></tr>')
            for kd, nm, _, _ in NAMA:
                r = hasil.get((kd, int(kd[-1]) if kd.startswith("tembus") else 1))
                if not r or t_kem not in r["per_tgl"]:
                    continue
                n_, tp = r["per_tgl"][t_kem]
                if kd.startswith("tembus"):
                    pb = pemb_tembus.get((int(kd[6:].split("_")[0]), int(kd[-1]), kd[-2] == "N"))
                else:
                    pb = r["pemb_tgl"].get(t_kem)
                o.append(f'<tr><td class="ki">{e(nm)}</td><td data-l="Dinilai">{n_} saham</td><td data-l="Tepat"><b>{pc(tp / n_)}</b></td><td data-l="Pembanding" class="redup">{pc(pb)}</td></tr>')
            o.append('</table></div><p class="redup">Satu hari bursa sangat sedikit dan dipengaruhi suasana pasar hari itu; lihat tabel di bawah yang mengumpulkan semua tanggal.</p></div>')

    try:        # skor baru (skor_baru.py jalan sebelum ini)
        sb = json.load(open(os.path.join(HASIL, "skor_baru.json")))
        o.append('<div class="kotak"><h3>Skor baru (pengganti skor teknikal, saham likuid)</h3><div class="gulir"><table class="rp"><tr><th class="ki">Jangka</th><th>Hari dinilai</th><th>20% teratas unggul</th><th>Pembanding</th><th>20% terbawah tertinggal</th><th>Pembanding</th></tr>'
                 + "".join(f'<tr><td class="ki">{h} hari bursa</td><td data-l="Hari">{r["tgl"]}</td><td data-l="Teratas"><b>{pc(r["atas"])}</b></td><td data-l="Pembanding" class="redup">{pc(r["atas_biasa"])}</td><td data-l="Terbawah"><b>{pc(r["bawah"])}</b></td><td data-l="Pembanding" class="redup">{pc(r["bawah_biasa"])}</td></tr>' for h, r in sb["nyata"].items() if r)
                 + '</table></div><p class="redup">Rumusnya dibekukan dari data 2011–2018, jadi hari-hari terakhir ini bisa dinilai mundur. Rincian: <a href="skor_baru.html">halaman Skor baru</a>.</p></div>')
    except Exception:
        pass

    o.append('<div class="kotak"><h3>Semua ramalan menurut jangka waktu</h3><div class="gulir"><table class="rp"><tr><th class="ki">Ramalan</th><th>Jangka</th>'
             '<th>Tanggal dinilai</th><th>Kejadian</th><th>Tepat</th><th>Pembanding</th><th>Selisih</th><th class="ki">Catatan</th></tr>')
    for kd, nm, hs, ket in NAMA:
        for h in hs:
            r = hasil.get((kd, h))
            jk = f"{h} hari bursa" if h < 63 else ("3 bulan" if h == 63 else "12 bulan")
            if not r or not r["n"]:
                t0 = awal_label if kd[:2] in ("tk", "ha", "sg") else (tgl_semua[0] if tgl_semua else None)
                o.append(f'<tr><td class="ki">{e(nm)}</td><td data-l="Jangka">{jk}</td><td colspan="5" class="redup">belum bisa dinilai: hasil pertama ±{e(matang(t0, h))}</td><td class="ki redup">{e(ket)}</td></tr>')
                continue
            if kd.startswith("tembus"):
                pb = pemb_tembus.get((int(kd[6:].split("_")[0]), h, kd.split("_")[1][0] == "N"))
            else:
                pb = statistics.mean(r["pemb"]) if r["pemb"] else None
            tp = r["tepat"] / r["n"]
            sel = None if pb is None else tp - pb
            o.append(f'<tr><td class="ki">{e(nm)}</td><td data-l="Jangka">{jk}</td><td data-l="Tanggal">{len(r["tgl"])}</td><td data-l="Kejadian">{r["n"]}</td>'
                     f'<td data-l="Tepat"><b>{pc(tp)}</b></td><td data-l="Pembanding" class="redup">{pc(pb)}</td>'
                     f'<td data-l="Selisih" class="{"pos" if (sel or 0) > 0.02 else "neg" if (sel or 0) < -0.02 else ""}">{"–" if sel is None else ("+" if sel >= 0 else "−") + pc(abs(sel))}</td>'
                     f'<td class="ki redup" style="font-size:12px">{e(ket)}{"; terlalu sedikit tanggal" if len(r["tgl"]) < 20 else ""}</td></tr>')
    o.append('</table></div><p class="redup">Selisih hijau = lebih baik dari tebakan biasa lebih dari 2 poin. Dengan sedikit tanggal, selisih bisa kebetulan '
             '(satu hari pasar naik serentak membuat semua label "naik" tampak benar). Uji 15 tahun sebelumnya: skor teknikal harian ±50% (setara tebakan), '
             'tembus ±1 hari benar ±30% besoknya (pembanding 3–7%), arah 3 bulan hampir setara tebakan, fundamental kuat 12 bulan median +13% di atas saham biasa.</p></div>')
    o.append('<div class="kotak"><h3>Rapor nyata lain</h3><ul style="margin:4px 0 0 18px;padding:0">'
             '<li><a href="rebound.html">Rebound</a>: tiap status jenuh dicatat dan dinilai 5/10/20 hari (rebound_riwayat.csv).</li>'
             '<li>Skenario 3 bulan (target dulu atau batas bawah dulu) dinilai otomatis di laporan harian (skenario_riwayat.csv).</li>'
             '<li><a href="pola.html">Pola 15 tahun</a>: status tiap pola diuji ulang tiap bulan.</li></ul></div>')
    o.append('<p class="redup">Alat belajar, bukan nasihat investasi. Saya (program ini) bukan penasihat berlisensi.</p>')
    import ringkasan as RK
    with open(os.path.join(HASIL, "rapor.html"), "w", encoding="utf-8") as f:
        f.write(RK.halaman("Rapor ramalan", "".join(o)))
    ring = {f"{k[0]}|{k[1]}": {"n": v["n"], "tepat": v["tepat"] / v["n"], "tanggal": len(v["tgl"])}
            for k, v in hasil.items() if isinstance(v, dict) and v.get("n")}
    json.dump({"harga_sampai": tgl_akhir, "hasil": ring, "pemb_tembus": {str(k): v for k, v in pemb_tembus.items()}},
              open(os.path.join(HASIL, "rapor.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"Rapor ramalan: harga sampai {tgl_akhir}, {len(ring)} jenis x jangka dinilai.")


if __name__ == "__main__":
    main()

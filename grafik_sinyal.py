"""
GRAFIK + SINYAL (pengguna 21 Des 2026: "sayang anda tidak bisa menampilkan chart saham berikut sinyal yang berhubungan").
Kotak <!--SINYAL_GRAFIK--> di tiap kartu (puncak.sekilas): candle, MA50/MA200, volume, dan tanda sinyal tepat di tanggal kejadiannya.
Gambarnya dibuat grafik_sinyal.js di HP/laptop (bisa diketuk, ganti rentang, sembunyikan jenis sinyal).

ATURAN JUJUR: tiap tanda hanya memakai data sampai penutupan hari itu, dengan rumus yang sama dengan modul asalnya:
  MA50/MA200 = penutupan.py, jenuh jual/beli = rebound.py, tertinggi/terendah 52 minggu + volume >= 3x = penutupan.hitung,
  ex-dividen = dividen.py, sinyal alat (BELI/TAHAN/JUAL) = HANYA catatan arsip_penutupan (sejak 21 Des 2026, tidak dikarang mundur).
Jalan sesudah penutupan.py. Alat belajar, bukan nasihat investasi.
"""
import bisect
import json
import math
import os
import shutil

import dividen as D
import penutupan as PN
import rebound as R
import uji_backtest as U

FOLDER = os.path.dirname(os.path.abspath(__file__))
EMITEN = os.path.join(FOLDER, "hasil", "emiten")
BAR = 500                # ±2 tahun
JEDA = 20                # tertinggi/terendah dan jenuh: tanda ulang paling cepat sesudah sekian hari bursa


def bollinger(b):
    """Pita Bollinger 20 hari +-2 simpangan baku (populasi) + status menyempit (pengguna 22 Des 2026: "bollinger menyempit dan datar lalu
    tembus" dipakai sebagai clue). Menyempit pada hari j = lebar (atas-bawah)/MA20 di 10% tersempit dari 120 hari terakhir (termasuk j).
    Tembus = tutup keluar pita dengan hari menyempit di 5 hari sebelumnya. Definisi = PROTOKOL uji 22 Des (lihat UJI_SQUEEZE); jangan disetel."""
    import bisect as bs
    n = len(b)
    c = [x["c"] for x in b]
    up, lo, ma, sq, ws = [None] * n, [None] * n, [None] * n, [False] * n, [None] * n
    s1 = s2 = 0.0
    win = []
    for i in range(n):
        s1 += c[i]
        s2 += c[i] * c[i]
        if i >= 20:
            s1 -= c[i - 20]
            s2 -= c[i - 20] ** 2
        if i < 19:
            continue
        m = s1 / 20
        sd = math.sqrt(max(s2 / 20 - m * m, 0))
        ma[i], up[i], lo[i] = m, m + 2 * sd, m - 2 * sd
        w = ws[i] = 4 * sd / m if m else 0
        bs.insort(win, w)
        if i - 120 >= 19:
            win.pop(bs.bisect_left(win, ws[i - 120]))
        if len(win) >= 120:
            sq[i] = w <= win[int(0.1 * (len(win) - 1))]
    return up, lo, ma, sq


def sinyal(b, panik, div, alat):
    """[[nomor bar, kode], ...] untuk BAR hari terakhir."""
    n = len(b)
    mulai = max(1, n - BAR)
    out = []
    P = [0]
    for x in b:
        P.append(P[-1] + x["c"])
    for m, nama in ((50, "a"), (200, "b")):
        atas = lambda i: b[i]["c"] / ((P[i + 1] - P[i + 1 - m]) / m) - 1 > 0
        for i in range(max(mulai, m), n):
            if atas(i) != atas(i - 1):
                out.append([i, nama + ("n" if atas(i) else "t")])
    akhir = {}
    for i in range(max(mulai, 200), n):
        h = PN.hitung(b, i) if b[i]["v"] else {"e": ""}
        for huruf in "TR":
            if huruf in h["e"]:
                if i - akhir.get(huruf, -99) > JEDA:
                    out.append([i, huruf])
                akhir[huruf] = i            # selama rekor terus berlanjut tidak ditandai lagi
        if "V" in h["e"]:
            out.append([i, "V"])
    up, lo, _, sq = bollinger(b)
    for i in range(mulai, n):
        if up[i] is None or not any(sq[i - 5:i]):
            continue
        arah = "Qa" if b[i]["c"] > up[i] else "Qb" if b[i]["c"] < lo[i] else None
        if arah and i - akhir.get(arah, -99) >= 10:
            out.append([i, arah])
            akhir[arah] = i
    awal = max(0, n - BAR - 300)
    for i, x in enumerate(R.fitur(b[awal:]), awal):
        if not x or i < mulai or not x["v"]:
            continue
        st = R.status(x)
        if st and i - akhir.get(st, -99) > R.JEDA:
            x["panik"] = panik.get(x["t"], 0) < R.PANIK_IHSG
            out.append([i, {"kuat": "K%d" % R.skor(x), "jenuh": "J", "beli": "B"}[st]])
            akhir[st] = i
    tgl = [x["t"].isoformat() for x in b]
    for t, rp in div:
        i = bisect.bisect_left(tgl, t)      # ex-date pada hari libur -> hari bursa berikutnya
        if mulai <= i < n:
            out.append([i, "D", round(rp, 2)])
    for t, dari, ke in alat:
        i = bisect.bisect_left(tgl, t)
        if mulai <= i < n and tgl[i] == t:
            out.append([i, "S", dari, ke])
    return sorted(out, key=lambda x: x[0]), mulai


def sinyal_alat():
    """{kode: [(tanggal, dari, ke)]} dari arsip penutupan yang berlabel."""
    f = {p[:-5] for d in (PN.ARSIP, PN.TULIS) if os.path.isdir(d) for p in os.listdir(d) if p.endswith(".json")}
    lama, o = {}, {}
    for t in sorted(f):
        for x in PN.baca(t)["xs"]:
            s = x.get("sg")
            if s:
                if x["k"] in lama and lama[x["k"]] != s:
                    o.setdefault(x["k"], []).append((t, lama[x["k"]].split(" /")[0], s.split(" /")[0]))
                lama[x["k"]] = s
    return o


def data_grafik(b, panik, div, alat):
    ev, m = sinyal(b, panik, div, alat)
    P = [0]
    for x in b:
        P.append(P[-1] + x["c"])
    r = lambda v: int(v) if v == int(v) else round(v, 1)
    rata = lambda n: [r((P[i + 1] - P[i + 1 - n]) / n) if i >= n - 1 else None for i in range(m, len(b))]
    xs = b[m:]
    up, lo, _, sq = bollinger(b)
    sempit, s0 = [], None                   # rentang hari menyempit [awal, akhir] untuk bayangan di grafik
    for i in range(m, len(b) + 1):
        if i < len(b) and sq[i]:
            s0 = i if s0 is None else s0
        elif s0 is not None:
            sempit.append([s0 - m, i - 1 - m])
            s0 = None
    return {"u": [None if up[i] is None else r(round(up[i], 1)) for i in range(m, len(b))],
            "d": [None if lo[i] is None else r(round(lo[i], 1)) for i in range(m, len(b))], "q": sempit,"t": [x["t"].strftime("%Y%m%d") for x in xs],
            "o": [r(x["o"] or x["c"]) for x in xs], "h": [r(max(x["h"] or x["c"], x["c"])) for x in xs],
            "l": [r(min(x["l"] or x["c"], x["c"])) for x in xs], "c": [r(x["c"]) for x in xs], "v": [x["v"] or 0 for x in xs],
            "a": rata(50), "b": rata(200), "s": [[e[0] - m] + e[1:] for e in ev]}


KOTAK = """<div class="kotak" id="grafik-sinyal"><h4>Grafik harga dan sinyalnya</h4><div id="gs"></div>
<script>var GS=%s;</script><script src="../grafik_sinyal.js?v=%s"></script>
<details><summary style="cursor:pointer;color:#58a6ff;font-size:13px">Seberapa bisa dipercaya tanda-tanda ini?</summary><ul class="akar">
<li><b>Tembus MA50/MA200</b>: 43–45%% balik lagi dalam 2 hari, 20 hari sesudah tembus naik hasilnya 0,7%% di bawah saham biasa. Bukan tanda beli.</li>
<li><b>Jenuh jual kuat</b> dengan skor pendukung 2–3: 10 hari sesudahnya sekitar 0,9%% lebih baik dari saham biasa. Yang lain mendekati nol.</li>
<li><b>Volume melonjak</b>: pengaruh sesudahnya mendekati nol.</li>
<li><b>Dividen</b>: 20 hari sebelum ex cenderung lebih kuat (+2,3%%), 10 hari sesudahnya lebih lemah (−2,3%%, belum termasuk dividennya).</li>
<li><b>Bollinger menyempit lalu tembus</b> (uji 22 Des 2026, aturan ditulis sebelum hasil): tidak lolos. Tembus atas sesudah menyempit 10 hari kemudian rata-rata
+1,0%% / +1,2%% di atas saham biasa, tetapi tembus atas TANPA menyempit sama atau lebih baik (+1,0%% / +2,1%%), mediannya sekitar 0, dan 48–52%% balik ke bawah MA20 dalam 10 hari
(tanpa menyempit 36–39%%). Tembus bawah: −0,4%% lalu −0,2%% (tidak konsisten). Rata-rata positif berasal dari sedikit saham yang naik besar.</li>
<li><b>Tertinggi/terendah 52 minggu</b>: belum diuji tersendiri.</li>
<li><b>Penilaian bisnis</b> (bisnis kuat/biasa/risiko tinggi) baru dicatat harian sejak 21 Des 2026, jadi perubahannya baru muncul sesudah tanggal itu.</li></ul>
<p class="redup">Tiap tanda hanya memakai data sampai penutupan hari itu.</p></details></div>"""


def status_bb(b):
    """(bq, bh): 'sempit' = sedang menyempit (5 hari terakhir), 'atas'/'bawah' = tembus sesudah menyempit, bh = hari bursa sejak tembus (<= 5)."""
    up, lo, _, sq = bollinger(b)
    n = len(b)
    for i in range(n - 1, max(n - 6, 25), -1):
        if any(sq[i - 5:i]) and (b[i]["c"] > up[i] or b[i]["c"] < lo[i]):
            return ("atas" if b[i]["c"] > up[i] else "bawah"), n - 1 - i
    return ("sempit" if any(sq[n - 5:]) else None), None


def tempel_jelajah(st):
    p = os.path.join(EMITEN, "index.html")
    with open(p, encoding="utf-8") as f:
        s = f.read()
    a = s.index("<script>var DATA=") + len("<script>var DATA=")
    z = s.index(";</script>", a)
    xs = json.loads(s[a:z])
    for d in xs:
        d["bq"], d["bh"] = st.get(d["k"], (None, None))
    with open(p, "w", encoding="utf-8") as f:
        f.write(s[:a] + json.dumps(xs, ensure_ascii=False).replace("</", "<\\/") + s[z:])
    return sum(1 for d in xs if d["bq"])


def main():
    cache = U.folder_cache()
    shutil.copy(os.path.join(FOLDER, "grafik_sinyal.js"), os.path.join(FOLDER, "hasil", "grafik_sinyal.js"))
    panik, alat = R.ihsg_panik(cache), sinyal_alat()
    import hashlib
    with open(os.path.join(FOLDER, "grafik_sinyal.js"), "rb") as f:
        versi = hashlib.md5(f.read()).hexdigest()[:8]     # alamat berubah tiap JS berubah: HP tidak memakai versi lama dari cache
    n, st = 0, {}
    for p in sorted(os.listdir(EMITEN)):
        k = p[:-5]
        if not p.endswith(".html") or k == "index":
            continue
        with open(os.path.join(EMITEN, p), encoding="utf-8") as f:
            s = f.read()
        try:
            b = [x for x in U.muat(cache, k) if x["c"]]
            st[k] = status_bb(b)
            try:
                div = D.ambil_div(cache, k)
            except Exception:
                div = []
            kotak = KOTAK % (json.dumps(data_grafik(b, panik, div, alat.get(k, [])), separators=(",", ":")), versi)
        except Exception as ex:
            print(f"  grafik sinyal {k} gagal: {ex}")
            continue
        if "<!--SINYAL_GRAFIK-->" in s:
            with open(os.path.join(EMITEN, p), "w", encoding="utf-8") as f:
                f.write(s.replace("<!--SINYAL_GRAFIK-->", kotak))
            n += 1
    print(f"Grafik + sinyal ditempel ke {n} kartu; Bollinger di jelajah: {tempel_jelajah(st)} saham menyempit/tembus.")


if __name__ == "__main__":
    main()

"""
DAFTAR PENUTUPAN: hasil semua saham tiap penutupan bursa + filter (pengguna 21 Des 2026: "buat list hasil semua saham
dg filter tiap penutupan bursa", "jangan overwritten hasil hari sebelumnya").

Satu berkas per hari bursa: arsip_penutupan/<tanggal>.json (di repo, ditulis awan). ATURAN KUNCI:
  - "final" = harganya diunduh sesudah 16:45 WIB hari itu (atau hari berikutnya) DAN data Yahoo sudah lengkap. Berkas final TIDAK
    PERNAH ditulis ulang, juga bila program dijalankan lagi atau rumus berubah.
  - Berkas belum final (dijalankan saat bursa buka, atau data Yahoo belum lengkap) boleh dilengkapi, labelnya tetap dibawa.
  - Berkas final tanpa label (langkah lain gagal) hanya boleh DITAMBAH label selama masih hari bursa terakhir.
Harga BACKFILL hari sebelum 21 Des 2026 dihitung dari data harga; sinyal/label hari-hari itu tidak pernah dicatat, jadi
dikosongkan (menghitungnya sekarang = memakai laporan keuangan yang waktu itu belum tentu ada).
Di laptop arsip ditulis ke hasil/arsip_penutupan_lokal supaya tidak bentrok dengan arsip awan saat git pull.
Alat belajar, bukan nasihat investasi.
"""
import csv
import json
import math
import os
from datetime import datetime, timedelta, timezone

import rencana as RC
import ringkasan as RK
import uji_backtest as U

FOLDER = os.path.dirname(os.path.abspath(__file__))
HASIL = os.path.join(FOLDER, "hasil")
ARSIP = os.path.join(FOLDER, "arsip_penutupan")
TULIS = ARSIP if os.environ.get("GITHUB_ACTIONS") else os.path.join(HASIL, "arsip_penutupan_lokal")
MUNDUR = 60                 # hari bursa yang diisi balik saat arsip masih kosong
LENGKAP = 0.85              # porsi saham bertransaksi (dibanding median) supaya hari terakhir dianggap lengkap
WIB = timezone(timedelta(hours=7))
KOLOM = ["k", "h", "d", "t", "vr", "w", "m", "dp", "dr", "ma", "e", "tk", "s", "sg", "fl", "ha", "mk", "rb", "ub", "kc", "m5", "a5", "t5", "n5", "a2", "t2", "n2"]
BARU = KOLOM[19:]        # kolom yang ditambahkan sesudah 60 arsip pertama dikunci
LABEL = KOLOM[11:18]


def bulat(v, n=1):
    return None if v is None else round(v, n)


def hitung(bar, i):
    """Angka harga saham pada bar ke-i, hanya dari bar <= i."""
    c = bar[i]["c"]
    lalu = lambda n: 100 * (c / bar[i - n]["c"] - 1) if i >= n else None
    v20 = [x["v"] or 0 for x in bar[max(0, i - 20):i]]
    rata = sum(v20) / len(v20) if len(v20) >= 10 else 0
    vr = (bar[i]["v"] or 0) / rata if rata else None
    e = ""
    dp = dr = ma = None
    if i >= 200:
        th = bar[max(0, i - 249):i]
        hi, lo = max(x["h"] or x["c"] for x in th), min(x["l"] or x["c"] for x in th)
        if hi > lo:
            e += "T" if c > hi else "R" if c < lo else ""
        dp, dr = 100 * (c / max(hi, c) - 1), 100 * (c / min(lo, c) - 1) if min(lo, c) else None
        m0 = sum(x["c"] for x in bar[i - 199:i + 1]) / 200
        m1 = sum(x["c"] for x in bar[i - 200:i]) / 200
        ma = 100 * (c / m0 - 1)
        if c > m0 and bar[i - 1]["c"] <= m1:
            e += "N"
        elif c < m0 and bar[i - 1]["c"] >= m1:
            e += "U"
    if vr is not None and vr >= 3:
        e += "V"
    return {"h": c, "d": bulat(lalu(1), 2), "t": round(c * (bar[i]["v"] or 0) / 1e6), "vr": bulat(vr), "w": bulat(lalu(5)),
            "m": bulat(lalu(21)), "dp": bulat(dp), "dr": bulat(dr), "ma": bulat(ma), "e": e}


def kecenderungan(bar, i):
    """Dua huruf: arah 1 bulan (20 hari) dan 3 bulan (60 hari) sampai bar ke-i. N naik, T turun, S sideways, ? tidak dinilai.
    Ukurannya gerak harga dibanding gejolak harian saham itu sendiri: > +0,5 / < -0,5 x gejolak x akar(hari).
    Diuji 21 Des 2026 (ambang tidak disetel): TIDAK meramal arah berikutnya, jadi hanya gambaran keadaan sekarang."""
    if i < 60:
        return "??"
    c = [math.log(x["c"]) for x in bar[i - 60:i + 1]]
    r = [c[j] - c[j - 1] for j in range(1, 61)]
    m = sum(r) / 60
    s = math.sqrt(sum((x - m) ** 2 for x in r) / 59)
    if sum(1 for x in r if x == 0) >= 30 or not s:      # jarang bergerak
        return "??"
    z = [(c[-1] - c[-1 - n]) / (s * math.sqrt(n)) for n in (20, 60)]
    return "".join("N" if x > 0.5 else "T" if x < -0.5 else "S" for x in z)


def tembus(bar, i, n):
    """Tembus rata-rata n hari (MA50 / MA200) -> (jarak %, tanda, tanggal tembus terakhir, sudah berapa hari bursa; 0 = hari ini).
    Tanda: N1/N2 = di bawah MA, dengan laju 3 hari terakhir menembus naik dalam ±1/±2 hari; T1/T2 sebaliknya; ND/TD = dekat
    (jarak <= 1 gejolak harian). Uji 21 Des 2026: angkanya di penutupan_isi.html; tembus MA bukan tanda beli."""
    if i < n + 9:
        return None, None, None, None
    c = [x["c"] for x in bar[:i + 1]]
    P = [0]
    for x in c:
        P.append(P[-1] + x)
    beda = lambda j: c[j] / ((P[j + 1] - P[j + 1 - n]) / n) - 1
    jarak = beda(i)
    atas = jarak > 0
    tgl = lama = None
    for j in range(i, n - 1, -1):
        if (beda(j - 1) > 0) != atas:
            tgl, lama = bar[j]["t"], i - j
            break
    m = round(100 * jarak, 1)
    r = [math.log(c[j] / c[j - 1]) for j in range(i - 58, i + 1)]
    rr = sum(r) / len(r)
    s = math.sqrt(sum((x - rr) ** 2 for x in r) / (len(r) - 1))
    if lama == 0 or sum(1 for x in r if x == 0) >= 30 or not s:
        return m, None, tgl, lama
    laju = (jarak - beda(i - 3)) / 3 * (-1 if atas else 1)
    sisa = abs(jarak) / laju if laju > 0 else 99
    a = "1" if sisa <= 1 else "2" if sisa <= 2 else "D" if abs(jarak) <= s else ""
    return m, (("T" if atas else "N") + a if a else None), tgl, lama


def tambahan_harga(bar, i):
    m5, a5, t5, n5 = tembus(bar, i, 50)
    _, a2, t2, n2 = tembus(bar, i, 200)
    return {"kc": kecenderungan(bar, i), "m5": m5, "a5": a5, "t5": t5, "n5": n5, "a2": a2, "t2": t2, "n2": n2}


def baca_tambahan():
    """Kolom BARU untuk hari yang arsipnya dikunci sebelum kolom itu ada (berkas arsipnya sendiri tidak disentuh)."""
    o = {}
    for f in (TULIS, ARSIP):
        p = os.path.join(f, "tambahan", "kolom_baru.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as g:
                o.update(json.load(g))
    return o


def baca(t):
    for f in (ARSIP, TULIS):
        p = os.path.join(f, t + ".json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as g:
                d = json.load(g)
            return {**d, "xs": [dict(zip(d["kolom"], r)) for r in d["baris"]]}
    return None


def tulis(t, final, xs):
    os.makedirs(TULIS, exist_ok=True)
    p = os.path.join(TULIS, t + ".json")
    d = {"t": t, "final": final, "kolom": KOLOM, "baris": [[x.get(c) for c in KOLOM] for x in sorted(xs, key=lambda x: x["k"])]}
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(d, f, separators=(",", ":"), ensure_ascii=False)
    os.replace(p + ".tmp", p)


def berlabel(xs):
    return any(x.get("sg") or x.get("tk") for x in xs)


def label_kini(t):
    """Label hari data terakhir saja. Label dari hari lain tidak dipakai."""
    o = {}
    p = os.path.join(HASIL, "skor_semua.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            skor = json.load(f)
        if max((v["t"] for v in skor.values()), default="") == t:
            for k, v in skor.items():
                o[k] = {"tk": v["tk"], "s": v["s"]}
            for k, v in RC.jelajah().items():
                kosong = lambda x: None if x in (None, "-", "lain") else x
                o.setdefault(k, {}).update(sg=v.get("sg"), fl=kosong(v.get("fl")), ha=kosong(v.get("ha")), mk=kosong(v.get("mk")), rb=v.get("rb"))
    return o


def ubah(x, lama):
    """Kalimat perubahan label terhadap hari bursa berlabel sebelumnya."""
    if not lama:
        return None
    p = []
    for c in ("sg", "tk"):
        if x.get(c) and lama.get(c) and x[c] != lama[c]:
            p.append(f"{lama[c].split(' /')[0]} → {x[c].split(' /')[0]}")
    return "; ".join(p) or None


def main():
    cache = U.folder_cache()
    with open(os.path.join(FOLDER, "daftar_emiten.csv"), encoding="utf-8") as f:
        emiten = {r["kode"]: r for r in csv.DictReader(f)}
    data, n_hari, unduh = {}, {}, []
    for k in emiten:
        try:
            p = os.path.join(cache, k + "_15th.json")
            unduh.append(os.path.getmtime(p))
            with open(p, encoding="utf-8") as f:
                b = [x for x in json.load(f) if x.get("c")][-(MUNDUR + 460):]
        except Exception:
            continue
        if not b:
            continue
        idx = {x["t"]: i for i, x in enumerate(b)}
        data[k] = (b, idx)
        for t, i in idx.items():
            if b[i]["v"]:
                n_hari[t] = n_hari.get(t, 0) + 1
    hari = sorted(t for t, n in n_hari.items() if n >= 100)[-MUNDUR:]
    if not hari:
        print("Penutupan: tidak ada data harga.")
        return
    biasa = sorted(n_hari[t] for t in hari)[len(hari) // 2]
    # yang menentukan final = saat harga DIUNDUH, bukan saat program ini jalan (cache pagi bisa dipakai sore hari)
    kini = datetime.fromtimestamp(min(unduh), WIB)
    baru = lengkapi = 0
    lama = {}                                   # label hari bursa berlabel sebelumnya
    for t in hari:
        a = baca(t)
        terakhir = t == hari[-1]
        if a and a["final"] and (not terakhir or berlabel(a["xs"])):
            if berlabel(a["xs"]):
                lama = {x["k"]: x for x in a["xs"]}
            continue
        final = n_hari[t] >= LENGKAP * biasa and (t < kini.date().isoformat() or (kini.hour, kini.minute) >= (16, 45))
        final = final or t < hari[-1]           # sudah ada hari bursa sesudahnya: tidak akan bertambah lagi
        simpan = {x["k"]: {c: x.get(c) for c in LABEL} for x in a["xs"]} if a else {}
        lbl = (label_kini(t) if terakhir else {}) or simpan
        if a and a["final"]:                    # hanya menambah label, harga yang sudah dikunci tidak disentuh
            xs = a["xs"]
            if not lbl:
                continue
        else:
            xs = []
            for k, (b, idx) in data.items():
                i = idx.get(t)
                if i is not None and b[i]["v"]:
                    xs.append({"k": k, **hitung(b, i), **tambahan_harga(b, i)})
                else:                           # tidak ada transaksi hari itu: harga terakhir sebelumnya
                    j = next((j for j in range(len(b) - 1, -1, -1) if b[j]["t"] <= t), None)
                    if j is not None:
                        xs.append({"k": k, "h": b[j]["c"], "d": 0, "t": 0, "e": "-", **tambahan_harga(b, j)})
        for x in xs:
            x.update(lbl.get(x["k"], {}))
            x["ub"] = ubah(x, lama.get(x["k"]))
        tulis(t, final, xs)
        baru, lengkapi = baru + (not a), lengkapi + bool(a)
        if berlabel(xs):
            lama = {x["k"]: x for x in xs}

    # hari lama tanpa kolom BARU: dihitung sekali dari harga sampai hari itu, disimpan terpisah, lalu tidak diubah lagi
    tambahan, n0 = baca_tambahan(), 0
    for t in hari:
        a = baca(t)
        if t in tambahan or not a or "kc" in a["kolom"]:
            continue
        o = {}
        for k, (b, _) in data.items():
            j = next((j for j in range(len(b) - 1, -1, -1) if b[j]["t"] <= t), None)
            if j is not None:
                x = tambahan_harga(b, j)
                o[k] = [x[c] for c in BARU]
        tambahan[t], n0 = o, n0 + 1
    if n0:
        os.makedirs(os.path.join(TULIS, "tambahan"), exist_ok=True)
        with open(os.path.join(TULIS, "tambahan", "kolom_baru.json"), "w", encoding="utf-8") as f:
            json.dump(tambahan, f, separators=(",", ":"))

    # salin arsip ke situs + daftar tanggal
    tujuan = os.path.join(HASIL, "penutupan")
    os.makedirs(tujuan, exist_ok=True)
    semua = sorted({p[:-5] for f in (ARSIP, TULIS) if os.path.isdir(f) for p in os.listdir(f) if p.endswith(".json")}, reverse=True)
    tanggal, isi_akhir = [], None
    for t in semua:
        a = baca(t)
        xs = a.pop("xs")
        if "kc" not in a["kolom"] and t in tambahan:
            a["kolom"] = a["kolom"] + BARU
            a["baris"] = [r + (tambahan[t].get(r[0]) or [None] * len(BARU)) for r in a["baris"]]
        teks = json.dumps(a, separators=(",", ":"), ensure_ascii=False)
        with open(os.path.join(tujuan, t + ".json"), "w", encoding="utf-8") as f:
            f.write(teks)
        isi_akhir = isi_akhir or teks
        tanggal.append([t, 1 if a["final"] else 0, 1 if berlabel(xs) else 0])
    kartu = {p[:-5] for p in os.listdir(os.path.join(HASIL, "emiten")) if p.endswith(".html")}
    meta = {k: [r["nama"], r["sektor"] or "lainnya", 1 if "Pemantauan" in (r["papan"] or "") else 0, 1 if k in kartu else 0] for k, r in emiten.items()}
    with open(os.path.join(FOLDER, "penutupan_isi.html"), encoding="utf-8") as f:
        isi = f.read()
    for tanda, nilai in (("/*TANGGAL*/[]", json.dumps(tanggal)), ("/*META*/{}", json.dumps(meta, ensure_ascii=False)), ("/*AKHIR*/null", isi_akhir)):
        assert tanda in isi
        isi = isi.replace(tanda, nilai.replace("</", "<\\/"))
    with open(os.path.join(HASIL, "penutupan.html"), "w", encoding="utf-8") as f:
        f.write(RK.halaman("Daftar penutupan semua saham", isi))
    print(f"hasil/penutupan.html: {len(data)} saham, {len(tanggal)} hari bursa ({semua[-1]} s.d. {semua[0]}); {baru} hari baru, {lengkapi} dilengkapi, sisanya terkunci.")


if __name__ == "__main__":
    main()

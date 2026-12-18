"""
Analisa teknikal + backtest saham IHSG (BEI), hanya pustaka standar Python.

PENTING: program ini alat BELAJAR, bukan nasihat investasi. Tidak ada program
yang bisa memastikan harga naik. Angka "peluang" di bawah adalah frekuensi
historis: dari kejadian serupa di masa lalu, berapa persen harga naik N hari
kemudian. Masa lalu tidak menjamin masa depan.

Cara pakai:
  python saham_ihsg.py                 -> daftar saham bawaan
  python saham_ihsg.py EMTK BBRI GOTO  -> saham pilihan
  python saham_ihsg.py EMTK --hari 10 --tahun 3

Data: Yahoo Finance (kode BEI + ".JK"), harian, bisa telat ~15 menit.
"""
import argparse
import json
import math
import sys
import urllib.request
from datetime import datetime

DAFTAR_BAWAAN = ["EMTK", "BBCA", "BBRI", "BMRI", "TLKM", "ASII", "GOTO",
                 "ANTM", "ADRO", "BUKA", "MDKA", "ICBP"]

BIAYA_BELI = 0.0015   # perkiraan fee broker beli 0,15 %
BIAYA_JUAL = 0.0025   # fee jual 0,15 % + PPh final 0,1 %


# ---------------------------------------------------------------- data
def ambil_data(kode, tahun):
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{kode}.JK"
           f"?range={tahun}y&interval=1d")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        d = json.load(r)
    hasil = d["chart"]["result"]
    if not hasil:
        raise ValueError("kode tidak ditemukan")
    h = hasil[0]
    q = h["indicators"]["quote"][0]
    baris = []
    for t, o, hi, lo, c, v in zip(h["timestamp"], q["open"], q["high"],
                                  q["low"], q["close"], q["volume"]):
        if None in (o, hi, lo, c, v) or c <= 0:
            continue
        baris.append({"t": datetime.fromtimestamp(t).date(), "o": o, "h": hi,
                      "l": lo, "c": c, "v": v})
    if len(baris) < 80:
        raise ValueError("data terlalu sedikit")
    return baris


# ---------------------------------------------------------------- indikator
def sma(x, n):
    out, s = [None] * len(x), 0.0
    for i, v in enumerate(x):
        s += v
        if i >= n:
            s -= x[i - n]
        if i >= n - 1:
            out[i] = s / n
    return out


def ema(x, n):
    out, k, e = [None] * len(x), 2 / (n + 1), None
    for i, v in enumerate(x):
        e = v if e is None else v * k + e * (1 - k)
        out[i] = e if i >= n - 1 else None
    return out


def rsi(x, n=14):
    out = [None] * len(x)
    naik = turun = 0.0
    for i in range(1, len(x)):
        d = x[i] - x[i - 1]
        g, l = max(d, 0), max(-d, 0)
        if i <= n:
            naik += g / n
            turun += l / n
        else:
            naik = (naik * (n - 1) + g) / n
            turun = (turun * (n - 1) + l) / n
        if i >= n:
            out[i] = 100.0 if turun == 0 else 100 - 100 / (1 + naik / turun)
    return out


def atr(b, n=14):
    tr = [b[0]["h"] - b[0]["l"]]
    for i in range(1, len(b)):
        pc = b[i - 1]["c"]
        tr.append(max(b[i]["h"] - b[i]["l"], abs(b[i]["h"] - pc), abs(b[i]["l"] - pc)))
    return ema(tr, n)


def hitung_indikator(b):
    c = [r["c"] for r in b]
    v = [r["v"] for r in b]
    s20, s50 = sma(c, 20), sma(c, 50)
    e12, e26 = ema(c, 12), ema(c, 26)
    macd = [a - z if a is not None and z is not None else None for a, z in zip(e12, e26)]
    sinyal = ema([m if m is not None else 0 for m in macd], 9)
    r14, a14, v20 = rsi(c), atr(b), sma(v, 20)
    for i, r in enumerate(b):
        r.update(s20=s20[i], s50=s50[i], rsi=r14[i], atr=a14[i], v20=v20[i],
                 macd_h=(macd[i] - sinyal[i]) if macd[i] is not None and i >= 34 else None)
    return b


# ---------------------------------------------------------------- skor
def skor(b, i):
    """Skor -5..+5 dari 5 aturan teknikal sederhana. None bila data belum cukup."""
    r = b[i]
    if None in (r["s20"], r["s50"], r["rsi"], r["macd_h"], r["v20"]) or i < 1:
        return None, []
    s, alasan = 0, []
    if r["c"] > r["s50"]:
        s += 1; alasan.append("harga di atas MA50 (tren naik)")
    else:
        s -= 1; alasan.append("harga di bawah MA50 (tren turun)")
    if r["s20"] > r["s50"]:
        s += 1; alasan.append("MA20 di atas MA50")
    else:
        s -= 1; alasan.append("MA20 di bawah MA50")
    if r["macd_h"] > 0:
        s += 1; alasan.append("MACD positif (momentum naik)")
    else:
        s -= 1; alasan.append("MACD negatif (momentum turun)")
    if 50 <= r["rsi"] <= 70:
        s += 1; alasan.append(f"RSI {r['rsi']:.0f} sehat")
    elif r["rsi"] > 75:
        s -= 1; alasan.append(f"RSI {r['rsi']:.0f} jenuh beli (rawan koreksi)")
    elif r["rsi"] < 30:
        alasan.append(f"RSI {r['rsi']:.0f} jenuh jual")
    else:
        alasan.append(f"RSI {r['rsi']:.0f} lemah")
    naik_hari = r["c"] > b[i - 1]["c"]
    if r["v"] > 1.5 * r["v20"]:
        if naik_hari:
            s += 1; alasan.append("volume melonjak saat naik (akumulasi?)")
        else:
            s -= 1; alasan.append("volume melonjak saat turun (distribusi?)")
    return s, alasan


# ---------------------------------------------------------------- statistik
def peluang_historis(b, hari, skor_kini):
    """Dari semua hari lampau dengan skor sama, berapa % naik setelah `hari`."""
    hasil = []
    for i in range(len(b) - hari):
        s, _ = skor(b, i)
        if s == skor_kini:
            hasil.append(b[i + hari]["c"] / b[i]["c"] - 1)
    if not hasil:
        return None
    naik = sum(1 for x in hasil if x > 0)
    return {"n": len(hasil), "naik_pct": 100 * naik / len(hasil),
            "rata_pct": 100 * sum(hasil) / len(hasil)}


def backtest(b):
    """Beli saat skor >= 3, jual saat skor <= -1 atau stop-loss 2x ATR.
    Termasuk biaya broker + pajak. Dibandingkan dengan beli-dan-tahan."""
    modal, pegang, harga_beli, stop = 1.0, False, 0.0, 0.0
    transaksi = []
    for i in range(len(b)):
        s, _ = skor(b, i)
        if s is None:
            continue
        c = b[i]["c"]
        if not pegang and s >= 3:
            pegang, harga_beli = True, c
            stop = c - 2 * b[i]["atr"]
            modal *= (1 - BIAYA_BELI)
        elif pegang and (s <= -1 or b[i]["l"] <= stop):
            jual = stop if b[i]["l"] <= stop and s > -1 else c
            ret = jual / harga_beli
            modal *= ret * (1 - BIAYA_JUAL)
            transaksi.append(ret * (1 - BIAYA_JUAL) * (1 - BIAYA_BELI) - 1)
            pegang = False
    if pegang:
        modal *= b[-1]["c"] / harga_beli
    awal = next(i for i in range(len(b)) if skor(b, i)[0] is not None)
    tahan = b[-1]["c"] / b[awal]["c"] - 1
    menang = sum(1 for t in transaksi if t > 0)
    return {"strategi_pct": 100 * (modal - 1), "tahan_pct": 100 * tahan,
            "jumlah": len(transaksi),
            "menang_pct": 100 * menang / len(transaksi) if transaksi else 0,
            "masih_pegang": pegang}


# ---------------------------------------------------------------- laporan
def fraksi(h):
    """Pembulatan ke fraksi harga BEI."""
    f = 1 if h < 200 else 2 if h < 500 else 5 if h < 2000 else 10 if h < 5000 else 25
    return round(h / f) * f


def analisa(kode, hari, tahun, rinci):
    b = hitung_indikator(ambil_data(kode, tahun))
    i = len(b) - 1
    s, alasan = skor(b, i)
    r = b[i]
    p = peluang_historis(b, hari, s)
    bt = backtest(b)
    label = ("KUAT NAIK" if s >= 3 else "CENDERUNG NAIK" if s >= 1 else
             "NETRAL" if s == 0 else "CENDERUNG TURUN" if s >= -2 else "KUAT TURUN")
    if rinci:
        print(f"\n=== {kode}  ({r['t']})  harga {r['c']:,.0f} ===")
        print(f"Skor teknikal {s:+d}/5 -> {label}")
        for a in alasan:
            print("  -", a)
        if p:
            print(f"Sejarah {tahun} th: dari {p['n']} hari dengan skor {s:+d}, "
                  f"{p['naik_pct']:.0f}% naik {hari} hari kemudian "
                  f"(rata-rata {p['rata_pct']:+.1f}%).")
        print(f"Area stop-loss (2x ATR): {fraksi(r['c'] - 2 * r['atr']):,.0f}  |  "
              f"gerak harian rata-rata (ATR) {100 * r['atr'] / r['c']:.1f}%")
        print(f"Backtest aturan ini: {bt['strategi_pct']:+.1f}% "
              f"vs beli-dan-tahan {bt['tahan_pct']:+.1f}%  "
              f"({bt['jumlah']} transaksi, {bt['menang_pct']:.0f}% untung, sudah termasuk biaya)")
    return {"kode": kode, "harga": r["c"], "skor": s, "label": label,
            "peluang": p["naik_pct"] if p else None, "n": p["n"] if p else 0,
            "bt": bt["strategi_pct"], "tahan": bt["tahan_pct"]}


def simpan_riwayat(hasil, hari):
    """Tambah satu baris per saham ke riwayat.csv di folder program, supaya
    nanti bisa dicek: sinyal hari ini benar atau tidak beberapa hari kemudian.
    Baris dengan tanggal + kode yang sama tidak ditulis dua kali."""
    import csv, os
    berkas = os.path.join(os.path.dirname(os.path.abspath(__file__)), "riwayat.csv")
    tgl = datetime.now().date().isoformat()
    sudah = set()
    if os.path.exists(berkas):
        with open(berkas, encoding="utf-8") as f:
            sudah = {(r["tanggal"], r["kode"]) for r in csv.DictReader(f)}
    baru = not os.path.exists(berkas)
    with open(berkas, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if baru:
            w.writerow(["tanggal", "kode", "harga", "skor", "sinyal",
                        f"peluang_naik_{hari}h_pct", "backtest_pct", "tahan_pct"])
        for h in hasil:
            if (tgl, h["kode"]) in sudah:
                continue
            w.writerow([tgl, h["kode"], round(h["harga"]), h["skor"], h["label"],
                        "" if h["peluang"] is None else round(h["peluang"]),
                        round(h["bt"], 1), round(h["tahan"], 1)])
    print(f"\nRiwayat disimpan ke {berkas}")


def main():
    ap = argparse.ArgumentParser(description="Analisa teknikal saham IHSG (alat belajar)")
    ap.add_argument("kode", nargs="*", help="kode saham BEI, mis. EMTK BBRI")
    ap.add_argument("--hari", type=int, default=5, help="horizon peluang (hari bursa)")
    ap.add_argument("--tahun", type=int, default=3, help="panjang data historis")
    ap.add_argument("--simpan", action="store_true",
                    help="tambahkan hasil ke riwayat.csv (untuk jalan otomatis harian)")
    a = ap.parse_args()
    kode = [k.upper().replace(".JK", "") for k in (a.kode or DAFTAR_BAWAAN)]
    rinci = len(kode) <= 3

    hasil = []
    for k in kode:
        try:
            hasil.append(analisa(k, a.hari, a.tahun, rinci))
        except Exception as e:
            print(f"{k}: gagal ({e})", file=sys.stderr)

    if len(hasil) > 1:
        hasil.sort(key=lambda h: (h["skor"], h["peluang"] or 0), reverse=True)
        print(f"\n{'Kode':6}{'Harga':>9}{'Skor':>6}  {'Sinyal':16}"
              f"{'Peluang naik ' + str(a.hari) + 'h':>18}{'Backtest':>10}{'Tahan':>9}")
        for h in hasil:
            pel = f"{h['peluang']:.0f}% (n={h['n']})" if h["peluang"] is not None else "-"
            print(f"{h['kode']:6}{h['harga']:>9,.0f}{h['skor']:>+6d}  {h['label']:16}"
                  f"{pel:>18}{h['bt']:>+9.1f}%{h['tahan']:>+8.1f}%")

    if a.simpan and hasil:
        simpan_riwayat(hasil, a.hari)

    print("\nCatatan: alat belajar, BUKAN rekomendasi beli/jual. Peluang ~50% berarti "
          "sinyal tidak lebih baik dari lempar koin. Cek berita, laporan keuangan, "
          "dan hanya pakai uang yang siap hilang.")


if __name__ == "__main__":
    main()

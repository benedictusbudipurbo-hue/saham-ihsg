"""
Berita per saham (Google News RSS, bahasa Indonesia) + data makro untuk
laporan_ihsg.py.

Nada berita dinilai dengan daftar kata sederhana, bukan AI: judul yang memuat
kata positif (laba naik, dividen, buyback, ...) dihitung +1, kata negatif (rugi,
gugatan, suspensi, ...) -1. Ini kasar dan bisa salah membaca judul campuran,
jadi selalu baca judulnya sendiri. Google News RSS dipakai untuk keperluan
pribadi; untuk produk komersial perlu API berita berlisensi.
"""
import json
import os
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime

FOLDER = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
HARI = 14

POSITIF = [r"laba (bersih )?(naik|tumbuh|melonjak|melesat|meroket)", r"\brekor\b", r"dividen",
           r"buyback", r"akuisisi", r"ekspansi", r"kontrak baru", r"\bmenguat\b", r"top gainers?",
           r"\bborong", r"net buy", r"asing (beli|borong)", r"rekomendasi (beli|buy)",
           r"\bbuy\b", r"target harga naik", r"\bupgrade", r"masuk (indeks|msci|lq45)",
           r"\binklusi", r"pendapatan (naik|tumbuh)", r"\bmelesat", r"\bmeroket", r"\bterbang",
           r"kinerja (moncer|positif|cemerlang)", r"untung", r"\bmelaju", r"zona hijau", r"diburu", r"bantalan",
           r"\bnaik\b", r"\bcuan"]
NEGATIF = [r"\brugi\b", r"\banjlok", r"\bambruk", r"\bmelemah\b", r"top losers?", r"net sell",
           r"asing (jual|lepas)", r"gugatan", r"\bpkpu\b", r"pailit", r"gagal bayar",
           r"suspensi", r"\buma\b", r"unusual market", r"delisting", r"\bdenda\b", r"korupsi",
           r"\bdowngrade", r"terdepak", r"keluar (dari )?(indeks|msci|lq45)", r"rights issue",
           r"dilusi", r"penyidikan", r"tersangka", r"laba (bersih )?(turun|anjlok|merosot)",
           r"\bmerosot", r"\bterjun", r"\bboncos", r"\bjual\b", r"\bsell\b", r"peringatan",
           r"pemantauan khusus", r"zona merah", r"\bturun\b"]
BAHAYA = [r"suspensi", r"\bpkpu\b", r"pailit", r"gagal bayar", r"delisting", r"unusual market",
          r"\buma\b", r"pemantauan khusus", r"tersangka"]

MAKRO = [("^JKSE", "IHSG", "Seluruh pasar"),
         ("USDIDR=X", "USD/IDR", "Rupiah melemah: baik untuk eksportir (batu bara, CPO), berat untuk importir dan utang USD"),
         ("BZ=F", "Minyak Brent (USD)", "Energi, petrokimia; biaya bahan bakar untuk transportasi"),
         ("GC=F", "Emas (USD/oz)", "Penambang emas (ANTM, MDKA, BRMS, ARCI)"),
         ("HG=F", "Tembaga (USD/lb)", "Penambang logam dasar"),
         ("^GSPC", "S&P 500", "Sentimen global / arus dana asing")]


def _ambil(url, jenis="json"):
    for coba in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
                data = r.read()
            return json.loads(data) if jenis == "json" else data
        except Exception:
            if coba == 2:
                raise
            time.sleep(2 + 3 * coba)


def _cache(nama):
    folder = os.path.join(FOLDER, "cache", date.today().isoformat())
    os.makedirs(folder, exist_ok=True)
    return os.path.join(folder, nama)


def kata_kunci_nama(nama):
    """Bagian nama perusahaan yang khas, mis. 'Elang Mahkota' dari 'Elang Mahkota Teknologi Tbk.'"""
    buang = {"tbk", "tbk.", "pt", "persero", "(persero)", "indonesia", "international", "internasional"}
    kata = [k for k in re.split(r"\s+", nama or "") if k.lower().strip(".,()") not in buang]
    return " ".join(kata[:2]) if kata else ""


def bagian_relevan(judul, kode=None, inti=None):
    """Judul sering berisi dua kabar ('IHSG melemah, saham BBCA justru melaju').
    Ambil mulai dari pemisah kalimat terakhir sebelum saham disebut sampai akhir judul.
    Koma di antara angka (0,05) bukan pemisah."""
    if not kode:
        return judul
    m = re.search(rf"\b{kode}\b", judul)
    if not m and inti:
        k = judul.lower().find(inti.lower())
        posisi = k if k >= 0 else None
    else:
        posisi = m.start() if m else None
    if posisi is None:
        return judul
    depan = judul[:posisi]
    pemisah = [x.end() for x in re.finditer(r"[,;:]", depan)
               if not (x.group() == "," and 0 < x.start() < len(judul) - 1
                       and judul[x.start() - 1].isdigit() and judul[x.start() + 1].isdigit())]
    return judul[pemisah[-1]:] if pemisah else judul


def nada(judul, kode=None, inti=None):
    j = bagian_relevan(judul, kode, inti).lower()
    p = sum(1 for pola in POSITIF if re.search(pola, j))
    n = sum(1 for pola in NEGATIF if re.search(pola, j))
    bahaya = [pola.strip("\\b") for pola in BAHAYA if re.search(pola, j)]
    return (1 if p > n else -1 if n > p else 0), bahaya


def berita_saham(kode, nama):
    """Judul berita relevan 14 hari terakhir: [{judul, sumber, tanggal, link, nada}]."""
    berkas = _cache(f"{kode}_berita.json")
    if os.path.exists(berkas):
        with open(berkas, encoding="utf-8") as f:
            return json.load(f)
    inti = kata_kunci_nama(nama)
    q = f'"{kode}" OR "{inti}" saham when:{HARI}d' if inti else f'"{kode}" saham when:{HARI}d'
    url = ("https://news.google.com/rss/search?q=" + urllib.parse.quote(q)
           + "&hl=id&gl=ID&ceid=ID:id")
    akar = ET.fromstring(_ambil(url, "xml"))
    hasil, lihat = [], set()
    for it in akar.findall(".//item"):
        judul = it.findtext("title") or ""
        sumber = it.findtext("source") or ""
        if sumber and judul.endswith(" - " + sumber):
            judul = judul[: -len(sumber) - 3]
        # relevan bila kode atau nama khas perusahaan ada di judul
        if not (re.search(rf"\b{kode}\b", judul) or (inti and inti.lower() in judul.lower())):
            continue
        kunci = judul.lower()[:60]
        if kunci in lihat:
            continue
        lihat.add(kunci)
        try:
            tgl = parsedate_to_datetime(it.findtext("pubDate")).astimezone(timezone.utc)
        except Exception:
            continue
        n, bahaya = nada(judul, kode, inti)
        hasil.append({"judul": judul, "sumber": sumber, "tanggal": tgl.isoformat(),
                      "link": it.findtext("link"), "nada": n, "bahaya": bahaya})
    hasil.sort(key=lambda x: x["tanggal"], reverse=True)
    hasil = hasil[:12]
    with open(berkas, "w", encoding="utf-8") as f:
        json.dump(hasil, f, ensure_ascii=False)
    return hasil


def nilai_berita(daftar):
    """Skor -2..+2 + alasan dari nada judul (berita baru diberi bobot lebih)."""
    if not daftar:
        return 0, ["Tidak ada berita yang menyebut saham ini dalam 14 hari terakhir"]
    kini = datetime.now(timezone.utc)
    total, pos, neg, bahaya = 0.0, 0, 0, set()
    for b in daftar:
        umur = (kini - datetime.fromisoformat(b["tanggal"])).days
        bobot = 1.0 if umur <= 3 else 0.6 if umur <= 7 else 0.3
        total += b["nada"] * bobot
        pos += b["nada"] > 0
        neg += b["nada"] < 0
        bahaya.update(b["bahaya"])
    a = [f"{len(daftar)} berita 14 hari terakhir: {pos} bernada positif, {neg} negatif, "
         f"{len(daftar) - pos - neg} netral (dinilai dari kata di judul)"]
    s = 0 if len(daftar) < 2 else (2 if total >= 2 else 1 if total >= 0.8 else
                                   -2 if total <= -2 else -1 if total <= -0.8 else 0)
    if bahaya:
        s = -2
        a.append("PERHATIAN: ada berita tentang " + ", ".join(sorted(bahaya))
                 + ". Cek pengumuman resmi di idx.co.id")
    return s, a


def data_makro():
    hasil = []
    for simbol, nama, arti in MAKRO:
        try:
            d = _ambil("https://query1.finance.yahoo.com/v8/finance/chart/"
                       + urllib.parse.quote(simbol) + "?range=3mo&interval=1d")
            c = [x for x in d["chart"]["result"][0]["indicators"]["quote"][0]["close"] if x]
            hasil.append({"nama": nama, "arti": arti, "nilai": c[-1],
                          "r1m": 100 * (c[-1] / c[-22] - 1) if len(c) > 22 else None,
                          "r3m": 100 * (c[-1] / c[0] - 1), "seri": c[-60:]})
        except Exception:
            pass
    return hasil


def berita_pasar():
    """Judul berita IHSG 3 hari terakhir, untuk gambaran suasana pasar."""
    berkas = _cache("pasar_berita.json")
    if os.path.exists(berkas):
        with open(berkas, encoding="utf-8") as f:
            return json.load(f)
    url = ("https://news.google.com/rss/search?q=" + urllib.parse.quote("IHSG when:3d")
           + "&hl=id&gl=ID&ceid=ID:id")
    akar = ET.fromstring(_ambil(url, "xml"))
    hasil = []
    for it in akar.findall(".//item")[:10]:
        judul = it.findtext("title") or ""
        sumber = it.findtext("source") or ""
        if sumber and judul.endswith(" - " + sumber):
            judul = judul[: -len(sumber) - 3]
        try:
            tgl = parsedate_to_datetime(it.findtext("pubDate")).isoformat()
        except Exception:
            tgl = ""
        hasil.append({"judul": judul, "sumber": sumber, "tanggal": tgl,
                      "link": it.findtext("link"), "nada": nada(judul)[0]})
    with open(berkas, "w", encoding="utf-8") as f:
        json.dump(hasil, f, ensure_ascii=False)
    return hasil

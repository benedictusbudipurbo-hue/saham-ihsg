"""Jumlah TANDA BAIK per saham (pengguna 26 Des 2026: "Ya, pasang"). FREKUENSI SEJARAH, bukan ramalan. Dasar: PROTOKOL_bintang.txt (putaran 87).

Definisi DIKUNCI 26 Des 2026, sama dengan alat_uji/uji_bintang.py. Saham ramai = nilai transaksi tengah 60 hari >= Rp1 M, diperdagangkan >= 45 dari 60 hari, >= 271 hari data tanpa lompatan.
 1 harga / tutup tertinggi 250 hari di sepertiga teratas; 2 gejolak harian setahun di sepertiga terendah; 3 dividen dalam 365 hari; 4 rata-rata nilai 20 hari >= nilai tengah 250 hari sebelumnya.
JANGAN tampilkan 54% tanpa "46 dari 100 tetap rugi" dan "rata-rata untungnya tidak lebih besar".
Arsip dikunci sekali per hari bursa: arsip_skor/bintang-<tgl>.json (awan). Rapor nyata: daftar pertama tiap bulan, 120 hari bursa, batas gugur di PROTOKOL_bintang.txt.
Dipanggil naik_turun.py sesudah bendera; `python bintang.py` memasang ulang di kartu dan Jelajah yang sudah ada (pratinjau lokal).
"""
import glob, json, os, re, statistics as st
from datetime import date, datetime, timedelta, timezone
FOLDER = os.path.dirname(os.path.abspath(__file__)); HASIL = os.path.join(FOLDER, "hasil"); LAMA = 120
TABEL = ((31, 28, 37), (33, 31, 40), (41, 38, 28), (47, 45, 17), (54, 55, 9))       # BEI resmi 2021-2026: untung, mengalahkan rata-rata pasar, sempat -30% dalam 120 hari
WARNA = ("#8b949e", "#8b949e", "#d29922", "#7ee787", "#3fb950")
JUDUL = ("Lebih dekat ke puncak setahunnya daripada dua pertiga saham lain", "Geraknya lebih tenang daripada dua pertiga saham lain", "Membayar dividen 12 bulan terakhir", "Transaksi tidak mengering")


def hitung(cache):
    """({kode: (jumlah, [4 bool], [4 keterangan])}, tanggal, porsi saham <= 50% puncak)"""
    X = {}; akhir = [x["t"] for x in json.load(open(os.path.join(cache, "IHSG_15th.json"))) if x.get("c")][-1]; batas = (date.fromisoformat(akhir) - timedelta(days=365)).isoformat(); segar = (date.fromisoformat(akhir) - timedelta(days=7)).isoformat()
    for p in glob.glob(os.path.join(cache, "*_15th.json")):
        k = os.path.basename(p)[:-10]; q = os.path.join(cache, k + "_div.json")
        if k == "IHSG" or not os.path.exists(q):
            continue
        b = [(x["t"], x["c"], x["c"] * (x.get("v") or 0)) for x in json.load(open(p)) if x.get("c")][-271:]
        if len(b) < 271 or b[-1][0] < segar:
            continue
        c = [x[1] for x in b]; w = [x[2] for x in b]
        if st.median(w[-60:]) < 1e9 or sum(x > 0 for x in w[-60:]) < 45 or any(not .4 <= c[i] / c[i - 1] <= 2.5 for i in range(1, 271)):
            continue
        D = [t for t, u in json.load(open(q, encoding="utf-8")) if u and t <= akhir]; lm = st.median(w[1:-20])
        X[k] = (c[-1] / max(c[-250:]), st.pstdev(c[i] / c[i - 1] - 1 for i in range(22, 271)), max(D) if D else None, st.fmean(w[-20:]) / lm if lm else 0)
    if len(X) < 60:
        return {}, akhir, 0
    n = len(X) // 3; a = sorted(x[0] for x in X.values())[-n]; b = sorted(x[1] for x in X.values())[n - 1]; O = {}
    for k, (h, s, d, r) in X.items():
        B = [h >= a, s <= b, bool(d and d > batas), r >= 1]
        O[k] = (sum(B), B, [f"{100 * h:.0f}% dari harga tertinggi setahun, batasnya {100 * a:.0f}%", f"rata-rata gerak harian {100 * s:.1f}%, batasnya {100 * b:.1f}%".replace(".", ","), f"dividen terakhir tercatat {d}" if d else "belum ada dividen yang tercatat", f"transaksi 20 hari {100 * r:.0f}% dari biasanya"])
    return O, akhir, sum(x[0] <= .5 for x in X.values()) / len(X)


def kotak(x, jatuh=0):
    n, B, K = x; a = TABEL[n]
    return (f'<!--BINTANG--><div class="kotak" id="bintang"><h3>Tanda baik: <span style="color:{WARNA[n]}">{n} dari 4</span></h3><ul style="list-style:none;padding:0;margin:8px 0">'
            + "".join(f'<li style="margin:7px 0">{"✅" if B[j] else "▫️"} {"<b>" if B[j] else ""}{JUDUL[j]}{"</b>" if B[j] else ""}<br><span class="redup" style="font-size:12px">{K[j]}</span></li>' for j in range(4)) + "</ul>"
            f'<p>Dari 100 catatan saham ramai dengan {n if n else "nol"} tanda baik, <b>{a[0]} untung sesudah 120 hari bursa</b>, {100 - a[0]} tidak, dan {a[2]} sempat turun 30% (BEI 2021–2026).</p>'
            + (f'<p style="padding:8px 10px;border-left:3px solid #d29922;background:#2b2412"><b>Pasar sedang jatuh parah:</b> {100 * jatuh:.0f}% saham ramai tinggal separuh atau kurang dari puncaknya. Pada keadaan seperti ini di bursa luar, saham dengan 4 tanda tidak lebih sering mengalahkan pasar (40 lawan 44 dari 100). Yang tetap berlaku hanya risikonya yang lebih kecil. Di Indonesia urutannya masih sama, tetapi contohnya sedikit.</p>' if jatuh >= .3 else "") +
            '<details><summary>Bandingkan menurut jumlah tanda</summary><div class="gulir"><table><tr><th style="text-align:left">Tanda baik</th><th>Untung</th><th>Mengalahkan pasar</th><th>Sempat −30%</th></tr>'
            + "".join(f'<tr{" class=ini" if q == n else ""}><td>{q}</td><td>{t[0]}%</td><td>{t[1]}%</td><td>{t[2]}%</td></tr>' for q, t in enumerate(TABEL)) + "</table></div></details>"
            '<p class="redup">Ini soal seberapa sering, bukan seberapa besar: rata-rata untungnya tidak lebih besar daripada saham yang dekat puncak saja. Bukan sinyal beli dan bukan saran. <a href="../pembanding.html#bintang">Buktinya</a></p></div><!--/BINTANG-->')


def arsip(O, akhir):
    f = os.path.join(FOLDER, "arsip_skor") if os.environ.get("GITHUB_ACTIONS") else os.path.join(HASIL, "arsip_skor_lokal"); os.makedirs(f, exist_ok=True); p = os.path.join(f, f"bintang-{akhir}.json")
    w = datetime.now(timezone(timedelta(hours=7))); siang = akhir == w.date().isoformat() and (w.hour, w.minute) < (16, 45)   # sebelum 16:45 WIB belum harga penutupan: jangan dikunci
    if O and not siang and not os.path.exists(p):
        json.dump({"t": akhir, "n": {k: x[0] for k, x in sorted(O.items())}}, open(p, "w"))


def nilai(cache, folder=None, lama=LAMA):
    """daftar pertama tiap bulan -> [(tanggal, hari berjalan, {'4'|'01': [(untung, menang, sempat -30%)]})]; hanya yang genap bila hari == lama"""
    T = [x["t"] for x in json.load(open(os.path.join(cache, "IHSG_15th.json"))) if x.get("c")]; ix = {t: i for i, t in enumerate(T)}; A = {}; o = []
    for p in sorted(glob.glob(os.path.join(folder or os.path.join(FOLDER, "arsip_skor"), "bintang-20*.json"))):
        d = json.load(open(p)); d["t"] in ix and A.setdefault(d["t"][:7], d)
    for _, d in sorted(A.items()):
        i = ix[d["t"]] + 1; j = min(i + lama, len(T) - 1); H = {}
        if i >= len(T) or j <= i:
            continue
        for k in d["n"]:
            p = os.path.join(cache, k + "_15th.json")
            if not os.path.exists(p):
                continue
            b = [(x["t"], x["c"]) for x in json.load(open(p)) if x.get("c") and x["t"] <= T[j]]; m = [c for t, c in b if t <= T[i]]; w = [c for t, c in b if t >= T[i]]
            if not m or not w or any(not .4 <= w[z] / w[z - 1] <= 2.5 for z in range(1, len(w))):
                continue
            q = os.path.join(cache, k + "_div.json"); dv = sum(u for t, u in json.load(open(q)) if u and T[i] < t <= T[j]) if os.path.exists(q) else 0
            H[k] = ((w[-1] + dv) / m[-1] - 1, min(w) <= .7 * m[-1])
        if len(H) >= 60:
            u = st.fmean(r for r, _ in H.values()); g = {"4": [], "01": []}
            for k, (r, s) in H.items():
                if d["n"][k] in (0, 1, 4): g["4" if d["n"][k] == 4 else "01"].append((r > 0, r > u, s))
            o.append((d["t"], j - i, g))
    return o


def kalimat(cache, folder=None):
    o = nilai(cache, folder); G = [x for x in o if x[1] >= LAMA]; J = [x for x in o if x[1] < LAMA]
    pr = lambda L, g, i: 100 * st.fmean(z[i] for x in L for z in x[2][g]) if any(x[2][g] for x in L) else None
    def isi(L):
        a, b, c, d = pr(L, "4", 0), pr(L, "01", 0), pr(L, "4", 1), pr(L, "01", 1)
        return "kelompoknya kosong" if None in (a, b) else f"untung {a:.0f}% dengan 4 tanda dan {b:.0f}% dengan 0–1 tanda; mengalahkan rata-rata pasar {c:.0f}% dan {d:.0f}%"
    s = f"{len(G)} daftar bulanan sudah genap: {isi(G)}. " if G else "Belum ada daftar bulanan yang genap 120 hari bursa. "
    s += f"Yang masih berjalan ({len(J)} daftar, paling lama {max(x[1] for x in J)} hari): {isi(J)}. " if J else ""
    if len(G) >= 12:
        g = pr(G, "4", 0) > pr(G, "01", 0) and pr(G, "4", 1) > pr(G, "01", 1); s += "Batas gugur: <b>" + ("lolos" if g else "GUGUR") + "</b>. "
    return s + "Batas gugur yang dikunci: sesudah 12 daftar genap, 4 tanda harus lebih sering untung dan lebih sering mengalahkan pasar daripada 0–1 tanda. Kalau tidak, aturan ini dinyatakan gagal."


def pasang(cache):
    O, akhir, jatuh = hitung(cache); arsip(O, akhir); n = lc = 0
    for p in glob.glob(os.path.join(HASIL, "emiten", "*.html")):
        k = os.path.basename(p)[:-5]; h = open(p, encoding="utf-8", newline="").read()
        if k == "index":
            a = h.find("<script>var DATA="); z = h.find(";</script>", a)
            if a < 0 or z < 0:
                continue
            a += len("<script>var DATA="); D = json.loads(h[a:z])
            for d in D: d["tb"] = O[d["k"]][0] if d["k"] in O else None
            b = h[:a] + json.dumps(D, ensure_ascii=False).replace("</", "<\\/") + h[z:]
        else:
            b = re.sub(r"<!--BINTANG-->.*?<!--/BINTANG-->|<!--BINTANGL-->.*?<!--/BINTANGL-->", "", h, flags=re.S)
            if k in O:
                for jangkar in ("<!--BENDERA-->", "<!--/JATUH6-->", "<!--TAHAN3-->"):
                    if jangkar in b: b = b.replace(jangkar, jangkar + kotak(O[k], jatuh) if "/" in jangkar else kotak(O[k], jatuh) + jangkar, 1); n += 1; break
                if O[k][0] == 4:
                    b, i = re.subn(r'(<div class="redup">[^<]+ · [^<]+</div>)', lambda m: m.group(1) + "<!--BINTANGL--><a href='#bintang' title='Lebih sering untung menurut uji, tetapi 46 dari 100 tetap rugi; bukan sinyal beli' style='display:inline-block;margin:6px 6px 0 0;padding:3px 10px;border-radius:12px;background:#12261a;color:#7ee787;border:1px solid #3fb950;font-size:12px;text-decoration:none'>✅ 4 tanda baik</a><!--/BINTANGL-->", b, count=1); lc += i
        if b != h:
            with open(p, "w", encoding="utf-8", newline="") as f: f.write(b)
    print(f"Tanda baik {akhir}: {n} kartu, {lc} tanda di kepala; jumlah " + ", ".join(f"{j}: {sum(x[0] == j for x in O.values())}" for j in range(5)))


if __name__ == "__main__":
    from aturan_hari_ini import cache_terbaru
    pasang(cache_terbaru())

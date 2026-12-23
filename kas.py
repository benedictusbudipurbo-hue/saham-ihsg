"""KAS, KEWAJIBAN, PERSEDIAAN dibanding INDUSTRINYA (pengguna 23 Des 2026: "cash on hand ... dalam industri terkait", "juga liabilities/hutang", "hutang dalam industri bank sangat dominan", "hanya informasi seberapa lincah atau kesempatan ekspansi, jarang tercermin dari harga" -> dibingkai sebagai KELINCAHAN, bukan sinyal,
"beberapa industri kas on hand sangat menunjukkan sesuatu yang berharga, juga kadang inventory"). Protokol: PROTOKOL_kas.txt, uji: alat_uji/uji_kas.py.
Bank dinilai HANYA terhadap bank: simpanan nasabah = kewajiban tetapi bahan baku usahanya. Lembaga keuangan lain tidak diberi skor. Alat belajar, bukan nasihat investasi."""
import statistics as st

import sektor as K

TAK = 1e9        # "tanpa utang/bunga" = terbaik
SEHAT = ("K1", "K2", "K3", "K4", "K5"); BANK = ("B1", "B2", "B3")


def jenis(kode, nama, sektor):
    p = K.profil_untuk(kode, nama, sektor)
    if p == "bank":
        return "bank", "Bank"
    if sektor == "Financials":            # termasuk holding keuangan (PNLF: dana nasabah asuransi/bank tampak seperti kas sendiri)
        return "keuangan", "Lembaga keuangan"
    if p == "investasi":
        return "umum", "Investasi / holding"
    return "umum", sektor or "Lainnya"


def bagi(a, b):
    return None if a is None or not b else a / b


def ukuran(x, y, jn, mcap=None):
    """x = neraca tahun ini, y = tahun lalu (dict Yahoo). Semua: makin tinggi makin sehat, kecuali P3/P4 (makin tinggi makin menumpuk)."""
    kas = x.get("CashCashEquivalentsAndShortTermInvestments", x.get("CashAndCashEquivalents")); aset = x.get("TotalAssets"); ek = x.get("StockholdersEquity")
    ut = x.get("TotalDebt"); kw = x.get("TotalLiabilitiesNetMinorityInterest"); o = {}
    if jn == "bank":
        o["B1"] = bagi(ek, aset); o["B2"] = None if ek is None else -1e9 if ek <= 0 else -(ut or 0) / ek; o["B3"] = bagi(x.get("CashAndCashEquivalents"), aset)
        return o
    if not aset:
        return o
    pend = x.get("CurrentDebt") or 0
    if kas is not None:
        o["K1"] = kas / pend if pend > .001 * aset else TAK
        o["K2"] = None if ek is None else -1e9 if ek <= 0 else -((ut or 0) - kas) / ek
        o["P2"] = kas / aset
        if mcap:
            o["P1"] = (kas - (ut or 0)) / mcap
    o["K3"] = bagi(x.get("CurrentAssets"), x.get("CurrentLiabilities"))
    if kw is not None and ek is not None:
        o["K4"] = -1e9 if ek <= 0 else -kw / ek
    b = x.get("InterestExpense")
    if x.get("EBIT") is not None:
        o["K5"] = x["EBIT"] / b if b and b > .0005 * aset else TAK if x["EBIT"] > 0 else -TAK
    s, s0, p, p0 = x.get("Inventory"), y.get("Inventory"), x.get("OperatingRevenue", x.get("TotalRevenue")), y.get("OperatingRevenue", y.get("TotalRevenue"))
    if s and s0 and p and p0 and p > 0 and p0 > 0 and s >= .05 * aset:
        o["P3"] = s / s0 - p / p0; o["P4"] = (s / p) / (s0 / p0) - 1
    return o


def persentil(nilai):
    """{kode: angka} -> {kode: 0..1}, seri = rata-rata peringkat."""
    u = sorted(nilai.values()); n = len(u)
    import bisect
    return {k: (bisect.bisect_left(u, v) + bisect.bisect_right(u, v)) / 2 / n for k, v in nilai.items()}


def skor(kelompok):
    """kelompok = {kode: ukuran()} satu sektor satu tahun -> {kode: (skor 0..1, {ukuran: persentil})}; None bila < 5 saham."""
    if len(kelompok) < 5:
        return {}
    P = {}
    for u in SEHAT + BANK:
        v = {k: d[u] for k, d in kelompok.items() if d.get(u) is not None}
        if len(v) >= 5:
            for k, q in persentil(v).items():
                P.setdefault(k, {})[u] = q
    return {k: (st.fmean(d.values()), d) for k, d in P.items() if len(d) >= (3 if any(u in d for u in SEHAT) else 2)}


# ================================================================ halaman (sesudah keluar.py)
def free_float():
    """free_float.csv DIISI TANGAN dari sumber publik (daftar lengkap BEI tidak bisa dibaca program). {kode: (persen, tanggal, sumber)}"""
    import csv, os
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "free_float.csv")
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8-sig") as f:
        return {r["kode"]: (float(r["persen"]), r["per_tanggal"], r["sumber"]) for r in csv.DictReader(f)}


def _rp(v):
    a = abs(v); s = "−" if v < 0 else ""
    return s + (f"Rp{a / 1e12:,.1f} T" if a >= 1e12 else f"Rp{a / 1e9:,.0f} M").replace(",", "#").replace(".", ",").replace("#", ".")


def _x(v):
    return "–" if v is None else f"{v:.2f}x".replace(".", ",").replace("-", "−")


def _p(v, tanda=False):
    return "–" if v is None else (f"{100 * v:+.0f}%" if tanda else f"{100 * v:.0f}%").replace("-", "−")


def kotak(k, d, g, pos, uji, ff, kuartal):
    """d = data saham, g = {ukuran: [nilai saham satu kelompok]}, pos = (skor 0..1, rincian) atau None."""
    o = ['<div class="kotak" id="kas"><h3>Kelincahan keuangan: kas, utang, persediaan</h3><p class="redup">Menunjukkan seberapa leluasa perusahaan bergerak: berekspansi, membeli saat murah, atau bertahan saat sulit. <b>Bukan petunjuk arah harga.</b></p>']
    if d:
        x, u, jn, kl, kr = d["x"], d["u"], d["jn"], d["kl"], d["kr"]; A = lambda j: None if x.get(j) is None else x[j] * kr
        kas = A("CashCashEquivalentsAndShortTermInvestments") if x.get("CashCashEquivalentsAndShortTermInvestments") is not None else A("CashAndCashEquivalents")
        md = lambda q: st.median(g[q]) if len(g.get(q, [])) >= 5 else None
        def baris(nm, nilai, q, fmt, balik=False):
            v = u.get(q); m = md(q)
            if v is None or (jn == "keuangan" and q not in ("P2", "K4")):
                return ""
            t = "tanpa" if abs(v) >= TAK * .99 else fmt(-v if balik else v); tm = "–" if m is None else "tanpa" if abs(m) >= TAK * .99 else fmt(-m if balik else m)
            r = (pos[1].get(q) if pos else None); r = r if r is not None else persentil(dict(enumerate(g[q] + [v])))[len(g[q])] if m is not None else None
            w = "" if r is None else "pos" if r > 2 / 3 else "neg" if r <= 1 / 3 else ""
            if q == "P3" and w:
                w = "neg" if w == "pos" else "pos"
            return f'<tr><td class="kiri">{nm}</td><td>{nilai}</td><td>{t}</td><td>{tm}</td><td class="{w}">{"–" if r is None else f"{100 * r:.0f}%"}</td></tr>'
        if pos:
            s = "sehat" if d["st"] == "sehat" else "rapuh" if d["st"] == "rapuh" else "tengah"
            o.append(f'<p><b class="{"pos" if s == "sehat" else "neg" if s == "rapuh" else "kun"}">{dict(sehat="Ruang gerak lebih luas", rapuh="Ruang gerak lebih sempit", tengah="Ruang gerak rata-rata")[s]}</b> dibanding {d["n"]} saham likuid di kelompok <b>{kl}</b> (laporan tahun {d["th"]}).</p>')
        if jn == "bank":
            o.append('<p><b>Bank dibaca berbeda.</b> Sebagian besar kewajibannya adalah simpanan nasabah, yaitu bahan baku usahanya, bukan tanda bahaya. Karena itu hanya dibanding sesama bank.</p>')
        elif jn == "keuangan":
            o.append('<p><b>Lembaga keuangan.</b> Berutang adalah bagian dari usahanya, jadi alat ini tidak menilai ruang geraknya.</p>')
        T = ""
        if jn == "bank":
            T += baris("Modal / total aset", _rp(A("StockholdersEquity")) if x.get("StockholdersEquity") else "–", "B1", lambda v: f"{100 * v:.1f}%".replace(".", ","))
            T += baris("Pinjaman di luar simpanan / modal", _rp(A("TotalDebt") or 0), "B2", _x, True) + baris("Kas / total aset", _rp(kas or 0), "B3", lambda v: f"{100 * v:.1f}%".replace(".", ","))
        else:
            ut, ek, kw = A("TotalDebt") or 0, A("StockholdersEquity"), A("TotalLiabilitiesNetMinorityInterest")
            T += baris("Kas + investasi pendek / aset", _rp(kas) if kas is not None else "–", "P2", _p)
            T += baris("Kas / utang jatuh tempo ≤ 1 tahun", _rp(A("CurrentDebt") or 0), "K1", _x)
            if ek and ek > 0:
                T += baris("Utang bersih / modal (minus = kas lebih besar)", _rp(ut - (kas or 0)), "K2", _x, True) + baris("Total kewajiban / modal", _rp(kw or 0), "K4", _x, True)
            T += baris("Aset lancar / kewajiban lancar", _rp(A("CurrentLiabilities") or 0), "K3", _x)
            T += baris("Laba usaha / beban bunga", _rp(A("InterestExpense") or 0), "K5", _x) + baris("Kas bersih / nilai pasar", "", "P1", lambda v: _p(v, True))
            T += baris("Persediaan tumbuh dikurangi penjualan tumbuh", _rp(A("Inventory") or 0), "P3", lambda v: _p(v, True))
        if T:
            o.append('<div class="gulir"><table><tr><th class="kiri">Ukuran</th><th>Jumlah</th><th>Saham ini</th><th>Tengah kelompok</th><th>Di atas … kelompok</th></tr>' + T + "</table></div>")
        if x.get("StockholdersEquity") is not None and x["StockholdersEquity"] <= 0:
            o.append('<p class="neg"><b>Modal negatif:</b> kewajiban lebih besar daripada seluruh aset.</p>')
        ks, ut = (max((kuartal.get(j) or {}).items(), default=None) for j in ("CashAndCashEquivalents", "TotalDebt"))
        if ks and ut and ks[0] > f'{d["th"]}-12-31':
            o.append(f"<p>Kuartal terbaru ({ks[0]}): kas {_rp(ks[1])}, utang berbunga {_rp(ut[1])} (per {ut[0]}).</p>")
        if u.get("P3") is not None and u["P3"] > .15:
            o.append('<p class="kun">Persediaan tumbuh jauh lebih cepat daripada penjualan. Bisa karena barang menumpuk, bisa juga stok disiapkan untuk musim ramai atau proyek; cek catatan laporan keuangan.</p>')
        mi, em = (max((kuartal.get(j) or {}).items(), default=(0, 0))[1] for j in ("MinorityInterest", "StockholdersEquity"))
        mn = "Sebagian kas berada di anak usaha yang tidak dimiliki penuh, jadi tidak semuanya milik pemegang saham induk. " if em and mi > .15 * em else ""
        if jn == "umum" and (u.get("P1") or 0) >= .3:
            o.append(f"<p><b>Kas yang belum dihargai pasar:</b> kas bersihnya setara {_p(u['P1'])} nilai pasar perusahaan. {mn}Harga bisa lama tidak mencerminkannya; yang perlu dilihat adalah rencana pemakaiannya (ekspansi, akuisisi, dividen, atau dibiarkan diam).</p>")
        if pos and jn == "umum":
            a, b = uji["sehat|250"]["atas"], uji["sehat|250"]["bawah"]
            o.append(f'<p class="redup"><b>Kekuatan bukti:</b> jarang tercermin di harga. Di uji, saham yang ruang geraknya luas tidak konsisten mengungguli yang sempit, jadi ini tidak masuk skor. Yang terlihat hanya risikonya: rugi lebih dari 30% dalam 12 bulan (dibanding saham tengah) terjadi pada {_p(a["rugi30"])} saham yang ruang geraknya luas dan {_p(b["rugi30"])} yang sempit. Hanya 3 tahun data.</p>')
        elif jn == "bank":
            o.append('<p class="redup">Kredit macet (NPL), kecukupan modal (CAR), dan dana murah (CASA) lebih penting untuk bank, tetapi tidak ada di data Yahoo. Lihat laporan bank itu sendiri. Di uji yang kecil (3 tahun), modal dan kas tebal tidak membuat saham bank lebih unggul.</p>')
    else:
        o.append('<p class="redup">Neraca tahunan tidak tersedia di Yahoo.</p>')
    if ff:
        kecil = ff[0] < 15
        o.append(f'<p class="{"neg" if ff[0] < 7.5 else "kun" if kecil else ""}"><b>Free float {str(ff[0]).replace(".", ",")}%</b> (per {ff[1]}, <a href="{ff[2]}">sumber</a>). '
                 + ("Di bawah batas minimum BEI 15%. Sedikit saham yang beredar membuat harga mudah bergeser dan pola grafik kurang bermakna. Pantau rencana pelepasan saham, atau sanksi sampai suspensi dan delisting bila tidak dipenuhi." if kecil else "Di atas batas minimum BEI 15%.") + "</p>")
    else:
        o.append('<p class="redup">Free float: belum tercatat di alat ini. Bukan berarti aman; cek laporan registrasi pemegang efek di situs BEI.</p>')
    return "".join(o) + "</div>"


def main():
    import csv, glob, json, os
    import fundamental as F
    FD = os.path.dirname(os.path.abspath(__file__)); EM = os.path.join(FD, "hasil", "emiten")
    p = os.path.join(EM, "index.html"); s = open(p, encoding="utf-8").read(); a = s.index("<script>var DATA=") + 17; b = s.index(";</script>", a); D = json.loads(s[a:b])
    E = {r["kode"]: r for r in csv.DictReader(open(os.path.join(FD, "daftar_emiten.csv"), encoding="utf-8-sig"))}
    uji = json.load(open(os.path.join(FD, "uji_kas.json"))); FF = free_float(); X, G = {}, {}
    for d in D:
        k = d["k"]; e = E.get(k, {"nama": d.get("n", ""), "sektor": ""})
        fs = sorted(glob.glob(os.path.join(FD, "cache", "20*", k + "_fund.json")))
        f = json.load(open(fs[-1], encoding="utf-8")) if fs else {}
        L = f.get("lap") or {}; th = max((t for t, v in L.items() if v.get("TotalAssets")), default=None)
        if not th:
            continue
        jn, kl = jenis(k, e["nama"], e["sektor"]); kr = F.kurs(f.get("mu", "IDR")); x = L[th]; sh = x.get("OrdinarySharesNumber")
        X[k] = dict(x=x, jn=jn, kl=kl, kr=kr, th=th, u=ukuran(x, L.get(str(int(th) - 1)) or {}, "bank" if jn == "bank" else "umum", sh * d["h"] / kr if sh and d.get("h") else None))
        G.setdefault(kl, {})[k] = X[k]["u"]
    S = {}
    for kl, g in G.items():
        if kl != "Lembaga keuangan":
            z = skor(g); S.update(z); q = persentil({k: v[0] for k, v in z.items()}) if z else {}
            for k in g:
                X[k]["st"] = None if k not in q else "sehat" if q[k] > 2 / 3 else "rapuh" if q[k] <= 1 / 3 else "tengah"; X[k]["n"] = len(g)
    n = 0
    for d in D:
        k = d["k"]; x = X.get(k); d["kd"] = x.get("st") if x else None; d["ff"] = FF[k][0] if k in FF else None
        v = x["u"].get("P1") if x and x["jn"] == "umum" else None; d["kp"] = None if v is None else round(100 * v)
        c = os.path.join(EM, k + ".html")
        if not os.path.exists(c):
            continue
        h = open(c, encoding="utf-8").read()
        if "<!--KAS-->" not in h:
            continue
        q = os.path.join(FD, "arsip_kuartal", k + ".json"); ku = json.load(open(q)) if os.path.exists(q) else {}
        g = {}
        for u in (G[x["kl"]].values() if x else ()):
            for m, v in u.items():
                if v is not None:
                    g.setdefault(m, []).append(v)
        try:                                  # hitung dulu, baru buka berkas (galat tidak boleh mengosongkan kartu)
            baru = h.replace("<!--KAS-->", kotak(k, x, g, S.get(k), uji, FF.get(k), ku))
        except Exception as g_:
            print("  gagal", k, repr(g_)); baru = h.replace("<!--KAS-->", "")
        open(c, "w", encoding="utf-8").write(baru); n += 1
    open(p, "w", encoding="utf-8").write(s[:a] + json.dumps(D, ensure_ascii=False).replace("</", "<\\/") + s[b:])
    print(f"Kas & kewajiban: {len(X)} saham punya neraca, {n} kartu, free float tercatat {sum(d['ff'] is not None for d in D)} dari {len(D)} saham di jelajah.")


if __name__ == "__main__":
    main()

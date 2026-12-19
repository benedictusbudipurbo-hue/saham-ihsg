"""
Siklus dan waktu per saham + uji mundurnya (kotak <!--SIKLUS--> dan baris Sekilas <!--SIKLUS_SK--> di kartu).

1. Musim bulanan: median kenaikan per bulan kalender 15 tahun + persen tahun naik. Uji walk-forward: perkiraan
   bulan depan = rata-rata bulan yang sama di tahun-tahun SEBELUMNYA (min 5 tahun), dibandingkan antar-saham
   pada bulan yang sama (korelasi peringkat dengan hasil dikurangi median semua saham).
2. Waktu dividen: bulan cum/ex biasanya, dan perilaku harga 20 hari bursa sebelum dan 10 hari sesudah tanggal
   ex (dikurangi median semua saham pada hari yang sama).
3. Siklus tren (episode MA200 dari puncak.py): berapa lama tren naik/turun biasanya di saham ini, dan umur
   tren sekarang. Uji: apakah tren yang sudah "lebih tua dari biasanya" lebih cepat berbalik?
Alat belajar, bukan nasihat investasi.
"""
import bisect
import glob
import json
import math
import os
import statistics
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import puncak as P
import ringkasan as RK
import uji_backtest as U

FOLDER = os.path.dirname(os.path.abspath(__file__))
HASIL = os.path.join(FOLDER, "hasil")
BLN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def bulanan(b):
    """{(tahun, bulan): log kenaikan bulan itu} dari penutupan akhir bulan."""
    akhir = {}
    for x in b:
        akhir[(x["t"].year, x["t"].month)] = x["c"]
    ks = sorted(akhir)
    out = {}
    for a, k in zip(ks, ks[1:]):
        if akhir[a] > 0 and akhir[k] > 0 and (k[0] * 12 + k[1]) - (a[0] * 12 + a[1]) == 1:
            out[k] = math.log(akhir[k] / akhir[a])
    return out


def muat_div(cache, kode):
    p = os.path.join(cache, f"{kode}_div.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return []


def pr(v):
    return RK.pct(100 * v)


# ------------------------------------------------------------------ uji
def uji_musim(bln_all):
    """Walk-forward musim bulanan: IC per bulan uji dan selisih kuintil atas-bawah."""
    per_bulan = {}
    for k, m in bln_all.items():
        for (th, bl), r in m.items():
            if th < 2017:
                continue
            lalu = [m[(y, bl)] for y in range(th - 15, th) if (y, bl) in m]
            if len(lalu) >= 5:
                per_bulan.setdefault((th, bl), []).append((statistics.mean(lalu), r))
    ics, spread = [], []
    for kunci, xs in per_bulan.items():
        if len(xs) < 40:
            continue
        med = statistics.median(r for _, r in xs)
        p = [a for a, _ in xs]
        q = [r - med for _, r in xs]
        ics.append(_ic(p, q))
        urut = sorted(xs, key=lambda x: x[0])
        n5 = len(urut) // 5
        spread.append(statistics.median(r for _, r in urut[-n5:]) - statistics.median(r for _, r in urut[:n5]))
    if not ics:
        return None
    return {"ic": statistics.mean(ics), "pos": sum(1 for v in ics if v > 0) / len(ics), "n": len(ics),
            "spread": statistics.median(spread), "spread_pos": sum(1 for v in spread if v > 0) / len(spread)}


def _rank(xs):
    o = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    for k, i in enumerate(o):
        r[i] = k
    return r


def _ic(a, b):
    ra, rb = _rank(a), _rank(b)
    ma, mb = statistics.mean(ra), statistics.mean(rb)
    sa = math.sqrt(sum((x - ma) ** 2 for x in ra))
    sb = math.sqrt(sum((x - mb) ** 2 for x in rb))
    return sum((x - ma) * (y - mb) for x, y in zip(ra, rb)) / (sa * sb) if sa and sb else 0.0


class Pembanding:
    """Median kenaikan semua saham di jendela tanggal yang SAMA (bukan jumlah median harian: itu bias,
    karena banyak saham kecil diam di hari biasa sehingga median harian ~0)."""
    def __init__(self, data):
        self.harga = {k: {x["t"]: x["c"] for x in b if x["c"] > 0} for k, b in data.items()}
        self.simpan = {}

    def median(self, t0, t1):
        if (t0, t1) not in self.simpan:
            xs = [math.log(h[t1] / h[t0]) for h in self.harga.values() if t0 in h and t1 in h]
            self.simpan[(t0, t1)] = statistics.median(xs) if len(xs) >= 20 else None
        return self.simpan[(t0, t1)]


def lebih_jendela(b, i0, i1, medh):
    """Kenaikan log dari penutupan i0 ke i1 dikurangi median semua saham di jendela yang sama."""
    if i0 < 0 or i1 >= len(b) or b[i0]["c"] <= 0 or b[i1]["c"] <= 0:
        return None
    m = medh.median(b[i0]["t"], b[i1]["t"])
    return None if m is None else math.log(b[i1]["c"] / b[i0]["c"]) - m


def peristiwa_dividen(b, div, medh):
    tg = [x["t"] for x in b]
    out = []
    for d, v in div:
        t = date.fromisoformat(d)
        i = bisect.bisect_left(tg, t)                 # hari ex (atau hari bursa sesudahnya)
        if i >= len(b) or i < 21 or not v:
            continue
        y = v / b[i - 1]["c"] if b[i - 1]["c"] else 0
        if y < 0.01:                                   # dividen kecil tak terlihat di harga
            continue
        seb = lebih_jendela(b, i - 21, i - 1, medh)
        ses = lebih_jendela(b, i - 1, min(i + 10, len(b) - 1), medh)
        if seb is not None and ses is not None and i + 10 < len(b):
            out.append({"t": t, "y": y, "seb": seb, "ses": ses, "ses_tot": ses + math.log(1 + y)})
    return out


def uji_umur(data, medh, tgl_uji):
    """Pada tanggal uji di tengah tren MA200: umur tren vs median durasi episode SELESAI saham itu sebelumnya."""
    hasil = {1: {"tua": [], "muda": []}, -1: {"tua": [], "muda": []}}
    for k, b in data.items():
        eps = P.episode(b, 200, 20, 10)
        idx = {x["t"]: i for i, x in enumerate(b)}
        for t in tgl_uji:
            i = idx.get(t)
            if i is None or i + 63 >= len(b):
                continue
            jalan = [e for e in eps if e["s"] <= i and (e["e"] is None or e["e"] > i)]
            if not jalan:
                continue
            e = jalan[0]
            selesai = [x["akhir"] - x["s"] for x in eps if x["arah"] == e["arah"] and x["e"] is not None and x["e"] < i]
            if len(selesai) < 3:
                continue
            r = lebih_jendela(b, i, i + 63, medh)
            if r is None:
                continue
            (hasil[e["arah"]]["tua" if i - e["s"] > statistics.median(selesai) else "muda"]).append(r)
    return {a: {g: (statistics.median(v), len(v)) for g, v in x.items() if v} for a, x in hasil.items()}


# ------------------------------------------------------------------ kotak
def kotak(kode, b, m, div_ev, div, uj, t_kini):
    # 1. musim
    sel, bulan_kini = [], t_kini.month
    depan = [(bulan_kini + j - 1) % 12 + 1 for j in range(1, 4)]
    stat = {}
    for bl in range(1, 13):
        xs = [r for (th, b_), r in m.items() if b_ == bl]
        if len(xs) >= 5:
            stat[bl] = (math.exp(statistics.median(xs)) - 1, sum(1 for r in xs if r > 0) / len(xs), len(xs))
    W, H = 900, 150
    sv = [f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" font-family="system-ui" font-size="12">']
    mx = max([abs(v[0]) for v in stat.values()] + [0.01])
    for bl in range(1, 13):
        x = 20 + (bl - 1) * 72
        if bl in depan:
            sv.append(f'<rect x="{x - 2}" y="2" width="68" height="{H - 4}" fill="#1f6feb" opacity=".15" rx="4"/>')
        if bl in stat:
            v, p, n = stat[bl]
            hgt = 45 * abs(v) / mx
            y = 60 - hgt if v >= 0 else 60
            w = "#3fb950" if v >= 0 else "#f85149"
            sv.append(f'<rect x="{x + 12}" y="{y:.1f}" width="40" height="{max(hgt, 1):.1f}" fill="{w}" rx="2"/>'
                      f'<text x="{x + 32}" y="{(y - 4) if v >= 0 else (y + hgt + 13):.1f}" fill="#e6edf3" text-anchor="middle">{pr(v)}</text>'
                      f'<text x="{x + 32}" y="128" fill="#8b949e" text-anchor="middle">naik {100 * p:.0f}%</text>')
        sv.append(f'<text x="{x + 32}" y="145" fill="#c9d1d9" text-anchor="middle">{BLN[bl - 1]}</text>')
    sv.append(f'<line x1="20" x2="{W - 20}" y1="60" y2="60" stroke="#30363d"/></svg>')
    dep_txt = "; ".join(f"{BLN[bl - 1]} median {pr(stat[bl][0])} (naik {100 * stat[bl][1]:.0f}% dari {stat[bl][2]} tahun)"
                        for bl in depan if bl in stat)
    um = uj["musim"]
    vonis_m = ("" if not um else
               f"Uji walk-forward semua saham ({um['n']} bulan uji): pola bulan yang sama tahun-tahun sebelumnya memberi korelasi "
               f"{um['ic']:+.3f} dengan hasil bulan itu (searah di {100 * um['pos']:.0f}% bulan); 20% saham dengan musim terbaik vs "
               f"20% terburuk: {pr(um['spread'])} per bulan. ".replace(".", ",", 1) +
               ("<b>Kesimpulan: musim bulanan per saham setara tebakan</b>; pakai sebagai gambaran, bukan alasan beli/jual."
                if abs(um["ic"]) < 0.02 else
                "<b>Kesimpulan: ada efek kecil</b>, terlalu kecil untuk dipakai sendiri."))
    # 2. dividen
    bln_ex = [int(d[5:7]) for d, v in div if d >= f"{t_kini.year - 5}-01-01"]
    tdiv = ""
    if bln_ex:
        hit = {}
        for bl in bln_ex:
            hit[bl] = hit.get(bl, 0) + 1
        biasa = sorted(hit, key=lambda x: -hit[x])[:2]
        sendiri = ""
        if div_ev:
            sendiri = (f" Di saham ini ({len(div_ev)} kali dividen ≥ 1%): 20 hari bursa sebelum tanggal ex median "
                       f"{pr(math.exp(statistics.median(e['seb'] for e in div_ev)) - 1)} di atas saham biasa; 10 hari sesudahnya harga "
                       f"{pr(math.exp(statistics.median(e['ses'] for e in div_ev)) - 1)} (termasuk dividen "
                       f"{pr(math.exp(statistics.median(e['ses_tot'] for e in div_ev)) - 1)}).")
        ud = uj["div"]
        tdiv = (f"<p><b>Waktu dividen:</b> 5 tahun terakhir tanggal ex biasanya di bulan "
                f"{' dan '.join(BLN[x - 1] for x in sorted(biasa))}.{sendiri}</p>" +
                (f"<p class='redup'>Semua saham ({ud['n']} dividen ≥ 1%): 20 hari sebelum ex median {pr(ud['seb'])} di atas saham biasa "
                 f"(naik lebih dari saham biasa di {100 * ud['seb_pos']:.0f}% kejadian); 10 hari sesudah ex harga {pr(ud['ses'])}, "
                 f"termasuk dividen {pr(ud['ses_tot'])}. Artinya harga turun kira-kira sebesar dividen saat ex, dan kenaikan "
                 f"menjelang ex {'kecil' if abs(ud['seb']) < 0.01 else 'cukup terlihat'}.</p>" if ud else ""))
    # 3. siklus tren
    eps = P.episode(b, 200, 20, 10)
    i_k = len(b) - 1
    selesai = {a: [e for e in eps if e["arah"] == a and e["e"] is not None] for a in (1, -1)}
    jalan = [e for e in eps if e["e"] is None]
    def bln_(h):
        return f"±{h / 21:.0f} bulan".replace(".", ",") if h >= 21 else f"{h} hari bursa"
    ts = []
    for a, nm in ((1, "naik"), (-1, "turun")):
        xs = selesai[a]
        if len(xs) >= 2:
            dur = [e["akhir"] - e["s"] for e in xs]
            ger = [math.exp(e["z"] * e["vol"]) - 1 if a == 1 else math.exp(-e["z"] * e["vol"]) - 1 for e in xs]
            ts.append(f"tren {nm} {len(xs)} kali, lamanya median {bln_(statistics.median(dur))} "
                      f"(terpendek {bln_(min(dur))}, terpanjang {bln_(max(dur))}), geraknya median {pr(statistics.median(ger))}")
    kini_t = ""
    if jalan:
        e = jalan[0]
        umur = i_k - e["s"]
        xs = [x["akhir"] - x["s"] for x in selesai[e["arah"]]]
        lebih = sum(1 for d in xs if d < umur) / len(xs) if xs else None
        kini_t = (f"Sekarang: tren {'naik' if e['arah'] == 1 else 'turun'} sejak {e['t_s'].strftime('%d-%m-%Y')} ({bln_(umur)})"
                  + (f", sudah lebih lama dari {100 * lebih:.0f}% tren {'naik' if e['arah'] == 1 else 'turun'} saham ini dulu." if lebih is not None else "."))
    else:
        kini_t = "Sekarang tidak sedang dalam tren MA200 yang jelas (harga dan MA200 tidak searah)."
    uu = uj["umur"]
    vonis_u = ""
    if uu.get(1, {}).get("tua") and uu.get(1, {}).get("muda"):
        vonis_u = (f"Uji semua saham: 3 bulan sesudahnya, tren naik yang sudah lebih tua dari biasanya {pr(math.exp(uu[1]['tua'][0]) - 1)} "
                   f"vs yang masih muda {pr(math.exp(uu[1]['muda'][0]) - 1)} dibanding saham biasa")
        if uu.get(-1, {}).get("tua") and uu.get(-1, {}).get("muda"):
            vonis_u += (f"; tren turun yang tua {pr(math.exp(uu[-1]['tua'][0]) - 1)} vs muda {pr(math.exp(uu[-1]['muda'][0]) - 1)}")
        vonis_u += ". Umur tren saja bukan tanda pasti berbalik."
    box = f"""<div class="kotak"><h4>Siklus dan waktu saham ini</h4>
<p><b>Musim bulanan</b> (median kenaikan harga per bulan kalender, 15 tahun; 3 bulan ke depan ditandai biru): {dep_txt}.</p>
{''.join(sv)}
<p class="redup">{vonis_m}</p>
{tdiv}
<p><b>Siklus tren besar (MA200):</b> {'; '.join(ts) if ts else 'episode tren lampau terlalu sedikit'}. {kini_t}</p>
<p class="redup">{vonis_u}</p>
<p class="redup">Laporan keuangan dan pengumuman (RUPS, dividen, aksi korporasi) sering menggerakkan harga lebih kuat dari musim; lihat
"Kapan terlihat" di tabel arah KPI. Alat belajar, bukan nasihat investasi.</p></div>"""
    sk_bl = depan[0]
    sk = (f"<li>Musim {BLN[sk_bl - 1]}: median {pr(stat[sk_bl][0])} (naik {100 * stat[sk_bl][1]:.0f}% tahun)"
          f" · {kini_t.split(',')[0].replace('Sekarang: ', '')}</li>" if sk_bl in stat else "")
    return box, sk


def main():
    cache = U.folder_cache()
    kode = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(HASIL, "emiten", "*.html"))
                  if not p.endswith("index.html"))

    def satu(k):
        try:
            return k, U.muat(cache, k)
        except Exception:
            return k, None

    with ThreadPoolExecutor(6) as ex:
        data = {k: b for k, b in ex.map(satu, kode) if b}
    medh = Pembanding(data)
    bln_all = {k: bulanan(b) for k, b in data.items()}
    divs = {k: muat_div(cache, k) for k in data}
    ev = {k: peristiwa_dividen(data[k], divs[k], medh) for k in data}
    semua = [e for v in ev.values() for e in v]
    ud = None
    if semua:
        ud = {"n": len(semua), "seb": math.exp(statistics.median(e["seb"] for e in semua)) - 1,
              "seb_pos": sum(1 for e in semua if e["seb"] > 0) / len(semua),
              "ses": math.exp(statistics.median(e["ses"] for e in semua)) - 1,
              "ses_tot": math.exp(statistics.median(e["ses_tot"] for e in semua)) - 1}
    import takut_serakah as T
    tgl = [t for t, _ in T.ihsg(cache)]
    uj = {"musim": uji_musim(bln_all), "div": ud, "umur": uji_umur(data, medh, set(tgl[260::21]))}
    t_kini = max(b[-1]["t"] for b in data.values())
    n = 0
    for k, b in data.items():
        p = os.path.join(HASIL, "emiten", f"{k}.html")
        with open(p, encoding="utf-8") as f:
            s = f.read()
        if "<!--SIKLUS-->" not in s:
            continue
        try:
            box, sk = kotak(k, b, bln_all[k], ev[k], divs[k], uj, t_kini)
        except Exception as ex_:
            print(f"  {k}: siklus gagal ({ex_})")
            continue
        s = s.replace("<!--SIKLUS-->", box).replace("<!--SIKLUS_SK-->", sk)
        with open(p, "w", encoding="utf-8") as f:
            f.write(s)
        n += 1
    um = uj["musim"]
    print(f"Siklus: ditempel ke {n} kartu.")
    if um:
        print(f"  musim bulanan: IC {um['ic']:+.3f}, searah {100 * um['pos']:.0f}% dari {um['n']} bulan, kuintil atas-bawah {100 * um['spread']:+.2f}%/bln "
              f"(positif {100 * um['spread_pos']:.0f}%)")
    if ud:
        print(f"  dividen ({ud['n']}): 20 hari sebelum ex {100 * ud['seb']:+.2f}% vs biasa (positif {100 * ud['seb_pos']:.0f}%), "
              f"10 hari sesudah {100 * ud['ses']:+.2f}% (dengan dividen {100 * ud['ses_tot']:+.2f}%)")
    for a, x in uj["umur"].items():
        print(f"  umur tren {'naik' if a == 1 else 'turun'}: " + ", ".join(f"{g} {100 * (math.exp(v[0]) - 1):+.1f}% (n={v[1]})" for g, v in x.items()))


if __name__ == "__main__":
    main()

"""RAMALAN PAGI (24 Des 2026): pasar AS semalam -> arah saham tertentu hari ini, dihitung SEBELUM BEI buka. Dasar: PROTOKOL_niche3.txt N.

Sinyal z = perubahan seri AS dari penutupan terakhir sebelum hari bursa BEI sebelumnya sampai penutupan terakhir, dibagi gejolak 60 hari x akar(jumlah sesi).
Sasaran = harga TUTUP hari ini dibanding TUTUP kemarin (bukan dari harga buka: pembukaan biasanya sudah ikut bergerak).
Aturan DIKUNCI 24 Des 2026, jangan digeser; rapor menilai kejadian sejak tanggal itu.
  python pagi.py            unduh + hitung -> pagi.json (dijalankan .github/workflows/pagi.yml tiap subuh, lalu disimpan ke repo)
  python pagi.py --halaman  tulis hasil/pagi.html (membaca pagi.json terbaru langsung dari GitHub, jadi tidak perlu menerbitkan ulang situs)
Alat belajar, bukan nasihat investasi.
"""
import bisect, glob, json, math, os, statistics as st, sys, time, urllib.parse, urllib.request
from datetime import date, datetime, timedelta, timezone
F = os.path.dirname(os.path.abspath(__file__)); MULAI = "2026-12-24"; WIB = timezone(timedelta(hours=7)); MENTAH = "https://raw.githubusercontent.com/benedictusbudipurbo-hue/saham-ihsg/main/pagi.json"
SERI = {"XLE": "saham energi AS (XLE)", "FCX": "Freeport, tembaga dan emas (FCX)", "SPY": "bursa saham AS (SPY)", "GDX": "saham tambang emas (GDX)"}
# saham, seri, ambang (bertanda), terbukti?, [n, tepat % tanpa hari diam] di 2015-19 / 2020-22 / 2023-26, biasa
ATURAN = [("ELSA", "XLE", -1.5, True, [82, 87], [48, 79], [55, 75], 54), ("INCO", "FCX", -1.5, True, [80, 82], [47, 85], [56, 79], 54), ("MEDC", "XLE", -1.5, True, [78, 76], [45, 76], [59, 81], 54),
          ("ANTM", "FCX", -1.5, True, [78, 74], [47, 81], [58, 74], 54), ("IHSG", "SPY", -2, True, [35, 71], [35, 71], [34, 71], 48),
          ("IHSG", "FCX", 2, False, [40, 82], [28, 75], [24, 71], 52), ("PSAB", "GDX", 2, False, [26, 73], [24, 75], [28, 79], 45)]


def ambil(sim):
    for coba in range(4):
        try:
            u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sim)}?range=2y&interval=1d"
            d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=25))["chart"]["result"][0]
            g = d["meta"]["gmtoffset"]; q = d["indicators"]["quote"][0]; adj = (d["indicators"].get("adjclose") or [{}])[0].get("adjclose") or q["close"]
            o = {time.strftime("%Y-%m-%d", time.gmtime(t + g)): (a if sim in SERI else c, v or 0) for t, c, a, v in zip(d["timestamp"], q["close"], adj, q["volume"]) if c and a}
            return sorted((t, c, v) for t, (c, v) in o.items())
        except Exception as x:
            print("  ulang", sim, repr(x)[:80]); time.sleep(3 * (coba + 1))
    raise SystemExit(f"gagal mengambil {sim}; pagi.json lama dibiarkan")


def z_semalam(g, t0, t1):
    """t0 = hari bursa BEI sebelumnya, t1 = hari yang diramal; hanya sesi AS bertanggal < t1"""
    T = [x[0] for x in g]; c = [x[1] for x in g]; a, z = bisect.bisect_left(T, t0) - 1, bisect.bisect_left(T, t1) - 1
    if a < 61 or z <= a:
        return None
    s = st.pstdev(c[i] / c[i - 1] - 1 for i in range(a - 59, a + 1)); return (c[z] / c[a] - 1) / s / math.sqrt(z - a), c[z] / c[a] - 1, T[z]


def hitung():
    kini = datetime.now(WIB); hari_ini = kini.date().isoformat(); G = {s: ambil(s) for s in SERI}
    # sesi AS yang masih berjalan tidak boleh dipakai: sesi tanggal d selesai paling lambat 04:00 WIB hari d+1
    sesi = (kini - timedelta(hours=28, minutes=15)).date().isoformat(); G = {s: [x for x in g if x[0] <= sesi] for s, g in G.items()}
    B = {k: ambil("^JKSE" if k == "IHSG" else k + ".JK") for k in {a[0] for a in ATURAN}}
    tutup = lambda t: t < hari_ini or (t == hari_ini and kini.hour * 60 + kini.minute >= 16 * 60 + 20)          # bar hari ini sebelum 16:20 belum harga tutup
    B = {k: [x for x in b if tutup(x[0]) and (k == "IHSG" or x[2])] for k, b in B.items()}
    ars = sorted(os.path.basename(p)[:10] for p in glob.glob(os.path.join(F, "arsip_penutupan", "20*.json"))); t0 = max([B["IHSG"][-1][0]] + [t for t in ars if tutup(t)])
    o = {"dibuat": kini.strftime("%Y-%m-%d %H:%M"), "tutup_bei": t0, "sesi_as": max(g[-1][0] for g in G.values()), "mulai": MULAI, "aturan": []}
    for k, s, th, ok, a, b, c, biasa in ATURAN:
        r = z_semalam(G[s], t0, "9999"); X = B[k]; R = []
        for i in range(max(1, len(X) - 250), len(X)):
            q = z_semalam(G[s], X[i - 1][0], X[i][0])
            if q and q[0] * (1 if th > 0 else -1) >= abs(th):
                R.append([X[i][0], round(100 * q[1], 2), round(100 * (X[i][1] / X[i - 1][1] - 1), 2)])
        o["aturan"].append({"k": k, "s": s, "nama": SERI[s], "th": th, "ok": ok, "uji": [a, b, c], "biasa": biasa, "z": round(r[0], 2) if r else None, "as": round(100 * r[1], 2) if r else None,
                            "sinyal": bool(r and r[0] * (1 if th > 0 else -1) >= abs(th)), "lalu": R[::-1]})
    json.dump(o, open(os.path.join(F, "pagi.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"Ramalan pagi {o['dibuat']}: BEI {t0}, AS {o['sesi_as']}, sinyal " + (", ".join(f"{x['k']}-{x['s']}" for x in o["aturan"] if x["sinyal"]) or "tidak ada"))


def halaman():
    import ringkasan as RK
    try:
        cad = open(os.path.join(F, "pagi.json"), encoding="utf-8").read()
    except OSError:
        cad = "null"
    isi = '''<style>.pg{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:14px 16px;margin:14px 0}.pg h3{margin:0 0 4px;font-size:18px}.pg.nyala{border-color:#f85149}.pg.nyala.keatas{border-color:#3fb950}
.redup{color:#8b949e}.tn{color:#f85149}.nk{color:#3fb950}.pg table{border-collapse:collapse;width:100%;font-size:13px}.pg td,.pg th{padding:5px 8px;border-bottom:1px solid #30363d;text-align:right}.pg td:first-child,.pg th:first-child{text-align:left}</style>
<nav><a href="index.html">&#8962; beranda</a> · <a href="aturan.html">daftar aturan</a> · <a href="petunjuk.html">cara pakai</a></nav>
<h2 style="font-size:24px;margin:8px 0">Ramalan pagi dari pasar AS semalam</h2>
<p class="redup" id="ket">Memuat…</p>
<div id="isi"></div>
<div class="pg"><h3>Cara membacanya</h3><p>Yang diramal adalah <b>harga tutup hari ini dibanding harga tutup kemarin</b>. Harga pembukaan biasanya sudah ikut bergerak, jadi ini bukan cara mudah mencari untung. Gunanya: tidak kaget, tidak terburu-buru membeli di pagi hari saat sinyal turun menyala, dan memahami penyebab geraknya.</p>
<p>Sinyal jarang menyala, sekitar 1–2 kali sebulan per saham. Angka akurasi tidak menghitung hari saat harga tidak berubah.</p>
<p class="redup">Aturan dicari di 2015–2026 dan dikunci 24 Desember 2026. Dari ±360 pasangan yang dicoba 11 lolos; pada data yang waktunya sengaja digeser, 0 dari 5 percobaan. Rapor sejak tanggal kunci adalah ujian sebenarnya. Alat belajar, bukan nasihat investasi; saya (program ini) bukan penasihat berlisensi. Data Yahoo bisa terlambat atau salah.</p></div>
<script>
var CAD=''' + cad.replace("</", "<\\/") + ''';
function el(t,x,c){var e=document.createElement(t);if(x!=null)e.textContent=x;if(c)e.className=c;return e}
function pc(v){return (v>0?'+':v<0?'−':'')+Math.abs(v).toFixed(1).replace('.',',')+'%'}
function tepat(L,a){var n=L.filter(function(x){return x[2]!==0});return n.length?Math.round(100*n.filter(function(x){return x[2]*a>0}).length/n.length)+'% dari '+n.length+' kejadian':'belum ada kejadian'}
function gambar(D){var w=document.getElementById('isi'),k=document.getElementById('ket');w.textContent='';if(!D){k.textContent='Data belum ada.';return}
 var basi=(Date.now()-new Date(D.dibuat.replace(' ','T')+':00+07:00'))/36e5>80;
 k.textContent='Dihitung '+D.dibuat+' WIB. Penutupan AS '+D.sesi_as+', untuk hari bursa BEI sesudah '+D.tutup_bei+'.'+(basi?' PERHATIAN: data ini sudah lama, jangan dipakai.':'');
 D.aturan.slice().sort(function(a,b){return (b.sinyal-a.sinyal)||(b.ok-a.ok)}).forEach(function(x){var a=x.th>0?1:-1,p=el('div',null,'pg'+(x.sinyal&&!basi?' nyala'+(a>0?' keatas':''):''));
  p.appendChild(el('h3',x.k+(x.sinyal&&!basi?(a>0?': cenderung NAIK':': cenderung TURUN'):': tidak ada sinyal')+(x.ok?'':' (calon, belum terbukti)'),x.sinyal&&!basi?(a>0?'nk':'tn'):''));
  p.appendChild(el('p',x.as==null?'Data AS belum lengkap.':'Semalam '+x.nama+' '+pc(x.as)+', kekuatan '+x.z.toFixed(1).replace('.',',').replace('-','−')+'. Sinyal menyala pada '+(a>0?'+':'−')+String(Math.abs(x.th)).replace('.',',')+(a>0?' atau lebih.':' atau lebih rendah.')));
  p.appendChild(el('p','Uji: '+x.k+(a>0?' naik':' turun')+' pada '+x.uji.map(function(u){return u[1]+'%'}).join(' / ')+' kejadian (2015–2019 / 2020–2022 / 2023–2026; '+x.uji.map(function(u){return u[0]}).join(' + ')+' kejadian). Hari biasa ±'+x.biasa+'%.','redup'));
  var B=x.lalu.filter(function(q){return q[0]>=D.mulai}),L=x.lalu.filter(function(q){return q[0]<D.mulai});
  p.appendChild(el('p','Rapor sejak '+D.mulai+': '+tepat(B,a)+'. Setahun sebelum dikunci: '+tepat(L,a)+'.'));
  if(x.lalu.length){var d=el('details'),t=el('table'),r=el('tr');d.appendChild(el('summary','Kejadian terakhir'));['Tanggal',x.s+' semalam',x.k+' hari itu'].forEach(function(h){r.appendChild(el('th',h))});t.appendChild(r);
   x.lalu.slice(0,15).forEach(function(q){r=el('tr');r.appendChild(el('td',q[0]));r.appendChild(el('td',pc(q[1])));r.appendChild(el('td',pc(q[2]),q[2]>0?'nk':q[2]<0?'tn':''));t.appendChild(r)});d.appendChild(t);p.appendChild(d)}
  w.appendChild(p)})}
gambar(CAD);
fetch("''' + MENTAH + '''?x="+Math.floor(Date.now()/3e5)).then(function(r){return r.ok?r.json():null}).then(function(D){if(D&&(!CAD||D.dibuat>=CAD.dibuat))gambar(D)}).catch(function(){});
</script>'''
    with open(os.path.join(F, "hasil", "pagi.html"), "w", encoding="utf-8") as f:
        f.write(RK.halaman("Ramalan pagi", isi))
    print("Halaman ramalan pagi ditulis.")


if __name__ == "__main__":
    halaman() if "--halaman" in sys.argv else hitung()

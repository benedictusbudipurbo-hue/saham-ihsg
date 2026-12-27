# uji tekan PROTOKOL_pilihipo.txt bagian 2. python uji_keluaripo2.py <perdana.json> <harga bei>
import csv, json, os, statistics as st, sys
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5; F = lambda x: float(x or 0); X = json.load(open(sys.argv[1])); lm = []
for x in X:
    g = 1; pc = None; x["L"] = None
    R = [r for r in csv.DictReader(open(os.path.join(sys.argv[2], x["k"]+".csv"))) if F(r["close"])][:120]
    for i, r in enumerate(R):
        pv = F(r["previous"])
        if pc and pv and abs(pv/pc-1) > .001: g *= pc/pv
        pc = F(r["close"])
        if not F(r["volume"]): continue
        if F(r["high"]) == F(r["low"]) and pc > pv: continue   # terkunci seharian: tahan
        if F(r["high"]) == F(r["low"]) and pc < pv and not F(r["bid"]): continue   # terkunci bawah, tak ada pembeli
        x["L"] = F(r["value"])/F(r["volume"])*g/x["h"]*.9975-1; x["hr"] = i; x["balik"] = i <= x["hari"] and x["ramai"] and i < x["hari"]; break
    if x["L"] is None: x["L"] = pc*g/x["h"]*.8-1; x["hr"] = 120
for a, b in (("2020", "2023"), ("2023", "2027"), ("2020", "2027")):
    Z = [x for x in X if a <= x["t"] < b]; print(f"{a}-{int(b)-1} n {len(Z)}", " | ".join(f"{nm} rata {100*f(x[k] for x in Z):+.1f} tengah {100*st.median(x[k] for x in Z):+.1f} untung {100*f(x[k] > 0 for x in Z):.0f}% 10% terburuk {100*sorted(x[k] for x in Z)[len(Z)//10]:+.1f}" for nm, k in (("aturan nyata", "L"), ("S1", "S1"), ("S2", "S2")))); d = [100*(x["L"]-x["S1"]) for x in Z]; e = [100*(x["L"]-x["S2"]) for x in Z]; print(f"   beda S1 {f(d):+.1f} t {tt(d):+.1f} | beda S2 {f(e):+.1f} t {tt(e):+.1f} tengah {st.median(e):+.1f} | dijual lalu ternyata terkunci lagi {sum(x.get('balik') or False for x in Z)}")
s = [x for x in X if not x["ramai"]]; print(f"IPO sepi: aturan nyata {100*f(x['L'] for x in s):+.1f}% rugi {100*f(x['L'] < 0 for x in s):.0f}% terburuk {100*min(x['L'] for x in s):+.0f} | S1 {100*f(x['S1'] for x in s):+.1f}% rugi {100*f(x['S1'] < 0 for x in s):.0f}%")
print("hari jual tengah", st.median(x["hr"]+1 for x in X), "hari pertama", sum(x["hr"] == 0 for x in X))
for sl in (0, .01):
    for P in (1e6, 5e6, 1e7, 5e7):
        for lot5 in (1, 5):
            Y = {str(y): 0 for y in range(2020, 2027)}; v = []
            for x in X: lot = x["h"]*100; q = max(1, P//lot); u = (min(q, lot5) if x["ramai"] else q)*lot*((1+x["L"])*(1-sl)-1); Y[x["t"][:4]] += u; v.append(u)
            w = sorted(v)[:-(len(v)//20)]; print(f"harga -{100*sl:.0f}% pesan Rp{P/1e6:.0f} jt ramai dapat {lot5}: Rp{sum(v)/7e6:+.2f} jt/th, tahun untung {sum(z > 0 for z in Y.values())}/7, tanpa 5% terbaik {sum(w)/7e6:+.2f} | "+" ".join(f"{y[2:]}:{z/1e6:+.1f}" for y, z in Y.items()))
print("T5 KEADAAN TERBURUK: penuh hanya di IPO yang rugi hari pertama")
for P in (1e6, 5e6, 1e7, 5e7):
    for lot5 in (1, 5):
        for s, nm in (("L", "jual begitu bergerak"), ("S1", "tutup hari 1"), ("S2", "tahan terkunci")):
            Y = {str(y): 0 for y in range(2020, 2027)}
            for x in X: lot = x["h"]*100; q = max(1, P//lot); Y[x["t"][:4]] += (q if x["S1"] < 0 else min(q, lot5))*lot*x[s]
            print(f"  pesan Rp{P/1e6:.0f} jt, lainnya dapat {lot5} lot, {nm:20s}: Rp{sum(Y.values())/7e6:+.2f} jt/th, untung {sum(z > 0 for z in Y.values())}/7 | "+" ".join(f"{y[2:]}:{z/1e6:+.1f}" for y, z in Y.items()))

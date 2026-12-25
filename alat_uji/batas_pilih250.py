# batas gagal catatan nyata "naik setahun terbesar" (PROTOKOL_pilihdaftar.txt). python batas_pilih250.py <p250.json>
import json, math, random, statistics as st, sys
f = st.fmean; Y = json.load(open(sys.argv[1])); HZ = (3, 6, 12, 24); WAJAR = .0033
def deret(g):
    o = []
    for t, q in g: r = sorted(q, key=lambda x: (-x[2], x[0])); h = r[:(len(r)+1)//2]; o.append((math.log((1+f(x[1] for x in h))/(1+f(x[1] for x in q))), len(q)))
    return o
D = [[x[0] for x in deret(g)] for g in Y["Y"]]; m = f(x for d in D for x in d); s = st.stdev(x for d in D for x in d); print("lebih per bulan", round(100*m, 2), "simpangan", round(100*s, 2), "| BEI", round(100*f(x[0] for g in Y["BEI"] for x in deret(g)), 2)); print("bulan perlu untuk t=2: uji", round((2*s/m)**2), "wajar", round((2*s/WAJAR)**2))
W = {h: sorted(sum(d[i:i+h])+(WAJAR-m)*h for d in D for i in range(len(d)-h+1)) for h in HZ}; B = {h: math.floor(1000*(math.exp(w[len(w)//20])-1))/10 for h, w in W.items()}; print("batas 5% terburuk", B)
def gugur(gs, n=20000):
    rd = random.Random(1); k = 0
    for _ in range(n):
        x = []
        while len(x) < 24: d = rd.choice(D); i = rd.randrange(len(d)); x += [d[(i+j) % len(d)]-m+gs for j in range(6)]
        k += any(100*(math.exp(sum(x[:h]))-1) < B[h] for h in HZ)
    return round(100*k/n)
print("salah dinyatakan gagal (wajar):", gugur(WAJAR), "% | tanpa keunggulan tertangkap:", gugur(0), "% | tertinggal 0,5%/bln:", gugur(-.005), "% | tertinggal 1%/bln:", gugur(-.01), "%")

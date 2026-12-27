# uji tekan PROTOKOL_terlambat.txt; jalankan dari folder SAHAM: python alat_uji/uji_terlambat_tekan.py <harga bei> <financials>
import sys,io,contextlib
src=open('alat_uji/uji_terlambat.py',encoding='utf-8').read().split('nilai("L1')[0]
sys.argv=['x',sys.argv[1],sys.argv[2]]; exec(src)
BO={}
for k in {k for v in E1.values() for k,_ in v}:
    BO[k]={r['date']:(F(r['bid']),F(r['offer']),F(r['close'])) for r in csv.DictReader(open(os.path.join(sys.argv[1],k+'.csv'))) if r['date']>='2025-04'}
def uji(nm,geser=0,buang=False,nyata=False,ada=False,h=1):
    Y=[];M=[];al2=[]
    for q in Q:
        x=bisect_left(K,E1[q][0][1])+geser
        if x+2>=len(K) or x<65: continue
        if x not in J: J[x]=jendela(x)
        O=J[x]; e={k for k,_ in E1[q]}; al=[z[h] for y,z in O.items() if z[h] is not None and y not in e]; n=20 if h==1 else 60
        if len(al)<50: continue
        u=f(al); d=[]
        for k in e:
            if k not in O or O[k][h] is None or (ada and (k,q) not in L): continue
            r=O[k][h]
            if nyata:
                a=BO[k].get(K[x+2]); b=BO[k].get(K[x+2+n])
                if not a or not a[1] or not b: continue
                r=(1+r)*(a[2]/a[1])*((b[0] or .7*b[2])/b[2])*.996-1
            d.append(100*(r-u))
        if len(d)<5: continue
        d.sort(); M+=d
        if buang: d=d[:-max(1,round(len(d)*.05))]
        Y.append(f(d))
    print(f"{nm:44s} {f(Y):+.1f} t {tt(Y):+.1f} positif {sum(y>0 for y in Y)}/{len(Y)} | tengah {st.median(M):+.1f} n {len(M)} | "+" ".join(f"{y:+.1f}" for y in Y))
for h in (1,2):
    print("20 hari" if h==1 else "60 hari")
    uji("asli",h=h); uji("T1 tanpa 5% terbaik",buang=True,h=h); uji("T3 palsu 30 hari sebelum",geser=-30,h=h); uji("T3 palsu 40 hari sesudah",geser=40,h=h); uji("T4 beli offer jual bid",nyata=True,h=h); uji("T4+T1",nyata=True,buang=True,h=h); uji("T5 laporannya kemudian terbit",ada=True,h=h)

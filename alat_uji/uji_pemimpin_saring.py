# PROTOKOL_pemimpin.txt saringan balik arah. python alat_uji/uji_pemimpin_saring.py <folder berisi pm_luar.pkl pm_indo.pkl pm_bei.pkl dari uji_pemimpin_tekan>
import pickle,sys,statistics as st
sys.path.insert(0,'alat_uji'); f=st.fmean
for nm in ('pm_luar','pm_indo','pm_bei'):
    G=pickle.load(open(f'{sys.argv[1]}/{nm}.pkl','rb')); print(nm)
    for amb in (.05,0,.1):
        for lb,ck in ((f'SUDAH berbalik (20 hari >= {100*amb:.0f}%)',lambda v:v>=amb),('BELUM',lambda v:v<amb)):
            R=[];Y={}
            for q,w in G.items():
                if f(x[4][0]<=.5 for x in w)<.3 or not ck(f(x[4][3] for x in w)-1): continue
                v=[x for x in w if x[3][1] is not None]
                if len(v)<24: continue
                s=sorted(v,key=lambda x:x[4][0]);n=len(s)//3; r=f(x[3][1] for x in v); d=f(x[3][1] for x in s[:n])-f(x[3][1] for x in s[-n:]); R.append((r,d)); Y.setdefault(w[0][2][:4],[]).append(r)
            if R: print(f"  {lb:34s} {len(R):3d} tanggal {len(Y)} tahun | pasar untung 120 hari {100*f(r>0 for r,_ in R):.0f}% (bobot tahun {100*f(f(r>0 for r in v) for v in Y.values()):.0f}%) tengah {100*st.median(r for r,_ in R):+.0f} terburuk {100*min(r for r,_ in R):+.0f} | jatuh-tahan {100*f(d for _,d in R):+.0f}")
G=pickle.load(open(sys.argv[1]+'/pm_indo.pkl','rb')); print('kini:',[(w[0][2],round(100*(f(x[4][3] for x in w)-1),1)) for q,w in sorted(G.items())][-5:])

// Pencarian pola niche, PROTOKOL_niche.txt. csc /o+ /platform:x64 niche.cs ; niche.exe data.bin <geser hari> <buka brankas 0/1> <keluar.tsv>
using System; using System.Collections.Generic; using System.IO; using System.Linq; using System.Text; using System.Threading; using System.Threading.Tasks; using System.Globalization;
class Saham { public string k; public int sek, n; public int[] t; public double[] o,h,l,c,v; public int[] dt; public double[] dv; public double[][] e; }
class Baris { public int s, t; public bool[] f; public float[] y; }          // y: 5 bersih naik, 5 mentah
class Isi { public List<bool> b=new List<bool>(); public void K(int g,string nm,bool v){ if(P.NK.Count<=b.Count){ P.NK.Add(nm); P.GK.Add(g); } b.Add(v); } }
class Nil { public int n, tgl, bln, shm; public double tepat, biasa, rata, maxbln, t; }
class P {
 static readonly int[] HS={1,3,5,10,20}; public static List<string> NK=new List<string>(); public static List<int> GK=new List<int>();
 static List<string> NS=new List<string>(), SEK=new List<string>(); static List<int[]> ST=new List<int[]>(); static List<double[]> SV=new List<double[]>(); static List<Saham> X=new List<Saham>();
 static List<Baris>[] R={new List<Baris>(),new List<Baris>(),new List<Baris>()}; static CultureInfo CI=CultureInfo.InvariantCulture; static int geser; static bool buka; static StringBuilder SB=new StringBuilder();
 static Dictionary<int,double>[] SZ, S1; static Dictionary<int,int>[] ix; static Dictionary<int,int> dow=new Dictionary<int,int>(); static int[] KAL; static HashSet<int> awal=new HashSet<int>(), akhir=new HashSet<int>(), preLibur=new HashSet<int>();
 static Dictionary<int,double> PB=new Dictionary<int,double>(), LB=new Dictionary<int,double>();
 static Dictionary<int,double[]>[] BD={new Dictionary<int,double[]>(),new Dictionary<int,double[]>(),new Dictionary<int,double[]>()};   // porsi semua saham per tanggal, 10 hasil
 static string Str(BinaryReader r){ return Encoding.UTF8.GetString(r.ReadBytes(r.ReadInt32())); }
 static int[] I(BinaryReader r,int n){ var a=new int[n]; for(int i=0;i<n;i++)a[i]=r.ReadInt32(); return a; }
 static double[] D(BinaryReader r,int n){ var a=new double[n]; for(int i=0;i<n;i++)a[i]=r.ReadDouble(); return a; }
 static double Fr(double p){ return p<200?1:p<500?2:p<2000?5:p<5000?10:25; }
 static DateTime Tg(int t){ return new DateTime(t/10000,t/100%100,t%100); }
 static int[] BM={20150101,20200101,20230101}; static bool asing=false; static int E0=0;      // mode asing: argumen ke-5 = berkas niche_asing.py
 static int Masa(int t){ return t<BM[0]?-1:t<BM[1]?0:t<BM[2]?1:2; }
 static int Cr(int[] a,int t){ int i=Array.BinarySearch(a,t); return i>=0?i:~i-1; }
 static double Ser(Dictionary<int,double> d,int s,int t){ int i=Cr(ST[s],t); if(i<0||(Tg(t)-Tg(ST[s][i])).TotalDays>4) return 0; double v; return d.TryGetValue(ST[s][i],out v)?v:0; }
 static bool B(double x,int j){ return j<5?x>0:x< -.004; }          // j 0-4 NAIK, 5-9 TURUN
 static float[] Hasil(Saham a,int i){
  var y=new float[10]; for(int q=0;q<10;q++) y[q]=float.NaN; if(i+1>=a.n||a.v[i+1]<=0||(Tg(a.t[i+1])-Tg(a.t[i])).TotalDays>14) return y;
  double o=a.o[i+1], m=o+Fr(o), dv=0; if(Math.Abs(o/a.c[i]-1)>.36) return y; int di=Cr(a.dt,a.t[i+1])+1, j=i+1; bool rusak=Math.Abs(a.c[i+1]/a.c[i]-1)>.36;
  for(int q=0;q<5;q++){ int e=i+HS[q]; if(e>=a.n) break; for(;j<=e;j++) if(j>i+1&&Math.Abs(a.c[j]/a.c[j-1]-1)>.36) rusak=true; if(rusak) break;
   while(di<a.dt.Length&&a.dt[di]<=a.t[e]) dv+=a.dv[di++]; y[q]=(float)((a.c[e]+dv)/m-1-.004); y[5+q]=(float)((a.c[e]+dv)/o-1); }
  return y; }
 static double Rt(double[] c,int i,int n){ double s=0; for(int j=i-n+1;j<=i;j++) s+=c[j]; return s/n; }
 static double Mx(double[] c,int i,int n){ double s=double.MinValue; for(int j=i-n+1;j<=i;j++) if(c[j]>s) s=c[j]; return s; }
 static double Mn(double[] c,int i,int n){ double s=double.MaxValue; for(int j=i-n+1;j<=i;j++) if(c[j]<s) s=c[j]; return s; }
 static void Satu(int s,List<Baris>[] outp){
  var a=X[s]; int N=a.n; var nl=new double[N]; var g=new double[N]; for(int i=0;i<N;i++){ nl[i]=a.c[i]*a.v[i]; if(i>0) g[i]=a.c[i]/a.c[i-1]-1; }
  double up=0,dn=0,u14=0,d14=0; var r2=new double[N]; var r14=new double[N];
  for(int i=1;i<N;i++){ double d=a.c[i]-a.c[i-1]; up=(up+Math.Max(d,0))/2; dn=(dn+Math.Max(-d,0))/2; u14=(u14*13+Math.Max(d,0))/14; d14=(d14*13+Math.Max(-d,0))/14; r2[i]=up+dn>0?100*up/(up+dn):50; r14[i]=u14+d14>0?100*u14/(u14+d14):50; }
  var bf=new double[60];
  for(int i=260;i<N;i++){ int t=a.t[i], ms=Masa(t); if(ms<0||(ms==2&&!buka)||a.v[i]<=0||Math.Abs(g[i])>=.36) continue; Array.Copy(nl,i-59,bf,0,60); var b2=(double[])bf.Clone(); Array.Sort(b2); double med=b2[30]; if(med<1e9) continue;
   int k=i+geser; if(k>=N||Masa(a.t[k])!=ms) continue; var y=Hasil(a,k); if(float.IsNaN(y[0])) continue;
   double c=a.c[i],h=a.h[i],l=a.l[i],o=a.o[i],p=a.c[i-1]; double mu=0,vr=0; for(int j=i-59;j<=i;j++) mu+=g[j]/60; for(int j=i-59;j<=i;j++) vr+=(g[j]-mu)*(g[j]-mu)/60; double sg=Math.Sqrt(vr); if(sg<=0) continue;
   double v5=0,v20=0; for(int j=i-19;j<=i;j++){ v20+=a.v[j]/20; if(j>i-5) v5+=a.v[j]/5; } double m20=Rt(a.c,i,20),m50=Rt(a.c,i,50),m200=Rt(a.c,i,200),x250=Mx(a.c,i,250),n250=Mn(a.c,i,250),x60=Mx(a.c,i-1,60),n60=Mn(a.c,i-1,60);
   double pos=h>l?(c-l)/(h-l):.5, vx=v20>0?a.v[i]/v20:1, r5=c/a.c[i-5]-1,r20=c/a.c[i-20]-1,r60=c/a.c[i-60]-1,r250=c/a.c[i-250]-1; int st=0; if(g[i]>0) for(int j=i;j>0&&g[j]>0;j--) st++; else if(g[i]<0) for(int j=i;j>0&&g[j]<0;j--) st--;
   int diam=0; for(int j=i-59;j<=i;j++) if(g[j]==0) diam++; double sd20=0; for(int j=i-19;j<=i;j++) sd20+=(a.c[j]-m20)*(a.c[j]-m20)/20; sd20=Math.Sqrt(sd20); double lim=p<=200?.35:p<=5000?.25:.20; bool ara=c==h&&g[i]>=lim-1.3*Fr(p)/p; bool arb=c==l&&g[i]<=-(t>=20200313&&t<20230904?.055:t>=20250408?.135:lim-1.3*Fr(p)/p);
   var q=new Isi(); 
   q.K(1,"turun >=7% hari ini",g[i]<=-.07); q.K(1,"turun 3-7%",g[i]<=-.03&&g[i]>-.07); q.K(1,"naik 3-7%",g[i]>=.03&&g[i]<.07); q.K(1,"naik >=7%",g[i]>=.07&&!ara); q.K(1,"tutup di ARA",ara); q.K(1,"tutup di ARB",arb); q.K(1,"harga diam",g[i]==0);
   q.K(2,"jatuh >=15% 5 hari",r5<=-.15); q.K(2,"turun 7-15% 5 hari",r5<=-.07&&r5>-.15); q.K(2,"naik 7-15% 5 hari",r5>=.07&&r5<.15); q.K(2,"naik >=15% 5 hari",r5>=.15);
   q.K(3,"jatuh >=25% 20 hari",r20<=-.25); q.K(3,"turun 10-25% 20 hari",r20<=-.1&&r20>-.25); q.K(3,"naik 10-25% 20 hari",r20>=.1&&r20<.25); q.K(3,"naik >=25% 20 hari",r20>=.25); q.K(3,"datar 20 hari",Math.Abs(r20)<.02);
   q.K(4,"naik >=50% 60 hari",r60>=.5); q.K(4,"turun >=30% 60 hari",r60<=-.3); q.K(5,"naik >=100% setahun",r250>=1); q.K(5,"turun >=40% setahun",r250<=-.4); q.K(5,"naik 0-30% setahun",r250>=0&&r250<.3);
   q.K(6,"di atas MA200",c>m200*1.03); q.K(6,"di bawah MA200",c<m200*.97); q.K(6,"dekat MA200",Math.Abs(c/m200-1)<=.03); q.K(7,"di atas MA50",c>m50); q.K(7,"di bawah MA50",c<=m50); q.K(8,"MA20>MA50>MA200",m20>m50&&m50>m200); q.K(8,"MA20<MA50<MA200",m20<m50&&m50<m200);
   q.K(9,"RSI2<5",r2[i]<5); q.K(9,"RSI2>95",r2[i]>95); q.K(10,"RSI14<30",r14[i]<30); q.K(10,"RSI14>75",r14[i]>75); q.K(11,"di bawah pita Bollinger",c<m20-2*sd20); q.K(11,"di atas pita Bollinger",c>m20+2*sd20); q.K(11,"pita sempit",sd20*4/m20<.05);
   q.K(12,"tutup dekat terendah",pos<=.1&&h>l); q.K(12,"tutup dekat tertinggi",pos>=.9&&h>l); q.K(12,"ekor bawah panjang",h>l&&(Math.Min(o,c)-l)/(h-l)>=.6); q.K(12,"ekor atas panjang",h>l&&(h-Math.Max(o,c))/(h-l)>=.6);
   q.K(13,"volume >=5x",vx>=5); q.K(13,"volume 2-5x",vx>=2&&vx<5); q.K(13,"volume <=0,3x",vx<=.3); q.K(14,"volume 5 hari >=2x",v20>0&&v5/v20>=2); q.K(15,"celah naik >=2%",o/p-1>=.02); q.K(15,"celah turun >=2%",o/p-1<=-.02);
   q.K(16,"dekat puncak setahun",c>=.97*x250); q.K(16,"dekat dasar setahun",c<=1.03*n250); q.K(16,"lebih 60% di bawah puncak",c<=.4*x250); q.K(17,"tembus puncak 60 hari",c>x60); q.K(17,"tembus dasar 60 hari",c<n60);
   q.K(18,"turun >=5 hari beruntun",st<=-5); q.K(18,"turun 3-4 hari beruntun",st<=-3&&st>-5); q.K(18,"naik 3-4 hari beruntun",st>=3&&st<5); q.K(18,"naik >=5 hari beruntun",st>=5);
   q.K(19,"gejolak <1,5%",sg<.015); q.K(19,"gejolak 1,5-2,5%",sg>=.015&&sg<.025); q.K(19,"gejolak >=4%",sg>=.04); q.K(20,"harga <=100",c<=100); q.K(20,"harga 100-500",c>100&&c<=500); q.K(20,"harga >=5000",c>=5000); q.K(21,"transaksi >=Rp50 M",med>=5e10); q.K(21,"transaksi Rp1-3 M",med<3e9); q.K(22,"sering diam (>=30%)",diam>=18);
   for(int z=0;z<SEK.Count;z++) q.K(23,"sektor "+SEK[z],a.sek==z);
   double m1=Ser(S1[0],0,t), mz=Ser(SZ[0],0,t); int ii=Cr(ST[0],t); double i5=ii>=5?SV[0][ii]/SV[0][ii-5]-1:0, im=ii>=200?SV[0][ii]/Rt(SV[0],ii,200)-1:0; double lb; LB.TryGetValue(t,out lb);
   q.K(24,"IHSG turun >=1,5%",m1<=-.015); q.K(24,"IHSG naik >=1,5%",m1>=.015); q.K(25,"IHSG jatuh >=5% 5 hari",i5<=-.05); q.K(25,"IHSG naik >=3% 5 hari",i5>=.03); q.K(26,"IHSG di atas MA200",im>0); q.K(26,"IHSG di bawah MA200",im<=0); q.K(27,"<=25% saham di atas MA50",lb<=.25); q.K(27,">=65% saham di atas MA50",lb>=.65);
   string[] nm={"IHSG","S&P","VIX","dolar DXY","EIDO","Hang Seng","batu bara","emas","minyak","tembaga","USD/IDR","bunga AS","kedelai"};
   for(int z=1;z<nm.Length;z++){ double w=Ser(SZ[z],z,t); q.K(27+z,nm[z]+" melonjak",w>=1.5); q.K(27+z,nm[z]+" anjlok",w<=-1.5); }
   int dw=(int)Tg(t).DayOfWeek; for(int z=1;z<=5;z++) q.K(41,"sinyal hari "+new[]{"","Senin","Selasa","Rabu","Kamis","Jumat"}[z],dw==z); q.K(42,"3 hari awal bulan",awal.Contains(t)); q.K(42,"3 hari akhir bulan",akhir.Contains(t)); q.K(43,"menjelang libur panjang",preLibur.Contains(t)); int bl=t/100%100; q.K(44,"Desember",bl==12); q.K(44,"Januari",bl==1); q.K(44,"Mei-Juni",bl==5||bl==6); q.K(44,"Agustus-September",bl==8||bl==9);
   int dx=Cr(a.dt,t)+1; bool dkt=false,bsk=false; double yl=0; if(dx<a.dt.Length&&i+1<N){ double hr=(Tg(a.dt[dx])-Tg(t)).TotalDays; yl=a.dv[dx]/c; bsk=a.dt[dx]==a.t[i+1]; dkt=hr<=14&&!bsk; } bool baru=dx>0&&(Tg(t)-Tg(a.dt[dx-1])).TotalDays<=7; q.K(45,"<=14 hari sebelum ex dividen",dkt); q.K(45,"besok ex dividen",bsk); q.K(45,"<=7 hari sesudah ex",baru&&!dkt&&!bsk); q.K(46,"dividen terdekat >=4%",(dkt||bsk)&&yl>=.04);
   if(asing){ if(E0==0) E0=q.b.Count; double[][] e=a.e; if(e==null||e[i]==null) continue; double fb=0,fs=0,vv=0,f5=0,w5=0,f1=0,w1=0,fr=0,uk=0; int nn=0; for(int j=i-19;j<=i;j++){ if(e[j]==null) continue; double d=e[j][3]-e[j][4]; fb+=e[j][3]; fs+=e[j][4]; vv+=e[j][0]; if(j>i-5){ f5+=d; w5+=e[j][0]; } if(j==i){ f1=d; w1=e[j][0]; } else { fr+=e[j][2]; if(e[j][2]>0) uk+=e[j][1]/e[j][2]; nn++; } }
    if(nn<15||w1<=0||e[i][2]<=0) continue; int bs=0; for(int j=i;j>i-15&&e[j]!=null&&e[j][3]>e[j][4];j--) bs++; for(int j=i;j>i-15&&e[j]!=null&&e[j][3]<e[j][4];j--) bs--; double pa=(fb+fs)/(2*vv), u1=(e[i][1]/e[i][2])/(uk/nn), q1=e[i][2]/(fr/nn);
    q.K(50,"asing beli bersih >=20% hari ini",f1/w1>=.2); q.K(50,"asing beli bersih 5-20%",f1/w1>=.05&&f1/w1<.2); q.K(50,"asing jual bersih 5-20%",f1/w1<=-.05&&f1/w1>-.2); q.K(50,"asing jual bersih >=20% hari ini",f1/w1<=-.2); q.K(51,"asing beli bersih >=10% 5 hari",f5/w5>=.1); q.K(51,"asing jual bersih >=10% 5 hari",f5/w5<=-.1);
    q.K(52,"asing beli bersih >=10% 20 hari",(fb-fs)/vv>=.1); q.K(52,"asing jual bersih >=10% 20 hari",(fb-fs)/vv<=-.1); q.K(53,"asing beli >=5 hari beruntun",bs>=5); q.K(53,"asing jual >=5 hari beruntun",bs<=-5); q.K(54,"porsi asing >=50%",pa>=.5); q.K(54,"porsi asing <=2%",pa<=.02);
    q.K(55,"nilai per transaksi >=3x biasa",u1>=3); q.K(55,"nilai per transaksi <=0,4x biasa",u1<=.4); q.K(56,"frekuensi >=5x biasa",q1>=5); q.K(56,"frekuensi 2-5x biasa",q1>=2&&q1<5); q.K(56,"frekuensi <=0,3x biasa",q1<=.3);
    q.K(57,"tanpa antrean jual",e[i][6]<=0&&e[i][5]>0); q.K(57,"tanpa antrean beli",e[i][5]<=0&&e[i][6]>0); q.K(57,"jarak beli-jual >=3 fraksi",e[i][5]>0&&e[i][6]-e[i][5]>=3*Fr(e[i][5])); q.K(58,"nego >= nilai reguler",e[i][7]>=e[i][1]&&e[i][7]>0); }
   outp[ms].Add(new Baris{s=s,t=t,f=q.b.ToArray(),y=y}); } }
 static ulong[] Bit(List<Baris> r,Func<Baris,bool> f){ var b=new ulong[(r.Count+63)/64]; for(int i=0;i<r.Count;i++) if(f(r[i])) b[i>>6]|=1UL<<(i&63); return b; }
 static int Pc(ulong x){ x-=(x>>1)&0x5555555555555555UL; x=(x&0x3333333333333333UL)+((x>>2)&0x3333333333333333UL); x=(x+(x>>4))&0x0f0f0f0f0f0f0f0fUL; return (int)((x*0x0101010101010101UL)>>56); }
 static Nil Ukur(IEnumerable<Baris> e,int o,int ms,Func<Baris,double> dasar){
  var L=e.Where(x=>!float.IsNaN(x.y[o])).ToList(); var z=new Nil{n=L.Count}; if(L.Count==0) return z; z.tgl=L.Select(x=>x.t).Distinct().Count(); var bl=L.GroupBy(x=>x.t/100).Select(x=>x.Count()).ToList(); z.bln=bl.Count; z.maxbln=(double)bl.Max()/L.Count; z.shm=L.Select(x=>x.s).Distinct().Count();
  z.tepat=L.Count(x=>B(x.y[o],o))/(double)L.Count; z.rata=L.Average(x=>(double)x.y[o]); z.biasa=L.Average(x=>dasar!=null?dasar(x):BD[ms][x.t][o]); double d=z.tepat-z.biasa, se=0;
  foreach(var gr in L.GroupBy(x=>x.t)){ double u=gr.Sum(x=>(B(x.y[o],o)?1:0)-(dasar!=null?dasar(x):BD[ms][x.t][o])-d); se+=u*u; } se=Math.Sqrt(se)/L.Count; z.t=se>0?d/se:0; return z; }
 static string Hs(int o){ return (o<5?"NAIK":"TURUN")+"\t"+HS[o%5]; }
 static void Tulis(string fam,string nm,int o,Nil a,Nil b,Nil c){ foreach(var z in new[]{a,b,c}) if(z==null) nm+=""; SB.Append(fam+"\t"+nm+"\t"+Hs(o)); foreach(var z in new[]{a,b,c}) if(z!=null) SB.AppendFormat(CI,"\t{0}\t{1}\t{2}\t{3}\t{4:F4}\t{5:F4}\t{6:F5}\t{7:F2}",z.n,z.tgl,z.bln,z.shm,z.tepat,z.biasa,z.rata,z.t); else SB.Append("\t\t\t\t\t\t\t\t"); SB.Append("\n"); }
 static bool R0(List<Baris>[][] h){ return h.All(x=>x.All(y=>y.Count==0)); }
 static void Main(string[] A){
  geser=int.Parse(A[1]); buka=A[2]=="1"; var sw=System.Diagnostics.Stopwatch.StartNew();
  using(var r=new BinaryReader(new BufferedStream(File.OpenRead(A[0]),1<<20))){ int n=r.ReadInt32(); for(int i=0;i<n;i++){ NS.Add(Str(r)); int m=r.ReadInt32(); ST.Add(I(r,m)); SV.Add(D(r,m)); } n=r.ReadInt32(); for(int i=0;i<n;i++) SEK.Add(Str(r)); n=r.ReadInt32();
   for(int i=0;i<n;i++){ var a=new Saham{k=Str(r),sek=r.ReadInt32(),n=r.ReadInt32()}; int d=r.ReadInt32(); a.t=I(r,a.n); var b=D(r,a.n*5); a.o=new double[a.n]; a.h=new double[a.n]; a.l=new double[a.n]; a.c=new double[a.n]; a.v=new double[a.n]; for(int j=0;j<a.n;j++){ a.o[j]=b[5*j]; a.h[j]=b[5*j+1]; a.l[j]=b[5*j+2]; a.c[j]=b[5*j+3]; a.v[j]=b[5*j+4]; } a.dt=I(r,d); a.dv=D(r,d); X.Add(a); } }
  if(A.Length>4){ asing=true; BM=new[]{20200201,20230101,20250101}; var ik=X.ToDictionary(x=>x.k); using(var r=new BinaryReader(new BufferedStream(File.OpenRead(A[4]),1<<20))){ int n=r.ReadInt32(); for(int i=0;i<n;i++){ string k=Str(r); int m=r.ReadInt32(); var t=I(r,m); var b=D(r,m*8); Saham a; if(!ik.TryGetValue(k,out a)) continue; a.e=new double[a.n][]; var im=new Dictionary<int,int>(); for(int j=0;j<m;j++) im[t[j]]=j; for(int j=0;j<a.n;j++){ int w; if(im.TryGetValue(a.t[j],out w)){ var z=new double[8]; Array.Copy(b,8*w,z,0,8); if(z[0]>0) a.e[j]=z; } } } } }
  SZ=new Dictionary<int,double>[ST.Count]; S1=new Dictionary<int,double>[ST.Count]; for(int s=0;s<ST.Count;s++){ SZ[s]=new Dictionary<int,double>(); S1[s]=new Dictionary<int,double>(); var c=SV[s]; for(int i=61;i<c.Length;i++){ double q=0; for(int j=i-60;j<i;j++){ double u=c[j]/c[j-1]-1; q+=u*u/60; } S1[s][ST[s][i]]=c[i]/c[i-1]-1; SZ[s][ST[s][i]]=q>0?(c[i]/c[i-1]-1)/Math.Sqrt(q):0; } }
  var hit=new Dictionary<int,int>(); foreach(var a in X) for(int i=0;i<a.n;i++) if(a.v[i]>0){ int w; hit.TryGetValue(a.t[i],out w); hit[a.t[i]]=w+1; } KAL=hit.Where(x=>x.Value>=80).Select(x=>x.Key).OrderBy(x=>x).ToArray();
  for(int i=0;i<KAL.Length;i++){ int b=KAL[i]/100; if(i<3||KAL[i-3]/100!=b) awal.Add(KAL[i]); if(i+3<KAL.Length&&KAL[i+3]/100!=b) akhir.Add(KAL[i]); if(i+1<KAL.Length&&(Tg(KAL[i+1])-Tg(KAL[i])).TotalDays>=5) preLibur.Add(KAL[i]); }
  var la=new Dictionary<int,int[]>(); foreach(var a in X){ double s=0; for(int i=0;i<a.n;i++){ s+=a.c[i]; if(i>=50) s-=a.c[i-50]; if(i>=50&&a.v[i]>0){ int[] w; if(!la.TryGetValue(a.t[i],out w)) la[a.t[i]]=w=new int[2]; w[1]++; if(a.c[i]>s/50) w[0]++; } } } foreach(var w in la) LB[w.Key]=(double)w.Value[0]/w.Value[1];
  var par=new ParallelOptions{MaxDegreeOfParallelism=3}; var hs=new List<Baris>[X.Count][]; for(int s=0;s<X.Count;s++) hs[s]=new[]{new List<Baris>(),new List<Baris>(),new List<Baris>()};
  int mulai=0; while(R0(hs)){ NK.Clear(); GK.Clear(); E0=0; Satu(mulai,hs[mulai]); mulai++; } Parallel.For(mulai,X.Count,par,s=>Satu(s,hs[s])); for(int s=0;s<X.Count;s++) for(int m=0;m<3;m++) R[m].AddRange(hs[s][m]);
  for(int m=0;m<3;m++) foreach(var gr in R[m].GroupBy(x=>x.t)){ var w=new double[10]; for(int o=0;o<10;o++){ int n=0,k=0; foreach(var x in gr) if(!float.IsNaN(x.y[o])){ n++; if(B(x.y[o],o)) k++; } w[o]=n>0?(double)k/n:0; } BD[m][gr.Key]=w; }
  int C=NK.Count; Console.WriteLine("geser {0} keadaan {1} baris {2}/{3}/{4} {5:F0}s",geser,C,R[0].Count,R[1].Count,R[2].Count,sw.Elapsed.TotalSeconds);
  if(geser==0) for(int m=0;m<(buka?3:2);m++) Console.WriteLine("  dasar masa {0}: "+string.Join(" ",Enumerable.Range(0,10).Select(o=>Hs(o).Replace("\t","")+" "+(100*R[m].Count(x=>!float.IsNaN(x.y[o])&&B(x.y[o],o))/(double)R[m].Count(x=>!float.IsNaN(x.y[o]))).ToString("F0",CI))),m);
  // ---------- A. gabungan
  var bf=new ulong[2][][]; var by=new ulong[2][][]; var bo=new ulong[2][][]; for(int m=0;m<2;m++){ int mm=m; bf[m]=Enumerable.Range(0,C).Select(j=>Bit(R[mm],x=>x.f[j])).ToArray(); by[m]=Enumerable.Range(0,10).Select(o=>Bit(R[mm],x=>!float.IsNaN(x.y[o])&&B(x.y[o],o))).ToArray(); bo[m]=Enumerable.Range(0,10).Select(o=>Bit(R[mm],x=>!float.IsNaN(x.y[o]))).ToArray(); }
  var kand=new List<Tuple<int[],int>>(); long coba=0; object kunci=new object();
  Parallel.For(0,C,par,i=>{ var lok=new List<Tuple<int[],int>>(); long cb=0; int W=bf[0][0].Length; var u=new ulong[W]; var w=new ulong[W]; Action<ulong[],int[]> cek=(z,id)=>{ if(asing&&id[id.Length-1]<E0) return; int n=0; for(int q=0;q<W;q++) n+=Pc(z[q]); if(n<60) return; cb+=10;
     for(int o=0;o<10;o++){ int k=0,nn=0; var yy=by[0][o]; var oo=bo[0][o]; for(int q=0;q<W;q++) if(z[q]!=0){ k+=Pc(z[q]&yy[q]); nn+=Pc(z[q]&oo[q]); } if(nn>=60&&k>=.65*nn) lok.Add(Tuple.Create((int[])id.Clone(),o)); } };
    cek(bf[0][i],new[]{i}); for(int j=i+1;j<C;j++){ if(GK[j]==GK[i]) continue; int n=0; for(int q=0;q<W;q++){ u[q]=bf[0][i][q]&bf[0][j][q]; n+=Pc(u[q]); } if(n<60) continue; cek(u,new[]{i,j}); for(int k=asing?Math.Max(E0,j+1):j+1;k<C;k++){ if(GK[k]==GK[i]||GK[k]==GK[j]) continue; for(int q=0;q<W;q++) w[q]=u[q]&bf[0][k][q]; cek(w,new[]{i,j,k}); } }
    lock(kunci){ kand.AddRange(lok); coba+=cb; } });
  Console.WriteLine("A dicoba {0:N0}, tepat>=65% di CARI {1} ({2:F0}s)",coba,kand.Count,sw.Elapsed.TotalSeconds);
  var lol=new List<Tuple<int[],int,Nil,Nil>>(); int lcari=0;
  Parallel.ForEach(kand,par,z=>{ int W1=bf[1][0].Length, n1=0,k1=0; for(int q=0;q<W1;q++){ ulong a=bo[1][z.Item2][q]; foreach(int j in z.Item1) a&=bf[1][j][q]; if(a!=0){ n1+=Pc(a); k1+=Pc(a&by[1][z.Item2][q]); } } bool ok1=n1>=25&&k1>=.62*n1;
    Func<int,IEnumerable<Baris>> pil=m=>{ var L=new List<Baris>(); for(int q=0;q<bf[m][0].Length;q++){ ulong a=~0UL; foreach(int j in z.Item1) a&=bf[m][j][q]; while(a!=0){ ulong lw=a&(~a+1); int p=Pc(lw-1); L.Add(R[m][q*64+p]); a^=lw; } } return L; };
    var c0=Ukur(pil(0),z.Item2,0,null); if(!(c0.tgl>=30&&c0.shm>=10&&c0.maxbln<=.25)) return; Interlocked.Increment(ref lcari); if(!ok1) return; var c1=Ukur(pil(1),z.Item2,1,null); if(c1.tgl>=12&&c1.bln>=6) lock(kunci) lol.Add(Tuple.Create(z.Item1,z.Item2,c0,c1)); });
  Console.WriteLine("A lolos CARI {0}, lolos SARING {1} ({2:F0}s)",lcari,lol.Count,sw.Elapsed.TotalSeconds);
  // satukan pola mirip (irisan > 50% di CARI, arah sama), utamakan ketepatan CARI+SARING
  var ut=new List<Tuple<int[],int,Nil,Nil>>(); var ub=new List<ulong[]>();
  foreach(var z in lol.OrderByDescending(x=>x.Item3.tepat+x.Item4.tepat).ThenBy(x=>string.Join(",",x.Item1))){ int W=bf[0][0].Length; var a=new ulong[W]; int n=0; for(int q=0;q<W;q++){ a[q]=~0UL; foreach(int j in z.Item1) a[q]&=bf[0][j][q]; n+=Pc(a[q]); } bool mirip=false; for(int e=0;e<ut.Count&&!mirip;e++){ if((ut[e].Item2<5)!=(z.Item2<5)) continue; int k=0,ne=0; for(int q=0;q<W;q++){ k+=Pc(a[q]&ub[e][q]); ne+=Pc(ub[e][q]); } if(k>.5*Math.Min(n,ne)) mirip=true; } if(!mirip){ ut.Add(z); ub.Add(a); } if(ut.Count>=400) break; }
  Console.WriteLine("A pola berbeda {0}: NAIK {1} TURUN {2} ({3:F0}s)",ut.Count,ut.Count(x=>x.Item2<5),ut.Count(x=>x.Item2>=5),sw.Elapsed.TotalSeconds);
  foreach(var z in ut) Tulis("A",string.Join(" + ",z.Item1.Select(j=>NK[j])),z.Item2,z.Item3,z.Item4,buka?Ukur(R[2].Where(x=>z.Item1.All(j=>x.f[j])),z.Item2,2,null):null);
  if(asing){ File.WriteAllText(A[3],SB.ToString(),new UTF8Encoding(false)); return; }
  // ---------- B. per saham
  var dst=new double[X.Count][,]; int bCari=0,bSar=0; long bCoba=0; var bOut=new List<Tuple<string,int,Nil,Nil,Nil>>();
  var per=new Dictionary<int,List<Baris>[]>(); for(int m=0;m<3;m++) foreach(var x in R[m]){ List<Baris>[] p; if(!per.TryGetValue(x.s,out p)) per[x.s]=p=new[]{new List<Baris>(),new List<Baris>(),new List<Baris>()}; p[m].Add(x); }
  var besar=Enumerable.Range(0,X.Count).Select(s=>new{s,n=R[0].Count(x=>x.s==s),v=X[s].n>0?Enumerable.Range(0,X[s].n).Where(i=>X[s].t[i]>=20150101&&X[s].t[i]<20200101).Select(i=>X[s].c[i]*X[s].v[i]).DefaultIfEmpty(0).Average():0}).Where(x=>x.n>=600).OrderByDescending(x=>x.v).Take(150).Select(x=>x.s).ToArray();
  var gz=new Dictionary<int,sbyte>[besar.Length]; for(int b=0;b<besar.Length;b++){ var a=X[besar[b]]; var d=new Dictionary<int,sbyte>(); for(int i=62;i<a.n;i++){ double q=0; for(int j=i-60;j<i;j++){ double u=a.c[j]/a.c[j-1]-1; q+=u*u/60; } double z=q>0?(a.c[i]/a.c[i-1]-1)/Math.Sqrt(q):0; if(Math.Abs(z)>=1.5) d[a.t[i]]=(sbyte)Math.Sign(z); } gz[b]=d; }
  Parallel.ForEach(per.Where(x=>x.Value[0].Count>=250&&x.Value[1].Count>=100),par,kv=>{ var p=kv.Value; int s=kv.Key; int J=C+2*besar.Length; var fb=new ulong[2][][]; for(int m=0;m<2;m++){ int mm=m; fb[m]=Enumerable.Range(0,J).Select(j=>j<C?Bit(p[mm],x=>x.f[j]):Bit(p[mm],x=>{ sbyte w; return gz[(j-C)/2].TryGetValue(x.t,out w)&&w==((j-C)%2==0?1:-1); })).ToArray(); }
    var yb=new ulong[2][][]; var ob=new ulong[2][][]; var ds=new double[3,10]; for(int m=0;m<2;m++){ int mm=m; yb[m]=Enumerable.Range(0,10).Select(o=>Bit(p[mm],x=>!float.IsNaN(x.y[o])&&B(x.y[o],o))).ToArray(); ob[m]=Enumerable.Range(0,10).Select(o=>Bit(p[mm],x=>!float.IsNaN(x.y[o]))).ToArray(); }
    for(int m=0;m<3;m++) for(int o=0;o<10;o++){ int n=p[m].Count(x=>!float.IsNaN(x.y[o])); ds[m,o]=n>0?p[m].Count(x=>!float.IsNaN(x.y[o])&&B(x.y[o],o))/(double)n:0; }
    var lok=new List<Tuple<string,int,Nil,Nil,Nil,ulong[]>>(); long cb=0; int lc=0; int W=fb[0][0].Length,W1=fb[1][0].Length; var u=new ulong[W];
    Func<int,string> nmk=j=>j<C?NK[j]:X[besar[(j-C)/2]].k+((j-C)%2==0?" melonjak":" anjlok");
    Action<ulong[],int,int> cek=(z,a,b)=>{ int n=0; for(int q=0;q<W;q++) n+=Pc(z[q]); if(n<25) return; cb+=10; for(int o=0;o<10;o++){ int k=0,nn=0; for(int q=0;q<W;q++){ k+=Pc(z[q]&yb[0][o][q]); nn+=Pc(z[q]&ob[0][o][q]); } if(nn<25||k<.72*nn) continue; Func<Baris,bool> f=x=>{ foreach(int j in new[]{a,b}){ if(j<0) continue; if(j<C){ if(!x.f[j]) return false; } else { sbyte w; if(!(gz[(j-C)/2].TryGetValue(x.t,out w)&&w==((j-C)%2==0?1:-1))) return false; } } return true; };
      var c0=Ukur(p[0].Where(f),o,0,x=>ds[0,o]); if(c0.bln<8) continue; lc++; int k1=0,n1=0; for(int q=0;q<W1;q++){ ulong g=fb[1][a][q]&(b>=0?fb[1][b][q]:~0UL)&ob[1][o][q]; n1+=Pc(g); k1+=Pc(g&yb[1][o][q]); } if(n1<12||k1<.66*n1) continue; var c1=Ukur(p[1].Where(f),o,1,x=>ds[1,o]); if(c1.bln<5) continue;
      lok.Add(Tuple.Create(X[s].k+": "+nmk(a)+(b>=0?" + "+nmk(b):""),o,c0,c1,buka?Ukur(p[2].Where(f),o,2,x=>ds[2,o]):null,(ulong[])z.Clone())); } };
    for(int i=0;i<J;i++){ if(i<C&&GK[i]==23) continue; if(i>=C&&besar[(i-C)/2]==s) continue; cek(fb[0][i],i,-1); if(i>=C) continue; for(int j=i+1;j<C;j++){ if(GK[j]==GK[i]||GK[j]==23) continue; for(int q=0;q<W;q++) u[q]=fb[0][i][q]&fb[0][j][q]; cek(u,i,j); } }
    var pk=new List<Tuple<string,int,Nil,Nil,Nil,ulong[]>>(); foreach(var z in lok.OrderByDescending(x=>x.Item3.tepat+x.Item4.tepat)){ int n=z.Item6.Sum(x=>Pc(x)); if(pk.Any(e=>(e.Item2<5)==(z.Item2<5)&&Enumerable.Range(0,W).Sum(q=>Pc(e.Item6[q]&z.Item6[q]))>.5*Math.Min(n,e.Item6.Sum(x=>Pc(x))))) continue; pk.Add(z); }
    lock(kunci){ bCoba+=cb; bCari+=lc; bSar+=lok.Count; foreach(var z in pk) bOut.Add(Tuple.Create(z.Item1,z.Item2,z.Item3,z.Item4,z.Item5)); } });
  Console.WriteLine("B dicoba {0:N0}, lolos CARI {1}, SARING {2}, pola berbeda {3} (NAIK {4}) ({5:F0}s)",bCoba,bCari,bSar,bOut.Count,bOut.Count(x=>x.Item2<5),sw.Elapsed.TotalSeconds);
  foreach(var z in bOut.OrderByDescending(x=>x.Item3.tepat+x.Item4.tepat)) Tulis("B",z.Item1,z.Item2,z.Item3,z.Item4,z.Item5);
  File.WriteAllText(A[3],SB.ToString(),new UTF8Encoding(false)); }
}

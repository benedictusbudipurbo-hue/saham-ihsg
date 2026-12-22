/* Grafik harga + tanda sinyal di kartu saham. Data GS dibuat grafik_sinyal.py. Tanpa pustaka luar. */
(function(){
var G=window.GS,W0=document.getElementById('gs');if(!G||!W0)return;
var N=G.c.length,H='#3fb950',M='#f85149',K='#d29922',U='#bc8cff',B='#58a6ff',A='#8b949e',O='#f0883e';
var BL='Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des'.split(' ');
/* kode: [golongan, huruf di tanda, warna, di bawah harga?, keterangan] */
var S={an:['ma50','50',H,1,'Tembus naik MA50'],at:['ma50','50',M,0,'Tembus turun MA50'],bn:['ma200','200',H,1,'Tembus naik MA200'],bt:['ma200','200',M,0,'Tembus turun MA200'],
 J:['jenuh1','↺',A,1,'Jenuh jual (satu ukuran)'],B:['beli','!',O,0,'Jenuh beli jangka pendek'],T:['mgg','T',H,0,'Tertinggi 52 minggu'],R:['mgg','R',M,1,'Terendah 52 minggu'],
 V:['vol','V',B,1,'Volume melonjak (≥ 3x biasa)'],Qa:['bb','BB',H,0,'Bollinger menyempit lalu tembus atas'],Qb:['bb','BB',M,1,'Bollinger menyempit lalu tembus bawah'],D:['div','D',K,1,'Ex-dividen'],S:['alat','S','#e6edf3',0,'Sinyal alat berubah']};
[0,1,2,3].forEach(function(i){S['K'+i]=['jenuh','↺',U,1,'Jenuh jual kuat, skor pendukung '+i+' dari 3']});
var GOL=[['ma50','Tembus MA50',1],['ma200','Tembus MA200',1],['jenuh','Jenuh jual kuat',1],['jenuh1','Jenuh jual biasa',0],['beli','Jenuh beli',0],['mgg','Tertinggi/terendah 52 mgg',1],['bb','Bollinger squeeze',1],['vol','Volume melonjak',0],['div','Ex-dividen',1],['alat','Sinyal alat',1]];
var nyala={},rentang=126,pilih=null;GOL.forEach(function(g){nyala[g[0]]=!!g[2]});
try{var z=JSON.parse(localStorage.getItem('saham.grafik')||'{}');if(z.r)rentang=z.r;for(var q in z.n||{})if(q in nyala)nyala[q]=!!z.n[q]}catch(e){}
function simpan(){try{localStorage.setItem('saham.grafik',JSON.stringify({r:rentang,n:nyala}))}catch(e){}}
function f(v){return v==null?'–':v.toLocaleString('id-ID',{maximumFractionDigits:v<100?1:0})}
function pc(v){return (v>0?'+':v<0?'−':'')+Math.abs(v).toLocaleString('id-ID',{minimumFractionDigits:1,maximumFractionDigits:1})+'%'}
function tg(i){var t=G.t[i];return (+t.slice(6))+' '+BL[+t.slice(4,6)-1]+' '+t.slice(0,4)}
function ket(e){var s=S[e[1]];return s[4]+(e[1]==='D'?' Rp'+f(e[2])+' per saham':e[1]==='S'?': '+e[2]+' → '+e[3]:'')}
function uangV(v){return v>=1e9?(v/1e9).toFixed(1).replace('.',',')+' M':v>=1e6?(v/1e6).toFixed(1).replace('.',',')+' jt':f(v)}
W0.innerHTML='<style>#gs .gb{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0}#gs button{background:#0d1117;color:#8b949e;border:1px solid #30363d;border-radius:14px;padding:5px 11px;font-size:12px;cursor:pointer}'+
 '#gs button.on{color:#e6edf3;border-color:#58a6ff;background:#1b2b42}#gs svg{display:block;width:100%;touch-action:pan-y;cursor:crosshair}#gs .bc{min-height:42px;font-size:12.5px;line-height:1.5}#gs td,#gs th{vertical-align:top}#gs .ki{text-align:left}</style>'+
 '<div class="gb" id="gsR"></div><div class="bc" id="gsB"></div><div id="gsG"></div><div class="gb" id="gsC"></div><div id="gsT"></div>';
var el=function(i){return document.getElementById(i)};
[[63,'3 bln'],[126,'6 bln'],[250,'1 th'],[500,'2 th']].forEach(function(r){var b=document.createElement('button');b.type='button';b.textContent=r[1];b.onclick=function(){rentang=r[0];pilih=null;simpan();semua()};b.dataset.r=r[0];el('gsR').appendChild(b)});
GOL.forEach(function(g){var b=document.createElement('button');b.type='button';b.dataset.g=g[0];b.textContent=g[1];b.onclick=function(){nyala[g[0]]=!nyala[g[0]];simpan();semua()};el('gsC').appendChild(b)});
function tampil(){var a=Math.max(0,N-rentang);return G.s.filter(function(e){return e[0]>=a&&nyala[S[e[1]][0]]})}
G.s=G.s.filter(function(e){return S[e[1]]});  /* kode sinyal yang belum dikenal versi ini dilewati, grafik tetap tergambar */
var Q=null;
function gambar(){
 var W=Math.max(300,el('gsG').clientWidth||700),kecil=W<520,HP=kecil?290:360,HV=54,R=kecil?44:54,L=4,a=Math.max(0,N-rentang),n=N-a,ev=tampil(),i,s=[];
 var bb=nyala.bb&&G.u,lo=1/0,hi=0;for(i=a;i<N;i++){lo=Math.min(lo,G.l[i]);hi=Math.max(hi,G.h[i]);[G.a[i],G.b[i]].concat(bb?[G.u[i],G.d[i]]:[]).forEach(function(v){if(v!=null){lo=Math.min(lo,v);hi=Math.max(hi,v)}})}
 if(!(hi>lo)){hi=hi*1.02||1;lo=lo*.98}
 var pad=(hi-lo)*.13;lo=Math.max(lo-pad,lo*.5);hi+=pad;
 var X=function(i){return L+(W-L-R)*(i-a+.5)/n},Y=function(v){return 8+(HP-16)*(1-(v-lo)/(hi-lo))};
 Q={X:X,a:a,n:n,W:W,L:L,R:R};
 var t=function(x,y,x0,w,k){return '<text x="'+x+'" y="'+y+'" fill="'+w+'"'+(k?' text-anchor="'+k+'"':'')+'>'+x0+'</text>'};
 for(i=0;i<5;i++){var v=lo+(hi-lo)*(i+.5)/5;s.push('<line x1="'+L+'" x2="'+(W-R)+'" y1="'+Y(v)+'" y2="'+Y(v)+'" stroke="#262c36"/>'+(Math.abs(Y(v)-Y(G.c[N-1]))<14?'':t(W-R+4,Y(v)+4,f(v),'#6e7681')))}
 var dari=-99;for(i=a+1;i<N;i++)if(G.t[i].slice(4,6)!==G.t[i-1].slice(4,6)&&X(i)-dari>(kecil?52:60)&&X(i)<W-R-24){dari=X(i);s.push('<line x1="'+X(i)+'" x2="'+X(i)+'" y1="8" y2="'+(HP+HV)+'" stroke="#1f252e"/>'+t(X(i),HP+HV+14,BL[+G.t[i].slice(4,6)-1]+' '+G.t[i].slice(2,4),A,'middle'))}
 var vm=G.v.slice(a).sort(function(x,y){return x-y})[Math.floor(.98*(n-1))]||1,lb=Math.max(.8,(W-L-R)/n*.72),lilin=(W-L-R)/n>=2.4;
 for(i=a;i<N;i++){var h=Math.min(1,G.v[i]/vm)*(HV-8);s.push('<rect x="'+(X(i)-lb/2)+'" y="'+(HP+HV-h)+'" width="'+lb+'" height="'+h+'" fill="'+(i&&G.c[i]<G.c[i-1]?M:H)+'" opacity=".45"/>')}
 if(bb){(G.q||[]).forEach(function(r){var x0=Math.max(r[0],a),x1=r[1];if(x1<a)return;s.push('<rect x="'+(X(x0)-(W-L-R)/n/2)+'" y="8" width="'+Math.max(1,X(x1)-X(x0)+(W-L-R)/n)+'" height="'+(HP-16)+'" fill="#d29922" opacity=".09"/>')});
  ['u','d'].forEach(function(k){var p=[];for(i=a;i<N;i++)if(G[k][i]!=null)p.push(X(i).toFixed(1)+','+Y(G[k][i]).toFixed(1));s.push('<polyline fill="none" stroke="#8b949e" stroke-width="1" stroke-dasharray="3 3" points="'+p.join(' ')+'"/>')})}
 [['b',O],['a',B]].forEach(function(m){var p=[];for(i=a;i<N;i++)if(G[m[0]][i]!=null)p.push(X(i).toFixed(1)+','+Y(G[m[0]][i]).toFixed(1));s.push('<polyline fill="none" stroke="'+m[1]+'" stroke-width="1.5" points="'+p.join(' ')+'"/>')});
 if(lilin)for(i=a;i<N;i++){var w=G.c[i]>=G.o[i]?H:M,y1=Y(Math.max(G.o[i],G.c[i])),y2=Y(Math.min(G.o[i],G.c[i]));
  s.push('<line x1="'+X(i)+'" x2="'+X(i)+'" y1="'+Y(G.h[i])+'" y2="'+Y(G.l[i])+'" stroke="'+w+'"/><rect x="'+(X(i)-lb/2)+'" y="'+y1+'" width="'+lb+'" height="'+Math.max(1,y2-y1)+'" fill="'+w+'"/>')}
 else{var p=[];for(i=a;i<N;i++)p.push(X(i).toFixed(1)+','+Y(G.c[i]).toFixed(1));s.push('<polyline fill="none" stroke="#e6edf3" stroke-width="1.5" points="'+p.join(' ')+'"/>')}
 /* tanda: ditumpuk menjauh dari harga bila berdekatan */
 var isi=[];ev.forEach(function(e){var d=S[e[1]],x=X(e[0]),bw=d[3],lbr=d[1].length>2?22:d[1].length>1?17:15,y=bw?Y(G.l[e[0]])+13:Y(G.h[e[0]])-13,k=0,batas=bw?HP-6:8,ubah;
  do{ubah=false;isi.forEach(function(o){if(Math.abs(o.x-x)<(o.w+lbr)/2+1&&Math.abs(o.y-y)<15){y=bw?o.y+15:o.y-15;ubah=true}})}while(ubah&&++k<12);
  var titik=bw?y>batas:y<batas;if(titik){s.push('<circle cx="'+x+'" cy="'+(bw?Y(G.l[e[0]])+4:Y(G.h[e[0]])-4)+'" r="3" fill="'+d[2]+'"/>');return}
  isi.push({x:x,y:y,w:lbr});var g=bw?Y(G.l[e[0]]):Y(G.h[e[0]]);
  s.push('<g class="tanda"><line x1="'+x+'" x2="'+x+'" y1="'+g+'" y2="'+y+'" stroke="'+d[2]+'" opacity=".5"/><rect x="'+(x-lbr/2)+'" y="'+(y-7)+'" width="'+lbr+'" height="14" rx="4" fill="#0d1117" stroke="'+d[2]+'"/><text x="'+x+'" y="'+(y+3.6)+'" text-anchor="middle" font-size="10" font-weight="700" fill="'+d[2]+'">'+d[1]+'</text></g>')});
 var c=G.c[N-1];s.push('<line x1="'+L+'" x2="'+(W-R)+'" y1="'+Y(c)+'" y2="'+Y(c)+'" stroke="#e6edf3" stroke-dasharray="2 4" opacity=".5"/><rect x="'+(W-R+1)+'" y="'+(Y(c)-8)+'" width="'+(R-2)+'" height="16" rx="3" fill="#e6edf3"/>'+t(W-R+4,Y(c)+4,f(c),'#0d1117'));
 s.push('<line id="gsX" y1="4" y2="'+(HP+HV)+'" stroke="#e6edf3" opacity=".6" visibility="hidden"/>');
 el('gsG').innerHTML='<svg viewBox="0 0 '+W+' '+(HP+HV+20)+'" font-family="system-ui" font-size="11" role="img" aria-label="Grafik harga dengan tanda sinyal">'+s.join('')+'</svg>';
 var g=el('gsG').firstChild,ke=function(e){var r=g.getBoundingClientRect(),x=(e.clientX-r.left)*W/r.width;pilih=Math.max(a,Math.min(N-1,a+Math.floor((x-L)/((W-L-R)/n))));baca()};
 g.addEventListener('pointermove',ke);g.addEventListener('pointerdown',ke);g.addEventListener('pointerleave',function(e){if(e.pointerType==='mouse'){pilih=null;baca()}});baca()}
function baca(){var i=pilih==null?N-1:pilih,x=el('gsX'),d=i?100*(G.c[i]/G.c[i-1]-1):0;if(x){x.setAttribute('visibility',pilih==null?'hidden':'visible');x.setAttribute('x1',Q.X(i));x.setAttribute('x2',Q.X(i))}
 var e=G.s.filter(function(y){return y[0]===i&&nyala[S[y[1]][0]]});
 el('gsB').innerHTML='<b>'+tg(i)+'</b> · tutup <b>'+f(G.c[i])+'</b> <span class="'+(d>=0?'pos':'neg')+'">'+pc(d)+'</span> · <span style="color:'+B+'">MA50 '+f(G.a[i])+'</span> · <span style="color:'+O+'">MA200 '+f(G.b[i])+'</span>'+(nyala.bb&&G.u&&G.u[i]!=null?' · pita '+f(G.d[i])+'–'+f(G.u[i])+((G.q||[]).some(function(r){return i>=r[0]&&i<=r[1]})?' <span class="kun">(menyempit)</span>':''):'')+' · volume '+uangV(G.v[i])+
 '<br>'+(e.length?e.map(function(y){return '<b style="color:'+S[y[1]][2]+'">'+ket(y)+'</b>'}).join(' · '):'<span class="redup">'+(pilih==null?'Ketuk atau geser di grafik untuk membaca tiap hari.':'Tidak ada tanda pada hari ini.')+'</span>')}
function tabel(){var ev=tampil().slice().reverse(),x=ev.slice(0,10);
 el('gsT').innerHTML=x.length?'<div class="gulir"><table><thead><tr><th class="ki">Tanggal</th><th class="ki">Sinyal</th><th>Harga</th><th>20 hari sesudah</th><th>Sampai kini</th></tr></thead><tbody>'+x.map(function(e){var i=e[0],j=i+20,k=100*(G.c[N-1]/G.c[i]-1),u=j<N?100*(G.c[j]/G.c[i]-1):null,w=function(v){return '<span class="'+(v>=0?'pos':'neg')+'">'+pc(v)+'</span>'};
  return '<tr><td>'+tg(i)+'</td><td class="ki" style="color:'+S[e[1]][2]+'">'+ket(e)+'</td><td>'+f(G.c[i])+'</td><td>'+(u==null?'<span class="redup">belum 20 hari</span>':w(u))+'</td><td>'+(i===N-1?'–':w(k))+'</td></tr>'}).join('')+'</tbody></table></div><p class="redup">'+(ev.length>10?'10 terakhir dari '+ev.length+' tanda di rentang ini. ':'')+'Gerak harga tanpa dividen; naik sesudah satu tanda bisa saja kebetulan.</p>':'<p class="redup">Tidak ada tanda pada rentang dan pilihan ini.</p>'}
function semua(){document.querySelectorAll('#gsR button').forEach(function(b){b.className=+b.dataset.r===rentang?'on':''});
 document.querySelectorAll('#gsC button').forEach(function(b){b.className=nyala[b.dataset.g]?'on':'';b.setAttribute('aria-pressed',!!nyala[b.dataset.g])});gambar();tabel()}
semua();var lama=el('gsG').clientWidth;window.addEventListener('resize',function(){var w=el('gsG').clientWidth;if(w!==lama){lama=w;gambar()}});
window.GrafikUji={ev:tampil,S:S};
})();

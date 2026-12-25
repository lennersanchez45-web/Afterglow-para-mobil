// Follows an engine's revs through a recording and measures the strength of every half order of the crank. Nothing is stored.
const N=8192,HOP=2048,SR=48000;
const re=new Float64Array(N),im=new Float64Array(N),W=Float64Array.from({length:N},(_,i)=>.5-.5*Math.cos(2*Math.PI*i/N));
const cs=Float64Array.from({length:N/2},(_,i)=>Math.cos(2*Math.PI*i/N)),sn=Float64Array.from({length:N/2},(_,i)=>-Math.sin(2*Math.PI*i/N));
function fft(){for(let i=1,j=0;i<N;i++){let b=N>>1;for(;j&b;b>>=1)j^=b;j^=b;if(i<j){let t=re[i];re[i]=re[j];re[j]=t;t=im[i];im[i]=im[j];im[j]=t}}
 for(let l=2;l<=N;l<<=1){const h=l>>1,s=N/l;for(let i=0;i<N;i+=l)for(let k=0;k<h;k++){const c=cs[k*s],d=sn[k*s],a=i+k,b=a+h,x=re[b]*c-im[b]*d,y=re[b]*d+im[b]*c;re[b]=re[a]-x;im[b]=im[a]-y;re[a]+=x;im[a]+=y}}}
async function load(url,from=0,to=1e9){const b=await(await fetch(url)).arrayBuffer();const a=await new OfflineAudioContext(1,48000,48000).decodeAudioData(b);const n0=Math.floor(from*SR),n1=Math.min(a.length,Math.floor(to*SR)),o=new Float32Array(n1-n0);for(let c=0;c<a.numberOfChannels;c++){const d=a.getChannelData(c);for(let i=n0;i<n1;i++)o[i-n0]+=d[i]/a.numberOfChannels}return o}
function spectra(x){const S=[];for(let s=0;s+N<=x.length;s+=HOP){for(let i=0;i<N;i++){re[i]=x[s+i]*W[i];im[i]=0}fft();const p=new Float32Array(N/2);for(let i=0;i<N/2;i++)p[i]=(re[i]*re[i]+im[i]*im[i])/(N*N/16)+1e-14;S.push(p)}return S}
const at=(a,f)=>{const b=f*N/SR,i=Math.floor(b),t=b-i;return a[i]*(1-t)+a[i+1]*t};
// whitened dB: how far each bin stands out from its neighbourhood
function white(p){const m=Math.min(700,p.length),d=new Float32Array(m),L=new Float32Array(m);for(let i=0;i<m;i++)L[i]=10*Math.log10(p[i]);const R=22;let s=0,n=0;for(let i=0;i<R;i++){s+=L[i];n++}for(let i=0;i<m;i++){d[i]=Math.max(-3,Math.min(18,L[i]-s/n));if(i+R<m){s+=L[i+R];n++}if(i-R>=0){s-=L[i-R];n--}}return d}
// fire: ignitions per turn of the crank (2 four or two-rotor, 3 six)
function track(S,fire,lo,hi,half=.5){const g=[];for(let r=lo;r<=hi;r*=1.012)g.push(r);const K=g.length,T=S.length,sc=[];
 for(const p of S){const w=white(p),e=new Float32Array(K);for(let k=0;k<K;k++){const F=g[k]/60*fire;let a=0,n=0,b=0,m=0;for(let h=1;h<=12&&h*F<3600;h++){a+=at(w,h*F)/Math.sqrt(h);n+=1/Math.sqrt(h);b+=at(w,(h-.5)*F)/Math.sqrt(h);m+=1/Math.sqrt(h)}e[k]=a/n-half*b/m}sc.push(e)}
 let v=sc[0].slice(),bk=[];for(let t=1;t<T;t++){const u=new Float32Array(K),q=new Int16Array(K);for(let k=0;k<K;k++){let m=-1e9,j0=0;for(let j=Math.max(0,k-9);j<=Math.min(K-1,k+9);j++){const c=v[j]-.13*Math.abs(j-k);if(c>m){m=c;j0=j}}u[k]=m+sc[t][k];q[k]=j0}bk.push(q);v=u}
 let k=0;for(let i=1;i<K;i++)if(v[i]>v[k])k=i;const o=new Array(T);for(let t=T-1;t>=0;t--){o[t]=[g[k],sc[t][k]];if(t)k=bk[t-1][k]}return o}
// strength of the half orders 1..H, averaged by revs and by whether the revs rise or fall
function orders(S,path,o){const H=o.H||48,step=o.step||750,need=o.need||4.5,bins={};
 for(let t=3;t<S.length-3;t++){const[r,q]=path[t];if(q<need)continue;const sl=(path[t+3][0]-path[t-3][0])/r/(6*HOP/SR);const d=sl>.10?'up':sl<-.10?'dn':'st';
  const b=Math.floor(r/step)*step,k=d+b;const p=S[t];let tot=0;for(let i=5;i<2700;i++)tot+=p[i];const B=bins[k]||(bins[k]={n:0,r:0,lv:0,a:new Float64Array(H+1),z:new Float64Array(26)});B.n++;B.r+=r;B.lv+=10*Math.log10(tot);
  const f=r/120;for(let h=1;h<=H;h++){const c=h*f*N/SR,w=Math.max(1.5,Math.min(f*N/SR*.3,3));let m=0;for(let i=Math.max(1,Math.round(c-w));i<=c+w;i++)m+=p[i];B.a[h]+=m/tot}
  for(let j=0;j<26;j++){const f0=40*Math.pow(2,j/3),i0=Math.floor(f0*.891*N/SR),i1=Math.max(i0+1,Math.floor(f0*1.122*N/SR));let m=0;for(let i=i0;i<i1&&i<N/2;i++)m+=p[i];B.z[j]+=m/tot}}
 const out={};for(const k of Object.keys(bins).sort()){const B=bins[k];if(B.n<(o.min||5))continue;out[k]={n:B.n,rpm:Math.round(B.r/B.n),lv:+(B.lv/B.n).toFixed(1),a:Array.from(B.a).slice(1).map(x=>+(10*Math.log10(x/B.n+1e-9)).toFixed(1)),z:Array.from(B.z).map(x=>+(10*Math.log10(x/B.n+1e-9)).toFixed(1))}}return out}
function draw(S,path,fire,y0,h,title){const c=document.getElementById('c').getContext('2d'),w=1700,T=S.length,top=1500;const I=c.createImageData(w,h);for(let x=0;x<w;x++){const p=S[Math.floor(x*T/w)];for(let y=0;y<h;y++){const f=(1-y/h)*top;const v=Math.max(0,Math.min(255,(10*Math.log10(at(p,f))+85)*3.6));const i=(y*w+x)*4;I.data[i]=v;I.data[i+1]=v*v/255;I.data[i+2]=80*(v/255);I.data[i+3]=255}}c.putImageData(I,0,y0);
 for(let x=0;x<w;x++){const[r,q]=path[Math.floor(x*T/w)];c.fillStyle=q>4.5?'#0ff':'#07a';c.fillRect(x,y0+h*(1-r/60*fire/top),1,2)}c.fillStyle='#fff';c.font='16px monospace';c.fillText(title,8,y0+18)}
const url=n=>'https://upload.wikimedia.org/wikipedia/commons/'+n;
async function find(t){const j=await(await fetch('https://commons.wikimedia.org/w/api.php?origin=*&format=json&action=query&generator=search&gsrnamespace=6&gsrlimit=20&prop=imageinfo&iiprop=url&gsrsearch='+encodeURIComponent('filetype:audio "engine and exhaust sound" '+t))).json();return Object.values(j.query?.pages||{}).map(p=>[p.title,p.imageinfo[0].url])}
// finer tables: level of each half order, the floor between them and the whole spectrum, by true revs and load; mul corrects the octave
function table(S,path,mul,o){const H=80,step=400,bins={};for(let t=3;t<S.length-3;t++){const[r0,q]=path[t];const r=r0*mul;if(q<(o.need||4.5)||r<(o.lo||900)||r>(o.hi||9000))continue;const sl=(path[t+3][0]-path[t-3][0])/r0/(6*HOP/SR);if(Math.abs(sl)>1.2)continue;const k=(sl<-.10?'dn':'on')+Math.floor(r/step)*step;const p=S[t];let tot=0;for(let i=5;i<2700;i++)tot+=p[i];
 const B=bins[k]||(bins[k]={n:0,r:0,lv:0,a:new Float64Array(H),f:new Float64Array(H),z:new Float64Array(33)});B.n++;B.r+=r;B.lv+=tot;const f=r/120*N/SR;
 for(let h=1;h<=H;h++){const c=h*f;if(c>N/2-8)break;let m=0,w=Math.max(1.5,Math.min(f*.35,3));for(let i=Math.max(1,Math.round(c-w));i<=c+w;i++)m+=p[i];B.a[h-1]+=m/tot;let z=0;for(const s of[-.5,.5]){const i=Math.round(c+s*f);z+=(p[i]+p[i-1<1?1:i-1])/4}B.f[h-1]+=z/tot}
 for(let j=0;j<33;j++){const f0=31.5*Math.pow(2,j/4),i0=Math.round(f0*.917*N/SR),i1=Math.max(i0+1,Math.round(f0*1.09*N/SR));let m=0;for(let i=i0;i<i1&&i<N/2;i++)m+=p[i];B.z[j]+=m/tot}}
 const out=[];const d=x=>+(10*Math.log10(x+1e-10)).toFixed(1);for(const k of Object.keys(bins)){const B=bins[k];if(B.n<4)continue;out.push({on:k.slice(0,2)=='on'?1:0,n:B.n,rpm:B.r/B.n,lv:d(B.lv/B.n),a:Array.from(B.a,x=>d(x/B.n)),f:Array.from(B.f,x=>d(x/B.n)),z:Array.from(B.z,x=>d(x/B.n))})}return out}
const send=(n,d)=>fetch('http://127.0.0.1:8178/'+n,{method:'POST',mode:'no-cors',body:JSON.stringify(d)});
async function measure(name,a,b,id,q,fire,mul,o={}){const u=q?(await find(q)).find(x=>x[0].includes(id))[1]:id;const x=await load(u,a,b),S=spectra(x),p=track(S,fire,o.tlo||700,o.thi||8600);const T=table(S,p,mul,o);await send(name,T);return name+' '+T.map(t=>(t.on?'+':'-')+Math.round(t.rpm)+':'+t.n).join(' ')}

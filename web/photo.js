// Photo mode: the controls round the picture. The engine is the camera and the darkroom; frames, captions and saving happen here.
import*as snd from './sound.js';
const $=i=>document.getElementById(i),el=$('photo'),cv=$('c'),mat=$('mat'),root=document.documentElement;
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),log=(a,b)=>[t=>a*(b/a)**t,v=>Math.log(v/a)/Math.log(b/a)],lin=(a,b)=>[t=>a+(b-a)*t,v=>(v-a)/(b-a)];
let host,on=false,busy=false,bare=false,hold=null,tab='camera',info=[],asked=0,snap=0,shot=null,need=true;
export const open=()=>on,shooting=()=>busy;
const names=['Alba','Cinder','Tidewater','Violetta','Citrine','Nocturne'],areas=['Coast','Mountain pass','City','Bridge'];

// --- films --- nine numbers mix red, green and blue; then the tint of shadows and highlights, contrast and fade. Same sums as film_() in post.wgsl.
const W=[.2126,.7152,.0722],sat=s=>[0,1,2].flatMap(r=>[0,1,2].map(c=>W[c]*(1-s)+(r==c?s:0))),mono=w=>[...w,...w,...w],O=[0,0,0];
export const films=[['None',[...sat(1),...O,...O,0,0]],['Afterglow',[...sat(1.08),.045,-.005,.07,.06,.012,-.05,.16,0]],['Neon',[...sat(1.28),-.03,.012,.12,.05,-.035,.05,.24,0]],['Teal',[...sat(1.05),-.045,.022,.055,.055,.014,-.06,.2,0]],
  ['400',[...sat(.90),.004,.026,.006,.035,.02,-.03,.12,.34]],['1986',[...sat(.72),.035,.004,.06,.05,.026,-.05,-.06,.85]],['Chrome',[...sat(1.22),-.012,-.004,.02,.012,.006,0,.42,0]],['Bleach',[...sat(.38),0,.004,.012,.012,.01,0,.58,0]],
  ['Midnight',[...sat(.70),-.03,.004,.10,-.05,.004,.055,.18,0]],['Infrared',[-.10,1.28,-.10,.42,-.05,.42,.10,-.02,.86,0,0,.02,.03,.02,.03,.14,.05]],['Silver',[...mono([.36,.50,.14]),...O,...O,.52,0]],['Ink',[...mono([.26,.56,.18]),-.004,.002,.035,.022,.012,-.018,.08,.42]]];
const tone=(x,k)=>{x=clamp(x,0,1);return k>0?x+(x*x*(3-2*x)-x)*k:x+(.42+(x-.42)*.45-x)*-k};
function develop(px,f){for(let i=0;i<px.length;i+=4){const c=[px[i]/255,px[i+1]/255,px[i+2]/255];let o=[0,1,2].map(r=>f[r*3]*c[0]+f[r*3+1]*c[1]+f[r*3+2]*c[2]);const y=clamp(o[0]*W[0]+o[1]*W[1]+o[2]*W[2],0,1);for(let r=0;r<3;r++){let x=o[r]+f[9+r]*(1-y)**2+f[12+r]*y*y;x=tone(x,f[15]);px[i+r]=255*(f[16]*.16+x*(1-f[16]*.22))}}}

// --- every control ---
const ratios=[['Screen',0],['16:9',16/9],['21:9',2.39],['3:2',1.5],['4:3',4/3],['1:1',1],['4:5',.8],['9:16',9/16]];
const frames=['None','Line','Print','Instant','Film','Gallery','Poster','Cinema'],logos=['None','Corner','Centre','Big title','Big name'],skies=['As it was','Clear','Mist','Rain','Storm'],angles=['Front','Side','Rear','Wheel','Far','Above'];
const pc=v=>Math.round(v*100)+'%',sg=(v,d=0)=>(v>0?'+':'')+v.toFixed(d);
const fresh=()=>({lens:50,stop:2.8,shutter:125,roll:0,ev:0,contrast:0,warmth:0,colour:1,vignette:.3,grain:.012,glow:1,drops:0,film:0,strength:1,car:1,others:1,smoke:1,marks:1,sun:null,az:0,sky:0,back:0,near:0,ratio:0,frame:0,logo:0,details:0,thirds:0,size:3840,type:'jpeg'});
let s=fresh();
const S={ // name: words, scale, how to say the value
  lens:['Lens',log(14,200),v=>Math.round(v)+' mm'],stop:['Aperture',log(1.2,16),v=>'f/'+(v<10?v.toFixed(1):Math.round(v))],shutter:['Shutter',log(1000,15),v=>'1/'+(v>=100?Math.round(v/5)*5:Math.round(v))],ev:['Exposure',lin(-3,3),v=>sg(v,1)+' EV'],roll:['Tilt',lin(-30,30),v=>sg(v)+'°'],
  back:['Moment',lin(-8,0),v=>v>-.05?'Now':(-v).toFixed(1)+' s earlier'],sun:['Sun height',lin(-8,24),v=>Math.round(v)+'°'],az:['Sun direction',lin(-180,180),v=>sg(v)+'°'],drops:['Drops on the lens',lin(0,1),pc],
  strength:['Strength',lin(0,1),pc],contrast:['Contrast',lin(-1,1),v=>sg(v*100)],warmth:['Warmth',lin(-1,1),v=>sg(v*100)],colour:['Colour',lin(0,2),pc],vignette:['Vignette',lin(0,1),pc],grain:['Grain',lin(0,.08),v=>pc(v/.08)],glow:['Glow',lin(0,3),pc]};
const tabs={camera:[['pick','angle','Angles',angles],'lens','stop','focus','ev','shutter','roll',['flag','thirds','Thirds']],scene:['back','sun','az',['pick','sky','Weather',skies],['flag','car','Car'],['flag','others','Other cars'],['flag','smoke','Smoke'],['flag','marks','Tyre marks'],'drops'],
  film:['films','strength','contrast','warmth','colour','vignette','grain','glow'],frame:[['pick','ratio','Shape',ratios.map(r=>r[0])],['pick','frame','Frame',frames],['pick','logo','Lettering',logos],['flag','details','Details'],['pick','size','Size',['Full HD','4K'],[1920,3840]],['pick','type','File',['JPEG','PNG'],['jpeg','png']]]};
const E=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const made={};
function slider(k){const[w,[to,from],say]=S[k],l=E('label','row'),i=E('input'),o=E('output');i.type='range';i.min=0;i.max=1;i.step=.001;l.append(E('span',0,w),o,i);
  i.oninput=()=>{let v=to(+i.value);if(['ev','contrast','warmth','roll','az'].includes(k)&&Math.abs(+i.value-.5)<.012)v=0;s[k]=v;apply(k);paint()};
  l.ondblclick=()=>{s[k]=fresh()[k];if(k=='sun')s.sun=null;if(k=='lens')s.lens=50;apply(k);paint()};
  l.dataset.k=k;made[k]=()=>{const v=k=='sun'&&s.sun==null?info[3]??0:s[k];i.value=clamp(from(v),0,1);i.style.setProperty('--at',i.value*100+'%');o.textContent=say(v)};return l}
function pick([,k,w,list,vals]){const f=E('fieldset');f.dataset.k=k;f.append(E('legend',0,w));list.forEach((x,i)=>{const b=E('button',0,x);b.type='button';b.onclick=()=>{if(k=='angle')app().photo_angle(i),s.lens=app().photo_info()[0],s.roll=0;else{s[k]=vals?vals[i]:i;apply(k)}snd.cue(40,2,0);paint()};f.append(b)});
  if(k!='angle')made[k]=()=>[...f.querySelectorAll('button')].forEach((b,i)=>b.setAttribute('aria-pressed',(vals?vals[i]:i)==s[k]));return f}
function flag([,k,w]){const b=E('button','flag',w);b.type='button';b.dataset.k=k;b.setAttribute('role','switch');b.onclick=()=>{s[k]=s[k]?0:1;apply(k);snd.cue(40,2,0);paint()};made[k]=()=>b.setAttribute('aria-checked',!!s[k]);return b}
function focus(){const d=E('div','row focus'),o=E('output'),b=E('button','flag','Keep the car sharp');b.type='button';b.setAttribute('role','switch');b.onclick=()=>{s.near=s.near?0:info[1];apply('near');paint()};d.append(E('span',0,'Focus'),o,b);made.near=()=>{o.textContent=s.near?(s.near>=300?'Far away':s.near.toFixed(1)+' m'):(info[1]??0).toFixed(1)+' m';b.setAttribute('aria-checked',!s.near)};return d}
function reel(){const d=E('div','films');films.forEach(([w],i)=>{const b=E('button');b.type='button';const c=E('canvas');c.width=132;c.height=84;b.append(c,E('span',0,w));b.onclick=()=>{s.film=i;apply('film');snd.cue(40,2,0);paint()};d.append(b)});made.film=()=>[...d.children].forEach((b,i)=>b.setAttribute('aria-pressed',i==s.film));return d}
function furnish(){const box=$('pbody');for(const[k,list]of Object.entries(tabs)){const p=E('div');p.dataset.tab=k;let flags=null;for(const x of list){if(Array.isArray(x)&&x[0]=='flag'){if(!flags){flags=E('div','flags');p.append(flags)}flags.append(flag(x));continue}flags=null;p.append(x=='focus'?focus():x=='films'?reel():Array.isArray(x)?pick(x):slider(x))}box.append(p)}
  for(const b of $('ptabs').children)b.onclick=()=>turn(b.dataset.tab)}
function turn(k){tab=k;for(const b of $('ptabs').children)b.setAttribute('aria-selected',b.dataset.tab==k);for(const p of $('pbody').children)p.hidden=p.dataset.tab!=k;$('pbody').scrollTop=0;if(on)app().photo_set('strength',s.strength);if(k=='film')snap=s.film?3:1}
function paint(){for(const f of Object.values(made))f()}
const app=()=>host.app();
function apply(k){const a=app();
  if(k=='film')a.photo_film(new Float32Array(films[s.film][1]));else if(k=='sky')a.photo_sky(s.sky-1);else if(k=='back')moment=true;else if(k=='near')a.photo_set('focus',s.near);else if(k=='sun')a.photo_set('sun',s.sun??-99);
  else if(k=='strength')a.photo_set('strength',s.strength);else if(['ratio','frame'].includes(k)){place();letters()}else if(k=='logo'){letters();dress()}else if(['details','thirds'].includes(k))dress();else if(!['size','type'].includes(k))a.photo_set(k,s[k]);
  if(['lens','stop','shutter','car'].includes(k)&&s.details)dress()}
let moment=false;

// --- the picture on its sheet ---
/// How wide each edge of a frame is, in parts of the picture's short side: top, right, bottom, left.
const edge=[[0,0,0,0],[0,0,0,0],[.045,.045,.045,.045],[.065,.065,.24,.065],[.135,.02,.135,.02],[.15,.15,.21,.15],[.07,.07,.30,.07],[0,0,0,0]];
/// Fit picture and frame into a space. All in the space's own units.
function fit(w,h,r){const p=edge[s.frame],one=r>=1?[r,1]:[1,1/r],W=one[0]+p[1]+p[3],H=one[1]+p[0]+p[2],k=Math.min(w/W,h/H);return{W:W*k,H:H*k,x:p[3]*k,y:p[0]*k,w:one[0]*k,h:one[1]*k}}
const shape=()=>ratios[s.ratio][1]||innerWidth/innerHeight;
export const state=()=>({...s,info,at,shot});
let at=null;
export function box(){return on?at:null}
function space(){if(bare)return[0,0,innerWidth,innerHeight];const tall=innerWidth<=760,m=tall?10:26,r=el.querySelector('#panel').getBoundingClientRect();return tall?[m,m+env(),innerWidth-2*m,r.top-2*m-env()]:[m,m,r.left-2*m,innerHeight-2*m]}
const env=()=>parseFloat(getComputedStyle(el).getPropertyValue('--top'))||0;
function place(){if(!on)return;const[x,y,w,h]=space(),f=fit(Math.max(40,w),Math.max(40,h),shape()),X=x+(w-f.W)/2,Y=y+(h-f.H)/2;at={x:X+f.x,y:Y+f.y,w:f.w,h:f.h};
  Object.assign(cv.style,{left:at.x+'px',top:at.y+'px',width:at.w+'px',height:at.h+'px',right:'auto',bottom:'auto'});Object.assign(mat.style,{left:X+'px',top:Y+'px',width:f.W+'px',height:f.H+'px'});
  const d=Math.min(devicePixelRatio||1,2);mat.width=Math.round(f.W*d);mat.height=Math.round(f.H*d);host.size();dress()}
function dress(){if(!on||!at)return;const c=mat.getContext('2d'),f=fit(mat.width,mat.height,shape());c.clearRect(0,0,mat.width,mat.height);draw(c,f);
  if(s.thirds){c.strokeStyle='rgb(255 245 230/.45)';c.lineWidth=Math.max(1,mat.width/1400);c.beginPath();for(const k of[1/3,2/3]){c.moveTo(f.x+f.w*k,f.y);c.lineTo(f.x+f.w*k,f.y+f.h);c.moveTo(f.x,f.y+f.h*k);c.lineTo(f.x+f.w,f.y+f.h*k)}c.stroke()}}
const D=(px,f='"Afterglow Display"')=>`${px}px ${f}`,T='"Avenir Next Condensed","DIN Condensed","Roboto Condensed","Arial Narrow",sans-serif';
const about=()=>{const i=info,car=names[i[7]]??'',spot=i[8]?'Garage':areas[i[6]];return{car,where:i[8]?spot:`${spot}, ${Math.round(i[4])} km/h${i[5]>8?`, ${Math.round(i[5])}°`:''}`,with:`${Math.round(s.lens)} mm  ${S.stop[2](s.stop)}  ${S.shutter[2](s.shutter)}`}};
/// Everything that lies on top of the picture or round it. Drawn small for the screen and once more in full for the saved file.
function draw(c,f){
  const{W,H,x,y,w,h}=f,m=Math.min(w,h),k=s.frame,a=about(),ink='#2a0f08',cream='#fff5e6',paper=k==6?'#f3e4cd':'#f8f4ec';c.save();c.textBaseline='alphabetic';
  if([2,3,4,5,6].includes(k)){c.fillStyle=k==4?'#0c0708':paper;c.beginPath();c.rect(0,0,W,H);c.rect(x,y,w,h);c.fill('evenodd');
    if(k!=4){c.strokeStyle='rgb(42 15 8/.22)';c.lineWidth=m*.0016;c.strokeRect(x,y,w,h)}}
  const foot=[3,5,6].includes(k),mid=y+h+(H-y-h)/2,fits=(t,px,room)=>{c.font=D(px);return Math.min(px,px*room/c.measureText(t).width)};
  if(k==1){c.strokeStyle='rgb(255 245 230/.92)';c.lineWidth=m*.0035;const d=m*.04;c.strokeRect(x+d,y+d,w-2*d,h-2*d)}
  if(k==7){const b=(h-w/2.39)/2;c.fillStyle='#000';if(b>0){c.fillRect(x,y,w,b);c.fillRect(x,y+h-b,w,b)}else{const g=h*.10;c.fillRect(x,y,w,g);c.fillRect(x,y+h-g,w,g)}}
  if(k==4){ // sprocket holes and edge print
    const e=y,n=Math.max(8,Math.round(W/(e*.62))),p=W/n;c.globalCompositeOperation='destination-out';for(let i=0;i<n;i++)for(const Y of[e*.40,H-e*.40-e*.42]){c.beginPath();c.roundRect((i+.5)*p-e*.15,Y,e*.30,e*.42,e*.06);c.fill()}c.globalCompositeOperation='destination-over';c.fillStyle='#e9dccb';c.fillRect(0,0,W,y);c.fillRect(0,y+h,W,H-y-h);c.globalCompositeOperation='source-over';
    c.fillStyle='#ff9a3d';c.font=D(e*.24);c.textAlign='left';for(let i=0;i<4;i++){c.fillText('Afterglow 400',W*(.03+i*.25),e*.30);c.fillText(`${22+(i>>1)}${i&1?'A':''}`,W*(.06+i*.25),H-e*.13)}}
  if(foot){
    if(k==6){const t=s.logo==4?a.car:'Afterglow',px=fits(t,m*.21,w*(s.details&&w>h?.60:.96)),g=c.createLinearGradient(0,mid-px*.4,0,mid+px*.4);g.addColorStop(0,'#c2371f');g.addColorStop(1,'#ee8a2e');c.font=D(px);c.fillStyle=g;c.textAlign='left';c.fillText(t,x-px*.03,s.details&&w<=h?y+h+m*.165:mid+px*.34);if(s.details){c.fillStyle=ink;const z=m*.034;if(w>h){c.textAlign='right';c.font=D(z*1.25);c.fillText(a.car,x+w,mid-z*.7);c.font=`${z}px ${T}`;c.fillText(a.where,x+w,mid+z*.75);c.fillText(a.with,x+w,mid+z*2.1)}else{c.font=`${z}px ${T}`;c.fillText(`${a.car}, ${a.where}`,x,y+h+m*.225);c.fillText(a.with,x,y+h+m*.27)}}}
    else{const big=k==3?m*.062:m*.046,left=k==3;c.fillStyle=ink;c.textAlign=left?'left':'center';const X=left?x+m*.01:x+w/2,l=[s.logo&&s.logo!=3?(s.logo==4?a.car:'Afterglow'):s.details?a.car:'',s.details?`${a.where}   ${a.with}`:''].filter(Boolean),z=m*.032;if(l.length){const Y=mid+(l.length>1?-z*.15:big*.34);c.font=D(big);c.fillText(l[0],X,Y);if(l[1]){c.font=`${Math.min(z,z*w*.98/(c.font=`${z}px ${T}`,c.measureText(l[1]).width))}px ${T}`;c.fillText(l[1],X,Y+z*1.45)}}}
  }else{
    const g=k==7?Math.max((h-w/2.39)/2,h*.10):0,pad=k==1?m*.075:m*.05,base=y+h-(g?g*.36:pad);c.shadowColor='rgb(20 6 16/.75)';c.shadowBlur=m*.02;c.shadowOffsetY=m*.002;c.fillStyle=cream;
    if(s.logo==1||s.logo==2){const px=g?Math.min(m*.07,g*.52):m*.07;c.font=D(px);c.textAlign=s.logo==1?'right':'center';c.fillText('Afterglow',s.logo==1?x+w-pad:x+w/2,base-(s.logo==2&&s.details&&!g?m*.07:0))}
    if(s.details){const z=m*.028,c2=s.logo==2;if(g){c.textAlign='left';c.font=`${Math.min(z,g*.3)}px ${T}`;c.fillText(`${a.car}, ${a.where}`,x+pad,base)}else{c.textAlign=c2?'center':'left';const X=c2?x+w/2:x+pad;if(!c2){c.font=D(z*1.35);c.fillText(a.car,X,base-z*2.7)}c.font=`${z}px ${T}`;c.fillText(c2?`${a.car}, ${a.where}`:a.where,X,base-z*1.3);c.fillText(a.with,X,base)}}
  }
  c.restore()}
/// The big word that stands behind the car goes to the engine, which knows what is in front of it.
function letters(W){if(s.logo<3||s.frame==6&&s.logo==4){app().photo_letter(0,0,new Uint8Array);return}
  const r=shape(),w=Math.round(Math.min(W||1600,r>=1?W||1600:(W||1600)*r)),h=Math.round(w/r),c=new OffscreenCanvas(w,h),x=c.getContext('2d',{willReadFrequently:true}),t=s.logo==4?about().car:'Afterglow';x.font=D(100);const m=x.measureText(t),box=m.actualBoundingBoxLeft+m.actualBoundingBoxRight,px=Math.min(100*w*.93/box,h*.52),k=px/100,top=h*(s.frame==7?.155:.07);x.font=D(px);
  x.fillStyle='#fff';x.fillText(t,w/2-box*k/2+m.actualBoundingBoxLeft*k,top+m.actualBoundingBoxAscent*k);const d=x.getImageData(0,0,w,h).data,H=(m.actualBoundingBoxAscent+m.actualBoundingBoxDescent)*k,A=[255,247,234],B=[255,186,104];
  for(let j=0,i=0;j<h;j++){const g=clamp(((j-top)/H-.35)/.65,0,1);for(let q=0;q<w;q++,i+=4)for(let n=0;n<3;n++)d[i+n]=A[n]+(B[n]-A[n])*g}app().photo_letter(w,h,new Uint8Array(d.buffer))}

// --- coming and going ---
export function enter(){if(on)return;on=true;busy=false;const keep=s;s=fresh();for(const k of['ratio','frame','logo','details','size','type','film','strength'])s[k]=keep[k];const a=app();a.aim();info=a.photo_info();s.lens=info[0];
  el.hidden=mat.hidden=false;root.classList.add('shoot');bare=false;el.classList.remove('bare');for(const k of['stop','shutter','vignette','grain','glow'])apply(k);apply('film');apply('strength');
  for(const k of['back','az','sun','sky','others','smoke','marks','drops','shutter']){const e=$('pbody').querySelector(`[data-k=${k}]`);if(e)e.hidden=!!info[8]&&k!='others'||k=='back'&&info[2]<.5}
  turn('camera');place();letters();paint();said(matchMedia('(pointer:coarse)').matches?'Arrastra para rodear el camión, pellizca para acercarte y toca para enfocar':'Arrastra para rodear el camión, clic derecho para mirar, rueda para acercarte y clic para enfocar. W A S D y Q E mueven la cámara',7000);snap=s.film?3:1}
export function leave(){if(!on||busy)return;on=false;el.hidden=mat.hidden=true;root.classList.remove('shoot');for(const k of['left','top','width','height','right','bottom'])cv.style[k]='';at=null;held.clear();app().lower();host.size();host.leave()}
function strip(v=!bare){bare=v;el.classList.toggle('bare',v);place()}
let mute;function said(t,ms=2600){$('psay').textContent=t;$('psay').classList.add('on');clearTimeout(mute);mute=setTimeout(()=>$('psay').classList.remove('on'),ms)}

// --- hands on the camera ---
const held=new Map;let gap=0,moved=0,since=0,mode=0;
const spread=()=>{const[a,b]=[...held.values()];return[Math.hypot(a.x-b.x,a.y-b.y),(a.x+b.x)/2,(a.y+b.y)/2]};let two=null;
cv.addEventListener('contextmenu',e=>{if(on)e.preventDefault()});
cv.addEventListener('pointerdown',e=>{if(!on||busy)return;document.activeElement?.blur?.();held.set(e.pointerId,{x:e.clientX,y:e.clientY});try{cv.setPointerCapture(e.pointerId)}catch{}moved=0;since=performance.now();mode=e.button==2?1:e.button==1||e.shiftKey?3:0;two=held.size==2?spread():null;if(held.size>1)moved=99});
cv.addEventListener('pointermove',e=>{const f=held.get(e.pointerId);if(!on||!f)return;const dx=e.clientX-f.x,dy=e.clientY-f.y;f.x=e.clientX;f.y=e.clientY;moved+=Math.abs(dx)+Math.abs(dy);if(moved<4)return;const a=app();
  if(held.size==1){if(mode==3)a.photo_move(3,-dx/at.h,dy/at.h,0);else{const k=mode==1?1.6/Math.max(1,s.lens/28):4.2;const u=k/Math.max(600,at.w)*(mode?-1:1);a.photo_move(mode,dx*u,-dy*u*(mode?1:.75),0)}}
  else if(held.size==2&&two){const n=spread();a.photo_move(4,two[0]/Math.max(1,n[0]),0,0);a.photo_move(3,-(n[1]-two[1])/at.h,(n[2]-two[2])/at.h,0);two=n}});
for(const n of['pointerup','pointercancel'])addEventListener(n,e=>{if(!held.delete(e.pointerId)||!on||busy)return;two=null;if(n=='pointerup'&&moved<5&&performance.now()-since<450&&mode==0){if(bare)return strip(false);const u=(e.clientX-at.x)/at.w,v=(e.clientY-at.y)/at.h;app().photo_ask(u,v);asked=performance.now();const m=$('pmark');m.style.left=e.clientX+'px';m.style.top=e.clientY+'px';m.classList.remove('on');void m.offsetWidth;m.classList.add('on')}});
cv.addEventListener('wheel',e=>{if(on&&!busy){e.preventDefault();app().photo_move(4,Math.exp(clamp(e.deltaY,-60,60)*.0022),0,0)}},{passive:false});
export function key(e){
  if(busy)return;const c=e.code;if(e.target.type=='range'&&c.startsWith('Arrow'))return;
  if(c=='Escape')bare?strip(false):leave();else if(c=='KeyP')leave();else if(c=='KeyH')strip();else if(c=='Enter'&&e.target.tagName!='BUTTON'){e.preventDefault();save()}else if(c=='Space'&&e.target.tagName!='BUTTON'){e.preventDefault();save()}}
const pads=()=>[...navigator.getGamepads?.()||[]].find(Boolean);let was=0;
/// Before every frame: keys that are held, the gamepad, answers from the engine.
export function tick(down,dt){
  if(busy)return;const a=app(),k=(...c)=>c.some(x=>down.has(x))?1:0,range=document.activeElement?.type=='range',fast=k('ShiftLeft','ShiftRight')?3:1,v=2.2*dt*fast*clamp(50/s.lens+.4,.6,1.6);
  let x=k('KeyD')-k('KeyA'),y=k('KeyE')-k('KeyQ'),z=k('KeyW')-k('KeyS'),ox=range?0:k('ArrowRight')-k('ArrowLeft'),oy=range?0:k('ArrowUp')-k('ArrowDown');
  const g=pads();if(g){const d=i=>{const q=g.axes[i]||0;return Math.abs(q)>.12?q:0};x+=d(0);z-=d(1);ox+=d(2);oy-=d(3);y+=(g.buttons[7]?.value||0)-(g.buttons[6]?.value||0);const l=(g.buttons[5]?.pressed?1:0)-(g.buttons[4]?.pressed?1:0);if(l){s.lens=clamp(s.lens*Math.exp(l*dt*1.2),14,200);apply('lens');made.lens()}const b=(g.buttons[0]?.pressed?1:0)|(g.buttons[1]?.pressed?2:0)|(g.buttons[3]?.pressed?4:0);const hit=b&~was;was=b;if(hit&1)return save();if(hit&2)return leave();if(hit&4)strip()}
  if(x||y||z)a.photo_move(2,x*v,y*v*.7,z*v);if(ox||oy)a.photo_move(0,ox*dt*.9,-oy*dt*.6,0);
  if(moment){moment=false;a.photo_back(-s.back);if(s.details){info=a.photo_info();dress()}}
  if(asked){const d=a.photo_told();if(d>0){asked=0;s.near=d;a.photo_set('focus',d);paint()}else if(performance.now()-asked>1500)asked=0}
  if(snap==3){a.photo_set('strength',0);snap=2}}
/// After every frame, while the picture is still there to be read.
export function seen(){
  info=app().photo_info();if(tab=='camera')made.near();
  if(snap==2){thumbs();app().photo_set('strength',s.strength);snap=0}else if(snap==1&&(!s.film||!s.strength)&&info[9]>4){thumbs();snap=0}
  else if(tab=='film'&&!s.film&&info[9]==40)thumbs()}
function thumbs(){const c=new OffscreenCanvas(132,84),x=c.getContext('2d',{willReadFrequently:true}),r=Math.min(cv.width/132,cv.height/84);x.imageSmoothingQuality='high';x.drawImage(cv,(cv.width-132*r)/2,(cv.height-84*r)/2,132*r,84*r,0,0,132,84);
  const px=x.getImageData(0,0,132,84);document.querySelectorAll('.films canvas').forEach((q,i)=>{const d=new ImageData(new Uint8ClampedArray(px.data),132,84);if(i)develop(d.data,films[i][1]);q.getContext('2d').putImageData(d,0,0)})}

// --- the shutter ---
const next=()=>new Promise(r=>{let done=0;const f=()=>{if(!done){done=1;r()}};requestAnimationFrame(f);setTimeout(f,60)});
export async function take(){ // the finished picture, frame and all, as a canvas
  const a=app(),r=shape(),L=s.size,w=Math.round((r>=1?L:L*r)/2)*2,h=Math.round((r>=1?L/r:L)/2)*2;a.photo_shoot(w,h);letters(L);
  while(!a.photo_expose()){$('psave').style.setProperty('--v',a.photo_progress());do await next();while(a.queued()>1)}
  const px=await a.photo_print(),p=edge[s.frame],m=Math.min(w,h),W=Math.round(w+(p[1]+p[3])*m),H=Math.round(h+(p[0]+p[2])*m),c=document.createElement('canvas');c.width=W;c.height=H;const x=c.getContext('2d'),X=Math.round(p[3]*m),Y=Math.round(p[0]*m);
  x.putImageData(new ImageData(new Uint8ClampedArray(px.buffer,px.byteOffset,px.length),w,h),X,Y);draw(x,{W,H,x:X,y:Y,w,h});letters();return c}
export async function save(){
  if(busy||!on)return;busy=true;el.classList.add('busy');$('psave').firstElementChild.textContent='Revelando';snd.cue(40,2,0);
  try{const c=await take(),type='image/'+s.type,blob=await new Promise(r=>c.toBlob(r,type,.96)),i=about(),name=`afterglow-${(i.car||'photo').toLowerCase()}-${new Date().toISOString().slice(0,19).replace(/[-:]/g,'').replace('T','-')}.${s.type=='png'?'png':'jpg'}`;if(!blob)throw Error('The picture was too large for this browser. Try Full HD');
    $('pflash').classList.remove('on');void $('pflash').offsetWidth;$('pflash').classList.add('on');const file=new File([blob],name,{type});shot={name,w:c.width,h:c.height,bytes:blob.size};
    if(matchMedia('(pointer:coarse)').matches&&navigator.canShare?.({files:[file]}))await navigator.share({files:[file]}).catch(()=>{});else host.keep(file);
    said(`Guardada ${name}, ${c.width} × ${c.height}`,5000)}
  catch(e){console.error(e);said(e.message||String(e),6000)}
  busy=false;el.classList.remove('busy');$('psave').firstElementChild.textContent='Guardar foto';if(on){place();host.size()}} // the window may have changed meanwhile
export const last=()=>shot;
export const set=(k,v)=>{s[k]=v;apply(k);paint()};
export function setup(h){host=h;furnish();$('psave').onclick=save;$('pclose').onclick=leave;$('phide').onclick=()=>strip(true);$('preset').onclick=()=>{const k=s;s=fresh();s.lens=k.lens;s.size=k.size;s.type=k.type;for(const n of Object.keys(s))if(!['size','type','lens','ratio','frame','logo','details','thirds'].includes(n))apply(n);place();letters();paint()};
  addEventListener('resize',()=>place());document.fonts?.ready.then(()=>{if(on){letters();dress()}})}

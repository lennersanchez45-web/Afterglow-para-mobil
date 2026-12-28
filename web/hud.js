// The meters: everything drawn over the picture during a run. It only reads numbers from the core (Stage::view) and events,
// so the page and the recorder (tools/hud) show exactly the same thing.
const $=i=>document.getElementById(i),hud=$('hud'),fmt=n=>Math.round(n).toLocaleString('en-US');
const combo=$('combo'),bar=$('bar').firstElementChild,mul=$('mul'),pips=$('pips'),revs=$('revs');let last={},hold=0;
for(let i=0;i<8;i++)pips.append(document.createElement('i'));
for(let i=0;i<22;i++){const e=document.createElement('i');if(i>17)e.className='r';revs.append(e)}
const fresh=(pts=0)=>{last={m:1,pts,streak:-1,rev:-1,gear:0,roll:0};hold=0;feed.replaceChildren();combo.className=''};
// The multiplier runs through the colours of a sunset as it climbs: cream, amber, coral, magenta, then white-hot.
const heat=[[1,[255,245,230],[255,214,150],0],[2.5,[255,240,214],[255,180,92],.35],[5,[255,226,170],[255,122,72],.65],[8,[255,206,150],[255,64,104],.85],[12,[255,226,220],[255,52,170],1],[20,[255,255,255],[255,110,230],1]];
function warm(m){let i=0;while(i<heat.length-2&&m>heat[i+1][0])i++;const a=heat[i],b=heat[i+1],k=Math.min(1,Math.max(0,(m-a[0])/(b[0]-a[0]))),mix=j=>a[j].map((x,n)=>Math.round(x+(b[j][n]-x)*k));return[mix(1),mix(2),a[3]+(b[3]-a[3])*k]}
const again=(e,c)=>{e.classList.remove(c);void e.offsetWidth;e.classList.add(c)},set=(e,t)=>{if(e.textContent!==t)e.textContent=t};
// The gauge is the sun itself, sinking behind its own water.
const sk=$('sky').getContext('2d');let sunAt=-1;
function sunset(l,t){
  if(Math.abs(l-sunAt)<.0015&&t-sunset.t<120)return;sunset.t=t;sunAt=l;const W=336,H=200,hz=146,R=40,x=W/2,y=hz+R*.9-(l**.9)*(hz-46);const c=sk;c.clearRect(0,0,W,H);
  const lo=Math.max(0,1-l/.45),rgb=(a,b)=>a.map((v,i)=>Math.round(v+(b[i]-v)*lo)).join();const top=rgb([255,226,160],[255,96,92]),bot=rgb([255,150,70],[214,30,96]);
  c.save();c.beginPath();c.rect(0,0,W,hz);c.clip();const g=c.createRadialGradient(x,y,R*.7,x,y,R*2.05);g.addColorStop(0,`rgba(${bot},.5)`);g.addColorStop(.45,`rgba(${bot},.16)`);g.addColorStop(1,`rgba(${bot},0)`);c.fillStyle=g;c.fillRect(0,0,W,hz);
  const d=c.createLinearGradient(0,y-R,0,y+R);d.addColorStop(0,`rgb(${top})`);d.addColorStop(1,`rgb(${bot})`);c.fillStyle=d;c.beginPath();c.arc(x,y,R,0,7);c.fill();c.restore();
  c.strokeStyle='rgba(255,245,230,.95)';c.lineWidth=4;c.beginPath();c.moveTo(8,hz);c.lineTo(W-8,hz);c.stroke();
  const over=Math.min(1,Math.max(0,(hz-(y-R))/(2*R)));for(let i=0;i<6;i++){const w=(R*1.5-i*7)*(.25+.75*over)*(1+.13*Math.sin(t*.004+i*1.9));if(w<4)continue;c.fillStyle=`rgba(${bot},${(.95-i*.14)*(.25+.75*over)})`;c.fillRect(x-w+Math.sin(t*.003+i*2.3)*5,hz+9+i*8.5,w*2,4.5-i*.4)}
}
sunset.t=0;
// The slide itself: how far round the car is, the angle that follows this bend, and where it lets go.
const arc=$('arc'),ac=arc.getContext('2d'),SPIN=1.2;let shine=0,nd=0;
function balance(v,dt){
  const x=v[13],aim=v[38],sweet=v[39],spun=v[40]>0,locked=v[41]>0,rate=v[42],on=v[12]>0||spun;shine+=((on?1:0)-shine)*(1-Math.exp(-(on?14:4)*dt));arc.classList.toggle('on',on);
  if(shine<.02)return;const c=ac,W=760,cx=W/2,R=760,cy=170-R,lim=1.35,at=s=>Math.PI/2-Math.max(-lim,Math.min(lim,s))/lim*.42,side=Math.sign(aim)||1,mag=Math.abs(x);
  nd+=(Math.max(-lim,Math.min(lim,x))-nd)*(1-Math.exp(-26*dt));c.clearRect(0,0,W,250);c.lineCap='butt';
  const band=(a,b,w,col)=>{c.strokeStyle=col;c.lineWidth=w;c.beginPath();c.arc(cx,cy,R,Math.min(at(a),at(b)),Math.max(at(a),at(b)));c.stroke()};
  band(-lim,lim,17,'rgba(22,8,20,.5)');for(const s of[-1,1])band(s*.98,s*lim,17,`rgba(255,77,94,${s==side?.9:.4})`);
  const near=1-Math.min(1,Math.max(0,Math.abs(mag-sweet)-.2)/.25);band(side*Math.max(.14,sweet-.2),side*(sweet+.2),17,`rgba(255,200,120,${.4+.5*near})`);
  for(let i=-6;i<=6;i++){const a=at(i*.2),k=i%3?9:16;c.strokeStyle='rgba(255,245,230,.75)';c.lineWidth=2.5;c.beginPath();c.moveTo(cx+Math.cos(a)*(R-14),cy+Math.sin(a)*(R-14));c.lineTo(cx+Math.cos(a)*(R-14-k),cy+Math.sin(a)*(R-14-k));c.stroke()}
  const a=at(nd),bad=Math.max(0,Math.min(1,(mag-sweet-.22)/.35)),ink=`rgb(255,${Math.round(245-168*bad)},${Math.round(230-136*bad)})`;
  c.save();c.translate(cx+Math.cos(a)*R,cy+Math.sin(a)*R);c.rotate(a-Math.PI/2);c.shadowColor='rgba(20,6,16,.8)';c.shadowBlur=10;c.fillStyle=ink;c.beginPath();c.moveTo(-6,-30);c.lineTo(6,-30);c.lineTo(3.5,15);c.lineTo(-3.5,15);c.closePath();c.fill();c.restore();
  // which way to turn, shown only when the slide is getting away
  const go=!spun&&mag>sweet+.16&&rate*side>.05?-side:!spun&&mag<.24&&rate*side<-.1&&v[12]>0?side:0;
  if(go){const p=.6+.4*Math.sin(performance.now()*.022);c.fillStyle=go==-side?`rgba(255,${Math.round(180-100*bad)},92,${p})`:`rgba(255,245,230,${p*.8})`;for(let i=0;i<3;i++){const X=cx+go*(78+i*27),Y=218;c.beginPath();c.moveTo(X-go*9,Y-17);c.lineTo(X+go*3,Y-17);c.lineTo(X+go*16,Y);c.lineTo(X+go*3,Y+17);c.lineTo(X-go*9,Y+17);c.lineTo(X+go*4,Y);c.closePath();c.fill()}}
  c.font='62px "Afterglow Display"';c.textAlign='center';c.textBaseline='middle';c.shadowColor='rgba(20,6,16,.8)';c.shadowBlur=12;c.fillStyle=ink;const n=String(Math.min(180,Math.round(mag*57.3)));c.fillText(n,cx,220);const w=c.measureText(n).width/2;c.strokeStyle=ink;c.lineWidth=4;c.beginPath();c.arc(cx+w+13,201,7,0,7);c.stroke();c.shadowBlur=0;
}
function meters(v,dt){
  const[,score,stake,m,left,links,streak,light,kmh,gear,rpm]=v,t=performance.now(),sliding=v[12]>0&&left>.98;
  const live=stake>1&&links+m>1;
  if(t>hold){combo.className=live?'on'+(sliding?' sliding':left<.4?' late':''):'';
    if(live){const w='×'+m.toFixed(m<10&&m%1>.01?(m*10%1>.01?2:1):0);
      if(mul.dataset.w!=w){mul.dataset.w=w;mul.firstElementChild.textContent=w;const[c1,c2,g]=warm(m);combo.style.setProperty('--c1',`rgb(${c1})`);combo.style.setProperty('--c2',`rgb(${c2})`);combo.style.setProperty('--g',g);mul.classList.remove('up','tick');if(Math.floor(m)>Math.floor(last.m))again(mul,'up');else if(m>last.m)again(mul,'tick')}
      set($('stake'),fmt(stake));set($('links'),sliding?'':'Enlaza otro derrape')}}
  {const n=v[43],b=v[44]>.1,k=b?'burn has':n>=1?'full has':n>.03?'has':'';if(last.nos!=k){$('nos').className=k;$('tnitro').className=k.replace(' has','');last.nos=k}$('tank').firstElementChild.style.transform='scaleX('+n.toFixed(3)+')'}
  balance(v,dt);bar.style.transform='scaleX('+left.toFixed(3)+')';last.m=m;
  last.pts+=(score-last.pts)*(1-Math.exp(-9*dt));set($('pts'),fmt(Math.abs(score-last.pts)<3?score:last.pts));
  set($('sub'),(v[14]/1000).toFixed(1)+' km');
  if(streak!=last.streak){[...pips.children].forEach((e,i)=>{e.classList.toggle('on',i>=8-streak);e.classList.toggle('new',streak>last.streak&&i==Math.max(0,8-streak))});last.streak=streak;setTimeout(()=>pips.querySelector('.new')?.classList.remove('new'),220)}
  sunset(light,t);hud.classList.toggle('dusk',light<.26);set($('kmh'),String(Math.round(kmh)));
  const n=Math.round(Math.min(1,rpm)*22);if(n!=last.rev){for(let i=0;i<22;i++)revs.children[i].classList.toggle('on',i<n);last.rev=n}
  if(gear!=last.gear){$('gear').textContent=gear;again($('gear'),'shift');last.gear=gear}
  // the road ahead: called about two seconds early, and only when it asks for something new
  const b=$('bend'),k=v[45]||0,n_=Math.abs(k)>.030?3:Math.abs(k)>.018?2:Math.abs(k)>.0095?1:0;if(n_){b.dataset.n=n_;b.className=(k>0?'r':'l')+' on'}else b.classList.remove('on');
  const j=(v[37]||0)*5,jx=(j*(Math.random()-.5)).toFixed(1),jy=(j*(Math.random()-.5)).toFixed(1);if(j>.05||last.j){for(const i of['sun','score','dash'])$(i).style.transform=j>.05?`translate(${jx}px,${jy}px)`:'';last.j=j>.05}
}
const feed=$('feed');function say(t,big){const d=document.createElement('div');if(big)d.className='big';d.textContent=t;feed.prepend(d);while(feed.children.length>2)([...feed.children].slice(1).reverse().find(x=>x.className!='big')||feed.lastChild).remove();setTimeout(()=>d.remove(),big?2600:1300)}
function fly(txt){const a=$('stake').getBoundingClientRect(),b=$('pts').getBoundingClientRect(),d=document.createElement('div');d.className='fly';d.textContent=txt;document.body.append(d);const x=a.left,y=a.top,X=b.right-d.offsetWidth*.8,Y=b.top;
  d.animate([{transform:`translate(${x}px,${y}px) scale(1.25)`},{transform:`translate(${x}px,${y-14}px) scale(1.25)`,offset:.3},{transform:`translate(${X}px,${Y}px) scale(.8)`,opacity:.9}],{duration:620,easing:'cubic-bezier(.5,0,.3,1)'}).onfinish=()=>{d.remove();again($('pts'),'pop')}}
// How much of all this is shown: 0 everything, 1 chain, angle and speed, 2 nothing.
const show=n=>{hud.classList.toggle('few',n==1);hud.classList.toggle('none',n==2)};
const areas=['Costa','Paso de montaña','Ciudad','Puente'],front=['Despejando','Llega la niebla','Lluvia','Tormenta'];
const on={4:()=>say('Punto de paso'),5:()=>say('Horquilla'),6:()=>say('Casi choque'),13:a=>say(areas[a],1),15:a=>say(a>1?a+' esquinas limpias':'Esquina limpia'),18:()=>say('Amago'),19:()=>say('Rival delante',1),20:a=>say(a?'Rival superado':'Rival escapado',1),21:a=>say('Tándem '+a+' s'),31:()=>say('Gran control'),32:a=>say(a?'Pasaste justo':'Pasaste'),33:a=>say(front[a],1),38:a=>a&&say('Hora dorada ×1.5',1),36:()=>say('Derrape perdido',1),37:()=>say('¡Nitro lleno!',1),
  11:a=>{if(mul.dataset.w=='')return;combo.className='on lost';set($('links'),'mitad conservada');set($('stake'),'+'+fmt(a));hold=performance.now()+900;last.m=1},
  12:(a,m)=>{if(m<1.5)return;combo.className='on won';set($('stake'),'');set($('links'),'');fly('+'+fmt(a));hold=performance.now()+420;last.m=1}};
export{show,meters,fresh,say,on,fmt};

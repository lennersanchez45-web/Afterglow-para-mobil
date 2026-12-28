// Page shell: input, meters and menus. Everything about the game itself lives in the Rust core.
import init,{App} from './pkg/afterglow_web.js';
import*as snd from './sound.js';
import{unzip}from './unzip.js';
import{show,meters,fresh,say,on,fmt}from './hud.js';
import*as room from './garage.js';
import*as photo from './photo.js';
import*as reel from './replay.js';
// The build stamps its code files with a version, so nobody ever plays a mix of old and new; models are asked for anew and only sent if they changed.
const V=new URL(import.meta.url).search;
const $=i=>document.getElementById(i),q=new URLSearchParams(location.search),t0=performance.now(),cv=$('c'),hud=$('hud'),menu=$('menu');
const bench=q.has('stage')||q.has('prof');
const names=['world','nature','cars','cars_l','towers_l','nature_l','props','props_l','city','tunnel','skyline','garage','driver'];
const get=async f=>new Uint8Array(await(await unzip('assets/'+f,{cache:'no-cache'})).arrayBuffer());
// --- input: keyboard, touch, gamepad ---
const touch=matchMedia('(pointer:coarse)').matches;let asked=0;const down=new Set,tch={steer:0,arrow:0,sv:0,drift:false,id:null,x:0,nitro:false,gas:false,brake:false,gv:0,bv:0,lt:0};
const own=['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Space'];
addEventListener('keydown',e=>{const mod=e.metaKey||e.ctrlKey;if(e.code=='KeyM'&&!e.repeat&&!e.metaKey&&!e.ctrlKey){snd.vol.mute^=1;snd.level();heard();if(playing)say(snd.vol.mute?'Sound off':'Sound on')}if(e.code=='KeyH'&&!e.repeat&&!mod&&playing&&!photo.open()){gfx.h=(gfx.h+1)%3;try{localStorage.afterglowGfx=JSON.stringify(gfx)}catch{}options()}if(own.includes(e.code)&&e.target.tagName!='BUTTON'&&!(photo.open()&&e.target.type=='range'))e.preventDefault();if(e.repeat||mod)return;down.add(e.code);if(photo.open()){photo.key(e);return}if(e.code=='KeyP'){shoot();return}if(reel.open()){reel.key(e);return}if(e.code=='KeyC'&&playing){view();return}if(e.code=='KeyR'&&!playing&&!room.open()&&!$('again').hidden){reel.enter();return}if(room.open()){room.key(e);return}if((e.code=='Space'||e.code=='Enter')&&!menu.classList.contains('off')&&ready&&performance.now()-shown>700){e.preventDefault();drive()}});
addEventListener('keyup',e=>down.delete(e.code));addEventListener('blur',()=>down.clear());
// Touch pad: a round wheel bottom-left for steering (drag from its centre), and three round buttons bottom-right —
// handbrake (drift), nitro and throttle — so a driver on a phone can see exactly what each thumb is doing.
const steerBtn=(id,v)=>{const b=$(id);const on=e=>{e.preventDefault();b.setPointerCapture(e.pointerId);b.classList.add('on');tch.arrow=v};const off=()=>{b.classList.remove('on');if(tch.arrow===v)tch.arrow=0};b.addEventListener('pointerdown',on);b.addEventListener('pointerup',off);b.addEventListener('pointercancel',off);b.addEventListener('lostpointercapture',off)};
steerBtn('tleft',-1);steerBtn('tright',1);
// Free camera: drag anywhere on the upper screen to look around the vehicle, double-tap to centre it again.
let camA=0,camY=0,camId=null,camX=0,camY0=0,lastTap=0;
cv.addEventListener('pointerdown',e=>{if(!playing)return;const now=performance.now();if(now-lastTap<320){camA=0;camY=0;app?.free_cam(0,0)}lastTap=now;camId=e.pointerId;camX=e.clientX;camY0=e.clientY});
cv.addEventListener('pointermove',e=>{if(e.pointerId!==camId||!playing)return;camA=Math.max(-3.14,Math.min(3.14,camA+(e.clientX-camX)*0.008));camY=Math.max(-0.6,Math.min(4.5,camY+(e.clientY-camY0)*0.02));camX=e.clientX;camY0=e.clientY;app?.free_cam(camA,camY)});
const camUp=e=>{if(e.pointerId===camId)camId=null};cv.addEventListener('pointerup',camUp);cv.addEventListener('pointercancel',camUp);
const hold=(btn,on,off)=>{btn.addEventListener('pointerdown',e=>{e.preventDefault();btn.setPointerCapture(e.pointerId);btn.classList.add('on');on()});const up=()=>{btn.classList.remove('on');off()};btn.addEventListener('pointerup',up);btn.addEventListener('pointercancel',up);btn.addEventListener('lostpointercapture',up)};
hold($('tbrake'),()=>tch.brake=true,()=>tch.brake=false);
hold($('tdrift'),()=>tch.drift=true,()=>tch.drift=false);
hold($('tnitro'),()=>tch.nitro=true,()=>tch.nitro=false);
hold($('tgas'),()=>tch.gas=true,()=>tch.gas=false);
function input(){ // steer -1..1, brake kick, brake 0..1, throttle 0..1
  if(q.has('bot')){const[s,d,b,g]=app.bot();return[s,!!d,b,g,!!app.bot()[4]]}
  const k=(...c)=>c.some(x=>down.has(x));let s=(k('ArrowRight','KeyD')?1:0)-(k('ArrowLeft','KeyA')?1:0)||tch.sv,d=k('Space')||tch.drift,n=k('ShiftLeft','ShiftRight')||tch.nitro,b=k('ArrowDown','KeyS')||tch.brake?1:0,gas=k('ArrowUp','KeyW')||tch.gas?1:0;
  for(const g of navigator.getGamepads?.()||[])if(g){const x=g.axes[0]||0;if(Math.abs(x)>.08)s=Math.sign(x)*((Math.abs(x)-.08)/.92)**1.3;d||=g.buttons[0]?.pressed||g.buttons[5]?.pressed;n||=g.buttons[1]?.pressed||g.buttons[2]?.pressed;gas=Math.max(gas,g.buttons[7]?.value||0);b=Math.max(b,g.buttons[6]?.value||0);break}
  const now=performance.now(),dt=Math.min(.05,(now-(tch.lt||now))/1000);tch.lt=now;tch.sv=Math.max(-1,Math.min(1,tch.sv+((tch.arrow?tch.arrow*3.2:-tch.sv*4.5)*dt)));tch.gv=Math.max(0,Math.min(1,tch.gv+(gas?dt*1.6:-dt*2.2)));tch.bv=Math.max(0,Math.min(1,tch.bv+(b?dt*2.4:-dt*3.2)));if(tch.bv>.05)tch.gv=0;if(tch.gv>.1)asked=now;return[s,d,tch.bv,tch.gv,n];
}
// --- run ---
let app,ready=false,playing=false,shown=0;
const store={get:()=>{try{return localStorage.afterglow||''}catch{return''}},set:s=>{try{localStorage.afterglow=s}catch{}}};
let after=false;let tune=false;const play=()=>{tune=true;snd.begin(Math.random()*2**32,app.view()[15])};
// --- cameras --- four seats to drive from, a replay cut from the run, and photo mode, which opens over any of them
const seats=['Chase view','Low view','High view','Bonnet view'],keepGfx=()=>{try{localStorage.afterglowGfx=JSON.stringify(gfx)}catch{}};
function view(){gfx.v=(gfx.v+1)%4;app.seat(gfx.v);keepGfx();options();say(seats[gfx.v])}
function shoot(){if(app&&ready&&!busy&&!photo.open()&&!veiled())photo.enter()}
const veiled=()=>$('veil').classList.contains('on');
photo.setup({app:()=>app,size:refit,leave(){down.clear();asked=performance.now();(playing?cv:reel.open()?$('rphoto'):room.open()?$('gphoto'):$('go')).focus()},
  keep(f){const a=document.createElement('a');a.href=URL.createObjectURL(f);a.download=f.name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000)}});
reel.setup({app:()=>app,photo:shoot,enter(){app.orbit(-1);menu.classList.add('off')},leave(){app.orbit(turn);menu.classList.remove('off');shown=performance.now();$('again').focus()}});
for(const i of['snap','gphoto','tphoto'])$(i).onclick=shoot;$('tview').onclick=view;
let pads=0;function buttons(){let b=0;for(const g of navigator.getGamepads?.()||[])if(g){b=(g.buttons[3]?.pressed?1:0)|(g.buttons[8]?.pressed?2:0);break}const hit=b&~pads;pads=b;if(hit&1)view();if(hit&2)shoot()}
function drive(){asked=performance.now();app.start(0,0);play();app.orbit(-1);playing=true;fresh();menu.classList.add('off');hud.hidden=false;$('go').blur();cv.focus()}
// The garage: a stage of its own that the road gives way to and comes back from.
room.setup({app:()=>app,save:()=>store.set(app.save()),drive,
  enter(){if(!tune)play();menu.classList.add('off')},
  leave(){app.start(3,0);app.orbit(turn);menu.classList.remove('off');shown=performance.now();$('go').focus()}});
function over(){
  playing=false;after=true;turn=2.6;const r=JSON.parse(app.finish());$('again').hidden=!r.takes;store.set(app.save());hud.hidden=true;menu.classList.remove('off');shown=performance.now();
  menu.querySelector('h1').textContent=fmt(r.score);$('lead').textContent=r.best?'Your best run yet':r.end;$('why').textContent=r.best&&r.why?r.end+'. '+r.why:r.why;
  $('res').innerHTML=[[fmt(r.chain),'best chain'],['×'+(+r.mult).toFixed(1),'top multiplier'],[fmt(r.drift)+' m','sideways'],[(r.distance/1000).toFixed(1)+' km','driven']].map(([a,b])=>`<div><b>${a}</b>${b}</div>`).join('');
  $('res').hidden=false;$('go').textContent='Drive again';$('go').focus();
}
let turn=2.6,prev=0,ft=[],cpu=[],n=0;window.R={};
// Every late frame of a run, and what the machine was doing: [seconds, ms since the last one, cpu ms, gpu ms, sharpness, drifting, km/h, area]
const dips=window.DIPS=[];
// --- graphics --- the picture is rebuilt at the screen's own sharpness; what varies is how much of it is drawn fresh each frame
const gfx={q:2,s:0,f:0,h:0,v:0,...(()=>{try{return JSON.parse(localStorage.afterglowGfx||'{}')}catch{return{}}})()};
if(q.has('q')&&+q.get('q')>=0)gfx.q=+q.get('q');if(q.has('s'))gfx.s=+q.get('s');
const budget=[.85e6,2.6e6,6.3e6,9.2e6],start=[.52,.67,.59,.67];
// A phone's device-pixel ratio can run to 3-4; at the same quality budget that just asks the GPU to fill far more pixels
// for a screen held at arm's length, where the extra sharpness barely shows. Capping it lower on touch keeps every
// quality level (gfx.q is untouched) but gives Auto a smaller, cheaper canvas to hit 60 fps with.
const dprCap=touch?(gfx.q==0?1.5:2):3;
function size(){
  const p=photo.box(),W=Math.max(1,p?.w||innerWidth),H=Math.max(1,p?.h||innerHeight),most=q.has('w')?+q.get('w')*+(q.get('h')||1080):budget[gfx.q],full=Math.min(devicePixelRatio||1,dprCap)*trim,k=q.has('w')?Math.sqrt(most/(W*H)):Math.min(full,trim*Math.sqrt(most/(W*H)));
  return[Math.max(2,Math.round(W*k)),Math.max(2,Math.round(H*k))]}
function refit(){if(!app||photo.shooting())return;const[w,h]=size();if(w!=cv.width||h!=cv.height){cv.width=w;cv.height=h;app.resize(w,h,app.scale())}}
let packs,scans,busy=false,trim=1,late=0;
// Auto keeps 60 above everything: once the drawn share is at its floor, the output gives way too.
// On touch, a phone's chip throttles faster under sustained load, so the test fires after fewer late frames.
const easeAfter=touch?1:2;
function ease(){if(gfx.s||bench||q.has('w')||!app)return;const x=ft.slice(-60).sort((a,b)=>a-b);if(x.length<60)return;late=x[30]>18.5&&app.scale()<.47&&app.load()>13&&!app.held()?late+1:0;if(late>easeAfter&&trim>.55){late=0;trim*=.82;const[w,h]=size();cv.width=w;cv.height=h;app.resize(w,h,.59)}}
async function build(){
  busy=true;const keep=app?app.save():store.get();if(app){const a=app;app=null;window.app=null;await new Promise(r=>setTimeout(r,60));a.free()}
  [cv.width,cv.height]=size();app=await App.create(cv,packs,scans,gfx.q,gfx.s||-start[gfx.q],keep);window.app=app;app.seat(gfx.v);$('again').hidden=true;if(q.has('car'))app.look_at(+q.get('car'));busy=false}
function options(){for(const n of['q','s','f','h','v'])for(const e of $('opts').elements[n])e.checked=+e.value==gfx[n];$('fps').hidden=!gfx.f;show(gfx.h)}
function told(){if(!$('opts').hidden&&app)$('res2').textContent=`Output ${cv.width} × ${cv.height}, drawing ${Math.round(app.scale()*100)}% of it each frame${gfx.s==1?'. Full eases off for a moment when a scene is too heavy for 60 fps':''}`}
$('gfx').onclick=()=>{const o=$('opts');o.hidden=!o.hidden;$('gfx').setAttribute('aria-expanded',!o.hidden);told()};
function heard(){for(const e of document.querySelectorAll('[data-vol]')){e.value=snd.vol[e.dataset.vol]*100;e.style.setProperty('--at',e.value+'%')}$('mute').checked=!snd.vol.mute}
$('opts').oninput=e=>{const k=e.target.dataset?.vol;if(k){snd.vol[k]=e.target.value/100;snd.vol.mute=0}else if(e.target.id=='mute')snd.vol.mute=+!e.target.checked;else return;snd.level();heard()};
for(const b of document.querySelectorAll('#menu button'))b.addEventListener('pointerenter',()=>snd.cue(40,2,0));
$('opts').onchange=async e=>{if(!e.target.name)return;gfx[e.target.name]=+e.target.value;try{localStorage.afterglowGfx=JSON.stringify(gfx)}catch{}options();if(e.target.name=='v')app?.seat(gfx.v);if(['f','h','v'].includes(e.target.name)||busy||!app)return;$('res2').textContent='Applying';$('go').disabled=$('cars').disabled=true;try{const g={...gfx};await build();while(gfx.q!=g.q||gfx.s!=g.s){Object.assign(g,gfx);await build()}}catch(x){$('res2').textContent=x.message||String(x);console.error(x)}$('go').disabled=$('cars').disabled=false;told()};
// Frames are shown at an even beat, but some browsers tell the time in whole milliseconds. The game moves on by the beat itself, and what that
// leaves over against the real clock is made up for bit by bit, so nothing on screen trembles.
let beat=16.667,owed=0;
function even(gap){if(!(gap<250)){owed=0;return gap}if(n%30==0&&ft.length>40){const x=ft.slice(-40).sort((a,b)=>a-b).slice(10,30);beat=x.reduce((a,b)=>a+b,0)/x.length}
  const k=Math.max(1,Math.round(gap/beat)),d=k*beat;if(Math.abs(gap-d)>3){owed=0;return gap}owed+=gap-d;const fix=owed*.06;owed-=fix;return d+fix}
function frame(t){
  requestAnimationFrame(frame);if(t-prev<12||photo.shooting())return;if(!app){prev=0;return}if(app.queued()>2&&t-prev<100||!playing&&!bench&&!room.open()&&!reel.open()&&!document.hasFocus()&&t-prev<95)return; // a menu nobody is using must not keep the graphics chip busy
  const dt=prev?Math.min(even(t-prev)/1000,.1):0;if(prev)ft.push(t-prev);prev=t;const a=performance.now();
  if(playing&&!photo.open())buttons();const pic=photo.open(),film=reel.open();if(pic)photo.tick(down,dt);else if(room.open())room.tick(down);else if(!playing&&!bench&&!film)app.orbit(turn+=dt*.10);const[s,d,b,gas,n2]=playing&&!pic||q.has('bot')&&bench?input():[0,false,0,0,false];app.watch(document.hasFocus());app.frame(dt||.016,s,d,+b,+gas,!!n2);if(pic&&photo.open())photo.seen();else if(film&&!pic)reel.tick();const v=app.view(),e=app.events();snd.tell(app.sound(pic?0:playing||bench||film?1:after?2:0),playing||bench||film?e:0);
  if(playing&&!pic){meters(v,dt);if(v[0]==1&&!touch&&t-asked>1600&&v[8]<105){asked=t;say('Hold Up to drive',1)}for(let i=0;i<e.length;i+=3)on[e[i]]?.(e[i+1],e[i+2]);if(v[0]==3)over()}
  cpu.push(performance.now()-a);const gap=ft[ft.length-1];if(playing&&!pic&&gap>21&&dips.push([+(t/1000).toFixed(2),+gap.toFixed(1),+cpu[cpu.length-1].toFixed(1),+v[30].toFixed(1),+app.scale().toFixed(2),v[12],Math.round(v[8]),v[15]])>400)dips.shift();
  if(n%30==0){if(gfx.f){const x=ft.slice(-30),a=x.reduce((p,c)=>p+c,0)/Math.max(1,x.length);$('fps').textContent=`${Math.round(1000/a)} fps  ${Math.round(app.scale()*100)}%`}told()}
  if(++n%60==0){if(document.hasFocus())ease();const m=(x,p)=>{const s=[...x].sort((a,b)=>a-b);return s[Math.floor(s.length*p)]?.toFixed(1)};window.R={frame:[m(ft,.5),m(ft,.95),m(ft,.999)],cpu:[m(cpu,.5),m(cpu,.95),m(cpu,.999)],gpu:v[30].toFixed(1),scale:app.scale().toFixed(2),n};if(bench){$('stats').hidden=false;$('stats').textContent=JSON.stringify(window.R)+'\n'+app.stats()}ft=ft.slice(-300);cpu=cpu.slice(-300)}
}
try{
  if(!navigator.gpu)throw Error('This browser has no WebGPU. A current Chrome, Edge or Safari will run the game.');
  options();heard();[packs,scans]=await Promise.all([Promise.all(names.map(n=>get(n+'.agp'))),get('tex.agt'),init({module_or_path:unzip('pkg/afterglow_web_bg.wasm',{},V)})]);
  await build();
  if(q.has('prof'))app.profile();
  if(bench){menu.hidden=true;menu.style.display='none';if(q.has('stage'))app.start(1,+q.get('stage'))}
  else{ready=true;$('go').disabled=$('cars').disabled=$('snap').disabled=false;$('lead').textContent='Slide to keep the sun up. Link the next drift before the bar burns out and the multiplier climbs.';$('keys').textContent=matchMedia('(pointer:coarse)').matches?'Drag on the left to steer. Tap the right side to kick the brake and start a slide, then catch it with the wheel. Hold for the handbrake. Drifting fills the nitro, press its meter to burn it':'Up drives, Down brakes, Left and Right steer. Tap Space in a bend to kick the tail out, then hold the slide with short taps against it. Lift off Up to tuck it back in. Hold Space to lock the rear wheels. Drifting fills the nitro, Shift burns it. C changes the view, P stops time for a photo, M turns the sound off';$('go').focus()}
  $('go').onclick=drive;$('cars').onclick=room.enter;if(q.has('garage'))room.enter();$('again').onclick=reel.enter;let rs;new ResizeObserver(()=>{clearTimeout(rs);rs=setTimeout(refit,90)}).observe(cv);
  console.log('ready in',Math.round(performance.now()-t0),'ms');requestAnimationFrame(frame);
}catch(e){$('lead').textContent=e.message||String(e);console.error(e)}

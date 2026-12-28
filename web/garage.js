// The garage screen: names, figures and paints beside the car; drag turns it, the wheel or two fingers bring it closer.
import*as snd from './sound.js';
const $=i=>document.getElementById(i),el=$('garage'),veil=$('veil'),cv=$('c');
let host,data,on=false,moving=false;
export const open=()=>on;
const later=ms=>new Promise(r=>setTimeout(r,ms));
/// Darken, change the scene behind it, and lift the veil once the new light has settled.
async function cut(f){if(moving)return;moving=true;veil.classList.add('on');await later(240);f();await later(260);veil.classList.remove('on');moving=false}
export const enter=()=>cut(()=>{host.enter();host.app().enter();on=true;el.hidden=false;fill();fingers.clear()});
const leave=()=>cut(()=>{shut();host.leave()});
const go=()=>cut(()=>{shut();host.drive()});
function shut(){on=false;el.hidden=true;host.app().rev(0);host.save()}
const srgb=x=>Math.round(255*(x<=.0031308?12.92*x:1.055*x**(1/2.4)-.055));
/// Paint as it looks from the side: flakes light up towards one end, plain colour stays plain.
function swatch(p){const c=k=>`rgb(${p.rgb.map(x=>srgb(Math.min(1,x*k+(k>1?.02:0)))).join(' ')})`;return`linear-gradient(115deg,${c(1+1.6*p.flake)},${c(1)} 45%,${c(1-.45*p.flake)})`}
function fill(){
  data=JSON.parse(host.app().cars());const c=data.cars[data.car],set=(i,t)=>$(i).textContent=t;
  set('gname',c.name);set('geng',c.engine);set('gblurb',c.blurb);
  if(!$('row6').children.length)data.cars.forEach((x,i)=>{const b=document.createElement('button');b.type='button';b.textContent=x.name;b.onclick=()=>pick(i);$('row6').append(b)});
  [...$('row6').children].forEach((b,i)=>b.setAttribute('aria-pressed',i==data.car));
  if(!$('gbars').children.length)$('gbars').innerHTML=['Potencia','Agarre','Agilidad','Perdón'].map(x=>`<span>${x}</span><i></i>`).join('');
  $('gbars').querySelectorAll('i').forEach((b,i)=>b.style.setProperty('--v',c.stats[i]));
  $('gpaints').replaceChildren(...c.paints.map((p,i)=>{const b=document.createElement('button');b.type='button';b.title=p.name;b.setAttribute('aria-label',p.name);b.setAttribute('aria-pressed',i==c.paint);b.style.setProperty('--p',swatch(p));b.onclick=()=>coat(i);return b}));
  set('gpaint',c.paints[c.paint].name);
}
function pick(i){if(i<0||i>=data.cars.length||i==data.car)return;host.app().show(i);snd.cue(40,2,0);fill()}
function coat(i){host.app().paint(i);snd.cue(40,2,0);const at=document.activeElement?.parentElement==$('gpaints');fill();if(at)$('gpaints').children[i].focus()}
let held=false;
export function key(e){
  if(e.code=='ArrowRight'||e.code=='KeyD')pick(data.car+1);else if(e.code=='ArrowLeft'||e.code=='KeyA')pick(data.car-1);
  else if(e.code=='Escape')leave();else if(e.code=='Enter'&&e.target.tagName!='BUTTON'){e.preventDefault();go()}
}
export function tick(down){host.app().rev(held||down.has('ArrowUp')||down.has('KeyW')||down.has('Space')&&document.activeElement?.tagName!='BUTTON'?1:0)}
const fingers=new Map;let gap=0;
const apart=()=>{const[a,b]=[...fingers.values()];return Math.hypot(a.x-b.x,a.y-b.y)};
cv.addEventListener('pointerdown',e=>{if(!on)return;document.activeElement?.blur?.();fingers.set(e.pointerId,{x:e.clientX,y:e.clientY});try{cv.setPointerCapture(e.pointerId)}catch{}if(fingers.size==2)gap=apart()});
cv.addEventListener('pointermove',e=>{const f=fingers.get(e.pointerId);if(!on||!f)return;const dx=e.clientX-f.x,dy=e.clientY-f.y;f.x=e.clientX;f.y=e.clientY;
  if(fingers.size==1){const k=4.2/Math.max(500,Math.min(innerWidth,innerHeight*1.6));host.app().drag(dx*k,dy*k*.6)}else if(fingers.size==2){const g=apart();if(gap)host.app().zoom(gap/g);gap=g}});
for(const n of['pointerup','pointercancel'])addEventListener(n,e=>{fingers.delete(e.pointerId);held=false});
cv.addEventListener('wheel',e=>{if(on){e.preventDefault();host.app().zoom(Math.exp(Math.max(-60,Math.min(60,e.deltaY))*.0022))}},{passive:false});
export function setup(h){host=h;$('gdrive').onclick=go;$('gback').onclick=leave;$('grev').addEventListener('pointerdown',()=>held=true);
  $('grev').addEventListener('keydown',e=>{if(e.code=='Space'||e.code=='Enter')held=true});$('grev').addEventListener('keyup',()=>held=false);
  el.addEventListener('pointerover',e=>{if(e.target.tagName=='BUTTON'&&e.pointerType=='mouse')snd.cue(40,2,0)})}

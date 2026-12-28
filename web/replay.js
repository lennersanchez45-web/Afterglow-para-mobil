// The replay screen: the best drifts of the last run once more, through film cameras the engine chooses. One bar per drift, like chapters.
import{fmt}from './hud.js';
const $=i=>document.getElementById(i),el=$('replay'),shade=$('shade');
let host,on=false,at=-1,n=0;
export const open=()=>on;
export function enter(){if(on||!host.app().replay(0))return;on=true;at=-1;el.hidden=false;shade.style.opacity=1;host.enter()}
export function leave(){if(!on)return;on=false;el.hidden=true;shade.style.opacity=0;host.app().stop();host.leave()}
export function go(k){if(k<0)k=0;if(k>=n)return leave();shade.style.opacity=1;host.app().replay(k)}
export function key(e){if(e.code=='Escape'||e.code=='KeyR')leave();else if(e.code=='ArrowRight'||e.code=='Space'){e.preventDefault();go(at+1)}else if(e.code=='ArrowLeft')go(at-1)}
/// After every frame of the replay: words, bars and the dark between the takes.
export function tick(){
  const r=host.app().reel();if(!r.length)return;const[k,count,done,dark,through,,points,mult,deg,kmh,best]=r;
  if(done)return go(k+1);
  if(k!=at){at=k;if(n!=count){n=count;$('rbars').replaceChildren(...Array.from({length:n},(_,i)=>{const b=document.createElement('button');b.type='button';b.setAttribute('aria-label',`Derrape ${i+1}`);b.append(document.createElement('i'));b.onclick=()=>{b.blur();go(i)};return b}))}
    [...$('rbars').children].forEach((b,i)=>{b.classList.toggle('past',i<k);b.classList.toggle('now',i==k)});
    $('rname').textContent=best?'Mejor derrape de la vuelta':`Derrape ${k+1} de ${n}`;$('rmult').textContent='×'+mult.toFixed(1);$('rsub').textContent=`${fmt(points)} puntos, ${Math.round(deg)}° a ${Math.round(kmh)} km/h`}
  $('rbars').children[k].style.setProperty('--v',through);shade.style.opacity=dark;
}
export function setup(h){host=h;$('rback').onclick=leave;$('rphoto').onclick=()=>host.photo()}

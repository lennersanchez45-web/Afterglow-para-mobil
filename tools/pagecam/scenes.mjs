// scenes.mjs garage|photo|replay OUT_DIR [every] [scale]   films the real page, one frame at a time on a clock of its own: the page's own loop runs, only
// the time it is told is ours, so the film is even however slow the taking is. Needs the game on http://localhost:8123.
import {open} from './hc.mjs';import {mkdir} from 'node:fs/promises';
const[what,dir,every='1',scale='2.4']=process.argv.slice(2);await mkdir(dir,{recursive:true});
const beat=240/174/4*60,bar=beat*4,o=process.env;
const url={garage:`?q=3&s=.999&car=${o.CAR||4}`,photo:`?bot&q=3&s=.999&stage=${o.STAGE||2}&car=${o.CAR||3}`,replay:`?bot&q=3&s=.999&stage=${o.STAGE||0}&car=${o.CAR||0}`}[what];
const g=await open('http://localhost:8123/'+url,[1600,900,+scale]);await g.tell('Emulation.setFocusEmulationEnabled',{enabled:true});
await g.run(`window.T=0;window.FR=null;window.requestAnimationFrame=f=>{window.FR=f;return 1};for(let i=0;i<100&&!FR;i++)await new Promise(r=>setTimeout(r,20));T=performance.now();
for(const e of document.querySelectorAll('#fps,#stats'))e.style.display='none';
window.step=async()=>{T+=1000/60;await calm();const f=FR;f(T);for(const a of document.getAnimations()){a.pause();a.t0=(a.t0??0)+1000/60;const end=a.effect?.getComputedTiming().endTime;if(a.t0>=end)a.finish();else a.currentTime=a.t0}await hop();await calm()};
window.key=(c,up)=>dispatchEvent(new KeyboardEvent(up?'keyup':'keydown',{code:c,key:c,bubbles:true}));window.press=c=>{key(c);key(c,1)};window.ease=x=>x<0?0:x>1?1:x*x*(3-2*x);
window.room=await import('./garage.js');window.reel=await import('./replay.js');window.tab=k=>document.querySelector('#ptabs [data-tab='+k+']').click();
// how fast something moves that shall start and end softly between two frames
window.dice=n=>{let x=n*2654435761>>>0;Math.random=()=>{x^=x<<13;x>>>=0;x^=x>>>17;x^=x<<5;x>>>=0;return x/4294967296}};window.soft=(n,a,b)=>n<a||n>=b?0:Math.sin((n-a)/(b-a)*Math.PI);`);
if(what!='garage')await g.run(`dice(${o.DICE||1});app.start(1,${o.STAGE||0})`);
let N=0,cue=[],each='';
if(what=='garage'){
  await g.run(`room.enter();await new Promise(r=>setTimeout(r,1200));for(let i=0;i<150;i++)await step();app.drag(-.35,.02);for(let i=0;i<60;i++)await step()`);N=Math.ceil(bar*4)+4;
  const p=i=>`document.querySelectorAll('#gpaints button')[${i}].click()`;
  cue=[[bar,p(1)],[bar+beat,p(2)],[bar+beat*2,p(3)],[bar+beat*3,p(5)],[bar*2,`press('ArrowRight')`],[bar*3,p(2)],[bar*3+beat*2,p(4)]];
  each=`app.drag(.0032,0)`;
}else if(what=='photo'){
  const r=await g.run(`return await go(${o.FROM||9},${o.DEG||24})`);console.log('at',JSON.stringify(r));
  await g.run(`T+=100;for(let i=0;i<3;i++)await step()`);N=Math.ceil(bar*4)+4;
  const sun=[+(o.SUNUP||16),+(o.SUNLOW||2.5)],f=[1,3,4,6,8,10,1];
  cue=[[0,`P.enter()`],[1,`B('camera','${o.ANGLE||'Front'}');P.set('stop',9);P.set('shutter',250);P.set('sun',${sun[0]})`],[bar*1.3-5,`tab('scene')`],[bar*2.1,`P.set('car',0)`],[bar*2.1+beat*1.1,`P.set('car',1)`],[bar*2.5-5,`tab('film')`],...f.map((x,i)=>[bar*2.5+beat*i/2,`P.set('film',${x})`]),
   [bar*3.4-4,`tab('frame')`],[bar*3.4,`P.set('frame',4)`],[bar*3.55,`P.set('frame',2)`],[bar*3.7,`P.set('frame',6)`]];
  each=`const v=soft(n,8,${bar*1.2});if(v)app.photo_move(0,.0062*v,-.0008*v,0);if(n>${bar*.8}&&n<${bar*1.25})P.set('stop',9*Math.pow(1.4/9,ease((n-${bar*.8})/${bar*.42})));if(n>${bar*1.35}&&n<${bar*2.08})P.set('sun',${sun[0]}+(${sun[1]-sun[0]})*ease((n-${bar*1.35})/${bar*.7}))`;
}else{
  const r=await g.run(`let k=0;for(;k<${(+o.FROM||26)*60};k++){const b=app.bot();app.frame(1/60,b[0],!!b[1],b[2],b[3],!!b[4]);if(k%3==0){await hop();await calm()}}const v=app.view();return[v[0],Math.round(v[8])]`);console.log('at',JSON.stringify(r));
  await g.run(`T+=100;app.finish();reel.enter();for(let i=0;i<4;i++)await step();reel.go(${o.TAKE||0});for(let i=0;i<${o.SKIP||0};i++)await step()`);N=+(o.N||Math.ceil(bar*3)+4);
}
await g.run(`window.C=${JSON.stringify(cue)};window.act=async n=>{while(C.length&&C[0][0]<=n){await (0,eval)('(async()=>{'+C.shift()[1]+'})()')}${each};await step()}`);
const t=Date.now();for(let n=0,k=0;n<N;n++){await g.run(`await act(${n})`);if(n%+every==0)await g.pic(`${dir}/${String(k++).padStart(4,'0')}.jpg`,97)}
console.log(what,N,'frames',Math.round((Date.now()-t)/1000)+' s');await g.close();process.exit(0);

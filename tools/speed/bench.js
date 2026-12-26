// Runs inside the real page. ?plan=garage,coast,city&secs=8&tag=safari plus the game's own parameters (q, s). Reports each part to serve.py.
(()=>{const q=new URLSearchParams(location.search),plan=q.get('plan').split(','),secs=+q.get('secs')||8,tag=q.get('tag')||'';
const calls={};let counting=false;
// How often the engine crosses into the browser's graphics layer: every crossing costs time, most of all in Safari.
if(q.has('count')&&window.GPUQueue)for(const c of ['GPUQueue','GPUDevice','GPURenderPassEncoder','GPUComputePassEncoder','GPUCommandEncoder','GPUTexture'])for(const k of Object.getOwnPropertyNames(window[c].prototype)){const d=Object.getOwnPropertyDescriptor(window[c].prototype,k);if(typeof d.value!='function'||k=='constructor')continue;const f=d.value;window[c].prototype[k]=function(...a){if(counting){const n=c.slice(3)+'.'+k;calls[n]=(calls[n]||0)+1;if(k=='writeBuffer')calls.bytes=(calls.bytes||0)+(a[4]??a[2].byteLength)}return f.apply(this,a)}}
const errs=[];addEventListener('error',e=>errs.push(String(e.message)));const ce=console.error;console.error=(...a)=>{errs.push(a.map(String).join(' ').slice(0,300));ce(...a)};
const wait=ms=>new Promise(r=>setTimeout(r,ms)),raf=()=>new Promise(r=>requestAnimationFrame(r));
const post=o=>fetch('/r',{method:'POST',body:JSON.stringify({tag,...o})});
const pc=(x,p)=>{const s=[...x].sort((a,b)=>a-b);return +(s[Math.min(s.length-1,Math.floor(s.length*p))]??0).toFixed(1)};
async function time(name){const app=window.app,proto=Object.getPrototypeOf(app);const dt=[],cpu=[],gpu=[],sc=[],raw=[];let last=0;
  const own=proto.frame;let made=0;app.frame=function(...a){const t=performance.now();own.apply(this,a);cpu.push(performance.now()-t);const v=performance.now();if(last)dt.push(v-last);last=v;gpu.push(app.view()[30]);sc.push(app.scale());made++};
  for(const k in calls)delete calls[k];counting=true;const t0=performance.now();let p=0;while(performance.now()-t0<secs*1000){const t=await raf();if(p)raw.push(t-p);p=t}counting=false;delete app.frame;
  const c=document.getElementById('c'),n=made,per={};for(const k in calls)per[k]=+(calls[k]/n).toFixed(1);
  await post({name,win:[innerWidth,innerHeight,devicePixelRatio],canvas:[c.width,c.height],fps:+(n/secs).toFixed(1),frame:[.5,.9,.99].map(p=>pc(dt,p)),raf:[.5,.9,.99].map(p=>pc(raw,p)),rlate:+(raw.filter(x=>x>20).length/raw.length*100).toFixed(1),cpu:[.5,.9,.99].map(p=>pc(cpu,p)),gpu:[.5,.9].map(p=>pc(gpu,p)),late:+(dt.filter(x=>x>20).length/dt.length*100).toFixed(1),scale:[Math.min(...sc),+(sc.reduce((a,b)=>a+b,0)/sc.length).toFixed(2)].map(x=>+x.toFixed(2)),steps:[...new Set(sc.map(x=>x.toFixed(2)))].map(k=>{const i=sc.map((x,j)=>x.toFixed(2)==k&&j>0?j:-1).filter(j=>j>=0);return[+k,i.length,pc(i.map(j=>gpu[j]),.5),pc(i.map(j=>gpu[j]),.95),i.filter(j=>dt[j-1]>20).length]}),trace:q.has('trace')?[gpu.slice(-90),dt.slice(-90).map(x=>+x.toFixed(0)),raw.slice(-90)]:undefined,dips:(window.DIPS||[]).splice(0).sort((a,b)=>b[1]-a[1]).slice(0,10),focus:document.hasFocus(),stats:q.has('gt')?app.stats():undefined,calls:q.has('count')?per:undefined,errs:errs.splice(0,5)})}
addEventListener('load',async()=>{const go=document.getElementById('go');while(go.disabled)await wait(100);await wait(1500);
  await post({name:'open',ua:navigator.userAgent.slice(-60),win:[innerWidth,innerHeight,devicePixelRatio],feat:[...(await navigator.gpu.requestAdapter()).features].join(' ')});
  if(q.has('gt'))window.app.profile();
  for(const n of plan){try{
    if(n=='blank'){const x=[];let p=0,t0=performance.now();while(performance.now()-t0<2000){const t=await raf();if(p)x.push(t-p);p=t}await post({name:n,raf:[pc(x,.5),pc(x,.9)]});continue}
    if(n=='run'){await wait(4000);const ts=performance.now();document.getElementById('go').click();const ms=Math.round(performance.now()-ts),g=[];let p0=0;for(let i=0;i<120;i++){const t=await raf();if(p0)g.push(t-p0);p0=t}await post({name:'run start',script_ms:ms,worst_gaps:g.sort((a,b)=>b-a).slice(0,5).map(x=>Math.round(x))});await time(n);continue}
    if(n=='menu'){await time(n);continue}
    if(n=='garage'){document.getElementById('cars').click();await wait(4000);await time(n);document.getElementById('gback')?.click();await wait(1500);continue}
    const ts=performance.now();document.getElementById('go').click();const ms=Math.round(performance.now()-ts),g=[];let p0=0;for(let i=0;i<90;i++){const t=await raf();if(p0)g.push(t-p0);p0=t}await post({name:n+' start',script_ms:ms,worst_gaps:g.sort((a,b)=>b-a).slice(0,5).map(x=>Math.round(x))});const st={coast:0,pass:1,city:2,bridge:3}[n];window.app.start(1,st);await wait(5000);await time(n);location.hash;
  }catch(e){await post({name:n,failed:String(e)})}}
  await post({name:'done'});location.replace('/done')});
})();

// a private, windowless Chrome with the game in it
import {spawn} from 'node:child_process';
import {writeFile,mkdtemp,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';import {join} from 'node:path';
const chrome='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
process.on('exit',()=>{for(const p of kids)try{p.kill()}catch{}});for(const s of['SIGALRM','SIGTERM','SIGINT'])process.on(s,()=>process.exit(1));const kids=[];
export async function open(url,[w,h,d]=[1512,860,1]){
  const tmp=await mkdtemp(join(tmpdir(),'afterglow-ph-'));
  const p=spawn(chrome,['--headless=new','--remote-debugging-port=0','--no-first-run','--no-default-browser-check','--mute-audio','--hide-scrollbars','--enable-gpu','--use-angle=metal','--force-color-profile=srgb',`--user-data-dir=${tmp}`,'about:blank'],{stdio:['ignore','ignore','pipe']});
  kids.push(p);const base=await new Promise((ok,no)=>{let s='';p.stderr.on('data',x=>{s+=x;const m=s.match(/ws:\/\/([^/]+)\//);if(m)ok(m[1])});p.on('exit',()=>no(Error('Chrome stopped: '+s.slice(-400))))});
  const tab=(await(await fetch(`http://${base}/json/list`)).json()).find(t=>t.type=='page'),ws=new WebSocket(tab.webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);
  let n=0;const wait=new Map;ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id){const[a,b]=wait.get(m.id);wait.delete(m.id);m.error?b(Error(m.error.message)):a(m.result)}else if(m.method=='Runtime.exceptionThrown')console.log('page error:',m.params.exceptionDetails.exception?.description)};
  const tell=(method,params={})=>new Promise((a,b)=>{wait.set(++n,[a,b]);ws.send(JSON.stringify({id:n,method,params}))});
  const run=async s=>{const r=await tell('Runtime.evaluate',{expression:`(async()=>{${s}})()`,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value};
  await tell('Runtime.enable');await tell('Page.enable');await tell('Emulation.setDeviceMetricsOverride',{width:w,height:h,deviceScaleFactor:d,mobile:false});await tell('Page.navigate',{url});
  for(let i=0;!await run('return !!window.app').catch(()=>false);i++){if(i>250){p.kill();throw Error('The game did not start: '+await run('return document.getElementById("lead")?.textContent+" "+String(window.app)'))}await new Promise(r=>setTimeout(r,100))}
  await run(HELP);
  const pic=async(name,q)=>{const s=await tell('Page.captureScreenshot',q?{format:'jpeg',quality:q}:{format:'png',optimizeForSpeed:true});await writeFile(name,Buffer.from(s.data,'base64'))};
  const close=async()=>{p.removeAllListeners('exit');const g=new Promise(r=>p.on('exit',r));p.kill();await g;await rm(tmp,{recursive:true,force:true,maxRetries:5,retryDelay:200})};
  return{run,tell,pic,close}}
const HELP=`
window.P=await import('./photo.js');window.B=(t,x)=>[...document.querySelectorAll('#pbody [data-tab='+t+'] button')].find(b=>b.textContent==x).click();
window.hop=()=>new Promise(r=>{const c=new MessageChannel;c.port1.onmessage=()=>r();c.port2.postMessage(0)});
window.calm=async()=>{while(app.queued()>1)await new Promise(r=>setTimeout(r,1))};
window.go=async(sec,deg,most=60)=>{let T=0;while(T<most){const b=app.bot();app.frame(1/60,b[0],!!b[1],b[2],b[3],!!b[4]);T+=1/60;await hop();await calm();const v=app.view();if(T>sec&&Math.abs(v[13])*57.3>deg)break}const v=app.view();return[+T.toFixed(1),v[0],Math.round(v[13]*57.3),Math.round(v[8]),v[15]]};
window.put=async(name,c)=>{const b=await new Promise(r=>c.toBlob(r,'image/jpeg',.95));await fetch('http://localhost:8124/'+name,{method:'POST',body:b});return b.size};
window.still=async n=>{for(let i=0;i<n;i++){P.tick(new Set,1/60);app.frame(1/60,0,false,0,0,false);P.seen();await hop();await calm()}};
window.snap=async(name,o,post)=>{for(const k in o)if(k!='angle')P.set(k,o[k]);await still(3);if(o.angle)B('camera',o.angle);if(post)post();await still(30);const c=await P.take();return[name,c.width,c.height,await put(name+'.jpg',c)]};`;

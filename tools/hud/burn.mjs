// burn.mjs <picture.mp4|png> <log.json> <out>: draws the game's own HUD over a recording. A private, windowless Chrome replays the real
// meters from the recorder's log on a clock of its own; several share the work, each taking its own stretch of the film.
import {spawn,execFileSync} from 'node:child_process';
import {createServer} from 'node:http';
import {readFile,mkdtemp,rm,writeFile} from 'node:fs/promises';
import {existsSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,dirname,extname,normalize} from 'node:path';
import {fileURLToPath} from 'node:url';
const[,,src,note,out]=process.argv,root=join(dirname(fileURLToPath(import.meta.url)),'..','..'),still=extname(src)=='.png';
const chrome=[process.env.CHROME,'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','/Applications/Chromium.app/Contents/MacOS/Chromium','/usr/bin/google-chrome','/usr/bin/chromium'].find(p=>p&&existsSync(p));
if(!chrome)throw Error('No Chrome found; set CHROME to its program file');
const[W,H]=execFileSync('ffprobe',['-v','error','-select_streams','v','-show_entries','stream=width,height','-of','csv=p=0',src]).toString().trim().split(',').map(Number);
const kind={'.html':'text/html','.js':'text/javascript','.css':'text/css','.ttf':'font/ttf'};
const web=createServer(async(q,r)=>{const p=q.url.split('?')[0];try{const f=p=='/log'?note:p=='/replay'?join(root,'tools/hud/replay.html'):p.startsWith('/web/')?join(root,normalize(p)):null;const b=await readFile(f);r.writeHead(200,{'content-type':p=='/replay'?'text/html':kind[extname(p)]||'application/json'});r.end(b)}catch{r.writeHead(404);r.end()}});
await new Promise(r=>web.listen(0,'127.0.0.1',r));
const tmp=await mkdtemp(join(tmpdir(),'afterglow-hud-')),url=`http://127.0.0.1:${web.address().port}/replay`,procs=[];
// one browser, driven over its debugging socket
async function open(k){
  const p=spawn(chrome,['--headless=new','--remote-debugging-port=0','--no-first-run','--no-default-browser-check','--disable-extensions','--disable-sync','--hide-scrollbars','--mute-audio','--force-color-profile=srgb',`--user-data-dir=${join(tmp,'p'+k)}`,'about:blank'],{stdio:['ignore','ignore','pipe']});procs.push(p);
  const base=await new Promise((ok,no)=>{let s='';p.stderr.on('data',d=>{s+=d;const m=s.match(/ws:\/\/([^/]+)\//);if(m)ok(m[1])});p.on('exit',()=>no(Error('Chrome stopped: '+s.slice(-400))))});
  const tab=(await(await fetch(`http://${base}/json/list`)).json()).find(t=>t.type=='page'),ws=new WebSocket(tab.webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);
  let n=0;const wait=new Map;ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id){const[a,b]=wait.get(m.id);wait.delete(m.id);m.error?b(Error(m.error.message)):a(m.result)}};
  const tell=(method,params={})=>new Promise((a,b)=>{wait.set(++n,[a,b]);ws.send(JSON.stringify({id:n,method,params}))});
  const run=async s=>{const r=await tell('Runtime.evaluate',{expression:s,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value};
  // laid out as on a 1080-line window, drawn at the film's own sharpness
  await tell('Emulation.setDeviceMetricsOverride',{width:Math.round(W*1080/H),height:1080,deviceScaleFactor:H/1080,mobile:false});await tell('Emulation.setDefaultBackgroundColorOverride',{color:{r:0,g:0,b:0,a:0}});
  await tell('Page.enable');await tell('Page.navigate',{url});for(let i=0;!await run('window.ready===true').catch(()=>false);i++){if(i>200)throw Error('The HUD page did not start');await new Promise(r=>setTimeout(r,50))}
  return{tell,run,ws}}
const shot=(k,to)=>k.run(`go(${to})`).then(()=>k.tell('Page.captureScreenshot',{format:'png',optimizeForSpeed:true}));
let ok=false;
try{
  const first=await open(0),total=await first.run('count'),warm=await first.run('warm'),n=still?1:total-warm,from=total-n,hands=still?1:Math.min(+process.env.HANDS||5,Math.ceil(n/60)),t0=Date.now();
  const crew=[first,...await Promise.all(Array.from({length:hands-1},(_,i)=>open(i+1)))];
  await Promise.all(crew.map(async(k,i)=>{for(let f=Math.floor(n*i/hands);f<Math.floor(n*(i+1)/hands);f++){const s=await shot(k,from+f);await writeFile(join(tmp,String(f).padStart(6,'0')+'.png'),Buffer.from(s.data,'base64'))}}));
  console.log(`meters: ${n} frames in ${((Date.now()-t0)/1000).toFixed(0)} s`);
  const pics=still?['-i',join(tmp,'000000.png')]:['-framerate','60','-i',join(tmp,'%06d.png')],rate=execFileSync('ffprobe',['-v','error','-select_streams','v','-show_entries','stream=bit_rate','-of','csv=p=0',src]).toString().trim();
  const tail=still?['-frames:v','1']:['-map','[v]','-map','0:a?','-c:a','copy','-c:v','h264_videotoolbox','-b:v',rate,'-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1','-color_range','tv','-movflags','+faststart'];
  const mix=still?'[0][1]overlay=format=gbrp':'[1]scale=out_color_matrix=bt709:out_range=tv,format=yuva420p[h];[0][h]overlay=format=yuv420:eof_action=pass[v]';
  execFileSync('ffmpeg',['-nostdin','-v','error','-y','-i',src,...pics,'-filter_complex',mix,...tail,out],{stdio:'inherit'});ok=true;
}finally{for(const p of procs){p.removeAllListeners('exit');const gone=new Promise(r=>p.on('exit',r));p.kill();await gone}web.close();web.closeAllConnections();if(!process.env.KEEP)await rm(tmp,{recursive:true,force:true,maxRetries:5,retryDelay:200});else console.log(tmp)}
process.exit(ok?0:1);

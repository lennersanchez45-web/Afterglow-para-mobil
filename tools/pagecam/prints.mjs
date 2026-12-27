// prints.mjs PREFIX STAGE CAR SECONDS DEGREES '[{"angle":"Rear","film":2,...}, ...]'   finished photos from Photo Mode, sent to recv.py (port 8124)
import {open} from './hc.mjs';
const[pre,stage,car,sec,deg,list]=process.argv.slice(2),g=await open(`http://localhost:8123/?bot&q=3&s=.999&stage=${stage}&car=${car}`,[960,540,1]);await g.run('window.requestAnimationFrame=()=>1;await new Promise(r=>setTimeout(r,60))');
console.log(pre,JSON.stringify(await g.run(`return await go(${sec},${deg})`)));await g.run(`P.enter();await still(6)`);let i=0;
for(const o of JSON.parse(list))console.log(JSON.stringify(await g.run(`const o=${JSON.stringify(o)};P.set('film',0);P.set('frame',0);P.set('logo',0);P.set('ratio',1);P.set('type','jpeg');return await snap('${pre}${i++}',o)`)));
await g.close();process.exit(0);

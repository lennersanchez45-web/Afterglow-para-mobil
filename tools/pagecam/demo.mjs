import {open} from './hc.mjs';
const N=+(process.argv[2]||354),step=+(process.argv[3]||1),t=Date.now(),g=await open('http://localhost:8123/?bot&stage=2&car=5&s=1',[1600,900,1.6]);
console.log(JSON.stringify(await g.run(`return await go(9,24)`)));
await g.run(`P.enter();await still(8);window.T=(k)=>document.querySelector('#ptabs [data-tab='+k+']').click();window.ez=x=>x<0?0:x>1?1:x*x*(3-2*x);
for(const e of document.querySelectorAll('body *'))if(!e.children.length&&/Stats \\{|"cpu"/.test(e.textContent)||e.id=='fps')e.style.display='none';
const Q=[[.7,()=>{B('camera','Front');P.set('stop',11);P.set('shutter',60)}],[2.9,()=>T('scene')],[3.3,()=>P.set('car',0)],[4.4,()=>P.set('car',1)],[4.8,()=>T('camera')],[6.2,()=>T('film')],[6.6,()=>P.set('film',2)],[7,()=>P.set('film',4)],[7.4,()=>P.set('film',6)],[7.8,()=>P.set('film',9)],[8.2,()=>P.set('film',11)],[8.6,()=>P.set('film',2)],[9,()=>T('frame')],[9.3,()=>P.set('frame',3)],[9.8,()=>P.set('frame',4)],[10.2,()=>{P.set('frame',0);P.set('ratio',1);P.set('logo',4)}],[11.2,()=>P.key({code:'KeyH',target:document.body,preventDefault(){}})]];
let now=0,from=null;window.beat=async()=>{const a=now;now+=1/30;for(const[w,f]of Q)if(w>=a&&w<now)f();
 if(now>1.1&&now<2.9){const v=Math.sin((now-1.1)/1.8*Math.PI);app.photo_move(0,.0045*v,-.0009*v,0)}
 if(now>10.2&&now<11.1){const v=Math.sin((now-10.2)/.9*Math.PI);app.photo_move(4,1+.012*v,0,0);app.photo_move(3,0,.007*v,0)}
 if(now>5&&now<6.1)P.set('stop',11*Math.pow(1.4/11,ez((now-5)/1)));
 for(let i=0;i<2;i++){P.tick(new Set,1/60);app.frame(1/60,0,false,0,0,false);P.seen();await hop();await calm()}return now}`);
for(let i=0,k=0;i<N;i++){await g.run('return await beat()');if(i%step==0)await g.pic(`demo/${String(k++).padStart(4,'0')}.jpg`,96)}
console.log('demo',Date.now()-t);await g.close();process.exit(0);

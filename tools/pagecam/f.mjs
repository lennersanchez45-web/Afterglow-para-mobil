import {open} from './hc.mjs';
const set={coast:['stage=0&car=2',18,28,[['a0',{sky:1,sun:6,film:1,ratio:2,frame:7,logo:0,details:0,stop:2.8,shutter:60,angle:'Rear'}],['a1',{ratio:1,frame:0,logo:3,angle:'Front'}],['a2',{angle:'Front'}],['a3',{ratio:6,frame:3,logo:0,angle:'Rear'}]]],
bridge:['stage=3&car=3',18,28,[['b0',{ratio:1,frame:0,logo:4,film:1,stop:2,shutter:60,angle:'Side'}],['b1',{angle:'Side'}],['b2',{ratio:7,logo:0,frame:1,film:9,strength:1,angle:'Front'}],['b3',{angle:'Front'}]]],
pass:['stage=1&car=4',15,28,[['c0',{sky:1,sun:7,film:1,ratio:1,frame:0,logo:3,stop:2,shutter:60,angle:'Front'}],['c1',{angle:'Front'}],['c2',{ratio:3,frame:4,logo:0,film:5,strength:.8,angle:'Rear'}],['c3',{angle:'Rear'}]]],
city:['stage=2&car=0',9,20,[['d0',{ratio:2,frame:0,logo:2,details:0,film:2,strength:.7,car:0,stop:4,shutter:60}],['d1',{car:1,ratio:7,logo:0,frame:0,film:11,strength:1,stop:2,angle:'Front'}],['d2',{angle:'Front'}],['d3',{ratio:1,film:2,strength:.7,logo:4,angle:'Rear'}]]]};
const[u,sec,deg,list]=set[process.argv[2]],t=Date.now(),g=await open('http://localhost:8123/?bot&'+u);
console.log(process.argv[2],JSON.stringify(await g.run(`const r=await go(${sec},${deg});P.enter();P.set('size',3840);return r`)));
const from=+(process.argv[3]||0);for(let i=0;i<from;i++){const{angle,...q}=list[i][1];await g.run('for(const[k,v]of Object.entries('+JSON.stringify(q)+'))P.set(k,v)')}
for(const[n,o]of list.slice(from))console.log(JSON.stringify(await g.run(`return await snap('${n}',${JSON.stringify(o)})`)),Date.now()-t);
await g.close();process.exit(0);

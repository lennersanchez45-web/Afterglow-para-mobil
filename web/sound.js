// The page's side of the sound: starts it on the first press (browsers allow nothing sooner), passes on what the game does, keeps the volumes.
const V=new URL(import.meta.url).search,file=fetch('pkg/afterglow_audio.wasm'+V).then(r=>{if(!r.ok)throw Error('Missing sound');return r.arrayBuffer()});file.catch(()=>{});
export const vol={music:.8,fx:.8,mute:0,...(()=>{try{return JSON.parse(localStorage.afterglowSound||'{}')}catch{return{}}})()};
let ctx,node,starting,wait=[];
const send=(m,t)=>{if(node)node.port.postMessage(m,t);else if(m.b||m.v)wait.push(m)};
export const level=()=>{send({v:[vol.music,vol.fx,vol.mute?0:1]});try{localStorage.afterglowSound=JSON.stringify(vol)}catch{}};
export function wake(){
  if(ctx){if(ctx.state!='running'&&!document.hidden)ctx.resume();return starting}
  return starting=(async()=>{try{ctx=new AudioContext({latencyHint:'interactive'});ctx.resume();const wasm=await file;await ctx.audioWorklet.addModule('worklet.js'+V);
    const n=new AudioWorkletNode(ctx,'afterglow',{numberOfInputs:0,outputChannelCount:[2],processorOptions:{wasm}});n.onprocessorerror=e=>console.error('sound stopped',e);n.connect(ctx.destination);node=n;level();for(const m of wait.splice(0))send(m)}catch(e){console.warn('No sound:',e.message)}})()}
export const begin=(seed,area)=>{wait=wait.filter(m=>!m.b);send({b:[seed>>>0,area]})};
export const tell=(s,e)=>{if(node){const m={s};if(e?.length)m.e=e;send(m)}};
export const cue=(...e)=>send({e});
export const probe=()=>({ctx,node});
for(const t of['pointerdown','keydown','touchend'])addEventListener(t,wake,{capture:true,passive:true});
document.addEventListener('visibilitychange',()=>{if(ctx)document.hidden?ctx.suspend():ctx.resume()});

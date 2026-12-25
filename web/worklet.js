// Runs on the browser's own audio thread, so a slow frame in the game can never make the sound stutter.
class Afterglow extends AudioWorkletProcessor{
  constructor(o){super();const x=new WebAssembly.Instance(new WebAssembly.Module(o.processorOptions.wasm),{}).exports;this.x=x;x.init(sampleRate);this.in=x.inbox();this.out=x.outbox();
    this.port.onmessage=({data:m})=>{if(m.v)x.volume(...m.v);if(m.b)x.begin(...m.b);if(m.s){new Float32Array(x.memory.buffer,this.in,m.s.length).set(m.s);x.state()}if(m.e)for(let i=0;i<m.e.length;i+=3)x.event(m.e[i],m.e[i+1],m.e[i+2])}}
  process(_,[o]){const n=o[0].length,x=this.x;for(let at=0;at<n;at+=128){const k=Math.min(128,n-at);x.render(k);const b=x.memory.buffer;o[0].set(new Float32Array(b,this.out,k),at);(o[1]||o[0]).set(new Float32Array(b,this.out+512,k),at)}return true}
}
registerProcessor('afterglow',Afterglow);

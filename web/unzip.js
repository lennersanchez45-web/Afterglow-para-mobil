// Every big file travels zipped by us (tools: squeeze), so its size on the way does not depend on what the host does. Unzipped while it arrives.
export async function unzip(f,how,v=''){
  const r=await fetch(f+'.z'+v,how);if(!r.ok)throw Error('Missing '+f);
  return new Response(r.body.pipeThrough(new DecompressionStream('gzip')),{headers:{'Content-Type':f.endsWith('.wasm')?'application/wasm':'application/octet-stream'}});
}

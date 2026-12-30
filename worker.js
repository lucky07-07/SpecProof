// No network other than fixed, same-origin model and WebAssembly assets.
'use strict';
const root=new URL('./',self.location.href).href;
async function read(path,compressed=false){
  const r=await fetch(root+path,{credentials:'omit'});
  if(!r.ok)throw Error('Missing asset: '+path);
  return compressed ? new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).text() : r.text();
}
let runtime, schemas;
const loaded=new Set();
function report(id,stage){postMessage({id,stage})}
async function init(){
  importScripts(root+'pyodide.js');
  const [py,source,fields,rank]=await Promise.all([loadPyodide({indexURL:root}),read('engine.py'),read('fields.json'),read('rank.bin',true)]);
  schemas=JSON.parse(fields);
  py.runPython(source);
  py.globals.get('setup')(fields,rank);
  return py;
}
self.onmessage=async({data:{id,input}})=>{
  try{
    if(!runtime){report(id,'Loading Python and the trained ranker…');runtime=init()}
    const py=await runtime;
    const index=Object.keys(schemas).indexOf(input.category);
    if(index<0)throw Error('Category');
    if(!loaded.has(index)){
      report(id,'Loading the category model…');
      py.globals.get('add_model')(index,await read('tagger-'+index+'.bin',true));
      loaded.add(index);
    }
    report(id,'Checking the listing against the draft…');
    const start=performance.now();
    const result=JSON.parse(py.globals.get('run')(JSON.stringify(input)));
    postMessage({id,result,ms:performance.now()-start});
  }catch(err){
    postMessage({id,error:true,kind:String(err).includes('Invalid control')?'control':runtime&&loaded.size?'check':'load'});
  }
};

import {createInterface} from 'node:readline';
import {AgentWorkflowRunner,createOmega,defineWorkflow,tool,inputStep,outputStep,toolStep} from '@future-agi/omega-core';
const input=createInterface({input:process.stdin,terminal:false});
const lines=input[Symbol.asyncIterator]();
async function read(){
  const line=await lines.next();
  if(line.done)throw Error("Lost tool supervisor");
  return JSON.parse(line.value);
}
const send=data=>process.stdout.write(JSON.stringify(data)+'\n');
async function request(data){
  send(data);
  const reply=await read();
  if(!reply.ok)throw Error("Tool rejected");
  return reply.value;
}
try{
  const {job,checkpoint}=await read();
  if(!/^[a-f0-9]{24}$/.test(job)||checkpoint&&checkpoint.state.input.job!==job)throw Error("Invalid job");
  const ops={
    extract:'Extract typed and learned source candidates.',
    review:'Challenge each proposed property against the source context.',
    repair:'Investigate alternatives using independent sequence extraction and attribution checks.',
    stage:'Write evidence-backed values to the private staging catalog once per source revision.',
    verify:'Reopen staged records, verify every quote and evaluate the final output.'
  };
  const tools=Object.entries(ops).map(([name,description])=>tool({
    name,description,inputSchema:{job:'string'},execute:async(args)=>{
      if(args.job!==job)throw Error("Unexpected job");
      return request({kind:'tool',name});
    }
  }));
  const {workflow}=defineWorkflow({name:'SpecProof catalog audit',steps:[
    inputStep(),...tools.map((t,i)=>toolStep(Object.keys(ops)[i],t,{arguments:{job:'{{input.job}}'}})),
    outputStep('final',{inputFrom:'nodes.verify.content'})
  ]});
  const runner=new AgentWorkflowRunner({runtime:createOmega({tools}).runtime,journal:false,onEvent:async ev=>{
    if(ev.kind==='workflow.checkpointed'&&ev.checkpoint.phase==='after_superstep'&&ev.checkpoint.nextNodeIds.length)
      await request({kind:'checkpoint',checkpoint:ev.checkpoint,run:ev.workflowRunId});
  }});
  const req={input:{job}};
  const result=checkpoint?await runner.resume(workflow,req,{checkpoint}):await runner.run(workflow,req);
  send({kind:'done',run:result.id,status:result.status});
}catch(e){console.error(e.message);process.exitCode=1;}
finally{input.close();}

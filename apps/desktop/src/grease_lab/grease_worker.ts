import api from './study_core.mjs';
import type {PairHandle,PairResult,PairSpec} from './study_core.mjs';
export type Request = {id:number;op:'prepare';spec:PairSpec}|{id:number;op:'step';seconds:number;maxSteps?:number}|{id:number;op:'result'}|{id:number;op:'reset'};
export type Reply = {id:number;ok:true;result:PairResult|null}|{id:number;ok:false;error:string};
const port=self as unknown as {addEventListener(type:'message',fn:(e:MessageEvent<Request>)=>void):void;postMessage(reply:Reply):void};
let pair:PairHandle|null=null;
port.addEventListener('message',e=>{
 const m=e.data;
 if(!m||!Number.isSafeInteger(m.id))return;
 try {
  let result:PairResult|null=null;
  if(m.op==='prepare'){const next=api.createPair(m.spec);pair=next;result=api.result(pair);}
  else if(m.op==='reset'){pair=null;}
  else if(m.op==='step'||m.op==='result'){
   if(!pair)throw Error('Prepare an experiment first.');
   if(m.op==='step')api.advancePair(pair,m.seconds,m.maxSteps??80);
   result=api.result(pair);
  }else throw Error('Unsupported worker operation.');
  port.postMessage({id:m.id,ok:true,result});
 }catch(e){port.postMessage({id:m.id,ok:false,error:e instanceof Error?e.message:String(e)});}
});

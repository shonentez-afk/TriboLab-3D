import type {Request,Reply} from './grease_worker';
import type {PairResult,PairSpec} from './study_core.mjs';
type Operation=Request extends infer R?R extends {id:number}?Omit<R,'id'>:never:never;
/** One request at a time: no accumulation of old frames. Dispose on unmount. */
export class GreaseStudyClient {
 private worker:Worker;
 private seq=0;
 private closed=false;
 private pending:{id:number;resolve:(v:PairResult|null)=>void;reject:(reason:Error)=>void}|null=null;
 constructor(){
  this.worker=new Worker(new URL('./grease_worker.ts',import.meta.url),{type:'module'});
  this.worker.onmessage=(e:MessageEvent<Reply>)=>{
   const p=this.pending;if(!p||e.data.id!==p.id)return;this.pending=null;
   if(e.data.ok)p.resolve(e.data.result);else p.reject(Error(e.data.error));
  };
  this.worker.onerror=()=>this.close(Error('Grease study worker failed.'));
  this.worker.onmessageerror=()=>this.close(Error('Grease study worker response could not be decoded.'));
 }
 private send(op:Operation):Promise<PairResult|null>{
  if(this.closed)return Promise.reject(Error('Worker is closed.'));
  if(this.pending)return Promise.reject(Error('A request is already in progress.'));
  return new Promise((resolve,reject)=>{let id=++this.seq;this.pending={id,resolve,reject};try{this.worker.postMessage({...op,id});}catch(e){this.pending=null;reject(e instanceof Error?e:Error(String(e)));}});
 }
 async prepare(spec:PairSpec):Promise<PairResult>{const v=await this.send({op:'prepare',spec});if(!v)throw Error('Missing preparation result');return v;}
 async step(seconds=.025,maxSteps=80):Promise<PairResult>{const v=await this.send({op:'step',seconds,maxSteps});if(!v)throw Error('Missing step result');return v;}
 async result():Promise<PairResult>{const v=await this.send({op:'result'});if(!v)throw Error('Missing result');return v;}
 async reset():Promise<void>{await this.send({op:'reset'});}
 close(error=Error('Worker closed.')){if(this.closed)return;this.closed=true;this.worker.terminate();const p=this.pending;this.pending=null;p?.reject(error);}
}

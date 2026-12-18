import {invoke} from '@tauri-apps/api/core';
import {LocalTransportError} from './draft_recovery_write';
import {currentReportRevision} from './report_revision_policy';
export const native=typeof window!=='undefined' && '__TAURI_INTERNALS__' in window;
let seq=0;
const routes:Record<string,string>={'grease.pen.list':'/api/grease-pen-list','grease.pen.save':'/api/grease-pen-save','grease.pen.load':'/api/grease-pen-load','grease.pen.inspect':'/api/grease-pen-inspect','grease.l1.list':'/api/grease-l1-list','grease.l1.prepare':'/api/grease-l1-prepare','grease.l1.save':'/api/grease-l1-save','grease.l1.load':'/api/grease-l1-load','grease.l1.inspect':'/api/grease-l1-inspect','grease.cycle.list':'/api/grease-cycle-list','grease.cycle.save':'/api/grease-cycle-save','grease.cycle.load':'/api/grease-cycle-load','grease.cycle.inspect':'/api/grease-cycle-inspect','grease.fit.save':'/api/grease-fit-save','grease.fit.find':'/api/grease-fit-find','grease.fit.load':'/api/grease-fit-load','grease.study.list':'/api/grease-study-list','grease.study.save':'/api/grease-study-save','grease.study.load':'/api/grease-study-load','grease.study.inspect':'/api/grease-study-inspect','method.list':'/api/methods','method.preview':'/api/method-preview','method.quick.specs':'/api/quick-specs','source.chart.get':'/api/source-chart-get','source.chart.status':'/api/source-chart-status','source.chart.save':'/api/source-chart-save','source.chart.fetch':'/api/source-chart-fetch','source.chart.remove':'/api/source-chart-remove','method.quick.calculate':'/api/quick-calculate','method.nke.suggest':'/api/nke-suggest','catalog.list':'/api/catalog','catalog.import':'/api/catalog-import','catalog.export':'/api/catalog-export','report.list':'/api/calculations','stand.list':'/api/projects','report.calculate':'/api/calculate','report.sweep':'/api/report-sweep','plan.calendar':'/api/plan-calendar','study.import':'/api/study-import','report.xlsx':'/api/report-xlsx','report.pdf':'/api/report-pdf','project.pack':'/api/project-pack','project.import':'/api/project-import','backup.export':'/api/backup-export','backup.preview':'/api/backup-preview','backup.merge':'/api/backup-merge','report.verify':'/api/calc-verify','report.import':'/api/calc-import','stand.import':'/api/stand-import','report.save':'/api/calculations','catalog.save':'/api/catalog','stand.calculate':'/api/run','stand.verify':'/api/verify','stand.save':'/api/projects','draft.recovery.get':'/api/draft-recovery','draft.recovery.put':'/api/draft-recovery','draft.list':'/api/draft-list','draft.checkpoint':'/api/draft-checkpoint','draft.load':'/api/draft-load','draft.pack':'/api/draft-pack','draft.import':'/api/draft-import','quick.draft.recovery.get':'/api/quick-draft-recovery','quick.draft.recovery.put':'/api/quick-draft-recovery','quick.draft.pack':'/api/quick-draft-pack','quick.draft.planning.preview':'/api/quick-draft-planning-preview'};
export async function rpc<T>(method:string,params:object={},signal?:AbortSignal):Promise<T>{
  if(native){const request={protocol:1,request_id:`ui-${++seq}`,method,params};const wire=await invoke<string>('desktop_rpc',{requestJson:JSON.stringify(request)});const response=JSON.parse(wire) as {protocol:number;request_id:string;ok:boolean;result:T;error?:{message:string}};if(response.request_id!==request.request_id||response.protocol!==1)throw Error('Неверный ответ ядра');if(!response.ok)throw Error(response.error?.message||'Ошибка ядра');return response.result;}
  // Source-browser QA only. The native build never uses HTTP.
  const token=document.querySelector<HTMLMetaElement>('meta[name=tribolab-token]')?.content;
  if(!token||token==='__LOCAL_TOKEN__')throw Error('Запустите настольное приложение или диагностический сервер.');
  if(method==='desktop.hello')return {transport:'diagnostic-http',revision:currentReportRevision,level:'L1',geometry:'G1'} as T;
  const load=method==='report.load'||method==='stand.load';const path=load?`${method==='report.load'?'/api/calculations':'/api/projects'}/${encodeURIComponent((params as {id:string}).id)}`:routes[method];
  if(!path)throw Error('Недоступная операция');const post=!(method.endsWith('.list')||method==='catalog.export'||method==='draft.recovery.get'||method==='quick.draft.recovery.get'||load);
  // The archive opens two independent read-only lists. A short loopback
  // interruption may affect either request; replay only that GET once.
  // Never replay mutations, HTTP/validation errors or caller-cancelled work.
  const retryArchiveRead=!post&&!signal&&(method==='report.list'||method==='stand.list');
  for(let attempt=0;;attempt++){
    let res:Response,body:string;
    try{
      res=await fetch(path,{method:post?'POST':'GET',headers:{'X-Tribolab-Token':token,...(post?{'Content-Type':'application/json'}:{})},body:post?JSON.stringify(params):undefined,cache:'no-store',signal:retryArchiveRead?AbortSignal.timeout(8000):signal});
      body=await res.text();
    }catch{
      if(retryArchiveRead&&attempt===0){await new Promise(resolve=>setTimeout(resolve,200));continue}
      throw new LocalTransportError()
    }
    const obj=JSON.parse(body);if(!res.ok)throw Error(obj.error||`HTTP ${res.status}`);return obj as T;
  }
}

// Only these quick operations are read-only (including formula-only calculation).
// A dropped/stalled diagnostic HTTP request must not lock the calculator
// behind restoration forever. Bound each attempt, replay once on transport
// failure only; never retry a write, a CAS conflict or a validation error.
export type QuickStartupMethod='quick.draft.recovery.get'|'method.quick.specs'|'method.quick.calculate';
export async function quickStartupRead<T>(method:QuickStartupMethod,params:object={}):Promise<T>{
  if(native)return rpc<T>(method,params);
  for(let attempt=0;;attempt++){
    try{return await rpc<T>(method,params,AbortSignal.timeout(8000))}
    catch(e){if(!(e instanceof LocalTransportError)||attempt>=1)throw e;await new Promise(resolve=>setTimeout(resolve,200));}
  }
}

// An explicit quick calculation is the same pure operation as restart replay.
// This wrapper is never used for archive, draft, source-page or catalogue writes.
export function quickFormulaRead<T>(params:object):Promise<T>{
  return quickStartupRead<T>('method.quick.calculate',params);
}

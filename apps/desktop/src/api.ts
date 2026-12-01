import {invoke} from '@tauri-apps/api/core';
export const native=typeof window!=='undefined' && '__TAURI_INTERNALS__' in window;
let seq=0;
const routes:Record<string,string>={'method.list':'/api/methods','catalog.list':'/api/catalog','catalog.import':'/api/catalog-import','catalog.export':'/api/catalog-export','report.list':'/api/calculations','stand.list':'/api/projects','report.calculate':'/api/calculate','report.sweep':'/api/report-sweep','plan.calendar':'/api/plan-calendar','study.import':'/api/study-import','report.xlsx':'/api/report-xlsx','report.pdf':'/api/report-pdf','project.pack':'/api/project-pack','project.import':'/api/project-import','backup.export':'/api/backup-export','backup.preview':'/api/backup-preview','backup.merge':'/api/backup-merge','report.verify':'/api/calc-verify','report.import':'/api/calc-import','stand.import':'/api/stand-import','report.save':'/api/calculations','catalog.save':'/api/catalog','stand.calculate':'/api/run','stand.verify':'/api/verify','stand.save':'/api/projects'};
export async function rpc<T>(method:string,params:object={}):Promise<T>{
  if(native){const request={protocol:1,request_id:`ui-${++seq}`,method,params};const wire=await invoke<string>('desktop_rpc',{requestJson:JSON.stringify(request)});const response=JSON.parse(wire) as {protocol:number;request_id:string;ok:boolean;result:T;error?:{message:string}};if(response.request_id!==request.request_id||response.protocol!==1)throw Error('Неверный ответ ядра');if(!response.ok)throw Error(response.error?.message||'Ошибка ядра');return response.result;}
  // Source-browser QA only. The native build never uses HTTP.
  const token=document.querySelector<HTMLMetaElement>('meta[name=tribolab-token]')?.content;
  if(!token||token==='__LOCAL_TOKEN__')throw Error('Запустите настольное приложение или диагностический сервер.');
  if(method==='desktop.hello')return {transport:'diagnostic-http',revision:'p2-0.2.0-dev4',level:'L1',geometry:'G1'} as T;
  const load=method==='report.load'||method==='stand.load';const path=load?`${method==='report.load'?'/api/calculations':'/api/projects'}/${encodeURIComponent((params as {id:string}).id)}`:routes[method];
  if(!path)throw Error('Недоступная операция');const post=!(method.endsWith('.list')||method==='catalog.export'||load);
  const res=await fetch(path,{method:post?'POST':'GET',headers:{'X-Tribolab-Token':token,...(post?{'Content-Type':'application/json'}:{})},body:post?JSON.stringify(params):undefined,cache:'no-store'});const obj=await res.json();if(!res.ok)throw Error(obj.error||`HTTP ${res.status}`);return obj as T;
}

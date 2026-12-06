import {useEffect,useRef,useState} from 'react';
import {decimal} from './engineering_fields';
import {fileEvidence,inspectStep,MAX_CAD_BYTES} from './cad_reference';
import {cavityTemplate,parseCavityReport,sameBinding,cavityOrigin,MAX_CAVITY_REPORT} from './cavity_report_model.js';
import type {CavityBinding,CavityReport,Zone} from './cavity_report_model.js';
type Target={key:string;min?:number;max?:number};
export type CavityTargets=Partial<Record<Zone,Target>>;
export type CavityAssignment={key:string;value:number;origin:string};
function saveTemplate(binding:CavityBinding){
 const url=URL.createObjectURL(new Blob([JSON.stringify(cavityTemplate(binding),null,2)+'\n'],{type:'application/json'}));
 const a=document.createElement('a');a.href=url;a.download='tribolab-cavity-input.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
}
async function readReport(file:File){
 if(!/\.json$/i.test(file.name)||file.size<=0||file.size>MAX_CAVITY_REPORT)throw Error('Выберите локальный JSON отчёта до 256 КиБ');
 const bytes=await file.arrayBuffer(),evidence=await fileEvidence(file,bytes);
 return {report:parseCavityReport(JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes))),evidence};
}
async function verifySources(report:CavityReport,files:File[]){
 const entries=Object.values(report.input_files);
 if(files.length!==entries.length||files.reduce((n,f)=>n+f.size,0)>3*MAX_CAD_BYTES)throw Error('Выберите все исходные STEP-файлы отчёта и только их');
 for(const entry of entries){
  const matches=files.filter(f=>f.name===entry.name);
  if(matches.length!==1)throw Error('Не найден исходный файл '+entry.name);
  if(matches[0].size!==entry.bytes)throw Error('Размер STEP не совпадает: '+entry.name);
  const proof=await inspectStep(matches[0]);
  if(proof.sha256!==entry.sha256)throw Error('SHA-256 STEP не совпадает: '+entry.name);
 }
}
export function CavityReportCard({binding,targets,disabled,onApply,onRemove,applied}:{binding:CavityBinding|null;targets:CavityTargets;disabled:boolean;onApply:(values:CavityAssignment[])=>void;onRemove:()=>void;applied:boolean}){
 const [loaded,setLoaded]=useState<Awaited<ReturnType<typeof readReport>>|null>(null),[verified,setVerified]=useState(false),[confirmed,setConfirmed]=useState(false),[error,setError]=useState(''),[working,setWorking]=useState(false);
 const serial=useRef(0);useEffect(()=>()=>{serial.current++},[]);
 async function load(f:File){
  // A new report revokes all previously applied STEP-derived inputs/results.
  onRemove();
  const n=++serial.current;setWorking(true);setError('');setLoaded(null);setVerified(false);setConfirmed(false);
  try{const item=await readReport(f);if(n===serial.current)setLoaded(item)}
  catch(e){if(n===serial.current)setError(e instanceof Error?e.message:String(e))}
  finally{if(n===serial.current)setWorking(false)}
 }
 async function verify(files:File[]){
  // Rechecking a file set revokes the previous approval before async I/O.
  onRemove();
  const n=++serial.current;setWorking(true);setError('');setVerified(false);setConfirmed(false);
  try{if(!loaded)throw Error('Сначала откройте отчёт');await verifySources(loaded.report,files);if(n===serial.current)setVerified(true)}
  catch(e){if(n===serial.current)setError(e instanceof Error?e.message:String(e))}
  finally{if(n===serial.current)setWorking(false)}
 }
 const report=loaded?.report,match=!!report&&sameBinding(report.calculator_binding,binding);
 const values:CavityAssignment[]=[];
 if(report&&loaded&&match)for(const zone of ['bearing','housing'] as const){
  const target=targets[zone],z=report.zones[zone];
  if(target&&z&&z.free_cm3>0&&z.free_cm3>=(target.min??0)&&z.free_cm3<=(target.max??Infinity))values.push({key:target.key,value:z.free_cm3,origin:cavityOrigin(report,loaded.evidence.sha256,zone)});
 }
 const allowed=match&&verified&&confirmed&&values.length>0&&!disabled&&!working;
 return <section className="panel cavity-report-card" data-testid="cavity-report-card" data-context-match={String(match)} data-sources-verified={String(verified)} data-applied={String(applied)}>
 <h3>Свободные полости по STEP</h3>
 <p>Локальный отчёт B-rep. Выберите точный узел, скачайте шаблон привязки и заполните его для отдельного STEP-инструмента. Отчёт и исходные STEP проверяются локально, без отправки файлов.</p>
 {binding?<div className="actions"><button type="button" disabled={disabled||working} onClick={()=>saveTemplate(binding)}>Скачать шаблон STEP JSON</button></div>:<p className="muted">Для подстановки требуется именованный открытый подшипник с d/D/B или точная поддерживаемая сборка SKF с уплотнениями.</p>}
 <label className="field"><span>Отчёт полостей JSON</span><input type="file" accept=".json,application/json" aria-label="Отчёт полостей STEP JSON" disabled={disabled||working} onChange={e=>{const f=e.currentTarget.files?.[0];e.currentTarget.value='';if(f)void load(f)}}/></label>
 {working&&<p role="status">Проверка локальных файлов…</p>}{error&&<p className="notice" role="alert" data-testid="cavity-import-error">{error}</p>}
 {report&&loaded&&<><p><b>{report.context}</b> · {report.source} · {report.author}</p>
 <div className="cavity-zone-metrics">{(['bearing','housing'] as const).map(zone=>{const z=report.zones[zone];return z?<div key={zone}><small>{zone==='bearing'?'Подшипник':'Корпус'}</small><strong>{decimal(z.free_cm3,6)} см³</strong><small>Исходная область {decimal(z.envelope_mm3/1000,3)} · занято {decimal(z.occupied_mm3/1000,3)} см³</small></div>:null})}</div>
 <p className="muted">SHA-256 отчёта: <span className="cad-hash">{loaded.evidence.sha256}</span></p>
 <p data-testid="cavity-binding-status">{match?'Привязка точно совпадает с текущим узлом.':report.calculator_binding?'Привязка не совпадает с текущим узлом. Подстановка запрещена.':'Отчёт без привязки: только просмотр. Подстановка запрещена.'}</p>
 <ul>{Object.values(report.input_files).map(x=><li key={x.name}>{x.name} · {x.bytes} байт · <span className="cad-hash">{x.sha256}</span></li>)}</ul>
 <label className="field"><span>Исходные STEP (все файлы из списка)</span><input type="file" accept=".step,.stp" multiple aria-label="Исходные STEP отчёта" disabled={disabled||working} onChange={e=>{const f=Array.from(e.currentTarget.files??[]);e.currentTarget.value='';if(f.length)void verify(f)}}/></label>
 {verified&&<p data-testid="cavity-source-status">SHA-256 всех исходных STEP совпали.</p>}
 <label className="confirm"><input type="checkbox" aria-label="Подтверждаю соответствие CAD фактической комплектации" checked={confirmed} disabled={!match||!verified||disabled||working} onChange={e=>{setConfirmed(e.target.checked);if(!e.target.checked)onRemove()}}/><span>Проверил комплектность деталей, границы зон, фактическое исполнение и пригодность CAD для этой оценки. Отчёт не является подписанным сертификатом.</span></label>
 {values.length===0&&<small>Выбранная методика не имеет подходящего поля объёма или значения вне её диапазона.</small>}
 <button type="button" disabled={!allowed} onClick={()=>{if(allowed)onApply(values)}}>Подставить объёмы STEP в методику</button></>}
 {applied&&<div className="actions"><span>Значения STEP используются в текущей методике.</span><button type="button" disabled={disabled} onClick={()=>{setConfirmed(false);onRemove()}}>Убрать объёмы STEP</button></div>}
 <small>Числа из отчёта не означают OEM-проверку, производственную норму или точность справочного GLB. После перезапуска требуется повторная проверка исходных STEP перед подстановкой; другие данные черновика сохраняются.</small>
 </section>
}

import {csvLine,lineRange} from './input_navigation.mjs';
import {useEffect,useRef,useState} from 'react';
import {CSV_FORMATS,CSV_LIMIT,inspectMeasurementCsv} from './measurement_csv.mjs';
import type {CsvKind,CsvPreview} from './measurement_csv.mjs';
type Props={onHelp?:()=>void;kind:CsvKind;scope:string;currentRaw:string;depth_mm?:number|null;inputLabel:string;testId:string;onApply:(raw:string,fileName:string)=>void;download:(name:string,data:string,mime:string)=>void};
type Candidate={base:string;name:string;preview:CsvPreview};
const msg=(e:unknown)=>e instanceof Error?e.message:String(e);
/** No write to the form or archive until explicit apply. */
export function MeasurementCsvImport({onHelp,kind,scope,currentRaw,depth_mm,inputLabel,testId,onApply,download}:Props){
 const [candidate,setCandidate]=useState<Candidate|null>(null),[confirmed,setConfirmed]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState(''),[rejected,setRejected]=useState<{name:string;row:number;text:string}|null>(null);
 const fileRef=useRef<HTMLInputElement>(null);
 function reportError(e:unknown,raw:string,name:string){const message=msg(e),row=csvLine(message),range=row?lineRange(raw,row):null;setError(message);setRejected(row&&range?{name,row,text:raw.slice(...range).slice(0,500)}:null)}
 const sequence=useRef(0),base=JSON.stringify([kind,scope,currentRaw,depth_mm??null]),latest=useRef(base);latest.current=base;
 useEffect(()=>{sequence.current++;setCandidate(null);setConfirmed(false);setError('');setRejected(null);setBusy(false);return()=>{sequence.current++}},[base]);
 const format=CSV_FORMATS[kind],preview=candidate?.base===base?candidate.preview:null;
 async function select(file:File){
  const request=++sequence.current,original=base;
  setCandidate(null);setConfirmed(false);setError('');setRejected(null);setBusy(true);
  let raw='';
  try{
   if(file.size>CSV_LIMIT)throw Error('CSV превышает 100 КБ. Разделите исходный протокол на корректные наборы.');
   try{raw=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(await file.arrayBuffer())}catch{throw Error('Не удалось прочитать CSV в кодировке UTF-8. Сохраните копию исходной выгрузки в UTF-8.')}
   const p=inspectMeasurementCsv(raw,kind,{depth_mm});
   if(request===sequence.current&&original===latest.current)setCandidate({base:original,name:file.name,preview:p});
  }catch(e){if(request===sequence.current&&original===latest.current)reportError(e,raw,file.name)}
  finally{if(request===sequence.current&&original===latest.current)setBusy(false)}
 }
 function cancel(){sequence.current++;setCandidate(null);setConfirmed(false);setError('');setRejected(null);setBusy(false)}
 function apply(){
  if(!candidate||!preview||!confirmed||candidate.base!==latest.current)return;
  try{const checked=inspectMeasurementCsv(preview.raw,kind,{depth_mm});onApply(checked.raw,candidate.name);cancel()}catch(e){reportError(e,preview.raw,candidate.name)}
 }
 return <section className="gl-source" data-testid={testId} data-gl-work-busy={busy}>
 <h4>Загрузка измерений</h4>{onHelp&&<button type="button" className="quick-text-link" data-testid={testId+'-help'} onClick={onHelp}>Как подготовить CSV ↗</button>}<p>CSV без заголовка: {format.columns.join('; ')}. Проверьте единицы прибора. Числа не пересчитываются автоматически.</p>
 <div className="actions"><button type="button" onClick={()=>download('tribolab-'+kind+'-synthetic-template.csv',format.template,'text/csv;charset=utf-8')}>Скачать шаблон CSV</button>
 <label className="field"><span>Загрузить измерения</span><input ref={fileRef} type="file" accept=".csv,.txt,text/csv,text/plain" aria-label={inputLabel} onChange={e=>{const file=e.target.files?.[0];e.target.value='';if(file)void select(file)}}/></label></div>
 <small>Шаблон содержит только синтетический пример формата. Не используйте его как измерение реальной смазки.</small>
 {busy&&<p role="status">Чтение файла…</p>}
 {error&&<div role="alert" className="notice" data-testid={testId+'-error'}><p>{error}. Прежний ввод сохранён.</p>{rejected&&<div data-testid={testId+'-rejected-row'}><b>{rejected.name} · строка {rejected.row} (отклонённый файл, не рабочий ввод)</b><pre style={{whiteSpace:'pre-wrap',overflowWrap:'anywhere'}}>{rejected.text||'Пустая строка'}</pre><small>Показано не более 500 символов. Исправьте исходную строку в копии файла.</small></div>}<div className="actions"><button type="button" className="quick-text-link" data-testid={testId+'-retry'} onClick={()=>{fileRef.current?.focus();fileRef.current?.click()}}>Выбрать исправленный CSV ↗</button>{onHelp&&<button type="button" className="quick-text-link" data-testid={testId+'-error-help'} onClick={onHelp}>Как исправить ↗</button>}</div></div>}
 {preview&&candidate&&<div data-testid={testId+'-preview'}>
 <p><b>{candidate.name}</b> · {preview.count} строк · первые {preview.firstRows.length} строк</p>
 <div className="gl-scroll-table"><table><thead><tr><th>Строка</th>{preview.columns.map((c,i)=><th key={c}>{c} ({preview.units[i]})</th>)}</tr></thead><tbody>{preview.firstRows.map((r,i)=><tr key={i}><td>{i+1}</td>{r.map((v,j)=><td key={j}>{String(v)}</td>)}</tr>)}</tbody></table></div>
 <dl>{preview.ranges.map(r=><div key={r.column}><dt>{r.column}, {r.unit}</dt><dd>{String(r.min)} — {String(r.max)}</dd></div>)}</dl>
 {preview.warnings.map(w=><p className="notice" key={w}>{w}</p>)}
 <label className="confirm"><input type="checkbox" checked={confirmed} data-testid={testId+'-confirm'} onChange={e=>setConfirmed(e.target.checked)}/>Подтверждаю единицы и принадлежность файла выбранному образцу/протоколу.</label>
 <p>Применение заменит только исходный CSV этой формы. Температура и партия останутся прежними. Имя принятого CSV фиксируется автоматически; достоверность измерений не подтверждается.</p>
 <div className="actions"><button type="button" className="primary" disabled={!confirmed||busy} data-testid={testId+'-apply'} onClick={apply}>Применить измерения</button><button type="button" data-testid={testId+'-cancel'} onClick={cancel}>Отмена</button></div>
 </div>}</section>
}

import {asProblem,checkPenProtocol,fromCsv,required} from './input_navigation.mjs';
import type {InputProblem} from './input_navigation.mjs';
import {InputErrorNotice} from './input_error_notice';
import {manualOrigin,csvOrigin} from './input_origin';
import {MeasurementCsvImport} from './measurement_csv_import';
import {inspectMeasurementCsv} from './measurement_csv.mjs';
import {FieldGuide} from './field_guides';
import {useEffect,useMemo,useRef,useState} from 'react';
import type {Ref} from 'react';
import {rpc} from '../api';
import {sameMaterial} from './fit_evidence';
import type {LinkRecord} from './l1_report_panel';
import {decimal,preparePenetration,penetrationAt} from './penetrometer.mjs';
import type {PenStudy,Reading,SampleInput} from './penetrometer.mjs';
import type {StudyContext} from './bridge';
type Material=StudyContext['material'];
export type PenEvidence={schema:'tribolab.penetration-record';version:1;approved:false;materials:Material[];study:PenStudy;time_s:number;readings:Reading[]};
type PenRow=LinkRecord&{name:string;created:string};
type PenReply={raw:string;digest:string};
type StoredPen=PenReply&{record:PenRow};
type OpenPen=PenReply&{record:PenRow|null};
const f=(n:number,d=3)=>n.toLocaleString('ru-RU',{maximumFractionDigits:d});
const empty={lot:'',source:manualOrigin('ряд пенетрометра'),csv:''};
const initial={method:'',cone:'',mass_g:'',cup_mm:'',depth_mm:'',T_C:'',strokes:'',instrument:''};
const fields:[keyof typeof initial,string][]=[['method','Метод / редакция протокола'],['cone','Конус: масштаб, тип и чертёж'],['mass_g','Масса подвижной сборки, г'],['cup_mm','Внутренний диаметр чашки, мм'],['depth_mm','Высота образца, мм'],['T_C','Температура образца, °C'],['strokes','Двойные ходы обработки'],['instrument','Прибор / запись калибровки']];
const states=[['unworked','Без обработки'],['worked60','60 двойных ходов'],['prolonged','Длительная обработка'],['research','Исследовательский режим']];
function Readout({s,r,study}:{s:PenStudy['samples'][number];r:Reading;study:PenStudy}){
 const last=Math.max(...study.samples.map(v=>v.rows.at(-1)!.t)),depth=study.protocol.depth_mm,dy=66*r.mean_mm/depth;
 const line=(j:number)=>s.rows.map(row=>(24+296*row.t/last)+','+(105-90*row.h[j]/depth)).join(' ');
 return <article className="gl-sample"><h3>{s.material}</h3><p className="notice">Заявленный источник: {s.source} · Партия / образец: {s.lot}. Не подтверждено программой.</p><div className="gl-pair">
 <svg viewBox="0 0 170 150" role="img" aria-label="Схема хода измеренного конуса" style={{width:'100%',maxHeight:180}}>
 <path d="M22 72 V138 H148 V72" fill="#f3d9a1" stroke="#718096" strokeWidth="2"/><path d="M22 72H148" stroke="#9a7842" strokeDasharray="4 3"/>
 <g transform={'translate(0 '+dy+')'}><path d="M85 5V35" stroke="#536878" strokeWidth="6"/><path d="M55 35H115L85 72Z" fill="#b5c6d4" stroke="#536878" strokeWidth="2"/></g>
 </svg>
 <div><small>Пенетрация, 0,1 мм</small><h2>{f(r.penetration_01mm,2)}</h2><p>{f(r.mean_mm)} мм · {r.exact?'Измеренный отсчёт':'Линейная интерполяция'}</p><small>Повторности: {r.h.map(v=>f(v)).join(' / ')} мм</small><p>Разброс {f(r.min_mm)}–{f(r.max_mm)} мм; s = {f(r.sd_mm)} мм</p></div></div>
 <svg viewBox="0 0 330 130" role="img" aria-label="Три измеренные кривые глубины" style={{width:'100%',maxHeight:200}}>
 <path d="M24 12V105H320" fill="none" stroke="#718096"/>
 {['#16777a','#54739a','#b67a29'].map((col,j)=><polyline key={j} points={line(j)} fill="none" stroke={col} strokeWidth="1.8"/>)}
 <path d={'M'+(24+296*r.t/last)+' 12V105'} stroke="#213f51" strokeDasharray="3 3"/>
 <text x="0" y="12" fontSize="10">{f(depth)} мм</text><text x="24" y="123" fontSize="10">0</text><text x="275" y="123" fontSize="10">{f(last)} с</text>
 </svg><small>Три исходных ряда. Схема конуса не в масштабе, движение воспроизводит глубину, не моделирует течение. s — выборочное стандартное отклонение трёх повторностей, не полная неопределённость.</small></article>
}
function PenArchive({current,a,b,selected,onLink,download,onInput,headingRef}:{current:PenEvidence|null;a:Material;b:Material|null;selected:LinkRecord|null;onLink:(v:LinkRecord|null)=>void;download:(name:string,data:string,mime:string)=>void;onInput:()=>void;headingRef:Ref<HTMLHeadingElement>}){
 const [rows,setRows]=useState<PenRow[]>([]),[opened,setOpened]=useState<OpenPen|null>(null),[name,setName]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState('');
 const mounted=useRef(true),operation=useRef(false);
 useEffect(()=>{mounted.current=true;return()=>{mounted.current=false}},[]);
 async function action(fn:()=>Promise<void>){if(operation.current)return;operation.current=true;setBusy(true);setError('');try{await fn()}catch(e){if(mounted.current)setError(e instanceof Error?e.message:String(e))}finally{operation.current=false;if(mounted.current)setBusy(false)}}
 async function refresh(){const r=await rpc<PenRow[]>('grease.pen.list');if(mounted.current)setRows(r)}
 async function saveRaw(raw:string){await action(async()=>{const v=await rpc<StoredPen>('grease.pen.save',{raw,name:name.trim()||'Измерения пенетрометра'});if(v.record.digest!==v.digest)throw Error('Контрольная сумма изменилась');if(mounted.current){setOpened(v);setName(v.record.name);await refresh()}})}
 async function load(row:PenRow){await action(async()=>{const v=await rpc<StoredPen>('grease.pen.load',{id:row.id});if(v.digest!==row.digest||v.record.digest!==row.digest||v.record.id!==row.id)throw Error('Запись изменилась после чтения списка');if(mounted.current){setOpened(v);setName(v.record.name)}})}
 async function inspect(file:File){await action(async()=>{if(file.size>256*1024)throw Error('Файл превышает 256 КиБ');const v=await rpc<PenReply>('grease.pen.inspect',{raw:await file.text()});if(mounted.current){setOpened({...v,record:null});setName(file.name.slice(0,100))}})}
 const data=opened?JSON.parse(opened.raw) as PenEvidence:null;
 const target=[a,...(b?[b]:[])],compatible=data!=null&&data.materials.length===target.length&&data.materials.every((v,i)=>sameMaterial(v,target[i]));
 return <section className="panel" data-testid="gl-pen-archive" data-gl-work-busy={busy}><div className="sectionhead"><h3 ref={headingRef} tabIndex={-1} data-testid="gl-pen-archive-heading">Архив измерений пенетрометра</h3><button type="button" onClick={onInput}>К вводу измерений</button></div>
 <p>Неизменяемые записи исходных рядов и условий с точными снимками смазок. Ядро повторно проверяет вычисленные отсчёты и контрольную сумму. Сохранение не меняет каталог или паспорт P2.</p>
 <div className="actions"><label className="field"><span>Название записи пенетрометра</span><input aria-label="Название записи пенетрометра" maxLength={100} value={name} onChange={e=>setName(e.target.value)} disabled={busy}/></label>
 <button type="button" className="primary" data-testid="gl-pen-save" disabled={busy||!current} onClick={()=>{if(current)void saveRaw(JSON.stringify(current))}}>Сохранить текущий отсчёт</button>
 <button type="button" data-testid="gl-pen-refresh" disabled={busy} onClick={()=>void action(refresh)}>Открыть архив пенетрометра</button>
 <label>Импорт записи с полными снимками <input type="file" accept=".json,application/json" aria-label="Импорт записи пенетрометра" disabled={busy} onChange={e=>{const file=e.target.files?.[0];e.target.value='';if(file)void inspect(file)}}/></label></div>
 <small>Прежний JSON воспроизведения без полных снимков материалов не считается проверяемой архивной записью. Его исходные ряды можно перенести вручную с указанием источника.</small>
 {error&&<p role="alert" className="notice" data-testid="gl-pen-archive-error">{error}</p>}
 <p data-testid="gl-pen-linked">{selected?'В L1 назначена архивная запись · SHA-256 '+selected.digest:'Пенетрометр не включён в текущий L1'}</p>
 {selected&&<button type="button" data-testid="gl-pen-unlink" onClick={()=>onLink(null)}>Исключить из L1</button>}
 <div className="gl-archive">{rows.map(row=><div className="archive" key={row.id} data-testid="gl-pen-row"><div><b>{row.name}</b><small>{row.created.slice(0,10)} · {row.digest.slice(0,12)}</small></div><button type="button" data-testid="gl-pen-load" disabled={busy} onClick={()=>void load(row)}>Открыть запись</button></div>)}</div>
 {opened&&data&&<div data-testid="gl-pen-historical"><h4>{opened.record?'Архивный снимок · '+opened.record.name:'Импортированный снимок · не сохранён'}</h4>
 <p data-testid="gl-pen-digest">SHA-256: {opened.digest}</p><p>Метод: {data.study.protocol.method} · T = {f(data.study.protocol.T_C)} °C · {data.study.protocol.strokes} двойных ходов · t = {f(data.time_s,6)} с</p>
 <p className="notice">{compatible?(opened.record?'Точные снимки материалов совпадают; архивную запись можно включить в L1.':'Точные снимки материалов совпадают; сначала сохраните импортированную запись.'):'Материалы не совпадают с текущими A/B. Просмотр и экспорт доступны, включение в L1 заблокировано.'}</p>
 <div className="actions"><button type="button" data-testid="gl-pen-export-record" disabled={busy} onClick={()=>download('tribolab-penetration-record.json',opened.raw,'application/json')}>Экспорт проверенной записи JSON</button>
 {!opened.record&&<button type="button" data-testid="gl-pen-save-import" disabled={busy} onClick={()=>void saveRaw(opened.raw)}>Сохранить импортированную запись</button>}
 <button type="button" data-testid="gl-pen-attach" disabled={busy||!compatible||!opened.record} onClick={()=>{if(compatible&&opened.record)onLink({id:opened.record.id,digest:opened.record.digest})}}>Включить архивную запись в L1</button></div>
 <div className="gl-pair">{data.readings.map((v,i)=><Readout key={i} s={data.study.samples[i]} r={v} study={data.study}/>)}</div></div>}
 </section>
}
export function PenetrometerPanel({a,b,active,selected,onLink,download,onHelp}:{a:Material;onHelp:()=>void;b:Material|null;active:boolean;selected:LinkRecord|null;onLink:(v:LinkRecord|null)=>void;download:(name:string,data:string,mime:string)=>void}){
 const [p,setP]=useState(initial),[state,setState]=useState(''),[da,setDa]=useState(empty),[db,setDb]=useState(empty),[saved,setSaved]=useState<{signature:string;study:PenStudy}|null>(null),[problem,setProblem]=useState<InputProblem|null>(null),[t,setT]=useState(0),[play,setPlay]=useState(false);
 const setError=(e:unknown)=>setProblem(asProblem(e));
 const inputRef=useRef<HTMLHeadingElement>(null),archiveRef=useRef<HTMLHeadingElement>(null);
 function focusSection(el:HTMLHeadingElement|null){if(!el)return;el.focus({preventScroll:true});el.scrollIntoView({block:'center',inline:'nearest'})}
 const keyA=JSON.stringify(a),keyB=JSON.stringify(b),signature=JSON.stringify({p,state,a,b,da:{lot:da.lot,csv:da.csv},db:{lot:db.lot,csv:db.csv}});
 // The accepted file name is provenance, not a physical input. Preserve the replay
 // and time for identical rows; a new archival snapshot gets the current provenance.
 const study=useMemo(()=>saved?.signature===signature?{...saved.study,samples:saved.study.samples.map((s,i)=>({...s,source:i?db.source:da.source}))}:null,[saved,signature,da.source,db.source]);
 const max=study?.maxTime??0;
 useEffect(()=>{setDa(empty);setSaved(null)},[keyA]);
 useEffect(()=>{setDb(empty);setSaved(null)},[keyB]);
 useEffect(()=>{setPlay(false)},[signature,active]);
 useEffect(()=>{setProblem(null)},[signature]);
 // A change of draft or time invalidates any previous attachment. Archive remains read-only.
 useEffect(()=>{onLink(null)},[signature,t,onLink,da.source,db.source]);
 useEffect(()=>{if(!active||!play||!study)return;const id=window.setInterval(()=>setT(v=>Math.min(max,v+.05)),50);return()=>window.clearInterval(id)},[active,play,study,max]);
 useEffect(()=>{if(play&&t>=max)setPlay(false)},[play,t,max]);
 function prepare(){setError('');setSaved(null);setPlay(false);try{
 checkPenProtocol(p,state,decimal);
 const sample=(m:Material,d:typeof empty,side:string):SampleInput=>{
  required(d.lot,'lot-'+side,'Партия / образец '+side);
  try{inspectMeasurementCsv(d.csv,'pen',{depth_mm:decimal(p.depth_mm)})}catch(e){throw fromCsv(Error(side+' · '+(e instanceof Error?e.message:String(e))),'csv-'+side)}
  // Only line-ending normalization for legacy replay parser; draft and protocol remain unchanged.
  return {material:m.name,material_reference:m.reference,...d,csv:d.csv.replace(/\r\n|\r/g,'\n')};
 };
 const result=preparePenetration({...p,mass_g:decimal(p.mass_g),cup_mm:decimal(p.cup_mm),depth_mm:decimal(p.depth_mm),T_C:decimal(p.T_C),strokes:decimal(p.strokes),state},sample(a,da,'A'),b?sample(b,db,'B'):null);
 setSaved({signature,study:result});setT(0)
 }catch(e){setError(e)}}
 function sampleForm(side:string,m:Material,d:typeof empty,set:(v:typeof empty)=>void){return <article className="gl-sample"><h3>{side} · {m.name||'Смазка не выбрана'}</h3>
 <label className="field"><span>Партия / образец {side}</span><input aria-label={'Партия / образец '+side} data-gl-field={'lot-'+side} aria-invalid={problem?.field==='lot-'+side} maxLength={500} value={d.lot} onChange={e=>set({...d,lot:e.target.value})}/><FieldGuide group="pen" field="lot"/></label>
 <label className="field"><span>Измеренные ряды {side} · CSV</span><textarea aria-label={`Измеренные ряды ${side} · CSV`} data-gl-field={'csv-'+side} aria-invalid={problem?.field==='csv-'+side} rows={5} maxLength={100000} value={d.csv} onChange={e=>set({...d,csv:e.target.value,source:manualOrigin('ряд пенетрометра')})} placeholder="t; h1; h2; h3"/><FieldGuide group="pen" field="csv"/></label>
 <MeasurementCsvImport onHelp={onHelp} kind="pen" scope={JSON.stringify([m,p,state,d.lot])} currentRaw={d.csv} depth_mm={p.depth_mm.trim()?Number(p.depth_mm.replace(',','.')):null} inputLabel={'Импорт измерений '+side+' CSV'} testId={'gl-pen-csv-'+side} download={download} onApply={(raw,name)=>{setError('');set({...d,csv:raw,source:csvOrigin(name)})}}/><p className="muted" data-testid={'gl-pen-origin-'+side}>{d.source}</p>
 </article>}
 const r=study?penetrationAt(study,t):[];
 const current:PenEvidence|null=study?{schema:'tribolab.penetration-record',version:1,approved:false,materials:[a,...(b?[b]:[])],study,time_s:t,readings:r}:null;
 return <section className="panel" data-testid="gl-penetrometer" data-gl-work-busy={active&&play} data-gl-form><h2 ref={inputRef} tabIndex={-1} data-testid="gl-pen-input-heading">Виртуальный пенетрометр · воспроизведение измерений</h2>
 <div className="actions"><button type="button" onClick={()=>{setPlay(false);focusSection(archiveRef.current)}}>К архиву измерений</button><button type="button" className="quick-text-link" data-testid="gl-help-open-pen" onClick={onHelp}>Как заполнить пенетрометр ↗</button></div>
 <p className="notice">Без экспериментальных рядов результат недоступен. Паспортная пенетрация, NLGI и HB не используются для расчёта движения конуса. Метод не заменяет испытание.</p>
 <p>ISO 2137:2020 и ASTM D217 — эмпирическое определение консистенции. Для стандартного рабочего измерения ориентир: 25 °C, 60 двойных ходов, отсчёт в 5 с, три определения. Введите фактические условия, не предполагаемые значения. <a href="https://www.iso.org/standard/76989.html" target="_blank" rel="noreferrer">ISO 2137</a> · <a href="https://store.astm.org/d0217-21.html" target="_blank" rel="noreferrer">ASTM D217</a>.</p>
 <div className="dev110-lab-workbench dev110-pen-workbench"><section className="dev110-lab-inputs"><h3>Протокол измерения</h3><div className="actions">{states.map(([k,label],index)=><button type="button" key={k} data-gl-field={index===0?'state':undefined} aria-invalid={index===0&&problem?.field==='state'} aria-pressed={state===k} onClick={()=>setState(k)}>{label}</button>)}</div>
 <div className="fields">{fields.map(([k,label])=><label className="field" key={k}><span>{label}</span><input aria-label={label} data-gl-field={k} aria-invalid={problem?.field===k} maxLength={500} value={p[k]} onChange={e=>setP({...p,[k]:e.target.value})}/><FieldGuide group="pen" field={k}/></label>)}</div>
 <p>Одна и та же установка, геометрия, температура и подготовка для A/B. Только свободный конус без дополнительного усилия. CSV без заголовка: время в секундах и три независимых глубины в мм на общей временной сетке каждой смазки; разделитель «;». Начните с 0;0;0;0. Для 5 с желательно иметь фактическую строку на 5 с.</p>
 <div className="gl-pair">{sampleForm('A',a,da,setDa)}{b?sampleForm('B',b,db,setDb):<article className="gl-sample"><h3>Смазка B</h3><p>Для сравнения выберите вторую смазку в общем каталоге.</p></article>}</div>
 <button type="button" className="primary" data-testid="gl-pen-prepare" onClick={prepare}>Проверить и воспроизвести</button>
 <InputErrorNotice problem={problem} testId="gl-pen-error" onHelp={onHelp}/></section>
 <section className="dev110-lab-outcomes" data-testid="dev110-outcome-pen"><h3>Воспроизведение и измеренные кривые</h3>{!study&&<p data-testid="gl-pen-blocked">{saved?'Входные данные изменены. Проверьте заново.':'Нет проверенных рядов: заполните условия протокола и три ряда глубины.'}</p>}
 {study&&<div data-testid="gl-pen-result"><div className="actions"><button type="button" onClick={()=>{if(t>=max)setT(0);setPlay(v=>!v)}}>{play?'Пауза':'Воспроизвести'}</button><button type="button" onClick={()=>{setPlay(false);setT(0)}}>В начало</button><button type="button" disabled={max<5} onClick={()=>{setPlay(false);setT(5)}}>Отсчёт 5 с</button><button type="button" onClick={()=>download('tribolab-penetration-replay.json',JSON.stringify({study,time_s:t,readings:r},null,2),'application/json')}>Экспорт исходных рядов JSON</button></div>
 <label className="field"><span>Время, с · {f(t,2)} / {f(max)} (общий диапазон)</span><input type="range" min={0} max={max} step="any" value={t} aria-label="Время воспроизведения" onChange={e=>{setPlay(false);setT(Number(e.target.value))}}/></label>
 <p data-testid="gl-pen-time">{f(t,2)} с</p><div className="gl-pair">{r.map((v,i)=><Readout key={i} s={study.samples[i]} r={v} study={study}/>)}</div><p>Интерполяция выполняется только между измеренными точками. Экспорт воспроизведения — отдельный исследовательский файл. Для L1 сохраните проверенную архивную запись ниже.</p></div>}
 </section></div><PenArchive current={current} a={a} b={b} selected={selected} onLink={onLink} download={download} headingRef={archiveRef} onInput={()=>focusSection(inputRef.current)}/></section>
}

import {asProblem,checkL2} from './input_navigation.mjs';
import type {InputProblem} from './input_navigation.mjs';
import {InputErrorNotice} from './input_error_notice';
import {FieldGuide} from './field_guides';
import {manualOrigin} from './input_origin';
import {useEffect,useMemo,useRef,useState} from 'react';
import type {Catalog,Grease,SaveQuickReference} from '../types';
import type {ReactNode} from 'react';
import {materialRows,blankGrease,greaseIssue} from '../quick_catalog_model';
import {rpc} from '../api';
import {LocalTransportError} from '../draft_recovery_write';
import {contextFromHost,validateContext} from './bridge';
import {ABHelpDialog} from './ab_help';
import {MaterialSource,briefMaterialSource} from '../material_source';
import type {HelpTopic} from './ab_help';
import type {LabTab} from './material_tools';
import type {StudyContext,PairSpec,PairResult,GreaseProfile} from './bridge';
import api from './study_core.mjs';
import {GreaseStudyClient} from './client';
import {PairScene,FieldMap,ScaleLegend} from './field_view';
import {MaterialTools} from './material_tools';
import {PracticalTools} from './practical_tools';
import {PropertyReadinessPanel} from './property_readiness_panel';
import {PublishedProfilesPanel} from './published_profiles_panel';
import {TemperatureObservationsPanel} from './temperature_observations_panel';
import {ThermalProfilesPanel} from './thermal_profiles_panel';
import {RestRecoveryPanel} from './rest_recovery_panel';
import {TeachingDemo} from './teaching_demo_panel';
import {sameMaterial} from './fit_evidence';
import type {FitBank,FitSide,FitSlot,StoredFit} from './fit_evidence';
type Material=StudyContext['material'];
type History={time_s:number;mass_g:[number,number];mean_mm:[number,number];structure:[number,number]};
type Observation={schema:'tribolab.grease-observation';version:1;approved:false;context:StudyContext;material_b:Material|null;geometry_source:string;result:PairResult;history:History[]};
type RecordEntry={id:string;name:string;created:string;digest:string};
type Stored={observation:Observation;digest:string};
type ObservationWrite={id:string;name:string;observation:Observation};
type Draft=Record<string,string>;
function observationKey(value:unknown):string {
 return JSON.stringify(value,(_key,v)=>v&&typeof v==='object'&&!Array.isArray(v)?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
}
function observationId():string {
 const bytes=crypto.getRandomValues(new Uint8Array(16));bytes[6]=(bytes[6]&15)|64;bytes[8]=(bytes[8]&63)|128;
 const hex=Array.from(bytes,v=>v.toString(16).padStart(2,'0')).join('');
 return [hex.slice(0,8),hex.slice(8,12),hex.slice(12,16),hex.slice(16,20),hex.slice(20)].join('-');
}
// Reconcile the actual archive before replaying. The only possible replay
// uses the identical UUID; the store commits that UUID at most once.
async function readObservation<T>(call:()=>Promise<T>):Promise<T>{
 try{return await call()}catch(e){if(!(e instanceof LocalTransportError))throw e;return await call()}
}
async function verifiedObservationSave(request:ObservationWrite):Promise<RecordEntry>{
 const write=()=>rpc<RecordEntry>('grease.study.save',request);
 const find=async()=> (await readObservation(()=>rpc<RecordEntry[]>('grease.study.list'))).find(row=>row.id===request.id);
 let row:RecordEntry;
 try{row=await write()}
 catch(e){
  if(!(e instanceof LocalTransportError))throw e;
  const committed=await find();
  if(committed)row=committed;
  else{
   try{row=await write()}
   catch(replayError){
    if(!(replayError instanceof LocalTransportError))throw replayError;
    const final=await find();if(!final)throw replayError;row=final;
   }
  }
 }
 if(row.id!==request.id||row.name!==request.name||!/^[0-9a-f]{64}$/.test(row.digest))throw Error('Неверное подтверждение сохранения наблюдения');
 const restored=await readObservation(()=>rpc<Stored>('grease.study.load',{id:row.id}));
 if(restored.digest!==row.digest||observationKey(restored.observation)!==observationKey(request.observation))throw Error('Архивный снимок не совпадает с сохранённым наблюдением');
 return row;
}
const fmt=(n:number|null,digits=3)=>n==null?'Не задано':n.toLocaleString('ru-RU',{maximumFractionDigits:digits});
const errorText=(e:unknown)=>e instanceof Error?e.message:String(e);
const parseNumber=(v:string|undefined,label:string)=>{if(!v?.trim())throw Error('Не задано: '+label);const n=Number(v.replace(',','.'));if(!Number.isFinite(n))throw Error('Неверное число: '+label);return n};
const commonFields=[['R','Внутренний радиус слоя R, мм'],['B','Длина участка B, мм'],['h','Начальная толщина h, мм'],['T','Температура T, °C'],['rpm','Обороты (со знаком), об/мин'],['tilt','Наклон оси, °'],['traction','Тяга поверхности, Па/(об/мин)'],['swirl','Доля вращения массы, 0–1'],['feed','Подача, г/с'],['drain','Отвод, г/с'],['feedAngle','Азимут подачи, °']] as const;
const profileFields=[['aT','T₁, °C'],['atau','τy₁, Па'],['aK','K₁, Па·сⁿ'],['an','n₁'],['bT','T₂, °C'],['btau','τy₂, Па'],['bK','K₂, Па·сⁿ'],['bn','n₂'],['rho20','ρ при 20 °C, кг/м³'],['beta','β, 1/К'],['tRec','Восстановление структуры tRec, с'],['kBreak','kBreak, безразмерный'],['residual','Остаточная доля, 0–1']] as const;
function initial(c:StudyContext,second:Material|null):Draft{return {nameA:c.material.name,nameB:second?.name??'',sourceA:manualOrigin('реология A'),sourceB:manualOrigin('реология B'),T:c.operating.temperature_C==null?'':String(c.operating.temperature_C),rpm:c.operating.rpm==null?'':String(c.operating.rpm),geometrySource:manualOrigin('внутренняя геометрия и начальный слой'),nt:'24',nz:'6',pattern:'patch',evidence:'user_data',...Object.fromEntries(([['A',c.material],['B',second]] as const).flatMap(([side,m])=>m?.density_temperature_C===20&&m.density_kg_m3!=null?[[side+'rho20',String(m.density_kg_m3)]]:[]))}}
const demo:PairSpec={geometry:{R:.05,B:.025,h:.002,nt:24,nz:6,pattern:'patch'},conditions:{T:70,rpm:900,tilt:0,traction:.25,swirl:.25,feed:0,drain:0,feedAngle:0},materials:[
 {name:'A · учебный',source:'Учебные коэффициенты v0.5',evidence:'demonstration',a:{T:20,tau:250,K:40,n:.55},b:{T:80,tau:80,K:15,n:.65},rho20:900,beta:.0006,tRec:60,kBreak:.002,residual:.5},
 {name:'B · учебный',source:'Учебные коэффициенты v0.5',evidence:'demonstration',a:{T:20,tau:100,K:20,n:.55},b:{T:80,tau:30,K:8,n:.65},rho20:900,beta:.0006,tRec:60,kBreak:.002,residual:.5}]};
function draftFromSpec(s:PairSpec,geometrySource:string):Draft{
 const g=s.geometry,c=s.conditions;const d:Draft={geometrySource,R:String(g.R*1000),B:String(g.B*1000),h:String(g.h*1000),nt:String(g.nt),nz:String(g.nz),pattern:g.pattern,T:String(c.T),rpm:String(c.rpm),tilt:String(c.tilt*180/Math.PI),traction:String(c.traction),swirl:String(c.swirl),feed:String(c.feed*1000),drain:String(c.drain*1000),feedAngle:String(c.feedAngle*180/Math.PI),evidence:s.materials.every(m=>m.evidence==='demonstration')?'demonstration':'user_data'};
 s.materials.forEach((m,i)=>{const a=i?'B':'A';d['name'+a]=m.name;d['source'+a]=m.source;for(const k of ['rho20','beta','tRec','kBreak','residual'] as const)d[a+k]=String(m[k]);for(const x of ['a','b'] as const)for(const k of ['T','tau','K','n'] as const)d[a+x+k]=String(m[x][k])});
 return d;
}
function compile(d:Draft):PairSpec{
 checkL2(d);
 if(!d.geometrySource?.trim())throw Error('Укажите источник внутреннего радиуса, длины и толщины слоя.');
 const v=(k:string)=>parseNumber(d[k],k),p=(side:'A'|'B'):GreaseProfile=>({name:d['name'+side]??'',source:d['source'+side]??'',evidence:d.evidence==='demonstration'?'demonstration':'user_data',a:{T:v(side+'aT'),tau:v(side+'atau'),K:v(side+'aK'),n:v(side+'an')},b:{T:v(side+'bT'),tau:v(side+'btau'),K:v(side+'bK'),n:v(side+'bn')},rho20:v(side+'rho20'),beta:v(side+'beta'),tRec:v(side+'tRec'),kBreak:v(side+'kBreak'),residual:v(side+'residual')});
 return api.settings({geometry:{R:v('R')/1000,B:v('B')/1000,h:v('h')/1000,nt:v('nt'),nz:v('nz'),pattern:d.pattern},conditions:{T:v('T'),rpm:v('rpm'),tilt:v('tilt')*Math.PI/180,traction:v('traction'),swirl:v('swirl'),feed:v('feed')/1000,drain:v('drain')/1000,feedAngle:v('feedAngle')*Math.PI/180},materials:[p('A'),p('B')]});
}
function sampleHistory(r:PairResult):History{const [a,b]=r.results;return {time_s:a.time_s,mass_g:[a.mass_kg*1000,b.mass_kg*1000],mean_mm:[a.mean_thickness_mm,b.mean_thickness_mm],structure:[a.structure,b.structure]}}
function HistoryChart({history}:{history:History[]}){
 const first=history[0]?.time_s??0,last=history.at(-1)?.time_s??0,dt=Math.max(1e-8,last-first),max=Math.max(.001,...history.flatMap(h=>h.mean_mm));
 return <div className="gl-chart"><h3>Средняя толщина во времени</h3><svg viewBox="0 0 640 160" aria-label="История средней толщины A/B" role="img"><path d="M48 14V130H620" fill="none" stroke="#718096"/>{[0,1].map(i=><polyline key={i} points={history.map(h=>(48+(h.time_s-first)/dt*572)+','+(130-h.mean_mm[i]/max*110)).join(' ')} stroke={i?'#b76422':'#087e87'} strokeWidth="2.5" fill="none"/>)}<text x="5" y="16" fontSize="11">{fmt(max,3)} мм</text><text x="48" y="149" fontSize="11">{fmt(first,3)} с</text><text x="566" y="149" fontSize="11">{fmt(last,3)} с</text></svg><p><span className="gl-a">A</span> · <span className="gl-b">B</span> · последние {history.length} физических отсчётов</p></div>
}
function ContextFacts({context:c}:{context:StudyContext}){return <div className="gl-context" data-testid="gl-host-context"><div><small>Подшипник</small><b>{c.node.designation||(c.node.bore_mm!=null?'Ручные размеры':'Не выбран')}</b><span>{fmt(c.node.bore_mm)} × {fmt(c.node.outer_mm)} × {fmt(c.node.width_mm)} мм ({c.node.width_kind})</span></div><div><small>Корпус</small><b>{c.node.housing||'Без корпуса / не задан'}</b><span>Свободный Vb: {fmt(c.node.bearing_free_cm3)} см³</span></div><div><small>Смазка A</small><b>{c.material.name||'Не выбрана'}</b><span>NLGI {c.material.nlgi??'—'} · ρ {fmt(c.material.density_kg_m3)} кг/м³</span></div><div><small>Режим</small><b>{fmt(c.operating.rpm)} об/мин</b><span>{fmt(c.operating.temperature_C)} °C</span></div></div>}
function Experiment({context:c,second,active,download,bank,onActivity,onHelp}:{context:StudyContext;onHelp:()=>void;second:Material|null;active:boolean;bank:FitBank;download:(name:string,data:string,mime:string)=>void;onActivity:(v:{running:boolean;storageBusy:boolean})=>void}){
 const [draft,setDraft]=useState<Draft>(()=>initial(c,second)),[r,setR]=useState<PairResult|null>(null),[history,setHistory]=useState<History[]>([]),[loaded,setLoaded]=useState<Observation|null>(null),[status,setStatus]=useState('empty'),[busy,setBusy]=useState(false),[problem,setProblem]=useState<InputProblem|null>(null),[speed,setSpeed]=useState(80),[name,setName]=useState(''),[entries,setEntries]=useState<RecordEntry[]>([]),[storedDigest,setStoredDigest]=useState(''),[storageBusy,setStorageBusy]=useState(false),[advanced,setAdvanced]=useState(false);
 const setError=(e:unknown)=>setProblem(asProblem(e));
 const saveLock=useRef(false),pendingWrite=useRef<ObservationWrite|null>(null);
 const [storageError,setStorageError]=useState('');
 const client=useRef<GreaseStudyClient|null>(null),running=useRef(false),pending=useRef(false),alive=useRef(true),timer=useRef<ReturnType<typeof setTimeout>|null>(null),delay=useRef(80);
 function terminate(){running.current=false;if(timer.current!=null)clearTimeout(timer.current);timer.current=null;const w=client.current;client.current=null;w?.close();pending.current=false}
 useEffect(()=>{alive.current=true;return()=>{alive.current=false;terminate()}},[]);
 useEffect(()=>{delay.current=speed},[speed]);
 useEffect(()=>{if(!active){terminate();setBusy(false);setStatus(s=>s==='running'||s==='ready'||s==='paused'||s==='preparing'?'stopped':s)}else void refresh()},[active]);
 const lastContext=useRef({c,second});
 const [contextNotice,setContextNotice]=useState('');
 useEffect(()=>{onActivity({running:status==='running'||status==='preparing',storageBusy})},[status,storageBusy,onActivity]);
 useEffect(()=>{
  const previous=lastContext.current;lastContext.current={c,second};if(previous.c===c&&previous.second===second)return;
  // Never relabel an already computed field with a new context. Preserve
  // typed geometry and the unchanged material; clear only affected evidence.
  terminate();setBusy(false);setError('');
  if(!loaded){setR(null);setHistory([]);setStoredDigest('');setStatus('empty')}
  setDraft(old=>{
   if(old.evidence==='demonstration')return old;
   const next={...old};
   if(previous.c.operating.rpm!==c.operating.rpm)next.rpm=c.operating.rpm==null?'':String(c.operating.rpm);
   if(previous.c.operating.temperature_C!==c.operating.temperature_C)next.T=c.operating.temperature_C==null?'':String(c.operating.temperature_C);
   if(previous.second!==second){for(const k of Object.keys(next))if(k==='nameB'||k==='sourceB'||/^B(?:a|b|rho20|beta|tRec|kBreak|residual)/.test(k))delete next[k];Object.assign(next,Object.fromEntries(Object.entries(initial(c,second)).filter(([k])=>k==='nameB'||k==='sourceB'||k==='Brho20')))}
   return next
  });
  setContextNotice('Общий режим или B изменились. Прежний текущий опыт остановлен; сохранённые снимки не изменены. Введённая геометрия и независимые данные оставлены. Для рабочего опыта требуется новая подготовка; учебный цилиндр сохраняет собственные параметры.');
 },[c,second]);
 function invalidate(next:Draft){terminate();setContextNotice('');setDraft(next);setR(null);setLoaded(null);setHistory([]);setStoredDigest('');setStatus('empty');setBusy(false);setError('')}
 function edit(k:string,v:string){
  const next={...draft,[k]:v};
  const side=/^[AB][ab](T|tau|K|n)$/.test(k)?k[0]:/^name[AB]$/.test(k)?k.at(-1):null;
  if(side&&draft['source'+side]?.startsWith('HB CSV:'))next['source'+side]=manualOrigin('реология '+side+'; набор HB изменён вручную');
  if(['R','B','h'].includes(k)&&draft.evidence!=='demonstration')next.geometrySource=manualOrigin('внутренняя геометрия и начальный слой');
  invalidate(next);
 }
 function applyFits(side:FitSide){
  try{
   if(draft.evidence==='demonstration')throw Error('Сначала выберите ввод измеренных параметров, чтобы не смешать учебные и измеренные данные.');
   const a=bank[side].a,b=bank[side].b,mat=side==='A'?c.material:second;
   if(!a||!b||!mat||!sameMaterial(a.material,mat)||!sameMaterial(b.material,mat)||a.temperature_C>=b.temperature_C)throw Error('Нужны два набора для этой редакции материала; T₁ < T₂.');
   const next={...draft,['name'+side]:mat.name};
   for(const [slot,v] of [['a',a],['b',b]] as const){next[side+slot+'T']=String(v.temperature_C);next[side+slot+'tau']=String(v.fit.tau);next[side+slot+'K']=String(v.fit.K);next[side+slot+'n']=String(v.fit.n);}
   const info=(v:StoredFit)=>v.source+'; ID='+v.record.id+'; SHA256='+v.record.digest+'; T='+v.temperature_C+' C; gamma='+v.fit.gamma_min+'..'+v.fit.gamma_max+' 1/s; RMSE='+v.fit.rmse_Pa.toPrecision(4)+' Pa; N='+v.fit.points;
   next['source'+side]='HB CSV: '+info(a)+' | '+info(b)+'; прочие коэффициенты — ввод пользователя';
   if(next['source'+side].length>1000)throw Error('Сведения о двух наборах превышают лимит источника L2. Сократите текст протокола в новом наборе.');
   invalidate(next);setAdvanced(true);
  }catch(e){setError(e)}
 }
 function accept(v:PairResult,reset=false){setR(v);setHistory(old=>reset?[sampleHistory(v)]:[...old,sampleHistory(v)].slice(-120));setStoredDigest('')}
 async function prepare(){
  terminate();setError('');setBusy(true);setR(null);setLoaded(null);setHistory([]);setStoredDigest('');setStatus('preparing');
  let w:GreaseStudyClient|null=null;
  try{const spec=compile(draft);w=new GreaseStudyClient();client.current=w;pending.current=true;const v=await w.prepare(spec);if(!alive.current||client.current!==w)return;accept(v,true);setStatus('ready')}
  catch(e){if(!alive.current||(w&&client.current!==w))return;setError(e);setAdvanced(true);terminate();setStatus('error')}
  finally{if(alive.current&&(!w||client.current===w||client.current===null)){pending.current=false;setBusy(false)}}
 }
 async function tick(loop:boolean){
  const w=client.current;if(!w||pending.current)return;
  pending.current=true;setBusy(true);
  try{const v=await w.step(.025,80);if(!alive.current||client.current!==w)return;accept(v);setStatus(running.current?'running':'paused')}
  catch(e){if(alive.current&&client.current===w){setError(e);terminate();setStatus('error')}}
  finally{if(alive.current&&client.current===w){pending.current=false;setBusy(false);if(loop&&running.current){timer.current=setTimeout(()=>{timer.current=null;void tick(true)},delay.current)}}else if(alive.current&&client.current===null){setBusy(false)}}
 }
 function start(){if(!client.current||pending.current||running.current)return;running.current=true;setStatus('running');void tick(true)}
 function pause(){running.current=false;if(timer.current!=null)clearTimeout(timer.current);timer.current=null;setStatus('paused')}
 function stop(){terminate();setBusy(false);setStatus('stopped')}
 function observation():Observation|null{return loaded??(r?{schema:'tribolab.grease-observation',version:1,approved:false,context:c,material_b:second,geometry_source:draft.geometrySource,result:r,history}:null)}
 async function refresh(){try{const rows=await rpc<RecordEntry[]>('grease.study.list');if(alive.current)setEntries(rows)}catch(e){if(alive.current)setError(e)}}
 async function save(){
  const o=observation();if(!o||running.current||pending.current||saveLock.current||storageBusy)return;
  saveLock.current=true;setStorageBusy(true);setError('');setStorageError('');setStoredDigest('');
  try{
   const title=name.trim()||'Физический опыт A/B';
   // If read-back was impossible, repeat for the same snapshot with its
   // original UUID, not an unrelated new archive entry.
   const prior=pendingWrite.current;
   const request=prior&&prior.name===title&&observationKey(prior.observation)===observationKey(o)?prior:{id:observationId(),name:title,observation:o};
   pendingWrite.current=request;
   const v=await verifiedObservationSave(request);pendingWrite.current=null;
   if(alive.current){
    setEntries(old=>[v,...old.filter(x=>x.id!==v.id)]);
    setStoredDigest(v.digest);
    await refresh()
   }
  }catch(e){if(alive.current){setError(e);setStorageError(errorText(e)+' · сохранение не подтверждено; повтор для того же снимка не создаст новую запись.')}}
  finally{saveLock.current=false;if(alive.current)setStorageBusy(false)}
 }
 function showStored(v:Stored){terminate();setLoaded(v.observation);setR(v.observation.result);setHistory(v.observation.history);setStoredDigest(v.digest);setStatus('historical');setBusy(false)}
 async function load(id:string){setStorageBusy(true);setError('');try{const v=await rpc<Stored>('grease.study.load',{id});if(alive.current)showStored(v)}catch(e){if(alive.current)setError(e)}finally{if(alive.current)setStorageBusy(false)}}
 async function importFile(f:File){if(f.size>256*1024){setError('Файл опыта превышает 256 КиБ');return}setStorageBusy(true);setError('');try{const v=await rpc<Stored>('grease.study.inspect',{observation:JSON.parse(await f.text())});if(alive.current)showStored(v)}catch(e){if(alive.current)setError(e)}finally{if(alive.current)setStorageBusy(false)}}
 const ready=!!client.current&&['ready','running','paused'].includes(status);
 const cannotEdit=status==='running'||busy||storageBusy;
 const field=(k:string,label:string,text=false)=><label className="field" key={k}><span>{label}</span><input aria-label={label} data-gl-field={k} aria-invalid={problem?.field===k} inputMode={text?'text':'decimal'} value={draft[k]??''} maxLength={text?1000:60} disabled={cannotEdit} onChange={e=>edit(k,e.target.value)}/><FieldGuide group="l2" field={k.startsWith('name')?'name':k.startsWith('source')?'source':/^[AB](aT|bT|atau|btau|aK|bK|an|bn|rho20|beta|tRec|kBreak|residual)$/.test(k)?k.slice(1):k}/></label>;
 const shownContext=loaded?.context??c;
 const top=r?Math.max(.000001,.1*r.spec.geometry.R*1000):1;
 return <div data-testid="gl-experiment" data-gl-work-busy={busy||storageBusy||status==='running'||status==='preparing'} data-gl-form data-state={status} data-time={r?.results[0].time_s??''}>
 <section className="panel"><div className="sectionhead"><h2>Физический эксперимент A/B · L2</h2><span className="tag">{draft.evidence==='demonstration'?'Учебные параметры':'Ввод исследователя'}</span></div>
 <p className="notice">Прикреплённый тонкий слой на цилиндре; учебные коэффициенты не относятся к выбранным каталожным смазкам. Фиксированная T, заданные тяга, вращение массы, подача и отвод. Это не течение внутри реального подшипника и не CFD. R, B и h не выводятся из габаритов, NLGI не определяет HB.</p>
 <div className="actions"><button type="button" disabled={cannotEdit} data-testid="gl-demo" onClick={()=>{invalidate(draftFromSpec(demo,'Учебный цилиндр v0.5, не OEM'));setAdvanced(false)}}>Открыть учебный опыт</button><button type="button" disabled={cannotEdit||draft.evidence!=='demonstration'} onClick={()=>{try{const s=compile(draft);s.materials[1]={...structuredClone(s.materials[0]),name:'B · контроль A'};invalidate(draftFromSpec(s,draft.geometrySource))}catch(e){setError(e)}}}>Контроль: одинаковые A/B</button><button type="button" disabled={cannotEdit} onClick={()=>{invalidate(initial(c,second));setAdvanced(true)}}>Ввод измеренных параметров</button><button type="button" className="quick-text-link" data-testid="gl-help-open-L2" onClick={onHelp}>Как заполнить L2 ↗</button></div>
 {contextNotice&&<p className="notice" data-testid="gl-l2-context-change">{contextNotice}</p>}
 {loaded&&<div className="notice">Открыт архивный снимок, не продолжение вычисления. Контекст сохранённого эксперимента:<ContextFacts context={shownContext}/><p>Источник геометрии: {loaded.geometry_source}</p></div>}
 <div className="gl-experiment-summary"><div><small>Расчётная область</small><b>{draft.R||'—'} × {draft.B||'—'} мм</b></div><div><small>Режим</small><b>{draft.rpm||'—'} об/мин · {draft.T||'—'} °C</b></div><div><small>Образцы</small><b>{draft.nameA||'A не задан'} / {draft.nameB||'B не задан'}</b></div><button type="button" data-testid="gl-advanced" aria-pressed={advanced} onClick={()=>setAdvanced(v=>!v)}>{advanced?'Скрыть инженерные параметры':'Инженерные параметры'}</button></div>
 {(['A','B'] as const).some(side=>bank[side].a||bank[side].b)&&<div className="gl-source"><p>Реологические наборы из текущего реометра. Переносится HB при двух температурах; остальные коэффициенты вводятся отдельно.</p><div className="actions">{(['A','B'] as const).map(side=><button key={side} type="button" data-testid={'gl-apply-fits-'+side} disabled={cannotEdit||draft.evidence==='demonstration'||!bank[side].a||!bank[side].b} onClick={()=>applyFits(side)}>Внести наборы {side}</button>)}</div><p className="muted">L2 не проверяет всю локальную область скоростей сдвига относительно измеренного диапазона. Перенос не подтверждает применимость за его пределами.</p></div>}
 <fieldset hidden={!advanced} disabled={cannotEdit}><h3>Общие условия и расчётная область</h3><div className="fields">{commonFields.map(([k,l])=>field(k,l))}</div><p className="muted" data-testid="gl-geometry-provenance">{draft.geometrySource}</p>
 <p>Детализация · ячеек на образец</p><div className="actions">{[[24,6],[40,10],[64,16]].map(([nt,nz])=><button type="button" key={nt} aria-pressed={draft.nt===String(nt)&&draft.nz===String(nz)} onClick={()=>invalidate({...draft,nt:String(nt),nz:String(nz)})}>{nt*nz}</button>)}{['patch','uniform'].map(k=><button type="button" key={k} aria-pressed={draft.pattern===k} onClick={()=>edit('pattern',k)}>{k==='patch'?'Локальная заправка':'Равномерный слой'}</button>)}</div>
 <div className="gl-pair">{(['A','B'] as const).map(s=><article key={s} className="gl-sample"><h3>Образец {s}</h3>{field('name'+s,'Название образца '+s,true)}<p className="muted" data-testid={'gl-rheology-provenance-'+s}>{draft['source'+s]}</p><div className="fields">{profileFields.map(([k,l])=>field(s+k,s+' · '+l))}</div></article>)}</div></fieldset>
 <div className="actions"><button type="button" className="primary" data-testid="gl-prepare" disabled={cannotEdit} onClick={()=>void prepare()}>Подготовить опыт</button><button type="button" data-testid="gl-step" disabled={!ready||busy||status==='running'||storageBusy} onClick={()=>void tick(false)}>Один шаг 0,025 с</button><button type="button" data-testid="gl-start" disabled={!ready||busy||status==='running'||storageBusy} onClick={start}>Запуск</button><button type="button" data-testid="gl-pause" disabled={status!=='running'} onClick={pause}>Пауза</button><button type="button" data-testid="gl-stop" disabled={!ready&&status!=='preparing'} onClick={stop}>Остановить</button></div>
 <div className="actions"><span>Темп отображения:</span>{[[250,'Медленно'],[80,'Обычный'],[20,'Быстрее']].map(([v,l])=><button type="button" key={v} aria-pressed={speed===v} onClick={()=>setSpeed(Number(v))}>{l}</button>)}</div><p data-testid="gl-clock">Физическое время: {fmt(r?.results[0].time_s??0,4)} с · {({empty:'Подготовьте опыт',preparing:'Подготовка',ready:'Готов',running:'Вычисление',paused:'Пауза',stopped:'Остановлен; последнее наблюдение сохранено на экране',error:'Ошибка',historical:'Архивный снимок'} as Record<string,string>)[status]}</p>
 <InputErrorNotice problem={problem} testId="gl-error" onHelp={onHelp}/></section>
 {r&&<section className="panel" data-testid="gl-observation"><div className="sectionhead"><h2>Распределение слоя</h2><span className="tag">Не утверждено · {r.model}</span></div>{active&&<PairScene result={r} top={top}/>}<p>Общая фиксированная шкала обеих сцен: 0 … {fmt(top)} мм (предел модели 0,1R).</p><ScaleLegend top={top}/>
 <div className="gl-pair">{r.results.map((s,i)=><article className="gl-sample" key={i} data-testid={'gl-sample-'+i}><h3>{i?'B':'A'} · {s.name}</h3><FieldMap result={r} sample={s} top={top}/><div className="gl-kpis"><div><small>Масса</small><b data-testid={'gl-mass-'+i}>{fmt(s.mass_kg*1000,5)} г</b></div><div><small>Средняя толщина</small><b>{fmt(s.mean_thickness_mm,5)} мм</b></div><div><small>Структура</small><b>{fmt(s.structure*100,3)}%</b></div></div><p>ρ {fmt(s.density_kg_m3)} кг/м³ · τy {fmt(s.yield_Pa)} Па · T {fmt(s.temperature_C)} °C</p><p>Подано {fmt(s.feed_kg*1000,6)} г · отведено {fmt(s.drain_kg*1000,6)} г · <span data-testid={'gl-balance-'+i}>невязка массы {s.balance_error_kg.toExponential(3)} кг</span></p><p>Нижняя доля массы {fmt(s.lower_mass_fraction*100,3)}% · первая осевая половина {fmt(s.first_half_mass_fraction*100,3)}%</p><small>{s.source} · {s.evidence==='demonstration'?'учебные':'ввод пользователя'}</small></article>)}</div>
 <HistoryChart history={history}/><p className="muted">Потоки определяются градиентом приближённого давления, тяжестью и заданной тягой; уменьшение структуры связано со сдвигом, восстановление — с заданным временем релаксации. Маслоотделение, тепловой баланс и контактная кинематика здесь не вычисляются.</p></section>}
 <section className="panel"><h2>Наблюдения физической лаборатории</h2><p>Сохранение в существующей инженерной SQLite-базе, отдельный исследовательский формат. Архив P2 и паспорт не меняются. Сохранённые наблюдения и наборы реологии входят в общую резервную копию. Для обмена одним опытом также доступен отдельный JSON.</p><div className="actions"><label className="field"><span>Название наблюдения</span><input maxLength={100} value={name} onChange={e=>setName(e.target.value)}/></label><button type="button" data-testid="gl-save" disabled={!r||busy||status==='running'||storageBusy} onClick={()=>void save()}>Сохранить наблюдение</button><button type="button" data-testid="gl-export" disabled={!r||busy||status==='running'||storageBusy} onClick={()=>{const o=observation();if(o)download('tribolab-grease-observation.json',JSON.stringify(o,null,2),'application/json')}}>Экспорт JSON</button></div>
 {storageError&&<p role="alert" data-testid="gl-storage-error">{storageError}</p>}
 {storedDigest&&<p data-testid="gl-digest">SHA-256 снимка: {storedDigest}</p>}
 <label className="field"><span>Открыть JSON наблюдения (только чтение)</span><input type="file" accept=".json,application/json" aria-label="Импорт наблюдения" disabled={cannotEdit} onChange={e=>{const f=e.target.files?.[0];if(f)void importFile(f);e.target.value=''}}/></label><button type="button" disabled={storageBusy||cannotEdit} onClick={()=>void refresh()}>Обновить архив</button><div className="gl-archive">{entries.map(e=><div key={e.id} className="archive"><div><b>{e.name}</b><small>{e.created} · {e.digest.slice(0,12)}</small></div><button type="button" data-testid="gl-load" disabled={cannotEdit} onClick={()=>void load(e.id)}>Открыть</button></div>)}</div></section>
 </div>
}
type Props={context:StudyContext;catalog:Catalog|null;download:(name:string,data:string,mime:string)=>void;onBack:()=>void;onSaveReference:SaveQuickReference;renderGreaseForm:(v:Grease,set:(v:Grease)=>void)=>ReactNode};
const rawNumber=(n:number|null)=>n==null?'':String(n);
function modeNumber(raw:string,label:string,min:number,max:number):number|null{
 if(!raw.trim())return null;
 if(!/^[+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+)$/.test(raw.trim()))throw Error(label+': введите число без единиц, с точкой или запятой.');
 const n=Number(raw.trim().replace(',','.'));if(!Number.isFinite(n)||n<min||n>max)throw Error(label+': допустимый диапазон '+min+' … '+max+'.');return n;
}
export function GreaseLab({context:host,catalog,download,onBack,onSaveReference,renderGreaseForm}:Props){
 const [c,setContext]=useState(host),[tab,setTab]=useState<LabTab>('selection'),[compare,setCompare]=useState(false),[query,setQuery]=useState(''),[limit,setLimit]=useState(8),[second,setSecond]=useState<Material|null>(null),[choice,setChoice]=useState<{id:string;label:string;profile:Grease}|null>(null),[bank,setBank]=useState<FitBank>({A:{},B:{}}),[showSources,setShowSources]=useState(false);
 const [rpm,setRpm]=useState(rawNumber(host.operating.rpm)),[temperature,setTemperature]=useState(rawNumber(host.operating.temperature_C)),[modeErrors,setModeErrors]=useState<{field:'rpm'|'temperature';message:string}[]>([]),[modeNotice,setModeNotice]=useState(''),[aConfirmed,setAConfirmed]=useState(false);
 const [activity,setActivity]=useState({running:false,storageBusy:false}),[help,setHelp]=useState<HelpTopic|null>(null),[edit,setEdit]=useState<Grease|null>(null),[saving,setSaving]=useState(false),[bError,setBError]=useState(''),[teaching,setTeaching]=useState(false),[teachingNotice,setTeachingNotice]=useState('');
 const workRef=useRef<HTMLDivElement>(null),teachingReturn=useRef<{el:HTMLElement;x:number;y:number}|null>(null);
 const rpmRef=useRef<HTMLInputElement>(null),temperatureRef=useRef<HTMLInputElement>(null),bRef=useRef<HTMLInputElement>(null),resultsRef=useRef<HTMLHeadingElement>(null),toolsRef=useRef<HTMLElement>(null),toolContentRef=useRef<HTMLDivElement>(null),helpReturn=useRef<{el:HTMLElement|null;x:number;y:number}|null>(null);
 const norm=(s:string)=>s.toLocaleLowerCase('ru').replace(/\s+/gu,'').replace(/,/g,'.');
 const all=useMemo(()=>materialRows(catalog),[catalog]),matches=all.filter(x=>query.trim()&&norm(x.profile.name+' '+(x.meta?.aliases??[]).join(' ')).includes(norm(query)));
 // Numeric equality is intentional: alternate decimal notation is not a new regime.
 const changed=(raw:string,value:number|null,min:number,max:number)=>{try{return modeNumber(raw,'',min,max)!==value}catch{return true}};
 const dirty=changed(rpm,c.operating.rpm,-1e6,1e6)||changed(temperature,c.operating.temperature_C,-100,300);
 function focus(el:HTMLElement|null){if(!el)return;el.focus({preventScroll:true});el.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})}
 function openHelp(topic:HelpTopic){helpReturn.current={el:document.activeElement instanceof HTMLElement?document.activeElement:null,x:window.scrollX,y:window.scrollY};setHelp(topic)}
 function closeHelp(){const prev=helpReturn.current;setHelp(null);helpReturn.current=null;requestAnimationFrame(()=>{prev?.el?.focus({preventScroll:true});if(prev)window.scrollTo({left:prev.x,top:prev.y,behavior:'instant'})})}
 function openTeaching(el:HTMLElement){
  // Do not interrupt ongoing work, storage, replay, or a staged file read.
  if(saving||activity.running||activity.storageBusy||workRef.current?.querySelector('[data-gl-work-busy="true"]')){
   setTeachingNotice('Завершите текущую операцию или поставьте воспроизведение/опыт на паузу, затем откройте учебный пример. Рабочие данные не менялись.');return
  }
  teachingReturn.current={el,x:window.scrollX,y:window.scrollY};setTeachingNotice('');setTeaching(true);
 }
 function closeTeaching(){
  const prev=teachingReturn.current;setTeaching(false);teachingReturn.current=null;
  requestAnimationFrame(()=>{prev?.el.focus({preventScroll:true});if(prev)window.scrollTo({left:prev.x,top:prev.y,behavior:'instant'})})
 }
 function stopConfirmed(){return !activity.storageBusy&&(!activity.running||window.confirm('Активный L2 будет остановлен. Введённые параметры останутся, текущий результат потребует новой подготовки. Продолжить?'))}
 function applyMode(){
  const errors:typeof modeErrors=[];let n:number|null=null,T:number|null=null;
  try{n=modeNumber(rpm,'Обороты вала, об/мин',-1e6,1e6)}catch(e){errors.push({field:'rpm',message:errorText(e)})}
  try{T=modeNumber(temperature,'Рабочая температура, °C',-100,300)}catch(e){errors.push({field:'temperature',message:errorText(e)})}
  setModeErrors(errors);if(errors.length){focus(errors[0].field==='rpm'?rpmRef.current:temperatureRef.current);return}
  if(n===c.operating.rpm&&T===c.operating.temperature_C){setRpm(rawNumber(n));setTemperature(rawNumber(T));return}
  if(!stopConfirmed())return;
  const origin=(v:number|null,original:number|null)=>v==null?'не задано':v===original?'из калькулятора':'ручной ввод';
  const next=validateContext({...host,source:host.source.slice(0,90)+'; режим лаборатории: n — '+origin(n,host.operating.rpm)+'; T — '+origin(T,host.operating.temperature_C)+'; ручные значения не подтверждены измерением',operating:{...host.operating,rpm:n,temperature_C:T}});
  // Keep the exact material snapshots stable; only the explicitly applied
  // operating context changes. Do not write to the source calculator.
  setContext(n===host.operating.rpm&&T===host.operating.temperature_C?host:{...host,source:next.source,operating:next.operating});
  setRpm(rawNumber(n));setTemperature(rawNumber(T));setModeNotice('Общий режим A/B применён только в лаборатории. Текущие зависимые расчёты и привязка цикла сброшены; введённые параметры и архивные снимки сохранены. Сверьте режим в дополнительных инструментах.');
 }
 function convert(g:Grease){return contextFromHost({bearing:{designation:c.node.designation,family:c.node.family,bore_mm:c.node.bore_mm,outer_mm:c.node.outer_mm,width_mm:c.node.width_mm,width_kind:c.node.width_kind,reference:c.node.reference},grease:g,rpm:c.operating.rpm,temperature_c:c.operating.temperature_C}).material}
 function chooseB(x:{id:string;label:string;profile:Grease},confirmed=false){
  if(!confirmed&&!stopConfirmed())return;
  try{const material=convert(x.profile);setSecond(material);setChoice(x);setBank(old=>({...old,B:{}}));setQuery('');setEdit(null);setBError('');setCompare(true);setTab('selection');setModeNotice('B выбрана заново. Прежнее заключение о замене и наборы B не переносятся; архивные записи сохранены.')}catch(e){setBError('Карточка недоступна для оценки: '+errorText(e))}
 }
 function clearB(){if(!stopConfirmed())return;setSecond(null);setChoice(null);setBank(old=>({...old,B:{}}));setCompare(false);setQuery('');setEdit(null);setModeNotice('B снята; прежнее заключение и привязки B не используются.')}
 async function saveB(){
  if(!edit||saving||greaseIssue(edit)||!stopConfirmed())return;
  setSaving(true);setBError('');
  try{convert(edit);const row=await onSaveReference('grease',edit);chooseB({id:row.id,label:'Моя ревизия · '+row.created.slice(0,10),profile:row.data as Grease},true)}catch(e){setBError(errorText(e))}
  finally{setSaving(false)}
 }
 function showAssessment(pair:boolean){setCompare(pair);setTab('selection');requestAnimationFrame(()=>focus(pair&&!second?bRef.current:resultsRef.current))}
 const originLabel=(v:number|null,original:number|null,raw:string,min:number,max:number)=>changed(raw,v,min,max)?'Ручной ввод · не применён':v==null?'Не задано':v===original?'Из калькулятора':'Ручной ввод';
 const canChange=!saving&&!activity.storageBusy;
 const [showLabContext,setShowLabContext]=useState(false);
 const [showExamples,setShowExamples]=useState(false);
 function toggleLabContext(){
  if(showLabContext){setShowLabContext(false);return}
  setShowLabContext(true);
  requestAnimationFrame(()=>focus(modeErrors[0]?.field==='temperature'?temperatureRef.current:rpmRef.current));
 }
 function chooseTool(next:LabTab){setTab(next);setShowLabContext(false);requestAnimationFrame(()=>{if(next==='selection')focus(resultsRef.current);else{const el=toolContentRef.current;el?.focus({preventScroll:true});el?.scrollIntoView({block:'start',inline:'nearest',behavior:'instant'})}})}
 const toolTabs:readonly [LabTab,string][]=[['selection','Подбор и сравнение'],['practical','Практические расчёты'],['readiness','Карта готовности свойств'],['published','Научные профили'],['temperature-data','Вязкость и температура'],['thermal-data','Теплофизика и старение'],['rest-recovery','Остановка и восстановление'],['rheo','Реометр'],['pen','Пенетрометр'],['other','Физические расчёты'],['cycle','Рабочие циклы'],['L2','Интерактивная физика'],['report','Инженерный отчёт']];
 const toolButton=([k,label]:readonly [LabTab,string])=><button type="button" key={k} aria-pressed={tab===k} data-testid={k==='L2'?'gl-mode-L2':k==='selection'?'gl-mode-L1':k==='practical'?'gl-mode-practical':k==='readiness'?'gl-mode-readiness':k==='published'?'gl-mode-published':k==='temperature-data'?'gl-mode-temperature-data':k==='thermal-data'?'gl-mode-thermal-data':k==='rest-recovery'?'gl-mode-rest-recovery':undefined} onClick={()=>chooseTool(k)}>{label}</button>;
 const navigation=<section ref={toolsRef} tabIndex={-1} className="panel gl-extra dev7-lab-tools dev9-lab-tools" data-testid="gl-extra-tools"><div className="sectionhead"><h2>Задача лаборатории</h2><button type="button" className="quick-text-link" data-testid="dev110-lab-hints" aria-pressed={showExamples} onClick={()=>setShowExamples(v=>!v)}>{showExamples?'Скрыть учебные примеры':'Показать учебные примеры'}</button></div><div className="dev7-lab-groups"><div><h3>Паспортное сравнение</h3><div className="actions gl-subtabs">{[toolTabs[0],toolTabs[2]].map(toolButton)}</div></div><div><h3>Обработка измерений</h3><div className="actions gl-subtabs">{toolTabs.slice(7,9).map(toolButton)}</div></div><div><h3>Физические расчёты</h3><div className="actions gl-subtabs">{[toolTabs[1],...toolTabs.slice(9,12)].map(toolButton)}</div></div><div><h3>Свойства и источники</h3><div className="actions gl-subtabs">{toolTabs.slice(3,7).map(toolButton)}</div></div><div><h3>Отчёт</h3><div className="actions gl-subtabs">{toolTabs.slice(12).map(toolButton)}</div><button type="button" className="quick-text-link" data-testid="gl-mode-L3" aria-pressed={tab==='L3'} onClick={()=>chooseTool('L3')}>Условия CFD · недоступен</button></div></div><div className="actions dev112-lab-support" aria-label="Общие учебные материалы"><button type="button" data-testid="gl-teach-open" onClick={e=>openTeaching(e.currentTarget)}>Открыть заполненный пример</button><button type="button" className="quick-text-link" data-testid="gl-teach-help" onClick={()=>openHelp('teaching')}>Как пройти пример ↗</button><button type="button" onClick={()=>openHelp('route')}>Справка A/B ↗</button></div>{teachingNotice&&<p role="status" className="notice" data-testid="gl-teach-blocked">{teachingNotice}</p>}</section>;

 return <div ref={workRef} className="grease-lab dev110-lab dev13-lab" data-examples={showExamples} data-testid="grease-lab"><section className="panel dev7-lab-header"><div className="sectionhead"><h2>Лаборатория смазки</h2><button type="button" data-testid="gl-back" onClick={onBack}>К исходному расчёту</button></div></section>{navigation}<div ref={toolContentRef} tabIndex={-1} className="dev71-lab-content dev112-lab-content" data-testid="dev71-lab-content" data-active-tool={tab}><section className={"panel gl-hero gl-ab-workspace dev112-context"+(tab!=='selection'&&!showLabContext?' dev72-context-compact':'')} data-testid="gl-ab-workspace">
 <div className="sectionhead"><h2>Образцы и общий режим</h2>{tab!=='selection'&&<div className="actions dev112-context-actions"><button type="button" className="quick-text-link" onClick={()=>focus(toolsRef.current)}>← К задачам лаборатории</button><button type="button" data-testid="dev7-lab-context-toggle" aria-expanded={showLabContext} aria-controls="gl-host-context-panel" onClick={toggleLabContext}>{showLabContext?'Свернуть ввод':'Уточнить образцы и режим'}</button></div>}</div>
 {tab!=='selection'&&<div className="dev112-context-facts" data-testid="dev112-context-facts"><div className="dev112-context-identity"><span><b>Узел:</b> {c.node.designation||(c.node.bore_mm!=null?'Ручные размеры':'Не выбран')} · {c.node.housing||'без корпуса'}</span><span><b>A:</b> {c.material.name||'не выбрана'} · <b>B:</b> {second?.name||'не выбрана'}</span></div><div className={dirty?'dev77-lab-applied pending':'dev77-lab-applied'} data-testid="gl-tool-mode-status" data-pending={String(dirty)} role="status"><b>Применённый общий режим:</b> {fmt(c.operating.rpm)} об/мин · {fmt(c.operating.temperature_C)} °C{dirty&&<strong> · Новый ввод не применён</strong>}</div></div>}
 <div id="gl-host-context-panel" data-testid="gl-host-context" hidden={tab!=='selection'&&!showLabContext}><div className="gl-ab-node"><div><small>Подшипник</small><b>{c.node.designation||(c.node.bore_mm!=null?'Ручные размеры':'Не выбран')}</b><span>{fmt(c.node.bore_mm)} × {fmt(c.node.outer_mm)} × {fmt(c.node.width_mm)} мм ({c.node.width_kind})</span></div><div><small>Корпус</small><b>{c.node.housing||'Без корпуса / не задан'}</b><span>Свободный Vb: {fmt(c.node.bearing_free_cm3)} см³</span></div></div>
 <div className="actions"><button type="button" className="quick-text-link" aria-pressed={showSources} onClick={()=>setShowSources(v=>!v)}>{showSources?'Скрыть источники узла':'Источники и привязка узла →'}</button><button type="button" className="quick-text-link" onClick={()=>openHelp('node')}>Как сверить узел ↗</button></div>
 {showSources&&<div className="gl-source"><p>Редакция / привязка: {c.source_revision||'черновик'}</p><p>Подшипник: {c.node.reference||'источник не указан'}</p><p>Корпус: {c.node.housing_reference||'источник не указан'}</p><p data-testid="gl-mode-provenance">Режим: n — {c.operating.rpm==null?'не задано':c.operating.rpm===host.operating.rpm?'из калькулятора':'ручной ввод, не подтверждён'}; T — {c.operating.temperature_C==null?'не задано':c.operating.temperature_C===host.operating.temperature_C?'из калькулятора':'ручной ввод, не подтверждён'}.</p></div>}
 <h3>Общий рабочий режим A/B</h3><div className="gl-ab-mode" data-testid="gl-common-mode">
 <div className="gl-ab-field"><label htmlFor="gl-mode-rpm"><b>Обороты вала, об/мин</b></label><span className="tag" data-testid="gl-rpm-origin">{originLabel(c.operating.rpm,host.operating.rpm,rpm,-1e6,1e6)}</span><input id="gl-mode-rpm" ref={rpmRef} aria-label="Обороты вала, об/мин" aria-describedby="gl-rpm-hint" aria-invalid={modeErrors.some(e=>e.field==='rpm')} inputMode="decimal" value={rpm} maxLength={60} onChange={e=>{setRpm(e.target.value);setModeErrors(old=>old.filter(x=>x.field!=='rpm'))}}/><small id="gl-rpm-hint">Где взять: тахометр на этом валу или данные привода с учётом передачи.</small><button type="button" className="quick-text-link" onClick={()=>openHelp('rpm')}>Как заполнить обороты ↗</button></div>
 <div className="gl-ab-field"><label htmlFor="gl-mode-temp"><b>Рабочая температура узла, °C</b></label><span className="tag" data-testid="gl-temperature-origin">{originLabel(c.operating.temperature_C,host.operating.temperature_C,temperature,-100,300)}</span><input id="gl-mode-temp" ref={temperatureRef} aria-label="Рабочая температура узла, °C" aria-describedby="gl-temp-hint" aria-invalid={modeErrors.some(e=>e.field==='temperature')} inputMode="decimal" value={temperature} maxLength={60} onChange={e=>{setTemperature(e.target.value);setModeErrors(old=>old.filter(x=>x.field!=='temperature'))}}/><small id="gl-temp-hint">Где взять: рабочий замер и место измерения. Корпус — не внутренняя температура.</small><button type="button" className="quick-text-link" onClick={()=>openHelp('temperature')}>Как заполнить температуру ↗</button></div></div>
 {modeErrors.length>0&&<div role="alert" className="notice" data-testid="gl-mode-errors"><b>Исправьте ввод режима</b>{modeErrors.map(e=><p key={e.field}><button type="button" className="quick-text-link" onClick={()=>focus(e.field==='rpm'?rpmRef.current:temperatureRef.current)}>{e.message}</button></p>)}</div>}
 <div className="actions"><button type="button" className="primary" data-testid="gl-apply-mode" disabled={!canChange||!dirty} onClick={applyMode}>Применить режим</button><span data-testid="gl-applied-mode" className="muted">Применено: {fmt(c.operating.rpm)} об/мин · {fmt(c.operating.temperature_C)} °C</span></div>
 {dirty&&<p className="notice" data-testid="gl-mode-pending">Новый ввод ещё не применён. Результаты относятся к указанному применённому режиму.</p>}
 <div className="gl-pair gl-ab-materials"><article className="gl-sample" data-testid="gl-card-A"><h3>A · Смазка из калькулятора</h3><b>{c.material.name||'Не выбрана'}</b><MaterialSource key={c.material.reference} reference={c.material.reference}/><label className="confirm"><input type="checkbox" checked={aConfirmed} disabled={!c.material.name.trim()} onChange={e=>setAConfirmed(e.target.checked)}/>Подтверждаю, что эта смазка применяется на узле</label><small>{aConfirmed?'Отметка сверки в сеансе; не подтверждение пригодности и не утверждение в отчёте.':'Фактическая заправка пока не подтверждена.'}</small></article>
 <article className="gl-sample" data-testid="gl-card-B"><h3>B · Возможная замена</h3>{choice&&second?<div data-testid="gl-selected-B"><b>{second.name}</b><p className="muted">{choice.label} · {choice.id}</p><MaterialSource key={second.reference} reference={second.reference}/><div className="actions"><button type="button" disabled={!canChange} onClick={()=>setEdit(structuredClone(choice.profile))}>Уточнить B по паспорту</button><button type="button" disabled={!canChange} onClick={clearB}>Снять выбор B</button></div></div>:<p className="muted">Не нужна для проверки одной смазки.</p>}
 <label className="field"><span>Выбрать смазку B из общего каталога</span><input ref={bRef} aria-label="Поиск смазки B" value={query} onChange={e=>{setQuery(e.target.value);setLimit(8)}} placeholder="Точное название материала"/><small>Где взять: TDS марки и редакция, не похожее название.</small></label><button type="button" className="quick-text-link" onClick={()=>openHelp('B')}>Как выбрать B ↗</button>
 {matches.length>0&&<div className="gl-search gl-ab-search">{matches.slice(0,limit).map(x=>{const duplicate=matches.filter(y=>y.profile.name===x.profile.name&&y.label===x.label).length>1;return <div key={x.id} className="gl-ab-search-row"><button type="button" disabled={!canChange} onClick={()=>chooseB(x)}>{x.profile.name} · {x.label}{duplicate?' · '+x.id:''}</button><small>{x.id} · {briefMaterialSource(x.profile.reference)}</small></div>})}{matches.length>limit&&<button type="button" onClick={()=>setLimit(n=>n+20)}>Показать ещё ({matches.length-limit})</button>}</div>}
 {query.trim()&&!matches.length&&<p className="muted" data-testid="gl-B-empty">Совпадений нет. Точная марка не подменяется.</p>}
 <button type="button" disabled={!canChange||!!edit} onClick={()=>setEdit({...blankGrease(),name:query.trim()})}>Добавить по паспорту</button>
 {edit&&<div className="gl-source" data-testid="gl-B-editor"><h4>Новая ревизия в общем каталоге</h4><p>Вводите только данные точного паспорта. Неизвестные свойства оставьте пустыми.</p><fieldset disabled={saving}>{renderGreaseForm(edit,setEdit)}</fieldset>{greaseIssue(edit)&&<p className="muted">{greaseIssue(edit)}</p>}<div className="actions"><button type="button" className="primary" disabled={!canChange||!!greaseIssue(edit)} onClick={()=>void saveB()}>Сохранить ревизию и выбрать B</button><button type="button" disabled={saving} onClick={()=>setEdit(null)}>Отмена</button></div></div>}
 {bError&&<p role="alert" className="notice">{bError}</p>}</article></div></div>
 {tab==='selection'&&<div className="actions gl-ab-actions"><button type="button" className="primary" onClick={()=>showAssessment(false)}>Проверить текущую смазку</button><button type="button" className="primary" onClick={()=>showAssessment(true)}>Сравнить с заменой</button></div>}
 {modeNotice&&<p role="status" className="muted" data-testid="gl-context-notice">{modeNotice}</p>}
 </section>
 <MaterialTools context={c} second={second} compare={compare} tab={tab} navigation={null} resultHeadingRef={resultsRef} onHelp={openHelp} onModeFocus={()=>{setShowLabContext(true);requestAnimationFrame(()=>focus(c.operating.rpm==null?rpmRef.current:temperatureRef.current))}} onBFocus={()=>{setShowLabContext(true);requestAnimationFrame(()=>focus(bRef.current))}} onEditB={()=>{if(choice){setShowLabContext(true);setEdit(structuredClone(choice.profile));requestAnimationFrame(()=>focus(bRef.current))}}} download={download} bank={bank} onFit={(side,slot,e)=>setBank(old=>({...old,[side]:{...old[side],[slot]:e}}))} onGo={()=>chooseTool('L2')}/>
 <div hidden={tab!=='practical'}><PracticalTools context={c} second={second} catalog={catalog}/></div>
  <div hidden={tab!=='readiness'}><PropertyReadinessPanel context={c} second={second} catalog={catalog} onGo={chooseTool}/></div>
 <div hidden={tab!=='published'}><PublishedProfilesPanel workingTemperature={c.operating.temperature_C}/></div>
 <div hidden={tab!=='temperature-data'}><TemperatureObservationsPanel workingTemperature={c.operating.temperature_C}/></div>
 <div hidden={tab!=='thermal-data'}><ThermalProfilesPanel workingTemperature={c.operating.temperature_C}/></div>
 <div hidden={tab!=='rest-recovery'}><RestRecoveryPanel workingTemperature={c.operating.temperature_C}/></div>
 <div hidden={tab!=='L2'}><Experiment context={c} second={second} active={tab==='L2'} download={download} bank={bank} onActivity={setActivity} onHelp={()=>openHelp('L2')}/></div>
 {tab==='L3'&&<section className="panel"><h2>L3 · исследовательский CFD ещё недоступен</h2><p className="notice">Требуются проверенная расчётная полость BRep, сетка, кинематика колец и сепаратора, измеренная реология, граничные условия и независимые эталонные задачи. Модель L2 не заменяет эти данные.</p><p>Научный ориентир: Khan, Maccioni, Concli, WES 11 (2026), DOI <a href="https://doi.org/10.5194/wes-11-3427-2026" target="_blank" rel="noreferrer">10.5194/wes-11-3427-2026</a>. CFD не запускается из данного режима.</p></section>}
 </div>
 {help&&<ABHelpDialog topic={help} onClose={closeHelp}/>}
 {teaching&&<TeachingDemo download={download} onClose={closeTeaching}/>}</div>
}

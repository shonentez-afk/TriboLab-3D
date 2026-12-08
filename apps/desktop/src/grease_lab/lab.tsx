import {useEffect,useMemo,useRef,useState} from 'react';
import type {Catalog,Grease} from '../types';
import {materialRows} from '../quick_catalog_model';
import {rpc} from '../api';
import {contextFromHost} from './bridge';
import type {StudyContext,PairSpec,PairResult,GreaseProfile} from './bridge';
import api from './study_core.mjs';
import {GreaseStudyClient} from './client';
import {PairScene,FieldMap,ScaleLegend} from './field_view';
import {MaterialTools} from './material_tools';
import {sameMaterial} from './fit_evidence';
import type {FitBank,FitSide,FitSlot,StoredFit} from './fit_evidence';
type Material=StudyContext['material'];
type History={time_s:number;mass_g:[number,number];mean_mm:[number,number];structure:[number,number]};
type Observation={schema:'tribolab.grease-observation';version:1;approved:false;context:StudyContext;material_b:Material|null;geometry_source:string;result:PairResult;history:History[]};
type RecordEntry={id:string;name:string;created:string;digest:string};
type Stored={observation:Observation;digest:string};
type Draft=Record<string,string>;
const fmt=(n:number|null,digits=3)=>n==null?'Не задано':n.toLocaleString('ru-RU',{maximumFractionDigits:digits});
const errorText=(e:unknown)=>e instanceof Error?e.message:String(e);
const parseNumber=(v:string|undefined,label:string)=>{if(!v?.trim())throw Error('Не задано: '+label);const n=Number(v.replace(',','.'));if(!Number.isFinite(n))throw Error('Неверное число: '+label);return n};
const commonFields=[['R','Внутренний радиус слоя R, мм'],['B','Длина участка B, мм'],['h','Начальная толщина h, мм'],['T','Температура T, °C'],['rpm','Обороты (со знаком), об/мин'],['tilt','Наклон оси, °'],['traction','Тяга поверхности, Па/(об/мин)'],['swirl','Доля вращения массы, 0–1'],['feed','Подача, г/с'],['drain','Отвод, г/с'],['feedAngle','Азимут подачи, °']] as const;
const profileFields=[['aT','T₁, °C'],['atau','τy₁, Па'],['aK','K₁, Па·сⁿ'],['an','n₁'],['bT','T₂, °C'],['btau','τy₂, Па'],['bK','K₂, Па·сⁿ'],['bn','n₂'],['rho20','ρ при 20 °C, кг/м³'],['beta','β, 1/К'],['tRec','Восстановление структуры tRec, с'],['kBreak','kBreak, безразмерный'],['residual','Остаточная доля, 0–1']] as const;
function initial(c:StudyContext,second:Material|null):Draft{return {nameA:c.material.name,nameB:second?.name??'',sourceA:'',sourceB:'',T:c.operating.temperature_C==null?'':String(c.operating.temperature_C),rpm:c.operating.rpm==null?'':String(c.operating.rpm),geometrySource:'',nt:'24',nz:'6',pattern:'patch',evidence:'user_data',...Object.fromEntries(([['A',c.material],['B',second]] as const).flatMap(([side,m])=>m?.density_temperature_C===20&&m.density_kg_m3!=null?[[side+'rho20',String(m.density_kg_m3)]]:[]))}}
const demo:PairSpec={geometry:{R:.05,B:.025,h:.002,nt:24,nz:6,pattern:'patch'},conditions:{T:70,rpm:900,tilt:0,traction:.25,swirl:.25,feed:0,drain:0,feedAngle:0},materials:[
 {name:'A · учебный',source:'Учебные коэффициенты v0.5',evidence:'demonstration',a:{T:20,tau:250,K:40,n:.55},b:{T:80,tau:80,K:15,n:.65},rho20:900,beta:.0006,tRec:60,kBreak:.002,residual:.5},
 {name:'B · учебный',source:'Учебные коэффициенты v0.5',evidence:'demonstration',a:{T:20,tau:100,K:20,n:.55},b:{T:80,tau:30,K:8,n:.65},rho20:900,beta:.0006,tRec:60,kBreak:.002,residual:.5}]};
function draftFromSpec(s:PairSpec,geometrySource:string):Draft{
 const g=s.geometry,c=s.conditions;const d:Draft={geometrySource,R:String(g.R*1000),B:String(g.B*1000),h:String(g.h*1000),nt:String(g.nt),nz:String(g.nz),pattern:g.pattern,T:String(c.T),rpm:String(c.rpm),tilt:String(c.tilt*180/Math.PI),traction:String(c.traction),swirl:String(c.swirl),feed:String(c.feed*1000),drain:String(c.drain*1000),feedAngle:String(c.feedAngle*180/Math.PI),evidence:s.materials.every(m=>m.evidence==='demonstration')?'demonstration':'user_data'};
 s.materials.forEach((m,i)=>{const a=i?'B':'A';d['name'+a]=m.name;d['source'+a]=m.source;for(const k of ['rho20','beta','tRec','kBreak','residual'] as const)d[a+k]=String(m[k]);for(const x of ['a','b'] as const)for(const k of ['T','tau','K','n'] as const)d[a+x+k]=String(m[x][k])});
 return d;
}
function compile(d:Draft):PairSpec{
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
function Experiment({context:c,second,active,download,bank}:{context:StudyContext;second:Material|null;active:boolean;bank:FitBank;download:(name:string,data:string,mime:string)=>void}){
 const [draft,setDraft]=useState<Draft>(()=>initial(c,second)),[r,setR]=useState<PairResult|null>(null),[history,setHistory]=useState<History[]>([]),[loaded,setLoaded]=useState<Observation|null>(null),[status,setStatus]=useState('empty'),[busy,setBusy]=useState(false),[error,setError]=useState(''),[speed,setSpeed]=useState(80),[name,setName]=useState(''),[entries,setEntries]=useState<RecordEntry[]>([]),[storedDigest,setStoredDigest]=useState(''),[storageBusy,setStorageBusy]=useState(false),[advanced,setAdvanced]=useState(false);
 const client=useRef<GreaseStudyClient|null>(null),running=useRef(false),pending=useRef(false),alive=useRef(true),timer=useRef<ReturnType<typeof setTimeout>|null>(null),delay=useRef(80);
 function terminate(){running.current=false;if(timer.current!=null)clearTimeout(timer.current);timer.current=null;const w=client.current;client.current=null;w?.close();pending.current=false}
 useEffect(()=>{alive.current=true;return()=>{alive.current=false;terminate()}},[]);
 useEffect(()=>{delay.current=speed},[speed]);
 useEffect(()=>{if(!active){terminate();setBusy(false);setStatus(s=>s==='running'||s==='ready'||s==='paused'||s==='preparing'?'stopped':s)}else void refresh()},[active]);
 useEffect(()=>{terminate();setBusy(false);setR(null);setHistory([]);setLoaded(null);setStoredDigest('');setStatus('empty');setDraft(initial(c,second))},[c,second]);
 function invalidate(next:Draft){terminate();setDraft(next);setR(null);setLoaded(null);setHistory([]);setStoredDigest('');setStatus('empty');setBusy(false);setError('')}
 function edit(k:string,v:string){
  const next={...draft,[k]:v};
  const side=/^[AB][ab](T|tau|K|n)$/.test(k)?k[0]:/^name[AB]$/.test(k)?k.at(-1):null;
  if(side&&draft['source'+side]?.startsWith('HB CSV:'))next['source'+side]='';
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
   next['source'+side]='HB CSV: '+info(a)+' | '+info(b);
   if(next['source'+side].length>1000)throw Error('Сведения о двух наборах превышают лимит источника L2. Сократите текст протокола в новом наборе.');
   invalidate(next);setAdvanced(true);
  }catch(e){setError(errorText(e))}
 }
 function accept(v:PairResult,reset=false){setR(v);setHistory(old=>reset?[sampleHistory(v)]:[...old,sampleHistory(v)].slice(-120));setStoredDigest('')}
 async function prepare(){
  terminate();setError('');setBusy(true);setR(null);setLoaded(null);setHistory([]);setStoredDigest('');setStatus('preparing');
  let w:GreaseStudyClient|null=null;
  try{const spec=compile(draft);w=new GreaseStudyClient();client.current=w;pending.current=true;const v=await w.prepare(spec);if(!alive.current||client.current!==w)return;accept(v,true);setStatus('ready')}
  catch(e){if(!alive.current||(w&&client.current!==w))return;setError(errorText(e));setAdvanced(true);terminate();setStatus('error')}
  finally{if(alive.current&&(!w||client.current===w||client.current===null)){pending.current=false;setBusy(false)}}
 }
 async function tick(loop:boolean){
  const w=client.current;if(!w||pending.current)return;
  pending.current=true;setBusy(true);
  try{const v=await w.step(.025,80);if(!alive.current||client.current!==w)return;accept(v);setStatus(running.current?'running':'paused')}
  catch(e){if(alive.current&&client.current===w){setError(errorText(e));terminate();setStatus('error')}}
  finally{if(alive.current&&client.current===w){pending.current=false;setBusy(false);if(loop&&running.current){timer.current=setTimeout(()=>{timer.current=null;void tick(true)},delay.current)}}else if(alive.current&&client.current===null){setBusy(false)}}
 }
 function start(){if(!client.current||pending.current||running.current)return;running.current=true;setStatus('running');void tick(true)}
 function pause(){running.current=false;if(timer.current!=null)clearTimeout(timer.current);timer.current=null;setStatus('paused')}
 function stop(){terminate();setBusy(false);setStatus('stopped')}
 function observation():Observation|null{return loaded??(r?{schema:'tribolab.grease-observation',version:1,approved:false,context:c,material_b:second,geometry_source:draft.geometrySource,result:r,history}:null)}
 async function refresh(){try{const rows=await rpc<RecordEntry[]>('grease.study.list');if(alive.current)setEntries(rows)}catch(e){if(alive.current)setError(errorText(e))}}
 async function save(){const o=observation();if(!o||running.current||pending.current)return;setStorageBusy(true);try{const v=await rpc<RecordEntry>('grease.study.save',{name:name.trim()||'Физический опыт A/B',observation:o});if(alive.current){setStoredDigest(v.digest);await refresh()}}catch(e){if(alive.current)setError(errorText(e))}finally{if(alive.current)setStorageBusy(false)}}
 function showStored(v:Stored){terminate();setLoaded(v.observation);setR(v.observation.result);setHistory(v.observation.history);setStoredDigest(v.digest);setStatus('historical');setBusy(false)}
 async function load(id:string){setStorageBusy(true);setError('');try{const v=await rpc<Stored>('grease.study.load',{id});if(alive.current)showStored(v)}catch(e){if(alive.current)setError(errorText(e))}finally{if(alive.current)setStorageBusy(false)}}
 async function importFile(f:File){if(f.size>256*1024){setError('Файл опыта превышает 256 КиБ');return}setStorageBusy(true);setError('');try{const v=await rpc<Stored>('grease.study.inspect',{observation:JSON.parse(await f.text())});if(alive.current)showStored(v)}catch(e){if(alive.current)setError(errorText(e))}finally{if(alive.current)setStorageBusy(false)}}
 const ready=!!client.current&&['ready','running','paused'].includes(status);
 const cannotEdit=status==='running'||busy||storageBusy;
 const field=(k:string,label:string,text=false)=><label className="field" key={k}><span>{label}</span><input aria-label={label} inputMode={text?'text':'decimal'} value={draft[k]??''} maxLength={text?1000:60} disabled={cannotEdit} onChange={e=>edit(k,e.target.value)}/></label>;
 const shownContext=loaded?.context??c;
 const top=r?Math.max(.000001,.1*r.spec.geometry.R*1000):1;
 return <div data-testid="gl-experiment" data-state={status} data-time={r?.results[0].time_s??''}>
 <section className="panel"><div className="sectionhead"><h2>Физический эксперимент A/B · L2</h2><span className="tag">{draft.evidence==='demonstration'?'Учебные параметры':'Ввод исследователя'}</span></div>
 <p className="notice">Прикреплённый тонкий слой на цилиндре; учебные коэффициенты не относятся к выбранным каталожным смазкам. Фиксированная T, заданные тяга, вращение массы, подача и отвод. Это не течение внутри реального подшипника и не CFD. R, B и h не выводятся из габаритов, NLGI не определяет HB.</p>
 <div className="actions"><button type="button" disabled={cannotEdit} data-testid="gl-demo" onClick={()=>{invalidate(draftFromSpec(demo,'Учебный цилиндр v0.5, не OEM'));setAdvanced(false)}}>Открыть учебный опыт</button><button type="button" disabled={cannotEdit||draft.evidence!=='demonstration'} onClick={()=>{try{const s=compile(draft);s.materials[1]={...structuredClone(s.materials[0]),name:'B · контроль A'};invalidate(draftFromSpec(s,draft.geometrySource))}catch(e){setError(errorText(e))}}}>Контроль: одинаковые A/B</button><button type="button" disabled={cannotEdit} onClick={()=>{invalidate(initial(c,second));setAdvanced(true)}}>Ввод измеренных параметров</button></div>
 {loaded&&<div className="notice">Открыт архивный снимок, не продолжение вычисления. Контекст сохранённого эксперимента:<ContextFacts context={shownContext}/><p>Источник геометрии: {loaded.geometry_source}</p></div>}
 <div className="gl-experiment-summary"><div><small>Расчётная область</small><b>{draft.R||'—'} × {draft.B||'—'} мм</b></div><div><small>Режим</small><b>{draft.rpm||'—'} об/мин · {draft.T||'—'} °C</b></div><div><small>Образцы</small><b>{draft.nameA||'A не задан'} / {draft.nameB||'B не задан'}</b></div><button type="button" data-testid="gl-advanced" aria-pressed={advanced} onClick={()=>setAdvanced(v=>!v)}>{advanced?'Скрыть инженерные параметры':'Инженерные параметры'}</button></div>
 {(['A','B'] as const).some(side=>bank[side].a||bank[side].b)&&<div className="gl-source"><p>Реологические наборы из текущего реометра. Переносится HB при двух температурах; остальные коэффициенты вводятся отдельно.</p><div className="actions">{(['A','B'] as const).map(side=><button key={side} type="button" data-testid={'gl-apply-fits-'+side} disabled={cannotEdit||draft.evidence==='demonstration'||!bank[side].a||!bank[side].b} onClick={()=>applyFits(side)}>Внести наборы {side}</button>)}</div><p className="muted">L2 не проверяет всю локальную область скоростей сдвига относительно измеренного диапазона. Перенос не подтверждает применимость за его пределами.</p></div>}
 <fieldset hidden={!advanced} disabled={cannotEdit}><h3>Общие условия и расчётная область</h3><div className="fields">{commonFields.map(([k,l])=>field(k,l))}</div>{field('geometrySource','Источник внутренней геометрии и начального слоя',true)}
 <p>Детализация · ячеек на образец</p><div className="actions">{[[24,6],[40,10],[64,16]].map(([nt,nz])=><button type="button" key={nt} aria-pressed={draft.nt===String(nt)&&draft.nz===String(nz)} onClick={()=>invalidate({...draft,nt:String(nt),nz:String(nz)})}>{nt*nz}</button>)}{['patch','uniform'].map(k=><button type="button" key={k} aria-pressed={draft.pattern===k} onClick={()=>edit('pattern',k)}>{k==='patch'?'Локальная заправка':'Равномерный слой'}</button>)}</div>
 <div className="gl-pair">{(['A','B'] as const).map(s=><article key={s} className="gl-sample"><h3>Образец {s}</h3>{field('name'+s,'Название образца '+s,true)}{field('source'+s,'Источник реологии '+s,true)}<div className="fields">{profileFields.map(([k,l])=>field(s+k,s+' · '+l))}</div></article>)}</div></fieldset>
 <div className="actions"><button type="button" className="primary" data-testid="gl-prepare" disabled={cannotEdit} onClick={()=>void prepare()}>Подготовить опыт</button><button type="button" data-testid="gl-step" disabled={!ready||busy||status==='running'||storageBusy} onClick={()=>void tick(false)}>Один шаг 0,025 с</button><button type="button" data-testid="gl-start" disabled={!ready||busy||status==='running'||storageBusy} onClick={start}>Запуск</button><button type="button" data-testid="gl-pause" disabled={status!=='running'} onClick={pause}>Пауза</button><button type="button" data-testid="gl-stop" disabled={!ready&&status!=='preparing'} onClick={stop}>Остановить</button></div>
 <div className="actions"><span>Темп отображения:</span>{[[250,'Медленно'],[80,'Обычный'],[20,'Быстрее']].map(([v,l])=><button type="button" key={v} aria-pressed={speed===v} onClick={()=>setSpeed(Number(v))}>{l}</button>)}</div><p data-testid="gl-clock">Физическое время: {fmt(r?.results[0].time_s??0,4)} с · {({empty:'Подготовьте опыт',preparing:'Подготовка',ready:'Готов',running:'Вычисление',paused:'Пауза',stopped:'Остановлен; последнее наблюдение сохранено на экране',error:'Ошибка',historical:'Архивный снимок'} as Record<string,string>)[status]}</p>
 {error&&<p role="alert" className="notice" data-testid="gl-error">{error}</p>}</section>
 {r&&<section className="panel" data-testid="gl-observation"><div className="sectionhead"><h2>Распределение слоя</h2><span className="tag">Не утверждено · {r.model}</span></div>{active&&<PairScene result={r} top={top}/>}<p>Общая фиксированная шкала обеих сцен: 0 … {fmt(top)} мм (предел модели 0,1R).</p><ScaleLegend top={top}/>
 <div className="gl-pair">{r.results.map((s,i)=><article className="gl-sample" key={i} data-testid={'gl-sample-'+i}><h3>{i?'B':'A'} · {s.name}</h3><FieldMap result={r} sample={s} top={top}/><div className="gl-kpis"><div><small>Масса</small><b data-testid={'gl-mass-'+i}>{fmt(s.mass_kg*1000,5)} г</b></div><div><small>Средняя толщина</small><b>{fmt(s.mean_thickness_mm,5)} мм</b></div><div><small>Структура</small><b>{fmt(s.structure*100,3)}%</b></div></div><p>ρ {fmt(s.density_kg_m3)} кг/м³ · τy {fmt(s.yield_Pa)} Па · T {fmt(s.temperature_C)} °C</p><p>Подано {fmt(s.feed_kg*1000,6)} г · отведено {fmt(s.drain_kg*1000,6)} г · <span data-testid={'gl-balance-'+i}>невязка массы {s.balance_error_kg.toExponential(3)} кг</span></p><p>Нижняя доля массы {fmt(s.lower_mass_fraction*100,3)}% · первая осевая половина {fmt(s.first_half_mass_fraction*100,3)}%</p><small>{s.source} · {s.evidence==='demonstration'?'учебные':'ввод пользователя'}</small></article>)}</div>
 <HistoryChart history={history}/><p className="muted">Потоки определяются градиентом приближённого давления, тяжестью и заданной тягой; уменьшение структуры связано со сдвигом, восстановление — с заданным временем релаксации. Маслоотделение, тепловой баланс и контактная кинематика здесь не вычисляются.</p></section>}
 <section className="panel"><h2>Наблюдения физической лаборатории</h2><p>Сохранение в существующей инженерной SQLite-базе, отдельный исследовательский формат. Архив P2 и паспорт не меняются. Сохранённые наблюдения и наборы реологии входят в общую резервную копию. Для обмена одним опытом также доступен отдельный JSON.</p><div className="actions"><label className="field"><span>Название наблюдения</span><input maxLength={100} value={name} onChange={e=>setName(e.target.value)}/></label><button type="button" data-testid="gl-save" disabled={!r||busy||status==='running'||storageBusy} onClick={()=>void save()}>Сохранить наблюдение</button><button type="button" data-testid="gl-export" disabled={!r||busy||status==='running'||storageBusy} onClick={()=>{const o=observation();if(o)download('tribolab-grease-observation.json',JSON.stringify(o,null,2),'application/json')}}>Экспорт JSON</button></div>
 {storedDigest&&<p data-testid="gl-digest">SHA-256 снимка: {storedDigest}</p>}
 <label className="field"><span>Открыть JSON наблюдения (только чтение)</span><input type="file" accept=".json,application/json" aria-label="Импорт наблюдения" disabled={cannotEdit} onChange={e=>{const f=e.target.files?.[0];if(f)void importFile(f);e.target.value=''}}/></label><button type="button" disabled={storageBusy||cannotEdit} onClick={()=>void refresh()}>Обновить архив</button><div className="gl-archive">{entries.map(e=><div key={e.id} className="archive"><div><b>{e.name}</b><small>{e.created} · {e.digest.slice(0,12)}</small></div><button type="button" data-testid="gl-load" disabled={cannotEdit} onClick={()=>void load(e.id)}>Открыть</button></div>)}</div></section>
 </div>
}
export function GreaseLab({context:c,catalog,download,onBack}:{context:StudyContext;catalog:Catalog|null;download:(name:string,data:string,mime:string)=>void;onBack:()=>void}){
 const [mode,setMode]=useState<'L1'|'L2'|'L3'>('L1'),[query,setQuery]=useState(''),[second,setSecond]=useState<Material|null>(null),[bank,setBank]=useState<FitBank>({A:{},B:{}}),[showSources,setShowSources]=useState(false);
 const rows=useMemo(()=>materialRows(catalog).filter(x=>query.trim()&&x.profile.name.toLowerCase().includes(query.trim().toLowerCase())).slice(0,8),[catalog,query]);
 function selectB(g:Grease){const ctx=contextFromHost({bearing:{designation:c.node.designation,family:c.node.family,bore_mm:c.node.bore_mm,outer_mm:c.node.outer_mm,width_mm:c.node.width_mm,width_kind:c.node.width_kind,reference:c.node.reference},grease:g,rpm:c.operating.rpm,temperature_c:c.operating.temperature_C});setSecond(ctx.material);setBank(old=>({...old,B:{}}));setQuery('')}
 return <div className="grease-lab" data-testid="grease-lab"><section className="panel gl-hero"><div className="sectionhead"><div><small className="eyebrow">TRIBOLAB · ИНЖЕНЕРНАЯ ЛАБОРАТОРИЯ</small><h2>Физика и свойства пластичных смазок</h2></div><button type="button" data-testid="gl-back" onClick={onBack}>К исходному расчёту</button></div><ContextFacts context={c}/><p className="muted">Контекст передан из действующего узла. Редакция/привязка: {c.source_revision||'черновик'} · неизвестные параметры сохранены как неизвестные.</p>
 <button type="button" className="quick-text-link" aria-pressed={showSources} onClick={()=>setShowSources(v=>!v)}>{showSources?'Скрыть источники узла':'Источники и привязка узла →'}</button>{showSources&&<p className="muted">Подшипник: {c.node.reference||'источник не указан'} · корпус: {c.node.housing_reference||'источник не указан'}</p>}<label className="field"><span>Сравнить с другой смазкой из общего каталога</span><input aria-label="Поиск смазки B" value={query} onChange={e=>setQuery(e.target.value)} placeholder="Название материала"/></label>{rows.length>0&&<div className="gl-search">{rows.map(x=><button key={x.id} type="button" onClick={()=>selectB(x.profile)}>{x.profile.name} · {x.label}</button>)}</div>}{query.trim()&&!rows.length&&<p>Совпадений нет.</p>}{second&&<p>Смазка B: <b>{second.name}</b> <button type="button" onClick={()=>{setSecond(null);setBank(old=>({...old,B:{}}))}}>Снять выбор B</button></p>}
 <div className="gl-modes">{([['L1','Инженерный расчёт','Подбор, свойства и реометр'],['L2','Интерактивная физика','Синхронный опыт A/B'],['L3','Исследовательский CFD','План и условия запуска']] as const).map(([k,l,d])=><button key={k} type="button" aria-pressed={mode===k} data-testid={'gl-mode-'+k} onClick={()=>setMode(k)}><small>{k}</small><b>{l}</b><span>{d}</span></button>)}</div></section>
 <div hidden={mode!=='L1'}><MaterialTools context={c} second={second} download={download} bank={bank} onFit={(side,slot,e)=>setBank(old=>({...old,[side]:{...old[side],[slot]:e}}))} onGo={()=>setMode('L2')}/></div>
 <div hidden={mode!=='L2'}><Experiment context={c} second={second} active={mode==='L2'} download={download} bank={bank}/></div>
 {mode==='L3'&&<section className="panel"><h2>L3 · исследовательский CFD ещё недоступен</h2><p className="notice">Требуются проверенная расчётная полость BRep, сетка, кинематика колец и сепаратора, измеренная реология, граничные условия и независимые эталонные задачи. Модель L2 не заменяет эти данные.</p><p>Научный ориентир: Khan, Maccioni, Concli, WES 11 (2026), DOI <a href="https://doi.org/10.5194/wes-11-3427-2026" target="_blank" rel="noreferrer">10.5194/wes-11-3427-2026</a>. CFD не запускается из данного режима.</p></section>}</div>
}

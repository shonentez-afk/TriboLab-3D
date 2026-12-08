import {useEffect,useMemo,useRef,useState} from 'react';
import type {StudyContext} from './bridge';
import * as E from './engineering.mjs';
import {CyclePanel} from './cycle_panel';
import {L1ReportPanel} from './l1_report_panel';
import {PenetrometerPanel} from './penetrometer_panel';
import type {ManualResult,ManualBank,FlowResult,LinkRecord} from './l1_report_panel';
import {rpc} from '../api';
import {sameMaterial} from './fit_evidence';
import type {FitEvidence,FitSide,FitSlot,FitBank,FitEntry,FitReply,StoredFit} from './fit_evidence';
type Material=StudyContext['material'];
const fmt=(n:number|null,digits=3)=>n==null?'Не задано':n.toLocaleString('ru-RU',{maximumFractionDigits:digits});
const val=(v:string)=>v.trim()===''?Number.NaN:Number(v.replace(',','.'));
export function SourceNote({id}:{id:string}){const s=E.sources[id];return <div className="gl-source"><b>{s.formula}</b><p>{s.source}</p><small>{s.validation}. {s.url&&<a href={s.url} target="_blank" rel="noreferrer">Источник ↗</a>}</small></div>}
function Assessment({context:c,material:m,label}:{context:StudyContext;material:Material|null;label:string}){
 const assessment=useMemo(()=>{try{if(!m||!m.reference.trim())throw Error('Выберите смазку с указанным источником TDS');
 const {bore_mm:d,outer_mm:D}=c.node,{rpm,temperature_C:T}=c.operating;
 if(d==null||D==null||rpm==null||T==null||m.nu40_mm2_s==null||m.nu100_mm2_s==null)throw Error('Нужны d, D, n, рабочая T, ν40 и ν100.');
 return {value:E.viscosityAssessment({d,D,rpm,T,nu40:m.nu40_mm2_s,nu100:m.nu100_mm2_s}),error:''}
 }catch(e){return {value:null,error:String(e instanceof Error?e.message:e)}}},[c,m]);
 const a=assessment.value,T=c.operating.temperature_C;
 return <article className="gl-sample"><h3>{label} · {m?.name||'Смазка не выбрана'}</h3>
 <div className="gl-kpis"><div><small>ν при рабочей T</small><b data-testid={'gl-viscosity-'+label}>{fmt(a?.nu_mm2_s??null)} мм²/с</b></div><div><small>Опорная ν₁</small><b>{fmt(a?.nu1_mm2_s??null)} мм²/с</b></div><div><small>κ</small><b data-testid={'gl-kappa-'+label}>{fmt(a?.kappa??null)}</b></div></div>
 {assessment.error&&<p className="notice">{assessment.error} Измените исходные данные в калькуляторе; неподтверждённое число не подставляется.</p>}
 {a&&<p>{a.kappa<1?'κ меньше 1: оценка недостаточной вязкости базового масла.':a.kappa>4?'κ выше 4: проверить вязкостные потери и нагрев.':'κ в ориентировочном диапазоне 1–4. Это не подтверждение пригодности смазки.'}</p>}
 {m&&<><p>Базовое масло: {m.base_oil||'Не указано'} · загуститель: {m.thickener||'Не указан'} · NLGI: {m.nlgi??'Не указан'}</p>
 <p>Пенетрация (0,1 мм): {fmt(m.penetration_01mm)}{m.penetration_min_01mm!=null&&' · паспортный диапазон '+fmt(m.penetration_min_01mm)+'–'+fmt(m.penetration_max_01mm)}. {m.penetration_standard}</p>
 <p>Паспортная T: {fmt(m.t_min_C)} … {fmt(m.t_max_C)} °C</p>
 {T!=null&&((m.t_min_C!=null&&T<m.t_min_C)||(m.t_max_C!=null&&T>m.t_max_C))&&<p className="notice">Рабочая температура за пределами паспортного диапазона.</p>}
 <small className="muted">{m.reference||'Источник не указан'}</small></>}
 </article>
}
type NumberField={key:string;label:string;initial?:number|null};
type CardSpec={id:string;title:string;description:string;fields:NumberField[];calc:(v:Record<string,number>,source:string)=>Record<string,number|boolean>};
const names:Record<string,string>={density_kg_m3:'Плотность, кг/м³',stress_Pa:'Напряжение, Па',apparent_Pa_s:'Кажущаяся вязкость, Па·с',flow_ml_min:'Расход, мл/мин',start_Pa:'Порог Δp, Па',wall_Pa:'Напряжение стенки, Па',plug_fraction:'Радиус ядра / R',temperature_C:'Температура, °C',power_W:'Мощность, Вт',input_J:'Подведено, Дж',stored_J:'Изменение энергии, Дж',loss_J:'Отвод тепла, Дж',balance_J:'Невязка, Дж',delta_01mm:'Изменение пенетрации, 0,1 мм',h_min_um:'Минимальная плёнка, мкм',lambda:'λ'};
function CalcCard({spec,onResult}:{spec:CardSpec;onResult:(id:string,r:ManualResult|null)=>void}){
 const [values,setValues]=useState<Record<string,string>>(()=>Object.fromEntries(spec.fields.map(f=>[f.key,f.initial==null?'':String(f.initial)]))),[source,setSource]=useState(''),[result,setResult]=useState<Record<string,number|boolean>|null>(null),[error,setError]=useState('');
 function calculate(){setResult(null);onResult(spec.id,null);setError('');try{if(!source.trim())throw Error('Укажите источник исходных данных или «учебный пример».');const v=Object.fromEntries(Object.entries(values).map(([k,x])=>[k,val(x)]));const r=spec.calc(v,source);if(!Object.values(v).every(Number.isFinite)||Object.values(r).some(x=>typeof x==='number'&&!Number.isFinite(x)))throw Error('Не конечный результат');setResult(r);onResult(spec.id,{inputs:v,source:source.trim(),result:r})}catch(e){setError(e instanceof Error?e.message:String(e))}}
 return <article className="panel gl-tool" data-testid={'gl-tool-'+spec.id}><h3>{spec.title}</h3><p className="muted">{spec.description}</p><div className="fields">{spec.fields.map(f=><label className="field" key={f.key}><span>{f.label}</span><input inputMode="decimal" aria-label={f.label} value={values[f.key]} onChange={e=>{setValues(o=>({...o,[f.key]:e.target.value}));setResult(null);onResult(spec.id,null);setError('')}}/></label>)}</div>
 <label className="field"><span>Источник входных данных / протокол</span><input maxLength={1000} value={source} onChange={e=>{setSource(e.target.value);setResult(null);onResult(spec.id,null)}}/></label><button type="button" className="primary" onClick={calculate}>Рассчитать</button>{error&&<p className="notice">{error}</p>}
 {result&&<div className="gl-kpis" data-testid={'gl-result-'+spec.id}>{Object.entries(result).filter(([,v])=>typeof v==='number').map(([k,v])=><div key={k}><small>{names[k]??k}</small><b>{typeof v==='number'?(Math.abs(v)>0&&Math.abs(v)<.001?v.toExponential(3):fmt(v,6)):String(v)}</b></div>)}</div>}<SourceNote id={spec.id}/></article>
}
function Rheometer({context:c,second,onFit,download,bank,onGo,onFlow}:{context:StudyContext;second:Material|null;onFit:(side:FitSide,slot:FitSlot,e:StoredFit)=>void;download:(name:string,data:string,mime:string)=>void;bank:FitBank;onGo:()=>void;onFlow:(r:FlowResult|null)=>void}){
 const [model,setModel]=useState('HB'),[tau,setTau]=useState(''),[K,setK]=useState(''),[n,setN]=useState(''),[T,setT]=useState(''),[source,setSource]=useState(''),[lo,setLo]=useState(''),[hi,setHi]=useState(''),[csv,setCSV]=useState(''),[result,setResult]=useState<{g:number;t:number;mu:number}[]>([]),[fit,setFit]=useState<ReturnType<typeof E.fitHB>|null>(null),[error,setError]=useState(''),[message,setMessage]=useState(''),[archive,setArchive]=useState<Record<FitSide,FitEntry[]>>({A:[],B:[]}),[archiveBusy,setArchiveBusy]=useState(false),[archiveError,setArchiveError]=useState('');
 const current=useRef({A:c.material,B:second});current.current={A:c.material,B:second};
 const mounted=useRef(true);
 useEffect(()=>{mounted.current=true;return()=>{mounted.current=false}},[]);
 useEffect(()=>{setArchive({A:[],B:[]});setArchiveError('')},[c.material,second]);
 const reset=()=>{setResult([]);setFit(null);setError('');setMessage('');onFlow(null)};
 const graph=(p:{model:string;tau:number;K:number;n:number},a:number,b:number)=>{if(!(Number.isFinite(a)&&Number.isFinite(b)&&a>0&&b>a))throw Error('Укажите измеренный диапазон γ > 0');return Array.from({length:41},(_,i)=>{const g=a*(b/a)**(i/40),r=E.flowCurve(p,g);return {g,t:r.stress_Pa,mu:r.apparent_Pa_s}})};
 const run=()=>{reset();try{if(!source.trim()||!Number.isFinite(val(T)))throw Error('Укажите источник и температуру испытания');const p={model,tau:model==='PowerLaw'?0:val(tau),K:val(K),n:val(n)},a=val(lo),b=val(hi);const points=graph(p,a,b);setResult(points);onFlow({model,T:val(T),tau:p.tau,K:p.K,n:model==='Bingham'||model==='Casson'?null:p.n,gamma_min:a,gamma_max:b,source:source.trim(),points})}catch(e){setError(e instanceof Error?e.message:String(e))}};
 const rowsFromCSV=()=>{if(csv.length>100000)throw Error('CSV слишком велик');const rows=csv.trim().split(/\r?\n/).filter(Boolean).map(l=>l.trim().split(/[;\t ]+/).map(val));if(rows.some(r=>r.length!==2))throw Error('Две колонки: γ, τ; разделитель ; или табуляция');return rows};
 const fitData=()=>{reset();try{if(!source.trim()||!Number.isFinite(val(T)))throw Error('Укажите источник и температуру испытания');
 const rows=rowsFromCSV();
 const f=E.fitHB(rows);setFit(f);setModel('HB');setTau(String(f.tau));setK(String(f.K));setN(String(f.n));setLo(String(f.gamma_min));setHi(String(f.gamma_max));const p={model:'HB',tau:f.tau,K:f.K,n:f.n},points=graph(p,f.gamma_min,f.gamma_max);setResult(points);onFlow({...p,T:val(T),gamma_min:f.gamma_min,gamma_max:f.gamma_max,source:source.trim(),points})}catch(e){setError(e instanceof Error?e.message:String(e))}};
 const attach=async(side:FitSide,slot:FitSlot)=>{
  if(archiveBusy)return;setArchiveBusy(true);setMessage('');setError('');try{
   const material=side==='A'?c.material:second;
   if(!fit||!material?.name.trim())throw Error('Нужны результат HB fit и конкретный выбранный материал.');
   if(!source.trim()||source.length>200||val(T)<-100||val(T)>300||!Number.isFinite(val(T)))throw Error('Для переноса нужен источник до 200 символов и T от -100 до 300 °C.');
   if(fit.tau>5000||fit.K<.01||fit.K>5000||fit.n<.1||fit.n>2)throw Error('Коэффициенты выходят за допустимые пределы решателя L2.');
   const evidence:FitEvidence={schema:'tribolab.hb-fit',version:1,approved:false,material,temperature_C:val(T),source:source.trim(),fit,points:rowsFromCSV()};
   const reply=await rpc<FitReply>('grease.fit.save',{evidence});
   const now=current.current[side];
   if(!mounted.current)return;
   if(!now||!sameMaterial(reply.evidence.material,now)){setMessage('Набор сохранён для прежнего снимка материала. Текущий выбор изменился; перенос отменён.');return}
   onFit(side,slot,{...reply.evidence,record:reply.record});
   setArchive(old=>({...old,[side]:[reply.record,...old[side].filter(r=>r.id!==reply.record.id)]}));
   setMessage('Набор сохранён в базе и внесён в контекст '+side+' · '+(slot==='a'?'T₁':'T₂')+'. SHA-256 '+reply.record.digest);
  }catch(e){if(mounted.current)setError(e instanceof Error?e.message:String(e))}
  finally{if(mounted.current)setArchiveBusy(false)}
 };
 async function searchArchive(side:FitSide){
  if(archiveBusy)return;const material=current.current[side];if(!material?.name.trim())return;
  setArchiveBusy(true);setArchiveError('');
  try{const rows=await rpc<FitEntry[]>('grease.fit.find',{material});const now=current.current[side];if(mounted.current&&now&&sameMaterial(now,material))setArchive(old=>({...old,[side]:rows}))}
  catch(e){if(mounted.current)setArchiveError(e instanceof Error?e.message:String(e))}
  finally{if(mounted.current)setArchiveBusy(false)}
 }
 async function loadFit(side:FitSide,slot:FitSlot,row:FitEntry){
  if(archiveBusy)return;const material=current.current[side];if(!material?.name.trim())return;
  setArchiveBusy(true);setArchiveError('');
  try{const reply=await rpc<FitReply>('grease.fit.load',{id:row.id,material});const now=current.current[side];
   if(!mounted.current)return;
   if(!now||!sameMaterial(reply.evidence.material,now)||reply.record.digest!==row.digest)throw Error('Материал или набор изменился; перенос отменён.');
   onFit(side,slot,{...reply.evidence,record:reply.record});
  }catch(e){if(mounted.current)setArchiveError(e instanceof Error?e.message:String(e))}
  finally{if(mounted.current)setArchiveBusy(false)}
 }
 const chart=(key:'t'|'mu',label:string)=>{const max=Math.max(...result.map(p=>p[key]),1e-12);return <div className="gl-chart"><b>{label}</b><svg viewBox="0 0 420 150" role="img" aria-label={label}><path d="M32 10V126H410" fill="none" stroke="#718096"/><polyline points={result.map((p,i)=>(32+378*i/40)+','+(126-110*p[key]/max)).join(' ')} fill="none" stroke="#087e87" strokeWidth="2.5"/><text x="34" y="12" fontSize="10">{fmt(max,2)}</text><text x="34" y="143" fontSize="10">{fmt(result[0].g,3)}</text><text x="340" y="143" fontSize="10">{fmt(result.at(-1)!.g,3)} с⁻¹</text></svg><small>Логарифмическая ось γ · линейная ось значения</small></div>};
 return <article className="panel"><h3>Виртуальный реометр · расчётные кривые</h3><p>Вводите параметры измеренной реологии, не класс NLGI. Это воспроизведение закона течения, не виртуальное измерение образца.</p><div className="actions">{['HB','Bingham','Casson','PowerLaw'].map(m=><button type="button" key={m} aria-pressed={model===m} onClick={()=>{setModel(m);reset()}}>{({HB:'Гершель — Балкли',Bingham:'Бингам',Casson:'Кассон',PowerLaw:'Степенной'} as Record<string,string>)[m]}</button>)}</div>
 <div className="fields">{([[ 'T, °C',T,setT],['τy, Па',tau,setTau],[model==='HB'||model==='PowerLaw'?'K, Па·сⁿ':'μ, Па·с',K,setK],['n',n,setN],['γ min, с⁻¹',lo,setLo],['γ max, с⁻¹',hi,setHi]] as const).map(([l,v,s])=><label className="field" key={l}><span>{l}</span><input inputMode="decimal" value={v} onChange={e=>{s(e.target.value);reset()}} disabled={(l==='n'&&(model==='Bingham'||model==='Casson'))||(l==='τy, Па'&&model==='PowerLaw')}/></label>)}</div>
 <label className="field"><span>Источник измерений</span><input value={source} maxLength={1000} onChange={e=>{setSource(e.target.value);reset()}}/></label><button type="button" className="primary" onClick={run}>Построить кривые</button>
 <h4>Подбор HB по экспериментальным точкам</h4><p className="muted">CSV без заголовка: γ (с⁻¹); τ (Па), одна температура. Невязка в Па. Не использовать вне измеренного диапазона.</p><input type="file" accept=".csv,.txt,text/csv,text/plain" aria-label="Импорт экспериментальных данных" onChange={async e=>{const f=e.target.files?.[0];if(!f)return;if(f.size>100000){setError('CSV превышает 100 КБ');return}try{setCSV(await f.text());reset()}catch{setError('Не удалось прочитать файл')}}}/>
 <textarea aria-label="Точки реометра" rows={4} value={csv} maxLength={100000} onChange={e=>{setCSV(e.target.value);reset()}} placeholder={'0.1;217\n1;242\n10;355'}/><button type="button" onClick={fitData}>Определить HB</button>
 {error&&<p className="notice">{error}</p>}{fit&&<p data-testid="gl-fit-result">τy = {fmt(fit.tau)} Па · K = {fmt(fit.K)} Па·сⁿ · n = {fmt(fit.n,5)} · RMSE = {fmt(fit.rmse_Pa,6)} Па · {fit.points} точек</p>}
 {result.length>0&&<div className="gl-pair">{chart('t','Напряжение τ, Па')}{chart('mu','Кажущаяся вязкость, Па·с')}</div>}
 {fit&&<section className="gl-source"><h4>Передача измеренного набора HB в L2</h4><p>Выберите материал и температуру. Кнопка сохраняет неизменяемый набор исходных точек и коэффициентов в базе и назначает его текущему опыту. Ядро повторно проверяет подбор. Это заявление исследователя, не подтверждённый паспорт.</p><div className="actions">{(['A','B'] as const).flatMap(side=>(['a','b'] as const).map(slot=><button type="button" key={side+slot} data-testid={'gl-fit-'+side+'-'+slot} disabled={archiveBusy||!(side==='A'?c.material.name:second?.name)} onClick={()=>void attach(side,slot)}>{side} · {slot==='a'?'T₁':'T₂'}</button>))}</div>{message&&<p data-testid="gl-fit-transfer">{message}</p>}</section>}
 <section className="panel" data-testid="gl-fit-archive"><h4>Сохранённые наборы HB</h4><p>Поиск только по совпадающему снимку выбранной карточки материала, включая её значения и источник. Данные не переносятся между редакциями автоматически.</p>
 {(['A','B'] as const).map(side=><article key={side} className="gl-sample"><div className="sectionhead"><b>{side} · {current.current[side]?.name||'Материал не выбран'}</b><button type="button" data-testid={'gl-fit-find-'+side} disabled={archiveBusy||!current.current[side]?.name.trim()} onClick={()=>void searchArchive(side)}>Найти наборы</button></div>
 {archive[side].length===0?<p className="muted">Список пуст. Выполните поиск сохранённых измерений.</p>:<div className="gl-archive">{archive[side].map(row=><div className="archive" key={row.id} data-testid={'gl-fit-row-'+side}><div><b>{fmt(row.temperature_C)} °C · {row.points} точек</b><p>{row.source}</p><small>RMSE {fmt(row.rmse_Pa,6)} Па · {row.created.slice(0,10)} · {row.digest.slice(0,12)}</small></div><div className="actions">{(['a','b'] as const).map(slot=><button type="button" key={slot} disabled={archiveBusy} data-testid={'gl-fit-load-'+side+'-'+slot} onClick={()=>void loadFit(side,slot,row)}>В {slot==='a'?'T₁':'T₂'}</button>)}</div></div>)}</div>}</article>)}
 {archiveError&&<p role="alert" className="notice">{archiveError}</p>}
 </section><div className="gl-source" data-testid="gl-fit-bank"><h4>Наборы текущего опыта</h4>{(['A','B'] as const).map(side=><p key={side} data-testid={'gl-fit-bank-'+side}>{side}: {(['a','b'] as const).map(slot=>bank[side][slot]?'T '+fmt(bank[side][slot]!.temperature_C)+' °C':'не задано').join(' / ')}</p>)}<div className="actions"><button type="button" disabled={!Object.values(bank).some(s=>s.a||s.b)} onClick={()=>download('tribolab-hb-evidence.json',JSON.stringify({schema:'tribolab.hb-fit-bank',version:2,approved:false,bank},null,2),'application/json')}>Экспорт исходных точек и подбора HB</button><button type="button" onClick={onGo}>К интерактивной физике</button></div></div><SourceNote id="rheology"/></article>
}
export function MaterialTools({context:c,second,download,bank,onFit,onGo}:{context:StudyContext;second:Material|null;download:(name:string,data:string,mime:string)=>void;bank:FitBank;onFit:(side:FitSide,slot:FitSlot,e:StoredFit)=>void;onGo:()=>void}){
 const [tab,setTab]=useState<'selection'|'rheo'|'other'|'cycle'|'report'|'pen'>('selection'),[guide,setGuide]=useState('normal'),[compat,setCompat]=useState(''),[reportRef,setReportRef]=useState('');
 const [manual,setManual]=useState<ManualBank>({}),[flow,setFlow]=useState<FlowResult|null>(null),[cycleLink,setCycleLink]=useState<LinkRecord|null>(null),[penLink,setPenLink]=useState<LinkRecord|null>(null);
 function cardResult(id:string,r:ManualResult|null){setManual(old=>{const next={...old};if(r)next[id]=r;else delete next[id];return next})}
 useEffect(()=>{setCompat('');setReportRef('')},[c,second]);
 const cards:CardSpec[]=[
 {id:'density',title:'Плотность при температуре',description:'Нужен измеренный β и температура паспортной плотности. Не экстраполировать.',fields:[{key:'rho',label:'ρref, кг/м³',initial:c.material.density_kg_m3},{key:'Tref',label:'Tref, °C',initial:c.material.density_temperature_C},{key:'beta',label:'β, 1/К'},{key:'T',label:'Рабочая T, °C',initial:c.operating.temperature_C},{key:'Tmin',label:'Tmin измерения, °C'},{key:'Tmax',label:'Tmax измерения, °C'}],calc:(v,source)=>({density_kg_m3:E.densityAt({rho:v.rho,Tref:v.Tref,beta:v.beta,T:v.T,Tmin:v.Tmin,Tmax:v.Tmax,source})})},
 {id:'penetration',title:'Пенетрация и механическая стабильность',description:'Сопоставление двух фактических измерений. Для виртуальной механики конуса нужны независимые данные; здесь её нет.',fields:[{key:'before',label:'До обработки, 0,1 мм',initial:c.material.penetration_01mm},{key:'after',label:'После обработки, 0,1 мм'}],calc:(v,source)=>E.penetrationChange({before:v.before,after:v.after,source})},
 {id:'pipe',title:'Прокачиваемость · идеальная труба HB',description:'Прямая круглая труба, ламинарный изотермический поток, no-slip; без насоса, изгибов, воздуха и переходных режимов. Проверить режим отдельно.',fields:[{key:'R',label:'Внутренний радиус, мм'},{key:'L',label:'Длина, м'},{key:'dp',label:'Перепад, бар'},{key:'tau',label:'τy, Па'},{key:'K',label:'K, Па·сⁿ'},{key:'n',label:'n'}],calc:v=>{const r=E.pipeHB({radius_m:v.R/1000,length_m:v.L,delta_p_Pa:v.dp*1e5,tau:v.tau,K:v.K,n:v.n});return {flow_ml_min:r.flow_m3_s*6e7,start_Pa:r.start_Pa,wall_Pa:r.wall_Pa,plug_fraction:r.plug_fraction}}},
 {id:'heat',title:'Нагрев и тепловой баланс',description:'Одна тепловая ёмкость, постоянные скорость/момент/теплоотдача. Момент не выводится из класса смазки.',fields:[{key:'T0',label:'Начальная T, °C',initial:c.operating.temperature_C},{key:'Ta',label:'Окружающая T, °C'},{key:'rpm',label:'Обороты, об/мин',initial:c.operating.rpm},{key:'M',label:'Момент трения, Н·м'},{key:'other',label:'Прочие теплопритоки, Вт'},{key:'H',label:'H, Вт/К'},{key:'C',label:'C, Дж/К'},{key:'seconds',label:'Время, с'}],calc:v=>E.thermalBalance({T0:v.T0,Ta:v.Ta,rpm:v.rpm,torque_Nm:v.M,other_W:v.other,H_W_K:v.H,C_J_K:v.C,seconds:v.seconds})},
 {id:'ehl',title:'EHL и λ · эталонный контакт',description:'Полностью залитый изотермический эллиптический контакт. U, G, W — безразмерные параметры Hamrock–Dowson; не выводятся из суммарной нагрузки узла. k 1–8. Не расчёт голодания.',fields:[{key:'U',label:'U'},{key:'G',label:'G'},{key:'W',label:'W'},{key:'k',label:'k эллиптичности'},{key:'Rx',label:'Rx, мм'},{key:'rq1',label:'Rq1, мкм'},{key:'rq2',label:'Rq2, мкм'}],calc:v=>{const r=E.ehlReference({U:v.U,G:v.G,W:v.W,k:v.k,Rx_m:v.Rx/1000,rq1_m:v.rq1/1e6,rq2_m:v.rq2/1e6});return {h_min_um:r.h_min_m*1e6,lambda:r.lambda}}}
 ];
 return <div data-testid="gl-material-tools"><div className="actions gl-subtabs">{([['selection','Подбор и сравнение'],['rheo','Реометр'],['pen','Пенетрометр'],['other','Физические расчёты'],['cycle','Рабочие циклы'],['report','Инженерный отчёт']] as const).map(([k,l])=><button type="button" key={k} aria-pressed={tab===k} onClick={()=>setTab(k)}>{l}</button>)}</div>
 <div hidden={tab!=='selection'}><section className="panel"><h2>Вязкость и пригодность базового масла</h2><p>Один выбранный узел и режим для обеих смазок. Паспортные данные не изменяются.</p><div className="gl-pair"><Assessment context={c} material={c.material} label="A"/><Assessment context={c} material={second} label="B"/></div><SourceNote id="viscosity"/><SourceNote id="kappa"/></section>
 <section className="panel"><h2>Консистенция · справочное руководство SKF</h2><p>Область источника: прецизионные подшипники. Не универсальное назначение NLGI для всех узлов.</p><div className="actions">{[['normal','Обычный режим'],['cold','Холод / колебания'],['vertical','Крупный / вертикальный / вибрация']].map(([k,l])=><button type="button" key={k} aria-pressed={guide===k} onClick={()=>setGuide(k)}>{l}</button>)}</div><h3>Рассмотреть NLGI {guide==='cold'?'1':guide==='vertical'?'3':'2'}</h3><p>Учитывайте централизованную подачу, требования OEM, фактическую температуру и нагрузку. <a href="https://www.skf.com/id/products/super-precision-bearings/principles/bearing-selection-process/lubrication/suitable-grease" target="_blank" rel="noreferrer">Источник SKF</a>.</p></section>
 <section className="panel"><h2>Замена смазки</h2><p className="notice">Совпадение загустителя, NLGI или базового масла не доказывает совместимость. Нужен OEM/производитель или испытание смеси (например ASTM D6185).</p><div className="actions">{['Не определено','Совместимость по документу','Несовместимость по документу'].map(x=><button type="button" key={x} aria-pressed={compat===x} onClick={()=>{setCompat(x);setReportRef('')}}>{x}</button>)}</div><label className="field"><span>Номер документа / протокол испытаний</span><input maxLength={1000} value={reportRef} onChange={e=>setReportRef(e.target.value)}/></label><p data-testid="gl-compatibility">{compat&&compat!=='Не определено'&&reportRef.trim()?'Записано заявление пользователя: '+compat+'; не утверждение программы.':'Совместимость не подтверждена.'}</p></section></div>
 <div hidden={tab!=='rheo'}><Rheometer context={c} second={second} onFit={onFit} download={download} bank={bank} onGo={onGo} onFlow={setFlow}/></div><div hidden={tab!=='pen'}><PenetrometerPanel a={c.material} b={second} active={tab==='pen'} selected={penLink} onLink={setPenLink} download={download}/></div><div hidden={tab!=='other'}><div className="gl-tool-grid">{cards.map(s=><CalcCard key={s.id} spec={s} onResult={cardResult}/>)}</div></div><div hidden={tab!=='cycle'}><CyclePanel context={c} download={download} onLink={setCycleLink}/></div><div hidden={tab!=='report'}><L1ReportPanel context={c} second={second} guide={guide} compat={compat} reference={reportRef} manual={manual} flow={flow} bank={bank} cycle={cycleLink} pen={penLink} download={download}/></div></div>
}

import {asProblem,checkCycle} from './input_navigation.mjs';
import type {InputProblem} from './input_navigation.mjs';
import {InputErrorNotice} from './input_error_notice';
import {manualOrigin,csvOrigin} from './input_origin';
import {FieldGuide} from './field_guides';
import {useEffect,useRef,useState} from 'react';
import {rpc} from '../api';
import {runCycle,MODEL_SOURCES} from './cycle.mjs';
import type {CycleResult,CycleSpec,CyclePoint} from './cycle.mjs';
import type {StudyContext} from './bridge';
type CycleReport={schema:'tribolab.grease-cycle-report';version:1;approved:false;context:StudyContext;result:CycleResult};
type CycleEntry={id:string;name:string;created:string;digest:string};
type CycleReply={report:CycleReport;digest:string};
type PhaseDraft={name:string;seconds:string;rpm:string;Ta:string;M:string;other:string;H:string;bleed:string;supply:string;loss:string;rateSource:string};
type Draft={source:string;evidence:'demonstration'|'user_data';T0:string;C:string;oil:boolean;mass:string;fraction:string;reservoir:string;contact:string;oilSource:string;phases:PhaseDraft[]};
const fmt=(n:number|null,digits=3)=>n==null?'—':n.toLocaleString('ru-RU',{maximumFractionDigits:digits});
const small=(n:number|null)=>n==null?'—':n.toExponential(3);
const number=(s:string,label:string)=>{if(!s.trim())throw Error('Не задано: '+label);const v=Number(s.replace(',','.'));if(!Number.isFinite(v))throw Error('Некорректное число: '+label);return v};
const field=(v:number|null)=>v==null?'':String(v);
const contextKey=(v:StudyContext)=>JSON.stringify(v,(_k,x)=>x&&typeof x==='object'&&!Array.isArray(x)?Object.fromEntries(Object.keys(x).sort().map(k=>[k,x[k]])):x);
const emptyPhase=(name:string,rpm:number|null):PhaseDraft=>({name,seconds:'',rpm:field(rpm),Ta:'',M:'',other:'',H:'',bleed:'',supply:'',loss:'',rateSource:manualOrigin('коэффициенты переноса масла')});
const empty=(c:StudyContext):Draft=>({source:manualOrigin('параметры цикла')+' При создании перенесены из режима лаборатории: T0='+field(c.operating.temperature_C)+' °C, n='+field(c.operating.rpm)+' об/мин (если заданы); итоговые значения — в снимке.',evidence:'user_data',T0:field(c.operating.temperature_C),C:'',oil:false,mass:'',fraction:'',reservoir:'',contact:'',oilSource:manualOrigin('состав и исходные массы'),phases:[emptyPhase('Работа',c.operating.rpm)]});
const demo=():Draft=>({source:'Учебный сценарий — параметры синтетические, не паспорт',evidence:'demonstration',T0:'40',C:'400',oil:true,mass:'10',fraction:'80',reservoir:'1',contact:'0.1',oilSource:'Учебный баланс массы',phases:[
 {name:'Запуск / работа',seconds:'600',rpm:'900',Ta:'25',M:'0.3',other:'0',H:'1',bleed:'1.0',supply:'2.0',loss:'0.8',rateSource:'Учебные скорости, не измерения'},
 {name:'Остановка',seconds:'300',rpm:'0',Ta:'25',M:'0',other:'0',H:'1',bleed:'0.2',supply:'0.5',loss:'0',rateSource:'Учебные скорости, не измерения'},
 {name:'Повторный запуск',seconds:'600',rpm:'-1200',Ta:'30',M:'0.3',other:'0',H:'1',bleed:'1.2',supply:'2.5',loss:'1.0',rateSource:'Учебные скорости, не измерения'}]});
function draftFromSpec(s:CycleSpec):Draft{
 const o=s.oil;
 return {source:s.source,evidence:s.evidence,T0:String(s.T0),C:String(s.C_J_K),oil:!!o,mass:o?String(o.grease_kg*1000):'',fraction:o?String(o.oil_fraction*100):'',reservoir:o?String(o.reservoir_kg*1000):'',contact:o?String(o.contact_kg*1000):'',oilSource:o?.source??'',
 phases:s.phases.map(p=>({name:p.name,seconds:String(p.seconds),rpm:String(p.rpm),Ta:String(p.Ta),M:String(p.torque_Nm),other:String(p.other_W),H:String(p.H_W_K),bleed:p.oilRates?String(p.oilRates[0]*3600):'',supply:p.oilRates?String(p.oilRates[1]*3600):'',loss:p.oilRates?String(p.oilRates[2]*3600):'',rateSource:p.rateSource??''}))};
}
function numericCSV(r:CycleResult){
 const cols=['time_s','phase_index','rpm','temperature_C','power_W','nu_mm2_s','kappa','bound_oil_kg','reservoir_oil_kg','contact_oil_kg','lost_oil_kg','oil_balance_kg','input_J','loss_J','energy_balance_J'];
 return [cols.join(';'),...r.points.map(p=>[p.time_s,p.phase+1,p.rpm,p.T_C,p.power_W,p.nu_mm2_s,p.kappa,...(p.oil_kg??[null,null,null,null]),p.oil_balance_kg,p.input_J,p.loss_J,p.energy_balance_J].map(v=>v==null?'':String(v)).join(';'))].join('\r\n')+'\r\n';
}
function compile(d:Draft,c:StudyContext):CycleSpec{
 const m=c.material,b=c.node;
 // A catalogue TDS is never replaced with an assumed viscosity. If the
 // selected passport cannot support Walther, the thermal calculation proceeds.
 const viscosity=d.evidence==='user_data'&&m.reference.trim()&&m.nu40_mm2_s!=null&&m.nu100_mm2_s!=null&&m.nu40_mm2_s>=m.nu100_mm2_s&&m.nu100_mm2_s>2.000001&&m.nu40_mm2_s<=1e6?{nu40:m.nu40_mm2_s,nu100:m.nu100_mm2_s,d:b.bore_mm,D:b.outer_mm,source:m.reference}:null;
 return {source:d.source,evidence:d.evidence,T0:number(d.T0,'Начальная T'),C_J_K:number(d.C,'Теплоёмкость'),viscosity,oil:d.oil?{grease_kg:number(d.mass,'Масса смазки')/1000,oil_fraction:number(d.fraction,'Доля масла')/100,reservoir_kg:number(d.reservoir,'Масло в резервуаре')/1000,contact_kg:number(d.contact,'Масло в контакте')/1000,source:d.oilSource}:null,phases:d.phases.map((p,i)=>({name:p.name.trim()||'Этап '+(i+1),seconds:number(p.seconds,'Длительность'),rpm:number(p.rpm,'Обороты'),Ta:number(p.Ta,'T среды'),torque_Nm:number(p.M,'Момент трения'),other_W:number(p.other,'Прочие теплопритоки'),H_W_K:number(p.H,'Теплоотдача'),oilRates:d.oil?[number(p.bleed,'Маслоотделение')/3600,number(p.supply,'Подпитка')/3600,number(p.loss,'Потери')/3600]:null,rateSource:d.oil?p.rateSource:null}))};
}
function CycleChart({r,oil=false}:{r:CycleResult;oil?:boolean}){
 const curves:{label:string;stroke:string;value:(p:CyclePoint)=>number}[]=oil?[
  {label:'Связанное',stroke:'#607b9c',value:p=>p.oil_kg![0]*1000},
  {label:'Резервуар',stroke:'#087e87',value:p=>p.oil_kg![1]*1000},
  {label:'Контакт',stroke:'#bd7524',value:p=>p.oil_kg![2]*1000},
  {label:'Ушедшее',stroke:'#b6495a',value:p=>p.oil_kg![3]*1000}
 ]:[{label:'Температура',stroke:'#087e87',value:p=>p.T_C}];
 const values=r.points.flatMap(p=>curves.map(c=>c.value(p))),lo=oil?0:Math.min(...values),hi=Math.max(lo+.001,...values),span=hi-lo,t=r.final.time_s;
 const x=(s:number)=>48+s/t*582,y=(v:number)=>143-(v-lo)/span*125;
 return <div className="gl-chart gl-cycle-chart"><h3>{oil?'Баланс масла, г':'Температура во времени, °C'}</h3><svg viewBox="0 0 660 182" role="img" aria-label={oil?'Массы масла по зонам':'График температуры рабочего цикла'}>
 <path d="M48 18V143H630" fill="none" stroke="#718096"/>{r.segments.slice(1).map((s,i)=><line key={i} x1={x(s.start_s)} y1="18" x2={x(s.start_s)} y2="143" stroke="#c1cbd2" strokeDasharray="4 4"/>)}
 {curves.map(c=><polyline key={c.label} points={r.points.map(p=>x(p.time_s)+','+y(c.value(p))).join(' ')} fill="none" stroke={c.stroke} strokeWidth="2.4"/>)}
 <text x="3" y="21" fontSize="11">{fmt(hi,2)}</text><text x="3" y="143" fontSize="11">{fmt(lo,2)}</text><text x="48" y="165" fontSize="11">0 с</text><text x="630" y="165" textAnchor="end" fontSize="11">{fmt(t,1)} с</text></svg><div className="actions">{curves.map(c=><span key={c.label}><svg width="20" height="10" aria-hidden="true"><line x1="0" x2="18" y1="5" y2="5" stroke={c.stroke} strokeWidth="3"/></svg> {c.label}</span>)}</div></div>
}
export function CyclePanel({context:c,download,onLink,onHelp}:{context:StudyContext;onHelp:()=>void;download:(name:string,data:string,mime:string)=>void;onLink?:(r:{id:string;digest:string}|null)=>void}){
 const [draft,setDraft]=useState<Draft>(()=>empty(c)),[result,setResult]=useState<CycleResult|null>(null),[problem,setProblem]=useState<InputProblem|null>(null);
 const setError=(e:unknown)=>setProblem(asProblem(e));
 const [historical,setHistorical]=useState<CycleReport|null>(null),[digest,setDigest]=useState(''),[name,setName]=useState(''),[rows,setRows]=useState<CycleEntry[]>([]),[busy,setBusy]=useState(false),[archiveError,setArchiveError]=useState('');
 const mounted=useRef(true),operation=useRef(false),contextRef=useRef(c),previousContext=useRef(c);contextRef.current=c;
 useEffect(()=>{mounted.current=true;return()=>{mounted.current=false}},[]);
 useEffect(()=>{if(previousContext.current===c)return;previousContext.current=c;if(!historical){setResult(null);setDigest('');setError('Общий режим изменён. Ввод этапов сохранён; проверьте условия и пересчитайте цикл.')}onLink?.(null)},[c]);
 const update=(d:Draft)=>{if(operation.current)return;setDraft(d);setResult(null);setError('');setHistorical(null);setDigest('');setArchiveError('');onLink?.(null)};
 const report=():CycleReport|null=>historical??(result?{schema:'tribolab.grease-cycle-report',version:1,approved:false,context:c,result}:null);
 function accept(reply:CycleReply){setHistorical(reply.report);setResult(reply.report.result);setDraft(draftFromSpec(reply.report.result.spec));setDigest(reply.digest);setError('')}
 async function action(fn:()=>Promise<void>){if(operation.current)return;operation.current=true;setBusy(true);setArchiveError('');try{await fn()}catch(e){if(mounted.current)setArchiveError(e instanceof Error?e.message:String(e))}finally{operation.current=false;if(mounted.current)setBusy(false)}}
 async function refresh(){const list=await rpc<CycleEntry[]>('grease.cycle.list');if(mounted.current)setRows(list)}
 async function save(){const value=report();if(!value)return;await action(async()=>{const row=await rpc<CycleEntry>('grease.cycle.save',{name:name.trim()||'Рабочий цикл L1',report:value});if(mounted.current){setDigest(row.digest);setName(row.name);if(contextRef.current===c&&contextKey(value.context)===contextKey(c))onLink?.({id:row.id,digest:row.digest});await refresh()}})}
 async function load(row:CycleEntry){await action(async()=>{const reply=await rpc<CycleReply>('grease.cycle.load',{id:row.id});if(!mounted.current)return;if(reply.digest!==row.digest)throw Error('Запись изменилась после открытия списка');accept(reply);setName(row.name);if(contextRef.current===c&&contextKey(reply.report.context)===contextKey(c))onLink?.({id:row.id,digest:row.digest});else setArchiveError('Архивный цикл относится к другому контексту; к текущему L1 не привязан.')})}
 async function importReport(f:File){await action(async()=>{if(f.size>800*1024)throw Error('Файл цикла превышает 800 КиБ');const raw=JSON.parse(await f.text());const reply=await rpc<CycleReply>('grease.cycle.inspect',{report:raw});if(mounted.current){accept(reply);setName(f.name.slice(0,100));onLink?.(null)}})}
 const resultContext=historical?.context??c;
 const editedOrigin=(scope:string)=>draft.evidence==='demonstration'?'Учебный сценарий; '+scope+' изменены вручную, не измерения.':manualOrigin(scope);
 const set=(key:keyof Draft,value:string|boolean)=>{
  const next={...draft,[key]:value};
  if(draft[key]===value)return;
  if(['mass','fraction','reservoir','contact','oil'].includes(key))next.oilSource=editedOrigin('состав и исходные массы');
  else next.source=editedOrigin('параметры цикла')+(draft.source.includes('При создании перенесены')?' '+draft.source.slice(draft.source.indexOf('При создании перенесены')):'');
  update(next)
 };
 const setPhase=(i:number,key:keyof PhaseDraft,value:string)=>{
  if(operation.current||historical||draft.phases[i][key]===value)return;
  if(key==='name'){
   const next={...draft,phases:draft.phases.map((p,j)=>j===i?{...p,name:value}:p)};
   const label=value.trim()||'Этап '+(i+1);
   // Rename the current report only; numeric samples and archived records stay intact.
   setDraft(next);setResult(old=>old?{...old,spec:{...old.spec,phases:old.spec.phases.map((p,j)=>j===i?{...p,name:label}:p)},segments:old.segments.map((s,j)=>j===i?{...s,name:label}:s)}:null);
   setDigest('');if(problem?.field==='phase-'+i+'-name')setError('');onLink?.(null);return
  }
  const transfer=['bleed','supply','loss'].includes(key);
  update({...draft,source:transfer?draft.source:editedOrigin('параметры цикла')+(draft.source.includes('При создании перенесены')?' '+draft.source.slice(draft.source.indexOf('При создании перенесены')):''),phases:draft.phases.map((p,j)=>j===i?{...p,[key]:value,...(transfer?{rateSource:editedOrigin('коэффициенты переноса масла')}: {})}:p)})
 };
 const calculate=()=>{if(historical||operation.current)return;setResult(null);setError('');setDigest('');onLink?.(null);try{checkCycle(draft);setResult(runCycle(compile(draft,c)))}catch(e){setError(e)}};
 const input=(key:'source'|'T0'|'C'|'mass'|'fraction'|'reservoir'|'contact'|'oilSource',label:string,text=false)=><label className="field" key={key}><span>{label}</span><input aria-label={label} data-gl-field={key} aria-invalid={problem?.field===key} inputMode={text?'text':'decimal'} maxLength={text?1000:60} value={draft[key]} onChange={e=>set(key,e.target.value)}/><FieldGuide group="cycle" field={key}/></label>;
 const phaseInput=(i:number,p:PhaseDraft,key:keyof PhaseDraft,label:string,text=false)=><label className="field" key={key}><span>{label}</span><input aria-label={'Этап '+(i+1)+' · '+label} data-gl-field={'phase-'+i+'-'+key} aria-invalid={problem?.field==='phase-'+i+'-'+key} inputMode={text?'text':'decimal'} maxLength={key==='name'?80:text?1000:60} value={p[key]} onChange={e=>setPhase(i,key,e.target.value)}/><FieldGuide group="cycle" field={key}/></label>;
 return <section className="panel gl-cycle" data-testid="gl-cycle" data-gl-work-busy={busy} data-gl-form>
 <div className="sectionhead"><div><h2>Рабочий цикл · тепловой баланс и подпитка</h2><p className="muted">Последовательные режимы запуска, работы, останова и реверса. Это отдельная модель L1; с течением цилиндрического слоя L2 пока не связана.</p></div><span className="tag">{draft.evidence==='demonstration'?'Учебные параметры':'Ввод исследователя'}</span></div>
 <div className="actions"><button type="button" data-testid="gl-cycle-demo" disabled={busy} onClick={()=>{update(demo());setName('')}}>Учебный цикл</button><button type="button" disabled={busy} onClick={()=>{update(empty(c));setName('')}}>Ввод своих данных</button><button type="button" className="quick-text-link" data-testid="gl-help-open-cycle" onClick={onHelp}>Как заполнить цикл ↗</button></div>
 {historical&&<div className="notice" data-testid="gl-cycle-historical"><b>Архивный отчёт · только чтение</b><p>Сохранённый узел: {resultContext.node.designation||'Не выбран'} / {resultContext.node.housing||'Без корпуса'} · {resultContext.material.name||'Смазка не задана'}. Режим и источники относятся к архивному снимку, а не к текущему узлу.</p><button type="button" data-testid="gl-cycle-copy" disabled={busy} onClick={()=>{update(draftFromSpec(historical.result.spec));setName('')}}>Редактировать копию для текущего узла</button><p className="muted">Копирование сбрасывает результат и требует нового расчёта по текущему паспорту; исходный архив не меняется.</p></div>}
 <div className="dev110-lab-workbench"><section className="dev110-lab-inputs"><h3>Исходные данные цикла</h3><fieldset disabled={busy||!!historical} style={{border:0,padding:0,margin:0,minWidth:0}}>
 <div className="fields">{input('T0','Начальная T, °C')}{input('C','Теплоёмкость, Дж/К')}</div><p className="muted" data-testid="gl-cycle-origin">{draft.source}</p>
 <label className="confirm"><input type="checkbox" checked={draft.oil} onChange={e=>set('oil',e.target.checked)}/>Включить баланс масла по измеренным скоростям переноса</label>
 {draft.oil&&<div className="gl-source"><p><b>Исходный запас:</b> вся масса смазки вместе с исходным свободным маслом. Непереносимая часть остаётся постоянной; масло распределяется по четырём отсекам.</p><div className="fields">{input('mass','Начальная масса всего образца, г')}{input('fraction','Массовая доля масла, %')}{input('reservoir','Свободное масло в резервуаре, г')}{input('contact','Исходное масло в контакте, г')}</div><p className="muted" data-testid="gl-cycle-oil-origin">{draft.oilSource}</p><p className="notice">Коэффициенты переноса задаются для каждого режима, 1/ч. Из NLGI и статического маслоотделения они не рассчитываются. Масса масла в контакте — запас модели, не толщина EHL и не доказательство достаточной подпитки.</p></div>}
 <h3>Этапы цикла</h3><div className="gl-cycle-phases">{draft.phases.map((p,i)=><article className="gl-sample" key={i} data-testid={'gl-cycle-phase-'+i}><div className="sectionhead"><b>Этап {i+1}</b><button type="button" disabled={draft.phases.length===1} onClick={()=>update({...draft,phases:draft.phases.filter((_,j)=>j!==i)})}>Удалить</button></div>{phaseInput(i,p,'name','Название',true)}<div className="fields">{([['seconds','Длительность, с'],['rpm','Обороты со знаком, об/мин'],['Ta','T среды, °C'],['M','Момент трения, Н·м'],['other','Прочие теплопритоки, Вт'],['H','Теплоотдача, Вт/К']] as const).map(([k,l])=>phaseInput(i,p,k,l))}</div>{draft.oil&&<><div className="fields">{([['bleed','Связанное → резервуар, 1/ч'],['supply','Резервуар → контакт, 1/ч'],['loss','Контакт → потери, 1/ч']] as const).map(([k,l])=>phaseInput(i,p,k,l))}</div><p className="muted" data-testid={'gl-cycle-rate-origin-'+i}>{p.rateSource}</p></>}</article>)}</div>
 <div className="actions"><button type="button" disabled={draft.phases.length>=24} onClick={()=>update({...draft,phases:[...draft.phases,emptyPhase('Этап '+(draft.phases.length+1),c.operating.rpm)]})}>+ Добавить этап</button><button className="primary" type="button" data-testid="gl-cycle-run" onClick={calculate}>Рассчитать цикл</button></div></fieldset>
 <InputErrorNotice problem={problem} testId="gl-cycle-error" onHelp={onHelp}/></section>
 <section className="dev110-lab-outcomes" data-testid="dev110-outcome-cycle"><h3>Тепловой баланс и графики</h3>{!result&&<p className="muted">Заполните этапы и рассчитайте цикл.</p>}{result&&<div data-testid="gl-cycle-result"><div className="gl-kpis"><div><small>Длительность</small><b>{fmt(result.final.time_s)} с</b></div><div><small>Пиковая T</small><b>{fmt(result.peak_C)} °C</b></div><div><small>Конечная T</small><b>{fmt(result.final.T_C)} °C</b></div><div><small>Невязка энергии</small><b data-testid="gl-cycle-energy">{small(result.final.energy_balance_J)} Дж</b></div></div>
 {result.spec.viscosity?<p>В конце цикла: ν {fmt(result.final.nu_mm2_s)} мм²/с; κ {fmt(result.final.kappa)}. При T вне 40–100 °C вязкость не экстраполируется; при остановке κ не определён.</p>:<p className="muted">Оценка ν и κ не выполнялась: учебный сценарий или нет пригодной пары паспортных вязкостей с источником.</p>}
 <CycleChart r={result}/>{result.final.oil_kg&&<><CycleChart r={result} oil/><div className="gl-kpis">{['Связанное масло','Масло в резервуаре','Масло в контакте','Потери масла'].map((l,i)=><div key={i}><small>{l}</small><b>{fmt(result.final.oil_kg![i]*1000,5)} г</b></div>)}<div><small>Невязка массы масла</small><b data-testid="gl-cycle-oil">{small(result.final.oil_balance_kg)} кг</b></div></div></>}
 <div className="gl-scroll-table"><table><thead><tr><th>Этап</th><th>Начало T, °C</th><th>Конец T, °C</th><th>Мощность, Вт</th><th>Подвод, Дж</th><th>Отвод, Дж</th></tr></thead><tbody>{result.segments.map((s,i)=><tr key={i}><td>{s.name}</td><td>{fmt(s.start_C)}</td><td>{fmt(s.end_C)}</td><td>{fmt(s.power_W)}</td><td>{fmt(s.input_J)}</td><td>{fmt(s.loss_J)}</td></tr>)}</tbody></table></div>
 <div className="actions"><button type="button" data-testid="gl-cycle-export" disabled={busy} onClick={()=>download('tribolab-grease-cycle.json',JSON.stringify(report(),null,2),'application/json')}>Экспорт отчёта JSON</button><button type="button" data-testid="gl-cycle-csv" disabled={busy} onClick={()=>download('tribolab-grease-cycle-series.csv','\ufeff'+numericCSV(result),'text/csv;charset=utf-8')}>Экспорт ряда CSV (СИ)</button></div>
 <p className="muted">Модель {result.model} · не утверждённая норма · {result.spec.evidence==='demonstration'?'учебные':'ввод пользователя'}</p></div>}
 </section></div><section className="gl-source" data-testid="gl-cycle-archive"><h3>Архив рабочих циклов</h3><p>Сохраняются исходные данные, снимок узла и материала, модель и полный численный результат. При сохранении и открытии ядро независимо сверяет тепловой баланс и запасы масла.</p>
 <div className="actions"><label className="field"><span>Название цикла</span><input aria-label="Название цикла" maxLength={100} disabled={busy} value={name} onChange={e=>setName(e.target.value)}/></label><button type="button" data-testid="gl-cycle-save" disabled={busy||!result} onClick={()=>void save()}>Сохранить цикл</button><button type="button" data-testid="gl-cycle-refresh" disabled={busy} onClick={()=>void action(refresh)}>Открыть архив</button><label className="filebutton">Импорт JSON цикла<input type="file" accept=".json,application/json" aria-label="Импорт JSON цикла" disabled={busy} onChange={e=>{const f=e.target.files?.[0];e.target.value='';if(f)void importReport(f)}}/></label></div>
 {digest&&<p data-testid="gl-cycle-digest">SHA-256: {digest}</p>}{archiveError&&<p role="alert" className="notice" data-testid="gl-cycle-archive-error">{archiveError}</p>}
 <div className="gl-archive">{rows.map(row=><div className="archive" key={row.id} data-testid="gl-cycle-row"><div><b>{row.name}</b><small>{row.created.slice(0,10)} · {row.digest.slice(0,12)}</small></div><button type="button" data-testid="gl-cycle-load" disabled={busy} onClick={()=>void load(row)}>Открыть</button></div>)}</div>
 </section>
 <div className="gl-source"><h3>Физические модели и ограничения</h3><p>{MODEL_SOURCES.thermal}</p><p>{MODEL_SOURCES.oil} <a href="https://doi.org/10.1080/10402000802687940" target="_blank" rel="noreferrer">Lugt ↗</a></p><p>{MODEL_SOURCES.limitation} <a href="https://store.astm.org/standards/d6184" target="_blank" rel="noreferrer">D6184</a> · <a href="https://store.astm.org/standards/d1742" target="_blank" rel="noreferrer">D1742</a>.</p><p>Коэффициенты идентифицируются отдельно по измерениям в соответствующем цикле; взаимная зависимость температуры, реологии, износа и маслоотделения не моделируется. Непрерывное время в пределах этапа; поэтапные переходы заданы пользователем. Научная валидация пока не выполнена.</p></div>
 </section>
}

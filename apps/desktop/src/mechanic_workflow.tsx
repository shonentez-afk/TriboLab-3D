/* Task-first presentation. No new engineering formula, applicability approval or catalogue inference. */
import {useMemo,useState} from 'react';
import type {ReactNode} from 'react';
import type {Catalog,Grease,Method,Param} from './types';
import type {GuideSpec} from './method_guide';
import type {FitContext} from './quick_recommendation';
import {assessMethod} from './quick_recommendation';
import {blankGrease,greaseIssue,materialRows,specialGreaseProfile} from './quick_catalog_model';
import {engineeringRange,engineeringUnit,sourceHint} from './engineering_fields';
import {methodGroups,methodGroup} from './method_groups';
import type {MethodGroup} from './method_groups';
import {practicalMethodRank} from './method_display_order';
import {fillModeRequired,generalFill,shownFillFields,zoneMode} from './fill_scope';
import {planningPrimary} from './planning_progress.mjs';
export type MechanicTask=MethodGroup|'replacement';
const tasks={...methodGroups,replacement:{name:'Подбор смазки A/B',help:'Сравнить паспорта текущей A и кандидата B без лабораторных испытаний.'}};
const order={candidate:0,clarify:1,different:2,blocked:3};
// One ranking for both the suggested buttons and the complete task selector.
// This is navigation, not a substitute for the engine or OEM confirmation.
export function rankMechanicMethods(methods:Method[],specs:GuideSpec[],task:MechanicTask,context:Omit<FitContext,'operation'|'local'>,local:Record<string,Record<string,Param>>){
 const byId=new Map(specs.map(s=>[s.id,s]));
 return methods.filter(m=>task!=='replacement'&&methodGroup(m.id)===task&&byId.get(m.id)?.enabled)
  .map(m=>({m,fit:assessMethod(m,byId.get(m.id),{...context,local:local[m.id]??{},operation:''})}))
  .sort((a,b)=>practicalMethodRank(a.m.id,task,context)-practicalMethodRank(b.m.id,task,context)||order[a.fit.state]-order[b.fit.state]||a.fit.missing-b.fit.missing||a.m.name.localeCompare(b.m.name,'ru'));
}
const taskButtons:MechanicTask[]=['relube','interval','fill','renew','replacement','life','feed','mechanics','research'];
type TaskControlsProps={task:MechanicTask;onTask:(t:MechanicTask)=>void;onAll:()=>void;disabled:boolean};
function MechanicTaskControls({task,onTask,onAll,disabled,compact=false}:TaskControlsProps&{compact?:boolean}){
 // Presentation only. The five everyday tasks always stay visible.
 // A selected specialist task also remains visible with the section folded.
 const [specialOpen,setSpecialOpen]=useState(false);
 const primaryTasks=taskButtons.slice(0,5),specialTasks=taskButtons.slice(5);
 const taskButton=(key:MechanicTask,hidden=false)=><button type="button" className={task===key?'primary':''} key={key} aria-pressed={task===key} data-task={key} data-shortcut={primaryTasks.includes(key)?'primary':'special'} hidden={hidden} disabled={disabled} onClick={()=>{if(primaryTasks.includes(key))setSpecialOpen(false);onTask(key)}}>{tasks[key].name}</button>;
 const choices=<div className="mechanic-task-buttons" role="group" aria-label="Задача обслуживания">{compact?<>{primaryTasks.map(key=>taskButton(key))}<button type="button" className="dev97-special-toggle" data-testid="dev97-special-toggle" aria-expanded={specialOpen} aria-controls="dev97-special-tasks" onClick={()=>setSpecialOpen(open=>!open)}>{specialOpen?'Свернуть спецрасчёты':'Спецрасчёты'}</button><div className="dev97-special-tasks" id="dev97-special-tasks">{specialTasks.map(key=>taskButton(key,!specialOpen&&task!==key))}</div></>:taskButtons.map(key=>taskButton(key))}</div>;
 const all=task!=='replacement'&&<button type="button" className="quick-text-link" data-testid="mechanic-task-methods" disabled={disabled} onClick={onAll}>{compact?'Все методики задачи':'Все методики для этой задачи'}</button>;
 const help=<p className="muted" data-testid="mechanic-task-help">{tasks[task].help}</p>;
 return compact?<><h2 className="dev82-task-label">Задача</h2>{choices}{all}{help}</>:<>
  <div className="mechanic-task-head"><h2>Что необходимо сделать?</h2>{all}</div>
  {choices}{help}
 </>;
}
export function MechanicTaskBar(props:TaskControlsProps){
 return <section className="panel mechanic-task dev82-task-bar" data-testid="mechanic-task"><MechanicTaskControls {...props} compact/></section>;
}
export function MechanicTaskPanel({task,onTask,methods,specs,context,local,onChoose,onAll,onGrease,disabled,hasNode,children,splitControls=false,currentMethodId}:{task:MechanicTask;onTask:(t:MechanicTask)=>void;methods:Method[];specs:GuideSpec[];context:Omit<FitContext,'operation'|'local'>;local:Record<string,Record<string,Param>>;onChoose:(id:string)=>void;onAll:()=>void;onGrease:()=>void;disabled:boolean;hasNode:boolean;children?:ReactNode;splitControls?:boolean;currentMethodId?:string}){
 const options=useMemo(()=>rankMechanicMethods(methods,specs,task,context,local).filter(x=>x.fit.state==='candidate'||x.fit.state==='clarify'),[task,methods,specs,context,local]);
 const [alternativesFor,setAlternativesFor]=useState<MechanicTask|null>(null);
 const alternativesOpen=alternativesFor===task;
 const recommended=options[0]?.m.id;
 const extraCount=options.filter(({m})=>m.id!==recommended&&m.id!==currentMethodId).length;
 return <section className="panel mechanic-task" data-testid={splitControls?'mechanic-context':'mechanic-task'}>
  {!splitControls&&<MechanicTaskControls task={task} onTask={onTask} onAll={onAll} disabled={disabled}/>}
  {children&&<div className="dev8-context">{children}</div>}
  {task==='replacement'?<button type="button" className="primary" data-testid="mechanic-open-ab" onClick={onGrease} disabled={disabled}>К сравнению смазок A/B ↓</button>:<>
   {hasNode?<><h3>Методика для этих условий</h3>
   <p className="muted">Применимость сверяйте по источнику.</p>
   <div className="mechanic-method-options">{(splitControls?options:options.slice(0,3)).map(({m,fit})=><div hidden={splitControls&&!alternativesOpen&&m.id!==recommended&&m.id!==currentMethodId} className="mechanic-method-row" key={m.id} data-testid="mechanic-method-row" data-method-id={m.id} data-current={m.id===currentMethodId} aria-current={m.id===currentMethodId?true:undefined}><div>{splitControls&&m.id===recommended&&<small className="dev110-recommended">Основной вариант для проверки</small>}<b>{m.name}</b><small>{specs.find(s=>s.id===m.id)?.scope_info?.label??'Объект не подтверждён'}</small><small>{fit.state==='candidate'?'По известным условиям подходит.':fit.reasons.join(' ')||'Уточнить исходные данные.'}</small></div><button type="button" disabled={disabled} onClick={()=>onChoose(m.id)}>{m.id===currentMethodId?'К расчёту':'Выбрать'}</button></div>)}</div>
   {splitControls&&extraCount>0&&<button type="button" className="quick-text-link dev110-alternative-toggle" data-testid="dev110-alternative-toggle" aria-expanded={alternativesOpen} onClick={()=>setAlternativesFor(alternativesOpen?null:task)}>{alternativesOpen?'Скрыть альтернативы':'Другие варианты ('+extraCount+')'}</button>}
   {!options.length&&<p className="notice">По известным условиям нет подходящих активных методов. Уточните узел или откройте полный список — недоступные методики не будут скрыты.</p>}
   </>:<p className="muted">Укажите точное исполнение узла или подшипника.</p>}
  </>}
 </section>;
}
// The checklist mirrors the actual active form, including fields that the
// engine marks optional in the common schema but requires in one fill mode.
// It reports omissions only; numerical ranges and OEM guards still run in the
// independent preview / calculation engine, not in this checklist.
export function MechanicMissingFields({id,spec,shared,params,onFocusField,navigationDisabled=false}:{id:string;spec:GuideSpec;shared:Record<string,Param>;params:Record<string,Param>;onFocusField?:(kind:'shared'|'local',key:string)=>void;navigationDisabled?:boolean}){
 const plan=planningPrimary(id);
 const missing=[...spec.shared.filter(f=>!f.optional&&(f.when!=='hot'||typeof shared.temperature_c==='number'&&shared.temperature_c>70)).map(f=>({f,value:shared[f.key],kind:'shared' as const,scope:'primary' as const})),
  ...shownFillFields(id,spec.local,params).filter(f=>(!f.optional||fillModeRequired(id,f.key,params))&&!(f.type==='number'&&f.min===f.max)).map(f=>({f,value:params[f.key],kind:'local' as const,scope:plan&&!plan.includes(f.key)?'full' as const:'primary' as const}))]
  .filter(({f,value})=>value===null||value===undefined||value===''||(generalFill(id)&&f.key==='zones_confirmed'&&value!=='yes'));
 if(!missing.length)return null;
 const primary=missing.filter(x=>x.scope==='primary'),full=missing.filter(x=>x.scope==='full');
 const items=(rows:typeof missing)=><ul>{rows.map(({f,scope,kind})=><li key={kind+':'+f.key} data-missing-key={f.key} data-missing-scope={scope}>{onFocusField?<button type="button" className="dev99-field-jump" data-testid="dev99-field-jump" disabled={navigationDisabled} onClick={()=>onFocusField(kind,f.key)}>{f.label}{f.unit?' · '+engineeringUnit(f.unit):''}</button>:<b>{f.label}{f.unit?' · '+engineeringUnit(f.unit):''}</b>}{(!onFocusField||f.key==='zones_confirmed')&&<span>{f.key==='zones_confirmed'?'Подтвердите границы и отсутствие двойного учёта всех зон.':'Где взять: '+(sourceHint(id,f)??engineeringRange(id,f))+'.'}</span>}{f.key==='width_mm'&&<small>{f.label.includes('(SKF)')?'Для SKF пополнения берётся именно полная осевая величина T или H по каталогу точного исполнения, не ширина B и не габарит корпуса.':'Пример: у конического 30205 полная ширина T = 16,25 мм не равна ширине B; B брать только из чертежа точного исполнения.'}</small>}</li>)}</ul>;
 return <section className="mechanic-missing" data-testid="mechanic-missing" data-primary-missing={primary.length} data-full-missing={full.length} aria-label="Недостающие исходные данные">
  <b>{primary.length?(plan?'Не хватает основных данных':'Не хватает данных')+' ('+primary.length+')':'Для полного расчёта и паспорта — не хватает данных ('+full.length+')'}</b>
  <p>{plan?'Независимые показатели используют только свои исходные данные. Дополнительные поля нужны для полного расчёта.':'Пропуски выбранного расчёта. Не подставляйте пример или усреднённое значение.'}</p>
  {onFocusField&&<p className="muted">Нажмите на название, чтобы перейти к полю ввода.</p>}
  {generalFill(id)&&zoneMode(id,params)&&<p>Укажите все отдельные зоны. Ноль — только подтверждённое отсутствие полости; для отсутствующей полости заполнение 0%.</p>}
  {primary.length>0&&items(primary)}
  {full.length>0&&<>{primary.length>0&&<b>Для полного расчёта и паспорта ({full.length})</b>}{items(full)}</>}
  {id==='T-SKF'&&<p className="notice" data-testid="skf-t0-guide"><b>SKF t₀:</b> SKF Rolling bearings, PUB BU/P1 17000/1 EN (2018), раздел B.4, стр. 112, diagram 2. Используются шкалы n × dₘ × b_f (мм/мин) и C/P; по кривой считывают базовый интервал t₀ в часах. Например, для выбранных n, среднего диаметра dₘ, коэффициента b_f и отношения C/P найдите точку на исходной диаграмме и считайте t₀ по её шкале, а не по произвольной оценке. Откройте оригинальные страницы рядом с расчётом.</p>}
 </section>;
}
const str=(v:string|null|undefined)=>v?.trim()||'Неизвестно';
const num=(v:number|null|undefined,u:string)=>v==null?'Неизвестно':v.toLocaleString('ru-RU',{maximumFractionDigits:4})+(u?' '+u:'');
// Temporary passport B only: raw optional numeric inputs distinguish an empty
// field from invalid text. No catalogue edit, working-material setter or RPC.
const manualBNumberFields=[
 {key:'nu40',label:'B: вязкость при 40 °C, мм²/с',min:0,max:1e6,positive:true},
 {key:'nu100',label:'B: вязкость при 100 °C, мм²/с',min:0,max:1e6,positive:true},
 {key:'t_min',label:'B: нижняя рабочая температура, °C',min:-100,max:500,positive:false},
 {key:'t_max',label:'B: верхняя рабочая температура, °C',min:-100,max:500,positive:false},
] as const;
type ManualBNumber=typeof manualBNumberFields[number]['key'];
function passportNumber(raw:string):number|null{
 const t=raw.trim();
 if(!/^[+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+)(?:[eE][+-]?\d+)?$/.test(t))return null;
 const n=Number(t.replace(',','.'));return Number.isFinite(n)?n:null;
}
function ManualBEditor({initial,disabled,onConfirm,onCancel}:{initial:Grease;disabled:boolean;onConfirm:(profile:Grease)=>void;onCancel:()=>void}){
 const [draft,setDraft]=useState(initial);
 const [raw,setRaw]=useState<Record<ManualBNumber,string>>(()=>Object.fromEntries(manualBNumberFields.map(({key})=>[key,initial[key]==null?'':String(initial[key])])) as Record<ManualBNumber,string>);
 function edit<K extends keyof Grease>(key:K,value:Grease[K]){setDraft(old=>({...old,[key]:value}))}
 const parsed=Object.fromEntries(manualBNumberFields.map(({key})=>[key,passportNumber(raw[key])])) as Record<ManualBNumber,number|null>;
 const invalid=manualBNumberFields.filter(({key,min,max,positive})=>{const n=parsed[key];return raw[key].trim()!==''&&(n===null||n<min||n>max||positive&&n<=0)});
 const profile:Grease={...draft,...parsed,name:draft.name.trim(),reference:draft.reference.trim(),base_oil:draft.base_oil.trim(),thickener:draft.thickener.trim()};
 const issue=invalid.length?'Исправьте числовые поля или оставьте неизвестные пустыми.':specialGreaseProfile(profile)?'Это обозначение специального профиля, а не товарной смазки.':greaseIssue(profile);
 return <section className="dev95-manual-b" data-testid="dev95-manual-b">
 <h3>Смазка B по паспорту / TDS</h3><p className="muted">Укажите точную марку и источник. Остальные поля заполните только по наличию данных. Пустое поле = неизвестно, не ноль. Кандидат используется только в текущем сравнении и не сохраняется после перезапуска.</p>
 <fieldset disabled={disabled} className="simple-fields">
 <label className="field"><span>Точная марка B</span><input aria-label="Точная марка B" maxLength={100} value={draft.name} onChange={e=>edit('name',e.target.value)}/></label>
 <label className="field"><span>NLGI B</span><select aria-label="NLGI B" value={draft.nlgi??''} onChange={e=>edit('nlgi',e.target.value||null)}><option value="">Неизвестно</option>{['000','00','0','1','2','3','4','5','6','1-2','2-3'].map(n=><option key={n}>{n}</option>)}</select></label>
 <label className="field"><span>Тип загустителя B</span><input aria-label="Тип загустителя B" maxLength={150} value={draft.thickener} onChange={e=>edit('thickener',e.target.value)}/></label>
 <label className="field"><span>Базовое масло B</span><input aria-label="Базовое масло B" maxLength={150} value={draft.base_oil} onChange={e=>edit('base_oil',e.target.value)}/></label>
 {manualBNumberFields.map(({key,label})=><label key={key} className="field"><span>{label}</span><input aria-label={label} inputMode="decimal" value={raw[key]} aria-invalid={invalid.some(f=>f.key===key)} onChange={e=>setRaw(old=>({...old,[key]:e.target.value}))}/></label>)}
 <label className="field dev95-source-field"><span>Источник B (TDS, номер или дата редакции)</span><textarea rows={2} maxLength={1000} aria-label="Источник B" value={draft.reference} onChange={e=>edit('reference',e.target.value)}/></label>
 </fieldset>
 {issue&&<p className="notice" data-testid="dev95-manual-b-issue">{issue}</p>}
 <div className="actions"><button type="button" className="primary" data-testid="dev95-apply-b" disabled={disabled||!!issue} onClick={()=>{if(!disabled&&!issue)onConfirm(profile)}}>Применить только к сравнению B</button><button type="button" data-testid="dev95-cancel-b" onClick={onCancel}>Отмена</button></div>
 </section>;
}
export function MechanicGreaseAB({catalog,current,temperature,rpm,node,disabled,onChooseA}:{catalog:Catalog|null|undefined;current:Grease|null;temperature:number|null;rpm:number|null;node:string;disabled:boolean;onChooseA:()=>void}){
 const [query,setQuery]=useState(''),[onlyTemperature,setOnlyTemperature]=useState(false),[candidate,setCandidate]=useState<Grease|null>(null),[showMatches,setShowMatches]=useState(false),[candidateId,setCandidateId]=useState<string|null>(null);
 const [draftB,setDraftB]=useState<Grease|null>(null),[manualLookupOpen,setManualLookupOpen]=useState(false);
 const manualCandidate=!!candidate&&candidateId===null;
 const rows=useMemo(()=>materialRows(catalog),[catalog]);
 const normal=(v:string)=>v.toLocaleLowerCase('ru').replace(/\s+/g,'');
 const matches=rows.filter(r=>normal(r.profile.name+' '+(r.meta?.aliases??[]).join(' ')).includes(normal(query)));
 const specialOnly=query.trim()!==''&&matches.length>0&&matches.every(r=>!!specialGreaseProfile(r.profile));
 const choices=matches.filter(r=>!specialGreaseProfile(r.profile)).filter(r=>!onlyTemperature||temperature===null||r.profile.t_min!==null&&r.profile.t_max!==null&&temperature>=r.profile.t_min&&temperature<=r.profile.t_max).slice(0,12);
 const visibleChoices=showMatches||query.trim()?choices:choices.slice(0,4);
 const specialA=specialGreaseProfile(current);
 const passportA=specialA?null:current;
 const items:[string,string,string,boolean][]=[
  ['NLGI',str(passportA?.nlgi),str(candidate?.nlgi),true],
  ['Тип загустителя',str(passportA?.thickener),str(candidate?.thickener),true],
  ['Базовое масло',str(passportA?.base_oil),str(candidate?.base_oil),true],
  ['Вязкость при 40 °C',num(passportA?.nu40,'мм²/с'),num(candidate?.nu40,'мм²/с'),true],
  ['Вязкость при 100 °C',num(passportA?.nu100,'мм²/с'),num(candidate?.nu100,'мм²/с'),true],
  ['Рабочая температура от',num(passportA?.t_min,'°C'),num(candidate?.t_min,'°C'),true],
  ['Рабочая температура до',num(passportA?.t_max,'°C'),num(candidate?.t_max,'°C'),true],
  ['Источник / паспорт',str(current?.reference),str(candidate?.reference),false],
 ];
 const gaps=items.filter(([,a,b])=>a==='Неизвестно'||b==='Неизвестно').map(([label])=>label);
 const outside=(g:Grease|null)=>!!g&&temperature!==null&&((g.t_min!==null&&temperature<g.t_min)||(g.t_max!==null&&temperature>g.t_max));
 return <section className="panel mechanic-ab dev93-ab" data-testid="mechanic-grease-ab"><h2>Сравнение смазок A/B</h2>
 <p className="muted">A — текущая смазка из расчёта. B — кандидат из справочника или введённый по паспорту. Узел: <b>{node||'ещё не выбран'}</b>; n: {num(rpm,'об/мин')}; рабочая T: {num(temperature,'°C')}. Вводить эти параметры повторно не нужно.</p>
 <div className="mechanic-ab-choices"><div><b>A · текущая</b><p>{current?.name||'Не выбрана'}</p>{specialA&&<p className="notice" data-testid="dev94-special-a">Это {specialA}, не паспорт товарной марки. Уточните A.</p>}<button type="button" data-testid="dev93-choose-a" onClick={onChooseA} disabled={disabled}>{current?'Уточнить A':'Выбрать A'}</button></div><div><b>B · кандидат</b><p>{candidate?.name||'Не выбран'}</p>{manualCandidate&&<p className="notice" data-testid="dev95-manual-b-selected">Ввод пользователя · источник не проверен программой</p>}
 {!draftB&&<div className="actions"><button type="button" data-testid="dev95-open-b" onClick={()=>setDraftB(manualCandidate&&candidate?structuredClone(candidate):blankGrease())} disabled={disabled}>{manualCandidate?'Уточнить B по паспорту':'Ввести B по паспорту'}</button>{manualCandidate&&<button type="button" data-testid="dev95-catalog-b" disabled={disabled} aria-expanded={manualLookupOpen} onClick={()=>setManualLookupOpen(v=>!v)}>{manualLookupOpen?'Свернуть справочник':'Выбрать B из справочника'}</button>}</div>}
 {draftB&&<p className="muted">Прежний B не изменится до подтверждения.</p>}
 {!draftB&&(!manualCandidate||manualLookupOpen)&&<><label className="field"><span>Марка или серия B</span><input aria-label="Поиск кандидата B" disabled={disabled} value={query} onChange={e=>{setQuery(e.target.value);setShowMatches(false)}} placeholder="Марка, серия или оставьте пустым"/></label>
 <label className="confirm"><input type="checkbox" checked={onlyTemperature} onChange={e=>setOnlyTemperature(e.target.checked)} disabled={disabled||temperature===null}/> Только карточки с указанным диапазоном для {temperature??'—'} °C</label>
 <p className="muted dev94-candidate-caption">Карточки справочника, не рекомендации.</p>
 <div className="mechanic-ab-results">{visibleChoices.map(r=><button type="button" key={r.id} disabled={disabled} data-testid="mechanic-grease-B" aria-pressed={candidateId===r.id} onClick={()=>{setCandidateId(r.id);setCandidate(structuredClone(r.profile));setManualLookupOpen(false)}}>{r.profile.name} · NLGI {r.profile.nlgi??'неизвестен'} · {r.profile.reference?'источник указан':'источник не указан'}</button>)}{!choices.length&&<p data-testid="dev94-ab-no-match">{specialOnly?'Учебные и исследовательские профили не являются товарными марками; они остаются в калькуляторе и лаборатории.':onlyTemperature?'Нет карточек с указанным диапазоном. Снимите фильтр или уточните паспорт.':'Марка не найдена. Не заменяйте отсутствующую карточку другой смазкой; введите B по паспорту точного продукта.'}</p>}</div>{!query.trim()&&choices.length>4&&<button type="button" className="quick-text-link" aria-expanded={showMatches} data-testid="dev93-more-b" onClick={()=>setShowMatches(v=>!v)}>{showMatches?'Свернуть список':'Ещё кандидаты ('+(choices.length-4)+')'}</button>}</>}</div></div>
 {draftB&&<ManualBEditor initial={draftB} disabled={disabled} onCancel={()=>setDraftB(null)} onConfirm={profile=>{setCandidateId(null);setCandidate(structuredClone(profile));setDraftB(null);setManualLookupOpen(false)}}/>}
 {candidate&&!draftB&&<>
 <p className="notice" data-testid="mechanic-ab-decision">{!current?'Сначала выберите A из паспортного справочника. ':specialA?'A не является товарной маркой; паспортное сравнение с ней невозможно. ':''}{outside(passportA)||outside(candidate)?'Рабочая температура вне указанного паспортного диапазона одной из смазок. ':''}{manualCandidate?'Паспортные данные B введены пользователем, источник не проверен программой. ':''}Нет подтверждения совместимости загустителей и смешиваемости. Совпадение NLGI не является разрешением на смешивание или переход без проверки OEM, TDS и процедуры удаления старой смазки.</p>
 <h3>Паспортные характеристики</h3><div className="tablewrap"><table className="mechanic-ab-table" data-testid="mechanic-ab-table"><thead><tr><th>Характеристика</th><th>A · {current?.name||'не выбрана'}</th><th>B · {candidate.name}</th></tr></thead><tbody>{items.filter(([,,,property])=>property).map(([name,a,b])=><tr key={name}><th scope="row">{name}</th><td>{a}</td><td>{b}</td></tr>)}</tbody></table></div>

 {gaps.length>0&&<p data-testid="mechanic-ab-missing"><b>Отсутствуют паспортные данные:</b> {gaps.join('; ')}. Запросите TDS производителя для точного артикула и проверьте условия применения.</p>}
 <section className="dev93-ab-sources" data-testid="dev93-ab-sources"><h3>Источники и паспорта</h3><div className="dev93-ab-source-grid">{items.filter(([,,,property])=>!property).map(([name,a,b])=><div className="dev93-ab-source-pair" key={name}><article data-testid="dev93-ab-source-a"><b>A · {current?.name||'не выбрана'}</b><p>{a}</p></article><article data-testid="dev93-ab-source-b"><b>B · {candidate.name}</b>{manualCandidate&&<small>Ручной ввод пользователя · источник не проверен</small>}<p>{b}</p></article></div>)}</div></section>
 <p>Оценка предварительная: пригодность B и способ перехода не утверждены, перенос в план обслуживания недоступен.</p></>}
 </section>;
}

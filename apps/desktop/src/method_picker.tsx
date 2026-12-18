import {QuickSection} from './quick_sections';
import {useEffect,useId,useMemo,useState} from 'react';
import type {ReactNode} from 'react';
import {kind} from './result_labels';
import {assessMethod} from './quick_recommendation';
import type {FitContext,Fit} from './quick_recommendation';
import type {GuideSpec} from './method_guide';
import type {Method,Param} from './types';
import {operations} from './workspace_ux';
import {matchesOperation} from './calc_workspace';
import {methodGroup,methodGroups} from './method_groups';
import type {MethodGroup} from './method_groups';
import {practicalMethodRank} from './method_display_order';
const labels:Record<Fit['state'],string>={candidate:'Совпадает по известным условиям',clarify:'Нужно уточнить',different:'Другая область / противоречие',blocked:'Заблокировано по источнику'};
const shortLabels:Record<Fit['state'],string>={candidate:'Совпадают',clarify:'Уточнить',different:'Другие / конфликт',blocked:'Заблокированы'};
const order:Record<Fit['state'],number>={candidate:0,clarify:1,different:2,blocked:3};
type Props={initialPurpose?:MethodGroup|'';compact?:boolean;methods:Method[];specs:GuideSpec[];activeId?:string;filters?:ReactNode;objectFilter?:string;search?:string;onResetFilters?:()=>void;onEditConditions?:()=>void;context:Omit<FitContext,'local'|'operation'>;local:Record<string,Record<string,Param>>;onChoose:(id:string)=>void;onConditions:(v:Pick<FitContext,'construction'|'serviceable'|'route'|'metalCage'>)=>void;disabled:boolean};
export function MethodPicker({initialPurpose='',compact=false,methods,specs,activeId,filters,objectFilter='',search='',onResetFilters,onEditConditions,context,local,onChoose,onConditions,disabled}:Props){
 const [operation,setOperation]=useState(''),[group,setGroup]=useState<Fit['state']|'relevant'>('relevant'),[limit,setLimit]=useState(8),[purpose,setPurpose]=useState<MethodGroup|''>(initialPurpose);
 const [advanced,setAdvanced]=useState(false),advancedId=useId();
 const optionalFilters=[operation?'Операция: '+operations[operation]?.name:'',search.trim()?'Поиск: '+search.trim():'',objectFilter?'Объект: '+(specs.find(s=>s.scope_info?.object===objectFilter)?.scope_info?.label??objectFilter):''].filter(Boolean);
 useEffect(()=>setLimit(8),[objectFilter,search,purpose]);
 // Include blocked cards: discovery must not hide their source restrictions.
 const rows=useMemo(()=>{const byId=new Map(specs.map(s=>[s.id,s]));const query=search.toLocaleLowerCase('ru').trim();return methods.filter(m=>(!purpose||methodGroup(m.id)===purpose)&&(!objectFilter||byId.get(m.id)?.scope_info?.object===objectFilter)&&(!query||(m.name+' '+m.id+' '+(kind[m.kind]??m.kind)).toLocaleLowerCase('ru').includes(query))&&matchesOperation(m,operation)).map(m=>({m,object:byId.get(m.id)?.scope_info?.object??'',scope:byId.get(m.id)?.scope_info?.label??'Объект не подтверждён',fit:assessMethod(m,byId.get(m.id),{...context,local:local[m.id]??{},operation})})).sort((a,b)=>order[a.fit.state]-order[b.fit.state]||(compact&&['candidate','clarify'].includes(a.fit.state)&&a.fit.state===b.fit.state?practicalMethodRank(a.m.id,purpose,context)-practicalMethodRank(b.m.id,purpose,context):0)||a.fit.missing-b.fit.missing||a.m.name.localeCompare(b.m.name,'ru'))},[methods,specs,context,local,operation,objectFilter,search,purpose,compact]);
 const total=methods.filter(m=>!purpose||methodGroup(m.id)===purpose).length;
 const counts=Object.fromEntries(Object.keys(labels).map(k=>[k,rows.filter(r=>r.fit.state===k).length]));
 const visible=rows.filter(r=>group==='relevant'?['candidate','clarify'].includes(r.fit.state):r.fit.state===group);
 const active=methods.find(m=>m.id===activeId),outside=!!active&&!visible.some(r=>r.m.id===activeId);
 const conditions={construction:context.construction,serviceable:context.serviceable,route:context.route,metalCage:context.metalCage};
 const selectGroup=(value:typeof group)=>{setGroup(value);setLimit(8)};
 const reset=()=>{onResetFilters?.();setOperation('');setPurpose('');selectGroup('relevant');setAdvanced(false)};
 const purposeField=<label className="field"><span>Назначение методик</span><select aria-label="Назначение методик" value={purpose} onChange={e=>{setPurpose(e.target.value as MethodGroup|'');selectGroup('relevant')}}><option value="">Все назначения</option>{Object.entries(methodGroups).map(([key,v])=><option key={key} value={key}>{v.name}</option>)}</select></label>;
 const operationField=<label className="field"><span>{compact?'Уточнить операцию':'Что нужно рассчитать'}</span><select aria-label="Операция подбора" value={operation} onChange={e=>{setOperation(e.target.value);setLimit(8)}}><option value="">{compact?'Все операции':'Все задачи'}</option>{Object.entries(operations).map(([k,v])=><option key={k} value={k}>{v.name}</option>)}</select></label>;
 const resetButton=<button type="button" data-testid="method-filter-reset" onClick={reset}>{compact&&purpose?'Все методики · сбросить фильтры':'Сбросить фильтры'}</button>;
 return <QuickSection className="reference-help method-picker" data-testid="method-picker" title={<>Подобрать методику по узлу и операции</>}>
 <p className={compact?'muted picker-qualification':'muted'}>{compact?'Подбор по известным условиям, не подтверждение применимости. Проверьте источник. Только «Открыть» меняет методику.':'Подбор по известным сведениям. Для каждой карточки проверьте остальные условия источника; порядок не означает подтверждение применимости. Только «Открыть» меняет методику.'}</p>
 {active&&<p className="notice" data-testid="method-active-context" data-outside-filter={String(outside)}>Текущая методика: <b>{active.name} · {active.id}</b>. {outside?'Вне текущего фильтра; расчёт не изменён.':'Расчёт не изменён при подборе.'}</p>}
 <fieldset disabled={disabled} className={'picker-controls'+(compact?' picker-compact':'')}>
 {compact?<><div className="picker-primary-controls">{purposeField}<button type="button" className="picker-advanced-toggle" data-testid="method-advanced-toggle" aria-expanded={advanced} aria-controls={advancedId} onClick={()=>setAdvanced(v=>!v)}>{advanced?'Свернуть фильтры':'Поиск и фильтры'}{optionalFilters.length>0?' ('+optionalFilters.length+')':''}</button></div>
 <div id={advancedId} className="picker-query picker-advanced" data-testid="method-advanced-fields" hidden={!advanced}>{operationField}{filters}</div>
 {optionalFilters.length>0&&<p className="picker-active-filters" data-testid="method-active-filters">Фильтры: {optionalFilters.join(' · ')}</p>}
 <p className="picker-purpose-summary" data-testid="method-purpose-summary" data-purpose={purpose||'all'} data-total={total}>{total} {purpose?'в группе':'в справочнике'}{purpose?' · '+methodGroups[purpose].help:''}</p>
 </>:<div className="picker-query">{purposeField}{operationField}{filters}</div>}
 {compact&&onEditConditions?<div className="picker-shared-conditions" data-testid="method-shared-conditions" data-construction={conditions.construction} data-serviceable={conditions.serviceable} data-route={conditions.route} data-metal-cage={conditions.metalCage}>
  <div><b>Условия узла</b><span>{({unknown:'Исполнение неизвестно',open:'Открытый',sealed:'Уплотнённый',shielded:'Защитные шайбы'} as const)[conditions.construction]} · {conditions.serviceable==='yes'?'Обслуживание подтверждено':conditions.serviceable==='no'?'Обслуживание запрещено':'Обслуживаемость неизвестна'} · {({unknown:'Путь неизвестен',side:'Сбоку',ring:'Через кольцо',other:'Другой / OEM'} as const)[conditions.route]} · Сепаратор: {conditions.metalCage==='yes'?'металлический':conditions.metalCage==='no'?'не металлический':'неизвестен'}</span></div>
  <button type="button" className="quick-text-link" data-testid="method-edit-conditions" onClick={onEditConditions}>Уточнить условия узла</button>
 </div>:<QuickSection title={<>Уточнить исполнение и путь подачи</>}><div className="simple-fields">
 <label className="field"><span>Исполнение подшипника</span><select aria-label="Исполнение для подбора" value={conditions.construction} onChange={e=>onConditions({...conditions,construction:e.target.value as FitContext['construction']})}><option value="unknown">Неизвестно</option><option value="open">Открытый</option><option value="sealed">Уплотнённый</option><option value="shielded">С защитными шайбами</option></select></label>
 <label className="field"><span>Разрешено обслуживание</span><select aria-label="Обслуживаемость для подбора" value={conditions.serviceable} onChange={e=>onConditions({...conditions,serviceable:e.target.value as FitContext['serviceable']})}><option value="unknown">Неизвестно</option><option value="yes">Да</option><option value="no">Нет</option></select></label>
 <label className="field"><span>Путь подачи</span><select aria-label="Путь подачи для подбора" value={conditions.route} onChange={e=>onConditions({...conditions,route:e.target.value as FitContext['route']})}><option value="unknown">Неизвестно</option><option value="side">Сбоку</option><option value="ring">Через кольцо</option><option value="other">Другой</option></select></label>
 <label className="field"><span>Металлический сепаратор</span><select aria-label="Сепаратор для подбора" value={conditions.metalCage} onChange={e=>onConditions({...conditions,metalCage:e.target.value as FitContext['metalCage']})}><option value="unknown">Неизвестно</option><option value="yes">Да</option><option value="no">Нет</option></select></label>
 </div></QuickSection>}
 {compact?<div className="picker-fit-buttons" role="group" aria-label="Группа подбора">
 <button type="button" data-fit-filter="relevant" aria-pressed={group==='relevant'} onClick={()=>selectGroup('relevant')}>Совпадают или требуют уточнения: {(counts.candidate??0)+(counts.clarify??0)}</button>
 {(Object.entries(labels) as [Fit['state'],string][]).map(([k,v])=><button type="button" key={k} data-fit-count={k} data-fit-filter={k} aria-label={v+': '+counts[k]} title={v} aria-pressed={group===k} onClick={()=>selectGroup(k)}>{shortLabels[k]}: <b>{counts[k]}</b></button>)}</div>:<div className="picker-status"><div className="picker-counts">{Object.entries(labels).map(([k,v])=><span key={k} data-fit-count={k}>{v}: <b>{counts[k]}</b></span>)}</div>
 <label className="field"><span>Показать</span><select aria-label="Группа подбора" value={group} onChange={e=>selectGroup(e.target.value as typeof group)}><option value="relevant">Совпадают или требуют уточнения</option>{Object.entries(labels).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>
 <div className="actions">{resetButton}</div></div>}
 {compact?<div className="picker-list-head"><p data-testid="method-picker-filter-count" className="muted">Карточек в выбранной группе: {visible.length}</p>{resetButton}</div>:<p data-testid="method-picker-filter-count" className="muted">Карточек в выбранной группе: {visible.length}</p>}<div className="picker-results">{visible.slice(0,limit).map(({m,object,scope,fit})=><div key={m.id} data-testid="method-fit-row" data-method-id={m.id} data-object={object} data-purpose={methodGroup(m.id)} data-fit={fit.state} className="picker-row"><div><b>{m.name}</b>{compact&&<small className="picker-scope">{scope} · {m.id}</small>}<small>{labels[fit.state]}</small>{fit.reasons.length>0&&<small>{fit.reasons.join(' ')}</small>}{!compact&&fit.state==='candidate'&&<small>Остальные требования источника всё равно необходимо проверить.</small>}</div>{fit.state!=='blocked'&&<button type="button" onClick={()=>onChoose(m.id)}>Открыть</button>}</div>)}</div>
 {!visible.length&&<p className="muted" data-testid="method-filter-empty">{rows.length?'В выбранной группе нет карточек. Уточните условия или смените группу.':'Нет методик по заданным фильтрам и поиску.'}</p>}{visible.length>limit&&<button type="button" onClick={()=>setLimit(n=>n+12)}>Показать ещё ({visible.length-limit})</button>}</fieldset>
 </QuickSection>
}

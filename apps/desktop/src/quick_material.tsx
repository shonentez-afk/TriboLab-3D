import {useMemo,useState} from 'react';
import {LocaleNumber} from './focused_method';
import type {Catalog,Grease,SaveQuickReference} from './types';
import {blankGrease,greaseIssue,materialRows} from './quick_catalog_model';
const fmt=(n:number|null|undefined)=>n==null?'Неизвестно':n.toLocaleString('ru-RU',{maximumFractionDigits:6});
type Props={catalog:Catalog|null|undefined;value:Grease|null;temperature:number|null;onApply:(g:Grease|null)=>void;onSave:SaveQuickReference;disabled:boolean;manualDensity:number|null};
export function QuickMaterial({catalog,value,temperature,onApply,onSave,disabled,manualDensity}:Props){
 const [query,setQuery]=useState(''),[selected,setSelected]=useState(''),[draft,setDraft]=useState<Grease|null>(null),[saving,setSaving]=useState(false),[message,setMessage]=useState(''),[error,setError]=useState('');
 const rows=useMemo(()=>materialRows(catalog),[catalog]),matches=rows.filter(r=>r.profile.name.toLocaleLowerCase('ru').includes(query.toLocaleLowerCase('ru').trim()));
 const current=rows.find(r=>r.id===selected);
 function edit<K extends keyof Grease>(k:K,v:Grease[K]){setDraft(old=>old?{...old,[k]:v}:null);setMessage('');setError('')}
 function apply(g:Grease){onApply(structuredClone(g));setMessage('Смазка выбрана. Неизвестные параметры не подставлены.');setError('')}
 async function save(){
  if(!draft||saving||disabled||greaseIssue(draft))return;
  setSaving(true);setError('');setMessage('');
  try{const row=await onSave('grease',draft);const profile=row.data as Grease;setSelected(row.id);setQuery(profile.name);apply(profile);setDraft(null);setMessage('Ревизия смазки сохранена и выбрана.')}
  catch(e){setError(String(e instanceof Error?e.message:e)+' Перед повтором проверьте каталог.')}
  finally{setSaving(false)}
 }
 const outside=value&&temperature!=null&&((value.t_min!=null&&temperature<value.t_min)||(value.t_max!=null&&temperature>value.t_max));
 return <details className="reference-help quick-material" data-testid="quick-material"><summary>Смазка{value?' · '+value.name:manualDensity!=null?' · ручная плотность '+fmt(manualDensity)+' г/см³':' (необязательно)'}</summary>
 <fieldset disabled={disabled||saving} className="quick-object-fields"><label className="field"><span>Поиск смазки</span><input aria-label="Поиск смазки в калькуляторе" value={query} onChange={e=>{setQuery(e.target.value);setSelected('')}} placeholder="SKF LGHP 2, марка…"/></label>
 <label className="field"><span>Карточка смазки</span><select aria-label="Карточка смазки в калькуляторе" value={selected} onChange={e=>setSelected(e.target.value)}><option value="">Не выбрана</option>{matches.map(r=><option key={r.id} value={r.id}>{r.profile.name} · {r.label}</option>)}</select></label>
 <div className="actions"><button type="button" disabled={!current} onClick={()=>{if(current){apply(current.profile);setDraft(null)}}}>Использовать смазку</button><button type="button" onClick={()=>{setDraft(blankGrease());setError('');setMessage('')}}>Новая смазка</button>{value&&<><button type="button" onClick={()=>{setDraft({...value,reference:''});setError('');setMessage('Укажите источник для уточнённой карточки.')}}>Уточнить / сохранить копию</button><button type="button" onClick={()=>{onApply(null);setSelected('');setDraft(null);setMessage('');setError('')}}>Снять выбор смазки</button></>}</div>
 {value&&<div className="reference-detail" data-testid="quick-grease-selected"><h4>{value.name}</h4><div className="reference-facts">{([['Плотность',value.density==null?'Неизвестно':fmt(value.density)+' г/см³'],['NLGI',value.nlgi??'Неизвестно'],['Базовое масло',value.base_oil||'Неизвестно'],['Загуститель',value.thickener||'Неизвестно'],['ν40, мм²/с',fmt(value.nu40)],['ν100, мм²/с',fmt(value.nu100)],['Паспортная T, °C',fmt(value.t_min)+' … '+fmt(value.t_max)],['Пенетрация, 0,1 мм',value.penetration_min!=null&&value.penetration_max!=null?fmt(value.penetration_min)+'–'+fmt(value.penetration_max):fmt(value.penetration)]] as [string,string][]).map(([k,v])=><div key={k}><small>{k}</small><b>{v}</b></div>)}</div><p className="muted">{value.reference}</p>{value.density==null&&<p className="notice">Плотность неизвестна: если формуле она нужна, введите значение из TDS или измерения.</p>}{outside&&<p className="notice" data-testid="quick-grease-temperature">Введённая рабочая температура за пределами указанного диапазона смазки. Арифметика не подтверждает допустимость применения.</p>}<small>Выбор материала не подтверждает совместимость или пригодность для узла.</small></div>}
 {draft&&<div className="reference-detail quick-grease-edit" data-testid="quick-grease-edit"><h4>Собственная карточка</h4><div className="simple-fields">
 <label className="field"><span>Марка смазки</span><input aria-label="Марка новой смазки" maxLength={100} value={draft.name} onChange={e=>edit('name',e.target.value)}/></label>
 <LocaleNumber label="Новая смазка: плотность, г/см³" min={.01000001} max={10} value={draft.density} onChange={v=>edit('density',v)}/>
 <label className="field"><span>Базовое масло</span><input aria-label="Базовое масло новой смазки" maxLength={150} value={draft.base_oil} placeholder="Минеральное / Синтетическое PAO" onChange={e=>edit('base_oil',e.target.value)}/></label>
 <label className="field"><span>NLGI</span><select aria-label="NLGI новой смазки" value={draft.nlgi??''} onChange={e=>edit('nlgi',e.target.value||null)}><option value="">Неизвестно</option>{['000','00','0','1','2','3','4','5','6','1-2','2-3'].map(n=><option key={n}>{n}</option>)}</select></label>
 <label className="field"><span>Загуститель</span><input maxLength={150} value={draft.thickener} onChange={e=>edit('thickener',e.target.value)}/></label>
 {([['nu40','ν40, мм²/с',.000001,1e6],['nu100','ν100, мм²/с',.000001,1e6],['t_min','Мин. T, °C',-100,500],['t_max','Макс. T, °C',-100,500],['penetration','Измеренная пенетрация, 0,1 мм',0,1000],['penetration_min','Паспортная пенетрация от',0,1000],['penetration_max','Паспортная пенетрация до',0,1000]] as const).map(([k,l,min,max])=><LocaleNumber key={k} label={l} min={min} max={max} value={draft[k]??null} onChange={v=>edit(k,v)}/>)}
 <label className="field"><span>Стандарт пенетрации</span><input maxLength={150} value={draft.penetration_standard??''} onChange={e=>edit('penetration_standard',e.target.value)}/></label></div>
 <label className="field"><span>Источник / паспорт / ручные данные</span><input aria-label="Источник новой смазки" maxLength={1000} value={draft.reference} onChange={e=>edit('reference',e.target.value)}/></label>
 {greaseIssue(draft)&&<p className="muted">{greaseIssue(draft)}</p>}
 <div className="actions"><button type="button" disabled={!!greaseIssue(draft)} onClick={()=>{apply(draft);setDraft(null)}}>Применить без сохранения</button><button type="button" className="primary" disabled={!!greaseIssue(draft)||saving} onClick={()=>void save()}>{saving?'Сохранение…':'Сохранить смазку в мой справочник'}</button><button type="button" onClick={()=>setDraft(null)}>Отмена</button></div></div>}
 </fieldset>{message&&<p className="muted" role="status">{message}</p>}{error&&<p className="notice" role="alert">{error}</p>}</details>
}

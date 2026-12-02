import {useState} from 'react';
import type {Assembly,CalcInput} from './types';
import {sameValue} from './workspace_ux';
import {assemblyBinding,searchKey,bearingReference} from './node_context';

export type CatalogChoice<T>={id:string;data:T;label:string;detail:string;origin:string;reference:string};
export function CatalogPicker<T>({label,testId,rows,value,onPick}:{label:string;testId:string;rows:CatalogChoice<T>[];value:T;onPick:(v:T)=>void}){
  const [query,setQuery]=useState('');
  const key=searchKey(query);
  const filtered=rows.filter(row=>searchKey(row.label+' '+row.detail).includes(key));
  return <div className="node-picker" data-testid={testId}>
    <label className="field"><span>{label}</span><input aria-label={label} value={query} onChange={e=>setQuery(e.target.value)} placeholder="Обозначение / марка"/></label>
    <p className="muted" data-testid={testId+'-count'}>Найдено: {filtered.length} из {rows.length}. Выбор только явным нажатием, без подстановки по похожему обозначению.</p>
    {!filtered.length?<p className="note">Запись не найдена. Уточните обозначение или заполните карточку вручную. Текущие данные не изменены.</p>:
      <div className="node-pick-list">{filtered.map(row=><button type="button" className="node-pick" key={row.id} aria-pressed={sameValue(row.data,value)} data-testid={testId+'-option'} onClick={()=>onPick(structuredClone(row.data))}>
        <b>{row.label}</b><span>{row.detail}</span><small>{row.origin}</small><small className="node-source">{row.reference||'Источник не указан'}</small>
      </button>)}</div>}
  </div>;
}
const number=(n:number|null|undefined)=>n==null?'не задано':n.toLocaleString('ru-RU',{maximumFractionDigits:4});
const familyNames:Record<Assembly['family'],string>={unknown:'Неизвестно',bare:'Отдельный подшипник',split:'Разъёмный стоечный',pillow:'Неразъёмный / вставной',flange2:'Фланцевый · 2 болта',flange4:'Фланцевый · 4 болта',take_up:'Натяжной',machine:'Корпус машины'};
export function NodeSummary({input,operation,actionLabel,onAction,compact=false}:{input:CalcInput;operation:string;actionLabel:string;onAction:()=>void;compact?:boolean}){
  const b=input.bearing,g=input.grease,a=input.assembly;
  const binding=a?assemblyBinding(a,b):'unbound';
  const missing:string[]=[];
  if(!bearingReference(b))missing.push('обозначение, тип или размеры подшипника');
  if(!b.reference.trim())missing.push('источник подшипника');
  if(!g.name.trim())missing.push('марка смазки');
  if(!g.reference.trim())missing.push('источник материала');
  if(input.rpm==null||!Number.isFinite(input.rpm)||input.rpm<0||input.rpm>1e7)missing.push('обороты');
  if(input.temperature_c==null||!Number.isFinite(input.temperature_c)||input.temperature_c<-100||input.temperature_c>500)missing.push('температура');
  if(compact)return <section className="context-strip" data-testid="node-summary">
    <div><small>Узел</small><b>{b.designation||'Не выбран'}{a?.designation?' · '+a.designation:''}</b><span>{number(b.bore_mm)} × {number(b.outer_mm)} × {number(b.width_mm)} мм ({b.width_kind})</span></div>
    <div><small>Смазка</small><b>{g.name||'Не выбрана'}</b><span>{g.density==null?'Плотность не задана':'ρ '+number(g.density)+' г/см³'}</span></div>
    <div><small>Режим</small><b>{number(input.rpm)} об/мин · {number(input.temperature_c)} °C</b><span>{operation||'Все операции'}</span></div>
    <div><small>Готовность общих данных</small><b>{missing.length?'Уточнить: '+missing.length:'Основные поля заданы'}</b><span>{binding==='mismatch'?'Связь корпуса не совпадает':binding==='matching'?'Связь введена пользователем':'Связь не подтверждена'}</span><button type="button" onClick={onAction}>{actionLabel}</button></div>
    {missing.length>0&&<details className="context-missing" data-testid="node-missing"><summary>Что уточнить</summary><p>{missing.join('; ')}. Применимость проверяется для каждого метода отдельно.</p></details>}
    {binding==='mismatch'&&<p className="notice context-missing" data-testid="node-binding-warning">Сохранённая связь корпуса не соответствует текущему подшипнику. Перенос объёмов недоступен.</p>}
  </section>;
  return <section className="panel" data-testid="node-summary">
    <div className="sectionhead"><h2>Исходные данные текущего узла</h2><button type="button" className="primary" onClick={onAction}>{actionLabel}</button></div>
    <p className="muted">Операция: {operation||'Все операции'}. Единая карточка для расчёта; сводка не подтверждает применимость.</p>
    <div className="node-summary-grid">
      <div><small>Подшипник</small><b>{b.designation||'Не выбран'}</b><span>d / D / {b.width_kind}: {number(b.bore_mm)} / {number(b.outer_mm)} / {number(b.width_mm)} мм</span></div>
      <div><small>Корпус</small><b>{a?.designation|| (a?familyNames[a.family]:'Нет карточки')}</b><span>{binding==='matching'?'Связь введена пользователем':binding==='mismatch'?'Связь относится к другому подшипнику':'Связь не подтверждена'}</span></div>
      <div><small>Смазка</small><b>{g.name||'Не выбрана'}</b><span>NLGI {g.nlgi??'неизвестен'} · ρ {number(g.density)} г/см³</span></div>
      <div><small>Режим</small><b>{number(input.rpm)} об/мин</b><span>{number(input.temperature_c)} °C</span></div>
    </div>
    {missing.length>0&&<p className="notice" data-testid="node-missing">Общие обязательные поля: {missing.join('; ')}. Заполните в карточке. Полный контроль выполняет ядро.</p>}
    {binding==='mismatch'&&<p className="notice" data-testid="node-binding-warning">Сохранённая связь корпуса не соответствует текущему подшипнику. Проверьте узел; автоматическая подстановка его объёмов недоступна.</p>}
  </section>;
}

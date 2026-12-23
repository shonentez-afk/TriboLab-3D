import {useState} from 'react';
import {TemperatureCurvesPanel} from './temperature_curves_panel';
import {optionalDecimal} from './practical_screen.mjs';
import {conductionFields,conductionDemo,conductionScreen} from './conduction_screen.mjs';
import type {ConductionFieldKey,ConductionInput,ConductionMetric} from './conduction_screen.mjs';

type Raw=Record<ConductionFieldKey,string>;
const blank=():Raw=>({k:'',rho:'',cp:'',Tref:'',L:'',A:'',Tmin:'',Tmax:'',T1:'',T2:''});
const propertyKeys:ConductionFieldKey[]=['k','rho','cp','Tref','Tmin','Tmax'];
const fmt=(n:number)=>n!==0&&Math.abs(n)<1e-6?n.toExponential(3).replace('.',','):n.toLocaleString('ru-RU',{maximumFractionDigits:8});
const missingLabel=(k:string)=>k==='reference'?'образец, документ и температура свойств':k==='range'?'подтверждённый диапазон постоянного k и обе температуры':k==='numeric_range'?'численный диапазон':conductionFields[k as ConductionFieldKey]?.label??k;
function Metric({row}:{row:ConductionMetric}){
 return <div className="gl-practical-value" data-testid={'conduction-row-'+row.id} data-state={row.value===null?'unavailable':'ready'}>
 <small>{row.label}</small><b data-testid={'conduction-value-'+row.id} data-value={row.value===null?'':String(row.value)}>{row.value===null?'—':fmt(row.value)+' '+row.unit}</b>
 <small>{row.formula}</small>{row.value===null&&<small>Нужно: {row.missing.map(missingLabel).join('; ')}.</small>}</div>
}
function LayerSketch({flux,T1,T2,L}:{flux:number|null;T1:number|null;T2:number|null;L:number|null}){
 const direction=flux===null?'Поток не определён':flux===0?'Тепловой поток равен нулю':flux>0?'Поток от поверхности 1 к 2':'Поток от поверхности 2 к 1';
 return <figure className="gl-conduction-figure" data-testid="conduction-sketch" data-direction={flux===null?'unknown':flux===0?'zero':flux>0?'forward':'reverse'}>
 <svg viewBox="0 0 360 112" role="img" aria-label="Условная схема плоского слоя смазки между двумя поверхностями">
 <rect x="57" y="12" width="246" height="70" rx="3" fill="#e5eef0" stroke="#78939c"/>
 <rect x="42" y="7" width="15" height="80" rx="2" fill="#557783"/>
 <rect x="303" y="7" width="15" height="80" rx="2" fill="#557783"/>
 <text x="26" y="50" textAnchor="middle" fill="#324957" fontSize="14">1</text>
 <text x="334" y="50" textAnchor="middle" fill="#324957" fontSize="14">2</text>
 {flux!==null&&flux!==0&&<path d={flux>0?'M90 47 H270 L254 37 M270 47 L254 57':'M270 47 H90 L106 37 M90 47 L106 57'} stroke="#176c82" strokeWidth="3" fill="none" strokeLinecap="round" strokeLinejoin="round"/>}
 <path d="M57 94 V103 M303 94 V103 M57 99 H303" stroke="#536b76" fill="none"/>
 <text x="180" y="111" textAnchor="middle" fontSize="10" fill="#324957">L</text>
 </svg>
 <div className="gl-conduction-temperatures"><span>1: {T1===null?'не задана':fmt(T1)+' °C'}</span><span>2: {T2===null?'не задана':fmt(T2)+' °C'}</span></div>
 <figcaption>{direction}. Толщина: {L===null?'не задана':fmt(L)+' мм'}. Схема не в масштабе, не температурное поле подшипника.</figcaption>
 </figure>
}
function ConstantConductionPanel(){
 const [raw,setRaw]=useState<Raw>(blank),[material,setMaterial]=useState(''),[source,setSource]=useState('');
 const identified=!!material.trim()&&!!source.trim();
 const parsed=Object.fromEntries((Object.keys(conductionFields) as ConductionFieldKey[]).map(k=>[k,optionalDecimal(raw[k],conductionFields[k].min,conductionFields[k].max)])) as Record<ConductionFieldKey,ReturnType<typeof optionalDecimal>>;
 const values=Object.fromEntries((Object.keys(parsed) as ConductionFieldKey[]).map(k=>[k,parsed[k].value])) as Partial<Record<ConductionFieldKey,number|null>>;
 const input:ConductionInput={...values,material,source};
 const r=conductionScreen(input);
 const find=(id:string)=>r.rows.find(x=>x.id===id)!;
 function changeIdentity(k:'material'|'source',value:string){
  if(k==='material')setMaterial(value);else setSource(value);
  setRaw(old=>({...old,...Object.fromEntries(propertyKeys.map(k=>[k,'']))}));
 }
 function demo(){
  setMaterial(conductionDemo.material);setSource(conductionDemo.source);
  setRaw(Object.fromEntries((Object.keys(conductionFields) as ConductionFieldKey[]).map(k=>[k,String(conductionDemo[k])])) as Raw);
 }
 function clear(){setMaterial('');setSource('');setRaw(blank())}
 function field(k:ConductionFieldKey,hint?:string){
  const f=conductionFields[k],p=parsed[k];
  return <label className="field" key={k}><span>{f.label}</span><input aria-label={f.label} data-testid={'conduction-input-'+k} inputMode="decimal" maxLength={60} disabled={propertyKeys.includes(k)&&!identified} value={raw[k]} aria-invalid={!!p.issue} onChange={e=>setRaw(old=>({...old,[k]:e.target.value}))}/>{(p.issue||hint)&&<small>{p.issue?<span role="alert">{p.issue}</span>:hint}</small>}</label>
 }
 const metrics=(ids:string[])=><div className="gl-practical-kpis">{ids.map(id=><Metric key={id} row={find(id)}/>)}</div>;
 const rangeMessage={missing:'Не задан полный диапазон постоянного k и температуры обеих поверхностей.',invalid:'Границы диапазона противоречат друг другу или недопустимы.',outside:'Температура свойств или поверхности вне указанного диапазона. Не экстраполируем.',ready:'Температуры входят в заявленный диапазон. Постоянство k — условие, указанное пользователем, а не проверка документа.'}[r.range_state];
 return <section className="panel gl-practical gl-conduction" data-testid="gl-conduction" data-scope={r.scope}>
 <small className="eyebrow">ИССЛЕДОВАТЕЛЬСКИЙ РЕЖИМ · СВОИ ДАННЫЕ</small><h2>Теплопередача через неподвижный слой смазки</h2>
 <p className="notice">Плоский однородный слой, стационарная одномерная теплопроводность, без движения, внутренних источников тепла, контактных сопротивлений и теплоотдачи корпуса. Это не прогноз нагрева подшипника, не CFD и не норма. Нет автоматического переноса в A/B, L1/L2 или паспорт.</p>
 <div className="actions"><button type="button" data-testid="conduction-demo" onClick={demo}>Заполнить учебный пример</button><button type="button" data-testid="conduction-clear" onClick={clear}>Очистить</button></div>
 {source===conductionDemo.source&&<p className="notice" data-testid="conduction-demo-notice">Учебные числа, не характеристики коммерческой смазки.</p>}
 <div className="gl-practical-task"><h3>1. Свойства одного образца</h3>
 <div className="fields"><label className="field"><span>Материал / образец</span><input data-testid="conduction-material" maxLength={200} value={material} onChange={e=>changeIdentity('material',e.target.value)}/></label>
 <label className="field"><span>Документ, редакция, условия определения свойств</span><textarea rows={2} data-testid="conduction-source" maxLength={1000} value={source} onChange={e=>changeIdentity('source',e.target.value)}/></label></div>
 <p className="muted">Укажите один образец и источник. k, ρ и cₚ вводятся для той же смазки и температуры; источник должен описывать все введённые свойства. При смене идентичности или документа прежние свойства и их диапазон очищаются. Не брать данные чужого образца.</p>
 {!identified&&<p className="muted">Сначала укажите материал и документ, чтобы вводить его свойства. Геометрия и разность температур доступны независимо.</p>}
 <div className="fields">{field('Tref','Температура, при которой определены введённые свойства.')}{field('k','Паспорт или измерение теплопроводности именно этой смазки.')}{field('rho','Не плотность базового масла.')}{field('cp','Теплоёмкость единицы массы, не всей порции.')}</div>
 {metrics(['capacity-volume','diffusivity'])}</div>
 <div className="gl-practical-task"><h3>2. Слой и сопротивление</h3><div className="fields">{field('L','Толщина в направлении потока.')}{field('A','Площадь перпендикулярно потоку.')}</div>
 {metrics(['volume','resistance-area','resistance','conductance'])}
 <p>Сопротивления и проводимость относятся только к слою при k(Tref), не к всему узлу. Не подставлять Hслоя вместо общей теплоотдачи узла.</p></div>
 <div className="gl-practical-task"><h3>3. Поток при известных граничных температурах</h3><div className="dev110-lab-workbench"><section className="dev110-lab-inputs">
 <div className="fields">{field('Tmin','Не нижняя рабочая температура из паспорта, а диапазон применимости принятого постоянного k.')}{field('Tmax','Без подтверждения диапазона оставьте границы пустыми.')}{field('T1')}{field('T2')}</div>
 <p className="muted" data-testid="conduction-range" data-state={r.range_state}>{rangeMessage}</p>
 </section><section className="dev110-lab-outcomes" data-testid="dev110-outcome-conduction"><LayerSketch flux={find('flux').value} T1={values.T1??null} T2={values.T2??null} L={values.L??null}/>
 {metrics(['delta','flux','power'])}<p>Положительное значение — поток 1 → 2; отрицательное — 2 → 1. Явно одинаковые температуры дают ноль. Пустое поле не означает ноль.</p></section></div></div>
 <p className="muted">Формулы Фурье для плоского слоя и a = k/(ρcₚ), с переводом размеров в СИ. Указанные диапазоны ввода — численные ограничения экрана, не физические пределы смазки. Значения не сохраняются в расчётных архивах.</p>
 </section>
}

// Keep the two independent session inputs while switching. No copying.
export function ConductionPanel(){
 const [mode,setMode]=useState<'constant'|'curves'>('constant');
 return <div data-testid="gl-conduction-modes"><div className="actions gl-curve-mode" aria-label="Режим теплопередачи"><button type="button" data-testid="conduction-mode-constant" aria-pressed={mode==='constant'} onClick={()=>setMode('constant')}>Постоянное k</button><button type="button" data-testid="conduction-mode-curves" aria-pressed={mode==='curves'} onClick={()=>setMode('curves')}>Свойства от температуры</button></div><div hidden={mode!=='constant'}><ConstantConductionPanel/></div><div hidden={mode!=='curves'}><TemperatureCurvesPanel/></div></div>
}
